"""Public builds retain explicit machine choices through object publication."""
from __future__ import annotations

from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_api import build_core
from hepta.hia_machine_plan import MACHINE_V2
from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine, emit_program_machine
from hepta.object_symbols import inspect_object_symbols


def scalar_core():
    def value(name):
        return {"name": name, "type": "u32"}

    def function(name, operations):
        return {"name": name, "params": [value("x")], "returns": ["u32"],
                "effects": [], "entry": "entry", "blocks": [
                    {"id": "entry", "params": [value("x")], "ops": operations,
                     "term": {"op": "ret", "values": ["answer"]}}]}

    return {"schema": "hepta.hia.program.v8", "module": "build_plan",
            "exports": ["calculate"], "functions": [
                function("offset", [
                    {"op": "const", "args": [], "out": [value("seven")], "attrs": {"value": 7}},
                    {"op": "int.add.wrap", "args": ["x", "seven"], "out": [value("answer")], "attrs": {}},
                ]),
                function("calculate", [
                    {"op": "call", "args": ["x"], "out": [value("shifted")], "attrs": {"function": "offset"}},
                    {"op": "const", "args": [], "out": [value("three")], "attrs": {"value": 3}},
                    {"op": "int.mul.wrap", "args": ["shifted", "three"], "out": [value("answer")], "attrs": {}},
                ]),
            ]}


def text_alignment(raw):
    """Read the produced ELF section declaration independently of the emitter."""
    if raw[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", raw, 16) != (1, 62):
        raise AssertionError("expected an x86-64 ELF64 relocatable object")
    offset = struct.unpack_from("<Q", raw, 40)[0]
    size, count, names_index = struct.unpack_from("<HHH", raw, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, offset + index * size)
                for index in range(count)]
    names = sections[names_index]
    strings = raw[names[4]:names[4] + names[5]]
    for section in sections:
        name = strings[section[0]:].split(b"\0", 1)[0]
        if name == b".text":
            return section[8]
    raise AssertionError("missing .text section")


