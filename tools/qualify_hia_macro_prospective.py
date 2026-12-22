#!/usr/bin/env python3
"""Versioned prospective four-arm experiment; original v1/v2 records stay intact.

Preparation performs no model call. Run uses the existing strictly bound real
provider, local HIA service, native artifact observer and source-bound NDU ABI.
Offline verify is a receipt/causality/accounting check, never fresh execution or
provider attestation. All economic and generalization claims remain HOLD.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_macro_policy import PHASES, digest, ledger_totals, wire
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_ndu_optimizer import _bridge_identity
from hepta.hia_ndu_scalar_selection import resolve_scalar_selection
from tools.hia_agent_native_qualification import ToolClient
from tools.hia_macro_multistep_provider import StructuredProvider, request_document, verify_receipt
from tools.hia_macro_prospective_policy import (ARMS, TRANSFORMS, INSTRUCTIONS,
    DEFAULT_FORECAST, make_state, select, dispatch_admission, plan_table, native_request, ordinary_selection)
from tools import qualify_hia_macro_multistep as previous
from tools.qualify_hia_macro_campaign import (CampaignRejected, CapturingSession,
    Evidence, Journal, _json, _native_result_correct, _new_file, _read_regular)

SCHEMA = 'hepta.hia.agent.macro-prospective.v1'
PROTOCOL_PATH = ROOT/'benchmarks/hia_macro_prospective/PROTOCOL.json'
NEW_SOURCES = ('tools/qualify_hia_macro_prospective.py', 'tools/hia_macro_prospective_policy.py',
    'benchmarks/hia_macro_prospective/PROTOCOL.json', 'docs/HIA_AGENT_MACRO_PROSPECTIVE.md')


def require(ok, message):
    if not ok:
        raise CampaignRejected('E_HIA_PROSPECTIVE_CAMPAIGN: ' + message)


def source_identity():
    names = set(previous.source_identity()) | set(NEW_SOURCES)
    return {name: sha256(_read_regular(ROOT/name)).hexdigest() for name in sorted(names)}


def protocol():
    value = _json(_read_regular(PROTOCOL_PATH))
    require(value['schema'] == 'hepta.hia.agent.macro-prospective-protocol.v1'
        and value['arms'] == list(ARMS) and value['calibration_tasks'] == 2
        and value['heldout_tasks'] == 4 and value['forecast'] == DEFAULT_FORECAST
        and value['per_cell'] == previous.protocol()['per_cell']
        and value['actions'] == ['stop', *TRANSFORMS], 'registered protocol/budgets changed')
    return value


def prepare(registration_path, output, **kwargs):
    # Reuse the exact native feasibility, launcher and provider admissions. The
    # intermediate file is explicitly a new preparation record, never an old
    # observation transformed into a prospective result.
    with tempfile.TemporaryDirectory(prefix='prospective-admission-') as temporary:
        plan = previous.prepare(registration_path, Path(temporary)/'admission.json', **kwargs)
    plan.update(schema=SCHEMA, protocol=protocol(), source_identity=source_identity(),
        max_native_evaluations=24, p2_acceptance='HOLD',
        scope='new prospective local-domain synthetic study; no historical result inherited')
    _new_file(output, wire(plan)+b'\n')
    return plan


def public_request(public, history, costs, calibration, action, advice_sha256):
    require(action in TRANSFORMS, 'registered transformation class required before provider dispatch')
    task = deepcopy(public)
    task['instruction'] += '\nRegistered search action: ' + action + '. ' + INSTRUCTIONS[action]
    request = request_document(task, history, costs, calibration=calibration)
    request['prospective_controller'] = {'schema': SCHEMA, 'action': action,
        'advice_sha256': advice_sha256, 'original_public_task_sha256': digest(public),
        'instruction_source': 'registered public transformation class; no private teacher'}
    return request


def _attempt_summary(current):
    return {'action': current['action'], 'wall_ns': current['attempt_wall_ns'],
        'model_tokens': current['attempt_model_tokens'], 'quality_complete': current['quality_complete'],
        'settled': current['settled'], 'receipt_sha256': current['attempt_receipt_sha256']}


def native_wall_ns(observation):
    """Decode the native observer's exact decimal wire clock without rewriting it."""
    value = observation['wall_ns']
    if type(value) is str:
        require(0 < len(value) <= 16 and value.isascii() and value.isdigit()
            and str(int(value)) == value, 'native wall clock is not canonical decimal nanoseconds')
        value = int(value)
    require(type(value) is int and 0 <= value <= 10**15, 'native wall clock is not a bounded exact integer')
    return value


def phase_inventory(journal, execution_kind):
    inventory = {}
    for phase in sorted(PHASES):
        receipts = [r['receipt_sha256'] for r in journal.entries if r['phase'] == phase]
        body = {'schema': 'hepta.hia.agent.prospective-phase.v1', 'arm': journal.arm,
            'task_id': journal.task, 'phase': phase, 'driver_kind': execution_kind,
            'event_receipts': receipts,
            'not_performed_reason': None if receipts else 'not invoked in this recorded cell; unobserved costs are not inferred'}
        inventory[phase] = {'performed': bool(receipts), 'receipt_sha256': journal.evidence.put(body)}
    return inventory


