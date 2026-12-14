"""Actual HIA frame, plan and buffer refusals for the bounded leaf producer."""
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import platform
import struct
import tempfile
import unittest

from hepta import hia_scalar_leaf_protocol as wire

ROOT = Path(__file__).resolve().parents[1]


def frame(records=(), returned=0, name=b"leaf", incoming=8):
    return (struct.pack("<8Q", wire.MAGIC, 1, len(records), returned, len(name),
                        incoming, 0, 0)
            + b"".join(struct.pack("<8Q", *record) for record in records) + name)


def changed(raw, word, value):
    result = bytearray(raw)
    struct.pack_into("<Q", result, word * 8, value)
    return bytes(result)


class NativeScalarLeafAuthorSourceTests(unittest.TestCase):
    def test_committed_author_source_fits_unchanged_native_compiler_limits(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_scalar_leaf_native import document, SOURCE_PATH
        value = document()
        self.assertEqual(SOURCE_PATH.read_bytes(), render_assembly(value).encode())
        self.assertLessEqual(len(value["functions"]), 128)
        self.assertLessEqual(sum(len(f["blocks"]) for f in value["functions"]), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in value["functions"]
                                 for b in f["blocks"]), 8192)
        for function in value["functions"]:
            self.assertLessEqual(len(function["blocks"]), 256, function["name"])
            definitions = [p["name"] for b in function["blocks"] for p in b["params"]]
            definitions += [p["name"] for b in function["blocks"] for op in b["ops"]
                            for p in op["out"]]
            self.assertLess(max(int(name[1:]) for name in definitions), 2048)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower()
                     in {"x86_64", "amd64"}, "Linux x86-64 is required")
class NativeScalarLeafFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_scalar_leaf_native import build_component
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        cold = os.environ.get("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT")
        if not cold:
            raise ValueError("a matching HEPTA_HIA_SOURCE_BUILD_COLD_REPORT is required")
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-frame-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        outer = json.loads(Path(cold).read_bytes())
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        manifest = build_component(cls.root / "producer", compiler, Path(cold), kind="producer")
        metadata = json.loads(manifest.read_bytes())
        if (metadata.get("schema") != "hepta.hia.native-leaf-component-build.v1"
                or metadata.get("component") != "producer"):
            raise AssertionError("the frame consumer requires an explicit producer component receipt")
        image = (manifest.parent / "leaf-producer-flat.image.bin").read_bytes()
        cls.native = NativeHiaJsonImage(image, metadata["image_sha256"])
        cls.image_sha256 = sha256(image).hexdigest()
        cls.manifest = manifest

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "native"):
            cls.native._entry = None
            cls.native._mapping.close()

    def observe(self, raw, *, capacity=wire.OUTPUT_BYTES, workspace=wire.WORKSPACE_BYTES):
        source = ctypes.create_string_buffer(raw, max(1, len(raw)) + 64)
        output = ctypes.create_string_buffer(bytes([0xa5]) * (capacity + 64), capacity + 64)
        scratch = ctypes.create_string_buffer(bytes([0x5a]) * (workspace + 64), workspace + 64)
        source_before, output_before, scratch_before = bytes(source), bytes(output), bytes(scratch)
        result = self.native._entry(source, len(raw), output, capacity, scratch, workspace)
        self.assertEqual(bytes(source), source_before)
        self.assertEqual(bytes(output)[capacity:], output_before[capacity:])
        self.assertEqual(bytes(scratch)[min(workspace, wire.WORKSPACE_BYTES):],
                         scratch_before[min(workspace, wire.WORKSPACE_BYTES):])
        if result in (wire.BAD, wire.ABI):
            self.assertEqual(bytes(output), output_before)
            if result == wire.ABI:
                self.assertEqual(bytes(scratch), scratch_before)
        else:
            self.assertGreaterEqual(result, 64)
            self.assertLessEqual(result, min(capacity, wire.OUTPUT_BYTES))
            self.assertEqual(bytes(output)[result:], output_before[result:])
        return result, bytes(output)[:min(result, capacity)]

    def reject(self, raw, expected=wire.BAD, **limits):
        result, _ = self.observe(raw, **limits)
        self.assertEqual(result, expected)

    def test_native_identity_and_larger_private_buffers_preserve_tails(self):
        first, expected = self.observe(frame())
        self.assertEqual(expected[:6], b"\x7fELF\x02\x01")
        for capacity, workspace in ((4097, 4097), (8192, 8192)):
            with self.subTest(capacity=capacity, workspace=workspace):
                result, data = self.observe(frame(), capacity=capacity, workspace=workspace)
                self.assertEqual((result, data), (first, expected))

    def test_undersized_buffers_refuse_before_frame_or_output_effects(self):
        for capacity, workspace in ((0, 4096), (4095, 4096), (4096, 0),
                                    (4096, 4095), (4095, 4095)):
            with self.subTest(capacity=capacity, workspace=workspace):
                self.reject(frame(), wire.ABI, capacity=capacity, workspace=workspace)
                self.reject(b"", wire.ABI, capacity=capacity, workspace=workspace)


    def test_header_inventory_length_and_register_tags_are_closed(self):
        good = frame()
        cases = [good[:n] for n in (0, 1, 7, 63, 64, 67)]
        cases += [good + b"\0", b"x" * (wire.MAX_FRAME + 1)]
        cases += [changed(good, word, value) for word, value in
                  ((0, 0), (1, 0), (1, 2), (2, 65), (2, 2**64 - 1),
                   (3, 1), (4, 0), (4, 193), (5, 0), (5, 7), (5, 16),
                   (6, 1), (7, 1))]
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                self.reject(raw)

    def test_native_export_names_and_loader_reserved_exports_refuse(self):
        from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
        names = [b"", b"x" * 193, b"1leaf", b".leaf", b"leaf-", b"leaf\xff", b"leaf\0"]
        names += [name.encode() for name in sorted(_RESERVED_EXPORTS)]
        for name in names:
            with self.subTest(name=name):
                self.reject(frame(name=name))
        _, admitted = self.observe(frame(name=b"_" + b"z" * 191))
        self.assertIn(b"_" + b"z" * 191 + b"\0", admitted)

    def test_operation_literals_unused_fields_and_forms_are_closed(self):
        record = (1, 9, 0, 0, 255, 0, 0, 0)
        good = frame([record], returned=1)
        _, output = self.observe(good)
        self.assertEqual(output[:6], b"\x7fELF\x02\x01")
        fields = ((0, 0), (0, 9), (1, 0), (1, 16), (2, 1), (3, 1),
                  (4, 256), (4, 2**64 - 1), (5, 1), (6, 1), (7, 1))
        for word, value in fields:
            with self.subTest(word=word, value=value):
                self.reject(changed(good, 8 + word, value))

    def test_forward_self_and_wrong_arity_value_references_refuse(self):
        add = frame([(2, 9, 0, 0, 0, 0, 0, 0)], returned=1)
        unary = frame([(8, 9, 0, 0, 0, 0, 0, 0)], returned=1)
        self.observe(add)
        self.observe(unary)
        for raw in (changed(add, 10, 1), changed(add, 10, 2**64 - 1),
                    changed(add, 11, 1), changed(add, 12, 1),
                    changed(unary, 11, 1), changed(unary, 12, 1)):
            with self.subTest(raw=raw.hex()):
                self.reject(raw)

    def test_inclusive_liveness_rejects_current_use_and_later_return_clobbers(self):
        cases = [
            # Parameter is live at operation one, including its last use.
            frame([(2, 8, 0, 0, 0, 0, 0, 0)], returned=1),
            # The old parameter is returned after a constant overwrites r8.
            frame([(1, 8, 0, 0, 5, 0, 0, 0)], returned=0),
            # A newly defined value cannot reuse its live operand's register.
            frame([(1, 9, 0, 0, 5, 0, 0, 0),
                   (8, 9, 1, 0, 0, 0, 0, 0)], returned=2),
        ]
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                self.reject(raw)
        # A parameter with no uses ends before the first definition.
        self.observe(frame([(1, 8, 0, 0, 5, 0, 0, 0)], returned=1))

    def test_native_maximum_operation_count_and_one_over(self):
        records = []
        for index in range(1, 65):
            records.append((8, 9 if index % 2 else 8, index - 1, 0, 0, 0, 0, 0))
        good = frame(records, returned=64)
        result, _ = self.observe(good)
        self.assertLess(result, wire.OUTPUT_BYTES)
        records.append((8, 9, 64, 0, 0, 0, 0, 0))
        self.reject(frame(records, returned=65))


if __name__ == "__main__":
    unittest.main()
