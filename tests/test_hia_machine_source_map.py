"""Actual parser, emission and ELF-byte observations for object source maps."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
from hepta import hia_program_native as backend
from hepta.hia_machine_x64 import Code
from hepta.hia_source_map import MachineSourceMapRejected, _MachineSourceCapture, _machine_elf_text
from tests.test_hia_machine_plan import explicit_plan

SOURCE = """# 原始 UTF-8 source
hia-asm.v2 hepta.hia.program.v9 mapped
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3 # 原值
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  twice:u8 = int.add.wrap(x,x)
  result:u8 = call helper(twice)
  ret(result)
end
""".replace("\n", "\r\n").encode()

FLOW = """hia-asm.v2 hepta.hia.program.v9 branches
exports(choose)
fn helper(x:u32) -> (u32) effects() entry(entry)
block entry(*)
  copy:u32 = int.add.wrap(x,x)
  ret(copy)
end
fn choose(x:u32,flag:bool) -> (u32) effects() entry(entry)
block entry(*)
  branch flag left(x) right(x)
block left(a:u32)
  one:u32 = const 1
  answer:u32 = int.add.wrap(a,one)
  ret(answer)
block right(b:u32)
  two:u32 = const 2
  other:u32 = call helper(b)
  result:u32 = int.add.wrap(other,two)
  ret(result)
end
"""

LOANS = """hia-asm.v2 hepta.hia.program.v9 loans
fn calculate(n:usize) -> (usize) effects(alloc,trap) entry(start)
block start(*)
  owner:buffer = buffer.new(n)
  reader:readbuf = borrow.read(owner)
  size:usize = buffer.len(reader)
  _ = loan.end(reader)
  _ = owner.drop(owner)
  ret(size)
end
"""


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def independent_text(image):
    # This test reads the produced section header directly, independently of
    # the observation helper and without using a generated function symbol.
    offset = int.from_bytes(image.object_bytes[40:48], "little")
    count = int.from_bytes(image.object_bytes[60:62], "little")
    candidates = []
    for index in range(count):
        row = struct.unpack_from("<IIQQQQIIQQ", image.object_bytes, offset + index * 64)
        if row[1] == 1 and row[2] == 6:
            candidates.append((index, row[4], row[5]))
    if len(candidates) != 1:
        raise AssertionError("exactly one actual executable text section required")
    return candidates[0]


class MachineSourceMapTests(unittest.TestCase):
    def test_default_image_and_both_actual_parser_maps_are_unchanged(self):
        normalized = canonicalize_assembly(SOURCE, source_name="source λ.hia", include_provenance=True)
        expected = {p["path"]: p for p in normalized["normalization_provenance"]["nodes"]
                    if p["kind"] == "instruction"}
        image, mapping = backend.emit_assembly_machine_with_map(SOURCE, source_name="source λ.hia")
        self.assertEqual(image, backend.emit_program_machine(assemble_program(SOURCE)))
        self.assertEqual(mapping["source_sha256"], sha256(SOURCE).hexdigest())
        self.assertEqual(mapping["canonical_source_sha256"], sha256(normalized["source"].encode()).hexdigest())
        self.assertEqual(mapping["normalization_provenance_sha256"],
                         sha256(wire(normalized["normalization_provenance"])).hexdigest())
        self.assertEqual(mapping["object_sha256"], sha256(image.object_bytes).hexdigest())
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertFalse(mapping["all_machine_bytes_mapped"])
        self.assertFalse(mapping["relocations_resolved"])
        self.assertTrue(mapping["operation_inventory_complete"])
        self.assertEqual({n["path"] for n in mapping["nodes"]}, set(expected))
        section_index, file_offset, size = independent_text(image)
        self.assertEqual(image.object_bytes[file_offset:file_offset + size], image.text_bytes)
        for node in mapping["nodes"]:
            self.assertEqual(node["source"], expected[node["path"]]["source"])
            self.assertEqual(node["canonical"], expected[node["path"]]["canonical"])
            self.assertEqual(node["status"], "mapped")
            location, = node["locations"]
            a, b = location["section_offset_start"], location["section_offset_end"]
            self.assertLess(a, b)
            self.assertEqual(location["section_index"], section_index)
            self.assertEqual(location["object_file_offset_start"], file_offset + a)
            self.assertEqual(location["object_file_offset_end"], file_offset + b)
            actual = image.object_bytes[file_offset + a:file_offset + b]
            self.assertEqual(actual, image.text_bytes[a:b])
            self.assertEqual(location["bytes_sha256"], sha256(actual).hexdigest())
            span = node["source"]
            self.assertNotIn(b"\r", SOURCE[span["byte_start"]:span["byte_end"]])
        mapping["nodes"][0]["source"]["line"] = 999
        self.assertEqual(image, backend.emit_program_machine(assemble_program(SOURCE)))
        _, again = backend.emit_assembly_machine_with_map(SOURCE, source_name="source λ.hia")
        self.assertNotEqual(again["nodes"][0]["source"]["line"], 999)

    def test_identical_spellings_keep_separate_structural_occurrences(self):
        source = """hia-asm.v2 hepta.hia.program.v9 repeated
