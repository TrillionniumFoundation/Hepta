"""Offline policy, source and transcript checks. Never execute supplied binary files."""
import argparse
import copy
import json
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_seed import POLICIES, PRODUCTS, PROGRAMS, SEED, inputs, prior, validate_seed, digest

ROOT, REPORT = HERE.parents[2], HERE / "standalone.json"


class StandaloneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = prior(ROOT)
        cls.files = inputs(ROOT, cls.v)
        cls.report = json.loads(REPORT.read_bytes())

    def test_wrong_seed_is_not_run(self):
        for raw in (b"", bytes(628650), self.files["selfhost"]):
            with self.assertRaises(ValueError):
                validate_seed(raw, ROOT)

    def test_approval_source_delta(self):
        from hepta.hia_agent_assembly import assemble_program
        basic, extended = self.files["basic"], self.files["extended"]
        start = b"  branch found0 parse(text,words,arena) refuse()\n"
        delta = (HERE / "extend.hepta.inc").read_bytes()
        self.assertEqual(basic.replace(start, delta), extended)
        for name in ("closed", "rebuild", "core_admission_cli_packer"):
            words = struct.unpack("<4Q", bytes.fromhex(digest(self.files[name])))
            for word in words:
                self.assertIn(str(word).encode(), delta)
        self.assertEqual(struct.pack("<QQ", 8391173024907027827, 426904151391).rstrip(b"\0"), b"selfhost_exec")
        self.assertEqual(self.report["checked_core_sha256"],
                         {k: assemble_program(raw).sha256 for k, raw in self.files.items()})

    def test_packer_profile(self):
        original = self.files[self.v.PACKER].splitlines()
        changed = self.files["exec_packer"].splitlines()
        self.assertEqual(len(original), len(changed))
        changes = [(before, after) for before, after in zip(original, changed) if before != after]
        self.assertEqual(len(changes), 3)
        def number(line):
            return json.loads(line.split(b"const() ")[-1])["value"]
        self.assertEqual([number(after) - number(before) for before, after in changes], [1, 1 << 48, 1 << 8])

    def check(self, report):
        self.assertEqual(report["policies"], list(POLICIES))
        self.assertEqual(report["programs"], {**self.v.APPS, **PROGRAMS})
        self.assertEqual(report["issued"], PRODUCTS)
        self.assertEqual(report["seed_sha256"], SEED)
        self.assertEqual(report["source_sha256"], {k: digest(raw) for k, raw in self.files.items()})
        self.assertEqual(report["drivers"], {p: digest((HERE / p).read_bytes()) for p in
                         ("run_seed.py", "programs.py", "exec-tag.hepta.inc", "extend.hepta.inc", "handoff.hepta.inc")})
        self.assertEqual((report["completed"], report["refused"]), (102, 22))
        for field in ("cold_compiler_supplied", "module_installation_supplied", "external_linker",
                      "semantic_proof", "execution_authority", "release_qualified"):
            self.assertIs(report[field], False)
        a, b, c, d = report["stages"]
        self.assertEqual(a, d)
        self.assertEqual(b, c)
        for policy, rows in zip(POLICIES, (a, b, c, d)):
            self.assertEqual(len(rows), 15 if policy == "basic" else 47)
            cases = {name: (role, inp, status, n, out) for name, role, inp, status, n, out in rows}
            self.assertEqual(cases["build-exec"][-1], PROGRAMS[policy])
            for name, pin in PRODUCTS.items():
                role, inp, status, n, out = cases["issue-" + name]
                self.assertEqual((role, inp), (policy, digest(self.files[name])))
                if name == "selfhost" or policy == "extended":
                    self.assertEqual((status, out), (0, pin))
                else:
                    self.assertEqual((status, n, out), (2, 0, digest(b"")))
            for name, role, inp, status, n, out in rows:
                if name.startswith("deny-"):
                    self.assertEqual((status, n, out), (2, 0, digest(b"")))
            if policy == "extended":
                self.assertEqual(cases["recover-gate"][1], PRODUCTS["closed"])
                self.assertEqual(cases["recover-frame"][1], PRODUCTS["rebuild"])
                self.assertEqual(cases["recover-gate"][-1], self.v.EXTRA["closed"])
                self.assertEqual(cases["recover-frame"][-1], cases["wrap-rebuild"][1])
                self.assertEqual(cases["new-packer-frame"][1], self.v.OBJECTS[self.v.PACKER])
                self.assertEqual(cases["new-object"][-1], self.v.APPS["pipeline"])
                for name, pin in self.v.OBJECTS.items():
                    self.assertEqual(cases["regenerate-" + name][-1], pin)

    def test_reproduction_and_rollback(self):
        self.check(self.report)
        for i in range(4):
            changed = copy.deepcopy(self.report)
            row = next(r for r in changed["stages"][i] if r[0] == "issue-closed")
            row[3] = 2 if row[3] == 0 else 0
            with self.assertRaises(AssertionError):
                self.check(changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    ROOT, REPORT = args.root.resolve(strict=True), args.report
    unittest.main(argv=[sys.argv[0]], verbosity=2)
