"""Frozen ordinary baseline and retained Pair8 build. No native evaluation or slot."""
from contextlib import closing, redirect_stderr
from copy import deepcopy
import io
import json
import sqlite3
import unittest
from unittest.mock import patch

from hepta import hia_pair8_baseline as gate, hia_pair8_build as build
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import digest
from hepta.hia_assurance_profile import release_objective
from tests import test_hia_pair8_native_build as native
from tests import test_hia_pair8_release as original
from tools.hia_agent_native_qualification import Session, ToolClient


def baseline_calls(service, doc, prefix, *, baseline="base", arguments=(0,0)):
    client = ToolClient(service.call)
    session = Session(client, prefix=prefix+"-inputs")
    profiles = session.profiles

    def issue(tool, name, **args):
        return client.result(tool, dict(request_key=prefix+"/"+name,
                            catalog_sha256=session.catalog_sha256,**args))

    sources = {name:session.artifact(bytes.fromhex(doc["subjects"][name]).decode()) for name in ("base","candidate")}
    cost = session.artifact(dict(schema="hepta.hia.agent.cost-policy.v1",external_costs=dict(
        model_tokens=None,model_wall_ns=None,discovery_wall_ns=None),external_costs_complete=False,
        expected_invocations="0"))
    workload = session.artifact(dict(schema="hepta.hia.agent.workload.v1", warmup_iterations=0, repetitions=1,
                                     cases=[dict(function=doc["proof"]["entry_symbol"],arguments=list(arguments))]))
    frozen = issue("hia_context","context", compiler_profile=profiles["compiler"],target_profile=profiles["target"],
                   workload=workload, objective=session.artifact(release_objective()), baseline_program=sources.get(baseline),
                   budget=dict(max_candidates=2, max_model_tokens=0, max_total_wall_ms=600000,
                               max_native_wall_ms=1000,max_memory_bytes="536870912",cost_policy=cost))
    context = frozen["context"]
    a,b = [issue("hia_candidate","admit-"+name,context=context,
            change=dict(kind="import",format="core-json",source=ref))["candidate"] for name,ref in sources.items()]
    eq = issue("hia_verify","equivalence", context=context, candidate=b, base_program=a,
               validation_profile=profiles["validation"], subject=dict(kind="core"),
               claims=["core_admission","behavior_equivalence"])
    core = issue("hia_verify","admission", context=context, candidate=a, base_program=None,
                 validation_profile=profiles["validation"], subject=dict(kind="core"), claims=["core_admission"])
    emitted = issue("hia_emit","build", context=context, candidate=a,backend_profile=profiles["backend"],
                    output_kind="shared",codegen=dict(kind="canonical",lowering_profile=profiles["lowering"]),
                    verification_receipts=[core["verification_receipt"]])
    refined = issue("hia_verify","refinement", context=context,candidate=a,base_program=None,
        validation_profile=profiles["validation_scalar_v9"],claims=["lowering_refinement"],
        subject=dict(kind="native_artifact",backend_profile=profiles["backend"],
                     native_artifact=emitted["native_artifact"],build_receipt=emitted["build_receipt"]))
    flags = ["--baseline-request-prefix",prefix,"--expected-baseline-equivalence-sha256",eq["verification_receipt"]["sha256"],
             "--expected-baseline-build-sha256",emitted["build_receipt"]["sha256"],
             "--expected-baseline-refinement-sha256",refined["verification_receipt"]["sha256"]]
    return flags, dict(context=context,admitted=core,emitted=emitted,refined=refined,base=a,candidate=b)


