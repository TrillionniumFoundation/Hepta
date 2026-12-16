"""Finite source/data controls; no native map, component call or installed entry."""
from __future__ import annotations
import ast
from hashlib import sha256
from pathlib import Path
import struct
import tempfile
import unittest

from hepta import hia_current_core_pipeline_protocol as wire
from tools import generate_hia_current_core_pipeline as author
from tools import hia_current_core_publication_inputs as publication

ROOT = Path(__file__).resolve().parents[1]


class CurrentCorePipelineDataTests(unittest.TestCase):
    def test_two_request_extents_and_distinct_profile(self):
        first, second = b'{"module":0}', b'{"module":1}'
        actual = wire.request_frame(first, second)
        self.assertEqual(wire.split_request(actual), (first, second))
        for offset, value in ((0, int.from_bytes(b"HIASWP01", "little")), (8, 2),
                              (16, 3), (24, 0), (32, len(second) + 1), (40, 1)):
            changed = bytearray(actual)
            struct.pack_into("<Q", changed, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                wire.split_request(bytes(changed))
        with self.assertRaises(ValueError):
            wire.split_request(actual + b"x")
        with self.assertRaises(ValueError):
            wire.request_frame(b"", second)
        with self.assertRaises(ValueError):
            wire.request_frame(b"x" * wire.WIRE_LIMIT, second)

    def test_three_ordered_raw_images_have_complete_lengths(self):
        images = (b"front", b"obj", b"link")
        raw = wire.pack_frame(images)
        self.assertEqual(struct.unpack_from("<8Q", raw),
                         (wire.PACK_MAGIC, 1, 3, 5, 3, 4, 0, 0))
        self.assertEqual(raw[64:], b"frontobjlink")
        for changed in (images[:2], (b"", b"obj", b"link"), list(images),
                        (b"x" * (wire.IMAGE_LIMIT + 1), b"obj", b"link")):
            with self.subTest(shape=type(changed).__name__), self.assertRaises(ValueError):
                wire.pack_frame(changed)

    def test_refusal_never_becomes_completed_or_whole_qualification(self):
        request = wire.request_frame(b"{}", b"{}")
        header = struct.pack("<8Q", wire.RESULT_MAGIC, 1, 2, 0, 0, 7, 5, 0)
        rows = b"".join(struct.pack("<8Q", i + 1, role, 0, 0, 0, 0, 0, 0)
                        for i, role in enumerate(wire.CALL_ROLES))
        raw = header + rows + struct.pack("<8Q", len(request), 0, 0, 0, 0, 0, 0, 0) + request
        decoded = wire.result_data(raw, expected_request=request)
        self.assertEqual(decoded["status"], "NATIVE_PIPELINE_REFUSED")
        self.assertFalse(any(row["returned"] for row in decoded["calls"]))
        for flag in ("produced_target_executed", "installed_worker_qualified", "whole_compiler_qualified"):
            self.assertIs(decoded[flag], False)
        for offset, value in ((16, 0), (24, 1), (64, 2), (72, 2), (64 + 24, 1), (440, 1)):
            changed = bytearray(raw)
            struct.pack_into("<Q", changed, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                wire.result_data(bytes(changed), expected_request=request)
        for changed in (raw[:-1], raw + b"x"):
            with self.assertRaises(ValueError):
                wire.result_data(changed, expected_request=request)

    def test_full_manifest_order_duplicate_and_receipt_binding(self):
        def row(name, value):
            encoded = name.encode()
            return struct.pack("<2Q", len(encoded), len(value)) + sha256(value).digest() + encoded
        def document(rows):
            return b"HIASXM01" + struct.pack("<3Q", len(rows), 1, 0) + b"".join(rows)
        source = document([row("a.hepta", b"source"), row("b.hepta", b"body")])
        tools = document([row("components/front.flat", b"front")])
        self.assertEqual(list(publication.source_manifest(source)), ["a.hepta", "b.hepta"])
        for bad in (source[:-1], source + b"x", document([row("b", b"b"), row("a", b"a")]),
                    document([row("a", b"a"), row("a", b"b")]), document([row("../a", b"a")])):
            with self.assertRaises(ValueError):
                publication.source_manifest(bad)
        receipt = (b"HIATBOK1" + struct.pack("<7Q", 1, 7, 2, 1, len(source), len(tools), 0)
                   + sha256(source).digest() + sha256(tools).digest())
        publication.construction_receipt(receipt, source, tools, 2, 1)
        for changed_source, changed_tools, count in ((source + b"x", tools, 2),
                                                    (source, tools[:-1], 2), (source, tools, 3)):
            with self.assertRaises(ValueError):
                publication.construction_receipt(receipt, changed_source, changed_tools, count, 1)

    def test_owned_recapture_bound_is_not_physical_identity(self):
        # Exercise only original-file data capture, never construct/admit a
        # successful cold selector with synthetic qualification fields.
        selected = object.__new__(publication.CurrentCorePublicationInputs)
        selected._files = {}
        selected._cold = None
        selected._sources = None
        with tempfile.TemporaryDirectory(prefix="core-pipeline-capture-") as directory:
            path = Path(directory) / "raw"
            path.write_bytes(b"abc")
            path.chmod(0o600)
            self.assertEqual(selected._read(path, 1024), b"abc")
            self.assertEqual(selected._read(path, 3), b"abc")
            selected.check()
            path.write_bytes(b"abc")
            with self.assertRaises(ValueError):
                selected.check()

    def test_publication_rejects_before_any_cold_selection(self):
        with tempfile.TemporaryDirectory(prefix="core-pipeline-input-") as directory:
            path = Path(directory) / "input.json"
            raw = b'{"schema":"wrong"}\n'
            path.write_bytes(raw); path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, "shape/canonical"):
                publication.CurrentCorePublicationInputs(path, sha256(raw).hexdigest())
            with self.assertRaisesRegex(ValueError, "digest differs"):
                publication.CurrentCorePublicationInputs(path, "0" * 64)
            with self.assertRaisesRegex(ValueError, "exact publication"):
                publication.CurrentCorePublicationInputs(path, None)

    def test_normal_hia_preserves_original_encoder_and_limits(self):
        physical = (ROOT / author.PACKER).read_bytes()
        doc = author.document()
        self.assertEqual(physical, author.render_assembly(doc).encode())
        class BindTwoConstants(ast.NodeTransformer):
            def visit_Name(self, node):
                values = {"BAD": 0xffffffff, "LABEL_COUNT": 17}
                if node.id in values:
                    return ast.copy_location(ast.Constant(values[node.id]), node)
                return node
        self.assertEqual(len(author.encoding.LABELS), 19)
        self.assertEqual(len(author.LABELS), 17)
        original = {n.name: BindTwoConstants().visit(n)
                    for n in ast.parse(author.encoding.SOURCE).body if isinstance(n, ast.FunctionDef)}
        selected = {n.name: n for n in ast.parse(author.source_program()).body
                    if isinstance(n, ast.FunctionDef)}
        for name in author.ENCODER_FUNCTIONS:
            self.assertEqual(ast.dump(original[name], include_attributes=False),
                             ast.dump(selected[name], include_attributes=False), name)
        self.assertEqual(len(doc["functions"]), 15)
        blocks = [b for fn in doc["functions"] for b in fn["blocks"]]
        self.assertLessEqual(len(blocks), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for b in blocks), 8192)
        self.assertEqual(author.CALL_IMAGE, (0, 1, 0, 1, 2))
        self.assertEqual(wire.CALL_ROLES, (1, 2, 1, 2, 3))
        spans = ((0, author.INPUT_BYTES), (author.META, author.FRONT0),
                 (author.FRONT0, author.FRONT1), (author.FRONT1, author.OBJECT0),
                 (author.OBJECT0, author.OBJECT1), (author.OBJECT1, author.LINK_FRAME),
                 (author.LINK_FRAME, author.FINAL), (author.FINAL, author.WORK),
                 (author.WORK, author.MAPPING_BYTES))
        self.assertTrue(all(a % 4096 == 0 and b % 4096 == 0 and a < b for a, b in spans))
        self.assertTrue(all(left[1] <= right[0] for left, right in zip(spans, spans[1:])))
        self.assertLess(author.SPANS + 128, author.FRONT0)

    def test_actual_hia_vm_pack_retains_three_images_and_five_rel32s(self):
        # The original Core VM interprets HIA operations as a data oracle.
        # No x86 mapping, subprocess, native component or linked target runs.
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools.hia_current_core_pipeline import expected_carrier
        raw = (ROOT / author.PACKER).read_bytes()
        checked = assemble_program(raw)
        machine = _Machine(checked, 50000000, 64 << 20, None, 256)
        functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
        images = (b"front-no-exec", b"object-no-exec", b"link-no-exec")
        packet = wire.pack_frame(images)
        out = _Owner(2, bytearray([165]) * 4096)
        workspace = _Owner(3, bytearray(4096))
        returned = machine.invoke(functions["f0"], [
            _View(_Owner(1, bytearray(packet)), False), _View(out, True), _View(workspace, True)])[0]
        self.assertGreater(returned, 176)
        self.assertLessEqual(returned, 4096)
        expected = expected_carrier(dict(zip(wire.ROLE_NAMES, images, strict=True)))
        self.assertEqual(bytes(out.data[:returned]), expected)
        self.assertEqual(bytes(out.data[returned:]), bytes([165]) * (4096 - returned))
        prefix, holes = author.template()
        self.assertTrue(expected.startswith(b"\x7fELF"))
        offset = len(prefix)
        positions = []
        for image in images:
            positions.append(offset); offset += len(image)
        for name, index in zip(author.CALLS, author.CALL_IMAGE, strict=True):
            hole = holes[name]
            self.assertEqual(hole + 4 + struct.unpack_from("<i", expected, hole)[0], positions[index])
        self.assertEqual(expected[len(prefix):], b"".join(images))
        for changed, capacity, expected_return in (
                (b"HIADPK01" + packet[8:], 4096, 0xffffffff),
                (packet, 16, 0xfffffffe)):
            owner = _Owner(4, bytearray([165]) * capacity)
            result = machine.invoke(functions["f0"], [
                _View(_Owner(5, bytearray(changed)), False), _View(owner, True), _View(workspace, True)])[0]
            self.assertEqual(result, expected_return)
            self.assertEqual(bytes(owner.data), bytes([165]) * capacity)


