"""Live HIA proof and Worker report requirements before static Pair8 publication."""
from contextlib import closing, redirect_stderr
from hashlib import sha256
from importlib.util import find_spec
import json
import io
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_pair8, hia_pair8_package as package, hia_pair8_worker as worker
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_assurance_profile import PROFILE, REQUIRED_CLAIMS
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/"benchmarks/hia_checked_plan/minimum.hepta").read_text()
BASE = SOURCE.replace("compare.lt(x,y)", "compare.gt(y,x)")
AVAILABLE = (platform.system() == "Linux" and platform.machine() == "x86_64"
             and shutil.which("ld") and find_spec("z3"))


def digest(data):
    return sha256(data).hexdigest()


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and Z3 required")
class CheckedPublication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        work = cls.work = Path(tmp.name).resolve()
        cls.inputs, cls.core, cls.store = work/"inputs", work/"core", work/"store"
        cls.inputs.mkdir()
        original_inputs = work/"initial-inputs"
        original_inputs.mkdir()
        with closing(HIAAgentService(cls.core, artifact_roots=[original_inputs])) as service:
            cls.release_pin = service.resources["checked_release"]["sha256"]
            cls.scope = cls.core/"artifacts"/cls.release_pin
            client = ToolClient(service.call, validate=False)
            session = Session(client, prefix="proof-for-package")
            session.freeze({"schema":"hepta.hia.agent.workload.v1", "warmup_iterations":0, "repetitions":1,
                            "cases":[{"function":"calculate","arguments":[1,2]}]})
            a = session.import_program(BASE, format="hia-asm.v2")
            b = session.import_program(SOURCE, format="hia-asm.v2")
            proof = session.verify(b, base=a, claims=["core_admission", "behavior_equivalence"])
            cls.hia_key = client.records[-1]["arguments"]["request_key"]
            cls.receipt_pin = proof["verification_receipt"]["sha256"]
            cls.evidence = cls.core/"artifacts"/proof["checks"][-1]["evidence_artifact"]["sha256"]
            before, after = session.read(a), session.read(b)
            partial = session.verify(b, base=a, claims=["core_admission"])
            cls.partial = dict(worker_verification_key=client.records[-1]["arguments"]["request_key"],
                               expected_core_receipt_sha256=partial["verification_receipt"]["sha256"])
            other = session.import_program(SOURCE.replace("compare.lt", "compare.le"), format="hia-asm.v2")
            alternate = session.verify(other, base=a, claims=["core_admission", "behavior_equivalence"])
            cls.alternate = dict(worker_verification_key=client.records[-1]["arguments"]["request_key"],
                                 expected_core_receipt_sha256=alternate["verification_receipt"]["sha256"])

        built = hia_pair8.build_pair8(assemble_program(SOURCE))
        cls.payload, cls.review = package.package_pair8(before, after, built.object_bytes, built.final_bytes)
        with closing(HIAAgentService(cls.store, artifact_roots=[cls.inputs])) as service:
            client = ToolClient(service.call, validate=False)
            session = Session(client, prefix="review-for-package")
            ref = session.artifact(cls.payload.decode())
            cls.original = cls.store/"artifacts"/ref["sha256"]
            request = worker.request_bytes(service.identities, session.profiles["artifact"], ref,
                                           client.records[-1]["arguments"]["request_key"])
            pins = service.identities
        cls.env = dict(PATH="/nonexistent", LC_ALL="C.UTF-8", HOME=str(work), TMPDIR=str(work))
        result = cls.review_request(cls.store, pins, cls.payload, request)
        if result.returncode or result.stderr or json.loads(result.stdout)["status"] != "verified":
            raise AssertionError("original Worker review failed")
        cls.raw_report = result.stdout
        for name, data in (("base", before), ("candidate", after), ("object", built.object_bytes),
                           ("image", built.final_bytes), ("request", request), ("report", result.stdout)):
            (work/name).write_bytes(data)
        cls.subject = ["package-pair8", str(work/"base"), "--candidate", str(work/"candidate"),
                       "--route", "standalone-hia", "--object", str(work/"object"), "--image", str(work/"image")]
        cls.flags = ["--worker-state-root", str(cls.store), "--core-state-root", str(cls.core),
                     "--worker-artifact-root", str(cls.inputs), "--worker-review-request", str(work/"request"),
                     "--worker-review-report", str(work/"report"), "--expected-worker-review-sha256", digest(result.stdout),
                     "--worker-verification-key", cls.hia_key, "--expected-core-receipt-sha256", cls.receipt_pin]

    @classmethod
    def review_request(cls, state, pins, payload, request):
        command = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                   "--pair8-package-review-profile", worker.PROFILE, "--state-root", str(state),
                   "--artifact-root", str(cls.inputs), "--expected-package-sha256", digest(payload),
                   "--request-json-stdin"]
        for key, value in pins.items():
            command += ["--expected-"+key.replace("_", "-"), value]
        return subprocess.run(command, input=request, env=cls.env, cwd=ROOT, timeout=60, capture_output=True)

    def setUp(self):
        self.output = self.work/(self._testMethodName+".json")
        self.package = self.subject+["-o", str(self.output)]

    def cli(self, args, expected=0):
        finished = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "hepta", "--bootstrap", *args],
                                  capture_output=True, timeout=60, cwd=ROOT, env=self.env)
        self.assertEqual(finished.returncode, expected, (finished.stdout[:400],finished.stderr[:400]))
        self.assertEqual(finished.stderr, b"")
        return json.loads(finished.stdout)

    def test_actual_publication_and_fresh_recheck(self):
        def inventory(path):
            with closing(sqlite3.connect((path/"state.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
                return digest("\n".join(db.iterdump()).encode())
        before = list(map(inventory, (self.core, self.store)))
        report = self.cli(self.package+self.flags)
        self.assertEqual(self.output.read_bytes(), self.payload)
        self.assertEqual(report["publication"]["sha256"], digest(self.payload))
        verified = self.cli(["recheck-pair8-package", str(self.output),
                             "--expected-sha256", digest(self.payload), *self.flags])
        gate = report["worker_release_evidence"]
        self.assertEqual(gate, verified["worker_release_evidence"])
        self.assertEqual(gate["core_verification"]["receipt_sha256"], self.receipt_pin)
        self.assertEqual(gate["review_sha256"], digest(self.raw_report))
        self.assertEqual(gate["checked_release_profile"], PROFILE)
        self.assertEqual(gate["required_claims"], list(REQUIRED_CLAIMS))
        self.assertIs(gate["checked_release_available"], False)
        self.assertEqual(gate["checked_release_sha256"], self.release_pin)
        self.assertEqual(set(gate["outstanding"]), {"baseline_equivalence", "native_refinement",
                                                     "loaded_bytes", "adoption", "future_calls"})
        self.assertNotIn(str(self.work), json.dumps(gate))
        self.assertNotIn(self.hia_key, json.dumps(gate))
        self.assertIs(gate["supplied_image_reverified"], True)
        for name in ("native_build_receipt_checked", "loaded_bytes_bound", "execution_authority",
                     "deployment_authority", "release_qualified"):
            self.assertIs(gate[name], False)
        self.assertIs(report["release_qualified"], False)
        self.assertEqual(before, list(map(inventory, (self.core, self.store))))

    def reject(self, flags, command=None):
        result = self.cli((self.package if command is None else command)+flags, expected=2)
        self.assertEqual(result["code"], "E_HIA_PAIR8_PACKAGE")
        self.assertIs(result["ok"], False)
        self.assertFalse(self.output.exists())

    def override(self, **changes):
        flags = self.flags.copy()
        for name, value in changes.items():
            flags[flags.index("--"+name.replace("_", "-"))+1] = str(value)
        return flags

    def test_explicit_only_and_incomplete_selection(self):
        from argparse import ArgumentParser
        from hepta.hia_pair8_release import selected
        parser = ArgumentParser(allow_abbrev=False)
        package.add_package_commands(parser.add_subparsers(dest="hia_action", required=True))
        for i in range(0, len(self.flags), 2):
            with self.subTest(name=self.flags[i]), self.assertRaises(ValueError):
                selected(parser.parse_args(self.package+self.flags[i:i+2]))
            if self.flags[i] != "--core-state-root":
                with self.subTest(missing=self.flags[i]), self.assertRaises(ValueError):
                    selected(parser.parse_args(self.package+self.flags[:i]+self.flags[i+2:]))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(self.package+self.flags+self.flags[:2])
        self.reject(self.flags[:2])
        report = self.cli(self.package)
        self.assertNotIn("worker_release_evidence", report)
        self.assertEqual(self.output.read_bytes(), self.payload)

    def test_pins_namespace_and_original_key(self):
        for change in (dict(expected_worker_review_sha256="0"*64), dict(expected_core_receipt_sha256="0"*64),
                       dict(worker_verification_key=self.hia_key+"-changed"), dict(core_state_root=self.store),
                       dict(worker_artifact_root=self.work), self.partial, self.alternate):
            with self.subTest(change=tuple(change)):
                self.reject(self.override(**change))

    def test_rehashed_report_cannot_substitute_for_original(self):
        path = self.work/"changed"
        for field, value in (("execution_authority", 0), ("release_qualified", True),
                             ("upload_request_sha256", "0"*64)):
            changed = wire({**json.loads(self.raw_report), field:value})+b"\n"
            path.write_bytes(changed)
            with self.subTest(field=field):
                self.reject(self.override(worker_review_report=path, expected_worker_review_sha256=digest(changed)))
        request = json.loads((self.work/"request").read_bytes())
        path.write_bytes(worker.request_bytes(request["installation"], request["artifact_profile"],
                                               request["artifact"], request["upload_request_key"]+"-other"))
        self.reject(self.override(worker_review_request=path))

    def test_original_evidence_and_upload_required_even_at_recheck(self):
        retained = self.work/"original-package"
        retained.write_bytes(self.payload)
        command = ["recheck-pair8-package", str(retained), "--expected-sha256", digest(self.payload)]
        for path in (self.evidence, self.original, self.scope):
            backup = path.rename(path.with_suffix(".away"))
            try:
                with self.subTest(file=path.name):
                    self.reject(self.flags, command)
            finally:
                backup.rename(path)
        self.assertEqual(retained.read_bytes(), self.payload)

    def test_expiry_and_incomplete_journal(self):
        with closing(sqlite3.connect(self.core/"state.sqlite3", isolation_level=None)) as db:
            for table, column, condition, changed in (
                    ("contexts", "created_ns", "1=1", "0"),
                    ("requests", "state", "tool='hia_verify' AND response LIKE '%"+self.receipt_pin+"%'", "running"),
                    ("artifacts", "metadata", "sha256='"+digest((self.work/"candidate").read_bytes())+"' AND kind='core'", "{}")):
                (original,), = db.execute(f"SELECT {column} FROM {table} WHERE {condition}")
                query = f"UPDATE {table} SET {column}=? WHERE {condition}"
                db.execute(query, (changed,))
                try:
                    with self.subTest(column=column):
                        self.reject(self.flags)
                finally:
                    db.execute(query, (original,))

    def test_same_behavior_new_candidate_needs_its_own_worker_review(self):
        other = assemble_program(SOURCE.replace("compare.lt", "compare.le"))
        built = hia_pair8.build_pair8(other)
        subject = self.package.copy()
        for name, flag, data in (("other", "--candidate", other.canonical_bytes),
                                 ("other.o", "--object", built.object_bytes), ("other.so", "--image", built.final_bytes)):
            path = self.work/name
            path.write_bytes(data)
            subject[subject.index(flag)+1] = str(path)
        self.reject(self.flags, subject)
        self.assertNotEqual(self.cli(subject)["package_sha256"], digest(self.payload))

    def test_same_store_reflexivity_retains_independent_package_proofs(self):
        from hepta.hia_pair8_release import _match_behavior

        state = self.work/"identity-store"
        base = (self.work/"candidate").read_bytes()
        payload, review = package.package_pair8(base, base, (self.work/"object").read_bytes(),
                                                (self.work/"image").read_bytes())
        with closing(HIAAgentService(state, artifact_roots=[self.inputs])) as service:
            client = ToolClient(service.call, validate=False)
            session = Session(client, prefix="identity-package")
            session.freeze({"schema":"hepta.hia.agent.workload.v1", "warmup_iterations":0, "repetitions":1,
                            "cases":[{"function":"calculate","arguments":[1,2]}]})
            ref = session.import_program(SOURCE, format="hia-asm.v2")
            proof = session.verify(ref, base=ref, claims=["core_admission", "behavior_equivalence"])
            key = client.records[-1]["arguments"]["request_key"]
            check = proof["checks"][-1]
            identity = session.read_json(check["evidence_artifact"])
            upload = session.artifact(payload.decode())
            request = worker.request_bytes(service.identities, session.profiles["artifact"], upload,
                                           client.records[-1]["arguments"]["request_key"])
            pins = service.identities
        run = self.review_request(state, pins, payload, request)
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        self.assertEqual(json.loads(run.stdout)["review"], review)
        stdin, stdout = self.work/"identity.stdin", self.work/"identity.stdout"
        stdin.write_bytes(request)
        stdout.write_bytes(run.stdout)
        flags = self.override(worker_state_root=state, worker_verification_key=key,
                              worker_review_request=stdin, worker_review_report=stdout,
                              expected_worker_review_sha256=digest(run.stdout),
                              expected_core_receipt_sha256=proof["verification_receipt"]["sha256"])
        i = flags.index("--core-state-root")
        del flags[i:i+2]
        pack = self.package.copy()
        pack[1] = pack[pack.index("--candidate")+1]
        receipt = self.cli(pack+flags)
        self.assertEqual(self.output.read_bytes(), payload)
        gate = receipt["worker_release_evidence"]
        core = gate["core_verification"]
        self.assertEqual(core["method"], "canonical_core_identity")
        self.assertEqual(core["evidence_sha256"], check["evidence_artifact"]["sha256"])
        self.assertEqual(core["worker_core_queries"], 0)
        self.assertNotIn("verification_sha256", core)
        self.assertGreater(receipt["core_queries"], 0)
        self.assertEqual(receipt["machine_queries"], 5)
        self.assertIs(gate["release_qualified"], False)
        repeated = self.cli(["recheck-pair8-package", str(self.output), "--expected-sha256", digest(payload), *flags])
        self.assertEqual(gate, repeated["worker_release_evidence"])
        for change in (dict(all_inputs=1), dict(candidate_sha256="0"*64), dict(verification_sha256="0"*64),
                       dict(method="other"), dict(proof_binding={})):
            changed = {**identity, **change}
            repinned = {**check, "evidence_artifact": dict(check["evidence_artifact"], sha256=digest(wire(changed)))}
            with self.subTest(field=tuple(change)), self.assertRaises(ValueError):
                _match_behavior(repinned, changed, json.loads(payload))
        with self.assertRaises(ValueError):
            _match_behavior(check, identity, json.loads(self.payload))

    def test_post_publication_evidence_loss_withdraws_only_own_output(self):
        from argparse import ArgumentParser
        from hepta import artifact_publication
        parser = ArgumentParser()
        package.add_package_commands(parser.add_subparsers(dest="hia_action", required=True))
        args = parser.parse_args(self.package+self.flags)
        publish = artifact_publication.publish_verified
        backup = self.evidence.with_suffix(".hidden")
        for replace in (False, True):
            def invalidate(stage, target, data):
                actual = publish(stage, target, data)
                self.evidence.rename(backup)
                if replace:
                    target.unlink()
                    target.write_bytes(b"other owner")
                return actual

            try:
                with patch.object(artifact_publication, "publish_verified", side_effect=invalidate), \
                        self.assertRaises((ValueError, OSError)):
                    package.package_command(args)
                self.assertTrue(backup.exists())
            finally:
                if backup.exists():
                    backup.rename(self.evidence)
            if replace:
                self.assertEqual(self.output.read_bytes(), b"other owner")
            else:
                self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
