"""Explicit scaled affine plan v2 proof, exact immutable publication and actual x64 ABI."""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import ctypes
import _ctypes
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_x64_scaled_affine_object, validate_x64_scaled_affine_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.hia_x64_scalar_leaf_module_validation import (
    bind_x64_leaf_module_object,
    validate_x64_leaf_module_object,
)
from hepta.native_mapping_identity import verify_loaded_symbols
from tests.test_hia_x64_scalar_leaf_module_plan import ABI_ASSEMBLY

FIXTURE = Path(__file__).parent / "fixtures" / "hia_x64_scaled_affine"
COEFFICIENTS = (3, 5, 10, 17, 63, 65537)
NAMES = tuple(f"affine{k}" for k in COEFFICIENTS)
OBJECT_SHA = "df358de04dd28e5de724f9474cfa66faebfe3664a24dade51a7be1f4e88d6a4a"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class ScaledAffineObjectTests(unittest.TestCase):
    def setUp(self):
        self.program = assemble_program((FIXTURE / "affine.hepta").read_bytes())
        self.plan = (FIXTURE / "selected.plan.json").read_bytes()
        self.tmp = tempfile.TemporaryDirectory(prefix="hia-scaled-affine-v2-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def build(self):
        path = self.root / "selected.o"
        result = build_x64_scaled_affine_object(self.program, path, machine_plan=self.plan)
        self.assertTrue(result["ok"])
        self.assertEqual(result["object_sha256"], OBJECT_SHA)
        self.assertFalse(result["execution_authorized"])
        return path, result

    def test_actual_complete_supplied_proof_and_create_only(self):
        path, result = self.build()
        raw = path.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), OBJECT_SHA)
        independently = validate_x64_scaled_affine_object(self.program.canonical_bytes, raw)
        self.assertTrue(independently["ok"])
        self.assertFalse(independently["scope"]["producer_used"])
        self.assertEqual(tuple(x["name"] for x in independently["entries"]), NAMES)
        for row in independently["entries"]:
            self.assertEqual([o["actual"] for o in row["obligations"]], ["sat", "unsat", "unsat"])
        self.assertFalse(validate_x64_leaf_module_object(self.program.canonical_bytes, raw)["ok"])
        with self.assertRaises(ValueError):
            build_x64_scaled_affine_object(self.program, path, machine_plan=self.plan)
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(result["proof"]["object_sha256"], independently["object_sha256"])

    def test_exact_plan_version_and_intent_refusals(self):
        original = json.loads(self.plan)
        variants = []
        for label, update in (
            ("old-schema", lambda v: v.update(schema="hepta.hia.agent.x86_64.scalar-leaf-module-plan.v1")),
            ("wrong-core", lambda v: v.update(core_sha256="f" * 64)),
            ("wrong-scale", lambda v: v["functions"]["affine3"][0].update(scale=4)),
            ("wrong-magic", lambda v: v["functions"]["affine65537"][0].update(value=65536)),
            ("invalid-scale", lambda v: v["functions"]["affine3"][0].update(scale=3)),
            ("nonvolatile", lambda v: v["functions"]["affine3"][0].update(dst="rbx")),
            ("stack", lambda v: v["functions"]["affine3"][0].update(index="rsp")),
            ("imm8-overflow", lambda v: v["functions"]["affine17"][0].update(value=128)),
            ("noninteger", lambda v: v["functions"]["affine17"][0].update(value=True)),
            ("extra-control", lambda v: v["functions"]["affine3"].insert(1, {"op": "call"})),
            ("early-ret", lambda v: v["functions"]["affine3"].insert(0, {"op": "ret"})),
        ):
            bad = deepcopy(original)
            update(bad)
            variants.append((label, canonical(bad)))
        variants.append(("duplicate", self.plan[:-1] + b',"schema":"x"}'))
        variants.append(("noncanonical", self.plan + b"\n"))
        for label, raw in variants:
            with self.subTest(label=label):
                path = self.root / (label + ".o")
                with self.assertRaises(ValueError):
                    build_x64_scaled_affine_object(self.program, path, machine_plan=raw)
                self.assertFalse(path.exists())

    def test_independent_supplied_bytes_counterexample_and_structural_refusals(self):
        path, _ = self.build()
        raw = path.read_bytes()
        text, binding = bind_x64_leaf_module_object(raw, NAMES)
        at = raw.find(text)
        self.assertGreaterEqual(at, 64)
        first = at + binding["exports"]["affine3"]["offset"]
        mutant = bytearray(raw)
        self.assertEqual(mutant[first + 3] >> 6, 1)
        mutant[first + 3] = (mutant[first + 3] & 63) | (2 << 6)
        result = validate_x64_scaled_affine_object(self.program.canonical_bytes, bytes(mutant))
        self.assertFalse(result["ok"])
        witness = result["entries"][0]["obligations"][-1]
        self.assertEqual(witness["actual"], "sat")
        self.assertIn("counterexample", witness)
        for label, patch in (
            ("unreviewed-memory", {first + 2: 0x84}),
            ("wrong-prefix", {first: 0x49, first + 2: 0x25}),
            ("nonvolatile-index", {first + 3: 0x24}),
            ("branch", {first + 1: 0xeb}),
        ):
            with self.subTest(label=label):
                data = bytearray(raw)
                for idx, val in patch.items():
                    data[idx] = val
                refused = validate_x64_scaled_affine_object(self.program.canonical_bytes, bytes(data))
                self.assertFalse(refused["ok"])
        truncated = validate_x64_scaled_affine_object(self.program.canonical_bytes, raw[:-1])
        self.assertFalse(truncated["ok"])

    def test_actual_linked_loaded_full_sysv_and_wrapping_results(self):
        path, _ = self.build()
        text, binding = bind_x64_leaf_module_object(path.read_bytes(), NAMES)
        so = self.root / "selected.so"
        subprocess.run(["ld", "-shared", "-z", "noexecstack", "-o", str(so), str(path)], check=True)
        asm = self.root / "observe.S"
        asm.write_text(ABI_ASSEMBLY)
        checker = self.root / "observe.so"
        subprocess.run(["gcc", "-shared", "-fPIC", "-Wl,-z,noexecstack", "-o", str(checker), str(asm)], check=True)
        h = ctypes.CDLL(str(checker))
        h.check_entry.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64,
                                  ctypes.POINTER(ctypes.c_uint64)]
        h.check_entry.restype = ctypes.c_int
        mask = (1 << 64) - 1
        edge = (0, 1, 2, (1 << 63) - 1, 1 << 63, mask - 1, mask)
        rng = random.Random(20261226)
        vectors = [(x, y) for x in edge for y in edge] + [
            (rng.getrandbits(64), rng.getrandbits(64)) for _ in range(4096)
        ]
        with ExitStack() as stack:
            raw = so.read_bytes()
            fd, _ = _sealed_executable(raw)
            stack.callback(os.close, fd)
            self.assertEqual(os.pread(fd, len(raw) + 1, 0), raw)
            lib = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            stack.callback(_ctypes.dlclose, lib._handle)
            funcs = {n: getattr(lib, n) for n in NAMES}
            verify_loaded_symbols(fd, funcs)
            calls = 0
            for name, coefficient in zip(NAMES, COEFFICIENTS, strict=True):
                f = ctypes.cast(funcs[name], ctypes.c_void_p)
                entry = binding["exports"][name]
                expected = text[entry["offset"]:entry["offset"] + entry["size"]]
                self.assertEqual(ctypes.string_at(f.value, len(expected)), expected)
                output = ctypes.c_uint64()
                for x, y in vectors:
                    self.assertEqual(h.check_entry(f, x, y, ctypes.byref(output)), 1)
                    self.assertEqual(output.value, (coefficient * x + y) & mask)
                    calls += 1
                self.assertEqual(ctypes.string_at(f.value, len(expected)), expected)
            self.assertEqual(calls, 24870)


if __name__ == "__main__":
    unittest.main()
