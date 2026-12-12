"""Actual HIA scalar packet representation with retained independent oracles.

No target code is executed. HIA Core admission and target-domain checks are
separate authorities; passing this serializer does not establish either one.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_arm64_scalar_packet_native as packet_owner
from hepta import hia_arm64_scalar_lowering_native as lower_owner
from hepta import hia_arm64_object_container_native as container_owner
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_arm64_scalar_lowering_native import (
    TARGETS, prefix_named_document, forbid_retained,
)
from tests.test_hia_arm64_object_container_native import hosted_object

COLD = "HEPTA_HIA_ARM64_SCALAR_PACKET_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_ARM64_SCALAR_PACKET_FIXTURE_EVIDENCE"


def wire(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def no_host_packet_or_json():
    stack = ExitStack()
    for target, name in (
        (lower_owner, "scalar_lowering_packet"),
        (json, "loads"), (json.JSONDecoder, "decode"),
        (json.JSONDecoder, "raw_decode"),
    ):
        stack.enter_context(patch.object(target, name,
            side_effect=AssertionError("retained packet/JSON owner entered: " + name)))
    return stack


class Arm64ScalarPacketNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise unittest.SkipTest("requires an exact matching-source cold report")
        retained = os.environ.get(EVIDENCE)
        if retained:
            cls.folder = Path(retained).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-scalar-packet-native-")
            cls.addClassCleanup(temporary.cleanup)
            cls.folder = Path(temporary.name)
        from tools.build_hia_arm64_scalar_packet import build as build_packet
        from tools.build_hia_arm64_scalar_lowering import build as build_lower
        from tools.build_hia_arm64_object_container import build as build_container
        cold_path = Path(cold)
        report = json.loads(cold_path.read_bytes())
        nested = json.loads(Path(report["nested_report"]).read_bytes())
        compiler = Path(nested["generations"][-1]["produced_image"])
        cls.packet_manifest = build_packet(cls.folder / "packet", compiler, cold_path)
        cls.lower_manifest = build_lower(cls.folder / "lowerer", compiler, cold_path)
        cls.container_manifest = build_container(cls.folder / "container", compiler, cold_path)
        cls.packet_selection = packet_owner.Arm64ScalarPacketSelection(
            str(cls.packet_manifest), sha256(cls.packet_manifest.read_bytes()).hexdigest())
        cls.lower_selection = lower_owner.Arm64ScalarLoweringSelection(
            str(cls.lower_manifest), sha256(cls.lower_manifest.read_bytes()).hexdigest())
        cls.container_selection = container_owner.Arm64ObjectContainerSelection(
            str(cls.container_manifest), sha256(cls.container_manifest.read_bytes()).hexdigest())
        cls.compiler_sha256 = sha256(compiler.read_bytes()).hexdigest()
        for selected, image, expected in (
            (cls.packet_selection, cls.packet_selection.packet, packet_owner.NativeArm64ScalarPacket),
            (cls.lower_selection, cls.lower_selection.lowering, lower_owner.NativeArm64ScalarLowering),
            (cls.container_selection, cls.container_selection.container,
             container_owner.NativeArm64ObjectContainer),
        ):
            if type(image) is not expected or not isinstance(image._entry, ctypes._CFuncPtr):
                raise AssertionError("the selected representation/byte owner is not its actual native image")
            if dict(selected.identity)["compiler_sha256"] != cls.compiler_sha256:
                raise AssertionError("the three standalone images use different compiler bytes")
        cls.write_record("selection.json", {
            "scope": "MATCHING_SOURCE_COLD_SCALAR_PACKET_REPRESENTATION",
            "packet_identity": dict(cls.packet_selection.identity),
            "lowering_identity": dict(cls.lower_selection.identity),
            "container_identity": dict(cls.container_selection.identity),
            "compiler_sha256": cls.compiler_sha256,
            "cold_report_sha256": sha256(cold_path.read_bytes()).hexdigest(),
            "semantic_Core_admission_established_by_packer": False,
            "MCP_composition_implemented": False,
            "target_native_calls": 0,
            "whole_backend_self_hosted": False,
        })

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

    def pack(self, raw):
        self.packet_selection.check()
        with no_host_packet_or_json():
            result = self.packet_selection.packet.pack_core(raw)
        self.packet_selection.check()
        return result

    def expected(self, document):
        checked = verify_program(document)
        function = checked.as_dict()["functions"][0]
        return checked, lower_owner.scalar_lowering_packet(function, function["blocks"][0])

    def test_all_eleven_original_programs_feed_both_original_native_object_owners(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        rows = fixtures()
        self.assertEqual(len(rows), 11)
        observations = []
        for row in rows:
            checked, expected = self.expected(row["document"])
            wanted = {target: hosted_object(checked, target) for target in TARGETS}
            symbol = checked.as_dict()["functions"][0]["name"]
            original = checked.canonical_bytes
            packet = self.pack(original)
            self.assertEqual(packet, expected)
            with forbid_retained(), no_host_packet_or_json():
                text, frame = self.lower_selection.lowering.lower_packet(packet)
                objects = {target: self.container_selection.container.wrap(target, symbol, text)
                           for target in TARGETS}
            for target in TARGETS:
                self.assertEqual(text, wanted[target].text_bytes)
                self.assertEqual(objects[target], wanted[target].object_bytes)
                self.assertEqual(frame, wanted[target].frame_bytes)
            (self.folder / (row["name"] + ".core")).write_bytes(original)
            (self.folder / (row["name"] + ".packet")).write_bytes(packet)
            (self.folder / (row["name"] + ".text")).write_bytes(text)
            for target_index, target in enumerate(TARGETS):
                (self.folder / (row["name"] + "-" + str(target_index) + ".o")).write_bytes(objects[target])
            observations.append({
                "program": row["name"], "canonical_core_sha256": checked.sha256,
                "input_bytes": len(original), "packet_sha256": sha256(packet).hexdigest(),
                "packet_bytes": len(packet), "text_sha256": sha256(text).hexdigest(),
                "objects": {target: sha256(data).hexdigest() for target, data in objects.items()},
                "object_bytes": {target: len(data) for target, data in objects.items()},
                "object_files": {target: row["name"] + "-" + str(i) + ".o"
                                 for i, target in enumerate(TARGETS)},
                "text_file": row["name"] + ".text", "text_bytes": len(text),
                "target_native_calls": 0,
            })
        self.lower_selection.check()
        self.container_selection.check()
        self.write_record("eleven-packets-twenty-two-objects.json", {
            "observations": observations, "packet_calls": 11, "lowering_calls": 11,
            "container_calls": 22, "retained_packet_and_byte_owners_forbidden": True,
            "semantic_admission_is_separate": True, "target_native_calls": 0,
        })

    def test_parameters_operation_counts_maximum_names_and_optional_null_loan_match(self):
        observations = []
        for typ in ("u8", "u32", "u64"):
            for count in (0, 1, 6):
                for operations in (1, 64):
                    document = scalar_document(typ, count=count, operations=operations)
                    checked, wanted = self.expected(document)
                    actual = self.pack(checked.canonical_bytes)
                    self.assertEqual(actual, wanted)
                    observations.append({"type": typ, "parameters": count, "operations": operations,
                        "packet_bytes": len(actual), "sha256": sha256(actual).hexdigest()})
            for all_arithmetic in (False, True):
                checked, wanted = self.expected(prefix_named_document(typ, all_arithmetic=all_arithmetic))
                actual = self.pack(checked.canonical_bytes)
                self.assertEqual(actual, wanted)
                self.assertEqual(len(actual), 30432)
            identity = scalar_document(typ)
            fn = identity["functions"][0]
            fn["blocks"][0]["ops"] = []
            fn["blocks"][0]["term"]["values"] = ["p0"]
            fn["return_loans"] = [None]
            identity["exports"] = [fn["name"]]
            checked, wanted = self.expected(identity)
            self.assertEqual(self.pack(checked.canonical_bytes), wanted)
        self.write_record("record-boundaries.json", {"observations": observations,
            "maximum_packet_bytes": 30432, "optional_nonloan_contract": [None],
            "native_execution_scope": "host representation owner, no target execution"})

    def test_json_decoding_uint64_words_and_decoded_identifier_bytes_remain_exact(self):
        for typ, value in (("u8", 0), ("u8", 255), ("u32", 4294967295),
                           ("u64", 18446744073709551615)):
            document = scalar_document(typ, operations=1)
            document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = value
            checked, wanted = self.expected(document)
            raw = checked.canonical_bytes
            self.assertEqual(self.pack(raw), wanted)
            escaped = raw.replace(b'"p0"', b'"\\u0070\\u0030"')
            self.assertNotEqual(escaped, raw)
            self.assertEqual(self.pack(escaped), wanted)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.pack(b'{"schema":"x","schema":"y"}')
        with self.assertRaisesRegex(ValueError, "syntax or Unicode"):
            self.pack(b'{"schema":"\xff"}')
        with self.assertRaises(OverflowError):
            self.pack(b"[" * 65 + b"0" + b"]" * 65)
        with self.assertRaises(OverflowError):
            self.pack(b"[" + b"0," * 262144 + b"0]")
        with self.assertRaises(ValueError):
            self.pack(b" " * (8 * 1024 * 1024 + 1))

    def test_refused_representation_cannot_reuse_a_previous_success(self):
        original = scalar_document("u64", operations=1)
        checked, expected = self.expected(original)
        self.assertEqual(self.pack(checked.canonical_bytes), expected)
        changes = [
            lambda d: d.update(schema="hepta.hia.program.v7"),
            lambda d: d.update(extra="not a Core field"),
            lambda d: d["functions"].append(deepcopy(d["functions"][0])),
            lambda d: d["functions"][0]["effects"].append("read"),
            lambda d: d["functions"][0].update(return_loans={}),
            lambda d: d["functions"][0]["params"][0].update(name="other"),
            lambda d: d["functions"][0]["blocks"][0]["params"][0].update(name="非ASCII"),
            lambda d: d["functions"][0]["blocks"][0]["ops"][0]["attrs"].update(value=1 << 64),
            lambda d: d["functions"][0]["blocks"][0]["ops"][0]["attrs"].update(value=-1),
            lambda d: d["functions"][0]["blocks"][0]["ops"][0]["attrs"].update(value=True),
            lambda d: d["functions"][0]["blocks"][0]["ops"][0]["out"][0].update(type="i64"),
            lambda d: d["functions"][0]["blocks"][0]["ops"][0]["args"].append("p0"),
        ]
        for index, change in enumerate(changes):
            document = deepcopy(original)
            change(document)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                self.pack(wire(document))
            self.assertEqual(self.pack(checked.canonical_bytes), expected)

    def test_serializer_does_not_substitute_for_Core_or_independent_lowerer_admission(self):
        document = scalar_document("u8", operations=1)
        document["functions"][0]["blocks"][0]["term"]["values"] = ["undefined"]
        with self.assertRaises(ValueError):
            verify_program(document)
        packet = self.pack(wire(document))
        with self.assertRaisesRegex(ValueError, "outside the closed profile"):
            self.lower_selection.lowering.lower_packet(packet)
        self.write_record("separate-authority.json", {
            "valid_representation_was_not_semantic_Core_admission": True,
            "independent_lowerer_refused_undefined_return": True,
            "target_native_calls": 0,
        })

    def test_output_bound_and_manifest_drift_are_refused_without_claiming_a_packet(self):
        checked, expected = self.expected(scalar_document("u8", operations=1))
        raw = checked.canonical_bytes
        source = ctypes.create_string_buffer(raw, len(raw))
        output = ctypes.create_string_buffer(b"\xa5" * 128, 128)
        workspace = ctypes.create_string_buffer(b"\x5a" * 128, 128)
        status = self.packet_selection.packet._entry(source, len(raw), output, 128, workspace, 128)
        self.assertEqual(status, 0xfffffffd)
        self.assertEqual(output.raw, b"\xa5" * 128)
        self.assertEqual(workspace.raw, b"\x5a" * 128)
        self.assertEqual(source.raw, raw)
        original = json.loads(self.packet_manifest.read_bytes())
        original["image_path"] = str((self.packet_manifest.parent / original["image_path"]).resolve(strict=True))
        copied = self.folder / "copied-packet-manifest.json"
        copied.write_bytes(wire(original))
        copied.chmod(0o600)
        selected = packet_owner.Arm64ScalarPacketSelection(str(copied), sha256(copied.read_bytes()).hexdigest())
        self.assertEqual(selected.packet.pack_core(raw), expected)
        copied.write_bytes(copied.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "selected file changed"):
            selected.check()


if __name__ == "__main__":
    unittest.main()
