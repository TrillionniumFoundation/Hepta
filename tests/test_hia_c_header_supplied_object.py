"""Supplied-object C declarations preserve artifact bindings without emission.

Objects created here are reference-emitter fixtures. Installed native/MCP
objects are qualified separately by the release installation gate.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_c_header import describe_object_abi, generate_object_header
from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine
from hepta.object_symbols import inspect_object_symbols
from tests.test_hia_c_header import BORROWED, C_CALLER, caller_program

ROOT = Path(__file__).resolve().parents[1]


class SuppliedObjectHeaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix="hia-supplied-header-")
        cls.addClassCleanup(temporary.cleanup)
        cls.directory = Path(temporary.name)
        cls.source = cls.directory / "core.json"
        cls.source.write_text(json.dumps(caller_program()), encoding="utf-8")
        cls.program = verify_program(cls.source.read_bytes())
        cls.object = cls.directory / "program.o"
        cls.receipt = build_program_machine(cls.program, cls.object, kind="object",
                                           foreign_buffer_exports=BORROWED)
        cls.raw = cls.object.read_bytes()
        cls.inventory = {key: sorted(value) for key, value in
                         inspect_object_symbols(cls.raw, "ELF64", 62).items()}

    def describe(self, *, program=None, raw=None, receipt=None, inventory=None, bounds=BORROWED):
        return describe_object_abi(
            self.program if program is None else program,
            self.raw if raw is None else raw,
            self.receipt if receipt is None else receipt,
            export_inventory=self.inventory if inventory is None else inventory,
            foreign_buffer_exports=bounds)

    def test_actual_object_inventory_and_explicit_core_types(self):
        result = self.describe()
        self.assertEqual(result["schema"], "hepta.hia.c-header.supplied-object.v1")
        self.assertEqual(result["object_sha256"], sha256(self.raw).hexdigest())
        self.assertEqual(result["core_sha256"], self.program.sha256)
        self.assertEqual(result["object_inventory"], self.inventory)
        self.assertEqual({row["name"] for row in result["exports"]}, set(self.inventory["defined"]))
        self.assertEqual({row["name"]: row["max_extent"] for row in result["exports"]
                          if row["abi"] == "borrowed-bytes"}, dict(BORROWED))
        self.assertFalse(result["claims"]["reference_emitter_used"])
        self.assertFalse(result["claims"]["lowering_refinement_proved"])
        self.assertFalse(result["claims"]["execution_authority_granted"])

    def test_receipt_cannot_rebind_target_core_input_or_object(self):
        mutations = {
            "target": "aarch64-unknown-linux-gnu",
            "core_sha256": "0" * 64,
            "input_sha256": "0" * 64,
            "object_sha256": "0" * 64,
            "artifact_sha256": "0" * 64,
            "artifact_bytes": True,
            "kind": "shared",
            "profile": "hepta.hia.program.direct-linux-x86_64.v1",
            "schema": "hepta.hia.unreviewed-native.v1",
            "ok": 1,
            "status": "proved",
        }
        for key, value in mutations.items():
            with self.subTest(field=key):
                changed = deepcopy(self.receipt)
                changed[key] = value
                with self.assertRaises(ValueError):
                    self.describe(receipt=changed)
        changed_source = caller_program()
        changed_source["module"] = "another_core"
        with self.assertRaises(ValueError):
            self.describe(program=verify_program(changed_source))

    def test_inventory_is_observed_from_exact_object_bytes(self):
        missing = deepcopy(self.inventory)
        missing["defined"].pop()
        with self.assertRaises(ValueError):
            self.describe(inventory=missing)
        declared = deepcopy(self.receipt)
        declared["binary_inventory"] = missing
        declared["exports"] = missing["defined"]
        with self.assertRaises(ValueError):
            self.describe(receipt=declared, inventory=missing)
        with self.assertRaises(ValueError):
            self.describe(raw=bytearray(self.raw))
        changed = bytearray(self.raw)
        changed[18:20] = (183).to_bytes(2, "little")
        changed = bytes(changed)
        rebound = deepcopy(self.receipt)
        rebound["object_sha256"] = rebound["artifact_sha256"] = sha256(changed).hexdigest()
        with self.assertRaises(ValueError):
            self.describe(raw=changed, receipt=rebound)
        duplicate = deepcopy(self.receipt)
        duplicate["exports"].append(duplicate["exports"][0])
        with self.assertRaises(ValueError):
            self.describe(receipt=duplicate)

    def test_missing_or_changed_borrowed_facts_never_infer_an_abi(self):
        for bounds in ((), (("read_at", 7), ("write_at", 8), ("mixed", 8)),
                       (("read_at", True), ("write_at", 8), ("mixed", 8)),
                       (("read_at", 8), ("read_at", 8))):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                self.describe(bounds=bounds)
        for key in ("foreign_buffer_exports", "binary_inventory", "exports", "core_sha256"):
            changed = deepcopy(self.receipt)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.describe(receipt=changed)
        changed = deepcopy(self.receipt)
        changed["foreign_buffer_exports"][0][1] = True
        with self.assertRaises(ValueError):
            self.describe(receipt=changed)
        changed = deepcopy(self.receipt)
        changed["schema"] = "hepta.hia.program.selfhost-native.v1"
        changed["profile"] = "hepta.hia.program.selfhost-elf-linux-x86_64.v1"
        with self.assertRaises(ValueError):
            self.describe(receipt=changed)

    def test_fresh_consumer_cannot_import_the_reference_emitter(self):
        receipt = self.directory / "consumer-receipt.json"
        inventory = self.directory / "consumer-inventory.json"
        receipt.write_text(json.dumps(self.receipt), encoding="utf-8")
        inventory.write_text(json.dumps(self.inventory), encoding="utf-8")
        script = r"""
