"""HIA-owned finite scalar lowering controls; no ARM target code is executed.

The independent Core VM and hosted object producers are comparison oracles.
Actual native tests require explicit matching-cold or development manifests.
All original names reach HIA; retained instruction and SSA owners are forbidden
during the candidate observations.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack, contextmanager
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

    @contextmanager
    def selected_mcp(self, label, target, *, proof_enabled=False):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_hosted_scalar_producer import (
            ANDROID_PROFILE, MACOS_PROFILE, NATIVE_OWNER_PROFILE, PROOF_PROFILE,
            hosted_scalar_producer_scope,
        )
        from tools.hia_agent_native_qualification import Session, ToolClient
        from hepta.hia_native_helpers import native_helpers_scope
        profile = MACOS_PROFILE if target == TARGETS[0] else ANDROID_PROFILE
        visits = getattr(self, "_mcp_observation_visits", {})
        visits[label] = visits.get(label, 0) + 1
        self._mcp_observation_visits = visits
        visit = visits[label]
        options = self.options(target)
        del options["target"]
        owner_fields = (NATIVE_OWNER_PROFILE, str(self.lowering_manifest), self.lowering_pin,
                        str(self.container_manifest), self.container_pin)
        with native_helpers_scope(arm64_object_owner=owner_fields), hosted_scalar_producer_scope(
                profile, owner_profile=NATIVE_OWNER_PROFILE,
                proof_profile=PROOF_PROFILE if proof_enabled else None, **options):
            service = HIAAgentService(self.folder / label)
            client = ToolClient(service.call)
            try:
                session = Session(client, prefix=label)
                yield service, session
            finally:
                self.write_record(label + "-calls-" + str(visit) + ".json", client.records)
                service.close()

    def prepare_mcp(self, session):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze(example["workload"], objective=example["objective"],
                       budget={"max_total_wall_ms": 60000})
        program = session.import_program(example["core"])
        admitted = session.verify(program)
        self.assertEqual([row["claim"] for row in admitted["checks"]], ["core_admission"])
        self.assertEqual([row["status"] for row in admitted["checks"]], ["proved"])
        self.assertFalse(admitted["checks"][0]["global_safety_proved"])
        self.assertFalse(admitted["checks"][0]["execution_authority_granted"])
        return program, admitted

    def test_ordinary_mcp_uses_actual_two_owners_and_replays_without_reemission(self):
        from hepta.hia_hosted_scalar_producer import (
            NATIVE_OWNER_PROFILE, NATIVE_IDENTITY_SCHEMA, NATIVE_BUILD_SCHEMA,
            NATIVE_RECEIPT_SCHEMA, NATIVE_OBJECT_SCHEMA,
        )
        lower_call = lowering.NativeArm64ScalarLowering.lower_packet
        wrap_call = container.NativeArm64ObjectContainer.wrap
        calls = Counter()
        def actual_lower(owner, packet):
            self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
            calls["lowering"] += 1
            return lower_call(owner, packet)
        def actual_wrap(owner, target, symbol, text):
            self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
            calls["container"] += 1
            return wrap_call(owner, target, symbol, text)
        observations = []
        with forbid_retained(), \
             patch.object(lowering.NativeArm64ScalarLowering, "lower_packet", actual_lower), \
             patch.object(container.NativeArm64ObjectContainer, "wrap", actual_wrap):
            for index, target in enumerate(TARGETS):
                label = "mcp-native-owner-" + str(index)
                before = calls.copy()
                with self.selected_mcp(label, target) as (service, session):
                    program, admitted = self.prepare_mcp(session)
                    self.assertEqual(calls, before, "Core admission must not invoke either native byte owner")
                    self.assertEqual(admitted["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                    self.assertEqual(admitted["target_triple"], target)
                    self.assertEqual(admitted["object_format"], "MACHO64" if index == 0 else "ELF64")
                    self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                    backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                    producer = backend["producer"]
                    compiler_artifact = session.manifest["profile_manifests"]["compiler"]
                    compiler = session.read_json(compiler_artifact)
                    selected_compiler = session.manifest["selected_capabilities"]["compiler"]
                    self.assertEqual(compiler["backend"], "hia-native-arm64")
                    self.assertEqual(compiler["backend"], backend["producer"]["codegen_backend"])
                    self.assertEqual(compiler["producer"], backend["producer"])
                    self.assertEqual(selected_compiler["backend"], compiler["backend"])
                    self.assertEqual(selected_compiler["producer"], compiler["producer"])
                    self.assertEqual(selected_compiler["profile"], session.profiles["compiler"])
                    self.assertEqual(selected_compiler["manifest"], compiler_artifact)
                    self.assertEqual(selected_compiler["profile"]["sha256"], compiler_artifact["sha256"])
                    stale_compiler = deepcopy(compiler)
                    stale_compiler["backend"] = "hia-direct"
                    stale_profile, _ = service.store.profile("hia-compiler-v1", stale_compiler)
                    self.assertNotEqual(stale_profile, session.profiles["compiler"])
                    stale_context = deepcopy(next(row["arguments"] for row in session.client.records
                        if row["tool"] == "hia_context"))
                    stale_context["request_key"] = session.key("stale-compiler")
                    stale_context["compiler_profile"] = stale_profile
                    stale = session.client.call("hia_context", stale_context, expected_status="rejected")
                    self.assertEqual(stale["error"]["code"], "E_HIA_PROFILE_STALE")
                    self.assertEqual(service._context(session.context)["compiler_profile"],
                                     session.profiles["compiler"])
                    self.assertEqual(producer["schema"], NATIVE_IDENTITY_SCHEMA)
                    self.assertEqual(producer["kind"], "native-arm64-object")
                    self.assertEqual(producer["lowering_identity"], dict(self.lowering_selection.identity))
                    self.assertEqual(producer["container_identity"], dict(self.container_selection.identity))
                    command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                        "--installation-manifest", "--hosted-scalar-object-profile", producer["profile"],
                        "--hosted-scalar-object-owner-profile", NATIVE_OWNER_PROFILE,
                        "--hosted-scalar-object-lowering-manifest", str(self.lowering_manifest),
                        "--hosted-scalar-object-lowering-manifest-sha256", self.lowering_pin,
                        "--hosted-scalar-object-container-manifest", str(self.container_manifest),
                        "--hosted-scalar-object-container-manifest-sha256", self.container_pin]
                    queried = subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                                             capture_output=True, timeout=20)
                    (self.folder / (label + "-worker.stdout")).write_bytes(queried.stdout)
                    (self.folder / (label + "-worker.stderr")).write_bytes(queried.stderr)
                    self.write_record(label + "-worker.json", {"argv": command,
                        "returncode": queried.returncode, "timeout_seconds": 20,
                        "stdout_sha256": sha256(queried.stdout).hexdigest(),
                        "stderr_sha256": sha256(queried.stderr).hexdigest()})
                    self.assertEqual(queried.returncode, 0, queried.stderr)
                    self.assertEqual(json.loads(queried.stdout), service.identities)
                    arguments = session.arguments(candidate=program, backend_profile=session.backend,
                        output_kind="object", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                        verification_receipts=[admitted["verification_receipt"]])
                    response = session.client.call("hia_emit", arguments)
                    result = response["result"]
                    self.assertEqual(calls, before + Counter(lowering=1, container=1))
                    self.assertEqual(result["codegen_backend"], "hia-native-arm64")
                    self.assertEqual(result["codegen_backend"], compiler["backend"])
                    self.assertEqual(result["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                    self.assertEqual(result["target_triple"], target)
                    self.assertFalse(result["linker_used"])
                    self.assertFalse(result["native_execution_observed"])
                    data = session.read(result["native_artifact"])
                    record = session.read_json(result["build_receipt"])
                    self.assertEqual(record["schema"], NATIVE_RECEIPT_SCHEMA)
                    build = record["native_build"]
                    self.assertEqual(build["schema"], NATIVE_BUILD_SCHEMA)
                    self.assertEqual(build["producer"], producer)
                    raw = build["producer_receipt"]
                    self.assertEqual(raw["schema"], "hepta.hia.arm64-scalar-native-lowering-object-build.v1")
                    self.assertEqual(raw["profile"], NATIVE_OWNER_PROFILE)
                    self.assertEqual(raw["artifact_sha256"], sha256(data).hexdigest())
                    self.assertEqual(raw["lowering_identity"], dict(self.lowering_selection.identity))
                    self.assertEqual(raw["container_identity"], dict(self.container_selection.identity))
                    self.assertEqual(raw["compiler_sha256"], dict(self.lowering_selection.identity)["compiler_sha256"])
                    self.assertFalse(raw["mcp_producer_available"], "standalone receipt scope must remain original")
                    _, object_metadata = service.store.get(record["object_artifact"], kind="build-object")
                    self.assertEqual(object_metadata["schema"], NATIVE_OBJECT_SCHEMA)
                    current = service._build_inputs(result["build_receipt"], session.context, result["native_artifact"])
                    self.assertEqual(current[1], data)
                    self.assertEqual(current[2], data)
                    self.assertEqual(session.client.call("hia_emit", arguments), response)
                    self.assertEqual(calls, before + Counter(lowering=1, container=1))
                    observations.append({"target": target, "response": response, "build_receipt": record,
                        "candidate": program, "core_sha256": raw["core_sha256"],
                        "object_sha256": sha256(data).hexdigest()})
                with self.selected_mcp(label, target) as (service, _):
                    self.assertEqual(service.call("hia_emit", arguments), response)
                    self.assertEqual(calls, before + Counter(lowering=1, container=1))
        from hepta.hia_native_helpers import native_helpers_scope, native_helpers_identity
        from hepta.hia_agent_identity_native import installed_agent_identity
        with self.selected_mcp("mcp-native-owner-scope-refusals", TARGETS[1]):
            self.assertEqual(native_helpers_identity(), {})
            with patch("hepta.hia_json_preflight_native._load_manifest",
                       side_effect=AssertionError("unregistered helper reached the general loader")):
                with self.assertRaisesRegex(ValueError, "outside the pinned"):
                    installed_agent_identity(str(self.lowering_manifest))
        with native_helpers_scope():
            with self.assertRaisesRegex(ValueError, "outside the pinned"):
                lowering.installed_arm64_scalar_lowering(str(self.lowering_manifest))
        self.assertEqual(calls, Counter(lowering=2, container=2))
        self.write_record("mcp-native-owner-objects.json", {"scope": self.scope,
            "observations": observations, "actual_native_byte_owner_calls": dict(calls),
            "core_admission_invoked_owner": False, "replay_invoked_owner": False,
            "target_native_calls": 0})

    def test_actual_one_request_worker_admits_emits_and_replays_both_owner_targets(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_hosted_scalar_producer import (
            NATIVE_OWNER_PROFILE, MACOS_PROFILE, ANDROID_PROFILE,
            NATIVE_RECEIPT_SCHEMA, NATIVE_BUILD_SCHEMA,
        )
        from tools.hia_agent_native_qualification import Session, ToolClient
        observations = []
        for index, target in enumerate(TARGETS):
            label = "actual-native-owner-worker-" + str(index)
            folder = self.folder / label
            folder.mkdir()
            state = folder / "state"
            flags = ["--hosted-scalar-object-profile",
                     MACOS_PROFILE if target == TARGETS[0] else ANDROID_PROFILE,
                     "--hosted-scalar-object-owner-profile", NATIVE_OWNER_PROFILE,
                     "--hosted-scalar-object-lowering-manifest", str(self.lowering_manifest),
                     "--hosted-scalar-object-lowering-manifest-sha256", self.lowering_pin,
                     "--hosted-scalar-object-container-manifest", str(self.container_manifest),
                     "--hosted-scalar-object-container-manifest-sha256", self.container_pin]
            commands = []

            def worker(request=None):
                arguments = ["--installation-manifest"] if request is None else [
                    "--state-root", str(state), "--request-json-stdin",
                    "--expected-worker-sha256", identities["worker_sha256"],
                    "--expected-backend-sha256", identities["backend_sha256"],
                    "--expected-catalog-sha256", identities["catalog_sha256"]]
                command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker", *arguments, *flags]
                result = subprocess.run(command, input=b"" if request is None else wire(request),
                    cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=20)
                visit = len(commands)
                (folder / (str(visit) + ".stdout")).write_bytes(result.stdout)
                (folder / (str(visit) + ".stderr")).write_bytes(result.stderr)
                if request is not None:
                    (folder / (str(visit) + ".request.json")).write_bytes(wire(request))
                commands.append({"argv": command, "returncode": result.returncode,
                    "timeout_seconds": 20, "request_sha256": None if request is None else request["request_sha256"],
                    "stdout_sha256": sha256(result.stdout).hexdigest(),
                    "stderr_sha256": sha256(result.stderr).hexdigest()})
                (folder / "commands.json").write_text(json.dumps(commands, indent=2, sort_keys=True) + "\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            identities = worker()
            self.assertEqual(set(identities), {"worker_sha256", "backend_sha256", "catalog_sha256"})
            profile_sha = sha256(wire({"schema": "hepta.test.native-arm64-worker-profile.v1",
                "target": target, "operator_flags": flags, "installation": identities})).hexdigest()

            def call(tool, arguments):
                request = {"schema": "hia-agent-worker-request-v1", "tool": tool,
                    "arguments": arguments, "profile_sha256": profile_sha,
                    "catalog_sha256": identities["catalog_sha256"]}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                report = worker(request)
                self.assertEqual(report["schema"], "hia-agent-worker-report-v1")
                self.assertIs(report["complete"], True)
                for field in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"):
                    self.assertEqual(report[field], request[field])
                for field in ("worker_sha256", "backend_sha256", "catalog_sha256"):
                    self.assertEqual(report[field], identities[field])
                self.assertNotIn("native_helpers_sha256", report)
                return report["response"]

            client = ToolClient(call)
            try:
                session = Session(client, prefix=label)
                program, admitted = self.prepare_mcp(session)
                self.assertEqual(admitted["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                self.assertEqual(admitted["target_triple"], target)
                self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                document = session.read_json(program)
                expected = hosted_object(verify_program(document), target)
                arguments = session.arguments(candidate=program, backend_profile=session.backend,
                    output_kind="object",
                    codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                    verification_receipts=[admitted["verification_receipt"]])
                first = client.call("hia_emit", arguments)
                emitted = first["result"]
                data = session.read(emitted["native_artifact"])
                record = session.read_json(emitted["build_receipt"])
                self.assertEqual(data, expected.object_bytes)
                self.assertEqual(emitted["codegen_backend"], "hia-native-arm64")
                self.assertEqual(emitted["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                self.assertEqual(emitted["target_triple"], target)
                self.assertEqual(emitted["object_format"], "MACHO64" if index == 0 else "ELF64")
                self.assertFalse(emitted["linker_used"])
                self.assertFalse(emitted["native_execution_observed"])
                self.assertEqual(record["schema"], NATIVE_RECEIPT_SCHEMA)
                self.assertEqual(record["native_build"]["schema"], NATIVE_BUILD_SCHEMA)
                raw = record["native_build"]["producer_receipt"]
                self.assertEqual(raw["schema"], "hepta.hia.arm64-scalar-native-lowering-object-build.v1")
                self.assertEqual(raw["artifact_sha256"], sha256(data).hexdigest())
                self.assertEqual(raw["core_sha256"], verify_program(document).sha256)
                self.assertEqual(raw["text_sha256"], sha256(expected.text_bytes).hexdigest())
                self.assertEqual(raw["lowering_identity"], dict(self.lowering_selection.identity))
                self.assertEqual(raw["container_identity"], dict(self.container_selection.identity))
                self.assertEqual(raw["compiler_sha256"], dict(self.lowering_selection.identity)["compiler_sha256"])
                self.assertTrue(raw["native_owners_share_compiler_sha256"])
                self.assertFalse(raw["fallback_used"])
                # Each call starts the ordinary one-request worker anew. Reusing
                # exactly this key/body must observe the persisted result.
                self.assertEqual(client.call("hia_emit", arguments), first)
                self.assertEqual(session.read(emitted["native_artifact"]), data)
                (folder / "actual-object.o").write_bytes(data)
                (folder / "actual-core.json").write_bytes(wire(document))
                observations.append({"target": target, "installation": identities,
                    "profile_sha256": profile_sha, "response": first, "build_receipt": record,
                    "object_sha256": sha256(data).hexdigest(),
                    "fresh_worker_commands": len(commands), "same_key_replay_equal": True})
            finally:
                (folder / "tool-calls.json").write_text(json.dumps(client.records, indent=2, sort_keys=True) + "\n")
        self.write_record("actual-one-request-worker-native-owners.json", {
            "scope": self.scope, "observations": observations,
            "actual_worker_processes": True, "mocked_worker_success": False,
            "target_native_calls": 0, "machine_proof_claimed": False})

    def test_ordinary_mcp_failures_and_actual_receipts_never_fall_back(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_hosted_scalar_producer import ANDROID_PROFILE, hosted_scalar_producer_scope
        label = "mcp-native-owner-refusal"
        with forbid_retained(), self.selected_mcp(label, TARGETS[1]) as (service, session):
            program, admitted = self.prepare_mcp(session)
            arguments = session.arguments(candidate=program, backend_profile=session.backend,
                output_kind="object", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[admitted["verification_receipt"]])
            response = session.client.call("hia_emit", arguments)
            result = response["result"]
            record, data, _, checked = service._build_inputs(
                result["build_receipt"], session.context, result["native_artifact"])
            raw = record["native_build"]["producer_receipt"]
            variants = []
            for field, value in (("schema", "hepta.hia.android-arm64-scalar-object-build.v1"),
                                 ("text_sha256", "0" * 64), ("source_snapshot_sha256", "0" * 64),
                                 ("compiler_sha256", "0" * 64), ("native_owners_share_compiler_sha256", False)):
                changed = deepcopy(raw)
                changed[field] = value
                variants.append((field, changed))
            for field in ("lowering_identity", "container_identity"):
                changed = deepcopy(raw)
                changed[field]["manifest_sha256"] = "0" * 64
                variants.append((field, changed))
            for field, changed in variants:
                with self.subTest(receipt_field=field), self.assertRaises(AgentRejected):
                    service.hosted_scalar.check_receipt(changed, checked, data)
            failed_arguments = deepcopy(arguments)
            failed_arguments["request_key"] += "-owner-failure"
            with patch.object(lowering.NativeArm64ScalarLowering, "lower_packet",
                              side_effect=ValueError("selected native lowerer refused")) as failed_owner, \
                 patch.object(container.NativeArm64ObjectContainer, "wrap",
                              side_effect=AssertionError("container invoked after failed lowerer")) as unused_container:
                failed = session.client.call("hia_emit", failed_arguments, expected_status="rejected")
            self.assertEqual(failed_owner.call_count, 1)
            unused_container.assert_not_called()
            self.assertNotIn("result", failed)
            for claim in ("encoding_check", "behavior_equivalence", "lowering_refinement"):
                rejected = session.client.call("hia_verify", session.arguments(
                    candidate=program, base_program=program if claim == "behavior_equivalence" else None,
                    validation_profile=session.profiles["validation"],
                    subject={"kind": "native_artifact", "backend_profile": session.backend,
                             "native_artifact": result["native_artifact"], "build_receipt": result["build_receipt"]},
                    claims=[claim]), expected_status="rejected")
                self.assertEqual(rejected["error"]["code"], "E_HIA_HOSTED_SCALAR_PROFILE")
        with hosted_scalar_producer_scope(ANDROID_PROFILE):
            service = HIAAgentService(self.folder / label)
            try:
                conflict = service.call("hia_emit", arguments)
                self.assertEqual(conflict["status"], "rejected")
                self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")
            finally:
                service.close()
        self.write_record("mcp-native-owner-refusals.json", {
            "scope": self.scope, "receipt_refusals": [field for field, _ in variants],
            "actual_owner_failure": failed, "old_producer_replay": conflict,
            "fallback_used": False, "target_native_calls": 0})

    def test_ordinary_mcp_actual_object_proof_binds_both_owners_and_original_queries(self):
        from hepta import hia_arm64_object_proof as proof
        from hepta.hia_hosted_scalar_producer import HostedScalarObjectProducer, NATIVE_OWNER_PROFILE
        observations = []
        for index, target in enumerate(TARGETS):
            label = "mcp-native-owner-proof-" + str(index)
            with forbid_retained(), self.selected_mcp(label, target, proof_enabled=True) as (service, session):
                program, admitted = self.prepare_mcp(session)
                emitted = session.emit(program, receipts=[admitted["verification_receipt"]], kind="object")
                arguments = session.arguments(candidate=program, base_program=None,
                    validation_profile=session.profiles["validation"], claims=["lowering_refinement"],
                    subject={"kind": "native_artifact", "backend_profile": session.backend,
                             "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]})
                with patch.object(HostedScalarObjectProducer, "build",
                                  side_effect=AssertionError("proof reemitted the object")):
                    response = session.client.call("hia_verify", arguments)
                self.write_record(label + "-response.json", response)
                check = response["result"]["checks"][0]
                evidence, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
                self.write_record(label + "-evidence.json", evidence)
                self.assertEqual(check["status"], "proved", evidence)
                self.assertEqual(check["checker"]["method"], proof.METHOD)
                self.assertEqual(check["checker"]["name"], proof.CHECKER)
                self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
                self.assertEqual(response["result"]["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                self.assertEqual(response["result"]["target_triple"], target)
                self.assertFalse(check["global_safety_proved"])
                self.assertFalse(check["execution_authority_granted"])
                binding = evidence["artifact_binding"]
                self.assertEqual(binding["hosted_scalar_object_owner_profile"], NATIVE_OWNER_PROFILE)
                self.assertEqual(binding["lowering_identity"], dict(self.lowering_selection.identity))
                self.assertEqual(binding["container_identity"], dict(self.container_selection.identity))
                self.assertEqual(binding["compiler_sha256"], dict(self.lowering_selection.identity)["compiler_sha256"])
                self.assertTrue(evidence["owner"]["terminal_accepted"])
                self.assertTrue(evidence["owner"]["leader_reaped"])
                self.assertTrue(evidence["retention_complete"])
                self.assertFalse(evidence["owner"]["workspace_retained"])
                self.assertLessEqual(evidence["owner"]["internal_timeout_ms"], 15000)
                self.assertEqual([(row["name"], row["result"]) for row in evidence["validation"]["obligations"]],
                                 list(proof.OBLIGATIONS))
                self.assertEqual(len(evidence["queries"]), 5)
                for row, query in zip(evidence["validation"]["obligations"], evidence["queries"]):
                    raw = session.read(query["artifact"])
                    self.assertEqual(sha256(raw).hexdigest(), row["smt2_sha256"])
                    self.assertEqual(len(raw), row["bytes"])
                service._verification(response["result"]["verification_receipt"], session.context, program)
                with patch.object(proof, "run", side_effect=AssertionError("replay relaunched proof owner")):
                    self.assertEqual(service.call("hia_verify", arguments), response)
                observations.append({"target": target, "response": response, "evidence": evidence})
        self.write_record("mcp-native-owner-proof.json", {"scope": self.scope,
            "observations": observations, "fresh_owned_proofs": 2, "original_queries": 10,
            "proof_reemitted_object": False, "replay_reran_owner": False,
            "target_native_calls": 0})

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
            contract.SCALAR_LEAF_BUILD_FILES,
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
        from hepta.hia_agent_service import HIAAgentService
        mcp_document = HIAAgentService._examples("hepta.hia.program.v8")["core"]
        mcp_expected = {target: hosted_object(verify_program(mcp_document), target).sha256 for target in TARGETS}
        inputs = case / 'inputs.json'
        inputs.write_text(json.dumps({'document': document, 'expected': expected,
                                      'mcp_expected': mcp_expected}, sort_keys=True))
        child = r'''import base64,ctypes,importlib.abc,json,os,sys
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
from hepta import hia_agent_service as agent_service
from hepta import hia_hosted_scalar_producer as agent_producer
from hepta.hia_agent_contract import validate
from hepta.hia_native_helpers import native_helpers_scope
for module in (agent_service,agent_producer):
    location=Path(module.__file__).resolve()
    assert installed in location.parents
    locations[module.__name__]=str(location)
mcp_rows=[]
for i,(target,expected) in enumerate(inputs['mcp_expected'].items()):
    profile=(agent_producer.MACOS_PROFILE if target=='arm64-apple-macos13'
             else agent_producer.ANDROID_PROFILE)
    owner_fields=(agent_producer.NATIVE_OWNER_PROFILE,sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5])
    with native_helpers_scope(arm64_object_owner=owner_fields), agent_producer.hosted_scalar_producer_scope(
            profile,owner_profile=agent_producer.NATIVE_OWNER_PROFILE,
            lowering_manifest=sys.argv[2],lowering_manifest_sha256=sys.argv[3],
            container_manifest=sys.argv[4],container_manifest_sha256=sys.argv[5]):
        service=agent_service.HIAAgentService(Path(sys.argv[7])/('installed-mcp-'+str(i)))
        try:
            calls=[]
            sequence=0
            def call(tool,arguments):
                response=service.call(tool,arguments)
                validate(response,service.tools[tool]['outputSchema'])
                calls.append({'tool':tool,'arguments':arguments,'response':response})
                assert response['status']=='completed',response
                return response['result']
            description=call('hia_describe',{'section':'manifest'})
            catalog=description['catalog_sha256']
            def read(artifact):
                result=bytearray()
                cursor=None
                while True:
                    args={'catalog_sha256':catalog,'artifact':artifact,'max_bytes':65536}
                    if cursor is not None: args['cursor']=cursor
                    page=call('hia_read',args)
                    assert page['artifact']==artifact
                    result.extend(page['content'].encode('utf-8') if page['encoding']=='utf8'
                                  else base64.b64decode(page['content'],validate=True))
                    cursor=page['next_cursor']
                    if cursor is None: break
                assert sha256(result).hexdigest()==artifact['sha256']
                return bytes(result)
            manifest=json.loads(read(description['manifest']))
            profiles=manifest['profiles']
            actual_catalog=read(manifest['resources']['tool_catalog'])
            assert sha256(actual_catalog).hexdigest()==catalog
            assert len(json.loads(actual_catalog)['tools'])==12
            example=json.loads(read(manifest['resources']['examples']))
            def arguments(**fields):
                global sequence
                sequence+=1
                return {'catalog_sha256':catalog,'request_key':'installed-native-owner/'+str(sequence),**fields}
            def artifact(value):
                return call('hia_artifact',arguments(artifact_profile=profiles['artifact'],
                    source={'kind':'utf8','text':json.dumps(value)}))['artifact']
            context=call('hia_context',arguments(
                compiler_profile=profiles['compiler'],target_profile=profiles['target'],
                baseline_program=None,workload=artifact(example['workload']),
                objective=artifact(example['objective']),budget={
                    'max_candidates':2,'max_model_tokens':0,'max_total_wall_ms':30000,
                    'max_native_wall_ms':1000,'max_memory_bytes':'67108864',
                    'cost_policy':artifact(example['cost_policy'])}))['context']
            program=call('hia_candidate',arguments(context=context,change={
                'kind':'import','format':'core-json','source':artifact(example['core'])}))['candidate']
            admitted=call('hia_verify',arguments(context=context,candidate=program,base_program=None,
                validation_profile=profiles['validation'],subject={'kind':'core'},claims=['core_admission']))
            assert admitted['hosted_scalar_object_owner_profile']==agent_producer.NATIVE_OWNER_PROFILE
            assert admitted['target_triple']==target
            assert 'hosted_scalar_object_proof_profile' not in admitted
            emit_args=arguments(context=context,candidate=program,backend_profile=profiles['backend'],
                output_kind='object',codegen={'kind':'canonical','lowering_profile':profiles['lowering']},
                verification_receipts=[admitted['verification_receipt']])
            emitted=call('hia_emit',emit_args)
            data=read(emitted['native_artifact'])
            record=json.loads(read(emitted['build_receipt']))
            assert emitted['codegen_backend']=='hia-native-arm64'
            assert emitted['hosted_scalar_object_owner_profile']==agent_producer.NATIVE_OWNER_PROFILE
            assert emitted['target_triple']==target
            assert emitted['object_format']==('MACHO64' if target=='arm64-apple-macos13' else 'ELF64')
            assert not emitted['native_execution_observed'] and not emitted['linker_used']
            assert sha256(data).hexdigest()==expected
            assert record['schema']==agent_producer.NATIVE_RECEIPT_SCHEMA
            raw=record['native_build']['producer_receipt']
            assert raw['schema']=='hepta.hia.arm64-scalar-native-lowering-object-build.v1'
            assert raw['lowering_identity']['manifest_sha256']==sys.argv[3]
            assert raw['container_identity']['manifest_sha256']==sys.argv[5]
            assert raw['compiler_sha256']==raw['lowering_identity']['compiler_sha256']==raw['container_identity']['compiler_sha256']
            def no_reemission(*args,**kwargs):
                raise AssertionError('installed replay reemitted the native object')
            selected=service.hosted_scalar
            original_build=type(selected).build
            type(selected).build=no_reemission
            try:
                assert call('hia_emit',emit_args)==emitted
            finally:
                type(selected).build=original_build
            (Path(sys.argv[7])/('installed-mcp-'+str(i)+'.o')).write_bytes(data)
            (Path(sys.argv[7])/('installed-mcp-'+str(i)+'-calls.json')).write_text(json.dumps(calls,sort_keys=True))
            mcp_rows.append({'target':target,'result':emitted,'build_receipt':record,
                             'object_sha256':sha256(data).hexdigest()})
        finally:
            service.close()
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
    'mcp_objects':mcp_rows,'custody':custody,'module_locations':locations,'isolated':sys.flags.isolated,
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
        self.assertEqual(len(observation['mcp_objects']), 2)
        self.assertEqual({row['target'] for row in observation['mcp_objects']}, set(TARGETS))
        self.assertTrue(all(row['result']['codegen_backend'] == 'hia-native-arm64'
                            for row in observation['mcp_objects']))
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
