"""HIA-owned finite scalar lowering controls; no ARM target code is executed.

The independent Core VM and hosted object producers are comparison oracles.
Actual native tests require explicit matching-cold or development manifests.
All original names reach HIA; retained instruction and SSA owners are forbidden
during the candidate observations.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_native_lowering as candidate
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_arm64_scalar_native as encoding_api
from hepta import hia_arm64_scalar_native_object as previous_api
from hepta import hia_arm64_encoding_native as previous_encoding
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_arm64_object_container_native import (
    hosted_object, forbid_retained as forbid_retained_bytes,
)

DEVELOPMENT = "HEPTA_HIA_ARM64_SCALAR_LOWERING_DEVELOPMENT_SELECTION"
COLD = "HEPTA_HIA_ARM64_SCALAR_LOWERING_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_ARM64_SCALAR_LOWERING_FIXTURE_EVIDENCE"
TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
OUTPUT_BYTES = 2480
WORKSPACE_BYTES = 8


def packet_for(document):
    checked = verify_program(document)
    function = checked.as_dict()["functions"][0]
    return lowering.scalar_lowering_packet(function, function["blocks"][0])


def forbid_retained():
    stack = ExitStack()
    stack.enter_context(forbid_retained_bytes())
    for module, name in [
        (encoding_api, "_lower_with_encoding"),
        (previous_api, "_lower_with_encoding"),
        (previous_encoding.NativeArm64Encoding, "encode"),
    ]:
        stack.enter_context(patch.object(
            module, name, side_effect=AssertionError("retained scalar owner entered: " + name)))
    return stack


def prefix_named_document(typ="u8", *, count=6, operations=64, all_arithmetic=False):
    document = scalar_document(typ, count=count, operations=operations)
    function = document["functions"][0]
    block = function["blocks"][0]
    if all_arithmetic:
        block["ops"][0] = {"op": "int.add.wrap", "args": ["p0", "p1"],
                            "out": block["ops"][0]["out"], "attrs": {}}
    values = list(block["params"]) + [op["out"][0] for op in block["ops"]]
    names = {value["name"]: "n" * 126 + str(i).zfill(2)
             for i, value in enumerate(values)}
    for parameter in function["params"]:
        parameter["name"] = names[parameter["name"]]
    for parameter in block["params"]:
        parameter["name"] = names[parameter["name"]]
    for operation in block["ops"]:
        operation["out"][0]["name"] = names[operation["out"][0]["name"]]
        operation["args"] = [names[name] for name in operation["args"]]
    block["term"]["values"] = [names[name] for name in block["term"]["values"]]
    return document


def refusal_packets():
    original = packet_for(scalar_document("u8", count=2, operations=4))
    rows = []
    def word(label, offset, value):
        data = bytearray(original)
        struct.pack_into("<Q", data, offset, value)
        rows.append((label, bytes(data)))
    def name(label, index, slot, raw):
        data = bytearray(original)
        base = 192 + 432 * index
        struct.pack_into("<Q", data, base + (24, 32, 40)[slot], len(raw))
        start = base + (48, 176, 304)[slot]
        data[start:start + 128] = raw.ljust(128, b"\0")
        rows.append((label, bytes(data)))
    for offset, values in [
        (0, [lowering.MAGIC ^ (1 << 63)]),
        (8, [7, (1 << 32) + 2, (1 << 64) - 1]),
        (16, [65, (1 << 32) + 4]),
        (24, [9, (1 << 32) + 8]),
        (32, [0, 129, (1 << 32) + 2]),
        (40, [1 << 63]), (48, [1]), (56, [1 << 63]),
        (192, [1]), (192 + 8, [9, (1 << 32) + 8]),
        (192 + 432 * 2, [0, 5, (1 << 32) + 1]),
        (192 + 432 * 2 + 16, [256, (1 << 64) - 1]),
        (192 + 432 * 3 + 16, [1]),
        (192 + 24, [0, 129, (1 << 32) + 2]),
    ]:
        for value in values:
            word("word-" + str(offset) + "-" + str(value), offset, value)
    name("duplicate-definition", 3, 0, b"p0")
    name("forward-use", 3, 1, b"v2")
    name("unknown-use", 3, 2, b"missing")
    name("empty-arithmetic-use", 3, 1, b"")
    name("parameter-has-operand", 0, 1, b"p1")
    name("constant-has-operand", 2, 2, b"p0")
    name("invalid-first-name-character", 0, 0, b"0x")
    name("invalid-name-character", 0, 0, b"p/")
    word("operand-width-mismatch", 192 + 8, 32)
    word("return-width-mismatch", 24, 32)
    for label, offset in [("return-padding", 191), ("result-padding", 192 + 175),
                          ("empty-operand-padding", 192 + 303),
                          ("last-record-padding", len(original) - 1)]:
        data = bytearray(original)
        data[offset] = 255
        rows.append((label, bytes(data)))
    rows.extend([("empty", b""), ("short-header", original[:191]),
                 ("truncated", original[:-1]), ("trailing", original + b"\0")])
    return rows


class Arm64ScalarLoweringSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(lowering.SOURCE.read_bytes())
        cls.function = cls.program.as_dict()["functions"][0]

    def vm_packet(self, data, *, output_size=OUTPUT_BYTES, workspace_size=WORKSPACE_BYTES):
        owners = [_Owner(-1, bytearray(data)),
                  _Owner(-2, bytearray(b"\xa5" * output_size)),
                  _Owner(-3, bytearray(b"\x5a" * workspace_size))]
        machine = _Machine(self.program, 4_000_000, 16 << 20, None, 128)
        status = machine.invoke(self.function, [_View(owners[0], False),
            _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), data)
        self.assertEqual(machine.resources()["live_owners"], 0)
        self.assertEqual(machine.resources()["live_local_loans"], 0)
        return status, bytes(owners[1].data), bytes(owners[2].data)

    def test_standalone_hia_roundtrip_and_independent_vm_text(self):
        rendered = render_assembly(self.program.as_dict())
        self.assertEqual(assemble_program(rendered.encode()).canonical_bytes,
                         self.program.canonical_bytes)
        for typ, count, operations in [("u8", 2, 4), ("u32", 0, 1), ("u64", 2, 4)]:
            document = scalar_document(typ, count=count, operations=operations)
            wanted = hosted_object(verify_program(document), TARGETS[1])
            status, output, workspace = self.vm_packet(packet_for(document))
            self.assertEqual(status, 0)
            self.assertEqual(output, struct.pack("<2Q", len(wanted.text_bytes), wanted.frame_bytes)
                             + wanted.text_bytes + b"\xa5" * (2464 - len(wanted.text_bytes)))
            self.assertEqual(workspace, struct.pack("<Q", 16 + len(wanted.text_bytes)))

    def test_complete_packet_refusals_leave_output_and_workspace_untouched(self):
        for label, data in refusal_packets():
            with self.subTest(case=label):
                status, output, workspace = self.vm_packet(data)
                self.assertEqual(status, lowering.ABI_REFUSAL)
                self.assertEqual(output, b"\xa5" * OUTPUT_BYTES)
                self.assertEqual(workspace, b"\x5a" * WORKSPACE_BYTES)

    def test_exact_output_and_workspace_bounds_precede_writes(self):
        data = packet_for(scalar_document())
        for output_size, workspace_size in [(0, 8), (2479, 8), (2481, 8),
                                             (2480, 0), (2480, 7), (2480, 9)]:
            with self.subTest(sizes=(output_size, workspace_size)):
                status, output, workspace = self.vm_packet(
                    data, output_size=output_size, workspace_size=workspace_size)
                self.assertEqual(status, lowering.ABI_REFUSAL)
                self.assertEqual(output, b"\xa5" * output_size)
                self.assertEqual(workspace, b"\x5a" * workspace_size)

    def test_bridge_refuses_invalid_output_contracts(self):
        data = packet_for(scalar_document())
        def faulty(length, frame, *, cursor_delta=0, tail=False,
                   status=0, change_source=False):
            def entry(source, size, output, output_size, workspace, workspace_size):
                raw = bytearray(b"\xa5" * output_size)
                struct.pack_into("<2Q", raw, 0, length, frame)
                raw[16:16 + min(length, 2464)] = b"\0" * min(length, 2464)
                if tail:
                    raw[-1] ^= 1
                if change_source:
                    original = ctypes.string_at(source, size)
                    ctypes.memmove(source, bytes([original[0] ^ 1]) + original[1:], size)
                ctypes.memmove(output, bytes(raw), len(raw))
                ctypes.memmove(workspace, struct.pack("<Q", 16 + length + cursor_delta), 8)
                return status
            return entry
        for length, frame, options in [
            (0, 16, {}), (2468, 16, {}), (3, 16, {}),
            (32, 0, {}), (32, 17, {}), (32, 576, {}),
            (32, 16, {"cursor_delta": 1}), (32, 16, {"tail": True}),
            (32, 16, {"status": lowering.ABI_REFUSAL}),
            (32, 16, {"status": 1}), (32, 16, {"change_source": True}),
        ]:
            owner = lowering.NativeArm64ScalarLowering.__new__(lowering.NativeArm64ScalarLowering)
            owner._entry = faulty(length, frame, **options)
            with self.subTest(length=length, frame=frame, options=options), \
                    self.assertRaises(RuntimeError):
                owner.lower_packet(data)

    def test_scope_and_discovery_keep_hosted_admission_and_native_lowering_separate(self):
        options = {"target": TARGETS[1], "lowering_manifest": "/not-selected/lowering",
                   "lowering_manifest_sha256": "a" * 64, "container_manifest": "/not-selected/container",
                   "container_manifest_sha256": "b" * 64}
        program = verify_program(scalar_document())
        with patch.object(candidate, "Arm64ScalarLoweringSelection",
                          side_effect=AssertionError("invalid scope entered lowering")) as lower, \
             patch.object(candidate, "Arm64ObjectContainerSelection",
                          side_effect=AssertionError("invalid scope entered container")) as wrap:
            for document in [scalar_document(count=7), scalar_document(operations=65)]:
                with self.assertRaises(candidate.Arm64NativeLoweringRejected):
                    candidate.emit_arm64_scalar_object_with_native_lowering(
                        verify_program(document), **options)
            for change in [{"target": "aarch64-linux-gnu"}, {"machine_plan": {}},
                           {"foreign_buffer_exports": [("entry", 8)]}]:
                with self.assertRaises(candidate.Arm64NativeLoweringRejected):
                    candidate.emit_arm64_scalar_object_with_native_lowering(
                        program, **dict(options, **change))
            with patch.dict(os.environ, {"HEPTA_HIA_CORE_PARSER_MANIFEST": "/unselected"}):
                with self.assertRaises(candidate.Arm64NativeLoweringRejected):
                    candidate.emit_arm64_scalar_object_with_native_lowering(program, **options)
            lower.assert_not_called()
            wrap.assert_not_called()
        for target in TARGETS:
            profile = candidate.arm64_scalar_native_lowering_profile(target)
            self.assertEqual(profile["core_admission_owner"], "hosted-python")
            self.assertEqual(profile["core_packet_marshalling_owner"], "hosted-python")
            for field in ["ssa_name_resolution_owner", "stack_slot_owner", "frame_layout_owner",
                          "instruction_traversal_owner", "instruction_encoding_owner", "object_container_owner"]:
                self.assertEqual(profile[field], "HIA")
            for field in ["whole_backend_self_hosted", "arm_hosted_compiler",
                          "target_execution_established", "backend_refinement_proved"]:
                self.assertIs(profile[field], False)

    def test_official_cold_admission_precedes_build_output_creation(self):
        from tools.build_hia_arm64_scalar_lowering import build
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / "compiler", root / "cold.json"
            compiler.write_bytes(b"explicitly-unqualified")
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                build(root / "not-created" / "image", compiler, cold)
            self.assertFalse((root / "not-created").exists())

    def test_publication_rejects_symlink_ancestor_before_mkdir_or_native_selection(self):
        from tests.test_hia_arm64_scalar import scalar_document
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            outside = root / 'outside'
            outside.mkdir()
            alias = root / 'alias'
            alias.symlink_to(outside, target_is_directory=True)
            target = alias / 'must-not-exist' / 'image.o'
            with patch.object(candidate, 'Arm64ScalarLoweringSelection',
                    side_effect=AssertionError('invalid parent entered encoder')), \
                 patch.object(candidate, 'Arm64ObjectContainerSelection',
                    side_effect=AssertionError('invalid parent entered container')), \
                 self.assertRaisesRegex(candidate.Arm64NativeLoweringRejected, 'symlink'):
                candidate.build_arm64_scalar_object_with_native_lowering(
                    scalar_document(), target, target=TARGETS[1],
                    lowering_manifest='/unselected/encoding', lowering_manifest_sha256='a' * 64,
                    container_manifest='/unselected/container', container_manifest_sha256='b' * 64)
            self.assertFalse((outside / 'must-not-exist').exists())


class Arm64ScalarLoweringNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        development, cold = os.environ.get(DEVELOPMENT), os.environ.get(COLD)
        if development and cold:
            raise AssertionError('development inputs cannot override a requested matching cold report')
        if not development and not cold:
            raise unittest.SkipTest('requires explicit current cold report or development owner pair')
        retained._require_hosted_selection()
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-arm64-lowering-native-')
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        if cold:
            from tools.build_hia_arm64_scalar_lowering import build as build_lowering
            from tools.build_hia_arm64_object_container import build as build_container
            report = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(report['nested_report']).read_bytes())
            compiler = Path(nested['generations'][-1]['produced_image'])
            cls.lowering_manifest = build_lowering(cls.folder / 'qualified-lowering', compiler, Path(cold))
            cls.container_manifest = build_container(cls.folder / 'qualified-container', compiler, Path(cold))
            cls.scope = 'MATCHING_SOURCE_COLD_BUILD'
        else:
            selection = json.loads(Path(development).read_bytes())
            if (type(selection) is not dict or set(selection) != {'lowering_manifest', 'container_manifest'}
                    or any(type(path) is not str for path in selection.values())):
                raise AssertionError('development selection requires exactly two explicit manifest paths')
            cls.lowering_manifest = Path(selection['lowering_manifest']).resolve(strict=True)
            cls.container_manifest = Path(selection['container_manifest']).resolve(strict=True)
            cls.scope = 'EXPLICIT_DEVELOPMENT_ONLY'
        cls.lowering_pin = sha256(cls.lowering_manifest.read_bytes()).hexdigest()
        cls.container_pin = sha256(cls.container_manifest.read_bytes()).hexdigest()
        cls.lowering_selection = lowering.Arm64ScalarLoweringSelection(str(cls.lowering_manifest), cls.lowering_pin)
        cls.container_selection = container.Arm64ObjectContainerSelection(str(cls.container_manifest), cls.container_pin)
        cls.lowering_native = cls.lowering_selection.lowering
        cls.container_native = cls.container_selection.container
        if type(cls.lowering_native) is not lowering.NativeArm64ScalarLowering:
            raise AssertionError('selected lowering image has the wrong actual native owner type')
        if type(cls.container_native) is not container.NativeArm64ObjectContainer:
            raise AssertionError('selected container image has the wrong actual native owner type')
        if dict(cls.lowering_selection.identity)['compiler_sha256'] != dict(cls.container_selection.identity)['compiler_sha256']:
            raise AssertionError('both native owners must originate from identical compiler bytes')
        cls.write_record('selection.json', {'scope': cls.scope,
            'lowering_identity': dict(cls.lowering_selection.identity),
            'container_identity': dict(cls.container_selection.identity),
            'host_native_image': 'linux-x86_64-lp64', 'target_native_calls': 0,
            'whole_backend_self_hosted': False, 'arm_machine_refinement_proved': False})

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')

    def options(self, target):
        return {'target': target,
                'lowering_manifest': str(self.lowering_manifest), 'lowering_manifest_sha256': self.lowering_pin,
                'container_manifest': str(self.container_manifest), 'container_manifest_sha256': self.container_pin}

    def test_actual_whole_function_image_and_complete_refusal_boundary(self):
        self.assertIsInstance(self.lowering_native._entry, ctypes._CFuncPtr)
        self.assertIsInstance(self.container_native._entry, ctypes._CFuncPtr)
        document = scalar_document("u64", count=0, operations=1)
        wanted = hosted_object(verify_program(document), TARGETS[1])
        with forbid_retained():
            text, frame = self.lowering_native.lower_packet(packet_for(document))
        self.assertEqual(text, wanted.text_bytes)
        self.assertEqual(frame, wanted.frame_bytes)
        directory = self.folder / "raw-packet-controls"
        directory.mkdir()
        observations = []
        for index, (label, data) in enumerate(refusal_packets()):
            source = ctypes.create_string_buffer(data, len(data))
            output = ctypes.create_string_buffer(b"\xa5" * OUTPUT_BYTES, OUTPUT_BYTES)
            workspace = ctypes.create_string_buffer(b"\x5a" * WORKSPACE_BYTES, WORKSPACE_BYTES)
            status = self.lowering_native._entry(
                source, len(data), output, OUTPUT_BYTES, workspace, WORKSPACE_BYTES)
            (directory / (str(index) + ".packet")).write_bytes(data)
            self.assertEqual(status, lowering.ABI_REFUSAL, label)
            self.assertEqual(source.raw, data, label)
            self.assertEqual(output.raw, b"\xa5" * OUTPUT_BYTES, label)
            self.assertEqual(workspace.raw, b"\x5a" * WORKSPACE_BYTES, label)
            observations.append({"case": label, "status": status,
                "packet_sha256": sha256(data).hexdigest(), "source_unchanged": True,
                "output_unchanged": True, "workspace_unchanged": True})
        valid = packet_for(document)
        for output_size, workspace_size in [(0, 8), (2479, 8), (2481, 8),
                                            (2480, 0), (2480, 7), (2480, 9)]:
            source = ctypes.create_string_buffer(valid, len(valid))
            output = ctypes.create_string_buffer(b"\xa5" * output_size, output_size)
            workspace = ctypes.create_string_buffer(b"\x5a" * workspace_size, workspace_size)
            status = self.lowering_native._entry(
                source, len(valid), output, output_size, workspace, workspace_size)
            self.assertEqual(status, lowering.ABI_REFUSAL)
            self.assertEqual(source.raw, valid)
            self.assertEqual(output.raw, b"\xa5" * output_size)
            self.assertEqual(workspace.raw, b"\x5a" * workspace_size)
            observations.append({"output_size": output_size, "workspace_size": workspace_size,
                "status": status, "source_unchanged": True, "output_unchanged": True,
                "workspace_unchanged": True})
        self.write_record("native-refusal-controls.json",
            {"scope": self.scope, "observations": observations, "target_native_calls": 0})

    def test_eleven_programs_make_twenty_two_objects_with_one_hia_lowering_call_each(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
        workload, frozen = fixtures(), fixture_files()
        self.assertEqual(len(workload), 11)
        self.assertEqual(len(frozen), 22)
        expected = {(row["name"], target): hosted_object(verify_program(row["document"]), target)
                    for row in workload for target in TARGETS}
        directory = self.folder / "fixture-objects"
        inputs = self.folder / "original-fixtures"
        directory.mkdir()
        inputs.mkdir()
        for name, raw in frozen.items():
            (inputs / name).write_bytes(raw)
        packets, wraps = [], Counter()
        lower_call = lowering.NativeArm64ScalarLowering.lower_packet
        wrap_call = container.NativeArm64ObjectContainer.wrap
        def observed_lower(owner, packet):
            result = lower_call(owner, packet)
            packets.append(sha256(packet).hexdigest())
            return result
        def observed_wrap(owner, target, symbol, text):
            result = wrap_call(owner, target, symbol, text)
            wraps[target] += 1
            return result
        observations = []
        with forbid_retained(), \
             patch.object(lowering.NativeArm64ScalarLowering, "lower_packet", observed_lower), \
             patch.object(container.NativeArm64ObjectContainer, "wrap", observed_wrap):
            for row in workload:
                for index, target in enumerate(TARGETS):
                    path = directory / (row["name"] + "-" + str(index) + ".o")
                    receipt = candidate.build_arm64_scalar_object_with_native_lowering(
                        row["document"], path, **self.options(target))
                    wanted = expected[row["name"], target]
                    self.assertEqual(path.read_bytes(), wanted.object_bytes)
                    self.assertEqual(receipt["text_sha256"], sha256(wanted.text_bytes).hexdigest())
                    self.assertEqual(receipt["core_sha256"], wanted.core_sha256)
                    self.assertEqual(receipt["frame_bytes"], wanted.frame_bytes)
                    self.assertEqual(receipt["lowering_identity"], dict(self.lowering_selection.identity))
                    self.assertEqual(receipt["container_identity"], dict(self.container_selection.identity))
                    for field in ["ssa_name_resolution_owner", "stack_slot_owner",
                                  "frame_layout_owner", "instruction_traversal_owner",
                                  "instruction_encoding_owner", "object_container_owner"]:
                        self.assertEqual(receipt[field], "HIA")
                    for field in ["whole_backend_self_hosted", "target_execution_established",
                                  "backend_refinement_proved", "fallback_used"]:
                        self.assertIs(receipt[field], False)
                    self.assertTrue(receipt["native_owners_share_compiler_sha256"])
                    observations.append({"program": row["name"], "target": target,
                        "artifact_sha256": sha256(path.read_bytes()).hexdigest(), "receipt": receipt})
                    self.write_record("twenty-two-native-lowered-objects.json", {
                        "scope": self.scope, "observations": observations,
                        "whole_function_native_calls": len(packets),
                        "packet_sha256": packets, "container_calls": dict(wraps),
                        "retained_ssa_encoding_and_containers_forbidden": True,
                        "target_native_calls": 0})
        self.assertEqual(len(packets), 22)
        self.assertEqual(wraps, Counter({target: 11 for target in TARGETS}))
        self.lowering_selection.check()
        self.container_selection.check()

    def test_maximum_names_slots_and_text_match_both_independent_objects(self):
        observations = []
        for typ in ("u8", "u32", "u64"):
            document = prefix_named_document(typ, all_arithmetic=True)
            program = verify_program(document)
            packet = packet_for(document)
            self.assertEqual(len(packet), 30432)
            wanted = {target: hosted_object(program, target) for target in TARGETS}
            for index in range(70):
                base = 192 + 432 * index
                self.assertEqual(struct.unpack_from("<Q", packet, base + 24)[0], 128)
                self.assertEqual(packet[base + 48:base + 176],
                                 ("n" * 126 + str(index).zfill(2)).encode("ascii"))
            with forbid_retained():
                for index, target in enumerate(TARGETS):
                    image = candidate.emit_arm64_scalar_object_with_native_lowering(
                        program, **self.options(target))
                    self.assertEqual(image.object_bytes, wanted[target].object_bytes)
                    self.assertEqual(image.text_bytes, wanted[target].text_bytes)
                    self.assertEqual(image.frame_bytes, 560)
                    if typ != "u64":
                        self.assertEqual(len(image.text_bytes), 2464)
                    self.assertLessEqual(len(image.text_bytes), 2464)
                    self.assertLessEqual(len(image.object_bytes), 4096)
                    (self.folder / ("maximum-" + typ + "-" + str(index) + ".o")).write_bytes(image.object_bytes)
                    observations.append({"type": typ, "target": target,
                        "text_bytes": len(image.text_bytes), "frame_bytes": image.frame_bytes,
                        "packet_sha256": sha256(packet).hexdigest(), "object_sha256": image.sha256})
        self.write_record("maximum-original-name-and-frame.json", {
            "scope": self.scope, "observations": observations,
            "original_names_bytes": 128, "defined_values": 70,
            "target_native_calls": 0})

    def test_lowerer_manifest_source_image_and_warm_selection_remain_bound(self):
        directory = self.folder / "lowering-custody-controls"
        directory.mkdir()
        original_source = lowering.SOURCE.read_bytes()
        private_source = directory / "lowering.hepta"
        private_source.write_bytes(original_source)
        with patch.object(lowering, "SOURCE", private_source):
            selected = lowering.Arm64ScalarLoweringSelection(
                str(self.lowering_manifest), self.lowering_pin)
            private_source.write_bytes(original_source + b"\n")
            with self.assertRaisesRegex(ValueError, "selected file changed"):
                selected.check()
            with self.assertRaisesRegex(ValueError, "source identity mismatch"):
                lowering.installed_arm64_scalar_lowering(str(self.lowering_manifest))
            private_source.unlink()
            with self.assertRaises(FileNotFoundError):
                lowering.installed_arm64_scalar_lowering(str(self.lowering_manifest))
            private_source.write_bytes(original_source)
        value = json.loads(self.lowering_manifest.read_bytes())
        original_image = (self.lowering_manifest.parent / value["image_path"]).read_bytes()
        image = directory / "lowering.image.bin"
        image.write_bytes(original_image)
        value["image_path"] = str(image)
        manifest = directory / "manifest.json"
        manifest.write_text(json.dumps(value, sort_keys=True))
        pin = sha256(manifest.read_bytes()).hexdigest()
        selected = lowering.Arm64ScalarLoweringSelection(str(manifest), pin)
        image.write_bytes(original_image + b"\0")
        with self.assertRaisesRegex(ValueError, "selected file changed"):
            selected.check()
        with self.assertRaisesRegex(ValueError, "image identity mismatch"):
            lowering.Arm64ScalarLoweringSelection(str(manifest), pin)
        image.write_bytes(original_image)
        selected = lowering.Arm64ScalarLoweringSelection(str(manifest), pin)
        manifest.write_bytes(manifest.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "selected file changed"):
            selected.check()
        with self.assertRaisesRegex(ValueError, "manifest identity mismatch"):
            lowering.Arm64ScalarLoweringSelection(str(manifest), pin)
        self.lowering_selection.check()
        self.write_record("lowering-custody-controls.json", {
            "scope": self.scope, "original_source_sha256": sha256(original_source).hexdigest(),
            "original_image_sha256": sha256(original_image).hexdigest(),
            "warm_source_image_and_manifest_identity_refused": True, "target_native_calls": 0})

    def test_manifest_source_image_drift_and_cross_compiler_pairs_are_refused(self):
        from tests.test_hia_arm64_scalar import scalar_document
        program = verify_program(scalar_document())
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            container.Arm64ObjectContainerSelection(str(self.container_manifest), '0' * 64)
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            candidate.emit_arm64_scalar_object_with_native_lowering(
                program, **dict(self.options(TARGETS[1]), lowering_manifest_sha256='0' * 64))
        directory = self.folder / 'private-drift-controls'
        directory.mkdir()
        raw_source = container.SOURCE.read_bytes()
        source = directory / 'container.hepta'
        source.write_bytes(raw_source)
        with patch.object(container, 'SOURCE', source):
            selected = container.Arm64ObjectContainerSelection(str(self.container_manifest), self.container_pin)
            source.write_bytes(raw_source + b'\n')
            with self.assertRaisesRegex(ValueError, 'selected file changed'):
                selected.check()
            with self.assertRaisesRegex(ValueError, 'source identity mismatch'):
                container.installed_arm64_object_container(str(self.container_manifest))
            source.unlink()
            with self.assertRaises(FileNotFoundError):
                container.installed_arm64_object_container(str(self.container_manifest))
            source.write_bytes(raw_source)
        value = json.loads(self.container_manifest.read_bytes())
        original_image = (self.container_manifest.parent / value['image_path']).read_bytes()
        image = directory / 'container.image.bin'
        image.write_bytes(original_image)
        value['image_path'] = str(image)
        manifest = directory / 'container-manifest.json'
        manifest.write_text(json.dumps(value, sort_keys=True))
        pin = sha256(manifest.read_bytes()).hexdigest()
        selected = container.Arm64ObjectContainerSelection(str(manifest), pin)
        image.write_bytes(original_image + b'\0')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'image identity mismatch'):
            container.Arm64ObjectContainerSelection(str(manifest), pin)
        image.write_bytes(original_image)
        selected = container.Arm64ObjectContainerSelection(str(manifest), pin)
        manifest.write_bytes(manifest.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'selected file changed'):
            selected.check()
        with self.assertRaisesRegex(ValueError, 'manifest identity mismatch'):
            container.Arm64ObjectContainerSelection(str(manifest), pin)
        value['compiler_sha256'] = ('0' if value['compiler_sha256'] != '0' * 64 else '1') * 64
        mismatch = directory / 'different-compiler.json'
        mismatch.write_text(json.dumps(value, sort_keys=True))
        with patch.object(lowering.NativeArm64ScalarLowering, 'lower_packet',
                side_effect=AssertionError('mismatched compiler entered encoder')) as lower_call, \
             patch.object(container.NativeArm64ObjectContainer, 'wrap',
                side_effect=AssertionError('mismatched compiler entered container')) as wrap, \
             self.assertRaisesRegex(candidate.Arm64NativeLoweringRejected, 'same compiler'):
            candidate.emit_arm64_scalar_object_with_native_lowering(program,
                **dict(self.options(TARGETS[1]), container_manifest=str(mismatch),
                       container_manifest_sha256=sha256(mismatch.read_bytes()).hexdigest()))
        lower_call.assert_not_called()
        wrap.assert_not_called()
        self.container_selection.check()
        self.lowering_selection.check()
        self.write_record('custody-and-compiler-controls.json', {'scope': self.scope,
            'manifest_pin_source_image_and_warm_custody_refused': True,
            'cross_compiler_refused_before_either_entry': True, 'target_native_calls': 0})

    def test_new_path_publication_keeps_existing_bytes_and_binds_both_owners(self):
        from tests.test_hia_arm64_scalar import scalar_document
        directory = self.folder / 'publication-control'
        directory.mkdir()
        existing = directory / 'existing.o'
        existing.write_bytes(b'preserve-existing-owned-by-test')
        with forbid_retained(), self.assertRaisesRegex(candidate.Arm64NativeLoweringRejected, 'new path'):
            candidate.build_arm64_scalar_object_with_native_lowering(
                scalar_document(), existing, **self.options(TARGETS[1]))
        self.assertEqual(existing.read_bytes(), b'preserve-existing-owned-by-test')
        fresh = directory / 'new.o'
        with forbid_retained():
            receipt = candidate.build_arm64_scalar_object_with_native_lowering(
                scalar_document(), fresh, **self.options(TARGETS[1]))
        self.assertEqual(receipt['artifact_sha256'], sha256(fresh.read_bytes()).hexdigest())
        self.assertEqual(receipt['lowering_identity'], dict(self.lowering_selection.identity))
        self.assertEqual(receipt['container_identity'], dict(self.container_selection.identity))
        self.assertTrue(receipt['source_files_stable'])
        self.assertTrue(receipt['native_owners_share_compiler_sha256'])
        self.write_record('publication-control.json', {'scope': self.scope, 'receipt': receipt,
            'existing_bytes_preserved': existing.read_bytes().hex(), 'target_native_calls': 0})

    def test_actual_sdist_wheel_install_uses_both_owners_without_authoring_fallback(self):
        from hepta import hia_agent_contract as contract
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        root = Path(__file__).resolve().parents[1]
        case = self.folder / 'installed-control'
        case.mkdir()
        source = case / 'source'
        source.mkdir()
        shutil.copytree(root / 'hepta', source / 'hepta', ignore=shutil.ignore_patterns('__pycache__'))
        resources = {'docs/' + name for name in contract.DISCOVERY_FILES}
        for group in (
            contract.NATIVE_SOURCE_FILES,
            contract.SOURCE_BUILD_FILES,
            contract.COMPILER_BUILD_FILES,
            contract.BACKEND_BUILD_FILES,
            contract.PUBLICATION_BUILD_FILES,
            contract.EMITTER_BUILD_FILES,
            contract.BYTE_WRAPPER_BUILD_FILES,
            contract.MACHINE_OBJECT_BUILD_FILES,
            contract.EXECUTION_OBSERVATION_BUILD_FILES,
            contract.CONTINUATION_BUILD_FILES,
        ):
            resources.update(group)
        if hasattr(contract, 'OBJECT_VALIDATION_FILES'):
            resources.update(contract.OBJECT_VALIDATION_FILES)
        for line in (root / 'MANIFEST.in').read_text().splitlines():
            if line.startswith('include '):
                resources.add(line.removeprefix('include ').strip())
        for name in sorted(resources | {'setup.py', 'pyproject.toml', 'MANIFEST.in'}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, destination)
        sdists, wheels, installed = case / 'sdists', case / 'wheels', case / 'installed'
        records = []
        def command(argv, label, *, env=None, cwd=case):
            try:
                result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired as error:
                (case / (label + '.stdout')).write_bytes(error.stdout or b'')
                (case / (label + '.stderr')).write_bytes(error.stderr or b'')
                records.append({'argv': argv, 'status': 'TIMEOUT', 'timeout_seconds': 120})
                (case / 'processes.json').write_text(json.dumps(records, indent=2) + '\n')
                raise
            (case / (label + '.stdout')).write_bytes(result.stdout)
            (case / (label + '.stderr')).write_bytes(result.stderr)
            records.append({'argv': argv, 'returncode': result.returncode,
                'stdout_sha256': sha256(result.stdout).hexdigest(),
                'stderr_sha256': sha256(result.stderr).hexdigest()})
            (case / 'processes.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result
        command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(sdists)], 'sdist', cwd=source)
        sdist, = sdists.glob('*.tar.gz')
        with tarfile.open(sdist, 'r:gz') as archive:
            members = archive.getmembers()
            prefix, = {m.name.split('/', 1)[0] for m in members}
            item = archive.extractfile(prefix + '/examples/hia_bootstrap/arm64_scalar_lowering.hepta')
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), lowering.SOURCE.read_bytes())
            item = archive.extractfile(prefix + '/examples/hia_bootstrap/arm64_object_container.hepta')
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), container.SOURCE.read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)], 'wheel')
        wheel, = wheels.glob('*.whl')
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        document = fixtures()[0]['document']
        expected = {target: hosted_object(verify_program(document), target).sha256 for target in TARGETS}
        inputs = case / 'inputs.json'
        inputs.write_text(json.dumps({'document': document, 'expected': expected}, sort_keys=True))
        child = r'''import ctypes,importlib.abc,json,os,sys
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1])
sys.path.insert(0,str(installed))
class NoTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='tools' or fullname.startswith('tools.'):
            raise AssertionError('installed owners imported authoring tools')
sys.meta_path.insert(0,NoTools())
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_native_lowering as candidate
from hepta import hia_arm64_scalar_native as encoding_api
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
modules=(lowering,container,candidate,encoding_api,retained,retained_android,elf,macho)
locations={module.__name__:str(Path(module.__file__).resolve()) for module in modules}
assert all(installed in Path(location).parents for location in locations.values())
assert installed in lowering.SOURCE.parents and installed in container.SOURCE.parents
def forbidden(*args,**kwargs):
    raise AssertionError('installed object called retained lowering/container')
for module,name in [
    (retained,'_ScalarA64'),(retained,'_lower_checked_scalar_a64'),
    (retained_android,'_lower_checked_scalar_a64'),
    (retained,'emit_macos_arm64_scalar_object'),(retained_android,'emit_android_arm64_scalar_object'),
    (retained,'write_macho_object'),(retained_android,'write_elf_object'),
    (encoding_api,'write_macho_object'),(encoding_api,'write_elf_object'),
    (elf,'write_elf_object'),(macho,'write_macho_object'),
]:
    setattr(module,name,forbidden)
from hepta import hia_arm64_encoding_native as old_encoding
from hepta import hia_arm64_scalar_native_object as old_object
encoding_api._lower_with_encoding=forbidden
old_object._lower_with_encoding=forbidden
old_encoding.NativeArm64Encoding.encode=forbidden
lowering_native=lowering.installed_arm64_scalar_lowering(sys.argv[2])
container_native=container.installed_arm64_object_container(sys.argv[4])
assert isinstance(lowering_native._entry,ctypes._CFuncPtr)
assert isinstance(container_native._entry,ctypes._CFuncPtr)
inputs=json.loads(Path(sys.argv[6]).read_bytes())
rows=[]
for i,(target,expected) in enumerate(inputs['expected'].items()):
    output=Path(sys.argv[7])/('installed-'+str(i)+'.o')
    result=candidate.build_arm64_scalar_object_with_native_lowering(
        inputs['document'],output,target=target,
        lowering_manifest=sys.argv[2],lowering_manifest_sha256=sys.argv[3],
        container_manifest=sys.argv[4],container_manifest_sha256=sys.argv[5])
    assert sha256(output.read_bytes()).hexdigest()==expected==result['artifact_sha256']
    assert result['instruction_encoding_owner']==result['object_container_owner']=='HIA'
    assert result['ssa_name_resolution_owner']==result['stack_slot_owner']==result['instruction_traversal_owner']=='HIA'
    assert result['native_owners_share_compiler_sha256']
    assert result['lowering_identity']['compiler_sha256']==result['container_identity']['compiler_sha256']
    assert not result['target_execution_established'] and not result['whole_backend_self_hosted']
    rows.append(result)
custody=[]
for module,loader,manifest,native in [
    (lowering,lowering.installed_arm64_scalar_lowering,sys.argv[2],lowering_native),
    (container,container.installed_arm64_object_container,sys.argv[4],container_native),
]:
    source=module.SOURCE
    original=source.read_bytes()
    try:
        source.write_bytes(original+b'\n')
        try:
            loader(manifest)
        except ValueError:
            pass
        else:
            raise AssertionError('warm installed owner accepted source drift')
        source.write_bytes(original)
        source.unlink()
        try:
            loader(manifest)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('warm installed owner accepted missing source')
    finally:
        source.write_bytes(original)
    assert loader(manifest).image_sha256==native.image_sha256
    custody.append({'module':module.__name__,'source_sha256':sha256(original).hexdigest(),
                    'image_sha256':native.image_sha256,'source_drift_and_missing_rejected':True})
print(json.dumps({'status':'INSTALLED_NATIVE_ARM64_SCALAR_LOWERING_PASS','objects':rows,
    'custody':custody,'module_locations':locations,'isolated':sys.flags.isolated,
    'no_site':sys.flags.no_site,'path':os.environ.get('PATH'),
    'authoring_tools_forbidden':True,'retained_byte_owners_forbidden':True,
    'target_native_calls':0},sort_keys=True))
'''
        script = case / 'installed_check.py'
        script.write_text(child)
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_HIA_')}
        environment.update(PATH='', PYTHONPATH='')
        result = command([sys.executable, '-I', '-S', '-B', str(script), str(installed),
                          str(self.lowering_manifest), self.lowering_pin,
                          str(self.container_manifest), self.container_pin, str(inputs), str(case)],
                         'installed-check', env=environment)
        observation = json.loads(result.stdout)
        self.assertEqual(observation['status'], 'INSTALLED_NATIVE_ARM64_SCALAR_LOWERING_PASS')
        self.assertEqual(len(observation['objects']), 2)
        self.assertEqual(observation['isolated'], 1)
        self.assertEqual(observation['no_site'], 1)
        self.assertEqual(observation['path'], '')
        self.assertTrue(observation['authoring_tools_forbidden'])
        self.assertTrue(observation['retained_byte_owners_forbidden'])
        self.assertEqual(observation['target_native_calls'], 0)
        self.assertEqual({row['source_sha256'] for row in observation['custody']},
                         {sha256(lowering.SOURCE.read_bytes()).hexdigest(), sha256(container.SOURCE.read_bytes()).hexdigest()})
        self.assertTrue(all(row['source_drift_and_missing_rejected'] for row in observation['custody']))
        self.write_record('installed-control.json', {'scope': self.scope,
            'sdist_sha256': sha256(sdist.read_bytes()).hexdigest(),
            'wheel_sha256': sha256(wheel.read_bytes()).hexdigest(),
            'observation': observation, 'target_native_calls': 0})


if __name__ == "__main__":
    unittest.main()
