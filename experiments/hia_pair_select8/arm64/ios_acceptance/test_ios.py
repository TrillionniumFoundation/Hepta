"""Offline tests. Host C stubs test the caller. Optional LLD fixtures test the image reader."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BUNDLES, binary, entries, inspect_bundles, prepare
from model import (KEYS, PLATFORM, compare_all, digest, linked, machine_orders, other_sdk,
                   table, validate_object, variant)
from prove import read_build

ROOT = HERE.parents[3]
LLD = None
CC = "cc"


class IOSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.tmp.name)
        cls.rows = table(ROOT)
        for sdk in PLATFORM:
            out = cls.directory / sdk
            subprocess.run([sys.executable, "-I", "-B", str(HERE / "build.py"), "--root", str(ROOT),
                            "--sdk", sdk, "--output", str(out), "--objects-only"], check=True,
                           stdout=subprocess.PIPE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exact_and_derived_objects(self):
        for sdk in PLATFORM:
            out = self.directory / sdk
            actual, apps, texts = read_build(self.rows, out)
            self.assertEqual((actual, apps), (sdk, 0))
            self.assertEqual(compare_all(self.rows, texts)["refuted"], 104)
            report = json.loads((out / "report.json").read_bytes())
            self.assertEqual(report["object_bit_changes_rejected"], 2304)
            for k, r in self.rows.items():
                original = r["device"]
                obj = (out / k / "calculate.o").read_bytes()
                delta = [i for i in range(len(original)) if obj[i] != original[i]]
                self.assertEqual(delta, [] if sdk == "iphoneos" else [192])
                self.assertEqual(obj.replace(b"_calculate", b"_pair_" + k.encode()),
                                 (out / "suite" / ("pair_" + k + ".o")).read_bytes())
                self.assertEqual(obj[320:332], r["text"])
                self.assertEqual(len(obj), 364)

    def test_negative_platform_symbol_and_all_132_wrong_identities(self):
        for k, row in self.rows.items():
            obj = variant(row, "iphoneos", "calculate")
            wrong = [(r, "iphoneos", "calculate") for k2, r in self.rows.items() if k2 != k]
            for args in wrong + [(row, "iphonesimulator", "calculate"), (row, "iphoneos", "pair_" + k)]:
                with self.assertRaises(ValueError):
                    validate_object(obj, *args)
            with self.assertRaises(ValueError):
                validate_object(obj + bytes(1), row, "iphoneos", "calculate")

    def test_wrong_instruction_or_permutation(self):
        for code in ["1f0001eb0030811ac0035fd6", "1f00016b00b0811ac0035fd6",
                     "1f00016b0030811a00005fd6", "1f00016b0030819ac0035fd6"]:
            with self.assertRaises(ValueError):
                machine_orders(bytes.fromhex(code))
        texts = {k: row["text"] for k, row in self.rows.items()}
        texts["0000"], texts["0001"] = texts["0001"], texts["0000"]
        with self.assertRaisesRegex(ValueError, "diagonal"):
            compare_all(self.rows, texts)

    def test_caller_with_host_stubs(self):
        out = self.directory / "iphoneos"
        with tempfile.TemporaryDirectory() as tmp:
            harness = Path(tmp) / "host.c"
            app = Path(tmp) / "host"
            for bundle, wrong in [(b, False) for b in BUNDLES] + [("suite", True)]:
                work = out / bundle
                defs = ["#include <stdint.h>", "#include <stdio.h>",
                        "int hia_run(char *, size_t);",
                        "int main(void) { char b[2048]; if (hia_run(b, 16) != 2) return 3;",
                        "int s = hia_run(b, sizeof b); puts(b); return s; }"]
                for k, symbol in entries(bundle).items():
                    op, flip = bytes.fromhex(k)
                    cond = ("==", "!=", "<", "<=", ">", ">=")[op]
                    if wrong and k == "0000":
                        flip ^= 1
                    defs.append("uint32_t %s(uint32_t x,uint32_t y) {return x %s y ? %s;}"
                                % (symbol, cond, "y:x" if flip else "x:y"))
                harness.write_text("\n".join(defs) + "\n", encoding="ascii")
                subprocess.run([CC, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                                "-I", str(work), str(HERE / "Vectors.c"), str(harness),
                                "-o", str(app)], check=True)
                p = subprocess.run([str(app)], stdout=subprocess.PIPE)
                self.assertEqual(p.returncode, int(wrong))
                record = json.loads(p.stdout)
                self.assertEqual(record["manifest_sha256"], digest((work / "manifest.json").read_bytes()))
                self.assertEqual(record["calls"], 131328 * len(entries(bundle)))
                self.assertEqual(record["status"], "FAIL" if wrong else "PASS")
                self.assertEqual([k for k, n in record["mismatches"].items() if n],
                                 ["0000"] if wrong else [])

    def test_lld_macho_fixtures_never_run(self):
        if LLD is None:
            self.skipTest("optional --lld path to a multi-flavor LLVM linker")
        for sdk in PLATFORM:
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                builds = prepare(self.rows, out, sdk)["bundles"]
                for bundle in BUNDLES:
                    work = out / bundle
                    exe = binary(work)
                    exe.parent.mkdir()
                    names = list(entries(bundle).values())
                    target = "ios" if sdk == "iphoneos" else "ios-simulator"
                    cmd = [str(LLD), "-flavor", "darwin", "-arch", "arm64", "-platform_version",
                           target, "16.0", "16.0", "-no_adhoc_codesign", "-e", "_" + names[0],
                           "-o", str(exe)]
                    subprocess.run(cmd + [str(work / (s + ".o")) for s in names], check=True)
                result = inspect_bundles(self.rows, out, sdk, builds)
                self.assertEqual(result["linked_bit_changes_rejected"], 2304)
                self.assertEqual(result["linked_wrong_platform_rejected"], 13)
                data = binary(out / "0000").read_bytes()
                with self.assertRaises(ValueError):
                    linked(data, other_sdk(sdk), {"calculate": self.rows["0000"]["text"]})
                with self.assertRaises(ValueError):
                    linked(data, sdk, {"calculate": self.rows["0001"]["text"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--cc", default=CC)
    parser.add_argument("--lld", type=Path)
    args = parser.parse_args()
    ROOT, CC, LLD = args.root.resolve(), args.cc, args.lld
    unittest.main(argv=[sys.argv[0]], verbosity=2)
