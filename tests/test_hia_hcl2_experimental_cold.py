"""Source-bound experimental cold route controls; no native cold claim."""
import json
import struct
import subprocess
import sys
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from hashlib import sha256

from tools import qualify_hia_hcl2_experimental as candidate
from tools.hia_selfhost_contract import ROOT, PROFILE, validate_contract


class TestHcl2ColdSourceBoundary(unittest.TestCase):
    def test_all_exact_members_are_frozen_and_distinct(self):
        contract = validate_contract()
        members = contract["source_identity"]["files"]
        self.assertTrue(set(candidate.SOURCE_MEMBERS) <= members.keys())
        declaration = contract["experimental_hcl2_post_cold"]
        self.assertEqual(declaration["profile"], candidate.HCL2_PROFILE)
        self.assertEqual(declaration["authority"], "DENY_ALL")
        self.assertFalse(declaration["support_declaration_is_execution_evidence"])
        self.assertFalse(declaration["production_activated"])
        self.assertFalse(declaration["full_response_qualification"])
        self.assertFalse(declaration["default_or_MCP_changed"])
        self.assertEqual((declaration["qualification_wall_limit_seconds"],
                          declaration["cleanup_wall_limit_seconds"]), (180, 3))
        for role, source in candidate.SOURCE.items():
            raw = (ROOT / source).read_bytes()
            self.assertEqual(members[source], sha256(raw).hexdigest())
            self.assertEqual(members[source], candidate.DEFINITION[role][1])

    def test_historical_generator_refuses_repaired_predecessor_without_output(self):
        # Run the real generator from a disposable directory. It must refuse
        # before imports, assembly rendering, or any output writes.
        source = ROOT / "experiments/hia_hcl2_explicit_v9_20261224/generate.py"
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            generator = folder / "generate.py"
            shutil.copy2(source, generator)
            owned = folder / "predecessor"
            for relative in ("tools/generate_hia_core_loan_module_object.py",
                             "examples/hia_bootstrap/core_loan_module_object.hepta"):
                target = owned / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / relative).read_bytes() + b"\n")
            retained = {}
            for name in ("derivation.json", "core_loan_module_v9_object.hepta"):
                path = folder / name
                retained[path] = b"immutable historical evidence:" + name.encode()
                path.write_bytes(retained[path])
            result = subprocess.run([sys.executable, "-B", str(generator), str(owned)],
                                    capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Historical HCL2 predecessor identity mismatch", result.stderr)
            for path, raw in retained.items():
                self.assertEqual(path.read_bytes(), raw)

    def test_exact_packet_adaptation_and_typed_entry(self):
        for role, source in candidate.SOURCE.items():
            original = (ROOT / source).read_bytes()
            wire, entry = candidate.packet(role, original)
            self.assertEqual(wire[:8], b"HIACOLN2")
            self.assertEqual(struct.unpack_from("<Q", wire, 8)[0], 2)
            self.assertEqual(sha256(wire).hexdigest(), candidate.DEFINITION[role][3])
            expected = original.replace(b"hia.program.v8 ", b"hia.program.v9 ", 1)
            self.assertTrue(wire.endswith(expected))
            self.assertEqual(sha256(expected).hexdigest(), candidate.DEFINITION[role][2])
            self.assertTrue(entry.startswith(b".hia_core_loan_v2."))
            self.assertTrue(entry.endswith(b"p03060707r03e0e"))
            for bad in (original+b"\n", original[:-1],
                        original.replace(b"hia.program.v8", b"hia.program.v9", 1)):
                with self.subTest(role=role, bad=sha256(bad).hexdigest()), self.assertRaises(ValueError):
                    candidate.packet(role, bad)

    def test_invalid_cold_refuses_before_creating_output(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            compiler, cold = root/"compiler", root/"cold.json"
            compiler.write_bytes(b"not machine code")
            cold.write_text("{}")
            for func in (candidate.qualify, candidate.build_and_replay):
                with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                    func(root/"cannot-create", compiler, cold)
                self.assertFalse((root/"cannot-create").exists())

    def test_prototype_environment_refuses_before_reading(self):
        for key in candidate.PROTOTYPE_SELECTORS:
            with tempfile.TemporaryDirectory() as t, patch.dict("os.environ", {key:"1"}):
                root = Path(t)
                with self.assertRaisesRegex(ValueError, "Prototype selection"):
                    candidate.qualify(root/"no-output", root/"no-compiler", root/"no-cold")
                self.assertFalse((root/"no-output").exists())

    def test_old_source_members_rejected_by_actual_original_admission(self):
        # Construct a deliberately invalid source-only receipt. It has all the
        # original structural fields but omits actual HCL2 members. There is no
        # actual code or nested evidence and it must never pass admission.
        from tools.build_hia_json_preflight import current_sources
        checks = {
            'export_manifest_matches_qualification', 'isolated_python_without_site',
            'nested_full_qualification_pass', 'nested_process_exit_zero',
            'no_ancestor_git_identity', 'no_bytecode_cache_created',
            'no_inherited_home_or_python_cache', 'no_inherited_seed_or_successor_images',
            'origin_hashes_preserved', 'owned_process_tree_cleanup_confirmed',
            'source_export_hashes_preserved'}
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            compiler, cold = root/"compiler", root/"cold.json"
            raw = b"invalid fixture, never executed"
            compiler.write_bytes(raw)
            for omitted in candidate.SOURCE_MEMBERS:
                sources = current_sources()
                sources.pop(omitted)
                value = dict(schema="hepta.hia.selfhost-cold-replay.v1", profile=PROFILE,
                    status="COLD_SELFHOST_REPLAY_PASS", returncode=0,
                    checks={k: True for k in checks}, generation_sha256=[sha256(raw).hexdigest()]*3,
                    source_manifest=sources)
                cold.write_text(json.dumps(value))
                with self.subTest(omitted=omitted), self.assertRaisesRegex(ValueError, "source identity does not match"):
                    candidate.qualify(root/"no-output", compiler, cold)
                self.assertFalse((root/"no-output").exists())

    def test_missing_nested_report_never_passes_gate(self):
        # The actual old source admission path is separately checked above;
        # this control isolates nested evidence access and tests early refusal.
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            compiler, cold = root/"compiler", root/"cold.json"
            compiler.write_bytes(b"invalid fixture, never executed")
            cold.write_text(json.dumps({"nested_report": str(root/"missing")}))
            from tools.build_hia_json_preflight import current_sources
            with patch.object(candidate, "admit_cold_build", return_value=current_sources()):
                with self.assertRaises(FileNotFoundError):
                    candidate.qualify(root/"no-output", compiler, cold)
            self.assertFalse((root/"no-output").exists())


if __name__ == "__main__":
    unittest.main()
