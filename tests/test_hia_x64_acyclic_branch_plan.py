"""Closed acyclic HIA branch and CMOV plan: bytes, proofs, and actual ABI."""
from contextlib import ExitStack
from hashlib import sha256
import _ctypes
import ctypes
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_x64_acyclic_branch_object, validate_x64_acyclic_branch_object
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object, validate_x64_leaf_module_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from tests.test_hia_x64_scalar_leaf_module_plan import ABI_ASSEMBLY

FIXTURES = Path(__file__).parent / "fixtures" / "hia_x64_acyclic_branch"
NAME = "branch_mix"
EXPECTED = {
    "branch": ("a69b94228c7ec4b206adcdac052dc8e542c44191b0fd429e9c0545b896ab5249", 2, 9),
    "cmov": ("3c774faff4d43154279ae14b83642cf3cd0a0e9f33caedf15efefe7eba0c883b", 1, 5),
}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

class ExplicitAcyclicBranchTests(unittest.TestCase):
    def setUp(self):
        self.program = assemble_program((FIXTURES / "branch.hepta").read_bytes())
        self.tmp = tempfile.TemporaryDirectory(prefix="hia-branch-plan-v1-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def plan(self, name):
        return (FIXTURES / (name + ".plan.json")).read_bytes()

    def build(self, name):
        dest = self.root / (name + ".o")
        res = build_x64_acyclic_branch_object(self.program, dest, machine_plan=self.plan(name))
        self.assertTrue(res["ok"])
        self.assertFalse(res["execution_authorized"])
        self.assertEqual(sha256(dest.read_bytes()).hexdigest(), EXPECTED[name][0])
        return dest, res

    def test_independent_full_proof_and_prior_profile_refusal(self):
        for name, (_, paths, queries) in EXPECTED.items():
            with self.subTest(name=name):
                dest, res = self.build(name)
                raw = dest.read_bytes()
                independent = validate_x64_acyclic_branch_object(self.program.canonical_bytes, raw)
                self.assertTrue(independent["ok"])
                self.assertFalse(independent["producer_used"])
                self.assertFalse(independent["whole_abi_proved"])
                self.assertEqual(independent["paths"], paths)
                self.assertEqual(len(independent["obligations"]), queries)
                self.assertTrue(all(r["expected"] == r["actual"] for r in independent["obligations"]))
                self.assertFalse(validate_x64_leaf_module_object(self.program.canonical_bytes, raw)["ok"])
                with self.assertRaises(ValueError):
                    build_x64_acyclic_branch_object(self.program, dest, machine_plan=self.plan(name))
                self.assertEqual(dest.read_bytes(), raw)

    def test_wrong_legal_predicates_semantically_refuted_and_no_publication(self):
        for name in EXPECTED:
            dest, _ = self.build(name)
            raw = dest.read_bytes()
            text, binding = bind_x64_leaf_module_object(raw, (NAME,))
            self.assertEqual(binding["exports"][NAME]["offset"], 0)
            at = raw.find(text)
            self.assertGreaterEqual(at, 64)
            mutant = bytearray(raw)
            if name == "branch":
                self.assertEqual(text[3], 0x73)
                mutant[at + 3] = 0x72
            else:
                idx = text.index(b"\x0f\x43") + 1
                mutant[at + idx] = 0x42
            result = validate_x64_acyclic_branch_object(self.program.canonical_bytes, bytes(mutant))
            self.assertFalse(result["ok"])
            self.assertTrue(any(o["expected"] == "unsat" and o["actual"] == "sat" and
                                "counterexample" in o for o in result["obligations"]))
            p = json.loads(self.plan(name))
            p["instructions"][1 if name == "branch" else 4]["op"] = "jb8" if name == "branch" else "cmovb64"
            refused = self.root / ("wrong-" + name + ".o")
            with self.assertRaises(ValueError):
                build_x64_acyclic_branch_object(self.program, refused, machine_plan=canonical(p))
            self.assertFalse(refused.exists())

    def test_strict_source_plan_and_forward_edges(self):
        for label, update in (
            ("old-schema", lambda p: p.update(schema="hepta.hia.experimental.x64-unsigned-acyclic-branch-plan.v1")),
            ("wrong-core", lambda p: p.update(core_sha256="0"*64)),
            ("middle-instruction", lambda p: p["instructions"][1].update(delta=1)),
            ("backward", lambda p: p["instructions"][1].update(delta=-1)),
            ("outside", lambda p: p["instructions"][1].update(delta=127)),
            ("unknown-flags", lambda p: p["instructions"].pop(0)),
            ("nonvolatile", lambda p: p["instructions"][0].update(dst="rbx")),
            ("unreachable-tail", lambda p: p["instructions"].append({"op":"ret"})),
        ):
            with self.subTest(label=label):
                p = json.loads(self.plan("branch"))
                update(p)
                dest = self.root / (label + ".o")
                with self.assertRaises(ValueError):
                    build_x64_acyclic_branch_object(self.program, dest, machine_plan=canonical(p))
                self.assertFalse(dest.exists())
        dest, _ = self.build("branch")
        raw = dest.read_bytes()
        text, _ = bind_x64_leaf_module_object(raw, (NAME,))
        at = raw.find(text)
        for value in (0x00, 0xff, 0x01, 0x7f):
            mutant = bytearray(raw)
            mutant[at + 4] = value
            self.assertFalse(validate_x64_acyclic_branch_object(self.program.canonical_bytes, bytes(mutant))["ok"])
        self.assertFalse(validate_x64_acyclic_branch_object(self.program.canonical_bytes, raw[:-1])["ok"])

    def test_actual_linked_loaded_value_and_full_integer_abi(self):
        asm = self.root / "observe.S"
        asm.write_text(ABI_ASSEMBLY)
        sh = self.root / "observe.so"
        subprocess.run(["gcc", "-shared", "-fPIC", "-Wl,-z,noexecstack", "-o", str(sh), str(asm)], check=True)
        h = ctypes.CDLL(str(sh))
        h.check_entry.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64,
                                  ctypes.POINTER(ctypes.c_uint64)]
        h.check_entry.restype = ctypes.c_int
        mask = (1 << 64) - 1
        edges = (0, 1, 2, (1 << 63)-1, 1 << 63, mask-1, mask)
        rng = random.Random(20261227)
        vectors = [(x,y) for x in edges for y in edges] + [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096)]
        for name in EXPECTED:
            dest, _ = self.build(name)
            body, _ = bind_x64_leaf_module_object(dest.read_bytes(), (NAME,))
            so = self.root / (name + ".so")
            subprocess.run(["ld", "-shared", "-z", "noexecstack", "-o", str(so), str(dest)], check=True)
            with ExitStack() as stack:
                raw = so.read_bytes()
                fd, _ = _sealed_executable(raw)
                stack.callback(os.close, fd)
                self.assertEqual(os.pread(fd, len(raw)+1, 0), raw)
                lib = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                stack.callback(_ctypes.dlclose, lib._handle)
                fn = getattr(lib, NAME)
                verify_loaded_symbols(fd, {NAME: fn})
                address = ctypes.cast(fn, ctypes.c_void_p)
                self.assertEqual(ctypes.string_at(address.value, len(body)), body)
                output = ctypes.c_uint64()
                for x,y in vectors:
                    self.assertEqual(h.check_entry(address, x, y, ctypes.byref(output)), 1)
                    self.assertEqual(output.value, (x+y if x<y else x-y) & mask)
                self.assertEqual(ctypes.string_at(address.value, len(body)), body)
        self.assertEqual(len(vectors)*len(EXPECTED), 8290)

if __name__ == "__main__":
    unittest.main()