import importlib.abc, json, pathlib, sys
sys.path.insert(0, sys.argv[1])
blocked = {"hepta.hia_program_native", "hepta.hia_machine_x64",
           "hepta.hia_machine_elf", "hepta.hia_program_selfhost", "hepta.hia_native_byte_abi"}
class NoProducer(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in blocked:
            raise AssertionError("supplied-object author imported a producer: " + fullname)
sys.meta_path.insert(0, NoProducer())
from hepta.hia_c_header import describe_object_abi, generate_object_header
from hepta.hia_program import verify_program
source, obj, receipt, inventory = [pathlib.Path(p).read_bytes() for p in sys.argv[2:6]]
options = {"export_inventory": json.loads(inventory),
           "foreign_buffer_exports": (("read_at", 8), ("write_at", 8), ("mixed", 8))}
program = verify_program(source)
value = describe_object_abi(program, obj, json.loads(receipt), **options)
header = generate_object_header(program, obj, json.loads(receipt), **options)
assert value["object_sha256"] in header
assert not blocked.intersection(sys.modules)
print(json.dumps({"object_sha256": value["object_sha256"], "producer_imports": []}))
"""
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", script, str(ROOT),
                                 str(self.source), str(self.object), str(receipt), str(inventory)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["object_sha256"], sha256(self.raw).hexdigest())

    def test_cli_requires_pinned_supplied_bytes_and_never_overwrites(self):
        with tempfile.TemporaryDirectory(prefix="hia-object-header-cli-") as directory:
            directory = Path(directory)
            receipt = directory / "receipt.json"
            inventory = directory / "inventory.json"
            output = directory / "hia.h"
            raw_receipt = (json.dumps(self.receipt) + "\n").encode()
            receipt.write_bytes(raw_receipt)
            inventory.write_text(json.dumps(self.inventory), encoding="utf-8")
            command = [sys.executable, "-B", "-m", "hepta.hia_c_header",
                       "--source", str(self.source), "--object", str(self.object),
                       "--build-receipt", str(receipt), "--export-inventory", str(inventory),
                       "--expected-object-sha256", sha256(self.raw).hexdigest(),
                       "--expected-build-receipt-sha256", sha256(raw_receipt).hexdigest(),
                       "--output", str(output)]
            for name, extent in BORROWED:
                command.extend(("--borrowed", f"{name}={extent}"))
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_text(), generate_object_header(
                self.program, self.raw, self.receipt, export_inventory=self.inventory,
                foreign_buffer_exports=BORROWED))
            original = output.read_bytes()
            receipt.write_bytes(raw_receipt + b"\n")
            stale = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("SHA-256 pin", stale.stderr)
            self.assertEqual(output.read_bytes(), original)
            receipt.write_bytes(raw_receipt)
            existing = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(existing.returncode, 0)
            self.assertEqual(output.read_bytes(), original)

    @unittest.skipUnless(platform.system() == "Linux" and
                         platform.machine().lower() in {"x86_64", "amd64"},
                         "real C callers require Linux x86-64")
    def test_gcc_and_clang_call_all_four_abis_from_supplied_object(self):
        for name in ("ld", "gcc", "clang"):
            self.assertIsNotNone(shutil.which(name), "required actual caller compiler: " + name)
        with tempfile.TemporaryDirectory(prefix="hia-object-c-callers-") as directory:
            directory = Path(directory)
            (directory / "hia.h").write_text(generate_object_header(
                self.program, self.raw, self.receipt, export_inventory=self.inventory,
                foreign_buffer_exports=BORROWED), encoding="utf-8")
            (directory / "caller.c").write_text(C_CALLER, encoding="utf-8")
            library = directory / "actual.so"
            linked = subprocess.run(["ld", "-shared", "-z", "noexecstack", str(self.object),
                                     "-o", str(library)], capture_output=True, text=True, timeout=30)
            self.assertEqual(linked.returncode, 0, linked.stderr)
            original_library = library.read_bytes()
            for compiler in ("gcc", "clang"):
                binary = directory / ("caller-" + compiler)
                built = subprocess.run([compiler, "-std=c11", "-Werror", "-Wall", "-Wextra",
                                        "-pedantic", "-O2", "caller.c", str(library),
                                        "-o", str(binary)], cwd=directory,
                                       capture_output=True, text=True, timeout=30)
                self.assertEqual(built.returncode, 0, built.stderr)
                for case in ("scalar", "readonly", "mutable", "mixed"):
                    with self.subTest(compiler=compiler, case=case):
                        called = subprocess.run([str(binary), case], cwd=directory,
                                                capture_output=True, text=True, timeout=10)
                        self.assertEqual(called.returncode, 0, called.stderr)
            self.assertEqual(self.object.read_bytes(), self.raw)
            self.assertEqual(library.read_bytes(), original_library)


if __name__ == "__main__":
    unittest.main()
