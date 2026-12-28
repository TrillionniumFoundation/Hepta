"""Trusted Pair8 bytes through the actual Agent build and verification journal, without loading code."""
from argparse import ArgumentParser
from contextlib import closing, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from hepta import hia_pair8, hia_pair8_build as build, hia_pair8_package as package
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, digest, wire
from hepta.hia_assurance_profile import REQUIRED_CLAIMS
from hepta.hia_pair8_build_service import Pair8BuildService
from hepta.hia_pair8_release import _read_snapshot
from hepta.hia_proof_contract import SAFE_CORE_METHOD, proof_result
from tests import test_hia_pair8_release as original


@unittest.skipUnless(original.AVAILABLE, "Linux x86-64, Z3 and GNU ld required")
class BuildTests(unittest.TestCase):
    cli = original.CheckedPublication.cli

    @classmethod
    def setUpClass(cls):
        f = original.CheckedPublication
        cls.addClassCleanup(f.doClassCleanups)
        f.setUpClass()
        cls.work, cls.payload = f.work, f.payload
        cls.package = cls.work/"reviewed.json"
        cls.package.write_bytes(cls.payload)
        cls.state = cls.work/"build"
        cls.artifacts = cls.state/"artifacts"
        cls.linker = original.digest(Path(shutil.which("ld")).read_bytes())
        cls.command = ["recheck-pair8-package", str(cls.package), "--expected-sha256", original.digest(cls.payload)]
        cls.worker = cls.command + f.flags
        cls.selected = cls.worker + ["--expected-linker-sha256", cls.linker]
        cls.new = cls.selected + ["--new-native-build-root", str(cls.state)]
        creator = cls()
        creator.env = dict(f.env, PATH=str(Path(shutil.which("ld")).parent))
        cls.report = creator.cli(cls.new)
        cls.env = f.env  # no linker in PATH during proof replay
        cls.native = cls.report["native_build_refinement"]
        cls.original = cls.report["worker_release_evidence"]
        cls.pins = cls.native["build_receipt_sha256"], cls.native["refinement_receipt_sha256"]
        cls.old = cls.selected + ["--recheck-native-build-root", str(cls.state),
                                "--expected-build-receipt-sha256", cls.pins[0],
                                "--expected-refinement-receipt-sha256", cls.pins[1]]
        cls.parser = ArgumentParser(allow_abbrev=False)
        package.add_package_commands(cls.parser.add_subparsers(dest="hia_action", required=True))
        cls.args = cls.parser.parse_args(cls.old)
        cls.service = Pair8BuildService(cls.work/"disposable", json.loads(cls.payload), cls.original, cls.linker)
        cls.addClassCleanup(cls.service.close)

    def read(self, pin):
        return json.loads((self.artifacts/pin).read_bytes())

    def test_real_hia_build_receipts_and_no_execution(self):
        def inventory():
            with closing(sqlite3.connect((self.state/"state.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
                return list(db.iterdump())
        before = inventory()
        self.assertEqual(self.report, self.cli(self.old))
        self.assertEqual(before, inventory())
        self.assertNotIn(str(self.work), json.dumps(self.report))
        self.assertEqual(self.native["method"], SAFE_CORE_METHOD)
        self.assertEqual(self.native["selection"]["worker_evidence_sha256"], digest(self.original))
        self.assertEqual(self.native["subject_sha256"], self.original["subject_sha256"])
        self.assertEqual(self.native["required_claims_checked"], list(REQUIRED_CLAIMS))
        self.assertIs(self.original["native_build_receipt_checked"], False)
        self.assertIs(self.native["native_build_receipt_checked"], True)
        self.assertEqual(set(self.native["outstanding"]), {"baseline_equivalence", "loaded_bytes", "adoption", "future_calls"})
        for flag in ("checked_release_available", "slot_adopted", "execution_authority", "deployment_authority",
                     "evaluation_baseline_bound", "native_execution_observed", "loaded_bytes_bound", "release_qualified"):
            self.assertIs(self.native[flag], False)
        record, checked = map(self.read, self.pins)
        self.assertEqual(record["schema"], "hepta.hia.agent.build.v1")
        self.assertEqual(checked["schema"], "hepta.hia.agent.verification.v1")
        self.assertEqual(checked["subject"]["build_receipt"]["sha256"], self.pins[0])
        self.assertEqual(record["native_artifact"], checked["subject"]["native_artifact"])
        self.assertEqual(record["native_build"]["selection"], self.native["selection"])
        self.assertNotIn("execution_subject", record)
        self.assertEqual(record["verification_receipts"][0]["sha256"], self.native["core_receipt_sha256"])
        self.assertEqual(record["object_artifact"]["sha256"], self.native["subject_sha256"]["object"])
        self.assertEqual(record["native_artifact"]["sha256"], self.native["subject_sha256"]["image"])
        doc = json.loads(self.payload)
        self.assertEqual(self.native["machine_query_sha256"],
                         [item["query_sha256"] for item in doc["proof"]["machine_queries"]])
        self.assertEqual(len(self.native["machine_query_sha256"]), 5)
        for row in doc["proof"]["machine_queries"]:
            self.assertEqual((self.artifacts/row["query_sha256"]).read_bytes(), row["smt2"].encode())

    def test_no_ambient_entry_or_partial_selection(self):
        self.assertNotIn("native_build_refinement", self.cli(self.worker))
        for flags in (self.new, self.selected, self.old[:-2], self.command+self.new[-4:],
                      self.command+self.old[-6:], self.worker+self.old[-6:], self.old[:-1]+["broken"]):
            with self.subTest(flags=flags[-2:]), self.assertRaises(ValueError):
                build.select_native_build(self.parser.parse_args(flags), flags[:len(self.worker)] == self.worker)
        for extra in (self.old[-2:], self.new[-2:]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.parser.parse_args(self.old+extra)
        for changed in (self.old[:-1]+["0"*64], self.command+self.new[-4:]):
            self.assertEqual(self.cli(changed, expected=2)["code"], "E_HIA_PAIR8_PACKAGE")

    def test_no_execution_or_ordinary_service_authority(self):
        for tool in ("hia_evaluate", "hia_adopt", "hia_rollback", "hia_describe"):
            with self.subTest(tool=tool), self.assertRaises(AgentRejected):
                self.service.call(tool, {})
        for operation in (self.service.acquire_slot, self.service.invoke_lease, self.service.release_slot):
            with self.assertRaises(AgentRejected):
                operation()
        with closing(HIAAgentService(self.work/"ordinary")) as ordinary, _read_snapshot(self.state, ordinary) as (normal, _):
            self.assertEqual(normal.catalog_sha256, self.service.catalog_sha256)
            self.assertNotEqual(normal.identities["backend_sha256"], self.service.identities["backend_sha256"])
            receipt = self.read(self.pins[1])
            subject = receipt["subject"]
            with self.assertRaisesRegex(AgentRejected, "different native subject"):
                normal._build_inputs(subject["build_receipt"], receipt["context"], subject["native_artifact"])

    def test_fresh_solver_required_no_build_on_recheck(self):
        with patch.object(hia_pair8, "build_pair8", side_effect=AssertionError), patch(
                "hepta.hia_pair8_build_service._prove_supplied", side_effect=ValueError("unproved")) as prove:
            with self.assertRaisesRegex(ValueError, "unproved"):
                build.verify_build(self.args, self.payload, self.original)
            prove.assert_called_once()

    def test_refuse_changed_artifacts(self):
        proof = self.read(self.pins[1])
        refs = [*self.pins, self.native["core_receipt_sha256"], proof["checks"][0]["evidence_artifact"]["sha256"],
                proof["checks"][0]["assumptions_artifact"]["sha256"], *self.native["subject_sha256"].values(),
                *self.native["machine_query_sha256"]]
        for pin in refs:
            path = self.artifacts/pin
            raw = path.read_bytes()
            def replace(data):
                path.chmod(0o600)
                path.write_bytes(data)
                path.chmod(0o400)
            try:
                replace(bytes([raw[0]^1])+raw[1:])
                with self.subTest(pin=pin), self.assertRaises(ValueError):
                    with _read_snapshot(self.state, self.service) as (reader, _):
                        build._protocol(reader, pins=self.pins)
            finally:
                replace(raw)

    def test_replay_binds_journal_and_frozen_deadline(self):
        with closing(sqlite3.connect(self.state/"state.sqlite3", isolation_level=None)) as db:
            for table, field, where, changed in (("requests", "digest", "tool='hia_emit'", "0"*64),
                                                  ("contexts", "created_ns", "1=1", "0")):
                current, = db.execute(f"SELECT {field} FROM {table} WHERE {where}").fetchone()
                try:
                    db.execute(f"UPDATE {table} SET {field}=? WHERE {where}", (changed,))
                    with self.subTest(field=field), self.assertRaises(ValueError):
                        build.verify_build(self.args, self.payload, self.original)
                finally:
                    db.execute(f"UPDATE {table} SET {field}=? WHERE {where}", (current,))

    def test_scope_checks_reject_partial_solver_and_wrong_selectors(self):
        record = self.read(self.pins[1])
        check, = record["checks"]
        proof = self.read(check["evidence_artifact"]["sha256"])
        def consume(evidence, profile=check["profile"]):
            return proof_result(claim="lowering_refinement", status="proved", domain=check["domain"],
                subject=check["subject"], profile=profile, installation=self.service.identities, evidence=evidence)
        self.assertEqual(consume(proof), proof["proof_binding"])
        with self.assertRaises(ValueError):
            consume(proof, self.service.profiles["backend"])
        for mutate in (lambda p: p["validation"].update(complete=False),
                       lambda p: p["validation"]["obligations"][0].update(result="unknown"),
                       lambda p: p["validation"]["checker"].update(producer_reemission_used=True),
                       lambda p: p["artifact_binding"].update(final_image_sha256="0"*64),
                       lambda p: p["queries"].pop(), lambda p: p.update(service_profile="other")):
            bad = deepcopy(proof)
            mutate(bad)
            with self.assertRaises(ValueError):
                consume(bad)

    def test_wrong_linker_or_build_pin_rejects_without_regeneration(self):
        for option in ("--expected-linker-sha256", "--expected-build-receipt-sha256"):
            changed = self.old.copy()
            changed[changed.index(option)+1] = "0"*64
            with self.subTest(option=option), self.assertRaises(ValueError):
                build.verify_build(self.parser.parse_args(changed), self.payload, self.original)

    def test_equivalent_but_different_compilation_cannot_be_retained(self):
        from hepta.hia_agent_assembly import assemble_program
        other = hia_pair8.build_pair8(assemble_program(original.SOURCE.replace("compare.lt", "compare.le")))
        trial = self.new[:-1]+[str(self.work/"different")]
        with patch.object(hia_pair8, "build_pair8", return_value=other) as produce, self.assertRaises(ValueError):
            package.package_command(self.parser.parse_args(trial))
        produce.assert_called_once()
        db = (self.work/"different"/"state.sqlite3").as_uri()
        with closing(sqlite3.connect(db+"?mode=ro", uri=True)) as store:
            self.assertFalse(store.execute("SELECT 1 FROM artifacts WHERE kind='build-receipt'").fetchone())

    def test_linker_pin_checked_before_process_start(self):
        from hepta.hia_agent_assembly import assemble_program
        with patch.object(hia_pair8, "_run_logged", side_effect=AssertionError), self.assertRaises(ValueError):
            hia_pair8.build_pair8(assemble_program(original.SOURCE), expected_linker_sha256="0"*64)
