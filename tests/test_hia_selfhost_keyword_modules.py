"""Source and layout invariants for the separate keyword-module candidate."""
import ast
from copy import deepcopy
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import generate_hia_selfhost as legacy
from tools import generate_hia_selfhost_keyword_modules as candidate
from tools.hia_selfhost_keyword_cases import lookup_source,values
from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
from tools.hia_selfhost_keyword_profiles import V1,select
from tools.hia_selfhost_keyword_author import source_text,retained_baseline_bytes


class KeywordModuleSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=ast.parse(source_text(V1)).body
        cls.variant=candidate.semantic_nodes()

    def test_complete_keyword_inventory_exact_lengths_ids_and_bytes(self):
        raw=candidate.table_bytes()
        self.assertEqual(struct.unpack_from("<8Q",raw),candidate.HEADER_WORDS)
        actual={}
        position=candidate.RECORD_START
        for length in range(33):
            begin,count=struct.unpack_from("<2Q",raw,64+length*16)
            self.assertEqual(begin,position)
            for _ in range(count):
                relative=position-candidate.TABLE_START
                recorded_length,token=struct.unpack_from("<2Q",raw,relative)
                payload=raw[relative+16:relative+48]
                self.assertEqual(recorded_length,length)
                self.assertEqual(payload[length:],bytes(32-length))
                self.assertNotIn(payload[:length],actual)
                actual[payload[:length]]=token
                position+=48
        self.assertEqual(position,candidate.TABLE_END)
        self.assertEqual(actual,{word.encode("ascii"):token for word,token in select(V1).word_tokens.items()})
        self.assertEqual(set(actual.values()),set(range(300,398)))

    def test_existing_maximal_regions_do_not_overlap_table(self):
        previous_end=0
        for name,start,size in candidate.WORKSPACE_REGIONS:
            with self.subTest(region=name):
                self.assertGreaterEqual(start,previous_end)
                self.assertLessEqual(start+size,candidate.TABLE_START)
            previous_end=start+size
        self.assertEqual(previous_end,candidate.TABLE_START)
        self.assertEqual(candidate.TABLE_END-candidate.TABLE_START,5296)
        self.assertEqual(candidate.LIMIT-candidate.TABLE_END,26688)

    def test_only_entry_keyword_and_scanner_call_change(self):
        self.assertEqual([n.name for n in self.original],[n.name for n in self.variant])
        for left,right in zip(self.original,self.variant):
            if left.name not in ("compile","next_token","keyword"):
                with self.subTest(function=left.name):
                    self.assertEqual(ast.dump(left),ast.dump(right))
        self.assertEqual(self.variant[34].name,"match")

    def test_scanner_control_flow_and_first_refusal_order_preserved(self):
        before=next(n for n in self.original if n.name=="next_token")
        after=deepcopy(next(n for n in self.variant if n.name=="next_token"))
        calls=[n for n in ast.walk(after) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Name) and n.func.id=="keyword"]
        self.assertEqual(len(calls),1)
        self.assertEqual(ast.dump(calls[0].args[1]),ast.dump(ast.Name(id="w",ctx=ast.Load())))
        del calls[0].args[1]
        self.assertEqual(ast.dump(before),ast.dump(after))
        old,new=self.original[0].body,self.variant[0].body
        self.assertEqual([ast.dump(n) for n in old[:5]],[ast.dump(n) for n in new[:5]])
        self.assertEqual([ast.dump(n) for n in old[5:]],[ast.dump(n) for n in new[-len(old[5:]):]])

    def test_generated_sources_are_current_and_under_unchanged_caps(self):
        result=candidate.generate(check=True)
        for key in candidate.SOURCE_PATHS:
            row=result[key]
            with self.subTest(component=key):
                self.assertLessEqual(row["functions"],MAX_FUNCTIONS)
                self.assertLessEqual(row["blocks"],MAX_BLOCKS)
                self.assertLessEqual(row["instructions"],MAX_INSTRUCTIONS)
                self.assertLessEqual(row["maximum_SSA_names_per_function"],2048)
                self.assertTrue(all(fn["blocks"]<=256 for fn in row["per_function"]))
        old=assemble_program(retained_baseline_bytes()).as_dict()
        baseline=candidate.counts(old)
        self.assertEqual(result["semantic"]["functions"],baseline["functions"])
        self.assertLess(result["semantic"]["instructions"],baseline["instructions"])
        self.assertLess(result["semantic"]["blocks"],baseline["blocks"])

    def test_generated_match_function_is_byte_identical(self):
        import re
        pattern=rb"(?ms)^fn f34\(.*?^end\n"
        original=retained_baseline_bytes()
        variant=(candidate.ROOT/candidate.SOURCE_PATHS["semantic"]).read_bytes()
        left=re.findall(pattern,original); right=re.findall(pattern,variant)
        self.assertEqual(len(left),1)
        self.assertEqual(left,right)

    def test_lookup_fixture_is_independently_admitted(self):
        for offset in (0,3):
            checked=assemble_program(lookup_source(offset))
            self.assertEqual(len(checked.as_dict()["functions"]),3)

    def test_keyword_subjects_cover_every_occupied_byte_and_length_policy(self):
        inventory=dict(values())
        for word,token in select(V1).word_tokens.items():
            raw=word.encode("ascii")
            self.assertEqual(inventory[raw],token)
            for index in range(len(raw)):
                changed=raw[:index]+bytes([raw[index]^0x80])+raw[index+1:]
                self.assertEqual(inventory[changed],0)
        self.assertEqual(inventory[b"x"*32],0)
        self.assertEqual(inventory[b"x"*33],0)
        self.assertEqual(inventory[b"fn\0"],0)


    def test_phase_activity_distinguishes_native_exit_from_pending_archive(self):
        import json
        from concurrent.futures import Future, ThreadPoolExecutor
        from tempfile import TemporaryDirectory
        from threading import Event
        from unittest.mock import patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            activity=module._PhaseActivity(root,"multi","original","0"*64)
            for stage,fields in (
                ("worker_started",{}),("child_started",{"child_pid":12345}),
                ("native_finished",{"child_pid":12345,"returncode":0}),
                ("validating",{}),("archive_wait",{})):
                activity.record(stage,**fields)
            waiting=json.loads(activity.path.read_bytes())
            self.assertEqual(waiting["current_stage"],"archive_wait")
            self.assertTrue(waiting["phase_child_exit_observed"])
            self.assertFalse(waiting["raw_archive_completed"])
            receipt_path=root/"phase-multi-original.process.json"
            receipt_path.write_bytes(b"source-only fixture receipt\n")
            entered,release,index_written=Event(),Event(),Event()
            original_replace=Path.replace

            def observe_index(path,destination):
                result=original_replace(path,destination)
                if Path(destination)==root/"phase-index.json":
                    index_written.set()
                return result

            def delayed_seal(*arguments):
                entered.set()
                if not release.wait(5):
                    raise RuntimeError("source control did not release archive")
                return {"status":"PASS"},{"source_control_fixture":True}

            with patch.object(module.legacy,"_seal_qualification_phase",delayed_seal), \
                    patch.object(Path,"replace",observe_index), \
                    ThreadPoolExecutor(max_workers=1) as archiver, \
                    ThreadPoolExecutor(max_workers=1) as collector:
                sealing=archiver.submit(module._seal_family_activity,activity,
                    root/"inert-stage","token",receipt_path,{}, {})
                worker=Future()
                worker.set_result(module.legacy._PendingPhaseArchive(sealing))
                collected=collector.submit(module.legacy._collect_qualification_phases,
                    root,[("multi","original",worker)])
                try:
                    self.assertTrue(entered.wait(5))
                    self.assertTrue(index_written.wait(5))
                    active=json.loads(activity.path.read_bytes())
                    index=json.loads((root/"phase-index.json").read_bytes())
                    self.assertEqual(active["current_stage"],"archive_started")
                    self.assertTrue(active["phase_child_exit_observed"])
                    self.assertFalse(active["raw_archive_completed"])
                    self.assertFalse(active["qualification_authority"])
                    self.assertEqual(index["completed"],0)
                    self.assertEqual(index["phases"][0]["state"],"pending")
                    self.assertFalse(collected.done())
                finally:
                    release.set()
                self.assertEqual(len(collected.result(timeout=5)),1)
            final=json.loads(activity.path.read_bytes())
            self.assertEqual(final["current_stage"],"archive_complete")
            self.assertTrue(final["raw_archive_completed"])
            self.assertFalse(final["qualification_authority"])
            self.assertEqual([row["stage"] for row in final["events"]],
                             list(module.PHASE_ACTIVITY_STAGES))
            self.assertEqual([row["sequence"] for row in final["events"]],list(range(8)))
            times=[row["monotonic_ns"] for row in final["events"]]
            self.assertEqual(times,sorted(times))
            index=json.loads((root/"phase-index.json").read_bytes())
            self.assertEqual(index["completed"],1)
            self.assertEqual(index["phases"][0]["state"],"completed")

    def test_phase_activity_archive_failure_keeps_original_index_exception(self):
        import json
        from concurrent.futures import Future
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            activity=module._PhaseActivity(root,"multi","original","0"*64)
            for stage in module.PHASE_ACTIVITY_STAGES[1:6]:
                activity.record(stage)
            error=ValueError("source-only archive replay refusal")
            with patch.object(module.legacy,"_seal_qualification_phase",side_effect=error), \
                    self.assertRaisesRegex(ValueError,"archive replay refusal"):
                module._seal_family_activity(activity,root/"inert","token",
                                             root/"receipt.json",{}, {})
            observed=json.loads(activity.path.read_bytes())
            self.assertEqual(observed["current_stage"],"failed")
            self.assertTrue(observed["phase_child_exit_observed"])
            self.assertFalse(observed["raw_archive_completed"])
            self.assertEqual(observed["events"][-1]["error_type"],"builtins.ValueError")
            self.assertNotIn("archive_complete",[row["stage"] for row in observed["events"]])
            sealed=Future()
            sealed.set_exception(error)
            worker=Future()
            worker.set_result(module.legacy._PendingPhaseArchive(sealed))
            with self.assertRaisesRegex(AssertionError,"qualification_phase_exceptions"):
                module.legacy._collect_qualification_phases(root,[("multi","original",worker)])
            index=json.loads((root/"phase-index.json").read_bytes())
            self.assertEqual(index["completed"],1)
            self.assertEqual(index["exceptions"],1)
            self.assertEqual(index["phases"][0]["state"],"exception")
            self.assertFalse(observed["qualification_authority"])
            # A successfully sealed failed report remains FAIL; archive progress
            # must never stand in for the old report's qualification predicates.
            second=root/"failed-report"
            second.mkdir()
            failed_report=module._PhaseActivity(second,"multi","modified","0"*64)
            for stage in module.PHASE_ACTIVITY_STAGES[1:6]:
                failed_report.record(stage)
            receipt_path=second/"phase-multi-modified.process.json"
            receipt_path.write_bytes(b"source-only failed report receipt\n")
            result=({"status":"FAIL","checks":{"unit_fixture":False}},
                    {"source_control_fixture":True})
            with patch.object(module.legacy,"_seal_qualification_phase",return_value=result):
                returned=module._seal_family_activity(failed_report,second/"inert",
                    "token",receipt_path,{}, {})
            self.assertEqual(returned,result)
            final=json.loads(failed_report.path.read_bytes())
            self.assertTrue(final["raw_archive_completed"])
            self.assertFalse(final["qualification_authority"])
            sealed_failure=Future()
            sealed_failure.set_result(returned)
            module.legacy._collect_qualification_phases(second,
                [("multi","modified",sealed_failure)])
            index=json.loads((second/"phase-index.json").read_bytes())
            self.assertEqual(index["phases"][0]["report_status"],"FAIL")

    def test_phase_activity_child_failure_retains_actual_stage_and_original_streams(self):
        import json
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            image=root/"inert.image"
            image.write_bytes(b"never executed")
            semantic=root/select(V1).source_paths["semantic"]
            semantic.parent.mkdir(parents=True)
            semantic.write_bytes(b"source-only pin")
            observed_at_wait=[]
            activity_path=root/"phase-multi-original.activity.json"

            class FakeProcess:
                pid=12345
                def __init__(self,command,**options):
                    options["stdout"].write(b"actual fixture stdout\n")
                    options["stderr"].write(b"actual fixture stderr\n")
                def __enter__(self):
                    return self
                def __exit__(self,*error):
                    return False
                def wait(self):
                    observed_at_wait.append(json.loads(activity_path.read_bytes())["current_stage"])
                    return 7

            inputs={"compiler":module.pin(image)}
            with patch.object(module,"ROOT",root), \
                    patch.object(module.legacy,"_phase_inputs",return_value=inputs), \
                    patch.object(module.subprocess,"Popen",FakeProcess), \
                    self.assertRaises(AssertionError):
                module.run_family(root,"multi","original",image,{}, {})
            self.assertEqual(observed_at_wait,["child_started"])
            observed=json.loads(activity_path.read_bytes())
            self.assertEqual([row["stage"] for row in observed["events"]],
                             ["scheduled","worker_started","child_started","native_finished","failed"])
            self.assertEqual(observed["events"][2]["child_pid"],12345)
            self.assertEqual(observed["events"][3]["returncode"],7)
            self.assertFalse(observed["raw_archive_completed"])
            self.assertFalse(observed["qualification_authority"])
            stem=root/"phase-multi-original"
            self.assertEqual(stem.with_suffix(".stdout.log").read_bytes(),b"actual fixture stdout\n")
            self.assertEqual(stem.with_suffix(".stderr.log").read_bytes(),b"actual fixture stderr\n")
            receipt=json.loads(stem.with_suffix(".process.json").read_bytes())
            self.assertEqual(receipt["returncode"],7)
            self.assertEqual(observed["events"][2]["request_sha256"],
                             module.digest(stem.with_suffix(".request.json").read_bytes()))

    def test_phase_activity_dispatch_failure_never_claims_actual_start(self):
        import json
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock,patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            pool=Mock()
            pool.submit.side_effect=RuntimeError("source-only dispatch refusal")
            with patch.object(module.subprocess,"Popen") as child, \
                    self.assertRaisesRegex(RuntimeError,"dispatch refusal"):
                module._submit_family(pool,root,"multi","modified",root/"inert",{}, {},None)
            child.assert_not_called()
            observed=json.loads((root/"phase-multi-modified.activity.json").read_bytes())
            self.assertEqual([row["stage"] for row in observed["events"]],["scheduled","failed"])
            self.assertFalse(observed["phase_child_exit_observed"])
            self.assertFalse(observed["raw_archive_completed"])
            self.assertFalse(observed["qualification_authority"])

    def test_phase_activity_failed_atomic_write_preserves_last_original_snapshot(self):
        import json
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            activity=module._PhaseActivity(Path(temporary),"multi","original","0"*64)
            before=activity.path.read_bytes()
            with patch.object(module.os,"fsync",side_effect=OSError("source-only I/O refusal")), \
                    self.assertRaisesRegex(OSError,"I/O refusal"):
                activity.record("worker_started")
            self.assertEqual(activity.path.read_bytes(),before)
            self.assertFalse(activity.path.with_suffix(".json.tmp").exists())
            self.assertEqual(activity.events[-1]["stage"],"scheduled")
            activity.record("worker_started")
            observed=json.loads(activity.path.read_bytes())
            self.assertEqual(observed["current_stage"],"worker_started")
            self.assertLessEqual(len(activity.path.read_bytes()),module.PHASE_ACTIVITY_MAX_BYTES)

    def test_phase_activity_rejects_regression_bad_identity_terminal_and_byte_overflow(self):
        import json
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import qualify_hia_selfhost_keyword_bundle as module
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            with patch.object(module.time,"monotonic_ns",return_value=200):
                activity=module._PhaseActivity(root,"multi","original","0"*64)
            before=activity.path.read_bytes()
            for stage,fields in (("native_finished",{}),("worker_started",{"unknown":1}),
                                 ("worker_started",{"request_sha256":"bad"})):
                with self.subTest(stage=stage,fields=fields),self.assertRaises(ValueError):
                    activity.record(stage,**fields)
                self.assertEqual(activity.path.read_bytes(),before)
            with patch.object(module.time,"monotonic_ns",return_value=199), \
                    self.assertRaisesRegex(ValueError,"clock regressed"):
                activity.record("worker_started")
            self.assertEqual(activity.path.read_bytes(),before)
            with patch.object(module,"PHASE_ACTIVITY_MAX_BYTES",1), \
                    self.assertRaisesRegex(ValueError,"byte bound"):
                activity.record("worker_started")
            self.assertEqual(activity.path.read_bytes(),before)
            error=RuntimeError("source-only terminal failure")
            activity.fail(error)
            terminal=activity.path.read_bytes()
            with self.assertRaisesRegex(ValueError,"terminal"):
                activity.record("child_started",child_pid=12345)
            self.assertEqual(activity.path.read_bytes(),terminal)
            with self.assertRaisesRegex(ValueError,"new ordinary"):
                module._PhaseActivity(root,"multi","original","0"*64)
            self.assertEqual(activity.path.read_bytes(),terminal)
            self.assertFalse(json.loads(terminal)["qualification_authority"])



class KeywordReferenceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_selfhost_keyword_names as names
        cls.oracle=names.independent_reference()

    def test_complete_ordinary_vm_oracle_matches_retained_inventory(self):
        from tools import hia_selfhost_keyword_names as names
        from tools.hia_selfhost_references import digest
        ordinary=names.ordinary_reference(self.oracle["ordinary_reference"])
        self.assertEqual(len(ordinary["cases"]),106)
        self.assertEqual(len(ordinary["refusals"]),40)
        # Canonical data digest independently retained from the 7a65 oracle.
        self.assertEqual(digest(ordinary),
            "7d74d38585bb0d5596bea1f9b9ad3c7dfb7c0672617dba6b9278d47766ead2fd")

    def test_profiles_bind_schema_identity_and_payload_without_changing_classic(self):
        from tools import hia_selfhost_references as refs
        payload={"bounded":[1,2,3]}
        classic={"schema":refs.SCHEMA,"family":"names","before_B0":True,
                 "source_manifest_sha256":"source","reference":payload,
                 "reference_sha256":refs.digest(payload),"worker_pid":123}
        self.assertEqual(refs.validate_envelope(classic,"names","source"),payload)
        component={**classic,"schema":refs.KEYWORD_SCHEMA,"profile":refs.KEYWORD_MODULES}
        self.assertEqual(refs.validate_envelope(component,"names","source",refs.KEYWORD_MODULES),payload)
        for report,profile in ((classic,refs.KEYWORD_MODULES),(component,refs.CLASSIC),
                               ({**component,"profile":refs.CLASSIC},refs.KEYWORD_MODULES),
                               ({**component,"reference_sha256":"changed"},refs.KEYWORD_MODULES)):
            with self.subTest(profile=profile,report=report):
                with self.assertRaises(ValueError):
                    refs.validate_envelope(report,"names","source",profile)
        with self.assertRaises(ValueError):
            refs.produce("names",profile="tools.unlisted_reference")

    def test_syntax_authoring_matches_original_alpha_bytes_on_admitted_fixture(self):
        from tools import hia_selfhost_keyword_names as names
        from tools import hia_selfhost_names as current_names
        from tools.hia_selfhost_keyword_fixtures import fixture_scope
        from tools.hia_selfhost_keyword_profiles import V1,GENERAL
        source=(candidate.ROOT/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
        checked=assemble_program(source)
        mapping={fn["name"]:"fixture_fn_"+str(i)
                 for i,fn in enumerate(checked.as_dict()["functions"])}
        for profile in (V1,GENERAL):
            with self.subTest(profile=profile),fixture_scope(profile) as scope:
                selected=scope.module("tools.hia_selfhost_names") if scope is not None else current_names
                old=selected.renamed_compiler(source,mapping)
                new=names._construct_component_alpha(source,mapping,names=selected)
                self.assertEqual(new,old)
                self.assertEqual(assemble_program(new).sha256,assemble_program(old).sha256)

    def test_materialization_binds_both_reference_files_before_native_generation(self):
        import json
        from tempfile import TemporaryDirectory
        from tools import hia_selfhost_keyword_names as names
        with TemporaryDirectory() as temporary:
            ordinary=Path(temporary)/"ordinary.json";component=Path(temporary)/"component.json"
            result=names.materialize_reference(self.oracle,ordinary,component)
            self.assertEqual(json.loads(ordinary.read_bytes()),self.oracle["ordinary_reference"])
            self.assertEqual(json.loads(component.read_bytes()),self.oracle["component_reference"])
            self.assertEqual(result["ordinary_reference_sha256"],names.digest(ordinary.read_bytes()))
            self.assertEqual(set(result["components"]),{"original","modified"})
            self.assertEqual(sum(len(c["fixtures"]) for group in result["components"].values()
                                 for c in group.values()),12)
        altered=deepcopy(self.oracle)
        altered["component_reference"]["ordinary_reference_sha256"]="changed"
        with TemporaryDirectory() as temporary:
            ordinary=Path(temporary)/"ordinary.json";component=Path(temporary)/"component.json"
            with self.assertRaises(ValueError):
                names.materialize_reference(altered,ordinary,component)
            self.assertFalse(ordinary.exists())
            self.assertFalse(component.exists())


if __name__=="__main__":
    unittest.main()