def run_cell(evidence, public, hidden, item, arm, registration, *, provider, bridge, state_parent, calibration,
             execution_kind='codex_cli'):
    require(execution_kind in {'codex_cli', 'authored_no_model_control'}, 'execution kind')
    budget = registration['budget']
    journal = Journal(evidence, arm, public['id'], budget)
    service, baseline_build, baseline_use, final_use, adopted = None, None, None, None, None
    baseline_bytes, chosen, failure = None, None, None
    rounds, attempts, decisions, supports, native_observations = [], [], [], [], []
    qualified, quality, unsafe = None, False, False
    workload = {'schema': 'hepta.hia.agent.workload.v1', 'cases': hidden['cases'],
        'warmup_iterations': 0, 'repetitions': 1}
    task_view = {'workload': workload}

    def remaining():
        return max(0, budget['wall_ns']-(time.monotonic_ns()-journal.origin))

    def costs():
        totals = ledger_totals(journal.entries)
        return {'original': budget, 'observed': totals, 'remaining_wall_ns': remaining(),
            'remaining_tokens': budget['model_tokens']-totals['observed_model_tokens']}

    def execute(build):
        nonlocal unsafe
        # Settlement is a campaign-wide precondition at every native stage,
        # including baseline and final use, not only a candidate probe. Keep
        # the original result in the journal, but never launch a later cell
        # after an original child outcome could not be established.
        try:
            observed = run_native_batch(journal.session.read(build['native_artifact']),
                {'transform': {'params': ['u8'], 'returns': ['u8']}}, hidden['cases'],
                timeout_ms=min(10000, remaining()//1_000_000), memory_bytes=536870912)
        except Exception:
            unsafe = True
            provider.blocked_reason = 'original_native_execution_settlement_unknown'
            raise
        if observed.get('termination_confirmed') is not True:
            unsafe = True
            provider.blocked_reason = 'original_native_execution_settlement_unknown'
        return observed

    def retain_native(value):
        record = deepcopy(value)
        record['stdin_sha256'] = evidence.put(record.pop('stdin'), binary=True)
        if record['pump'] is not None:
            for stream in ('stdout', 'stderr'):
                raw = record['pump'].pop(stream)
                record['pump'][stream+'_sha256'] = evidence.put(raw, binary=True)
                record['pump'][stream+'_bytes'] = len(raw)
        native_observations.append(evidence.put(record))

    try:
        require(getattr(provider, 'blocked_reason', None) is None,
                'provider frozen by earlier unsettled outcome; no new execution')

        def setup():
            nonlocal service
            service = HIAAgentService(state_parent/(public['id']+'-'+arm))
            require(service.identities == registration['installation'], 'worker changed since freeze')
            journal.client = ToolClient(service.call)
            return {'installation': service.identities}

        journal.run('setup', 'initialize isolated local domain worker', setup)

        def discover():
            journal.session = CapturingSession(journal.client, evidence,
                prefix='macro-prospective/'+public['id']+'/'+arm)
            return journal.session.discovery

        journal.run('discovery', 'exact contract and profiles', discover)
        session = journal.session
        journal.run('setup', 'initial context for baseline import', lambda: session.freeze(workload,
            budget={'max_total_wall_ms': max(1, remaining()//1_000_000), 'max_candidates': 4,
                'max_model_tokens': budget['model_tokens']}))
        baseline = journal.run('search', 'import frozen public baseline', lambda: session.import_program(public['baseline']))
        journal.run('setup', 'freeze strict maintenance objective', lambda: session.freeze(workload, baseline=baseline,
            objective=registration['tool_objective'], budget={'max_total_wall_ms': max(1, remaining()//1_000_000),
                'max_candidates': 3, 'max_model_tokens': budget['model_tokens']}))
        base_check = journal.run('verification', 'baseline admission', lambda: session.verify(baseline))
        baseline_build = journal.run('emission', 'canonical baseline shared artifact',
            lambda: session.emit(baseline, receipts=[base_check['verification_receipt']]))
        baseline_bytes = len(session.read(baseline_build['native_artifact']))
        baseline_use = journal.run('evaluation', 'baseline independent complete-domain observation', lambda: execute(baseline_build))
        require(baseline_use.get('termination_confirmed') is True
                and _native_result_correct(baseline_use, task_view, baseline_build['native_artifact']['sha256']),
                'baseline fails independent mathematical oracle')

        # At most three original searches and one terminal decision. Every
        # decision is made before its provider call, never after a finished pool.
        for decision_index in range(4):
            def decide():
                state = make_state(budget=budget, ledger=journal.entries, remaining_wall_ns=remaining(),
                    calibration=calibration, attempts=attempts, qualified_candidate=qualified is not None,
                    use_wall_ns=native_wall_ns(qualified['probe'] if qualified else baseline_use),
                    objective_sha256=registration['objective_sha256'])
                advice = select(state, arm, bridge=bridge, observer=retain_native)
                return {'state': state, 'advice': advice}

            try:
                planned = journal.run('controller', 'prospective decision '+str(decision_index+1), decide)
            except Exception:
                # A rejected native process must not be hidden by later model
                # execution. Retain its original observation and freeze.
                if arm == 'ndu':
                    provider.blocked_reason = 'original_native_planning_attempt_not_qualified'
                raise
            decision_sha = journal.entries[-1]['receipt_sha256']
            decisions.append(decision_sha)
            admission = journal.run('controller', 'prospective dispatch '+str(decision_index+1), lambda:
                dispatch_admission(planned['state'], planned['advice'], remaining_wall_ns=remaining(),
                    observed_costs=ledger_totals(journal.entries)), cleanup=True)
            require(admission['allowed'], 'selected complete continuation no longer fits original allowance')
            action = admission['first_action']
            if action == 'stop':
                break
            require(len(rounds) < 3, 'no provider call beyond original three rounds')
            offered = costs()
            request = public_request(public, rounds, offered, calibration, action, digest(planned['advice']))
            current = {'round': len(rounds)+1, 'action': action, 'decision_receipt_sha256': decision_sha,
                'dispatch_receipt_sha256': journal.entries[-1]['receipt_sha256'],
                'request_sha256': evidence.put(request), 'assembly': None, 'feedback': None}
            receipt, generated, complete = None, None, False
            round_start, ledger_start = journal.cursor, len(journal.entries)
            try:
                def invoke():
                    nonlocal receipt
                    receipt = provider.invoke(request, evidence,
                        evidence.root/('provider-'+public['id']+'-'+arm+'-'+str(len(rounds)+1)),
                        remaining_wall_ns=offered['remaining_wall_ns'], remaining_tokens=offered['remaining_tokens'])
                    return receipt
                generated = journal.run('model', 'selected search '+str(len(rounds)+1), invoke, model=True)
                current['assembly'] = generated['answer']['assembly']
                core = journal.run('search', 'strict assembly and complete Core admission',
                    lambda: assemble_program(current['assembly']).as_dict())
                candidate = journal.run('search', 'import original selected-class proposal', lambda: session.import_program(core))
                proof = journal.run('verification', 'complete baseline behavior equivalence', lambda: session.verify(candidate,
                    base=baseline, claims=['core_admission', 'behavior_equivalence']))
                require(all(r['status'] == 'proved' for r in proof['checks']), 'candidate proof incomplete')
                build = journal.run('emission', 'canonical candidate shared artifact',
                    lambda: session.emit(candidate, receipts=[proof['verification_receipt']]))
                encoding = journal.run('verification', 'complete emitted encoding check', lambda: session.encoding(candidate, build))
                verification = [proof['verification_receipt'], encoding['verification_receipt']]
                evaluation = journal.run('evaluation', 'frozen full-domain and size objective',
                    lambda: session.evaluate(baseline_build, build, receipts=verification))
                probe = journal.run('evaluation', 'independent candidate full-domain observation', lambda: execute(build))
                if probe.get('termination_confirmed') is not True:
                    unsafe = True
                    raise CampaignRejected('original native outcome unsettled')
                size = len(session.read(build['native_artifact']))
                complete = (size < baseline_bytes and evaluation['planned_workload_complete'] is True
                    and evaluation['outcome'] == 'improved'
                    and _native_result_correct(probe, task_view, build['native_artifact']['sha256']))
                support = {'round': len(rounds)+1, 'program': candidate, 'build': build, 'proof': proof,
                    'encoding': encoding, 'evaluation': evaluation, 'probe': probe,
                    'assembly_sha256': sha256(current['assembly'].encode()).hexdigest(),
                    'artifact_bytes': size, 'baseline_bytes': baseline_bytes, 'quality_complete': complete}
                support_sha = evidence.put(support)
                supports.append(support_sha)
                if complete and qualified is None:
                    qualified, chosen = support, support_sha
                current['feedback'] = {'status': 'quality_complete' if complete else 'task_not_delivered',
                    'support_sha256': support_sha, 'baseline_bytes': baseline_bytes, 'candidate_bytes': size,
                    'all_256_correct': _native_result_correct(probe, task_view, build['native_artifact']['sha256'])}
            except Exception as exc:
                current['feedback'] = {'status': 'rejected', 'diagnostic': str(exc)[:2048],
                    'event_receipt_sha256': journal.entries[-1]['receipt_sha256'],
                    'source': 'actual original provider/parser/checker/tool/observer result'}
                if unsafe or receipt is None or (receipt.get('status') != 'completed'
                        and receipt.get('recoverable_content_rejection') is not True):
                    provider.blocked_reason = getattr(provider, 'blocked_reason', None) or 'original_attempt_unsettled'
                    unsafe = True
            totals = ledger_totals(journal.entries[ledger_start:])
            settlement = (not unsafe and receipt is not None and (receipt.get('status') == 'completed'
                or receipt.get('recoverable_content_rejection') is True) and totals['complete'])
            attempt_record = {'schema': SCHEMA, 'action': action, 'round': len(rounds)+1,
                'event_receipts': [r['receipt_sha256'] for r in journal.entries[ledger_start:]],
                'start_offset_ns': round_start-journal.origin, 'end_offset_ns': journal.cursor-journal.origin,
                'wall_ns': journal.cursor-round_start, 'model_tokens': totals['observed_model_tokens'] if totals['complete'] else None,
                'quality_complete': complete, 'settled': settlement, 'feedback': current['feedback']}
            current.update(attempt_receipt_sha256=evidence.put(attempt_record),
                attempt_wall_ns=attempt_record['wall_ns'], attempt_model_tokens=attempt_record['model_tokens'],
                quality_complete=complete, settled=settlement)
            rounds.append(current)
            attempts.append(_attempt_summary(current))
            require(not unsafe, 'original attempt lacks qualified settlement; no further execution')

        if qualified is not None:
            build, proof, encoding, evaluation = (qualified[k] for k in ('build', 'proof', 'encoding', 'evaluation'))
            adopted = journal.run('adoption', 'conditionally adopt first qualified proposal', lambda:
                session.client.result('hia_adopt', session.arguments(target_slot='macro-prospective',
                    expected_current={'generation': '0', 'epoch': '0'}, candidate_artifact=build['native_artifact'],
                    evaluation_receipt=evaluation['evaluation_receipt'],
                    verification_receipts=[proof['verification_receipt'], encoding['verification_receipt']])))
            final_use = journal.run('future_use', 'actual selected artifact on all 256 oracle inputs', lambda: execute(build))
            quality = final_use.get('termination_confirmed') is True \
                and _native_result_correct(final_use, task_view, build['native_artifact']['sha256'])
            journal.run('rollback', 'restore baseline after final observation', lambda:
                session.client.result('hia_rollback', session.arguments(target_slot='macro-prospective',
                    expected_current=adopted['current'], retained_generation=adopted['previous']['generation'],
                    reason='registered prospective comparison complete')), cleanup=True)
            require(not unsafe, 'original native outcome unsettled; later campaign execution remains frozen')
    except Exception as exc:
        failure, quality = {'type': type(exc).__name__, 'message': str(exc)[:2048]}, False
    finally:
        try:
            journal.session = None
            journal.close(service.close if service else lambda: None)
        except Exception as exc:
            failure, quality = {'type': type(exc).__name__, 'message': str(exc)[:2048]}, False
    totals = ledger_totals(journal.entries)
    within = totals['complete'] and totals['observed_wall_ns'] <= budget['wall_ns'] \
        and totals['observed_model_tokens'] <= budget['model_tokens']
    quality = quality and within and failure is None
    result = {'schema': SCHEMA, 'arm': arm, 'task_id': public['id'], 'original_budget': budget,
        'calibration': deepcopy(calibration), 'rounds': rounds, 'attempts': attempts,
        'decision_event_receipts': decisions, 'candidate_supports': supports,
        'native_original_observations': native_observations,
        'baseline_build': baseline_build, 'baseline_use': baseline_use, 'baseline_bytes': baseline_bytes,
        'selected_support_sha256': chosen, 'adoption': adopted, 'final_use': final_use,
        'quality_complete': quality, 'within_original_budget': within, 'failure': failure,
        'measurement_endpoint_ns': journal.cursor-journal.origin, 'driver_kind': execution_kind,
        'teacher_used_by_provider': execution_kind == 'authored_no_model_control',
        'formal_mcp_first_use': False, 'p2_acceptance': 'HOLD', 'economic_benefit_established': False}
    row = {'task_id': public['id'], **item, 'status': 'completed' if quality else 'failed',
        'correct': quality, 'result_receipt_sha256': evidence.put(result), 'ledger': journal.entries,
        'phase_inventory': phase_inventory(journal, execution_kind)}
    summary = {'task_id': public['id'], 'quality_complete': quality, 'attempts': attempts,
        'adoption_and_rollback_wall_ns': sum(r['wall_ns'] for r in journal.entries if r['phase'] in {'adoption', 'rollback'}),
        'result_receipt_sha256': row['result_receipt_sha256']}
    return row, summary


def run(plan_path, output):
    started = time.monotonic_ns()
    before_cpu = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    plan = _json(_read_regular(plan_path))
    require(plan['schema'] == SCHEMA and plan['protocol'] == protocol()
        and plan['source_identity'] == source_identity()
        and plan['installation'] == installation_manifest(), 'frozen source/protocol drift')
    registration_path = Path(plan['registration_path'])
    registration_raw = _read_regular(registration_path)
    require(sha256(registration_raw).hexdigest() == plan['registration_sha256'], 'task registration drift')
    feasibility_raw = _read_regular(plan['feasibility_path'])
    require(sha256(feasibility_raw).hexdigest() == plan['feasibility_sha256'], 'feasibility drift')
    descriptor = plan['provider']
    provider = StructuredProvider(descriptor['invocation_path'], descriptor['requested_model'],
        warnings=descriptor['registered_startup_warnings'], reasoning_effort=descriptor['reasoning_effort'],
        launcher_binding=descriptor['launcher_binding'])
    require(provider.description() == descriptor, 'provider identity drift')
    require(str(Path(output).absolute()) == descriptor['launcher_binding']['configuration']['campaign_root'],
            'output differs from frozen launcher campaign')
    image, identity = _bridge_identity(plan['bridge'])
    require(identity == plan['native_identity'], 'native source/image identity drift')
    evidence = Evidence(output)
    plan_sha = evidence.put(plan)
    evidence.put(registration_raw, binary=True)
    evidence.put(feasibility_raw, binary=True)
    native_image_sha = evidence.put(image.data, binary=True)
    native_receipt_sha = evidence.put(_read_regular(plan['bridge']['build_receipt']), binary=True)
    frozen_sources = {}
    for name, expected in plan['source_identity'].items():
        raw = _read_regular(ROOT/name)
        require(sha256(raw).hexdigest() == expected, 'source changed during evidence freeze')
        frozen_sources[name] = evidence.put(raw, binary=True)
    objective = {'schema': 'hepta.hia.agent.objective.v1', 'metric': 'artifact_bytes',
        'required_claims': ['core_admission', 'behavior_equivalence', 'encoding_check'],
        'allow_unchanged': False, 'min_improvement_ratio': 0.0}
    objective_sha = evidence.put({'tool_objective': objective, 'quality': plan['protocol']['quality'],
        'decision_objective': plan['protocol']['objective'], 'forecast': DEFAULT_FORECAST})
    budget = {key: plan['protocol']['per_cell'][key] for key in ('wall_ns', 'model_tokens')}
    registration = {'budget': budget, 'installation': plan['installation'],
        'tool_objective': objective, 'objective_sha256': objective_sha}
    registration_sha = evidence.put(registration)
    evidence.named('registration.json', registration)
    prepared = []
    for row in plan['tasks']:
        documents, refs = {}, {}
        for scope in ('public', 'hidden'):
            raw = _read_regular(registration_path.parent/row[scope]['path'])
            require(len(raw) == row[scope]['bytes'] and sha256(raw).hexdigest() == row[scope]['sha256'], 'task changed')
            documents[scope] = _json(raw)
            refs[scope+'_sha256'] = evidence.put(raw, binary=True)
        prepared.append((documents['public'], documents['hidden'], row, refs))
    observations, order = {arm: [] for arm in ARMS}, []
    calibration = {arm: [] for arm in ARMS}
    with tempfile.TemporaryDirectory(prefix='prospective-workers-', dir=evidence.root) as temporary:
        for index, (public, hidden, task, refs) in enumerate(prepared):
            for arm in ARMS[index % 4:]+ARMS[:index % 4]:
                order.append({'task_id': public['id'], 'arm': arm, 'purpose': task['purpose']})
                observed, summary = run_cell(evidence, public, hidden, refs, arm, registration,
                    provider=provider, bridge=plan['bridge'], state_parent=Path(temporary), calibration=calibration[arm])
                observations[arm].append(observed)
                if task['purpose'] == 'calibration':
                    calibration[arm].append(summary)
                print(json.dumps({'task': public['id'], 'arm': arm, 'status': observed['status'],
                    'wall_ns': ledger_totals(observed['ledger'])['observed_wall_ns']}), flush=True)
    require(plan['source_identity'] == source_identity(), 'source changed during campaign')
    comparison_sha = evidence.put({'schema': SCHEMA, 'arms': observations})
    ended = time.monotonic_ns()
    cpu = {}
    for name, kind, before in zip(('parent', 'children'), (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN), before_cpu):
        after = resource.getrusage(kind)
        cpu[name] = round((after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1e9)
    charged = sum(ledger_totals(row['ledger'])['observed_wall_ns'] for rows in observations.values() for row in rows)
    manifest = {'schema': SCHEMA, 'plan_sha256': plan_sha, 'registration_sha256': registration_sha,
        'comparison_sha256': comparison_sha, 'execution_order': order, 'frozen_sources': frozen_sources,
        'native_image_sha256': native_image_sha, 'native_build_receipt_sha256': native_receipt_sha,
        'objects': sorted(evidence.inventory.values(), key=lambda r: r['sha256']),
        'source_identity_after': source_identity(),
        'measurement': {'outer_wall_ns_to_manifest': ended-started, 'charged_cells_wall_ns': charged,
            'outer_unallocated_wall_ns': ended-started-charged, 'cpu_ns': cpu,
            'nested_durations_added_again': False, 'final_manifest_and_verifier_export_included': False,
            'module_imports_before_run_clock_included': False,
            'bridge_build': 'historical source-bound build retained separately; no fictitious current build cost'},
        'provider_http_request_count': None, 'monetary_cost': None,
        'transport': 'in_process_HIAAgentService', 'p2_acceptance': 'HOLD', 'economic_benefit_established': False}
    evidence.named('campaign.json', manifest)
    result = verify(evidence.root)
    evidence.named('verdict.json', result)
    return result


def _read_bundle(root):
    root = Path(root)
    manifest = _json(_read_regular(root/'campaign.json'))
    require(manifest['schema'] == SCHEMA and manifest['p2_acceptance'] == 'HOLD'
        and manifest['economic_benefit_established'] is False
        and manifest['monetary_cost'] is None and manifest['provider_http_request_count'] is None,
        'claims exceed prospective evidence')
    records = manifest['objects']
    require(type(records) is list and len(records) <= 16384
        and len({r['sha256'] for r in records}) == len(records), 'bounded unique object inventory')
    originals, total = {}, 0
    for record in records:
        key = record['sha256']
        require(type(key) is str and len(key) == 64 and all(c in '0123456789abcdef' for c in key), 'object name')
        raw = _read_regular(root/'objects'/key)
        require(len(raw) == record['byte_size'] and sha256(raw).hexdigest() == key, 'original object changed')
        originals[key] = raw
        total += len(raw)
        require(total <= 256*1024*1024, 'bundle size bound')
    return manifest, originals


def _verify_support(support, result, public, hidden, originals, obj):
    index = support['round']-1
    require(0 <= index < len(result['rounds']), 'support is not a dispatched round')
    assembly = result['rounds'][index]['assembly']
    require(type(assembly) is str and sha256(assembly.encode()).hexdigest() == support['assembly_sha256'],
            'support is not original provider text')
    require(obj(support['program']['sha256']) == assemble_program(assembly).as_dict(), 'Core differs from original proposal')
    build, proof, encoding, evaluation = (support[k] for k in ('build', 'proof', 'encoding', 'evaluation'))
    artifact = build['native_artifact']
    require(len(originals[artifact['sha256']]) == support['artifact_bytes']
        and support['baseline_bytes'] == result['baseline_bytes'], 'actual image size differs')
    require(proof['candidate'] == encoding['candidate'] == support['program']
        and all(r['status'] == 'proved' for r in proof['checks']+encoding['checks']), 'candidate proof missing')
    proof_raw, encoding_raw = obj(proof['verification_receipt']['sha256']), obj(encoding['verification_receipt']['sha256'])
    require(proof_raw['candidate'] == encoding_raw['candidate'] == support['program']
        and encoding_raw['subject']['native_artifact'] == artifact
        and encoding_raw['subject']['build_receipt'] == build['build_receipt'], 'original proof binding differs')
    evaluated = obj(evaluation['evaluation_receipt']['sha256'])
    require(evaluated['candidate_artifact'] == evaluation['candidate_artifact'] == artifact
        and evaluated['baseline_artifact'] == result['baseline_build']['native_artifact']
        and evaluated['outcome'] == evaluation['outcome'], 'evaluation image binding differs')
    complete = (support['artifact_bytes'] < result['baseline_bytes']
        and evaluation['planned_workload_complete'] is True and evaluation['outcome'] == 'improved'
        and _native_result_correct(support['probe'], {'workload': {'cases': hidden['cases']}}, artifact['sha256']))
    require(complete == support['quality_complete'], 'incorrect or unchanged proposal qualified')
    return complete


def _verify_native(advice, state, observations, plan, originals, obj):
    rows = plan_table(state)
    require(advice['plan_table'] == rows and advice['state_sha256'] == digest(state)
        and advice['ordinary_counterfactual_selected_id'] == ordinary_selection(rows)
        and advice['counterfactual_is_a_measured_ordinary_arm'] is False
        and advice['decision_precedes_search'] is True
        and advice['forecast_is_observed_benefit'] is False
        and advice['economic_benefit_established'] is False
        and advice['arm'] == 'ndu' and advice['authority'] == 'DENY_ALL', 'prospective table or scope differs')
    if advice['native_ndu_evaluated']:
        request = native_request(state, rows)
        require(request == advice['native_request'] and advice['native_identity'] == plan['native_identity'],
                'native received different plan/budget/identity')
        require(advice['status'] == 'ADVISORY' and rows[0]['feasible'], 'native incumbent/status differs')
        resolution = resolve_scalar_selection(request, advice['native_response'])
        require(resolution == advice['selection_resolution'] and resolution['selected_id'] == advice['selected_id'],
                'original native selection differs')
        matching = [value for value in observations if obj(value['stdin_sha256']) == request]
        require(len(matching) == 1, 'native decision lacks unique original invocation')
        observed = matching[0]
        pump = observed['pump']
        require(observed['response_admitted'] is True and observed['error'] is None
            and observed['native_identity'] == plan['native_identity'] and pump is not None
            and pump['streams_complete'] is True and pump['cleanup_confirmed'] is True
            and pump['returncode'] == 0 and pump['error'] is None
            and obj(pump['stdout_sha256']) == advice['native_response'], 'native response lacks original settled process')
    else:
        require(advice['native_request'] is None and advice['native_response'] is None
            and advice['selection_resolution'] is None and advice['native_identity'] is None,
            'unevaluated decision claimed native output')
        require(advice['status'] == 'BLOCKED' and advice['selected_id'] == 'abstain'
            and not (state['observed_costs']['complete'] and state['forecast']['complete']
                and state['remaining_wall_ns'] > 0 and state['remaining_model_tokens'] >= 0 and rows[0]['feasible']),
            'an active native decision was silently replaced by caller arithmetic')
    row = next(r for r in rows if r['id'] == advice['selected_id'])
    require(advice['first_action'] == row['first_action'], 'selected first action differs')


def verify(root):
    """Replay original bytes and causal ordering, without a provider/native call."""
    manifest, originals = _read_bundle(root)

    def obj(key):
        require(key in originals, 'missing original object')
        return _json(originals[key])

    plan = obj(manifest['plan_sha256'])
    reg = obj(manifest['registration_sha256'])
    comparison = obj(manifest['comparison_sha256'])
    private = obj(plan['registration_sha256'])
    feasibility = obj(plan['feasibility_sha256'])
    require(plan['schema'] == SCHEMA and plan['protocol'] == protocol()
        and plan['source_identity'] == manifest['source_identity_after'] == manifest['frozen_sources']
        and all(key in originals for key in manifest['frozen_sources'].values()), 'original source/protocol inventory differs')
    require(comparison['schema'] == SCHEMA and set(comparison['arms']) == set(ARMS)
        and reg == _json(_read_regular(Path(root)/'registration.json'))
        and reg['budget'] == {k: protocol()['per_cell'][k] for k in ('wall_ns', 'model_tokens')},
        'registered arm/budget changed')
    require(plan['tasks'] == [r for r in private['tasks'] if r['purpose'] != 'firstuse']
        and [r['purpose'] for r in plan['tasks']] == ['calibration']*2+['heldout']*4
        and feasibility['passed'] is True and feasibility['installation'] == plan['installation']
        and feasibility['registration_sha256'] == plan['registration_sha256'], 'task feasibility/freeze differs')
    require(manifest['native_image_sha256'] == plan['native_identity']['binary_sha256']
        and manifest['native_build_receipt_sha256'] == plan['native_identity']['build_receipt_sha256'],
        'retained native image/build receipt differs')
    expected_order = [{'task_id': task['id'], 'arm': arm, 'purpose': task['purpose']}
        for index, task in enumerate(plan['tasks']) for arm in ARMS[index % 4:]+ARMS[:index % 4]]
    require(manifest['execution_order'] == expected_order, 'planned task/arm order changed')
    qualified_tasks = {r['task_id']: r for r in feasibility['tasks']}
    counters = {'provider_cli_sessions': 0, 'model_events': 0, 'unknown_usage_events': 0,
        'native_ndu_evaluations': 0, 'prospective_decisions': 0, 'dispatched_searches': 0,
        'native_planning_attempts': 0, 'native_processes_started': 0,
        'completed_quality_cells': 0, 'failed_attempts': 0}
    by_arm, chronological_cells = {}, {}
    for arm in ARMS:
        rows = comparison['arms'][arm]
        require([r['task_id'] for r in rows] == [t['id'] for t in plan['tasks']], 'registered task omitted/reordered')
        calibration, summaries = [], []
        for row, task in zip(rows, plan['tasks']):
            public, hidden = obj(row['public_sha256']), obj(row['hidden_sha256'])
            require(row['public_sha256'] == task['public']['sha256']
                and row['hidden_sha256'] == task['hidden']['sha256']
                and public['id'] == hidden['id'] == row['task_id']
                and len(hidden['oracle']) == 256
                and hidden['cases'] == [{'function': 'transform', 'arguments': [x],
                    'expected': {'status': 'returned', 'values': [value]}} for x, value in enumerate(hidden['oracle'])]
                and digest(hidden['oracle']) == qualified_tasks[row['task_id']]['oracle_sha256'], 'frozen complete oracle differs')
            result = obj(row['result_receipt_sha256'])
            require(result['schema'] == SCHEMA and result['arm'] == arm and result['task_id'] == row['task_id']
                and result['original_budget'] == reg['budget'] and result['calibration'] == calibration
                and result['teacher_used_by_provider'] is False and result['driver_kind'] == 'codex_cli',
                'cell source/budget/calibration differs or fixture promoted as provider evidence')
            if result['baseline_build'] is not None:
                baseline_artifact = result['baseline_build']['native_artifact']
                require(len(originals[baseline_artifact['sha256']]) == result['baseline_bytes'], 'original baseline size differs')
                if result['baseline_use'] is not None:
                    require(_native_result_correct(result['baseline_use'], {'workload': {'cases': hidden['cases']}},
                        baseline_artifact['sha256']) or result['failure'] is not None, 'baseline oracle mismatch concealed')
            supports = [obj(key) for key in result['candidate_supports']]
            require(len(supports) <= 3 and [s['round'] for s in supports] == sorted({s['round'] for s in supports}),
                    'candidate support was repeated/reordered')
            for support in supports:
                _verify_support(support, result, public, hidden, originals, obj)
            qualified = [r for r in supports if r['quality_complete']]
            chosen = qualified[0] if qualified else None
            require(result['selected_support_sha256'] == (digest(chosen) if chosen else None),
                    'first actual qualified proposal was replaced after observing outcomes')
            observations = [obj(key) for key in result['native_original_observations']]
            require(len(observations) <= 4 and (arm == 'ndu' or not observations), 'unexpected native controller executions')
            counters['native_planning_attempts'] += len(observations)
            for observed in observations:
                require(observed['schema'] == 'hepta.hia.ndu-native-observation.v1'
                    and observed['native_identity'] in (None, plan['native_identity']), 'original native identity differs')
                pump = observed['pump']
                if pump is not None:
                    counters['native_processes_started'] += int(pump.get('started') is True)
                    require(all(len(originals[pump[k+'_sha256']]) == pump[k+'_bytes'] <= 1024*1024+4096
                        for k in ('stdout', 'stderr')) and pump['streams_complete'] == all(pump['eof'].values()),
                        'original native bytes/EOF differ')
                if observed['response_admitted'] is not True:
                    require(result['failure'] is not None and result['quality_complete'] is False,
                            'failed native planning became success')
            prefix, events, cursor, seen_rounds, decisions = [], [], 0, 0, []
            last_planned, last_dispatch = None, None
            for ledger in row['ledger']:
                event = obj(ledger['receipt_sha256'])
                require(all(event[k] == ledger[k] for k in ('id', 'phase', 'status', 'wall_ns', 'model_tokens'))
                    and event['task_id'] == row['task_id'] and event['arm'] == arm
                    and event['start_offset_ns'] == cursor
                    and cursor <= event['operation_start_offset_ns'] <= event['end_offset_ns']
                    and event['wall_ns'] == event['end_offset_ns']-cursor
                    and event['nested_tool_costs_charged_separately'] is False, 'contiguous original cost ledger differs')
                cursor = event['end_offset_ns']
                events.append(event)
                lower = max(0, reg['budget']['wall_ns']-event['end_offset_ns'])
                upper = max(0, reg['budget']['wall_ns']-event['operation_start_offset_ns'])
                if event['label'].startswith('prospective decision ') and event['status'] == 'completed':
                    require(event['label'] == 'prospective decision '+str(len(decisions)+1)
                        and len(decisions) == seen_rounds, 'planning did not precede its next search')
                    last_planned, last_dispatch = event['output'], None
                    state, advice = last_planned['state'], last_planned['advice']
                    past_supports = [s for s in qualified if s['round'] <= seen_rounds]
                    use_ns = native_wall_ns(past_supports[0]['probe'] if past_supports else result['baseline_use'])
                    expected = make_state(budget=reg['budget'], ledger=prefix,
                        remaining_wall_ns=state['remaining_wall_ns'], calibration=calibration,
                        attempts=result['attempts'][:seen_rounds], qualified_candidate=bool(past_supports),
                        use_wall_ns=use_ns, objective_sha256=reg['objective_sha256'])
                    require(state == expected and lower <= state['remaining_wall_ns'] <= upper,
                            'decision used future information or renewed budget')
                    if arm == 'ndu':
                        _verify_native(advice, state, observations, plan, originals, obj)
                        counters['native_ndu_evaluations'] += int(advice['native_ndu_evaluated'])
                    else:
                        require(advice == select(state, arm), 'strong ordinary/fixed/greedy rule differs')
                    decisions.append(ledger['receipt_sha256'])
                    counters['prospective_decisions'] += 1
                elif event['label'].startswith('prospective dispatch '):
                    require(last_planned is not None and last_dispatch is None and event['status'] == 'completed',
                            'dispatch lacks its original planning event')
                    last_dispatch = event['output']
                    require(lower <= last_dispatch['remaining_wall_ns'] <= upper
                        and last_dispatch == dispatch_admission(last_planned['state'], last_planned['advice'],
                            remaining_wall_ns=last_dispatch['remaining_wall_ns'], observed_costs=ledger_totals(prefix)),
                            'dispatch refunded controller or failure costs')
                if event['phase'] == 'model':
                    require(last_dispatch is not None and last_dispatch['allowed']
                        and last_dispatch['first_action'] in TRANSFORMS and seen_rounds < 3
                        and len(decisions) == seen_rounds+1, 'model dispatched before prospective admission or after stop')
                    current = result['rounds'][seen_rounds]
                    require(current['decision_receipt_sha256'] == decisions[-1]
                        and current['dispatch_receipt_sha256'] == prefix[-1]['receipt_sha256']
                        and current['action'] == last_dispatch['first_action'], 'actual search differs from original chosen action')
                    receipt = event['output']
                    if receipt is not None:
                        request = verify_receipt(receipt, originals, plan['provider'])
                        offered = request['original_budget_and_observed_costs']
                        require(offered['original'] == reg['budget'] and offered['observed'] == ledger_totals(prefix)
                            and offered['remaining_tokens'] == reg['budget']['model_tokens']-ledger_totals(prefix)['observed_model_tokens']
                            and max(0, reg['budget']['wall_ns']-event['operation_start_offset_ns']) <= offered['remaining_wall_ns']
                                <= max(0, reg['budget']['wall_ns']-event['start_offset_ns'])
                            and receipt['remaining_wall_ns'] == offered['remaining_wall_ns']
                            and receipt['remaining_tokens'] == offered['remaining_tokens'], 'provider allowance renewed')
                        require(request == public_request(public, result['rounds'][:seen_rounds], offered, calibration,
                            current['action'], digest(last_planned['advice']))
                            and receipt['request_sha256'] == current['request_sha256'], 'unregistered/hidden/future provider input')
                        require(event['model_tokens'] == receipt['charged_model_tokens'], 'actual usage concealed')
                        if receipt['process'] is not None:
                            counters['provider_cli_sessions'] += int('pid' in receipt['process'])
                        if receipt['status'] == 'completed':
                            require(current['assembly'] == receipt['answer']['assembly'], 'proposal differs from original answer')
                    if receipt is None or receipt['charged_model_tokens'] is None:
                        counters['unknown_usage_events'] += 1
                    counters['model_events'] += 1
                    counters['dispatched_searches'] += 1
                    seen_rounds += 1
                    last_dispatch = None
                prefix.append(ledger)
            require(cursor == result['measurement_endpoint_ns'] and decisions == result['decision_event_receipts']
                and len(decisions) <= 4 and len(result['rounds']) == seen_rounds <= 3,
                'cost endpoint or complete decision/search denominator differs')
            model_positions = [i for i, e in enumerate(events) if e['phase'] == 'model']
            for round_index, current in enumerate(result['rounds']):
                attempt = obj(current['attempt_receipt_sha256'])
                indexes = [i for i, e in enumerate(row['ledger']) if e['receipt_sha256'] in attempt['event_receipts']]
                require(indexes and indexes == list(range(indexes[0], indexes[-1]+1)), 'attempt events are not contiguous')
                boundary = next(i for i in range(model_positions[round_index]+1, len(events))
                    if events[i]['label'].startswith('prospective decision ')
                    or events[i]['label'] == 'close measurement interval')
                require(indexes == list(range(model_positions[round_index], boundary))
                    and current['round'] == attempt['round'] == round_index+1,
                    'attempt forecast omitted original failed work before its next decision')
                costs = ledger_totals(row['ledger'][indexes[0]:indexes[-1]+1])
                require(attempt['event_receipts'] == [e['receipt_sha256'] for e in row['ledger'][indexes[0]:indexes[-1]+1]]
                    and events[indexes[0]]['phase'] == 'model'
                    and attempt['start_offset_ns'] == events[indexes[0]]['start_offset_ns']
                    and attempt['end_offset_ns'] == events[indexes[-1]]['end_offset_ns']
                    and attempt['wall_ns'] == costs['observed_wall_ns'] == current['attempt_wall_ns']
                    and attempt['model_tokens'] == current['attempt_model_tokens']
                        == (costs['observed_model_tokens'] if costs['complete'] else None)
                    and attempt['action'] == current['action'] and attempt['feedback'] == current['feedback'],
                    'failed/search attempt cost was removed, rescaled or refunded')
                matching = [s for s in supports if s['round'] == current['round']]
                quality = bool(matching and matching[0]['quality_complete'])
                provider_receipt = events[indexes[0]]['output']
                settled = (provider_receipt is not None and costs['complete'] and
                    (provider_receipt['status'] == 'completed' or provider_receipt.get('recoverable_content_rejection') is True))
                # A known provider bill does not establish native settlement.
                require(current['settled'] == attempt['settled'] and (not current['settled'] or settled)
                    and current['quality_complete'] == attempt['quality_complete'] == quality,
                    'failed or unsettled attempt relabeled for forecasting')
                counters['failed_attempts'] += int(not quality)
            require(result['attempts'] == [_attempt_summary(r) for r in result['rounds']], 'forecast observations differ from original attempts')
            require(set(row['phase_inventory']) == PHASES, 'incomplete explicit phase inventory')
            for phase, declaration in row['phase_inventory'].items():
                original = obj(declaration['receipt_sha256'])
                expected = [r['receipt_sha256'] for r in row['ledger'] if r['phase'] == phase]
                require(original['task_id'] == row['task_id'] and original['arm'] == arm
                    and original['phase'] == phase and original['schema'] == 'hepta.hia.agent.prospective-phase.v1'
                    and original['driver_kind'] == 'codex_cli'
                    and original['event_receipts'] == expected and declaration['performed'] == bool(expected),
                    'phase inventory concealed performed work')
            totals = ledger_totals(row['ledger'])
            within = totals['complete'] and cursor <= reg['budget']['wall_ns'] \
                and totals['observed_model_tokens'] <= reg['budget']['model_tokens']
            require(result['within_original_budget'] == within, 'actual budget verdict differs')
            chronological_cells[(row['task_id'], arm)] = {
                'events': events,
                'freezes': any(not r['settled'] for r in result['rounds']) or
                    any(arm == 'ndu' and e['label'].startswith('prospective decision ') and e['status'] == 'failed'
                        for e in events) or any(e['label'] in {
                            'baseline independent complete-domain observation',
                            'independent candidate full-domain observation',
                            'actual selected artifact on all 256 oracle inputs'}
                            and ((e['output'] is not None and e['output'].get('termination_confirmed') is not True)
                                or (e['output'] is None and e['status'] == 'failed'
                                    and e['failure']['type'] != 'CampaignBudgetExceeded'))
                            for e in events)}
            completed = False
            if chosen is not None and result['failure'] is None and within:
                artifact = chosen['build']['native_artifact']
                completed = (result['adoption'] is not None and result['final_use'] is not None
                    and _native_result_correct(result['final_use'], {'workload': {'cases': hidden['cases']}}, artifact['sha256']))
                if completed:
                    adopts = [e for e in events if e['phase'] == 'adoption' and e['status'] == 'completed']
                    uses = [e for e in events if e['phase'] == 'future_use' and e['status'] == 'completed']
                    rollbacks = [e for e in events if e['phase'] == 'rollback' and e['status'] == 'completed']
                    require(len(adopts) == len(uses) == len(rollbacks) == 1
                        and adopts[0]['output'] == result['adoption'] and uses[0]['output'] == result['final_use'],
                        'successful cell lacks actual adoption/use/rollback')
                    adoption, rollback = result['adoption'], rollbacks[0]['output']
                    original = obj(adoption['adoption_receipt']['sha256'])
                    require(adoption['active_artifact'] == artifact
                        and original['evaluation_receipt'] == chosen['evaluation']['evaluation_receipt']
                        and original['retained_baseline'] == result['baseline_build']['native_artifact']
                        and original['verification_receipts'] == [chosen['proof']['verification_receipt'], chosen['encoding']['verification_receipt']]
                        and all(original[k] == adoption[k] for k in ('active_artifact', 'current', 'previous', 'target_slot')),
                        'adoption receipt bound to wrong candidate')
                    rollback_original = obj(rollback['rollback_receipt']['sha256'])
                    require(rollback['active_artifact'] == result['baseline_build']['native_artifact']
                        and rollback['previous'] == adoption['current']
                        and rollback['current']['generation'] == adoption['previous']['generation']
                        and all(rollback_original[k] == rollback[k] for k in ('active_artifact', 'current', 'previous', 'target_slot')),
                        'rollback failed to restore original retained baseline')
                    for event, tool in ((adopts[0], 'hia_adopt'), (rollbacks[0], 'hia_rollback')):
                        calls = [c for c in event['tool_records'] if c['tool'] == tool]
                        require(len(calls) == 1 and calls[0]['response']['status'] == 'completed'
                            and calls[0]['response']['result'] == event['output'], 'transition lacks actual tool response')
            require(result['quality_complete'] == row['correct'] == completed
                and row['status'] == ('completed' if completed else 'failed'), 'task completion verdict differs')
            counters['completed_quality_cells'] += int(completed)
            summary = {'task_id': row['task_id'], 'quality_complete': completed, 'attempts': result['attempts'],
                'adoption_and_rollback_wall_ns': sum(e['wall_ns'] for e in events if e['phase'] in {'adoption', 'rollback'}),
                'result_receipt_sha256': row['result_receipt_sha256']}
            if task['purpose'] == 'calibration':
                calibration.append(summary)
            summaries.append({'task_id': row['task_id'], 'purpose': task['purpose'], 'completed': completed,
                'wall_ns': cursor, 'model_tokens': totals['observed_model_tokens'] if totals['complete'] else None,
                'failed_attempt_wall_ns': totals['failed_attempt_wall_ns'], 'provider_searches': seen_rounds})
        by_arm[arm] = {'completed': sum(r['completed'] for r in summaries), 'planned': 6,
            'wall_ns': sum(r['wall_ns'] for r in summaries),
            'calibration_wall_ns': sum(r['wall_ns'] for r in summaries if r['purpose'] == 'calibration'),
            'heldout_wall_ns': sum(r['wall_ns'] for r in summaries if r['purpose'] == 'heldout'), 'rows': summaries}
    frozen = False
    for cell in expected_order:
        original = chronological_cells[(cell['task_id'], cell['arm'])]
        if frozen:
            require(all(e['label'] == 'close measurement interval' for e in original['events']),
                    'later execution concealed an earlier unsettled provider/native attempt')
        frozen = frozen or original['freezes']
    require(counters['provider_cli_sessions'] <= 72 and counters['native_planning_attempts'] <= 24,
            'provider/native count exceeds preregistration')
    measured = manifest['measurement']
    charged = sum(r['wall_ns'] for r in by_arm.values())
    require(measured['charged_cells_wall_ns'] == charged
        and measured['outer_wall_ns_to_manifest'] >= charged
        and measured['outer_unallocated_wall_ns'] == measured['outer_wall_ns_to_manifest']-charged
        and measured['nested_durations_added_again'] is False, 'campaign/arm cost reconciliation differs')
    eligible = all(r['completed'] == 6 for r in by_arm.values()) and counters['unknown_usage_events'] == 0
    best = min((by_arm[a]['wall_ns'], a) for a in ARMS if a != 'ndu')
    return {'schema': SCHEMA, 'original_byte_integrity': True, 'planned_cells': 24,
        'counters': counters, 'arm_quality_and_wall': by_arm, 'measurement': measured,
        'completed_comparison': {'eligible': eligible, 'best_control': best[1] if eligible else None,
            'ndu_saving_ns': best[0]-by_arm['ndu']['wall_ns'] if eligible else None,
            'scope': 'all six delivered cells per arm; outer/build/unknown monetary costs are separate, not full economics'},
        'counterfactuals_are_measured_control_cells': False,
        'information_scope': 'same permitted inputs and fit rule, own realized model/feedback histories; not identical realized candidate samples',
        'causal_ndu_incremental_value_established': False, 'monetary_cost': None,
        'provider_http_request_count': None, 'p2_acceptance': 'HOLD', 'economic_benefit_established': False,
        'scope': 'prospective execution and original receipt/accounting integrity on six synthetic tasks; no provider authentication or generalization'}


def run_control(registration_path, output, *, bridge):
    """Actual domain/native mechanisms with an explicitly authored proposal source.

    This never invokes a model and cannot be fed to the provider-campaign
    verifier. An actual parser refusal is followed by the private feasibility
    program. Its purpose is to test prospective dispatch, feedback, cleanup and
    original native observations, not to measure a learner or economic value.
    """
    started, sources = time.monotonic_ns(), source_identity()
    registration_path = Path(registration_path).absolute()
    registration_raw = _read_regular(registration_path)
    registered = _json(registration_raw)
    task = next(r for r in registered['tasks'] if r['purpose'] == 'calibration')
    evidence = Evidence(output)
    refs, documents = {}, {}
    for scope in ('public', 'hidden'):
        raw = _read_regular(registration_path.parent/task[scope]['path'])
        require(len(raw) == task[scope]['bytes'] and sha256(raw).hexdigest() == task[scope]['sha256'], 'control task drift')
        refs[scope+'_sha256'] = evidence.put(raw, binary=True)
        documents[scope] = _json(raw)
    public, hidden = documents['public'], documents['hidden']
    image, identity = _bridge_identity(bridge)
    evidence.put(image.data, binary=True)
    evidence.put(_read_regular(bridge['build_receipt']), binary=True)
    objective = {'schema': 'hepta.hia.agent.objective.v1', 'metric': 'artifact_bytes',
        'required_claims': ['core_admission', 'behavior_equivalence', 'encoding_check'],
        'allow_unchanged': False, 'min_improvement_ratio': 0.0}
    reg = {'budget': {'wall_ns': 180_000_000_000, 'model_tokens': 32768},
        'installation': installation_manifest(), 'tool_objective': objective, 'objective_sha256': evidence.put(objective)}

    class AuthoredFixture:
        blocked_reason = None
        def __init__(self): self.calls = 0
        def invoke(self, request, evidence, output, **budgets):
            self.calls += 1
            assembly = ('invalid authored control syntax' if self.calls == 1 else hidden['feasibility_assembly'])
            return {'status': 'completed', 'charged_model_tokens': 0, 'answer': {'assembly': assembly},
                'driver_kind': 'authored_no_model_control', 'model_invocations': 0, 'provider_usage': None,
                'original_budget': budgets, 'request_sha256': evidence.put(request)}

    results = {}
    with tempfile.TemporaryDirectory(prefix='prospective-controls-', dir=evidence.root) as state_parent:
        for arm in ('ordinary', 'ndu'):
            fixture = AuthoredFixture()
            row, summary = run_cell(evidence, public, hidden, refs, arm, reg, provider=fixture,
                bridge=bridge, state_parent=Path(state_parent), calibration=[], execution_kind='authored_no_model_control')
            detail = _json(_read_regular(evidence.root/'objects'/row['result_receipt_sha256']))
            results[arm] = {'row': row, 'summary': summary, 'fixture_proposal_calls': fixture.calls,
                'first_round_rejected': bool(detail['rounds'] and detail['rounds'][0]['feedback']['status'] == 'rejected'),
                'decisions': len(detail['decision_event_receipts']), 'native_original_observations': len(detail['native_original_observations']),
                'failure': detail['failure'], 'baseline_bytes': detail['baseline_bytes'],
                'selected_support_sha256': detail['selected_support_sha256']}
    require(sources == source_identity(), 'source changed during development control')
    passed = all(r['row']['correct'] and r['fixture_proposal_calls'] == 2
        and r['first_round_rejected'] and r['decisions'] == 3 for r in results.values())
    # Independently recheck admitted native stdin/stdout/identity rather than
    # reporting an expected call count as an actual NDU invocation.
    originals = {r['sha256']: _read_regular(evidence.root/'objects'/r['sha256']) for r in evidence.inventory.values()}
    def obj(key): return _json(originals[key])
    for arm, observed in results.items():
        detail = obj(observed['row']['result_receipt_sha256'])
        native = [obj(key) for key in detail['native_original_observations']]
        for key in detail['decision_event_receipts']:
            planned = obj(key)['output']
            if arm == 'ndu':
                _verify_native(planned['advice'], planned['state'], native, {'native_identity': identity}, originals, obj)
            else:
                require(planned['advice'] == select(planned['state'], arm), 'ordinary development decision differs')
        for key in detail['candidate_supports']:
            _verify_support(obj(key), detail, public, hidden, originals, obj)
    report = {'schema': SCHEMA, 'kind': 'authored_no_model_native_control', 'passed': passed,
        'source_identity': sources, 'source_identity_after': source_identity(),
        'task_registration_sha256': sha256(registration_raw).hexdigest(), 'native_identity': identity,
        'results': results, 'wall_ns': time.monotonic_ns()-started,
        'objects': sorted(evidence.inventory.values(), key=lambda r: r['sha256']),
        'model_calls': 0, 'provider_cli_sessions': 0, 'formal_mcp_calls': 0,
        'hidden_teacher_used_by_authored_fixture': True, 'real_agent_campaign': False,
        'p2_acceptance': 'HOLD', 'learner_success': False, 'economic_benefit_established': False}
    evidence.named('CONTROL.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare')
    for name in ('registration', 'output', 'codex', 'model', 'native-binary', 'native-build-receipt',
                 'feasibility', 'launcher-binding'):
        prep.add_argument('--'+name, required=True)
    prep.add_argument('--registered-warnings')
    execute = sub.add_parser('run')
    execute.add_argument('--plan', required=True)
    execute.add_argument('--output', required=True)
    check = sub.add_parser('verify')
    check.add_argument('--bundle', required=True)
    control = sub.add_parser('control')
    for name in ('registration', 'output', 'native-binary', 'native-build-receipt'):
        control.add_argument('--'+name, required=True)
    args = parser.parse_args(argv)
    if args.command == 'prepare':
        result = prepare(args.registration, args.output, binary=args.codex, model=args.model,
            bridge={'binary': args.native_binary, 'build_receipt': args.native_build_receipt},
            feasibility_path=args.feasibility, launcher_binding_path=args.launcher_binding,
            warnings=_json(_read_regular(args.registered_warnings)) if args.registered_warnings else [])
        print(json.dumps({'schema': SCHEMA, 'status': 'PREPARED_ONLY', 'model_calls': 0,
            'max_cli_sessions': result['max_provider_sessions'], 'p2_acceptance': 'HOLD'}))
    elif args.command == 'control':
        result = run_control(args.registration, args.output,
            bridge={'binary': args.native_binary, 'build_receipt': args.native_build_receipt})
        print(json.dumps({k: result[k] for k in ('schema', 'kind', 'passed', 'model_calls',
            'real_agent_campaign', 'p2_acceptance', 'economic_benefit_established')}, indent=2))
        return 0 if result['passed'] else 2
    else:
        result = run(args.plan, args.output) if args.command == 'run' else verify(args.bundle)
        print(json.dumps({k: result[k] for k in ('schema', 'counters', 'completed_comparison',
            'p2_acceptance', 'economic_benefit_established')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
