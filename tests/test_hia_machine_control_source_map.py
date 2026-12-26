"""Opt-in terminator locations from the unchanged native renderer's bytes."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

from hepta import hia_program_native as backend
from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
from hepta.hia_machine_x64 import Code
from hepta.hia_source_map import MachineSourceMapRejected, _MachineSourceCapture
from tests.test_hia_machine_plan import explicit_plan
from tests.test_hia_machine_source_map import SOURCE, FLOW, LOANS, independent_text


CONTROL = """hia-asm.v2 hepta.hia.program.v9 controls
exports(choose)
fn choose(x:u32,flag:bool) -> (u32) effects(trap) entry(entry)
block entry(*)
  branch flag forward(x) fault()
block forward(value:u32)
  jump done(value)
block fault()
  trap user
block done(result:u32)
  ret(result)
end
"""

LOAN_TAIL = LOANS.replace(
    "  _ = owner.drop(owner)\n  ret(size)",
    "  jump finish(owner,size)\nblock finish(moved:buffer,length:usize)\n"
    "  _ = owner.drop(moved)\n  ret(length)")


def emit(source, **kwargs):
    return backend.emit_assembly_machine_with_map(source, include_terminators=True, **kwargs)


class MachineControlSourceMapTests(unittest.TestCase):
    def test_opt_in_preserves_default_schema_and_exact_object(self):
        ordinary = backend.emit_program_machine(assemble_program(SOURCE))
        legacy_image, legacy = backend.emit_assembly_machine_with_map(SOURCE)
        image, mapping = emit(SOURCE)
        self.assertEqual(image, ordinary)
        self.assertEqual(image, legacy_image)
        self.assertEqual(legacy["schema"], "hepta.hia.assembly-object-source-map.v1")
        self.assertNotIn("terminator_inventory_complete", legacy)
        self.assertIn("terminators", legacy["unmapped"])
        self.assertEqual(mapping["schema"], "hepta.hia.assembly-object-source-map.v2")
        self.assertTrue(mapping["terminator_inventory_complete"])
        self.assertEqual(mapping["operation_count"], legacy["node_count"])
        self.assertEqual(mapping["terminator_count"], 2)
        self.assertEqual([row for row in mapping["nodes"] if row["kind"] == "instruction"], legacy["nodes"])
        self.assertEqual(mapping["node_count"], mapping["operation_count"] + mapping["terminator_count"])
        self.assertEqual(mapping["unmapped"], [item for item in legacy["unmapped"] if item != "terminators"])
        for key in ("all_machine_bytes_mapped", "relocations_resolved",
                    "mapping_grants_admission", "backend_refinement_proved"):
            self.assertFalse(mapping[key])

    def test_all_four_empty_block_terminators_have_exact_parser_and_object_ranges(self):
        normalized = canonicalize_assembly(CONTROL, source_name="control.hia", include_provenance=True)
        expected = {pair["path"]: pair for pair in normalized["normalization_provenance"]["nodes"]
                    if pair["kind"] == "terminator"}
        image, mapping = emit(CONTROL, source_name="control.hia")
        self.assertEqual(image, backend.emit_program_machine(assemble_program(CONTROL)))
        self.assertEqual(mapping["operation_count"], 0)
        self.assertEqual(mapping["terminator_count"], 4)
        self.assertEqual({row["path"] for row in mapping["nodes"]}, set(expected))
        section, file_offset, size = independent_text(image)
        self.assertEqual(image.object_bytes[file_offset:file_offset + size], image.text_bytes)
        kinds = ["branch", "jump", "trap", "ret"]
        previous = None
        for row, kind in zip(mapping["nodes"], kinds):
            self.assertEqual(row["kind"], "terminator")
            self.assertEqual(row["source"], expected[row["path"]]["source"])
            self.assertEqual(row["canonical"], expected[row["path"]]["canonical"])
            self.assertEqual(row["status"], "mapped")
            span = row["source"]
            self.assertTrue(CONTROL[span["byte_start"]:span["byte_end"]].lstrip().startswith(kind))
            location, = row["locations"]
            begin, end = location["section_offset_start"], location["section_offset_end"]
            self.assertLess(begin, end)
            if previous is not None:
                self.assertEqual(begin, previous)
            previous = end
            self.assertEqual(location["section_index"], section)
            self.assertEqual(location["object_file_offset_start"], file_offset + begin)
            self.assertEqual(location["object_file_offset_end"], file_offset + end)
            raw = image.object_bytes[file_offset + begin:file_offset + end]
            self.assertEqual(raw, image.text_bytes[begin:end])
            self.assertEqual(location["bytes_sha256"], sha256(raw).hexdigest())
            if kind == "ret":
                self.assertEqual(raw[-2:], b"\xc9\xc3")
            else:
                self.assertEqual(raw[-5], 0xe9)
            if kind == "trap":
                self.assertEqual(len(raw), 5)
        self.assertGreater(mapping["nodes"][0]["locations"][0]["section_offset_start"], 0)
        self.assertLess(previous, len(image.text_bytes))

    def test_reordered_blocks_functions_alignment_and_term_fixups_are_observed(self):
        program = assemble_program(FLOW)
        plan = explicit_plan(program, function_order=["choose", "helper"], function_alignment=64,
                             block_order={"choose": ["right", "entry", "left"]})
        image, mapping = emit(FLOW, machine_plan=plan)
        self.assertEqual(image, backend.emit_program_machine(program, machine_plan=plan))
        self.assertEqual(mapping["text_section"]["alignment"], 64)
        self.assertEqual(mapping["emission_order"][0], "/functions/1/blocks/2/ops/0")
        self.assertEqual(mapping["emission_order"][-1], "/functions/0/blocks/0/term")
        rows = {row["path"]: row for row in mapping["nodes"]}
        term = rows["/functions/1/blocks/0/term"]["locations"][0]
        fixups = [fix for fix in mapping["rel32_fixups"]
                  if term["section_offset_start"] <= fix["section_offset_start"]
                  and fix["section_offset_end"] <= term["section_offset_end"]]
        self.assertEqual(len(fixups), 3)
        self.assertTrue(any(fix["encoded_displacement"] < 0 for fix in fixups))
        for fix in fixups:
            begin, end = fix["section_offset_start"], fix["section_offset_end"]
            displacement = int.from_bytes(image.text_bytes[begin:end], "little", signed=True)
            self.assertEqual(displacement, fix["encoded_displacement"])
            self.assertEqual(end + displacement, fix["target_section_offset"])

    def test_zero_byte_loan_end_does_not_steal_terminator_bytes(self):
        image, mapping = emit(LOAN_TAIL)
        self.assertEqual(image, backend.emit_program_machine(assemble_program(LOAN_TAIL)))
        rows = {row["path"]: row for row in mapping["nodes"]}
        ended = rows["/functions/0/blocks/0/ops/3"]
        self.assertEqual(ended["status"], "no_code")
        self.assertEqual(ended["locations"], [])
        term = rows["/functions/0/blocks/0/term"]
        self.assertEqual(term["status"], "mapped")
        index = mapping["emission_order"].index(ended["path"])
        self.assertEqual(mapping["emission_order"][index + 1], term["path"])
        with self.assertRaises(MachineSourceMapRejected):
            backend.locate_assembly_object_instruction(LOAN_TAIL, image.object_bytes, ended["path"], include_terminators=True)

    def test_term_location_requires_opt_in_and_exact_supplied_object(self):
        image, mapping = emit(CONTROL)
        path = "/functions/0/blocks/1/term"
        with self.assertRaises(MachineSourceMapRejected):
            backend.locate_assembly_object_instruction(CONTROL, image.object_bytes, path)
        location = backend.locate_assembly_object_instruction(CONTROL, image.object_bytes, path, include_terminators=True)
        self.assertEqual(location["schema"], "hepta.hia.assembly-object-source-location.v2")
        self.assertEqual(location["node"], next(row for row in mapping["nodes"] if row["path"] == path))
        damaged = bytearray(image.object_bytes)
        damaged[location["node"]["locations"][0]["object_file_offset_start"]] ^= 1
        with self.assertRaisesRegex(MachineSourceMapRejected, "object bytes differ"):
            backend.locate_assembly_object_instruction(CONTROL, bytes(damaged), path, include_terminators=True)

    def test_missing_duplicate_foreign_moved_and_changed_term_observations_refuse(self):
        original = _MachineSourceCapture.capture_finalization
        for change in ("missing", "duplicate", "foreign", "moved", "bytes", "label", "function", "render"):
            def damaged(capture, emitter, text, obj, change=change):
                control = capture.control
                if change == "missing":
                    control.terms.pop()
                elif change == "duplicate":
                    control.terms.append(deepcopy(control.terms[0]))
                elif change == "foreign":
                    control.terms[0]["path"] = "/functions/99/blocks/0/term"
                elif change == "moved":
                    control.terms[0]["begin"] += 1
                elif change == "bytes":
                    control.terms[0]["emitted"] = b"changed"
                elif change == "label":
                    label = next(iter(control.renders[0]["labels"]))
                    capture.code.labels[label] += 1
                elif change == "function":
                    control.seen.clear()
                else:
                    control.renders.pop()
                return original(capture, emitter, text, obj)
            with self.subTest(change=change), patch.object(_MachineSourceCapture, "capture_finalization", damaged):
                with self.assertRaises(MachineSourceMapRejected):
                    emit(CONTROL)

    def test_operation_paths_and_zero_byte_positions_remain_bound_at_finalization(self):
        original = _MachineSourceCapture.capture_finalization
        for change, source in (("swapped-paths", SOURCE), ("moved-empty-op", LOAN_TAIL)):
            def damaged(capture, emitter, text, obj, change=change):
                if change == "swapped-paths":
                    first, second = capture.records[:2]
                    first["path"], second["path"] = second["path"], first["path"]
                else:
                    row = next(row for row in capture.records if row["path"] == "/functions/0/blocks/0/ops/3")
                    self.assertEqual(row["begin"], row["end"])
                    row["begin"] += 1
                    row["end"] += 1
                return original(capture, emitter, text, obj)
            with self.subTest(change=change), patch.object(_MachineSourceCapture, "capture_finalization", damaged):
                with self.assertRaisesRegex(MachineSourceMapRejected, "operation path or range binding"):
                    emit(source)

    def test_finalizer_cannot_rewrite_terminator_bytes_outside_branch_slots(self):
        original = Code.finalize
        def changed(code):
            text, relocations = original(code)
            data = bytearray(text)
            data[text.index(b"\xc9\xc3")] ^= 1
            return bytes(data), relocations
        with patch.object(Code, "finalize", changed):
            with self.assertRaisesRegex(MachineSourceMapRejected, "outside the actual rel32"):
                emit(CONTROL)

    def test_concurrent_mixed_versions_keep_private_control_observers(self):
        original = _MachineSourceCapture.operation
        barrier = threading.Barrier(2)
        def overlap(capture, function, instruction, invoke):
            if not capture.records:
                barrier.wait(timeout=10)
            return original(capture, function, instruction, invoke)
        before = dict(backend._Function.__dict__)
        def call(enabled):
            return backend.emit_assembly_machine_with_map(SOURCE, include_terminators=enabled)
        with patch.object(_MachineSourceCapture, "operation", overlap), ThreadPoolExecutor(max_workers=2) as pool:
            legacy, current = list(pool.map(call, (False, True)))
        self.assertEqual(dict(backend._Function.__dict__), before)
        self.assertEqual(legacy[0], current[0])
        self.assertEqual(legacy[1]["schema"], "hepta.hia.assembly-object-source-map.v1")
        self.assertEqual(current[1]["terminator_count"], 2)

    def test_nested_control_observers_do_not_share_render_state(self):
        original = _MachineSourceCapture.operation
        nested = []
        entered = False
        def observe(capture, function, instruction, invoke):
            nonlocal entered
            if not entered:
                entered = True
                nested.append(emit(CONTROL))
            return original(capture, function, instruction, invoke)
        with patch.object(_MachineSourceCapture, "operation", observe):
            image, mapping = emit(SOURCE)
        self.assertEqual(len(nested), 1)
        self.assertEqual(nested[0][1]["terminator_count"], 4)
        self.assertEqual(mapping["terminator_count"], 2)
        self.assertEqual(image, backend.emit_program_machine(assemble_program(SOURCE)))

    def test_failed_observer_closes_control_state_and_next_emit_remains_clean(self):
        original = _MachineSourceCapture.close
        captures = []
        def closed(capture):
            captures.append(capture)
            original(capture)
        bad = SOURCE.replace(b"exports(transform)", b"exports(_init)").replace(b"fn transform(", b"fn _init(")
        with patch.object(_MachineSourceCapture, "close", closed):
            with self.assertRaisesRegex(ValueError, "export conflicts"):
                emit(bad)
        capture, = captures
        self.assertTrue(capture.closed)
        self.assertEqual(capture.control.functions, {})
        self.assertEqual(capture.control.renders, [])
        self.assertEqual(capture.control.terms, [])
        self.assertIsNone(capture.control.active)
        image, mapping = emit(CONTROL)
        self.assertEqual(mapping["object_sha256"], image.sha256)

    def test_version_choice_is_explicit_boolean(self):
        for value in (1, None, "true"):
            with self.subTest(value=value), self.assertRaisesRegex(MachineSourceMapRejected, "boolean"):
                backend.emit_assembly_machine_with_map(SOURCE, include_terminators=value)


class MachineControlSourceMapNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get("HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST")
        if not value:
            raise unittest.SkipTest("requires an explicit source-bound native Core lowering fixture")
        cls.manifest = Path(value).resolve(strict=True)

    def test_selected_native_owner_observes_control_without_reference_lowering(self):
        from hepta.hia_core_lowering_native import NativeCoreLowering
        from tests.test_hia_core_lowering_native import selected_guard
        plan = explicit_plan(assemble_program(FLOW), function_order=["choose", "helper"],
                             function_alignment=64, block_order={"choose": ["right", "entry", "left"]})
        for source, machine_plan in ((CONTROL, None), (FLOW, plan), (LOAN_TAIL, None)):
            with self.subTest(source=source.splitlines()[0]):
                reference, reference_map = emit(source, machine_plan=machine_plan)
                calls = []
                original = NativeCoreLowering.invoke
                def invoked(owner, name, arguments):
                    calls.append(name)
                    return original(owner, name, arguments)
                with selected_guard(self.manifest), patch.object(NativeCoreLowering, "invoke", invoked):
                    image, mapping = emit(source, machine_plan=machine_plan)
                    self.assertEqual(calls.count("_Function.render"), len(assemble_program(source).as_dict()["functions"]))
                    self.assertEqual(calls.count("_Function.operation"), mapping["operation_count"])
                    self.assertGreaterEqual(calls.count("_Function.block_label"), mapping["terminator_count"])
                    self.assertEqual(image, backend.emit_program_machine(assemble_program(source), machine_plan=machine_plan))
                self.assertEqual(image.object_bytes, reference.object_bytes)
                self.assertEqual(mapping["nodes"], reference_map["nodes"])
                self.assertEqual(mapping["emission_order"], reference_map["emission_order"])
                self.assertEqual(mapping["rel32_fixups"], reference_map["rel32_fixups"])


if __name__ == "__main__":
    unittest.main()
