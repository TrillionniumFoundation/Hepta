"""Native campaign receipt-integrity gates; unit fixtures do not establish value."""
from copy import deepcopy
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_macro_policy import digest, wire
from tools.qualify_hia_macro_campaign import (CampaignRejected, Evidence, Journal,
    _native_result_correct, _read_regular, run_campaign, verify_campaign)


def rewrite_object(root, original, value):
    """Rehash a malicious edit and every referring JSON, retaining old objects.

    A checksum-only verifier would accept this. The contract verifier must still
    catch mismatching event/ledger values or fabricated fixture provenance.
    """
    manifest = json.loads((root / 'campaign.json').read_bytes())
    raw_objects = {item['sha256']: (root / 'objects' / item['sha256']).read_bytes()
                   for item in manifest['objects']}
    rebuilt = {}
    additions = {}
    def visit(identity):
        if identity in rebuilt:
            return rebuilt[identity]
        if identity == original:
            content = deepcopy(value)
        else:
            try:
                content = json.loads(raw_objects[identity])
            except (ValueError, UnicodeError):
                rebuilt[identity] = identity
                return identity
        before = deepcopy(content)
        content = transform(content)
        if identity != original and content == before:
            rebuilt[identity] = identity
            return identity
        new = digest(content)
        additions[new] = wire(content)
        rebuilt[identity] = new
        return new
    def transform(item):
        if type(item) is str and item in raw_objects:
            return visit(item)
        if type(item) is list:
            return [transform(x) for x in item]
        if type(item) is dict:
            return {k: transform(v) for k, v in item.items()}
        return item
    # Inventory entries describe raw objects, so only transform references in
    # the actual manifest, then rebuild the complete original-byte inventory.
    manifest.pop('objects')
    manifest = transform(manifest)
    raw_objects.update(additions)
    for identity, raw in raw_objects.items():
        path = root / 'objects' / identity
        if not path.exists():
            path.write_bytes(raw)
            path.chmod(0o600)
    manifest['objects'] = sorted([{'sha256': identity, 'byte_size': len(raw)}
                                 for identity, raw in raw_objects.items()], key=lambda x:x['sha256'])
    (root / 'campaign.json').write_bytes(wire(manifest))
    return rebuilt



class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'evidence'
        self.evidence = Evidence(self.root)

    def test_disjoint_intervals_include_between_operation_overhead(self):
        ticks = iter([100, 120, 150, 190, 210, 270, 280])
        journal = Journal(self.evidence, 'fixed', 'task', {'wall_ns': 1000}, clock=lambda: next(ticks))
        journal.run('search', 'proposal', lambda: {'candidate': 'one'})
        journal.run('search', 'refusal', lambda: {'status': 'rejected'}, expected_status='rejected')
        journal.close()
        self.assertEqual([entry['wall_ns'] for entry in journal.entries], [50, 60, 70])
        self.assertEqual(sum(entry['wall_ns'] for entry in journal.entries), journal.cursor - journal.origin)
        self.assertEqual(journal.entries[1]['status'], 'rejected')
        with self.assertRaises(CampaignRejected):
            journal.run('search', 'too late', lambda: None)

    def test_exception_retains_failed_interval_and_actual_error(self):
        ticks = iter([10, 20, 80])
        journal = Journal(self.evidence, 'fixed', 'task', {'wall_ns': 1000}, clock=lambda: next(ticks))
        with self.assertRaisesRegex(CampaignRejected, 'RuntimeError'):
            journal.run('search', 'bad candidate', lambda: (_ for _ in ()).throw(RuntimeError('rejected')))
        event = json.loads((self.root / 'objects' / journal.entries[0]['receipt_sha256']).read_bytes())
        self.assertEqual(event['failure']['type'], 'RuntimeError')
        self.assertEqual(journal.entries[0]['status'], 'failed')
        self.assertEqual(journal.entries[0]['wall_ns'], 70)

    def test_exhausted_budget_does_not_call_operation_and_records_attempt(self):
        ticks = iter([10, 20, 30])
        journal = Journal(self.evidence, 'fixed', 'task', {'wall_ns': 1}, clock=lambda: next(ticks))
        called = []
        with self.assertRaisesRegex(CampaignRejected, 'exhausted'):
            journal.run('search', 'late attempt', lambda: called.append(True))
        self.assertEqual(called, [])
        self.assertEqual(journal.entries[0]['status'], 'failed')

    def test_private_exclusive_original_object_and_bounded_read(self):
        identity = self.evidence.put({'real': 'bytes'})
        path = self.root / 'objects' / identity
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(self.evidence.put({'real': 'bytes'}), identity)
        self.assertEqual(_read_regular(path), wire({'real': 'bytes'}))
        with self.assertRaises(CampaignRejected):
            _read_regular(path, maximum=2)
        with self.assertRaises(FileExistsError):
            Evidence(self.root)


