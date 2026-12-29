"""Check retained HIA worker, x86-64 borrow and ARM64 copy evidence."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check(test, topic):
    if not test:
        raise ValueError(topic)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def worker():
    path = ROOT/'experiments/hia_native_worker_build'
    def load(key):
        return read(HERE/('runtime-d458514-'+key+'.json'))
    history = load('worker-collection')
    replay = load('worker-collection-repeat')
    other = load('second-machine')
    negative = load('worker-refusals')
    suite = load('worker-tests')
    total = suite['aggregate']
    check(total['status']=='PASS' and suite['source']==negative['hepta']==replay['hepta']==
          'd458514b6da89bdd1bdbee4576d32af46f5fbaae' and
          all(digest(path/(k+'.json'))==total['reports'][k] for k in ('original','owned_lease')) and
          sum(v['original'] for v in total['test_groups'].values())==total['original_tests']==366 and
          sum(v['selected_replay'] for v in total['test_groups'].values())==total['selected_replays']==182 and
          [total[k] for k in ('cold_checks','identity_files','bounds','installed_selections',
                             'operator_refusals','sealed_commands')]==[11,25,191,12,9,119] and
          negative['cases']==total['rejections']==451 and negative['starts']==1949 and
          len(suite['first_held'])==4 and suite['collection_tests']==8 and
          not any(r['production_activated'] for r in (history,replay,negative,total,other)) and
          not total['whole_toolchain_native'], 'worker requalification')
    check(history['driver']=='7b8fc1e2779f243d3c85248c9d43149964fb4a33de7920974efb7ca92ef80748' and
          replay['driver']==digest(path/'worker_collection.py') and replay['collections_equal'] and
          all(history[k]==replay[k] for k in ('hepta','tree','identity','inputs','original_bundle',
              'counts','wheel','artifacts','receipts','transport_implementation')) and
          replay['identity']==other['identity'] and other['wheel_entries']==535 and
          other['rejected'] and other['repacked_equal'] and other['tools']==other['helpers']==12,
          'repacked cross-host wheel')
    for record in (history,replay):
        check(sum(record['counts'].values())==record['requests']==42 and len(record['counts'])==12
              and record['stale_adoption']=='E_HIA_GENERATION_STALE' and record['baseline_restored']
              and record['altered_inventory_refused'] and record['repacked_equal']
              and not record['selected_release_subject'] and not record['native_only']
              and not record['runtime_transport_exercised'], 'private worker request scope')
    remote = load('collection-cross-host')
    check(remote['collection']==replay['receipts']['attest']['sha256'] and
          remote['worker']==replay['identity'] and remote['installed_wheel_members']==other['wheel_entries']
          and remote['host_count']==remote['controller_sessions']==2 and
          remote['requests']==remote['owners']==remote['replays']==42 and remote['tools']==12
          and all(v is True for v in remote['checks'].values()) and len(remote['checks'])==5 and
          remote['baseline_restored'] and remote['status']=='PASSED' and remote['outcome']=='improved'
          and not remote['production_activated'] and not remote['release_subject_selected'],
          'Mac controller to installed private Linux worker')
    for receipts in (replay['receipts'],other['installation']):
        check(receipts['attest']['source_attested'] and all(v['bytes']==9072913 and v['files']==29 and
              v['sha256']=='a955dc817d5cdd09bff7b4091a9e30c380dd38b527f4847f1e40b8e2df761d33'
              for v in receipts.values()), 'collection receipts')


def shared():
    path=ROOT/'examples/hia_selfhost_capacity/shared'
    reg,run,ctrl,proof=[read(path/(k+'.json')) for k in ('regression','behavior','controls','proof')]
    check(reg['candidate_sha256']==run['compiler_sha256']==
          '985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6' and
          reg['baseline_sha256']==read(path.parent/'wide/observation.json')['outputs']['third'] and
          reg['previous_sha256']==digest(path.parent/'residual/audit.json') and
          run['previous_sha256']==digest(path.parent/'residual/execution.json') and
          all(digest(path/(k+'.py'))==v['driver_sha256'] for k,v in
              (('regress',reg),('behavior',run),('controls',ctrl),('prove',proof))) and
          not reg['default_changed'] and not reg['outputs_executed'] and
          reg['counts']==dict(assembly_identical=431,assembly_refused=25,json_identical=16,
              json_refused=15,outside_assembly_profile=14,direct_shared=11,MCP_ordinary=118,
              MCP_HBR1=6,historical_refusals=61,previous_plans_identical=53) and
          len(reg['changed'])==len(run['observations'])==11 and
          run['totals']==dict(bytes=48992,plan_bytes=49328,cases=894,traps=50,read_calls=14,entries=29),
          'shared read native emission and regressions')
    check(ctrl['core_sha256']==proof['core'] and ctrl['source_sha256']==proof['source_sha256'] and
          len(ctrl['controls'])==13 and ctrl['negative_exit']==2 and not proof['machine_translation_proved']
          and Counter(q['status'] for q in proof['queries'])=={'sat':3,'unsat':19},
          'shared read local proof')


def copy_range():
    path=ROOT/'experiments/hia_a64_copy'
    demo,trial,proof=[read(path/(k+'.json')) for k in ('observation','recheck','proof')]
    tool=demo['tools']
    check(demo['source']['sha256']==digest(path/'copy.hepta') and
          all(digest(path/k)==pin for k,pin in demo['sources'].items()) and
          {tool['stage'+str(i)] for i in range(4)}=={trial['assembler_sha256']} and
          trial['driver_sha256']==digest(path/'check_inventory.py') and
          trial['previous_views_sha256']==digest(path.parent/'hia_a64_assembler/numbered-mixed.json')
          and not demo['native_full_core_validation'] and not demo['deployable'] and
          not demo['device_execution'] and not trial['device_execution'] and not trial['products_executed']
          and len(demo['calls'])==60 and sum(row['status']==86 for row in demo['calls'])==18
          and trial['counts']==dict(direct=379,numbered=30,unsupported=47) and
          trial['explicit_selfhost_exec']==dict(direct=66,numbered=9,unsupported=10) and
          trial['assembly']==456 and trial['json_separate']==56 and len(trial['newly_admitted'])==16,
          'ARM64 copy extension')
    check(proof['source_sha256']==digest(path/'window.hepta') and proof['image_sha256']==tool['window']
          and proof['checker_sha256']==digest(path/'prove_copy.py') and proof['instructions']==39 and
          proof['status']=='PASS' and proof['satisfiable_domains']==len(set(proof['unsat_negations']))==13
          and proof['counterexample']['count']==0 and not proof['counterexample']['executed'],
          'copy instruction block proof')


def cold():
    old=read(HERE/'cold-269f06c.json')
    fresh=read(HERE/'cold-362d335.json')
    second=read(HERE/'cold-362d335-repeat.json')
    variable={'private_report_sha256','nested_report_sha256','wall_elapsed_ns'}
    check(fresh.keys()==second.keys() and {k for k in fresh if fresh[k]!=second[k]}==variable and
          0<second['wall_elapsed_ns']<=second['limit_seconds']*10**9, 'second clean replay')
    check(fresh['head']=='362d33576ff76a841305ba50166fe43e53e8f43a' and
          fresh['tree']=='c132cd677627d9bf7ea407bb1b650e7530e5b026' and
          0<fresh['wall_elapsed_ns']<=fresh['limit_seconds']*10**9 and
          all(old[k]==fresh[k] for k in ('status','outer_checks','inner_checks','seed_sha256',
                                          'source_inputs','limit_seconds','base','modified')),
          'fresh process loader and source membership')


def objects():
    from itertools import product
    path=ROOT/'experiments/hia_multi_leaf'
    compare=read(path/'proof.json')
    native=read(path/'native/observation.json')
    calls=read(ROOT/'examples/hia_assembler/agent_bridge/fold-observation.json')
    previous={r['plan']:r['fold'] for r in compare['rows']}
    check(native['producer']=='HIA' and native['source']==digest(path/'native/object.hepta')
          and native['checker']==digest(path/'native/check.py')
          and native['encoder']=='76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d'
          and len(set(native['diagnostics']))==20, 'object emitter identity and diagnostics')
    check(calls['native_sha256']==digest(path/'native/observation.json') and
          native['raw_reference']==compare['encoder'] and native['reference_objects']==248
          and native['solver_queries']==310 and len(native['rows'])==62
          and not native['executed_proposals'] and native['measured_unchanged']==len(previous)==5,
          'native object packaging counts')
    plans={'a'+''.join(x+y for x,y in zip(signs,'bcdef'[:n],strict=True))
           for n in range(1,6) for signs in product('+-',repeat=n)}
    check({r['plan'] for r in native['rows']}==plans, 'plan coverage')
    for r in native['rows']:
        check(set(r['variants'])=={'1','2','7','192'} and len(r['queries'])==5 and
              r['text_bytes']==8+3*((len(r['plan'])+1)//2), 'plan variants')
        if r['plan'] in previous:
            old=previous[r['plan']]
            check(old['subject']['object_sha256']==r['variants']['7'] and
                  old['subject']['core_sha256']==r['core'] and old['subject']['final_image_sha256']==r['elf']
                  and old['queries']==r['queries'], 'measured pairs remain identical')


def link():
    path=ROOT/'experiments/hia_multi_leaf/native'
    bridge=ROOT/'examples/hia_assembler/agent_bridge'
    trial=read(bridge/'link-observation.json')
    linked=read(path/'links.json')
    objects=read(path/'observation.json')
    check(linked['driver']==digest(path/'check_link.py') and linked['source']==digest(path/'link.hepta')
          and linked['reference_ld']==objects['linker'] and linked['compiler']==[objects['assembler'],objects['fused']]
          and linked['plans']==62 and linked['reference_calls']==124 and linked['queries']==620
          and linked['observed_calls']==2746288 and len(linked['malformed_inputs'])==42 and
          not linked['production_activated'] and not linked['whole_linker_correctness_proved'],
          'HIA linker scope and inputs')
    total=0
    for row,previous in zip(linked['rows'],objects['rows'],strict=True):
        n=(len(row['plan'])+1)//2
        count=2*(65536 if n==2 else 5**n)
        check(row['plan']==previous['plan'] and row['core']==previous['core'] and
              row['fold']['image']==previous['elf'] and row['fold']['object']==previous['variants']['7']
              and row['fold']['queries']==previous['queries'] and
              all(len(row[key]['queries'])==5 and row[key]['live']['calls']==count and
                  row[key]['live']['bytes']>0 and len(row[key]['live']['rx'])==64
                  for key in ('ordinary','fold')), 'final link subject and calls')
        total+=2*count
    check(total==linked['observed_calls'] and trial['linker']==linked['linker'] and
          trial['source']==linked['source'] and trial['proof']==digest(path/'links.json') and
          all(digest(bridge/k)==v for k,v in trial['scripts'].items()) and
          trial['path']=='' and trial['processes']==6 and trial['requests']==116 and
          len(trial['ordinary']['calls'])==18 and len(trial['folds'])==2 and
          all(r['requests']==20 for r in trial['folds']) and
          not trial['generated_user_code_called'] and not trial['default_linker_changed'],
          'HIA-linked MCP process evidence')


if __name__=='__main__':
    link()
    cold()
    objects()
    worker()
    shared()
    copy_range()
