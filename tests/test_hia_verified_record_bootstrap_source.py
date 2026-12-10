"""Bind fresh record bootstraps to source while retaining every old control."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import qualify_hia_verified_record_bootstrap as bootstrap

ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


class VerifiedRecordBootstrapSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = bootstrap.SOURCE.read_bytes()
        cls.binding = bootstrap.current_compiler_binding(cls.source)

    def test_exact_existing_construction_selects_source_and_image_without_a_new_pass(self):
        evidence = json.loads((ROOT / bootstrap.CONSTRUCTION).read_bytes())
        abi = evidence["native_abi"]
        self.assertEqual(pin(self.source), bootstrap.CURRENT_SOURCE)
        self.assertEqual(abi["experiment_source_pins"]["compiler"], bootstrap.CURRENT_SOURCE)
        for label in ("experimental-B1", "experimental-B2"):
            self.assertEqual(abi["generations"][label], self.binding["expected_compiler"])
        self.assertEqual(self.binding["historical_expected_compiler"], {
            "bytes": 641344,
            "sha256": "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9",
        })
        self.assertNotEqual(self.binding["expected_compiler"], self.binding["historical_expected_compiler"])
        for name in ("historical_qualification_reused", "full_cold_qualification", "whole_program_retirement"):
            self.assertIs(self.binding[name], False)

    def test_stale_partial_reformatted_and_mutable_compiler_sources_are_refused(self):
        changed = self.source[:100] + bytes([self.source[100] ^ 1]) + self.source[101:]
        for source in (self.source[:-1], self.source + b"\n", changed,
                       self.source.decode(), bytearray(self.source)):
            with self.subTest(kind=type(source).__name__), self.assertRaises(ValueError):
                bootstrap.current_compiler_binding(source)

    def test_changed_complete_construction_cannot_supply_a_compiler_or_qualification(self):
        path = ROOT / bootstrap.CONSTRUCTION
        original_read = Path.read_bytes
        raw = path.read_bytes()
        changes = [raw[:-1], raw + b"\n"]
        for field in ("whole_cold_qualified", "whole_release_qualified"):
            value = json.loads(raw)
            value[field] = True
            changes.append((json.dumps(value, indent=2, sort_keys=True) + "\n").encode())
        value = json.loads(raw)
        value["native_abi"]["generations"]["experimental-B2"] = self.binding["historical_expected_compiler"]
        changes.append((json.dumps(value, indent=2, sort_keys=True) + "\n").encode())
        for changed in changes:
            def altered(candidate):
                return changed if candidate == path else original_read(candidate)
            with self.subTest(pin=pin(changed)), patch.object(Path, "read_bytes", altered), \
                    self.assertRaisesRegex(ValueError, "complete record bootstrap construction evidence"):
                bootstrap.current_compiler_binding(self.source)

    def test_complete_construction_is_in_every_generation_terminal_manifest(self):
        before = bootstrap.manifest()
        self.assertEqual(before[bootstrap.CONSTRUCTION], bootstrap.CONSTRUCTION_PIN["sha256"])
        self.assertEqual(before[bootstrap.SOURCE.relative_to(ROOT).as_posix()], bootstrap.CURRENT_SOURCE["sha256"])
        self.assertEqual(before[Path(bootstrap.__file__).relative_to(ROOT).as_posix()],
                         pin(Path(bootstrap.__file__).read_bytes())["sha256"])
        path = ROOT / bootstrap.CONSTRUCTION
        original_read = Path.read_bytes
        def changed(candidate):
            raw = original_read(candidate)
            return raw + b"\n" if candidate == path else raw
        with patch.object(Path, "read_bytes", changed):
            after = bootstrap.manifest()
        self.assertNotEqual(after, before)
        self.assertEqual({name for name in before if before[name] != after[name]}, {bootstrap.CONSTRUCTION})

    def test_complete_original_bootstrap_checks_have_an_exact_source_inverse(self):
        raw = Path(bootstrap.__file__).read_bytes()
        lines = raw.splitlines(keepends=True)
        added = {"CURRENT_SOURCE", "CURRENT_COMPILER", "CONSTRUCTION", "CONSTRUCTION_PIN"}
        ranges = []
        found = set()
        for node in ast.parse(raw).body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id in added:
                found.add(node.targets[0].id)
                ranges.append((node.lineno - 1, node.end_lineno))
            elif isinstance(node, ast.FunctionDef) and node.name == "current_compiler_binding":
                found.add(node.name)
                self.assertEqual(lines[node.end_lineno:node.end_lineno + 2], [b"\n", b"\n"])
                ranges.append((node.lineno - 1, node.end_lineno + 2))
        self.assertEqual(found, added | {"current_compiler_binding"})
        for start, end in sorted(ranges, reverse=True):
            del lines[start:end]
        restored = b"".join(lines)
        changes = (
            (b'    value[CONSTRUCTION] = pin(ROOT / CONSTRUCTION)["sha256"]\n', b''),
            (b'    binding = current_compiler_binding(source)\n    expected = binding["expected_compiler"]\n', b''),
            (b'        "expected_compiler": expected, "source_binding": binding,\n',
             b'        "expected_compiler": {"bytes": EXPECTED_BYTES, "sha256": EXPECTED_SHA256},\n'),
            (b'receipt.get("produced_bytes") != expected["bytes"]', b'receipt.get("produced_bytes") != EXPECTED_BYTES'),
            (b'receipt.get("produced_sha256") != expected["sha256"]', b'receipt.get("produced_sha256") != EXPECTED_SHA256'),
        )
        for current, previous in changes:
            self.assertEqual(restored.count(current), 1)
            restored = restored.replace(current, previous)
        self.assertEqual(pin(restored), {
            "bytes": 10495,
            "sha256": "d63efa41af1c004b14b76cb34ffcd4da1fa4a822c5132c03bbd905965e375615",
        })

    def test_workflow_preserves_every_prior_step_and_binds_the_fresh_successor(self):
        raw = (ROOT / ".github/workflows/hia-native-record.yml").read_bytes()
        gate = b'          python -B tools/run_hia_unittest_gate.py tests.test_hia_verified_record_bootstrap_source\n'
        old = b'--compiler-sha ' + self.binding["historical_expected_compiler"]["sha256"].encode()
        current = b'--compiler-sha ' + self.binding["expected_compiler"]["sha256"].encode()
        self.assertEqual(raw.count(gate), 1)
        self.assertEqual(raw.count(current), 1)
        self.assertEqual(raw.count(old), 0)
        retained = raw.replace(gate, b'').replace(current, old)
        self.assertEqual(pin(retained), {
            "bytes": 7483,
            "sha256": "05bcc91fbe3f3158f4e9a9892722b2d7cf7d981cd85f831429378fc022ac98d0",
        })


if __name__ == "__main__":
    unittest.main()
