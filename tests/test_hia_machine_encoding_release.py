"""Release-gate admission controls; these fixtures execute no native code."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_machine_encoding_release as gate


class MachineEncodingReleaseSourceTests(unittest.TestCase):
    def test_package_has_exact_independently_parsed_members(self):
        from tests.test_hia_release_install import reference_unpack
        files = {"profile.json": b"{}\n", "machine-encoding.image.bin": b"image fixture"}
        self.assertEqual(reference_unpack(gate.package(files)),
                         {name.encode(): (0o400, raw) for name, raw in files.items()})
        for bad in ({}, {"../profile.json": b"x"}, {"profile.json": "x"}, {"a/b": b"x"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                gate.package(bad)

    def test_incomplete_cold_fails_before_creating_release_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold, output = root / "compiler", root / "cold", root / "new-release"
            compiler.write_bytes(b"non-executable admission fixture")
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                gate.qualify(output, compiler, cold)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError, "selected together"):
                gate.qualify(output, compiler, cold, source_builder_manifest=root / "missing")
            self.assertFalse(output.exists())

    def test_native_verified_profile_requires_source_pin_and_exact_member_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = "a" * 64
            files = {"profile.json": gate.wire({"schema": gate.PROFILE,
                     "source_manifest_sha256": pin, "encoder": None})}
            path = root / "profile.json"
            path.write_bytes(files[path.name])
            path.chmod(0o400)
            self.assertEqual(gate.worker_selection(root, files, pin), {})
            with self.assertRaisesRegex(ValueError, "admitted source"):
                gate.worker_selection(root, files, "b" * 64)
            path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, "identity differs"):
                gate.worker_selection(root, files, pin)
            path.chmod(0o400)
            path.unlink()
            outside = root.parent / (root.name + "-outside")
            try:
                outside.write_bytes(files["profile.json"])
                outside.chmod(0o400)
                path.symlink_to(outside)
                with self.assertRaisesRegex(ValueError, "identity differs"):
                    gate.worker_selection(root, files, pin)
            finally:
                outside.unlink(missing_ok=True)

    def test_installed_encoder_selection_uses_only_the_profile_manifest_pin(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = b"manifest fixture\n"
            pin = "a" * 64
            files = {"profile.json": gate.wire({"schema": gate.PROFILE,
                     "source_manifest_sha256": pin, "encoder": gate.digest(manifest)}),
                     "manifest.json": manifest, "machine-encoding.image.bin": b"image fixture"}
            for name, raw in files.items():
                (root / name).write_bytes(raw)
                (root / name).chmod(0o400)
            self.assertEqual(gate.worker_selection(root, files, pin),
                             {"encoding_manifest": str(root / "manifest.json"),
                              "encoding_manifest_sha256": gate.digest(manifest)})
            changed = dict(files)
            value = json.loads(changed["profile.json"])
            value["encoder"] = "b" * 64
            changed["profile.json"] = gate.wire(value)
            (root / "profile.json").chmod(0o600)
            (root / "profile.json").write_bytes(changed["profile.json"])
            (root / "profile.json").chmod(0o400)
            with self.assertRaisesRegex(ValueError, "pin differs"):
                gate.worker_selection(root, changed, pin)

    def test_borrowed_selection_requires_exact_checkout_before_io(self):
        absent = Path("absent-cold-input")
        with self.assertRaisesRegex(ValueError, "pinned checkout"):
            gate.qualify(absent, absent, absent, include_borrowed=True)

    def test_borrowed_pair_rejects_duplicate_or_mixed_subjects_and_lost_queries(self):
        profiles = ("word", "ranges")
        rows = [{"execution_profile": name, "complete": True, "worker_requests": 27,
                 "fresh_solver_replays": 50, "actual_owned_children": 3,
                 "native_artifact_sha256": digit * 64, "target_buffer_sha256": digit * 64,
                 "installation": {"backend_sha256": digit * 64},
                 "acceptance_profile": {"sha256": digit * 64}}
                for digit, name in zip("12", profiles)]
        gate.check_borrowed_pair(rows, profiles, "3" * 64)
        for pair in (rows[:1], rows[::-1], [rows[0], rows[0]]):
            with self.assertRaises(ValueError):
                gate.check_borrowed_pair(pair, profiles, "3" * 64)
        with self.assertRaises(ValueError):
            gate.check_borrowed_pair(rows, profiles, "2" * 64)
        for field, value in (("complete", False), ("fresh_solver_replays", 49),
                             ("worker_requests", 26), ("actual_owned_children", 2),
                             *((key, rows[0][key]) for key in ("native_artifact_sha256", "target_buffer_sha256",
                                                              "installation", "acceptance_profile"))):
            altered = deepcopy(rows)
            altered[1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.check_borrowed_pair(altered, profiles, "3" * 64)

    def test_claimed_success_without_process_records_cannot_qualify(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = {"complete": True, "transport": "worker", "case": "repeated",
                       "actual_owned_children": 3, "retained_query_sets": 9,
                       "repeated_emit_proof_evaluate_adopt_replayed": True,
                       "durable_lease_reopened": True, "released_lease_rejected": "E_HIA_LEASE"}
            (root / "tool-records.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "invocation accounting incomplete"):
                gate.summarize_case(root, fixture, {})
            for name, value in (("complete", False), ("transport", "direct"),
                                ("durable_lease_reopened", False), ("actual_owned_children", 0)):
                changed = deepcopy(fixture)
                changed[name] = value
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "qualification incomplete"):
                    gate.summarize_case(root, changed, {})


if __name__ == "__main__":
    unittest.main()