class PublicMachinePlanBuildTests(unittest.TestCase):
    def setUp(self):
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
        selected = patch.dict(os.environ, environment, clear=True)
        selected.start()
        self.addCleanup(selected.stop)
        temporary = tempfile.TemporaryDirectory(prefix="hia-public-machine-plan-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.program = verify_program(scalar_core())
        self.plan = {"schema": MACHINE_V2, "core_sha256": self.program.sha256,
                     "block_order": {}, "function_order": ["calculate", "offset"],
                     "scratch_registers": {"r10": "r11", "r11": "r10"},
                     "instruction_selection": {"move_immediate": "mov32_if_exact",
                                               "alu_immediate": "imm8_if_exact"},
                     "function_alignment": 64}

    def test_both_public_builders_publish_the_planned_object_and_identity(self):
        canonical = emit_program_machine(self.program).object_bytes
        expected_plan = sha256(json.dumps(self.plan, sort_keys=True,
            separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        outputs = []
        for builder in (build_core, build_program_machine):
            with self.subTest(builder=builder.__name__):
                output = self.root / (builder.__name__ + ".o")
                commands = []
                with patch("subprocess.Popen", side_effect=AssertionError("object build launched a tool")):
                    result = builder(self.program, output, kind="object",
                                     machine_plan=self.plan, command_log=commands)
                raw = output.read_bytes()
                self.assertNotEqual(raw, canonical)
                self.assertEqual(text_alignment(raw), 64)
                inventory = inspect_object_symbols(raw, "ELF64", 62)
                self.assertEqual(inventory["defined"], frozenset({"calculate"}))
                self.assertEqual(result["core_sha256"], self.program.sha256)
                self.assertEqual(result["machine_plan_sha256"], expected_plan)
                self.assertEqual(result["artifact_sha256"], sha256(raw).hexdigest())
                self.assertEqual(result["object_sha256"], result["artifact_sha256"])
                self.assertFalse(result["claims"]["external_linker_used"])
                self.assertFalse(result["claims"]["fallback_used"])
                self.assertEqual(commands, [])
                outputs.append(raw)
        self.assertEqual(len(outputs), 2)
        self.assertEqual(outputs[0], outputs[1])

    def test_omitting_the_plan_preserves_canonical_bytes(self):
        expected = emit_program_machine(self.program).object_bytes
        for builder in (build_core, build_program_machine):
            with self.subTest(builder=builder.__name__):
                output = self.root / (builder.__name__ + ".canonical.o")
                result = builder(self.program, output, kind="object")
                self.assertEqual(output.read_bytes(), expected)
                self.assertIsNone(result["machine_plan_sha256"])

    def test_stale_or_unreviewed_plans_publish_nothing(self):
        cases = [{"core_sha256": "0" * 64}, {"function_order": ["calculate"]},
                 {"raw_bytes": "c3"}, {"function_alignment": 4096}]
        for builder in (build_core, build_program_machine):
            for index, changes in enumerate(cases):
                with self.subTest(builder=builder.__name__, changes=changes):
                    output = self.root / (builder.__name__ + ".invalid." + str(index) + ".o")
                    with self.assertRaisesRegex(ValueError, "E_HIA_MACHINE_PLAN"):
                        builder(self.program, output, kind="object", machine_plan={**self.plan, **changes})
                    self.assertFalse(output.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_other_backends_and_wrong_target_do_not_accept_x86_plan(self):
        backends = ("selfhost", "complete-pipeline-source-object", "aarch64-direct",
                    "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
                    "ios-arm64-scalar-object-hosted", "ios-simulator-arm64-scalar-object-hosted")
        for backend in backends:
            with self.subTest(backend=backend):
                output = self.root / (backend + ".o")
                pins = {"manifest": "/not-read/compiler.json", "manifest_sha256": "0" * 64} \
                    if backend in {"selfhost", "complete-pipeline-source-object"} else {}
                with self.assertRaises(ValueError):
                    build_core(self.program, output, backend=backend, machine_plan=self.plan, **pins)
                self.assertFalse(output.exists())
        with self.assertRaisesRegex(ValueError, "requires target"):
            build_core(self.program, self.root / "wrong-target.o", machine_plan=self.plan,
                       target="aarch64-unknown-linux-gnu")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_changed_plan_between_emission_and_publication_is_rejected(self):
        from hepta import hia_program_native as native
        for builder in (build_core, build_program_machine):
            with self.subTest(builder=builder.__name__):
                plan = deepcopy(self.plan)
                emit = native.emit_program_machine
                calls = []

                def change_after_emission(*args, **kwargs):
                    image = emit(*args, **kwargs)
                    calls.append(image)
                    if len(calls) == 1:
                        plan["function_alignment"] = 32
                    return image

                output = self.root / (builder.__name__ + ".changed.o")
                with patch.object(native, "emit_program_machine", side_effect=change_after_emission):
                    with self.assertRaisesRegex(ValueError, "E_HIA_PROGRAM_ORIGIN"):
                        builder(self.program, output, kind="object", machine_plan=plan)
                self.assertEqual(len(calls), 2)
                self.assertFalse(output.exists())

    @unittest.skipUnless(platform.system() == "Linux" and
                         platform.machine().lower() in {"x86_64", "amd64"} and shutil.which("ld"),
                         "native shared observation requires Linux x86-64 and ld")
    def test_planned_public_shared_build_preserves_scalar_behavior(self):
        output = self.root / "planned.so"
        result = build_core(self.program, output, kind="shared", machine_plan=self.plan, linker="ld")
        library = ctypes.CDLL(str(output))
        call = library.calculate
        call.argtypes = [ctypes.c_uint32]
        call.restype = ctypes.c_uint32
        for value in (0, 1, 12345, 0xfffffffa, 0xffffffff):
            self.assertEqual(call(value), ((value + 7) * 3) & 0xffffffff)
        self.assertIsNotNone(result["machine_plan_sha256"])
        self.assertTrue(result["claims"]["external_linker_used"])


if __name__ == "__main__":
    unittest.main()