@unittest.skipUnless(original.AVAILABLE, "Linux x86-64, Z3 and GNU ld required")
class BaselineTests(unittest.TestCase):
    cli = original.CheckedPublication.cli

    @classmethod
    def setUpClass(cls):
        fixture = native.BuildTests
        cls.addClassCleanup(fixture.doClassCleanups)
        fixture.setUpClass()
        cls.fixture = fixture
        cls.work, cls.env = fixture.work, fixture.env
        cls.root = original.CheckedPublication.core
        cls.parser = fixture.parser
        cls.doc = json.loads(fixture.payload)
        with closing(HIAAgentService(cls.root,artifact_roots=[cls.work/"initial-inputs"])) as service:
            cls.flags,cls.ordinary = baseline_calls(service, cls.doc, "reviewed")
        cls.request = fixture.old+cls.flags
        cls.args = cls.parser.parse_args(cls.request)

    def check(self, args=None):
        return build.verify_build(args or self.args, self.fixture.payload, self.fixture.original)

    def test_real_static_baseline_and_specialist_eligibility(self):
        def inventory(path):
            with closing(sqlite3.connect((path/"state.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
                return list(db.iterdump())
        before = list(map(inventory,(self.root,self.fixture.state)))
        result = self.check()
        self.assertEqual(self.cli(self.request)["native_build_refinement"],result)
        self.assertEqual(before,list(map(inventory,(self.root,self.fixture.state))))
        self.assertIs(result["evaluation_baseline_bound"],True)
        self.assertEqual(set(result["outstanding"]),{"adoption","future_calls","loaded_bytes"})
        self.assertEqual(self.fixture.native["outstanding"],["adoption","baseline_equivalence","future_calls","loaded_bytes"])
        self.assertEqual(self.check(self.fixture.args),self.fixture.native)
        for key in ("evaluation_performed","checked_release_available","slot_adopted","release_qualified",
                    "execution_authority","deployment_authority","native_execution_observed","loaded_bytes_bound"):
            self.assertIs(result[key],False)
        bound = result["frozen_baseline"]
        self.assertIs(bound["eligibility_only"],True)
        self.assertEqual(bound["ordinary_context_sha256"],self.ordinary["context"]["sha256"])
        self.assertEqual(bound["baseline_image_sha256"],self.ordinary["emitted"]["native_artifact"]["sha256"])
        self.assertEqual(bound["specialist_candidate_core_sha256"],self.ordinary["candidate"]["sha256"])
        self.assertEqual(bound["specialist_image_sha256"],self.doc["subject_sha256"]["image"])
        self.assertEqual(bound["baseline_core_sha256"],self.ordinary["base"]["sha256"])
        self.assertEqual(bound["specialist_build_receipt_sha256"],self.fixture.pins[0])
        self.assertEqual(bound["specialist_refinement_receipt_sha256"],self.fixture.pins[1])
        self.assertNotEqual(bound["baseline_image_sha256"],bound["specialist_image_sha256"])
        self.assertNotIn(str(self.work),json.dumps(result))

    def test_only_explicit_retained_selection(self):
        for args in (self.fixture.command+self.flags, self.fixture.new+self.flags, self.request[:-2],
                     self.fixture.old+self.flags[2:], self.request[:len(self.fixture.old)]+self.flags[:2]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                build.select_native_build(self.parser.parse_args(args),True)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.parser.parse_args(self.request+self.flags[:2])
        for bad in ("", "a"*172, "reviewed\n", "reviewed key"):
            with self.assertRaises(ValueError):
                args = deepcopy(self.args)
                args.baseline_request_prefix = bad
                gate.selected(args)

    def test_independent_pins_and_issuer_are_required(self):
        for name in ("expected_baseline_equivalence_sha256", "expected_baseline_build_sha256",
                     "expected_baseline_refinement_sha256", "baseline_request_prefix"):
            args = deepcopy(self.args)
            setattr(args,name,"0"*64)
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.check(args)
        failed = self.cli(self.request[:-1]+["0"*64],expected=2)
        self.assertIs(failed["ok"],False)

    def test_replay_revalidates_ordinary_machine_no_producer(self):
        from hepta.hia_safe_core import validate_safe_core_artifact
        with patch.object(HIAAgentService,"_compile",side_effect=AssertionError("compilation attempted")), \
             patch("hepta.hia_safe_core.validate_safe_core_artifact",wraps=validate_safe_core_artifact) as solver, \
             patch.object(HIAAgentService,"_hia_evaluate",side_effect=AssertionError("execution attempted")), \
             patch.object(HIAAgentService,"_check_evaluation_subjects",
                          wraps=HIAAgentService._check_evaluation_subjects) as subjects:
            self.assertIs(self.check()["evaluation_baseline_bound"],True)
            self.assertGreaterEqual(solver.call_count,2)
            self.assertEqual(subjects.call_count,2)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact",side_effect=ValueError("failed replay")), \
             self.assertRaises(ValueError):
            self.check()

    def test_wrong_or_unfrozen_program_and_workload_fail(self):
        for i,options in enumerate((dict(baseline="candidate"),dict(baseline=None),dict(arguments=(1,2)))):
            with closing(HIAAgentService(self.root,artifact_roots=[self.work/"initial-inputs"])) as service:
                flags, _ = baseline_calls(service,self.doc,"wrong-"+str(i),**options)
            with self.subTest(case=options), self.assertRaises(ValueError):
                self.check(self.parser.parse_args(self.fixture.old+flags))

    def test_consumption_refuses_unfinished_job_expiration_or_consumed_execution(self):
        ctx = self.ordinary["context"]["id"]
        key = digest(dict(tool="hia_emit",key="reviewed/build"))
        with closing(sqlite3.connect(self.root/"state.sqlite3")) as db:
            for table, column, value, selector, identity in (
                ("requests","state","reserved","key",key),
                ("requests","digest","0"*64,"key",key),
                ("contexts","created_ns","1","id",ctx),
                ("contexts","attempts",1,"id",ctx),
                ("execution_budgets","owner","other","context_id",ctx),
                ("execution_budgets","used_native_ns","1","context_id",ctx)):
                update = f"UPDATE {table} SET {column}=? WHERE {selector}=?"
                old, = db.execute(f"SELECT {column} FROM {table} WHERE {selector}=?",(identity,)).fetchone()
                try:
                    db.execute(update,(value,identity))
                    db.commit()
                    with self.subTest(field=column), self.assertRaises(ValueError):
                        self.check()
                finally:
                    db.execute(update,(old,identity))
                    db.commit()

    def test_changed_specialist_execution_budget_is_not_static(self):
        with closing(sqlite3.connect(self.fixture.state/"state.sqlite3")) as db:
            try:
                db.execute("UPDATE execution_budgets SET used_native_ns='1'")
                db.commit()
                with self.assertRaisesRegex(ValueError,"used native budget"):
                    self.check()
            finally:
                db.execute("UPDATE execution_budgets SET used_native_ns='0'")
                db.commit()

    def test_end_snapshot_must_match_the_original(self):
        originals = gate.snapshot
        calls = []

        def changed(*args):
            result = originals(*args)
            if calls:
                result["originals"] = None
            calls.append(True)
            return result

        with patch.object(gate,"snapshot",side_effect=changed), self.assertRaisesRegex(ValueError,"changed during replay"):
            self.check()
        self.assertEqual(len(calls),2)

    def test_changed_ordinary_artifacts_and_queries_fail(self):
        ordinary = self.ordinary
        build_ref = ordinary["emitted"]["build_receipt"]
        files = self.root/"artifacts"
        build = json.loads((files/build_ref["sha256"]).read_bytes())
        check, = ordinary["refined"]["checks"]
        ev = json.loads((files/check["evidence_artifact"]["sha256"]).read_bytes())
        refs = [build_ref, ordinary["emitted"]["native_artifact"], build["object_artifact"], ordinary["base"],
                ordinary["candidate"], ordinary["refined"]["verification_receipt"],check["evidence_artifact"],
                check["assumptions_artifact"],*(q["artifact"] for q in ev["queries"])]
        with closing(HIAAgentService(self.work/"reader",artifact_roots=[self.work/"initial-inputs"])) as service:
            for ref in refs:
                path = files/ref["sha256"]
                data = path.read_bytes()
                try:
                    path.chmod(0o600)
                    path.write_bytes(data+b"\n")
                    path.chmod(0o400)
                    with self.subTest(ref=ref), self.assertRaises(ValueError):
                        with gate._read_snapshot(self.root,service) as (reader,namespace):
                            gate._ordinary(reader,self.args,self.fixture.service,namespace)
                finally:
                    path.chmod(0o600)
                    path.write_bytes(data)
                    path.chmod(0o400)


@unittest.skipUnless(original.AVAILABLE, "Linux x86-64, Z3 and GNU ld required")
class ReflexiveBaselineTests(unittest.TestCase):
    def test_ordinary_and_specialist_identity_still_requires_two_exact_builds(self):
        fixture = native.BuildTests
        self.addCleanup(fixture.doClassCleanups)
        with patch.object(original,"BASE",original.SOURCE):
            fixture.setUpClass()
        with closing(HIAAgentService(original.CheckedPublication.core,
                artifact_roots=[fixture.work/"initial-inputs"])) as service:
            flags, _ = baseline_calls(service,json.loads(fixture.payload),"identity")
        args = fixture.parser.parse_args(fixture.old+flags)
        result = build.verify_build(args,fixture.payload,fixture.original)
        binding = result["frozen_baseline"]
        self.assertEqual(binding["baseline_core_sha256"],binding["specialist_candidate_core_sha256"])
        self.assertNotEqual(binding["baseline_image_sha256"],binding["specialist_image_sha256"])
        self.assertEqual(binding["ordinary_core_proof"]["method"],"canonical_core_identity")
        self.assertEqual(binding["ordinary_core_proof"]["worker_core_queries"],0)
        self.assertIs(result["evaluation_performed"], False)