class CurrentCorePipelineSourceClosureDataTests(unittest.TestCase):
    def test_actual_result_readers_are_loaded_before_capture_and_rechecked(self):
        from tools import hia_current_core_pipeline as cli
        from hepta import hia_current_budgeted_core_native as readers
        files = cli.Files()
        before = cli.result_reader_sources(files)
        for name in ("hepta/hia_current_budgeted_core_native.py",
                     "hepta/hia_current_budgeted_core_contract.py",
                     "hepta/hia_json_decode_native.py",
                     "hepta/hia_json_preflight_native.py",
                     "hepta/hia_native_helpers.py"):
            self.assertIn(name, before)
            self.assertEqual(before[name], (ROOT / name).read_bytes())
        self.assertEqual(readers.public_entry_symbol("f0", 3), wire.ENTRY)
        with self.assertRaises(ValueError):
            readers.packet_assembly(b"not a module packet")
        with self.assertRaises(ValueError):
            readers.unpack_linked(b"not a linked image", (), wire.ENTRY, 3)
        self.assertEqual(cli.checked_loaded_sources(files, before), before)

    def test_late_loaded_source_is_retained_and_rejected_without_native_execution(self):
        import sys
        import types
        from tools import hia_current_core_pipeline as cli
        files = cli.Files()
        before = cli.result_reader_sources(files)
        # A real, already-retained source file which was not needed by this
        # process's data reader. No module body is executed for this control.
        path = ROOT / "tools/hia_selfhost_child.py"
        self.assertTrue(path.is_file())
        relative = path.relative_to(ROOT).as_posix()
        self.assertNotIn(relative, before)
        name = "hepta._current_core_pipeline_late_source_data_control"
        self.assertNotIn(name, sys.modules)
        late = types.ModuleType(name)
        late.__file__ = str(path)
        late.__cached__ = None
        try:
            sys.modules[name] = late
            with self.assertRaisesRegex(ValueError, "source closure changed"):
                cli.checked_loaded_sources(files, before)
            self.assertIn(str(path), files.rows())
            self.assertEqual(files.files[str(path)][0], path.read_bytes())
            self.assertNotIn(relative, before)
        finally:
            sys.modules.pop(name, None)
        self.assertEqual(cli.checked_loaded_sources(files, before), before)


if __name__ == "__main__":
    unittest.main()
