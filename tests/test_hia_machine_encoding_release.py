"""Release-gate admission controls; these fixtures execute no native code."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_machine_encoding_release as gate


class MachineEncodingReleaseSourceTests(unittest.TestCase):
    def test_inline_case_preserves_all_u8_values_with_distinct_core(self):
        from hepta.hia_program import execute_program, verify_program
        from tools.qualify_hia_agent_scalar_call_execution import case_inputs
        _, source, changed, cases = case_inputs("inline")
        before, after = verify_program(source), verify_program(changed)
        self.assertNotEqual(before.sha256, after.sha256)
        self.assertEqual((len(source["functions"]), len(changed["functions"])), (4, 2))
        self.assertEqual([c["arguments"] for c in cases], [[x] for x in range(256)])
        for x, row in enumerate(cases):
            self.assertEqual(row["expected"]["values"], [(x - 3) % 256])
            self.assertEqual(execute_program(after, row["function"], [x])["values"],
                             row["expected"]["values"])

    def test_checked_release_requires_the_exact_relation_on_evaluation_and_adoption(self):
        def row(name, args, result):
            return {"tool": name, "arguments": args, "response": {"result": result}}

        def emit(value):
            return row("hia_emit", {}, {"candidate": {"sha256": "core-" + value},
                "native_artifact": {"sha256": value}, "build_receipt": "build-" + value})

        base, candidate = emit("left"), emit("right")
        relation = row("hia_verify", {"claims": ["behavior_equivalence"],
            "base_program": {"sha256": "core-left"}, "candidate": {"sha256": "core-right"}},
            {"checks": [{"claim": "behavior_equivalence", "status": "proved"}],
             "verification_receipt": "relation"})
        evaluate = row("hia_evaluate", {"baseline_artifact": {"sha256": "left"},
            "candidate_artifact": {"sha256": "right"}, "verification_receipts": ["relation"],
            "build_receipt": "build-right"}, {"evaluation_receipt": "eval"})
        adopt = row("hia_adopt", {"evaluation_receipt": "eval", "verification_receipts": ["relation"],
            "candidate_artifact": {"sha256": "right"}}, {"active_artifact": {"sha256": "right"}})
        records = [base, candidate, candidate, relation, evaluate, evaluate, adopt, adopt]
        result = {"case": "inline", "evaluation": evaluate["response"]["result"],
                  "acceptance_profile": {"id": "hia-checked-release-v1"}}
        self.assertEqual(gate.release_images(records, result), ("left", "right"))
        with self.assertRaisesRegex(ValueError, "checked release not selected"):
            gate.release_images(records, {"case": "inline"})
        with self.assertRaisesRegex(ValueError, "release proof"):
            gate.release_images(records[:3] + records[4:], result)
        for index, field, value in ((3, "base_program", {"sha256": "core-right"}),
                                    (4, "baseline_artifact", {"sha256": "right"}),
                                    (6, "verification_receipts", [])):
            changed = deepcopy(records)
            changed[index]["arguments"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.release_images(changed, result)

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
