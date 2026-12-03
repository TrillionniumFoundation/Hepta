"""The compact supplement preserves every location and the exact source identity."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tests.test_hia_agent_assembly import SOURCE
from tools.hia_source_locations import format_compact, locate_assembly


ROOT = Path(__file__).resolve().parents[1]
DUPLICATE = SOURCE.replace("b64:u64", "a64:u64").encode()


class CompactLocationTests(unittest.TestCase):
    def test_frozen_positions_are_preserved_in_order(self):
        cases = json.loads((ROOT / "tests/fixtures/hia_source_locations/cases.json").read_bytes())["cases"]
        seen = set()
        for case in cases:
            with self.subTest(case=case["id"]):
                raw = case["source"].encode()
                digest = sha256(raw).hexdigest()
                report = locate_assembly(raw, expected_sha256=digest)
                text = format_compact(report)
                self.assertTrue(text.endswith("\n"))
                header, *entries = text.splitlines()
                seen.add(report["status"])
                self.assertEqual(header, report["status"] + " " + digest)
                roles = ["related"] * len(report["related"])
                spans = list(report["related"])
                if report["primary"] is not None:
                    roles.insert(0, "primary")
                    spans.insert(0, report["primary"])
                self.assertEqual(len(entries), len(spans))
                for entry, role, span in zip(entries, roles, spans):
                    match = re.fullmatch(r"(primary|related) L(\d+):(\d+) \[(\d+),(\d+)\)", entry)
                    self.assertIsNotNone(match, entry)
                    self.assertEqual(match[1], role)
                    self.assertEqual(tuple(map(int, match.groups()[1:])), (
                        span["line"], span["column"], span["start_byte"], span["end_byte"]))
        self.assertEqual(seen, {"located", "unknown"})

    def test_accepted_and_stale_use_the_actual_source_digest(self):
        raw = SOURCE.encode()
        digest = sha256(raw).hexdigest()
        for pin, status in ((digest, "accepted"), ("0" * 64, "stale")):
            with self.subTest(status=status):
                report = locate_assembly(raw, expected_sha256=pin)
                self.assertEqual(format_compact(report), f"{status} {digest}\n")

    def test_cli_golden_bytes_legacy_default_and_stale_exit(self):
        digest = sha256(DUPLICATE).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.hepta"
            path.write_bytes(DUPLICATE)
            command = [sys.executable, "-B", str(ROOT / "tools/hia_source_locations.py"), str(path)]
            pin = ["--expected-sha256", digest]
            compact = subprocess.run(command + pin + ["--format", "compact"], capture_output=True, check=True)
            self.assertEqual(compact.stdout.decode(), (
                f"located {digest}\nprimary L6:3 [173,176)\nrelated L5:3 [133,136)\n"))
            default = subprocess.run(command + pin, capture_output=True, check=True)
            report = locate_assembly(DUPLICATE, expected_sha256=digest)
            self.assertEqual(default.stdout.decode(), json.dumps(report, sort_keys=True) + "\n")
            self.assertEqual(compact.stdout.decode(), format_compact(report))
            stale = subprocess.run(command + ["--expected-sha256", "0" * 64, "--format", "compact"],
                                   capture_output=True)
            self.assertEqual(stale.returncode, 2)
            self.assertEqual(stale.stdout.decode(), f"stale {digest}\n")