class NativeObservationTests(unittest.TestCase):
    def test_complete_flag_cannot_replace_matching_each_expected_value(self):
        task = {"workload": {"cases": [{"expected": {"status": "returned", "values": [8]}},
                                        {"expected": {"status": "returned", "values": [9]}}]}}
        report = {"schema": "hepta.hia.agent.native-observation.v1", "artifact_sha256": "a"*64,
            "complete": True, "planned_cases": 2, "completed_cases": 2, "repetitions": 1,
            "warmup": 0, "measured_calls": 2, "observations": [
                {"status": "returned", "values": [8], "mismatch": False},
                {"status": "returned", "values": [9], "mismatch": False}]}
        use = {"status": "returned", "termination_confirmed": True, "started": True,
               "returncode": 0, "report": report}
        self.assertTrue(_native_result_correct(use, task, "a"*64))
        report["observations"][1]["values"] = [10]
        self.assertFalse(_native_result_correct(use, task, "a"*64))
        report["observations"][1]["values"] = [9]
        report["observations"].pop()
        self.assertFalse(_native_result_correct(use, task, "a"*64))

    def test_cleanup_uncertainty_does_not_become_success(self):
        task = {"workload": {"cases": []}}
        use = {"status": "returned", "termination_confirmed": False, "report": {}}
        self.assertFalse(_native_result_correct(use, task, "a"*64))


class CampaignIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_tmp = tempfile.TemporaryDirectory()
        cls.original = Path(cls.original_tmp.name) / 'campaign'
        # Every planned row is intentionally over its budget before work starts.
        # This exercises failure denominators quickly, never a fake native pass.
        with contextlib.redirect_stdout(io.StringIO()):
            cls.verdict = run_campaign(cls.original, wall_ns=1)

    @classmethod
    def tearDownClass(cls):
        cls.original_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'copy'
        shutil.copytree(self.original, self.root)
        self.manifest = json.loads((self.root / 'campaign.json').read_bytes())
        self.comparison = json.loads((self.root / 'objects' / self.manifest['comparison_sha256']).read_bytes())
        self.row = self.comparison['arms'][0]['observations'][0]

    def test_every_failed_planned_task_is_retained_and_stays_hold(self):
        result = verify_campaign(self.root)
        self.assertEqual(result['planned_task_arms'], 32)
        self.assertEqual(result['correct_native_task_arms'], 0)
        self.assertEqual(result['native_ndu_evaluations'], 0)
        self.assertEqual(result['p1_acceptance'], 'HOLD')
        self.assertFalse(result['economic_benefit_established'])
        self.assertEqual(result['failed_or_rejected_attempts_retained'], 32)
        self.assertFalse(result['original_receipts_authenticated'])

    def test_modified_original_bytes_are_rejected(self):
        identity = self.row['ledger'][0]['receipt_sha256']
        (self.root / 'objects' / identity).write_bytes(b'{}')
        with self.assertRaisesRegex(CampaignRejected, 'digest and length'):
            verify_campaign(self.root)

    def test_missing_receipt_is_rejected(self):
        (self.root / 'objects' / self.row['result_receipt_sha256']).unlink()
        with self.assertRaises(FileNotFoundError):
            verify_campaign(self.root)

    def test_symlinked_original_object_is_rejected(self):
        path = self.root / 'objects' / self.row['result_receipt_sha256']
        target = self.root / 'external'
        path.rename(target)
        path.symlink_to(target)
        with self.assertRaises(OSError):
            verify_campaign(self.root)

    def test_hardlinked_original_object_is_rejected(self):
        path = self.root / 'objects' / self.row['result_receipt_sha256']
        os.link(path, self.root / 'alias')
        with self.assertRaisesRegex(CampaignRejected, 'single-link'):
            verify_campaign(self.root)

    def test_bundle_total_byte_budget_is_bounded(self):
        with patch("tools.qualify_hia_macro_campaign.MAX_BUNDLE_BYTES", 1):
            with self.assertRaisesRegex(CampaignRejected, 'bundle byte bound'):
                verify_campaign(self.root)

    def test_unknown_external_provider_cost_cannot_be_replaced_with_zero(self):
        self.manifest['external_cost_scope']['real_agent_provider_cost'] = 0
        self.manifest['external_cost_scope']['complete_real_agent_economics'] = True
        (self.root / 'campaign.json').write_bytes(wire(self.manifest))
        with self.assertRaisesRegex(CampaignRejected, 'unknown external costs'):
            verify_campaign(self.root)

    def test_frozen_registration_cannot_change(self):
        value = json.loads((self.root / 'registration.json').read_bytes())
        value['budget']['wall_ns'] += 1
        (self.root / 'registration.json').write_bytes(wire(value))
        with self.assertRaisesRegex(CampaignRejected, 'registration drift'):
            verify_campaign(self.root)

    def test_rehashed_event_cannot_change_charged_wall_cost(self):
        identity = self.row['ledger'][0]['receipt_sha256']
        event = json.loads((self.root / 'objects' / identity).read_bytes())
        event['wall_ns'] += 1
        rewrite_object(self.root, identity, event)
        with self.assertRaisesRegex(CampaignRejected, 'event cost binding'):
            verify_campaign(self.root)

    def test_rehashed_event_cannot_overlap_predecessor(self):
        identity = self.row['ledger'][0]['receipt_sha256']
        event = json.loads((self.root / 'objects' / identity).read_bytes())
        event['start_offset_ns'] += 1
        rewrite_object(self.root, identity, event)
        with self.assertRaisesRegex(CampaignRejected, 'gap, overlap'):
            verify_campaign(self.root)

    def test_result_cannot_invent_provider_receipt_even_after_rehash(self):
        identity = self.row['result_receipt_sha256']
        result = json.loads((self.root / 'objects' / identity).read_bytes())
        result['provider_receipt'] = {'tokens': 100, 'source': 'invented'}
        rewrite_object(self.root, identity, result)
        with self.assertRaisesRegex(CampaignRejected, 'model cost provenance'):
            verify_campaign(self.root)

    def test_fixture_cannot_report_economic_acceptance(self):
        self.manifest['economic_benefit_established'] = True
        (self.root / 'campaign.json').write_bytes(wire(self.manifest))
        with self.assertRaisesRegex(CampaignRejected, 'fixture cannot claim'):
            verify_campaign(self.root)

    def test_execution_order_is_frozen(self):
        self.manifest['execution_order'][0], self.manifest['execution_order'][1] = self.manifest['execution_order'][1], self.manifest['execution_order'][0]
        (self.root / 'campaign.json').write_bytes(wire(self.manifest))
        with self.assertRaisesRegex(CampaignRejected, 'execution order'):
            verify_campaign(self.root)

