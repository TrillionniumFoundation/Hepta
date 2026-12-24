"""New standalone multi-export ARM64 object lane; no device code execution."""
from copy import deepcopy
from hashlib import sha256
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.cli import hia_main
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import ARM64_SCALAR_MODULE_BACKENDS, build_core, build_profiles
from hepta.hia_routes import route_inventory
from hepta.hia_arm64_scalar_module import (
    Arm64ScalarModuleRejected, emit_arm64_scalar_module_object,
)
from hepta.hia_arm64_scalar_module_validation import validate_arm64_scalar_module_object, bind_arm64_scalar_module_object
from hepta.hia_arm64_object_format import Arm64ObjectUnsupported
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object, MacOSArm64ScalarRejected
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object, AndroidArm64ScalarRejected
from hepta.hia_program import verify_program

SOURCE = Path(__file__).parent / "fixtures/hia_host_region/scalars.hepta"
TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")


class HostedScalarModuleTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {k: v for k, v in os.environ.items()
                                               if not k.startswith("HEPTA_HIA_")}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.checked = assemble_program(SOURCE.read_bytes())

    def assert_proved(self, result):
        self.assertTrue(result["ok"], result.get("error"))
        self.assertEqual(result["status"], "smt_validated_not_executed")
        self.assertEqual(set(result["entries"]), set(result["object_binding"]["exports"]))
        self.assertEqual(result["checker_before"], result["checker_after"])
        self.assertEqual(result["solver_before"], result["solver_after"])
        for entry in result["entries"].values():
            self.assertEqual([row["result"] for row in entry["obligations"]], ["sat"] + ["unsat"] * 4)
            for row in entry["obligations"]:
                self.assertEqual(row["smt2_sha256"], sha256(row["smt2"].encode()).hexdigest())
        for claim in ("re_emission_used", "split_objects_used", "native_execution_observed",
                      "execution_authorized", "whole_abi_proved", "loaded_image_checked"):
            self.assertFalse(result["scope"][claim])

    def test_original_source_builds_one_complete_object_on_each_target(self):
        raw = SOURCE.read_bytes()
        receipts = []
        for backend, target in zip(ARM64_SCALAR_MODULE_BACKENDS, TARGETS):
            discovered = build_profiles()[backend]
            route = {row["backend"]: row for row in route_inventory()["backends"]}[backend]
            self.assertEqual(route["build_profile"], discovered)
            self.assertFalse(discovered["mcp_producer_available"])
            self.assertEqual(discovered["usize_width"], 64)
            api_path = self.root / (backend + ".o")
            receipt = build_core(self.checked, api_path, backend=backend)
            obj = api_path.read_bytes()
            self.assertEqual(receipt["artifact_sha256"], sha256(obj).hexdigest())
            self.assertEqual(receipt["core_sha256"], self.checked.sha256)
            self.assertFalse(receipt["backend_refinement_proved"])
            self.assertFalse(receipt["native_execution_established"])
            self.assertEqual(set(receipt["exports"]), {"hia_region_fold", "hia_region_byte"})
            cli_path = self.root / (backend + "-cli.o")
            stdout = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(io.StringIO()) as err:
                code = hia_main(["build", str(SOURCE), *discovered["cli_arguments"],
                                 "--output", str(cli_path)])
            self.assertEqual(code, 0, err.getvalue())
            self.assertEqual(cli_path.read_bytes(), obj)
            self.assertEqual(json.loads(stdout.getvalue())["artifact_sha256"], receipt["artifact_sha256"])
            with patch("hepta.hia_arm64_scalar_module.emit_arm64_scalar_module_object",
                       side_effect=AssertionError("validator re-emitted")), \
                 patch("hepta.hia_machine_aarch64_macho.write_macho_object",
                       side_effect=AssertionError("validator wrote Mach-O")), \
                 patch("hepta.hia_machine_aarch64_elf.write_elf_object",
                       side_effect=AssertionError("validator wrote ELF")):
                result = validate_arm64_scalar_module_object(self.checked.canonical_bytes, obj, target=target)
            self.assert_proved(result)
            self.assertEqual(result["object_binding"], receipt["object_binding"])
            receipts.append(receipt)
        self.assertEqual(receipts[0]["text_sha256"], receipts[1]["text_sha256"])
        self.assertEqual(SOURCE.read_bytes(), raw)

    def test_second_export_wrong_arithmetic_refutes_whole_module(self):
        for target in TARGETS:
            obj, receipt = emit_arm64_scalar_module_object(self.checked, target=target)
            entry = receipt["object_binding"]["exports"]["hia_region_byte"]
            start = receipt["object_binding"]["text_file_offset"] + entry["offset"]
            corrupted = bytearray(obj)
            for i in range(start, start + entry["size"], 4):
                word = struct.unpack_from("<I", obj, i)[0]
                if word & 0xffe0fc00 == 0xab000000:
                    struct.pack_into("<I", corrupted, i, word ^ 0x40000000)
                    break
            else:
                self.fail("expected actual ADDS instruction in second function")
            result = validate_arm64_scalar_module_object(self.checked.canonical_bytes,
                                                         bytes(corrupted), target=target)
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "refuted")
            self.assertEqual(result["claims"], {})
            self.assertEqual(result["error"]["entry"], "hia_region_byte")
            self.assertEqual(result["error"]["obligation"], "full_x0_equals_zero_extended_core_result")
            self.assertEqual([row["result"] for row in result["entries"]["hia_region_fold"]["obligations"]],
                             ["sat"] + ["unsat"] * 4)

    def test_overlapping_export_metadata_and_hidden_tail_refuse(self):
        names = tuple(self.checked.scalar_entrypoints)
        for target in TARGETS:
            obj, _ = emit_arm64_scalar_module_object(self.checked, target=target)
            malformed = bytearray(obj)
            if target == TARGETS[0]:
                sym = struct.unpack_from("<I", obj, 216)[0]
                first, second = sym, sym + 16
            else:
                shoff = struct.unpack_from("<Q", obj, 40)[0]
                sym = struct.unpack_from("<Q", obj, shoff + 3 * 64 + 24)[0]
                first, second = sym + 72, sym + 96
            struct.pack_into("<Q", malformed, second + 8, struct.unpack_from("<Q", obj, first + 8)[0])
            for invalid in (bytes(malformed), obj + b"\0"):
                with self.assertRaises(Arm64ObjectUnsupported):
                    bind_arm64_scalar_module_object(invalid, names, target)
                self.assertFalse(validate_arm64_scalar_module_object(
                    self.checked.canonical_bytes, invalid, target=target)["ok"])
            with self.assertRaises(Arm64ObjectUnsupported):
                bind_arm64_scalar_module_object(obj, names[:1], target)
            with self.assertRaises(Arm64ObjectUnsupported):
                bind_arm64_scalar_module_object(obj, names, TARGETS[1 - TARGETS.index(target)])

    def test_wrapping_unsigned_widening_uses_normalized_value(self):
        doc = self.checked.as_dict()
        fn = doc["functions"][0]
        fn.update(params=[{"name": "input", "type": "u8"}], returns=["usize"])
        fn["blocks"][0].update(params=deepcopy(fn["params"]),
            ops=[{"op": "int.cast", "args": ["input"], "out": [{"name": "widened", "type": "usize"}],
                  "attrs": {"mode": "wrap"}}],
            term={"op": "ret", "values": ["widened"]})
        checked = verify_program(doc)
        for target in TARGETS:
            obj, _ = emit_arm64_scalar_module_object(checked, target=target)
            self.assert_proved(validate_arm64_scalar_module_object(checked.canonical_bytes, obj, target=target))

    def test_existing_profiles_and_unsupported_module_inputs_stay_closed(self):
        with self.assertRaises(MacOSArm64ScalarRejected):
            emit_macos_arm64_scalar_object(self.checked)
        with self.assertRaises(AndroidArm64ScalarRejected):
            emit_android_arm64_scalar_object(self.checked)
        document = self.checked.as_dict()
        document["exports"] = [document["functions"][0]["name"]]
        private = verify_program(document)
        oversized = self.checked.as_dict()
        for i in range(7):
            fn = deepcopy(oversized["functions"][0])
            fn["name"] = "extra_" + str(i)
            oversized["functions"].append(fn)
        large = verify_program(oversized)
        for target in TARGETS:
            for bad in (private, large):
                with self.assertRaises(Arm64ScalarModuleRejected):
                    emit_arm64_scalar_module_object(bad, target=target)
                good, _ = emit_arm64_scalar_module_object(self.checked, target=target)
                self.assertFalse(validate_arm64_scalar_module_object(
                    bad.canonical_bytes, good, target=target)["ok"])
        with self.assertRaises(ValueError):
            build_core(self.checked, self.root / "wrong.o", backend=ARM64_SCALAR_MODULE_BACKENDS[0],
                       target=TARGETS[1])
        self.assertFalse((self.root / "wrong.o").exists())

    def test_create_only_and_independent_binder_failure_never_publish(self):
        output = self.root / "exists.o"
        output.write_bytes(b"existing")
        with self.assertRaises(Arm64ScalarModuleRejected):
            build_core(self.checked, output, backend=ARM64_SCALAR_MODULE_BACKENDS[0])
        self.assertEqual(output.read_bytes(), b"existing")
        fresh = self.root / "no.o"
        with patch("hepta.hia_arm64_scalar_module.bind_arm64_scalar_module_object",
                   side_effect=Arm64ObjectUnsupported("injected structure refusal")):
            with self.assertRaises(Arm64ObjectUnsupported):
                build_core(self.checked, fresh, backend=ARM64_SCALAR_MODULE_BACKENDS[1])
        self.assertFalse(fresh.exists())
