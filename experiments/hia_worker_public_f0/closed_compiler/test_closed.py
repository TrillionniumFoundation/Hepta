"""Offline checks of the fixed policy and recorded source-to-object chain."""
import argparse
import copy
import json
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import (APPS, APPROVED, COMPONENTS, EXTRA, FLAT, OBJECTS, PACKER, SOURCE,
                    auxiliaries, digest, negative_sources, subjects)
from policy import source

ROOT = HERE.parents[2]
REPORT = HERE / "closed.json"


class ClosedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = subjects(ROOT)
        cls.report = json.loads(REPORT.read_bytes())

    def test_roster_and_entry(self):
        from hepta.hia_agent_assembly import assemble_program
        programs = auxiliaries(self.files)
        self.assertEqual({k: digest(raw) for k, raw in programs.items()}, SOURCE)
        compiled = {k: assemble_program(raw).sha256 for k, raw in {**programs, **self.files}.items()}
        self.assertEqual(compiled, self.report["auxiliary_and_input_core"])
        header = (HERE / "closed-entry.hepta.inc").read_text()
        self.assertEqual(header.count('{"function":"f44"}'), 10)
        for key, pin in APPROVED.items():
            for index, value in enumerate(struct.unpack("<QQQQ", bytes.fromhex(pin))):
                self.assertIn(f'{key}{index}:u64 = const() {{"value":{value}}}', header)

    def test_changed_support_refused(self):
        for k in APPROVED:
            with self.assertRaises(ValueError):
                source({**self.files, k: self.files[k] + b"\n"})
        self.assertEqual(len(dict(negative_sources(self.files))), 14)

    def test_copy_ranges_and_output_tag(self):
        self.assertEqual(struct.pack("<QQ", 8391173024907027827, 1718379871).rstrip(b"\0"), b"selfhost_elf")
        inventory = self.report["inventory"]
        # The gate itself stays in the seed. All other group members arrive as whole objects.
        target, incoming = 48 + 332012, 332012
        for k, start, dest in zip(COMPONENTS, (332076, 849100, 1075068), (332060, 848504, 1073896)):
            self.assertEqual((incoming + 64, target), (start, dest))
            target += inventory[k]["text_bytes"]
            incoming += inventory[k]["object_bytes"]
        self.assertEqual((incoming, target), (1703692, 1702004))

    def check_report(self, doc):
        self.assertEqual(doc["status"], "PASS")
        self.assertEqual(doc["source_roster"], APPROVED)
        self.assertEqual(doc["programs"], APPS)
        self.assertEqual(doc["renewed_from_objects"], [PACKER, *COMPONENTS])
        self.assertEqual(doc["drivers"], {p: digest((HERE / p).read_bytes()) for p in
                         ("policy.py", "verify.py", "closed-entry.hepta.inc", "match.hepta.inc",
                          "object-tag.hepta.inc", "rebuild-entry.hepta.inc")})
        for key in ("worker_changed", "external_linker", "semantic_proof", "execution_authority", "release_qualified"):
            self.assertIs(doc[key], False)
        self.assertEqual(len(doc["b3_calls"]), 19)
        self.assertEqual(len(doc["sealed_calls"]), 59)
        records = {name: (role, src, status, length, out) for name, role, src, status, length, out in doc["sealed_calls"]}
        self.assertEqual(len(records), 59)
        refused = {k for k in records if k.startswith("reject-")}
        self.assertEqual(len(refused), 21)
        for case in refused:
            self.assertEqual(records[case][2:], (2, 0, digest(b"")))
        for case, raw in negative_sources(self.files):
            self.assertEqual(records["reject-" + case][:2], ("pipeline", digest(raw)))
        for name, item in doc["inventory"].items():
            self.assertEqual(item["source_sha256"], APPROVED[name])
            self.assertEqual(item["object_sha256"], OBJECTS[name])
            self.assertEqual(item["text_sha256"], FLAT[name])
            expected = ("pipeline", APPROVED[name], 0, item["object_bytes"], OBJECTS[name])
            for prefix in ("direct-", "replay-"):
                self.assertEqual(records[prefix + name], expected)
            self.assertEqual(records["observe-parser-" + name][-1], item["wire_sha256"])
        self.assertEqual(set(doc["inventory"]), set(APPROVED))
        self.assertEqual(records["new-packer-frame"][1], OBJECTS[PACKER])
        self.assertEqual(records["new-packer-frame"][-1], records["new-packer"][1])
        self.assertEqual(records["new-packer"][-1], APPS["packer"])
        self.assertEqual(records["new-pipeline-frame"][-1], records["new-pipeline"][1])
        self.assertEqual(records["new-pipeline"], records["initial-pipeline"])
        self.assertEqual(records["new-pipeline"][-1], APPS["pipeline"])

    def test_transcript_and_controls(self):
        self.check_report(self.report)
        for label in ("direct-selfhost", "replay-core_admission", "new-pipeline", "reject-different-body"):
            variant = copy.deepcopy(self.report)
            row = next(r for r in variant["sealed_calls"] if r[0] == label)
            row[-1] = EXTRA["closed"]
            with self.assertRaises(AssertionError):
                self.check_report(variant)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    ROOT, REPORT = args.root.resolve(strict=True), args.report
    sys.path.insert(0, str(ROOT))
    unittest.main(argv=[sys.argv[0]], verbosity=2)