class MacroProviderSettlementTests(unittest.TestCase):
    """Observer failures remain charged; these authored controls launch no process."""

    def fixture(self, root):
        import sys
        from tools import hia_macro_codex_provider as module
        provider = module.CodexMacroProvider(
            str(Path(sys.executable).absolute()), "authored-no-process-model")
        task = {"id": "authored-task", "specification": {"fixture": True}, "baseline": {}}
        state = {"ledger": [], "budget": {"wall_ns": 1000, "model_tokens": 100}}
        return module, provider, Evidence(root / "evidence"), task, state

    def transport(self, dispatched, *, stdout=None, status="exited", returncode=0,
                  wall_ns=1, error=None):
        from hashlib import sha256
        from tests.test_hia_macro_codex_provider import stream
        stdout = stream() if stdout is None else stdout
        def observe(argv, cwd, output, **options):
            dispatched.append(list(argv))
            output = Path(output)
            output.mkdir()
            raw = {"stdin.raw": options["input_bytes"], "stdout.raw": stdout, "stderr.raw": b""}
            for name, data in raw.items():
                (output / name).write_bytes(data)
            if error is not None:
                raise error
            return {"argv": argv, "cwd": str(cwd), "status": status, "returncode": returncode,
                "cleanup_confirmed": True, "leader_reaped": True, "streams_complete": True,
                "wall_ns": wall_ns, "files": {name: {
                    "bytes": len(data), "sha256": sha256(data).hexdigest()} for name, data in raw.items()}}
        return observe

    def description(self, provider):
        return {"cli_identity": provider.cli_identity, "invocation_path": str(provider.binary),
            "requested_model": provider.model, "reasoning_effort": provider.reasoning_effort,
            "registered_startup_warnings": provider.warnings}

    def test_post_dispatch_observation_failure_freezes_next_cell_and_keeps_unknown_cost(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        from tests.test_hia_macro_codex_provider import stream
        from tools import qualify_hia_macro_campaign as campaign
        for phase in ("transport", "read", "save", "parse", "identity"):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                module, provider, evidence, task, state = self.fixture(root)
                original_read, original_identity = campaign._read_regular, module.identity
                dispatched = []
                failure = RuntimeError("authored unsettled " + phase + " observation")
                def read(path, *args, **kwargs):
                    if dispatched and phase == "read" and Path(path).name == "stdout.raw":
                        raise failure
                    return original_read(path, *args, **kwargs)
                def identity(path):
                    if dispatched and phase == "identity":
                        raise failure
                    return original_identity(path)
                ticks = iter((100, 120, 180))
                journal = Journal(evidence, "ordinary", "authored-task",
                    {"wall_ns": 1000}, clock=lambda: next(ticks))
                with contextlib.ExitStack() as stack:
                    call = stack.enter_context(patch.object(module, "run_owned",
                        side_effect=self.transport(dispatched,
                            error=failure if phase == "transport" else None)))
                    stack.enter_context(patch.object(campaign, "_read_regular", side_effect=read))
                    stack.enter_context(patch.object(module, "identity", side_effect=identity))
                    if phase == "save":
                        stack.enter_context(patch.object(module, "store_raw", side_effect=failure))
                    if phase == "parse":
                        stack.enter_context(patch.object(module, "parse_stream", side_effect=failure))
                    with self.assertRaisesRegex(CampaignRejected, "authored unsettled"):
                        journal.run("model", "authored original dispatch", lambda: provider.invoke(
                            task, state, evidence, root / "first",
                            remaining_wall_ns=1000, remaining_tokens=100), model=True)
                    self.assertEqual(len(journal.entries), 1)
                    row = journal.entries[0]
                    self.assertEqual((row["status"], row["wall_ns"], row["model_tokens"]),
                        ("failed", 80, None))
                    self.assertFalse(ledger_totals(journal.entries)["complete"])
                    event = json.loads((evidence.root / "objects" / row["receipt_sha256"]).read_bytes())
                    self.assertIsNone(event["output"])
                    self.assertEqual(event["failure"]["type"], "RuntimeError")
                    self.assertIsNotNone(provider.blocked_reason)
                    later = provider.invoke(task, state, evidence, root / "later",
                        remaining_wall_ns=1000, remaining_tokens=100)
                    self.assertEqual(later["status"], "not_attempted")
                    self.assertIsNone(later["process"])
                    self.assertEqual(call.call_count, 1)
                self.assertEqual(len(dispatched), 1)
                self.assertFalse((root / "later").exists())
                self.assertEqual((root / "first/transport/stdout.raw").read_bytes(), stream())

    def test_invalid_unknown_or_over_budget_provider_receipts_block_next_launch_without_refund(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        from tests.test_hia_macro_codex_provider import stream, USAGE
        unknown = stream(usage={"input_tokens": 17, "output_tokens": 9})
        ambiguous = stream() + json.dumps({
            "type": "turn.completed", "usage": USAGE}).encode() + b"\n"
        invalid = stream(answer={"candidate": {}, "selected_id": "invalid"})
        zero = stream(usage={name: 0 for name in USAGE})
        cases = (
            ("unknown", {"stdout": unknown, "status": "protocol_violation"}, 100, "failed", None),
            ("ambiguous", {"stdout": ambiguous, "status": "protocol_violation"}, 100, "failed", None),
            ("invalid", {"stdout": invalid}, 100, "failed", 28),
            ("process", {"status": "process_failure", "returncode": 9}, 100, "failed", 28),
            ("zero", {"stdout": zero}, 100, "failed", 0),
            ("tokens", {}, 27, "over_budget", 28),
            ("wall", {"wall_ns": 11}, 100, "over_budget", 28),
        )
        for label, options, allowance, expected_status, expected_tokens in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                module, provider, evidence, task, state = self.fixture(root)
                dispatched = []
                ticks = iter((100, 120, 180))
                journal = Journal(evidence, "ordinary", "authored-task",
                    {"wall_ns": 1000}, clock=lambda: next(ticks))
                with patch.object(module, "run_owned",
                        side_effect=self.transport(dispatched, **options)) as call:
                    with self.assertRaises(CampaignRejected):
                        journal.run("model", "authored original provider result", lambda: provider.invoke(
                            task, state, evidence, root / "first",
                            remaining_wall_ns=10 if label == "wall" else 1000,
                            remaining_tokens=allowance), model=True)
                    self.assertEqual(len(journal.entries), 1)
                    row = journal.entries[0]
                    self.assertEqual((row["status"], row["wall_ns"], row["model_tokens"]),
                        ("failed", 80, expected_tokens))
                    self.assertEqual(ledger_totals(journal.entries)["complete"], expected_tokens is not None)
                    event = json.loads((evidence.root / "objects" / row["receipt_sha256"]).read_bytes())
                    first = event["output"]
                    self.assertEqual(first["status"], expected_status)
                    self.assertEqual(first["charged_model_tokens"], expected_tokens)
                    self.assertFalse(first["strong_ordinary_advice_observed"])
                    self.assertIsNotNone(provider.blocked_reason)
                    later = provider.invoke(task, state, evidence, root / "later",
                        remaining_wall_ns=1000, remaining_tokens=100)
                    self.assertEqual(later["status"], "not_attempted")
                    self.assertIsNone(later["process"])
                    self.assertEqual(call.call_count, 1)
                self.assertFalse((root / "later").exists())
                self.assertEqual((root / "first/transport/stdout.raw").read_bytes(),
                    options.get("stdout", stream()))
                originals = {key: (evidence.root / "objects" / key).read_bytes()
                             for key in evidence.inventory}
                module.verify_receipt(first, originals, self.description(provider))
                module.verify_receipt(later, originals, self.description(provider))

    def test_qualified_provider_then_candidate_failure_does_not_freeze_next_model_cell(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            module, provider, evidence, task, state = self.fixture(root)
            dispatched = []
            ticks = iter((100, 120, 180, 190, 240, 250, 300))
            journal = Journal(evidence, "ordinary", "authored-task",
                {"wall_ns": 1000}, clock=lambda: next(ticks))
            with patch.object(module, "run_owned", side_effect=self.transport(dispatched)) as call:
                first = journal.run("model", "authored qualified original provider", lambda: provider.invoke(
                    task, state, evidence, root / "first",
                    remaining_wall_ns=1000, remaining_tokens=100), model=True)
                self.assertEqual(first["status"], "completed")
                self.assertTrue(first["strong_ordinary_advice_observed"])
                self.assertIsNone(provider.blocked_reason)
                def candidate_failure():
                    raise ValueError("authored candidate checker refusal after valid provider return")
                with self.assertRaisesRegex(CampaignRejected, "candidate checker refusal"):
                    journal.run("verification", "authored later candidate rejection", candidate_failure)
                self.assertIsNone(provider.blocked_reason)
                later_state = {**state, "ledger": deepcopy(journal.entries)}
                later = journal.run("model", "authored next scheduled provider cell", lambda: provider.invoke(
                    task, later_state, evidence, root / "later",
                    remaining_wall_ns=800, remaining_tokens=72), model=True)
                self.assertEqual(call.call_count, 2)
            self.assertEqual([row["status"] for row in journal.entries],
                ["completed", "failed", "completed"])
            self.assertEqual([row["model_tokens"] for row in journal.entries], [28, 0, 28])
            costs = ledger_totals(journal.entries)
            self.assertTrue(costs["complete"])
            self.assertEqual(costs["observed_wall_ns"], 200)
            self.assertEqual(costs["observed_model_tokens"], 56)
            self.assertEqual(later["status"], "completed")
            self.assertTrue(later["strong_ordinary_advice_observed"])
            self.assertIsNone(provider.blocked_reason)
            originals = {key: (evidence.root / "objects" / key).read_bytes()
                         for key in evidence.inventory}
            module.verify_receipt(first, originals, self.description(provider))
            module.verify_receipt(later, originals, self.description(provider))




class MultistepNativeSettlementTests(unittest.TestCase):
    """Controller-only fault injection; no real native or model execution."""

    def provider(self):
        class Provider:
            blocked_reason = None
            calls = 0

            def invoke(self, *args, **kwargs):
                self.calls += 1
                return {'status':'completed','charged_model_tokens':20000,
                        'answer':{'assembly':'authored fixture'}}
        return Provider()

    def cell(self, directory, arm, provider, *, fault_index=None, fault=None, rank_error=None,
             evaluation_records=None, evaluation_history=None, evaluation_error=None, evaluation_result=None):
        from hashlib import sha256
        from types import SimpleNamespace
        from tests.hia_ndu_scalar_fixture import fixture_rank
        from tools import qualify_hia_macro_multistep as module

        evidence = Evidence(directory)
        used, native_calls, setup_calls = [], [], []
        images = {'baseline':b'BASELINE','candidate':b'NEW'}

        def ref(name):
            return {'id':name,'sha256':sha256(images.get(name,name.encode())).hexdigest(),
                    'uri':'hia://artifacts/'+name}

        class Client:
            records = []

            def result(self, tool, arguments):
                used.append(tool)
                if tool == 'hia_adopt':
                    return {'current':{'generation':'1','epoch':'1'},
                            'previous':{'generation':'0','epoch':'0'}}
                return {'current':{'generation':'0','epoch':'2'}}

        client = Client()
        if evaluation_history is not None:
            client.records.extend(deepcopy(evaluation_history))

        class Session:
            def __init__(self, *args, **kwargs):
                self.client, self.discovery, self.imported = client, {'fixture':True}, 0

            def freeze(self, *args, **kwargs):
                return {'fixture':True}

            def import_program(self, *args):
                self.imported += 1
                return ref('baseline' if self.imported == 1 else 'candidate')

            def verify(self, *args, **kwargs):
                return {'checks':[{'status':'proved'}],'verification_receipt':ref('proof')}

            def emit(self, program, **kwargs):
                return {'native_artifact':program,'build_receipt':ref('build')}

            def encoding(self, *args):
                return {'verification_receipt':ref('encoding')}

            def evaluate(self, *args, **kwargs):
                if evaluation_records is not None:
                    client.records.extend(deepcopy(evaluation_records))
                if evaluation_error is not None:
                    raise evaluation_error
                if evaluation_result is not None:
                    return deepcopy(evaluation_result)
                return {'planned_workload_complete':True,'termination_confirmed':True,'outcome':'improved',
                        'evaluation_receipt':ref('evaluation')}

            def read(self, artifact):
                return images[artifact['id']]

            def harvest(self, *args):
                pass

            def arguments(self, **kwargs):
                return kwargs

        def service(*args, **kwargs):
            setup_calls.append('setup')
            return SimpleNamespace(identities={'fixture':True},call=None,close=lambda:None)

        def native(*args, **kwargs):
            index = len(native_calls)
            native_calls.append(args[0])
            if index == fault_index:
                if isinstance(fault, Exception):
                    raise fault
                return deepcopy(fault)
            return {'status':'returned','termination_confirmed':True,
                    'wall_ns':'1','report':{'total_native_ns':'1'}}

        def rank(*args, **kwargs):
            if rank_error is not None:
                raise rank_error
            return fixture_rank(*args, **kwargs)

        public = {'id':'authored-native-settlement','instruction':'fixture','specification':{},
                  'baseline':{},'baseline_assembly':'fixture','objective':{},
                  'provenance':{'authored_test_only':True}}
        hidden = {'cases':[{'function':'transform','arguments':[x]} for x in range(256)]}
        registration = {'budget':{'wall_ns':180_000_000_000,'model_tokens':32768},
                        'installation':{'fixture':True},'tool_objective':{},
                        'objective_sha256':'a'*64}
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(module,'HIAAgentService',side_effect=service))
            stack.enter_context(patch.object(module,'ToolClient',return_value=client))
            stack.enter_context(patch.object(module,'CapturingSession',Session))
            stack.enter_context(patch.object(module,'assemble_program',
                return_value=SimpleNamespace(as_dict=lambda:{'authored_fixture':True})))
            stack.enter_context(patch.object(module,'_native_result_correct',
                side_effect=lambda value,*args:value.get('status') == 'returned'))
            stack.enter_context(patch.object(module,'run_native_batch',side_effect=native))
            stack.enter_context(patch.object(module,'_native_rank',side_effect=rank))
            row, _ = module.run_cell(evidence,public,hidden,
                {'input_sha256':'b'*64,'qualification_receipt_sha256':'c'*64},
                arm,registration,provider=provider,bridge={'authored_fixture':True},
                state_parent=Path(directory)/'unused-state',calibration=[])
        result = json.loads((evidence.root/'objects'/row['result_receipt_sha256']).read_bytes())
        events = [json.loads((evidence.root/'objects'/entry['receipt_sha256']).read_bytes())
                  for entry in row['ledger']]
        return row, result, events, used, native_calls, setup_calls

    def assert_later_cell_blocked(self, directory, arm, provider):
        calls = provider.calls
        later, _, _, used, native, setup = self.cell(directory,arm,provider)
        self.assertFalse(later['correct'])
        self.assertEqual(provider.calls,calls)
        self.assertEqual((used,native,setup),([],[],[]))

    def test_native_exception_at_each_stage_freezes_later_dispatch_and_retains_failed_cost(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        for arm in ('fixed','greedy','ordinary','ndu'):
            for stage in range(3):
                with self.subTest(arm=arm,stage=stage), tempfile.TemporaryDirectory() as temporary:
                    provider = self.provider()
                    row, result, events, used, native, _ = self.cell(
                        Path(temporary)/'first',arm,provider,fault_index=stage,
                        fault=RuntimeError('authored unconfirmed native cleanup'))
                    self.assertFalse(row['correct'])
                    self.assertEqual(provider.calls,int(stage > 0))
                    self.assertEqual(len(native),stage+1)
                    self.assertEqual(used,['hia_adopt'] if stage == 2 else [])
                    self.assertEqual(provider.blocked_reason,'original_native_attempt_receipts_unsettled')
                    self.assertTrue(any(event['status'] == 'failed' and event['failure']
                        and 'authored unconfirmed native cleanup' in event['failure']['message']
                        for event in events))
                    costs = ledger_totals(row['ledger'])
                    self.assertEqual(costs['observed_model_tokens'],20000 * int(stage > 0))
                    self.assertEqual(costs['observed_wall_ns'],result['measurement_endpoint_ns'])
                    self.assertEqual(result['original_budget'],
                        {'wall_ns':180_000_000_000,'model_tokens':32768})
                    self.assert_later_cell_blocked(Path(temporary)/'later',arm,provider)

    def test_missing_or_false_termination_retains_original_return_and_blocks_all_stages(self):
        for arm in ('fixed','greedy','ordinary','ndu'):
            for stage in range(3):
                for terminated in (None,False):
                    fault = {'status':'returned','wall_ns':'1','report':{'total_native_ns':'1'}}
                    if terminated is not None:
                        fault['termination_confirmed'] = terminated
                    with self.subTest(arm=arm,stage=stage,terminated=terminated), \
                            tempfile.TemporaryDirectory() as temporary:
                        provider = self.provider()
                        row, _, events, used, native, _ = self.cell(
                            Path(temporary)/'first',arm,provider,fault_index=stage,fault=fault)
                        self.assertFalse(row['correct'])
                        self.assertEqual(provider.calls,int(stage > 0))
                        self.assertEqual(len(native),stage+1)
                        self.assertEqual(used,['hia_adopt'] if stage == 2 else [])
                        self.assertEqual(provider.blocked_reason,'original_native_attempt_receipts_unsettled')
                        self.assertTrue(any(event['output'] == fault for event in events))
                        self.assert_later_cell_blocked(Path(temporary)/'later',arm,provider)


    def test_native_ndu_rank_exception_freezes_later_cell_without_refund(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        with tempfile.TemporaryDirectory() as temporary:
            provider = self.provider()
            row, result, events, used, native, _ = self.cell(
                Path(temporary)/'first','ndu',provider,
                rank_error=RuntimeError('authored native NDU outcome or observation unsettled'))
            self.assertFalse(row['correct'])
            self.assertEqual(provider.calls,1)
            self.assertEqual(len(native),2)
            self.assertEqual(used,[])
            self.assertEqual(provider.blocked_reason,'original_native_ndu_attempt_receipts_unsettled')
            self.assertTrue(any(event['phase'] == 'controller' and event['status'] == 'failed'
                and event['failure'] and 'authored native NDU outcome or observation unsettled'
                in event['failure']['message'] for event in events))
            costs = ledger_totals(row['ledger'])
            self.assertEqual(costs['observed_model_tokens'],20000)
            self.assertEqual(costs['observed_wall_ns'],result['measurement_endpoint_ns'])
            self.assertEqual(result['original_budget'],
                {'wall_ns':180_000_000_000,'model_tokens':32768})
            self.assert_later_cell_blocked(Path(temporary)/'later','ndu',provider)


    def evaluation_record(self, code='E_HIA_ABI', *, phase='execution', retry='correct_input'):
        from tools import qualify_hia_macro_multistep as module
        return {'tool':'hia_evaluate','arguments':{'authored_fixture':True},'elapsed_ns':'1',
                'response':{'contract_version':module.VERSION,'request_id':'authored-evaluation',
                            'status':'rejected','error':{'code':code,'phase':phase,
                            'message':'authored original tool refusal','retry_action':retry,
                            'details_artifact':None}}}

    def test_evaluation_unknown_originals_stop_following_probe_and_later_cells(self):
        from hepta.hia_agent_macro_policy import ledger_totals
        from tools import qualify_hia_macro_multistep as module
        ordinary = self.evaluation_record()
        unknown_record = {'tool':'hia_evaluate','arguments':{'authored_fixture':True},
                          'elapsed_ns':'1','outcome':'unknown','error_type':'OSError',
                          'error':'authored lost original tool response'}
        cases = [
            ('termination_unknown',[self.evaluation_record('E_HIA_TERMINATION_UNKNOWN',retry='observe_original')],None),
            ('request_unknown',[self.evaluation_record('E_HIA_REQUEST_UNKNOWN',phase='admission',retry='observe_original')],None),
            ('budget_busy',[self.evaluation_record('E_HIA_BUDGET_BUSY',retry='stop')],None),
            ('generic_native_oserror',[self.evaluation_record('E_HIA_REJECTED',phase='admission')],None),
            ('no_original_response',[],None),
            ('unknown_original_response',[unknown_record],None),
            ('duplicate_ordinary_records',[ordinary,ordinary],None),
            ('old_ordinary_record_cannot_settle_missing_new_response',[],[ordinary]),
            ('ordinary_code_wrong_phase',[self.evaluation_record(phase='adoption')],None),
            ('ordinary_code_observe_original',[self.evaluation_record(retry='observe_original')],None),
        ]
        for arm in ('fixed','greedy','ordinary','ndu'):
            for name, records, history in cases:
                with self.subTest(arm=arm,case=name), tempfile.TemporaryDirectory() as temporary:
                    provider = self.provider()
                    row, result, events, used, native, _ = self.cell(
                        Path(temporary)/'first',arm,provider,evaluation_records=records,
                        evaluation_history=history,
                        evaluation_error=module.QualificationFailure('authored tool refusal; inspect original record'))
                    self.assertFalse(row['correct'])
                    self.assertEqual(provider.calls,1)
                    self.assertEqual(len(native),1)  # The baseline settled; no candidate probe dispatched.
                    self.assertEqual(used,[])
                    self.assertEqual(provider.blocked_reason,'original_native_evaluation_receipts_unsettled')
                    event = next(e for e in events if e['label'] == 'frozen full-domain and size objective')
                    self.assertEqual(event['status'],'failed')
                    self.assertEqual(event['tool_records'],records)
                    costs = ledger_totals(row['ledger'])
                    self.assertEqual(costs['observed_model_tokens'],20000)
                    self.assertEqual(costs['observed_wall_ns'],result['measurement_endpoint_ns'])
                    self.assert_later_cell_blocked(Path(temporary)/'later',arm,provider)

    def test_evaluation_success_without_explicit_terminal_confirmation_stays_fenced(self):
        for arm in ('fixed','greedy','ordinary','ndu'):
            for terminal in (None,False,1):
                result = {'planned_workload_complete':True,'outcome':'improved'}
                if terminal is not None:
                    result['termination_confirmed'] = terminal
                with self.subTest(arm=arm,terminal=terminal), tempfile.TemporaryDirectory() as temporary:
                    provider = self.provider()
                    row, _, events, used, native, _ = self.cell(
                        Path(temporary)/'first',arm,provider,evaluation_result=result)
                    self.assertFalse(row['correct'])
                    self.assertEqual(provider.calls,1)
                    self.assertEqual(len(native),1)
                    self.assertEqual(used,[])
                    self.assertEqual(provider.blocked_reason,'original_native_evaluation_receipts_unsettled')
                    self.assertTrue(any(event['output'] == result for event in events))
                    self.assert_later_cell_blocked(Path(temporary)/'later',arm,provider)

    def test_source_audited_preexecution_evaluation_refusals_preserve_later_cells(self):
        from tools import qualify_hia_macro_multistep as module
        ordinary = {'E_HIA_EXECUTION_PROFILE':'execution', 'E_HIA_ABI':'execution',
                    'E_HIA_BASELINE':'execution', 'E_HIA_CLAIM_REQUIRED':'verification'}
        for arm in ('fixed','greedy','ordinary','ndu'):
            for code, phase in ordinary.items():
                with self.subTest(arm=arm,code=code), tempfile.TemporaryDirectory() as temporary:
                    provider = self.provider()
                    record = self.evaluation_record(code,phase=phase)
                    row, _, events, used, native, _ = self.cell(
                        Path(temporary)/'first',arm,provider,evaluation_records=[record],
                        evaluation_error=module.QualificationFailure('authored terminal tool refusal'))
                    self.assertFalse(row['correct'])
                    self.assertIsNone(provider.blocked_reason)
                    self.assertEqual(used,[])
                    self.assertEqual(len(native),1)
                    event = next(e for e in events if e['label'] == 'frozen full-domain and size objective')
                    self.assertEqual(event['tool_records'],[record])
                    later, _, _, later_used, later_native, later_setup = self.cell(
                        Path(temporary)/'later',arm,provider)
                    self.assertTrue(later['correct'])
                    self.assertIsNone(provider.blocked_reason)
                    self.assertEqual(later_used,['hia_adopt','hia_rollback'])
                    self.assertEqual(len(later_native),3)
                    self.assertEqual(later_setup,['setup'])

    def test_confirmed_terminal_rejection_preserves_later_cell_and_final_cleanup(self):
        for arm in ('fixed','greedy','ordinary','ndu'):
            for stage in range(3):
                with self.subTest(arm=arm,stage=stage), tempfile.TemporaryDirectory() as temporary:
                    provider = self.provider()
                    fault = {'status':'faulted','termination_confirmed':True,
                             'wall_ns':'1','report':{'total_native_ns':'1'}}
                    row, _, events, used, native, _ = self.cell(
                        Path(temporary)/'first',arm,provider,fault_index=stage,fault=fault)
                    self.assertFalse(row['correct'])
                    self.assertIsNone(provider.blocked_reason)
                    self.assertEqual(len(native),stage+1)
                    self.assertEqual(used,['hia_adopt','hia_rollback'] if stage == 2 else [])
                    self.assertTrue(any(event['output'] == fault for event in events))
                    later, _, _, later_used, later_native, later_setup = self.cell(
                        Path(temporary)/'later',arm,provider)
                    self.assertTrue(later['correct'])
                    self.assertIsNone(provider.blocked_reason)
                    self.assertEqual(later_used,['hia_adopt','hia_rollback'])
                    self.assertEqual(len(later_native),3)
                    self.assertEqual(later_setup,['setup'])


if __name__ == '__main__':
    unittest.main()
