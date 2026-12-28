"""Offline checks of fixed sources, transcripts and failure sensitivity."""
import argparse
import copy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import CLIS, FILTERS, IMAGES, SOURCES, TOOLS, combine, digest, inventory, json_filter, reject_frames

ROOT = HERE.parents[2]
REPORT = HERE / "reseed.json"


class ReseedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = inventory(ROOT)
        cls.report = json.loads(REPORT.read_bytes())

    def test_hia_sources(self):
        from hepta.hia_agent_assembly import assemble_program
        checked = {k: assemble_program(raw).sha256 for k, raw in self.files.items()}
        self.assertEqual(checked, self.report["core_pins"])
        self.assertEqual(checked["selfhost_elf"], "41ebd61dff2d86c168e1bf4c62ac5ff7ce10afa442d24840219fda36e7d9e767")
        self.assertEqual(checked["reseed"], "270e34f31badd45df9a5a631337d523f93643c1506305593e9a950770b673cb7")
        self.assertEqual(combine(ROOT), self.files["reseed"])
        for k in ("json_decode", "json_canonical"):
            with self.assertRaises(ValueError):
                json_filter(self.files[k] + b"\n")

    def test_failures_cross_the_sealed_transport(self):
        frames = dict(reject_frames(bytes(854081)))
        self.assertEqual(len(frames), 10)
        self.assertEqual(len(set(frames.values())), 10)
        self.assertTrue(all(56 < len(raw) <= 1048576 and raw != bytes(854081) for raw in frames.values()))
        self.assertEqual(frames["text"][225457], 4)
        self.assertEqual(frames["text-last"][853564], 4)

    def check_transcript(self, report):
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["source_pins"], SOURCES)
        self.assertEqual(report["images"], IMAGES)
        self.assertEqual(report["filters"], FILTERS)
        self.assertEqual(report["compiler_clis"], CLIS)
        self.assertEqual(report["b3_seed_count"], len(TOOLS))
        self.assertEqual(report["b3_seed_fills"], [0, 90])
        self.assertEqual(report["driver_pins"], {p: digest((HERE / p).read_bytes()) for p in
                          ("run.py", "source.py", "json-limits.hepta.inc", "reseed.hepta")})
        worker = report["worker"]
        self.assertTrue(worker["producer"]["owner_reaped"])
        self.assertTrue(worker["producer"]["native_admission"])
        self.assertIsNone(worker["publication"])
        self.assertEqual(worker["object"]["object_sha256"], IMAGES["selfhost_elf"])
        self.assertEqual(worker["producer"]["intake"], {"json_decode_identity": 3,
                         "json_canonical_identity": 1, "core_admission_identity": 1})
        for k in ("execution_authority_granted", "release_qualified", "semantic_proof",
                  "new_m3_installation", "external_linker_used"):
            self.assertIs(report[k], False)
        self.assertEqual(len(report["calls"]), 4)
        failures = []
        first = None
        for calls in report["calls"]:
            rows = {name: (role, inp, size, out) for name, role, inp, status, size, out in calls if status == 0}
            self.assertEqual(len(rows), 28)
            if first is None:
                first = rows
            self.assertEqual(rows, first)
            for name, role, inp, status, size, out in calls:
                if status:
                    self.assertEqual((status, size, out), (2, 0, digest(b"")))
                    failures.append(name)
            for name in SOURCES:
                role, src, _, product = rows["rebuild-" + name]
                self.assertEqual((role, src, product), ("selfhost_exec", SOURCES[name], IMAGES[name]))
            for name, pin in FILTERS.items():
                self.assertEqual(rows["pack-" + name][3], pin)
            for name, pin in CLIS.items():
                self.assertEqual(rows["pack-" + name][2:], (854113, pin))
                self.assertEqual(rows["parse-" + name][1], SOURCES[name])
                raw = rows["parse-" + name][3]
                self.assertEqual(rows["decode-" + name][1], raw)
                self.assertEqual(rows["canonical-" + name][1], raw)
                core = rows["canonical-" + name][3]
                self.assertEqual(core, report["core_pins"][name])
                self.assertEqual(rows["admit-" + name], ("core_admission", core, 0, digest(b"")))
                role, actual, _, product = rows["emit-" + name]
                self.assertEqual((role, actual, product), ("cli-" + name, core, IMAGES[name]))
        self.assertEqual(len(failures), 16)
        self.assertEqual(len(set(failures)), 16)
        self.assertTrue(all(name.startswith("reject-") for name in failures))

    def test_transcript(self):
        self.check_transcript(self.report)

    def test_reject_transcript_changes(self):
        for index in (0, 1, 2, 3):
            changed = copy.deepcopy(self.report)
            row = next(r for r in changed["calls"][index] if r[0] == "emit-selfhost_exec")
            row[-1] = IMAGES["selfhost_elf"]
            with self.assertRaises(AssertionError):
                self.check_transcript(changed)
        changed = copy.deepcopy(self.report)
        changed["calls"][0] = [r for r in changed["calls"][0] if r[0] != "reject-text"]
        with self.assertRaises(AssertionError):
            self.check_transcript(changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    ROOT, REPORT = args.root.resolve(strict=True), args.report
    sys.path.insert(0, str(ROOT))
    unittest.main(argv=[sys.argv[0]], verbosity=2)
