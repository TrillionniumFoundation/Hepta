"""Run an explicit HIA plan under strict cost accounting, in fresh temporary state."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_compiler_producer import compiler_producer_scope
from hepta.hia_compiler_leaf_producer import DELIVERY, EXECUTION
from tools.build_hia_scalar_leaf_native import build
from tools.hia_agent_native_qualification import Session, ToolClient, add_assembly_v2, exhaustive_u8_workload, json_bytes


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def run(session, planner, order):
    inputs = [add_assembly_v2(optimized=True, redundant_additions=i) for i in (1, 0)]
    plans = []
    for source in inputs:
        core = assemble_program(source.encode())
        context = dict(plan_schema=planner['PLAN_SCHEMA'], core_sha256=core.sha256, register_order=order)
        plans.append(planner['propose_leaf_plan'](core.as_dict(), context))
    c = session.client
    backend = session.read_json(session.manifest['profile_manifests']['backend'])
    require(backend['delivery_profile'] == DELIVERY and backend['execution_profile'] == EXECUTION,
            'explicit owner required')
    objective = dict(schema='hepta.hia.agent.objective.v1', metric='artifact_bytes',
                     required_claims=['core_admission','behavior_equivalence','lowering_refinement'],
                     allow_unchanged=True, min_improvement_ratio=0.0, require_net_benefit=True)
    session.freeze(exhaustive_u8_workload(), budget={'max_total_wall_ms':120000})
    baseline = session.import_program(inputs[0], format='hia-asm.v2')
    policy = session.artifact(dict(schema='hepta.hia.agent.cost-policy.v1',
        external_costs=dict(model_tokens=None,model_wall_ns=None,discovery_wall_ns=None),
        external_costs_complete=False, expected_invocations='3'))
    session.freeze(exhaustive_u8_workload(), baseline=baseline, objective=objective,
                   budget={'max_total_wall_ms':120000,'cost_policy':policy})
    candidate = session.import_program(inputs[1], format='hia-asm.v2')
    first = session.verify(baseline)
    second = session.verify(candidate, base=baseline, claims=['core_admission','behavior_equivalence'])
    require(all(r['status']=='proved' for r in first['checks']+second['checks']), 'Core checks')
    builds = []
    for program, proof, plan in zip((baseline,candidate),(first,second),plans,strict=True):
        built = session.emit(program, receipts=[proof['verification_receipt']],
                             codegen=dict(kind='explicit_scalar_leaf',plan_profile=session.profiles['plan'],
                                          plan=session.artifact(plan)))
        require(built['codegen_backend']=='hia-selfhost' and built['selfhost_delivery_profile']==DELIVERY,
                'backend choice')
        retained = session.read_json(built['build_receipt'])
        native = retained['native_build']
        require(retained['machine_plan']==plan and native['machine_plan_sha256']==digest(json_bytes(plan))
                and not native['producer_receipt']['claims']['python_emitter_used'], 'emitter evidence')
        builds.append(built)
    subject = dict(kind='native_artifact',backend_profile=session.backend,
                   native_artifact=builds[1]['native_artifact'],build_receipt=builds[1]['build_receipt'])
    refined = session.verify(candidate,subject=subject,claims=['lowering_refinement'])
    test, = refined['checks']
    require(test['status']=='proved' and test['checker']['method']=='independent_selfhost_scalar_leaf_validation',
            'lowering')
    receipts = [second['verification_receipt'], refined['verification_receipt']]
    evaluation = session.evaluate(*builds, receipts=receipts)
    require(evaluation['planned_workload_complete'] and evaluation['selfhost_execution_profile']==EXECUTION
            and evaluation['outcome'] in ('improved','unchanged'), 'workload')
    measured = session.read_json(evaluation['measurements'])
    costs = session.read_json(evaluation['full_cost_ledger'])
    require(all(v is None for v in costs['external_costs'].values()) and
            not costs['net_optimization_benefit_proved'] and not costs['full_search_cost_complete'] and
            int(costs['native_child_wall_ns'])>0, 'unknown cost accounting')
    for side in ('baseline','candidate'):
        r = measured['native_runs'][side]['normal']
        result = r['report']
        require(r['status']=='returned' and result['completed_cases']==256 and
                result['loaded_before']==result['loaded_after'] and result['abi_probe_calls']==1024
                and result['loaded_before']['exact_live_executable_bytes_observed'] and
                result['validation']['status']=='smt_validated' and len(r['execution_queries'])==5,
                'machine evidence')
        require(len(result['observations'])==256 and all(not x['mismatch'] and len(x['abi_probe_rax'])==4
                and all(int(v)==x['values'][0]<256 for v in x['abi_probe_rax']) for x in result['observations']),
                'ABI values')
    slot = 'private/strict'
    def observation():
        snap = c.result('hia_slot_status',session.arguments(context=False,target_slot=slot))
        require(not snap['present'] and snap['active_artifact'] is None and
                snap['current']==dict(generation='0',epoch='0'), 'unexpected adoption')
        return snap['current']
    before = observation()
    args = session.arguments(target_slot=slot,expected_current=before,candidate_artifact=builds[1]['native_artifact'],
                             evaluation_receipt=evaluation['evaluation_receipt'],verification_receipts=receipts)
    response = c.call('hia_adopt',args,expected_status='rejected')
    require(response['error']['code']=='E_HIA_COST_INCOMPLETE' and
            c.call('hia_adopt',args,expected_status='rejected')==response,'cost decision or replay')
    after = observation()
    return dict(order=order, plans=plans, artifacts=[v['native_artifact']['sha256'] for v in builds],
                metric=measured['metric'], bytes=[measured['baseline_value'],measured['candidate_value']],
                outcome=evaluation['outcome'], decision=response['error']['code'],
                external_costs=costs['external_costs'], status_before=before,status_after=after,
                replay_equal=True, planned_cases=measured['planned_cases'], probes_per_side=1024,
                client_calls=Counter(r['tool'] for r in c.records))


def main(cold, pin):
    path = Path(cold).resolve(strict=True)
    raw = path.read_bytes()
    data = json.loads(raw)
    head = subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
    require(digest(raw)==pin and data['status']=='COLD_SELFHOST_REPLAY_PASS' and
            not subprocess.check_output(['git','status','--porcelain']), 'cold source')
    nested = Path(data['nested_report']).read_bytes()
    require(digest(nested)==data['nested_report_sha256'],'cold report')
    final = json.loads(nested)['generations'][-1]
    compiler = Path(final['produced_image'])
    require(final['case']=='B3' and final['produced_sha256']==digest(compiler.read_bytes()), 'compiler')
    path_plan = HERE.parent/'hia_optimized_leaf/propose.py'
    planner = runpy.run_path(str(path_plan))
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        manifest = Path(build(work/'producer',compiler,path))
        with compiler_producer_scope(manifest,digest(manifest.read_bytes()),
                                     delivery_profile=DELIVERY,execution_profile=EXECUTION):
            for i,order in enumerate([['r8','r9','rdx'],['rdx','r9','r8']]):
                service = HIAAgentService(work/('state-'+str(i)))
                try:
                    rows.append(run(Session(ToolClient(service.call),prefix='strict'),planner,order))
                finally:
                    service.close()
    require(rows[0]['artifacts']!=rows[1]['artifacts'] and path.read_bytes()==raw and
            digest(compiler.read_bytes())==final['produced_sha256'], 'unobserved change')
    return dict(head=head,cold=pin,compiler=final['produced_sha256'],rows=rows,
                driver=digest(Path(__file__).read_bytes()),planner=digest(path_plan.read_bytes()),
                scope='Private in-process HIA service. No Rust transport or production release.')


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,indent=2))