fn first(x:u32) -> (u32) effects() entry(entry)
block entry(*)
  result:u32 = int.add.wrap(x,x)
  ret(result)
end
fn second(x:u32) -> (u32) effects() entry(entry)
block entry(*)
  result:u32 = int.add.wrap(x,x)
  ret(result)
end
"""
        image, mapping = backend.emit_assembly_machine_with_map(source)
        left, right = mapping["nodes"]
        self.assertNotEqual(left["path"], right["path"])
        self.assertNotEqual(left["source"]["byte_start"], right["source"]["byte_start"])
        self.assertEqual(source[left["source"]["byte_start"]:left["source"]["byte_end"]],
                         source[right["source"]["byte_start"]:right["source"]["byte_end"]])
        self.assertEqual(left["locations"][0]["bytes_sha256"], right["locations"][0]["bytes_sha256"])
        self.assertLess(left["locations"][0]["section_offset_end"],
                        right["locations"][0]["section_offset_start"])
        self.assertEqual(image.object_bytes,
                         backend.emit_program_machine(assemble_program(source)).object_bytes)

    def test_function_block_reorder_alignment_and_rel32_use_actual_emission(self):
        program = assemble_program(FLOW)
        plan = explicit_plan(program, function_order=["choose", "helper"], function_alignment=64,
                             block_order={"choose": ["right", "entry", "left"]})
        image, mapping = backend.emit_assembly_machine_with_map(FLOW, machine_plan=plan)
        self.assertEqual(image, backend.emit_program_machine(program, machine_plan=plan))
        self.assertEqual(mapping["machine_plan_sha256"], image.machine_plan_sha256)
        self.assertEqual(mapping["text_section"]["alignment"], 64)
        self.assertEqual(mapping["emission_order"][0], "/functions/1/blocks/2/ops/0")
        self.assertEqual(mapping["emission_order"][-1], "/functions/0/blocks/0/ops/0")
        rows = {n["path"]: n for n in mapping["nodes"]}
        self.assertLess(rows["/functions/1/blocks/2/ops/0"]["locations"][0]["section_offset_start"],
                        rows["/functions/1/blocks/1/ops/0"]["locations"][0]["section_offset_start"])
        self.assertTrue(any(f["encoded_displacement"] < 0 for f in mapping["rel32_fixups"]))
        for fixup in mapping["rel32_fixups"]:
            at, end = fixup["section_offset_start"], fixup["section_offset_end"]
            actual = int.from_bytes(image.text_bytes[at:end], "little", signed=True)
            self.assertEqual(actual, fixup["encoded_displacement"])
            self.assertEqual(end + actual, fixup["target_section_offset"])

    def test_zero_code_has_no_address_and_non_instruction_queries_refuse(self):
        image, mapping = backend.emit_assembly_machine_with_map(LOANS)
        ended = next(row for row in mapping["nodes"] if row["path"].endswith("/ops/3"))
        self.assertEqual(ended["status"], "no_code")
        self.assertEqual(ended["locations"], [])
        for path in (ended["path"], "/functions/0/blocks/0/term", "/functions/0", "/module"):
            with self.subTest(path=path), self.assertRaisesRegex(MachineSourceMapRejected, "no observed"):
                backend.locate_assembly_object_instruction(LOANS, image.object_bytes, path)
        self.assertIn("shared-library offsets", mapping["unsupported"])
        self.assertIn("loaded addresses", mapping["unsupported"])

    def test_query_rederives_source_plan_and_exact_object_before_returning_location(self):
        image, mapping = backend.emit_assembly_machine_with_map(SOURCE)
        path = mapping["nodes"][0]["path"]
        location = backend.locate_assembly_object_instruction(SOURCE, image.object_bytes, path)
        self.assertEqual(location["node"], mapping["nodes"][0])
        changed = bytearray(image.object_bytes)
        changed[mapping["nodes"][0]["locations"][0]["object_file_offset_start"]] ^= 1
        for raw, source in ((bytes(changed), SOURCE), (image.object_bytes, SOURCE.replace(b"const 3", b"const 4")),
                            (b"\x7fELF" + b"\0" * 64, SOURCE)):
            with self.subTest(source=source[-10:]), self.assertRaisesRegex(MachineSourceMapRejected, "object bytes differ"):
                backend.locate_assembly_object_instruction(source, raw, path)
        program = assemble_program(SOURCE)
        plan = explicit_plan(program, function_order=["transform", "helper"])
        with self.assertRaisesRegex(MachineSourceMapRejected, "object bytes differ"):
            backend.locate_assembly_object_instruction(SOURCE, image.object_bytes, path, machine_plan=plan)

    def test_same_mapped_image_passes_the_existing_object_publisher(self):
        program = assemble_program(SOURCE)
        image, _ = backend.emit_assembly_machine_with_map(SOURCE)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "mapped.o"
            receipt = backend.compile_program_machine(image, program=program, output=output, kind="object")
            self.assertEqual(output.read_bytes(), image.object_bytes)
            self.assertEqual(receipt["artifact_sha256"], image.sha256)

    def test_finalizer_rewrite_outside_rel32_slots_is_rejected(self):
        original = Code.finalize
        def changed(code):
            text, relocations = original(code)
            data = bytearray(text)
            data[0] ^= 1
            return bytes(data), relocations
        with patch.object(Code, "finalize", changed):
            with self.assertRaisesRegex(MachineSourceMapRejected, "outside the actual rel32"):
                backend.emit_assembly_machine_with_map(SOURCE)
        image, mapping = backend.emit_assembly_machine_with_map(SOURCE)
        self.assertEqual(mapping["object_sha256"], image.sha256)

    def test_missing_label_and_overlapping_fixups_are_rejected(self):
        original = Code.finalize
        for change in ("missing-label", "duplicate-slot"):
            def changed(code, change=change):
                result = original(code)
                if change == "missing-label":
                    del code.labels[code.fixups[0][1]]
                else:
                    code.fixups.append(code.fixups[0])
                return result
            with self.subTest(change=change), patch.object(Code, "finalize", changed):
                with self.assertRaisesRegex(MachineSourceMapRejected, "unique branch slot"):
                    backend.emit_assembly_machine_with_map(SOURCE)

    def test_elf_offsets_and_text_must_describe_the_actual_object(self):
        image, _ = backend.emit_assembly_machine_with_map(SOURCE)
        damaged = bytearray(image.object_bytes)
        shoff = int.from_bytes(damaged[40:48], "little")
        # An in-bounds but shifted section descriptor must not become a guessed
        # file location merely because its conventional section name survived.
        struct.pack_into("<Q", damaged, shoff + 64 + 24, 65)
        with self.assertRaises(MachineSourceMapRejected):
            _machine_elf_text(bytes(damaged), image.text_bytes)
        changed = bytearray(image.text_bytes)
        changed[-1] ^= 1
        with self.assertRaisesRegex(MachineSourceMapRejected, "actual ELF text bytes differ"):
            _machine_elf_text(image.object_bytes, bytes(changed))

    def test_missing_duplicate_and_changed_observation_paths_refuse(self):
        original = _MachineSourceCapture.capture_finalization
        for change in ("missing", "duplicate", "foreign-path", "moved-range"):
            def damaged(capture, emitter, text, obj, change=change):
                if change == "missing":
                    capture.records.pop()
                elif change == "duplicate":
                    capture.records.append(deepcopy(capture.records[0]))
                elif change == "foreign-path":
                    capture.records[0]["path"] = "/functions/99/blocks/0/ops/0"
                else:
                    capture.records[0]["begin"] += 1
                return original(capture, emitter, text, obj)
            with self.subTest(change=change), patch.object(_MachineSourceCapture, "capture_finalization", damaged):
                with self.assertRaises(MachineSourceMapRejected):
                    backend.emit_assembly_machine_with_map(SOURCE)

    def test_concurrent_emitters_do_not_share_observers_or_change_global_classes(self):
        original = _MachineSourceCapture.operation
        barrier = threading.Barrier(2)
        def overlap(capture, function, instruction, invoke):
            if not capture.records:
                barrier.wait(timeout=10)
            return original(capture, function, instruction, invoke)
        classes_before = dict(backend._Function.__dict__)
        sources = [SOURCE, SOURCE.replace(b"const 3", b"const 7")]
        with patch.object(_MachineSourceCapture, "operation", overlap), ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(backend.emit_assembly_machine_with_map, sources))
        self.assertEqual(dict(backend._Function.__dict__), classes_before)
        self.assertNotEqual(results[0][0].sha256, results[1][0].sha256)
        for source, (image, mapping) in zip(sources, results):
            self.assertEqual(mapping["source_sha256"], sha256(source).hexdigest())
            self.assertEqual(mapping["object_sha256"], image.sha256)
            self.assertEqual(image, backend.emit_program_machine(assemble_program(source)))
            self.assertEqual(mapping["node_count"], 4)

    def test_nested_mapped_and_default_emits_keep_their_own_observer_instances(self):
        original = _MachineSourceCapture.operation
        entered = False
        completed = False
        nested_results = []
        child_source = SOURCE.replace(b"const 3", b"const 9")

        def observed(capture, function, instruction, invoke):
            nonlocal entered, completed
            if entered or completed:
                return original(capture, function, instruction, invoke)
            def nested_invoke(value):
                nonlocal entered, completed
                entered = True
                try:
                    child, child_map = backend.emit_assembly_machine_with_map(child_source)
                    plain = backend.emit_program_machine(assemble_program(child_source))
                    nested_results.append((child, child_map, plain))
                    completed = True
                finally:
                    entered = False
                return invoke(value)
            # The outer operation is pending while the child mapped and plain
            # emits execute. Neither can inherit that private capture.
            return original(capture, function, instruction, nested_invoke)

        before = dict(backend._Function.__dict__)
        with patch.object(_MachineSourceCapture, "operation", observed):
            image, mapping = backend.emit_assembly_machine_with_map(SOURCE)
        self.assertEqual(dict(backend._Function.__dict__), before)
        self.assertEqual(len(nested_results), 1)
        child, child_map, plain = nested_results[0]
        self.assertEqual(child, plain)
        self.assertNotEqual(child.sha256, image.sha256)
        self.assertEqual(child_map["source_sha256"], sha256(child_source).hexdigest())
        self.assertEqual(mapping["source_sha256"], sha256(SOURCE).hexdigest())
        self.assertEqual(mapping["node_count"], child_map["node_count"])
        self.assertEqual(image, backend.emit_program_machine(assemble_program(SOURCE)))

    def test_failed_emission_detaches_its_observer_and_cannot_poison_the_next_emit(self):
        original = _MachineSourceCapture.close
        captures, emitters = [], []
        def closed(capture):
            captures.append(capture)
            emitters.append(capture.emitter)
            original(capture)
        bad = SOURCE.replace(b"exports(transform)", b"exports(_init)").replace(b"fn transform(", b"fn _init(")
        with patch.object(_MachineSourceCapture, "close", closed):
            with self.assertRaisesRegex(ValueError, "export conflicts"):
                backend.emit_assembly_machine_with_map(bad)
        self.assertEqual(len(captures), 1)
        self.assertIsNotNone(emitters[0])
        self.assertFalse(hasattr(emitters[0], "_source_map_capture"))
        self.assertTrue(captures[0].closed)
        self.assertEqual(captures[0].classes, {})
        image, mapping = backend.emit_assembly_machine_with_map(SOURCE)
        self.assertEqual(mapping["object_sha256"], image.sha256)
        with self.assertRaisesRegex(MachineSourceMapRejected, "not active"):
            captures[0].function_class(backend._Function)


    def test_unsupported_inputs_and_target_do_not_receive_machine_locations(self):
        for source in ({"schema": "hepta.hia.composite.v4", "types": []},
                       {"schema": "hepta.hia.module-workspace.v1", "modules": []}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                backend.emit_assembly_machine_with_map(source)
        with self.assertRaisesRegex(ValueError, "supports only x86_64 Linux"):
            backend.emit_assembly_machine_with_map(SOURCE, target="aarch64-unknown-linux-gnu")


class MachineSourceMapNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get("HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST")
        if not value:
            raise unittest.SkipTest("requires an explicit source-bound native Core lowering fixture")
        cls.manifest = Path(value).resolve(strict=True)

    def test_actual_native_lowering_has_the_same_positions_without_reference_fallback(self):
        from hepta.hia_core_lowering_native import NativeCoreLowering
        from tests.test_hia_core_lowering_native import selected_guard
        flow_plan = explicit_plan(assemble_program(FLOW), function_order=["choose", "helper"],
                                  function_alignment=64, block_order={"choose": ["right", "entry", "left"]})
        for source, plan in ((SOURCE, None), (FLOW, flow_plan)):
            with self.subTest(reordered=plan is not None):
                reference, reference_map = backend.emit_assembly_machine_with_map(source, machine_plan=plan)
                calls = []
                original = NativeCoreLowering.invoke
                def invoked(owner, name, arguments):
                    calls.append(name)
                    return original(owner, name, arguments)
                with selected_guard(self.manifest), patch.object(NativeCoreLowering, "invoke", invoked):
                    image, mapping = backend.emit_assembly_machine_with_map(source, machine_plan=plan)
                    self.assertIn("_Function.render", calls)
                    self.assertEqual(calls.count("_Function.operation"), mapping["node_count"])
                    self.assertEqual(image, backend.emit_program_machine(assemble_program(source), machine_plan=plan))
                self.assertEqual(image.object_bytes, reference.object_bytes)
                self.assertEqual(image.text_bytes, reference.text_bytes)
                self.assertEqual(mapping["nodes"], reference_map["nodes"])
                self.assertEqual(mapping["rel32_fixups"], reference_map["rel32_fixups"])


if __name__ == "__main__":
    unittest.main()
