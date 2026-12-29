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


def blocks():
    path=ROOT/'examples/hia_selfhost_capacity/blocks'
    trials,proof,cases=[read(path/(name+'.json')) for name in ('coverage','layout','execution')]
    check(trials['previous_sha256']==cases['previous_sha256']==read(path.parent/'shared/regression.json')['candidate_sha256']
          and trials['compiler_sha256']==cases['compiler_sha256']==
          'fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23'
          and all(v['driver_sha256']==digest(path/(stem+'.py')) for v,stem in
                  [(trials,'corpus'),(proof,'verify_layout'),(cases,'check')])
          and cases['cases_sha256']==digest(path/'cases.py') and
          trials['counts']==dict(MCP_HBR1=6,MCP_ordinary=118,assembly_identical=431,
              assembly_refused=22,direct_extra_blocks=3,json_identical=27,
              json_refused=15,outside_assembly_profile=14,preserved_refusals=74,previous_plans_identical=53)
          and len(trials['changed'])==3 and not trials['default_changed'] and not trials['outputs_executed'],
          'extra scalar block arguments')
    check(len(cases['outputs'])==len(cases['boundaries'])==18 and
          cases['extra_types']=={'bool':3,'u64':17} and not cases['aarch64_outputs_executed'] and
          not cases['release_default_changed'] and
          Counter(q['status'] for q in proof['queries'])=={'sat':1,'unsat':6}
          and proof['interval']==[65536,163840] and proof['unique_tail_words']==12288 and
          not proof['translation_proved'], 'scalar block boundary and layout')


def bulk():
    path=ROOT/'experiments/hia_a64_bulk_assembler'
    prior=path.parent/'hia_a64_copy'
    obs,all_inputs,explicit,proof=[read(path/(k+'.json')) for k in ('observation','recheck','checked','proof')]
    check(all(obs['tools']['stage'+str(i)]==all_inputs['assembler_sha256'] for i in range(4)) and
          obs['tools']['previous']==read(prior/'recheck.json')['assembler_sha256'] and
          all_inputs['previous_copy_sha256']==digest(prior/'recheck.json') and
          obs['source']['sha256']==digest(path/'bulk.hepta') and obs['trial_source']['sha256']==digest(path/'trial.hepta')
          and all(digest(path/k)==pin for k,pin in obs['sources'].items()) and
          obs['trials']==548 and obs['trial_statuses']=={'0':523,'86':25} and
          obs['malformed_refused']==16 and not obs['device_execution'] and
          not obs['full_native_core_verifier'] and not obs['default_abi_changed'],
          'bulk copy ARM64 evidence')
    check(all_inputs['driver_sha256']==digest(path/'bulk_inventory.py') and
          explicit['driver_sha256']==digest(path/'checked_inputs.py') and
          explicit['gate_sha256']==digest(path/'checked_bulk.py') and
          explicit['assembler_sha256']==all_inputs['assembler_sha256'] and len(explicit['rows'])==85 and
          all_inputs['counts']==dict(direct=393,numbered=33,unsupported=30) and
          all_inputs['explicit_selfhost_exec']==explicit['counts']==dict(direct=74,numbered=11) and
          not all_inputs['products_executed'] and not explicit['products_executed'] and
          not all_inputs['device_execution'] and not explicit['device_execution'], 'explicit ARM execution views')
    check(proof['checker_sha256']==digest(path/'prove_move.py') and
          proof['helper_sha256']==digest(prior/'prove_copy.py') and proof['source_sha256']==digest(path/'trial.hepta')
          and proof['image_sha256']==obs['tools']['trial'] and proof['status']=='PASS' and
          proof['instructions']==49 and proof['satisfiable_domains']==len(set(proof['unsat_negations']))==20
          and proof['counterexample']['expected']==[0,0,1] and proof['counterexample']['modeled']==[0,0,0]
          and not proof['counterexample']['executed'], 'overlap semantics and modeled control')


def named():
    path=ROOT/'experiments/hia_a64_named'
    prior=path.parent/'hia_a64_bulk_assembler'
    obs,inventory,usb,qemu=[read(path/(k+'.json')) for k in ('observation','inventory','replay-usb','replay-qemu')]
    version=inventory['assembler_sha256']
    check(all(obs['tools']['stage'+str(i)]==version for i in range(4)) and
          obs['prior_assembler']==read(prior/'recheck.json')['assembler_sha256'] and
          inventory['previous_sha256']==digest(prior/'recheck.json') and
          obs['source']['sha256']==digest(path/'named.hepta') and
          all(digest(path/k)==v for k,v in obs['sources'].items()) and
          not obs['native_core_verifier'] and not obs['default_abi_changed'] and
          obs['negative_controls']==13 and len(obs['calls'])==42 and
          inventory['counts']==dict(direct=426,unsupported=30) and
          inventory['explicit_selfhost_exec']==85 and len(set(inventory['newly_direct']))==33 and
          inventory['host_rewritten_inputs']==0 and not inventory['corpus_products_executed'] and
          not inventory['device_execution'], 'ARM64 named originals')
    check(digest(path/'replay-usb.json')=='f07901b8024961fb057ac2bc04322eef6adf929b142df063d1fef1c56e7ab316' and
          usb['device_execution'] and not qemu['device_execution'] and
          usb['generations_sha256']==[version]*3 and usb['calls']==qemu['calls'] and len(usb['calls'])==24 and
          usb['driver_sha256']==digest(path/'usb_named.py') and len(usb['sessions'])==7 and
          all(s['cleanup_confirmed'] and s['usb'] and s['api']==36 for s in usb['sessions']) and
          not usb['app_installed'], 'physical named Android trial')


def exports():
    base=ROOT/'examples/hia_selfhost_capacity'
    blocks=read(base/'blocks/coverage.json')
    v=base/'exports'
    w=base/'legacy'
    x,y=[read(v/k) for k in ('execution.json','coverage.json')]
    a,b,c=[read(w/k) for k in ('execution.json','coverage.json','versions.json')]
    for folder,run,corpus in ((v,x,y),(w,a,b)):
        check(run['head']==corpus['head']==blocks['head'] and
              digest(folder/'corpus.py')==corpus['driver_sha256'] and
              digest(folder/'check.py')==run['driver_sha256'] and
              run['compiler_sha256']==corpus['compiler_sha256'] and
              run['previous_sha256']==corpus['previous_sha256'] and
              not corpus['default_changed'] and not run['default_changed'] and
              not corpus['outputs_executed'],'capacity compiler identities')
        count=corpus['counts']
        check(count['json_identical']==27 and count['json_refused']==15 and
              count['outside_assembly_profile']==14 and count['assembly_identical']==434 and
              count['preserved_refusals']==74 and count['MCP_ordinary']==118 and
              count['MCP_HBR1']==6 and count['previous_plans_identical']==53,'capacity common inputs')
    check(x['counts']==dict(assembly_explicit=5,json_explicit=5,calls=952,additional_calls=1664,traps=30)
          and x['compiler']['functions']==161 and len(x['refusals'])==16 and
          y['counts']['assembly_refused']==22 and y['previous_sha256']==blocks['compiler_sha256'] and
          y['compiler_sha256']==b['previous_sha256'] and
          y['records_sha256']==b['previous_records_sha256'],'explicit exports')
    check(b['counts']['assembly_refused']==18 and b['counts']['assembly_v6_direct']==len(b['changed'])==4
          and a['counts']==dict(assembly_direct=4,calls=32977,chain_downversion_refusal=1,
                                json_selected=8,previous_explicit=10,traps=1)
          and a['matrix']['counts']['accepted']==29 and a['matrix']['counts']['refused']==19 and
          c['driver_sha256']==digest(w/'verify_versions.py') and c['functions']==164 and
          Counter(row['status'] for row in c['queries'])=={'sat':2,'unsat':5},'old version admission')


def collection():
    def load(key):
        return read(HERE/('runtime-d458514-'+key+'.json'))
    wheel,installed,old,holds=map(load,('wheel-reproduction','collection-install',
                                        'worker-collection-repeat','mcp-complete-holds'))
    check(wheel['hepta']==installed['hepta']==old['hepta']==holds['hepta'] and
          wheel['original']==wheel['reproduced']==wheel['first_durable'] and
          wheel['original']['sha256']==old['wheel'] and wheel['identical_timestamps']==535 and
          wheel['source_drift_refused'] and wheel['installed_original_entry_passed'] and
          wheel['durable_timeout_after_packaging_seconds']==60 and not wheel['production_activated'],
          'old wheel reconstruction')
    check(installed['identity']==old['identity'] and installed['receipts']==old['receipts'] and
          installed['entries']==535 and installed['business_requests']==0 and
          installed['repacked_equal'] and installed['occupied_target_refused'] and
          installed['altered_inventory_refused'] and installed['changed_packer_refused'] and
          not installed['production_activated'] and
          installed['observers']['hia_collection_install.py']['sha256']==
          '844be76ccd3f49154bb8b8e3137f767bf4b949034394a0b34d5e64a813151942','private installer')
    check(holds['shared_memory']['status']=='EDQUOT','retained storage hold')
    for kind,ok,fail,late in [('original',30,32,28),('second',12,50,48)]:
        item=holds[kind]
        check(item['successes']==ok and item['failures']==sum(item['states'].values())==fail and
              item['states']['QUALIFICATION_TIMEOUT']==late and item['services_executed']==0,
              'complete MCP hold')


def arm_binding():
    d=ROOT/'experiments/hia_a64_binding'
    q=read(d/'observation.json')
    r=read(d/'inventory.json')
    check(q['source']['sha256']==digest(d/'binding.hepta') and
          all(digest(d/k)==v for k,v in q['sources'].items()) and
          all(q['tools']['stage'+str(i)]==r['assembler_sha256'] for i in range(4)) and
          len(q['calls'])==44 and q['negative_controls']==12 and q['edited_offsets']==[8464] and
          sum(len(a['values']) for a in q['records'])==65 and not q['device_execution'] and
          not q['default_abi_changed'] and not q['full_core_verified_on_device'],'internal binding trial')
    check(not r['corpus_products_executed'] and not r['device_execution'] and
          r['counts']==dict(direct=432,unsupported=24) and r['explicit_selfhost_exec']==85 and
          r['named_sha256']==digest(d.parent/'hia_a64_named/inventory.json') and
          r['driver_sha256']==digest(d/'binding_inventory.py') and
          r['host_rewritten_inputs']==0 and len(r['newly_direct'])==6,'six raw inputs')


def split():
    h=read(HERE/'runtime-d458514-mcp-complete-holds.json')
    t=read(HERE/'runtime-d458514-modular-mcp.json')
    r=t['scheduler_reproduction']
    check(t['hepta']==h['hepta'] and t['joined_from']==h['original']['build'] and
          t['original_builder']['sha256']==h['original']['driver'] and t['materials']==62 and t['roles']==64 and
          t['services_executed']==0 and t['status']=='CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED'
          and t['program']['sha256']==r['observers']['split-builder.py'] and r['exact_builder'] and
          r['generator']==digest(ROOT/'experiments/hia_mcp_split_build/prepare.py') and
          {k:v['native_calls'] for k,v in t['products'].items()}==dict(audit=27,bridge=4,service=4),
          'separate split build')


def current_replay():
    cold=read(HERE/'cold-a1cba58.json')
    base=read(HERE/'cold-362d335.json')
    snap=read(HERE/'inventory-a1cba58.json')
    check(snap['head']==cold['head']=='a1cba585fe93d51a3e2c8131bbfc5f362cd1b52b' and
          cold['tree']==snap['tree'] and not snap['author_mismatches'] and not snap['support_mismatches'] and
          snap['tracked_paths']==6822 and snap['hia_paths']==528 and snap['tracked_bytes']==217675643 and
          0<cold['wall_elapsed_ns']<cold['limit_seconds']*10**9 and
          {k for k in base if base[k]!=cold[k]}=={'head','tree','nested_report_sha256',
                                                   'private_report_sha256','wall_elapsed_ns'},'replay after store change')
    usage=read(HERE/'runtime-d458514-discovery-timing.json')
    check(usage['temporary_complete_sync_count_before']==145 and usage['temporary_complete_sync_count_after']==57
          and usage['candidate']['persistent']['test']['status']=='passed' and not usage['production_activated'] and
          all(digest(ROOT/'hepta'/k)==v['sha256'] for k,v in usage['candidate']['changed'].items()),
          'discovery prototype only')
    replay=read(HERE/'runtime-d458514-hiarel01.json')
    build=read(HERE/'runtime-d458514-modular-mcp.json')
    check(replay['build']==build['build'] and replay['package']==build['package'] and
          replay['service']['sha256']==build['products']['service']['sha256'] and
          not replay['default_changed'] and not replay['worker_exercised'] and
          replay['original']['packages']==replay['current']['packages'] and
          replay['current']['configuration_source']==build['hepta'],'package binding')
    for trial in [replay['original'],replay['current']]:
        check(trial['transition']=='A_B_A' and trial['successful']==12 and trial['service_starts']==21 and
              trial['configuration_refusals']==9 and trial['connections']==0 and trial['role_count']==8 and
              trial['frame_controls']['positive']==97 and trial['frame_controls']['refused']==51 and
              trial['slice_roundtrips']==[30]*3,'private transitions')


def workload():
    d=ROOT/'experiments/hia_agent_costs'
    api=ROOT/'examples/hia_assembler/agent_bridge'
    forecast=read(d/'forecast.json')
    raw=read(d/'boundaries.json')
    replay=read(d/'portfolio.json')
    report=read(d/'mix-summary.json')
    check(digest(d/'forecast.json')==report_forecast(d) and
          forecast['processes']==4 and forecast['requests']==88 and len(forecast['forecasts'])==12 and
          all(digest(api/name)==v for name,v in forecast['scripts'].items()) and
          raw['source']==digest(d/'score.hepta') and raw['tool']==forecast['calibration']['scores_image'] and
          raw['driver']==digest(d/'check_score.py') and raw['accepted']==131 and raw['rows']==4192 and
          raw['refused']==32,'cost table identities')
    check(report['driver']==digest(d/'mix.py') and report['checker']==digest(d/'compare_mix.py') and
          report['raw']==[digest(d/('mix'+k+'.json')) for k in '12'] and
          report['context']==digest(d/'context.json') and report['times']==864 and
          report['timed_calls']==36238786560 and not report['adopted'] and
          [report['all_vs_'+k]['wins'] for k in ('ordinary','rust','cpp')]==[144,66,71] and
          report['workloads']['independent']['guard']['paired_observations']['faster']==23,
          'whole mix evidence')
    check(replay['client']==digest(api/'portfolio.py') and replay['processes']==4 and replay['requests']==96 and
          len(replay['records'])==2 and replay['records'][0]['results']==replay['records'][1]['results'],
          'proposal review')
    for r in replay['records']:
        check(r['observations']==digest(d/'mix-summary.json') and r['requests']==24 and
              not any(r[k] for k in ('service_changed','adoption_authorized','generated_code_executed',
                                     'performance_improvement_proved')) and
              {a['key']:a['assessment']['mask'] for a in r['results'] if a['objects']}==
              {'all':31,'focused':17,'mixed':28},'portfolio decisions')


def report_forecast(d):
    trial=read(d/'held-1-reprice.json')
    check(trial['driver']==digest(d/'reprice.py') and trial['hardware_run']==digest(d/'held-1.json')
          and trial['negative_after_repricing']==2 and trial['choice_unchanged']==6 and trial['scored']==10,
          'prospective timing')
    return trial['forecast']


def current_package():
    author,timing,pack=[read(HERE/('runtime-a1cba58-'+k+'.json')) for k in
                        ('mcp-authors','discovery-timing','private-package')]
    check(author['hepta']==pack['hepta']==timing['hepta']==read(HERE/'cold-a1cba58.json')['head'] and
          author['report']==pack['author_replay'] and author['all_62_assembly_sources_identical'] and
          author['public_tool_count']==12 and author['canonical_role_count']==64 and
          author['source_members']==220 and not author['public_route_qualified'] and
          author['changed_author_inputs']==['hepta/hia_agent_store.py'],'author recheck')
    check(pack['common_wheel_files']==530 and pack['relative_non_wheel_matches']==28 and
          pack['collection']['bytes']==9080550 and pack['no_service'] and pack['no_worker'] and
          pack['rejected_mutated_inventory'] and timing['local_regression']['passed']==102 and
          timing['persistent']['wheel']==timing['temporary']['wheel'] and
          all(timing[k]['test']['status']=='passed' for k in ('temporary','persistent')) and
          timing['persistent']['calls']['fdatasync']['count']==13 and
          timing['persistent']['calls']['fsync']['count']==44,'current install only')


def normalize():
    d=ROOT/'examples/hia_selfhost_capacity/normalize'
    a,b,c,l=[read(d/(k+'.json')) for k in ('execution','coverage','boundaries','layout')]
    check(a['compiler_sha256']==b['compiler_sha256']==c['compiler_sha256'] and
          a['previous_sha256']==read(d.parent/'legacy/execution.json')['compiler_sha256'] and
          a['plans_sha256']==digest(d/'plans.json') and a['host_reverification'] and not a['default_changed'] and
          all(t['driver_sha256']==digest(d/k) for t,k in ((a,'check.py'),(b,'corpus.py'),
              (c,'boundaries.py'),(l,'verify_layout.py'))),'normalized legacy programs')
    check(a['counts']['calls']==227 and a['counts']['traps']==1 and a['counts']['entrypoints']==21 and
          a['counts']['upgrade-v6']==9 and a['counts']['elaborated-core']==5 and
          b['counts']['assembly_identical']==438 and b['counts']['previous_explicit']==18 and
          c['counts']['accepted']==16 and c['counts']['refused']==21 and
          Counter(v['status'] for v in l['queries'])=={'sat':2,'unsat':10} and
          not l['translation_proved'],'normalization scope')


def arm_objects():
    p=ROOT/'experiments/hia_a64_export'
    obs,inv=[read(p/(k+'.json')) for k in ('observation','inventory')]
    check(all(obs['tools']['stage'+str(i)]==inv['assembler_sha256'] for i in range(4))
          and obs['source']['sha256']==digest(p/'export.hepta') and
          all(digest(p/k)==v for k,v in obs['sources'].items()) and
          obs['negative_controls']==23 and len(obs['calls'])==55 and obs['enumerated_inputs']==66560 and
          not obs['device_execution'] and not obs['external_assembler_for_hia_objects'] and
          not obs['full_compiler_proved'] and inv['raw_statuses']=={'0':437,'2':19} and
          inv['host_rewritten_inputs']==0 and len(inv['new_objects'])==5,'AArch64 object path')
    e=read(HERE/'extend-292fb2b.json')
    s=read(HERE/'inventory-292fb2b.json')
    check(s['head']==e['head'] and s['tree']==e['tree'] and s['hia_paths']==e['tracked']==530 and
          s['tracked_paths']==6841 and e['driver']==digest(HERE/'extend.py') and
          not s['support_mismatches'] and not s['author_mismatches'] and
          e['historical_arm64']==digest(p.parent/'hia_a64_binding/inventory.json') and
          e['historical_x86_rows']==read(ROOT/'examples/hia_selfhost_capacity/legacy/coverage.json')['records_sha256']
          and e['reused']==512 and e['assembly']==474 and e['x86_direct']==456 and e['arm64_direct']==447 and
          not e['executed_products'] and len(e['added'])==18 and
          all(digest(ROOT/r['path'])==r['source']['sha256'] for r in e['added']),'tracked delta')


def boolean():
    folder=ROOT/'experiments/hia_a64_bool'
    receipt=read(folder/'observation.json')
    previous=read(folder.parent/'hia_a64_export/inventory.json')
    cost=folder.parent/'hia_agent_costs'
    forecasts=read(cost/'forecast.json')['forecasts']
    check(receipt['previous']==previous['assembler_sha256'] and len(receipt['stages'])==4 and
          len(set(receipt['stages']))==1 and receipt['calls']==418 and receipt['threshold_calls']==256 and
          receipt['driver']==digest(folder/'qualify_bool.py') and receipt['author']==digest(folder/'author_bool.py')
          and receipt['source']['sha256']==digest(folder/'bool.hepta') and
          not receipt['real_phone'] and not receipt['selected'] and not receipt['x86_64_code_executed'],
          'ARM64 boolean self build')
    check(receipt['scores']=={k:v['score'] for k,v in forecasts.items() if v['score']} and
          receipt['forecast']==digest(cost/'forecast.json') and receipt['x86_64_objects']==receipt['x86_64_images']==62
          and receipt['links']==digest(folder.parent/'hia_multi_leaf/native/links.json') and
          all(item['source']==digest(cost/'score.hepta' if k=='score' else
              folder.parent/'hia_multi_leaf/native'/(k+'.hepta')) for k,item in receipt['tools'].items()),
          'ARM64 hosted x86 emitters')


def private_pair():
    d=ROOT/'experiments/hia_a64_pair'
    task=read(d/'observation.json')
    slices=read(d/'slices.json')
    corpus=read(d/'corpus.json')
    check(task['source_author']==digest(d/'pair_source.py') and task['driver']==digest(d/'qualify_pair.py') and
          task['source']==digest(d/'pair.hepta') and task['proof']==slices and
          task['seed']==read(d.parent/'hia_a64_bool/observation.json')['stages'][3] and
          task['paired_executions']==42 and task['bounds_traps']==1 and task['refusal_cases']==12 and
          task['calls']==113 and task['stages']==4 and not task['whole_toolchain_on_arm'] and
          not task['actual_device'] and slices['driver']==digest(d/'prove_slices.py') and
          Counter(q['status'] for q in slices['queries'])=={'sat':2,'unsat':3} and
          not slices['executed_mutation'] and not slices['full_translation'],'pair and bool return slices')
    check(corpus['head']=='cfbcea61d2344a321d2c922e2b616e7eacb065ac' and
          corpus['driver']==digest(d/'replay_both.py') and corpus['input_count_by_command']==477 and
          corpus['arm64']==task['compiler'] and corpus['emulator']==task['emulator'] and
          corpus['x86_output']==459 and corpus['arm64_modes']==dict(executable=452,object=5,refused=20) and
          corpus['both']==454 and corpus['explicit']==106 and corpus['explicit_both']==105 and
          set(corpus['previous_refused'])-set(corpus['arm64_refused'])==set(corpus['changed']) and
          not corpus['corpus_outputs_executed'] and not corpus['all_abis_verified'],'assembly products per target')
    values={file:pin for pin,file in (line.split() for line in (d/'generators.sha256').read_text().splitlines())}
    names=['fused','wide','shared','blocks','exports','legacy']
    check(len(values)==30 and len({values[k+'.gen'] for k in names})==6 and
          values['fused.x86']==task['rebuilt_on_x86'] and values['fused.hepta']==task['fused_source'] and
          all(values[k+'.x86']==values[k+'.second'] and values[k+'.B3']==
              'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' for k in names) and
          all(values[k+'.x86'] in (d/'replay_generators.sh').read_text() and
              values[k+'.hepta'] in (d/'replay_generators.sh').read_text() for k in names),'host split rebuild')
    local=d.parent/'hia_a64_local_object'
    x=read(local/'observation.json')
    records=list(x['records'].values())
    check(all(digest(local/k)==v for k,v in x['sources'].items()) and x['source']['sha256']==digest(local/'local.hepta')
          and x['inventory_sha256']==digest(d.parent/'hia_a64_export/inventory.json') and
          sum(r['cases'] for r in records+[x['arithmetic']])==854 and
          sum(r['traps'] for r in records+[x['arithmetic']])==36 and sum(len(r['symbols']) for r in records)==35 and
          len(records)==x['accepted']==14 and len(x['refusals'])==5 and not x['public_abi_qualified'] and
          x['local_hidden_functions_only'] and not x['device_execution'],'hidden ARM64 object qualification')


def cross_kit():
    d=HERE/'cross-kit'
    p={file:pin for pin,file in (line.split() for line in (d/'SHA256SUMS').read_text().splitlines())}
    home=HERE.parent
    check(p['README.md']==digest(d/'README.md') and p['replay.sh']==digest(d/'replay.sh') and
          p['named.hepta']==digest(home/'hia_a64_named/named.hepta') and
          p['bool.hepta']==digest(home/'hia_a64_bool/bool.hepta') and
          p['hia-arm64']==read(home/'hia_a64_named/replay-usb.json')['generations_sha256'][2] and
          p['hia-linux-x86_64']==read(ROOT/'examples/hia_selfhost_capacity/normalize/execution.json')['compiler_sha256']
          and p['score.hepta']==digest(home/'hia_agent_costs/score.hepta') and
          all(p[k+'.hepta']==digest(home/'hia_multi_leaf/native'/(k+'.hepta')) for k in ['object','link']),
          'offline cross-kit identities')
    logs=[read(HERE/('runtime-a1cba58-'+k+'.json')) for k in ('private-package','second-machine','business')]
    package,other,worker=logs
    check(other['identity']==package['installed_identity']==worker['identity'] and
          package['receipts']==other['receipts'] and worker['collection']==package['collection'] and
          other['altered_inventory_refused'] and other['repacked_equal'] and other['entries']==535 and
          worker['requests']==sum(worker['counts'].values())==42 and len(worker['counts'])==12 and
          worker['baseline_restored'] and worker['stale_adoption']=='E_HIA_GENERATION_STALE' and
          worker['outcome']=='improved' and not worker['production_activated'],'private business trial')


def borrowed():
    folder=ROOT/'examples/hia_selfhost_capacity/borrowed'
    execution,coverage,controls,proof=[read(folder/(k+'.json')) for k in ('execution','coverage','boundaries','proof')]
    routes=dict(assembly_HBR1=3,assembly_borrowed=10,assembly_default=438,assembly_exports=5,
                json_borrowed=2,json_default=27,json_exports=13,**{'json_elaborated-core':5,'json_upgrade-v6':9})
    check(coverage['primary_routes']==routes and sum(routes.values())==512 and not coverage['outputs_executed'] and
          not coverage['default_changed'] and coverage['counts']['preserved_refusals']==74 and
          execution['previous_sha256']==read(folder.parent/'normalize/execution.json')['compiler_sha256'] and
          execution['compiler_sha256']==coverage['compiler_sha256']==controls['compiler_sha256'] and
          execution['counts']==dict(adapted_bytes=104912,assembly_modules=10,calls=1070,direct_bytes=99568,
                                    json_modules=2,objects=17,traps=6) and not execution['timing_measured'] and
          controls['counts']==dict(accepted=22,calls=1166,expected_traps=120,flag_cases=1024,rejected=59) and
          all(x['driver_sha256']==digest(folder/k) for x,k in [(execution,'check.py'),(coverage,'corpus.py'),
               (controls,'boundaries.py'),(proof,'verify_bridge.py')]) and
          Counter(q['status'] for q in proof['queries'])=={'sat':6,'unsat':8} and
          not proof['translation_proved'],'typed borrowed requests and exact disjoint routes')


def primitive():
    folder=ROOT/'examples/hia_selfhost_capacity/primitive'
    r=read(folder/'evidence.json')
    check(r['driver_sha256']==digest(folder/'check.py') and r['plans_sha256']==digest(folder/'plans.list') and
          r['compiler_sha256']==read(folder.parent/'borrowed/coverage.json')['compiler_sha256'] and
          r['counts']==dict(ordinary=27,explicit_borrowed=2,explicit_scalar=13,
                **{'refused_elaborated-core':5,'refused_upgrade-v6':9}) and
          sum(r['schemas'].values())==42 and len(r['controls'])==9 and not r['products_executed'] and
          not r['default_changed'],'primitive native route')


def collection_replay():
    def load(key):
        return read(HERE/('runtime-'+key+'.json'))
    live=load('a1cba58-collection-cross-host')
    first=load('a1cba58-business')
    modes=load('a1cba58-wheel-modes')
    check(live['collection']==first['collection']['sha256'] and
          live['wheel']==first['wheel']['sha256']==modes['approved_host_archive'] and
          live['hepta']==first['hepta']==modes['hepta'] and live['host_count']==live['controller_sessions']==2 and
          len(live['checks'])==5 and all(live['checks'].values()) and live['status']=='PASSED' and
          live['owners']==live['requests']==live['replays']==42 and live['tools']==12 and
          live['outcome']==first['outcome']=='improved' and live['stale_template_refused'] and
          live['baseline_restored'] and live['current']==dict(epoch='2',generation='0') and
          not live['production_activated'] and not live['release_subject_selected'] and
          modes['identical_uncompressed_entries']==live['installed_wheel_members']==535 and
          len({m['wheel'] for m in modes['runs']}|{live['wheel']})==3,'macOS Linux collection')
    readmit=load('d458514-mcp-readmission')
    archive=load('d458514-split-retention')
    visits=readmit['admission_summary']['observations']
    check(readmit['hepta']==archive['hepta'] and readmit['readmission']==archive['verified_readmission'] and
          readmit['discovery']==archive['discovery'] and archive['file_count']==8562 and archive['verified_contents'] and
          readmit['retained_owners']==30 and readmit['newly_compiled']==32 and readmit['all_sources_equal'] and
          readmit['all_elf_products_equal'] and readmit['readbacks_equal'] and
          [readmit[k+'_calls'] for k in ('consumer','bridge','package')]==[620,1550,35] and
          [r['returncode'] for r in visits]==[65,65,65,0,0,0,0] and all(r['connects']==0 for r in visits) and
          not readmit['production_activated'] and not readmit['remote_worker_contacted'],'split readmission')


def historical():
    folder=ROOT/'examples/hia_selfhost_capacity/historical'
    r,p=[read(folder/(k+'.json')) for k in ('evidence','proof')]
    check(r['driver_sha256']==digest(folder/'audit.py') and r['plans_sha256']==digest(folder/'plans.list') and
          r['compiler_sha256']==read(folder.parent/'primitive/evidence.json')['compiler_sha256'] and
          r['counts']==dict(calls=198,entrypoints=15,files=9,refused_composite=5,refused_primitive=42,traps=1)
          and not r['default_changed'] and r['controls']['counts']['permitted_by_version']==164 and
          r['controls']['counts']['refused_by_version']==52 and len(r['rows'])==9 and
          p['driver_sha256']==digest(folder/'verify_versions.py') and p['catalog_size']==54 and
          Counter(x['status'] for x in p['queries'])=={'sat':1,'unsat':6},'historical schema and version rules')


def unit():
    d=HERE.parent/'hia_a64_unit'
    obs=read(d/'observation.json')
    check(obs['source']['sha256']==digest(d/'unit.hepta') and
          all(digest(d/k)==v for k,v in obs['sources'].items()) and
          len(obs['calls'])==79 and obs['negative_controls']==10 and obs['status']=='PASS' and
          obs['dedicated_trial_cases']==1809 and obs['original_source_rewrites']==0 and
          len({obs['tools']['stage'+str(i)] for i in range(4)})==1 and
          Counter(k['kind'] for k in obs['cases'])==dict(local=15,scalar=5,signed=4,exec=4) and
          all(digest(ROOT/r['path'])==r['input']['sha256'] for r in obs['cases']) and
          not any(obs[k] for k in ('device_execution','public_cli_changed','full_backend_proved')),
          'unified executable, private and public ARM encodings')


def paired_emission():
    d=HERE.parent/'hia_a64_driver'
    r,b,t,e=[read(d/(k+'.json')) for k in ('corpus','observation','explicit','execution')]
    check(r['head']==t['head']==e['head'] and r['tracked']==6931 and r['hia']==536 and r['json_separate']==56 and
          r['assembly']==r['both']==480 and not r['missing'] and r['both_raw']==462 and
          r['arm']==dict(local=14,raw=466) and r['x86']==dict(HBR1=3,borrowed=10,export=5,raw=462) and
          r['arm_formats']==dict(executable=457,object=23) and
          r['x86_formats']==dict(executable=109,flat=347,object=32) and
          r['explicit_both']==r['explicit']==t['sources']==e['programs']==109 and
          r['tools']['arm']==b['native']==t['arm'] and r['tools']['x86']==b['compiler']==t['x86'] and
          r['driver']==digest(d/'replay.py') and b['checker']==digest(d/'qualify.py') and
          t['builder']==digest(d/'prepare_exec.py') and e['checker']==digest(d/'execute.py') and
          e['images']==digest(d/'explicit.json') and b['source']==digest(d/'driver.hepta') and
          b['calls']==87 and b['negative']==12 and b['generations']==4 and
          b['original_trial']==digest(d.parent/'hia_a64_unit/observation.json') and
          len(t['rows'])==109 and all(digest(ROOT/o['path'])==o['sha256'] for o in t['rows']) and
          len((d/'generators.sha256').read_text().splitlines())==40 and
          e['status_pairs']=={'-4-86':10,'0-0':72,'2-2':373,'3-2':8} and e['pairs']==463 and
          len(e['remaining'])==61 and e['programs_with_equal_nonempty_success']==48 and
          e['equal_nonempty_success_pairs']==68 and not r['all_abis_verified'] and not e['physical_device'],
          'cross host assembly and actual executions')
    s=d.parent/'hia_a64_status'
    a,p=[read(s/(k+'.json')) for k in ('confirm','proof')]
    check(a['checker']==digest(s/'confirm.py') and p['driver']==digest(s/'prove.py') and
          a['compiler']==p['current'] and a['header']==p['header'] and
          a['source']==digest(s/'status.hepta') and a['prior_trace']==e['trace'] and
          a['unchanged_bodies']==109 and a['changes']==8 and a['pairs']==463 and
          a['status_pairs']=={'-4-86':10,'0-0':72,'2-2':373,'3-3':8} and
          p['full_u32'] and p['return_zero_extension_assumed'] and not p['syscalls_proved'] and
          Counter(o['status'] for o in p['queries'])=={'sat':5,'unsat':6},'u32 transfer')


def cold_review():
    d=HERE.parent/'hia_agent_costs'
    obs,res=[read(d/(k+'.json')) for k in ('cold-review','review-summary')]
    check(obs['timer']==digest(d/'cold_review.py') and res['cold']==digest(d/'cold-review.json') and
          res['checker']==digest(d/'price_review.py') and obs['portfolio']==digest(d/'portfolio.json') and
          res['launches']==18 and res['requests']==66 and not res['adopted'] and
          not res['marginal_cost_identified'] and not obs['generated_code_executed'] and
          [res['rows'][k]['repeats_at_medians'] for k in ('focused','all','mixed')]==[23,53,186] and
          all(v['best_observed_pairing_ns']<0 for v in res['rows'].values() if v['mask']),
          'split cost projection')


def arm_worker_current():
    first=HERE/'runtime-a1cba58-arm64-local.json'
    r=read(HERE/'runtime-a1cba58-arm64-clean.json')
    b=read(HERE/'runtime-a1cba58-ordinary-boundary.json')
    check(r['earlier_segmented_evidence']==digest(first) and
          r['hepta']['commit']==b['hepta']==read(HERE/'cold-a1cba58.json')['head'] and
          r['direct_worker'] and r['backend_pins_distinct'] and r['comparison']['all_22_objects_match'] and
          r['comparison']['all_11_android_objects_match'] and
          all(o['calls']==171 and len(o['objects'])==11 for o in r['targets']) and
          len(r['targets'])==2 and r['proofs']['queries']==110 and r['proofs']['all_expected_results'] and
          not any(r[k] for k in ('mcp_export','runtime_ssh','selected_release','target_executed')) and
          len(b['required_absent'])==5 and not b['release_subject_selected'],'direct worker ARM64')


def composite():
    d=ROOT/'examples/hia_selfhost_capacity/composite'
    r=read(d/'evidence.json')
    check(r['compiler_sha256']==read(d.parent/'primitive/evidence.json')['compiler_sha256'] and
          r['driver_sha256']==digest(d/'audit.py') and r['images_list_sha256']==digest(d/'images.list') and
          len(r['native_calls'])==12 and sum(r['native_calls'].values())==2817 and
          r['counts']==dict(calls=29,entrypoints=6,files=5,public_replays=5,raw_render_refused=5,
                             semantics_refused=5,traps=0) and r['python_transport'] and r['python_verifier']
          and not r['default_changed'],'composite activation boundary')


def cross_bootstrap():
    d=HERE.parent/'hia_a64_owner'
    r,m=[read(d/(k+'.json')) for k in ('observation','mcp')]
    kit=d.parent/'hia_a64_driver/kit'
    pins={name:h for h,name in (line.split() for line in (kit/'SHA256SUMS').read_text().splitlines())}
    tools=r['tools']
    check(all(digest(d/k)==v for k,v in r['scripts'].items()) and
          r['source']['sha256']==digest(d/'owner.hepta')==pins['arm64.hia.hepta'] and
          all(tools['stage'+str(i)]==pins['hia-arm64'] for i in range(4)) and
          tools['borrowed.x86']==pins['hia-x86_64'] and tools['borrowed.arm']==m['checked_images']['borrowed'] and
          all(pins[k]==digest(kit/k) for k in ('README.md','rebuild.sh')) and
          pins['toggle.hepta']==digest(d.parent/'hia_a64_assembler/toggle.hepta') and
          len(r['profiles'])==6 and len(r['calls'])==69 and len(r['controls'])==11 and
          not any(v['checked_accepted'] for v in r['controls']) and
          r['raw_lifetime_gaps']==['missing_end','missing_drop'] and r['status']=='PASS_WITH_RAW_GAPS' and
          not r['general_heap'] and not r['verified_full_backend'] and
          m['driver_sha256']==digest(d/'qualify_mcp.py') and m['flat']==m['objects']==62 and
          m['untagged_refusals']==3 and not m['service_started'] and not m['product_execution'],
          'paired fixed points and 62 HIA MCP sources')


def linear_and_batch():
    d=HERE.parent/'hia_a64_linear'
    v=read(d/'observation.json')
    kit=d/'kit'
    pins={name:h for h,name in (line.split() for line in (kit/'SHA256SUMS').read_text().splitlines())}
    previous=read(d.parent/'hia_a64_owner/observation.json')['tools']
    check(v['status']=='PASS' and len(v['calls'])==123 and v['source']['sha256']==pins['arm64.hia.hepta']
          ==digest(d/'linear.hepta') and all(digest(kit/k)==pins[k] for k in ('README.md','rebuild.sh')) and
          pins['hia-x86_64']==previous['borrowed.x86'] and
          all(v['tools']['stage'+str(i)]==pins['hia-arm64'] for i in range(4)) and
          all(v['tools'][k]==h for k,h in previous.items() if k.endswith('.arm')) and
          len(v['probes'])==8 and v['standard']['failures']==0 and v['standard']['tests']==23 and
          len(v['refusals'])==32 and all(x['native_status']==2 and x['output_bytes']==0 for x in v['refusals']) and
          all(digest(d/k)==h for k,h in v['scripts'].items()) and
          not any(v[k] for k in ('complete_verifier','device_execution','general_heap','public_cli_changed')),
          'linear workspace lifetime')
    d=HERE.parent/'hia_agent_costs'
    api=ROOT/'examples/hia_assembler/agent_bridge'
    r,t,m=[read(d/(k+'.json')) for k in ('batch-evidence','timing-batch','planning-session')]
    check(r['source']==t['source']==digest(d/'plan.hepta') and r['host']==digest(d/'batch_plan.py') and
          r['checker']==digest(d/'check_batch.py') and t['checker']==digest(d/'time_batch.py') and
          t['tool']==r['x86'] and t['selection_only'] and not t['candidate_used'] and
          r['rows']==2674 and r['subsets_checked']==85888 and r['invalid_per_target']==55 and
          r['all_masks_reached'] and not r['translation_proved'] and
          r['results']['priced']==10 and r['results']['requests']==12 and
          [s['n'] for s in t['series']]==[1,10,100,1000,2674] and
          all(len(s['rows'])==10 and min(s['rows'])>0 for s in t['series']),'HIA context selection')
    check(m['server']==digest(api/'planning.py') and m['client']==digest(api/'trial_planning.py') and
          m['earlier']==digest(d/'portfolio.json') and len(m['timings'])==2 and m['requests']==36 and
          m['receipt']['after_error_matches'] and m['receipt']['objects']==10 and m['receipt']['refused']==8 and
          not m['adoption_authorized'] and not m['service_changed'] and not m['generated_code_executed'],
          'local MCP batch trial')


def current_pairs():
    a=HERE.parent/'hia_a64_status'
    d=HERE.parent/'hia_a64_driver'
    p=HERE.parent/'hia_a64_pairs'
    inv=read(HERE/'inventory-63cf769.json')
    r=read(a/'refresh.json')
    fresh=read(a/'added.json')
    check(inv['head']==r['head']==fresh['head']=='63cf769729d14262cad73e6708f259de3ca898fc'
          and inv['tracked_paths']==r['paths']==7034 and inv['tracked_bytes']==223025480 and
          inv['author_pins']==220 and inv['support_pins']==2197 and
          not inv['support_mismatches'] and not inv['author_mismatches'] and
          r['hia']==inv['hia_paths']==545 and r['text']==489 and r['raw_both']==471 and
          r['arm_types']==dict(executable=466,object=23) and r['x86_types']==dict(executable=118,flat=347,object=32)
          and r['driver']==digest(a/'refresh.py') and r['unchanged_after_header_normalization']==480
          and r['prior_fingerprint']==read(d/'corpus.json')['records'] and not r['output_execution'],
          'pinned source refresh')
    check(fresh['input_manifest']==digest(a/'refresh.json') and fresh['checker']==digest(a/'added.py')
          and fresh['programs']==len(fresh['results'])==9 and fresh['pairs']==14
          and not (fresh['physical'] or fresh['full_semantic_equivalence']) and
          set(fresh['results'])=={x['path'] for x in r['changes']} and
          sum(i['label']=='rebuild AArch64 tool' for rows in fresh['results'].values() for i in rows)==5,
          'new programs')
    prior=read(d/'execution.json')
    x=read(d/'positive.json')
    y=read(p/'observation.json')
    check(x['images']==y['images_sha256']==digest(d/'explicit.json') and x['checker']==digest(d/'positive.py')
          and x['programs']==len(x['cases'])==37 and x['pairs']==sum(map(len,x['cases'].values()))==52
          and all(t['output_bytes']>0 for rows in x['cases'].values() for t in rows)
          and sum(t['reference'] for rows in x['cases'].values() for t in rows)==29
          and not (x['all_outputs_independently_validated'] or x['products_executed'])
          and set(x['remaining'])==set(prior['remaining'])-set(x['cases']) and len(x['remaining'])==24,
          'extra applications')
    check(y['status']=='PASS' and y['checker']==digest(p/'replay.py') and
          y['paired_cases']==len(y['trials'])==421 and y['statuses']=={'0':365,'2':54,'3':2} and
          len(y['successful_programs'])==22 and not y['corrected_differences'] and not y['device_execution'] and
          set(y['successful_programs'])=={t['path'] for t in y['trials'] if t['x86']==0 and t['output'][0]}-set(y['support'])
          and all(t['x86']==t['status_arm'] for t in y['trials']) and
          set(x['remaining'])-set(y['successful_programs'])==
          {'experiments/hia_wide_direct/'+s+'.hepta' for s in ('bounded','wide')},'paired applications')


def workspace_and_continuation():
    w=HERE.parent/'hia_a64_owner_proof'
    z=read(w/'observation.json')
    check(z['checker_sha256']==digest(w/'prove.py') and z['status']=='PASS' and z['conditional'] and
          z['proof_count']==105 and z['covered_words']==319 and len(z['images'])==6 and
          sum(len(i['windows']) for i in z['images'])==16 and len(z['mutations'])==3 and
          all(x['result']=='sat' and not x['executed'] for x in z['mutations']) and
          not (z['complete_compiler_proof'] or z['execution']),'workspace window proofs')
    d=ROOT/'examples/hia_selfhost_capacity/continuation'
    v=read(d/'evidence.json')
    pf=read(d/'proof.json')
    src=v['source']
    check(v['driver_sha256']==digest(d/'replay.py') and v['first_exchange_only'] and not v['default_changed']
          and v['image_bytes']==856683 and src['lines']==15813 and src['functions']==179 and src['ops']==10724
          and len(v['rows'])==10 and len(v['controls']['refused'])==9 and src['disagreement_refused']==2 and
          pf['source_sha256']==src['source_sha256'] and pf['core_sha256']==src['core_sha256'] and
          pf['driver_sha256']==digest(d/'verify_frames.py') and
          Counter(q['status'] for q in pf['queries'])=={'unsat':6,'sat':6},'composite first continuation')


def paired_and_constructed():
    d=HERE.parent/'hia_a64_wide'
    w=read(d/'observation.json')
    check(w['accepted_images']==digest(HERE.parent/'hia_a64_driver/explicit.json') and
          set(w['programs'])=={'bounded','wide'} and w['status']=='PASS' and w['process_workspace']==3*1048576 and
          w['input_output_each']==1048576 and len(w['tested'])==62 and w['paired_corpus']==254 and
          w['successful_pairs']==242 and w['refusals']==12 and all(digest(d/k)==v for k,v in w['scripts'].items())
          and not any(w[k] for k in ('device_execution','downstream_products_executed','full_compiler_proved',
                      'general_workspace_increased','original_inputs_modified','public_cli_changed')),'wide pair')
    d=HERE.parent/'hia_a64_leaf'
    a=read(d/'observation.json')
    check(a['status']=='PASS' and a['plans']==len(a['rows'])==62 and a['images']==a['matched_lld_images']==124 and
          a['function_unsat']==496 and a['caller_unsat']==1 and a['observed_calls']==2746288 and
          len(a['rejected'])==78 and len(a['semantic_counterexamples'])==2 and a['sealed_file_before_after'] and
          not any(a[k] for k in ('arbitrary_programs_proved','device','production_enabled','whole_linker_correctness_proved'))
          and all(digest(d/k)==v for group in ('scripts','sources') for k,v in a[group].items()),'ARM leaf images')
    d=ROOT/'examples/hia_selfhost_capacity/parameters'
    p=read(d/'evidence.json')
    z=read(d/'proof.json')
    check(p['constructor_only'] and not p['default_changed'] and p['image_bytes']==879938 and
          len(p['rows'])==10 and p['original_commands']==dict(init=5,parameters=12,resolve=13,task_protocol=2)
          and p['original_counts']==dict(calls=138,files=5,rounds=32) and
          p['controls']['counts']==dict(additional_refusals=22,already_refused=5,valid_outside_profile=3)
          and p['source']['lines']==16356 and z['source_sha256']==p['source']['sha256'] and
          z['core_sha256']==p['source']['core_sha256'] and p['driver_sha256']==digest(d/'audit_session.py') and
          z['driver_sha256']==digest(d/'verify_session.py') and
          Counter(q['status'] for q in z['queries'])=={'unsat':7,'sat':5},'constructor registry')


def controller_observations():
    def record(tag):
        return read(HERE/('runtime-a1cba58-'+tag+'.json'))
    a,b=[record('arm64-cross-'+k)['runs'] for k in ('six','small-hold')]
    check(len(a)==len(b)==2 and {r['label'] for r in a}=={'android','macos'} and
          all(r['owners']==r['replays']==r['requests']==21 and all(r['checks'].values())
              and len(r['checks'])==5 and r['sessions']==2 for r in a),'cross scene')
    check([(r['owners'],r['responses'],r['checked_journal_responses'],len(r['completed_object_rows'])) for r in b]
          ==[(58,57,51,3),(77,76,66,4)] and all(r['controller_registry_unchanged'] and
          r['original']=='INCOMPLETE' and r['unknown'] and not r['business_requests_in_observation'] for r in b),
          'retain both unknowns')
    v=record('ordinary-selected-review')
    d=v['receiver_inventory']
    t=record('native-ledger-build')
    check(d['collection_members']==29 and d['installed_files']==567 and d['wheel_entries']==535 and
          d['rechecked_wheel_contents'] and len(d['required_absent'])==6 and
          v['current_catalog']!=v['archived_catalog'] and v['current_schema_refused_archived_subject'] and
          not (v['selection_attempted'] or v['original_release_lease_changed']) and
          t['prior_inventory']==digest(HERE/'runtime-a1cba58-ordinary-selected-review.json') and
          sum(t['sealed_commands'].values())==29 and t['native_ledger_image_and_manifest_match_ordinary'] and
          t['source_builder_native_self_repack_equal'] and t['hosted_admission_and_publication'] and
          t['python_compiler_or_packer_children']==0 and not t['worker_selected'],'native worker receipts')


def compact_and_direct():
    d=HERE.parent/'hia_compact'
    r,f,v,e,s,m=[read(d/(k+'.json')) for k in ('source','format','validate','emit','share','authoring')]
    check(r['head']==f['snapshot']==e['head']==s['head']=='26738226021740aa4d18b6da398e90468c5ecdbd'
          and r['files']==7058 and r['kinds']==dict(assembly=491,json=56) and len(r['rows'])==547
          and r['driver']==digest(d/'canonical.py') and r['reference']==digest(HERE/'authoring.py')
          and r['totals']==f['totals']==dict(compact=55499044,normal=65642762,original=64954903)
          and r['transforms']==f['transforms']==dict(call=246392,const=508976,entry=14292)
          and f['reference']==e['reference']==digest(d/'source.json') and f['driver']==digest(d/'confirm_format.py')
          and f['source']==digest(d/'compact.hepta') and f['pairs']==491 and f['self_rebuilt']==4
          and f['invalid_each']==6 and not (f['physical_arm'] or f['complete_compiler_proof']),'native short syntax')
    check(v['status']=='PASS' and v['checker']==digest(d/'validate.py') and v['derivation']==digest(d/'compat_source.py')
          and all(digest(d/k)==h for k,h in v['edits'].items()) and len(v['calls'])==67 and
          v['rejections']==sum(c['status']==2 for c in v['calls'])==42 and not v['product_default_changed'] and
          v['sources']['arm']['stages']==[e['direct']]*4 and v['sources']['bounded']['stages']==[e['compiler']]
          and v['sources']['selector']['stages']==[e['picker']] and e['driver']==digest(d/'compare_views.py')
          and e['files']==e['identical_files']==491 and e['comparisons']==1980 and e['prior_copy_refusal']
          and len(e['prior_short_refusals'])==7 and not (e['differences'] or e['generated_code_executed'])
          and e['x86_types']['executable']==120,'native short view machine emitters')
    check(s['status']=='PASS' and s['x86']==e['compiler'] and s['arm']==e['direct'] and
          s['checker']==digest(d/'share.py') and s['proof']['model']==digest(d.parent/'hia_a64_owner_proof/prove.py')
          and len(s['proof']['unsat'])==10 and s['proof']['control']['result']=='sat' and
          s['final']==read(ROOT/'examples/hia_selfhost_capacity/continuation/evidence.json')['source']['source_sha256']
          and Counter(z['status'] for z in s['logs'])=={0:5,2:2} and not (s['physical_run'] or s['full_equivalence']),
          'alias sharing')
    k=d/'kit'
    pins={name:h for h,name in (row.split() for row in (k/'SHA256SUMS').read_text().splitlines())}
    check(all(pins[p]==digest(k/p) for p in ('README.md','rebuild.sh')) and
          all(pins[p]==digest(d/p) for p in ('header.inc','arm.inc','bounded.inc','selector.inc','compact.hepta'))
          and pins['seed-x']==e['x86'] and pins['status.hepta']==digest(d.parent/'hia_a64_status/status.hepta')
          and pins['linear.hepta']==digest(d.parent/'hia_a64_linear/linear.hepta'),'dual-host kit')
    b=ROOT/'examples/hia_assembler/agent_bridge'
    check(m['server']==digest(b/'authoring_service.py') and m['client']==digest(b/'trial_authoring.py')
          and m['formatter']==f['x86'] and m['sessions']==2 and m['same'] and m['requests']==38
          and m['example']['counts']==dict(refused=7,total=19) and m['example']['delta']==-26
          and m['example']['diagnostic']==dict(line=8,column=3,reason='E_HIA_SSA')
          and not (m['generated_code_executed'] or m['adoption_authorized'] or m['service_changed']),
          'first-use authoring')
    arm=d.parent/'hia_a64_leaf_agent'
    v=read(arm/'observation.json')
    check(v['status']=='PASS' and v['reference']==digest(d.parent/'hia_a64_leaf/observation.json')
          and v['independent_servers']==v['startup_refusals']==2 and v['requests']==548
          and len(v['identical_sessions']['calls'])==274
          and all(digest(arm/k)==h for k,h in v['scripts'].items()) and all(digest(b/k)==h for k,h in v['shared'].items())
          and not (v['deployment'] or v['generated_code_executed'] or v['network']),'ARM64 proposal service')


def registration_and_replay():
    d=ROOT/'examples/hia_selfhost_capacity/functions'
    v=read(d/'evidence.json')
    z=read(d/'proof.json')
    app=v['programs']['admission']
    check(v['initialization_only'] and not v['default_changed'] and v['driver_sha256']==digest(d/'audit_packets.py')
          and app['core_sha256']==z['core_sha256'] and app['bytes']==407196 and z['driver_sha256']==digest(d/'verify_packets.py')
          and len(v['rows'])==10 and sum(i['registry_rows'] for i in v['rows'] if i['variant']=='original')==12
          and len(v['controls']['refused'])==11 and Counter(q['status'] for q in z['queries'])=={'unsat':2,'sat':2},
          'registration admission')
    c=read(HERE/'runtime-a1cba58-arm64-cross-host.json')
    check(c['passing_controller_sessions']==8 and c['passing_distinct_workers']==c['passing_restart_replays']==204
          and c['incomplete_groups']==2 and c['incomplete_details_sha256']==digest(HERE/'runtime-a1cba58-arm64-cross-small-hold.json')
          and len(c['runs'])==4 and all(len(r['checks'])==5 and all(r['checks'].values()) for r in c['runs'])
          and sorted(r['total_matching_objects'] for r in c['summary'].values())==[9,10],
          'larger remote replay scenes')
    l=read(HERE/'runtime-a1cba58-local-independent.json')
    n=read(HERE/'runtime-a1cba58-local-negatives.json')
    w=l['independent_worker_result']
    check(l['helpers']==11 and l['sealed_commands']==119 and l['bounds_cases']==191 and
          l['local_transport_tests']==dict(errors=0,failures=1,run=17,skipped=0) and not l['local_transport_status']
          and w['requests']==42 and w['baseline_restored'] and w['outcome']=='improved' and not w['production_activated']
          and n['installed_observation']==digest(HERE/'runtime-a1cba58-local-independent.json')
          and n['status']=='PASS' and n['control_count']==451 and n['total_starts']==1949 and
          n['preserved_failure_diagnostics']==230,'local worker and refusal controls')


def android_and_superset():
    d=HERE.parent/'hia_a64_linear_usb'
    u=read(d/'usb.json')
    check(u['status']=='PASS' and u['calls']==26 and u['device_execution'] and
          digest(d/'usb.json')=='63036a1ad27959824dc38751b21094e8f3cd969101a1b9d2a6149cd6ab0a7990'
          and u['driver']==digest(d/'replay.py') and u['qemu_observation']==digest(d/'qemu.json')
          and u['readiness']==digest(d/'readiness.json') and
          u['manifests']=={k:digest(d.parent/path/'kit/SHA256SUMS') for k,path in
                            [('linear','hia_a64_linear'),('compact','hia_compact')]} and
          not any(u[k] for k in ('android_app_installed','production_qualified','service_changed','x86_executed_on_device')),
          'USB Android compiler replay')
    d=HERE.parent/'hia_compact'
    i=read(HERE/'inventory-03e9818.json')
    v=read(d/'additions.json')
    e=read(d/'emit.json')
    check(i['head']==v['head']=='03e98186f73dcb61712ba0cb001b44bf012439a7' and i['tracked_paths']==v['paths']==7131
          and i['tracked_bytes']==224825471 and i['hia_paths']==v['hia']==554
          and i['hia_dialects']=={'Core JSON':56,'hia-asm.v1':464,'hia-asm.v2':34} and not i['author_mismatches']
          and not i['support_mismatches'] and v['source']==digest(d/'additions.py')
          and v['prior']==e['head'] and v['prior_manifest']==e['reference'] and v['arm']==e['direct'] and v['x86']==e['compiler']
          and v['cumulative_assembly']==498 and v['cumulative_explicit']==127 and v['comparisons']==28
          and len(v['results'])==7 and all(digest(ROOT/r['path'])==r['source'] for r in v['results'].values())
          and len(v['calls'])==138 and set(v['results'])=={c['name'] for c in v['calls']},'expanded compaction corpus')
    d=ROOT/'examples/hia_selfhost_capacity/calls'
    c=read(d/'evidence.json')
    z=read(d/'proof.json')
    check(c['driver_sha256']==digest(d/'audit_calls.py') and c['image_bytes']==1288740
          and c['initialization_only'] and c['monolithic_match'] and not c['default_changed']
          and len(c['components'])==4 and len(c['rows'])==10 and z['driver_sha256']==digest(d/'verify_calls.py')
          and z['core_sha256']==c['compiler']['core_sha256'] and
          [len(c['controls'][k]) for k in ('declarations','shape','inputs')]==[14,5,11]
          and Counter(q['status'] for q in z['queries'])=={'unsat':9,'sat':4},'bound HIA module pairs')


def first_pass_and_android():
    d=ROOT/'examples/hia_selfhost_capacity/advance'
    a,b=read(d/'evidence.json'),read(d/'proof.json')
    r=a['controller']
    check(r['shared_core_sha256']==b['core_sha256'] and a['link_core_sha256']==b['link_core_sha256']
          and r['original_refusal']=='E_HIA_LIMIT' and r['full_nodes']==304205 and
          r['shared_nodes']==258950 and r['full_functions']-r['aliases']==r['shared_functions']==263
          and len(r['components'])==8 and sum(len(c['calls']) for c in r['components'])==13
          and r['image_bytes']==1416305 and not a['lowering_complete'] and a['first_function_only']
          and not a['default_changed'],'first pass normalization')
    docs=[x for x in a['rows'] if x['variant']=='original']
    check(len(docs)==5 and len(a['rows'])==10 and
          all(digest(ROOT/x['name'])==x['input_sha256'] for x in docs)
          and [sum(x[k] for x in docs) for k in ('rounds','calls','payloads')]==[101,434,651]
          and [len(a['controls'][k]) for k in ('declarations','first_pass','prior')]==[6,5,11]
          and Counter(t['status'] for t in b['queries'])=={'sat':5,'unsat':4},'first pass observations')
    d=HERE.parent/'hia_a64_jni'
    t,c=read(d/'observation.json'),read(d/'consumer.json')
    check(t['prior']==digest(d.parent/'hia_a64_leaf/observation.json') and t['ndk']==digest(d/'ndk.json')
          and all(digest(d/k)==v for k,v in (t['scripts']|t['inputs']).items()) and t['plans']==62
          and t['libraries']==t['aar']==t['new_jni_unsat']==len(t['rows'])==124 and len(t['negative'])==34
          and t['observed_calls']==2746288 and t['prior_function_unsat_rechecked']==496
          and not any(t[k] for k in ('signed','java_vm_called_on_device','deployment_authorized',
                                     'whole_linker_proved','bionic_loader','apk_installed')),'JNI verification')
    check(c['status']=='PASS' and c['api']==34 and c['min_api']==26 and c['native_file_offset']==16384 and
          c['aar']=='0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8' and
          c['dex']['consumer_invocations_encoded']==2 and c['dex']['load_library'] and
          all(c[k] for k in ('unsigned','temporary_apk_removed','aligned_16384','uncompressed'))
          and not any(c[k] for k in ('device_used','installed','launched')),'offline consumer')


def worker_holds():
    u=read(HERE/'runtime-a1cba58-arm64-u32-independent.json')
    t=u['combined']
    check(u['android']['replays']==u['android']['requests']==36 and
          all(u['android']['checks'].values()) and u['macos']['status']=='INCOMPLETE'
          and u['macos']['restart_replays']==0 and u['macos']['verified_completed_responses']==21
          and u['macos']['complete_original_logs']==19 and t['prior_unknowns_still_open']==2
          and t['object_values_matched']==22 and t['with_full_lifecycle']==14 and t['transcript_only']==8
          and t['complete_original_workers']==t['complete_restart_replays']==240
          and sum(len(v['complete_lifecycle_objects']) for v in t['targets'].values())==14,
          'differentiate U32 lifecycle from object equality')
    s=read(HERE/'runtime-a1cba58-hosted-store-components.json')
    z=s['store_test']
    r=s['hosted_test']['verify']
    check(s['hepta']==u['source'] and z['hosted_collection']==r['collection'] and
          r['members']==29 and r['native_helpers']==12 and r['extracted_files']==535
          and r['changed_frames_refused']==1144 and len(s['hosted_test']['refused'])==17
          and z['members']==31 and z['bytes']==9957697 and len(z['dual_builds'])==12
          and z['repacked_equal'] and z['legacy_role_count']==len(z['missing_role_names'])==172
          and not any(z[k] for k in ('selected_worker','launcher_executed','production_activated',
                                     'native_worker_install_receipt','original_worker_entry_bound')),
          'component store qualification')


def finite_schedule():
    d=HERE.parent/'hia_agent_costs'
    a=read(d/'horizon-check.json')
    m=read(d/'schedule-session.json')
    api=ROOT/'examples/hia_assembler/agent_bridge'
    check(a['source']==m['source']==digest(d/'horizon.hepta') and a['host']==digest(d/'horizon.py')
          and a['checker']==digest(d/'check_horizon.py') and a['campaign']==m['campaign']==digest(d/'paths.json')
          and a['frames']==4796 and a['sequences']==80 and a['edge_visits_per_target']==4911104
          and a['exhaustive_paths']==135523 and a['malformed_per_target']==56
          and len(a['arithmetic_unsat'])==7 and not a['full_translation_proved']
          and m['server']==digest(api/'scheduling.py') and m['client']==digest(api/'trial_scheduling.py')
          and m['requests']==40 and m['restarts']==1 and m['receipt']['rejected']==8
          and not any(m[k] for k in ('generated_code_executed','service_changed','adoption_authorized',
                                      'performance_improvement_proved')),'finite schedule')
    t=read(d/'ordered-summary.json')
    u=read(d/'switch-summary.json')
    r=t['same_host']['measured_call_comparisons']
    check(t['checker']==digest(d/'compare_ordered.py') and u['checker']==digest(d/'compare_switch.py')
          and t['same_host']['raw']==[digest(d/f'ordered{i}.json') for i in (1,2)]
          and t['transfer']['raw']==[digest(d/f'local{i}.json') for i in (1,2)]
          and u['inputs']==[digest(d/f'local-load{i}.json') for i in (1,2)]
          and r['all_vs_rust']['wins']==73 and r['all_vs_cpp']['wins']==69 and r['path_vs_ordinary']['wins']==144
          and r['path_vs_cpp']['wins']==13 and r['path_vs_rust']['wins']==14
          and t['same_host']['rows']['retirement']['actual_vs_greedy']['wins']==0
          and u['rows']['retirement']['total_vs_greedy']['wins']==1 and u['outside_calibration']
          and not t['switching_cost_measured'] and not u['observed_real_deployment'],'profile reversal')


def main_sse_and_installation():
    d=read(HERE/'inventory-632c7a9.json')
    check(d['head']=='632c7a928a762b2de842fed56f4d658ad07ff675' and d['tracked_paths']==6283
          and d['tracked_bytes']==212759631 and d['author_pins']==220 and d['support_pins']==2197
          and not d['author_mismatches'] and not d['support_mismatches']
          and d['hia_dialects']=={'Core JSON':56,'hia-asm.v1':440,'hia-asm.v2':1},'main binary64 tree')
    i=read(HERE/'runtime-a1cba58-native-install-boundary.json')
    q=i['qualification']['controls']
    check(i['status']=='EXPECTED_REFUSAL' and i['returncode']==65 and i['current_source_files_rechecked']==2198
          and i['store_evidence']==digest(HERE/'runtime-a1cba58-hosted-store-components.json')
          and q['observed_options']=='HIAWOP03' and len(q['cases'])==60 and len(i['missing_legacy_install_sources'])==24
          and not any(i[k] for k in ('production_activated','native_worker_receipt_issued',
                                      'current_installation_created')),'native installation refusal')


def lower_and_platform():
    inv=read(HERE/'inventory-d07b6b5.json')
    check(inv['head']=='d07b6b5e6a831446b31e336060dfb0275b35e8da' and inv['tracked_paths']==7231
          and inv['tracked_bytes']==225549069 and inv['hia_paths']==560 and
          not inv['author_mismatches'] and not inv['support_mismatches'],'schedule checkout')
    d=ROOT/'examples/hia_selfhost_capacity/lower'
    r=read(d/'evidence.json')
    c=r['controller']
    originals=[v for v in r['rows'] if v['variant']=='original']
    check(len(r['rows'])==10 and len(originals)==5 and
          [sum(v[k] for v in originals) for k in ('services','calls','payloads')]==[196,1020,1437]
          and {Path(v['name']).stem for v in originals if v['program_complete']}==
              {'generic_owned_enum','partial_record','stored_loan_record'}
          and all(digest(ROOT/v['name'])==v['input_sha256'] for v in originals)
          and len(c['components'])==11 and sum(len(v['calls']) for v in c['components'])==22
          and c['image_bytes']==2281766 and not c['aggregate_admitted'] and not r['default_changed']
          and c['shared_refusal']==c['aggregate_refusal']=='E_HIA_LIMIT'
          and Counter(v['status'] for v in read(d/'proof.json')['queries'])=={'sat':9,'unsat':4},
          'first function and complete records')
    d=HERE.parent/'hia_a64_apple_kit'
    a,e=read(d/'observation.json'),read(d/'example.json')
    check(a['status']==e['status']=='PASS' and a['prior_leaf']==digest(d.parent/'hia_a64_leaf/observation.json')
          and all(digest(d/k)==v for k,v in (a['source']|a['scripts']).items())
          and a['plans']==len(a['rows'])==62 and a['archive_and_object_links_equal']==372
          and a['ordinary_hosted_matches']==186 and a['linux_qemu_observed_calls']==2746288
          and a['leaf_unsat']==496 and a['abi_unsat']==248 and len(a['negative'])==146
          and len(a['target_mismatch'])==e['rejected_swaps']==6
          and not any(a[k] for k in ('production_enabled','apple_execution','apple_sdk','signed',
                                     'swift_compiled','whole_toolchain_verified')),'Apple offline archive')


def scalar_specialization():
    d=HERE.parent/'hia_binary64_audit'
    a=read(d/'observation.json')
    v=a['libraries']['scalar_sse2']
    check(a['reference']==read(HERE/'inventory-632c7a9.json')['head'] and
          a['checker']==digest(d/'check.py') and all(digest(d/k)==v for k,v in a['sources'].items())
          and a['scalar']['probe']==digest(d/'environment.c') and v['bytes']==13192 and v['text_bytes']==219
          and v['object']==a['direct']['shared']['input'] and v['image']==
          'ecc17a5a278ea7808fa752102b541143c9163a59000276646e2adb786761a282'
          and a['scalar']['calls']==844264 and a['scalar']['mxcsr_calls']==21632
          and a['gemm']['outputs']==4696 and a['gemm']['rejected_without_writes']==154
          and len(a['bounds_unsat'])==5 and len(a['profile_refusals'])==6
          and not a['gemm_native_selfhost'] and not a['whole_translation_proved']
          and not a['production_changed'],'SSE2 independent scalar build')


def signed_review_and_windows():
    inv=read(HERE/'inventory-c90b666.json')
    check(inv['head']=='c90b666b78088802c475e26b1758a774872a71f9' and inv['tracked_paths']==7281
          and inv['tracked_bytes']==226210920 and inv['hia_paths']==561 and
          not inv['author_mismatches'] and not inv['support_mismatches'],'scalar checkout')
    w=HERE.parent/'hia_windows_kit'
    a,e=read(w/'observation.json'),read(w/'example.json')
    check(a['status']==e['status']=='PASS' and a['prior_leaf']==digest(w.parent/'hia_a64_leaf/observation.json')
          and e['full_observation']==digest(w/'observation.json')
          and all(digest(w/k)==v for k,v in (a['source']|a['scripts']|e['scripts']).items())
          and a['plans']==len(a['rows'])==62 and a['archive_and_object_links_equal']==124
          and a['hia_and_lld_archives_equal']==124 and a['function_and_abi_unsat']==372
          and a['linux_calls']=={'arm64':1373144,'x64':1373144} and len(a['invalid_input'])==28
          and sum(map(len,a['format_rejections'].values()))==44 and len(e['files'])==11
          and len(a['semantic_counterexamples'])==2 and all(all(x.values()) for x in a['target_mismatch'].values())
          and not any(a[k] for k in ('signed','windows_sdk','windows_execution','production_enabled',
                                     'whole_toolchain_verified')),'Windows offline archive')
    d=HERE.parent/'hia_agent_costs'
    x=read(d/'check-signed.json')
    p,t,c=[read(d/(k+'.json')) for k in ('priced','reprice-test','confirmation')]
    plan=read(d/'confirmation-plan.json')
    check(x['profile']==digest(d/'priced.json')==plan['trial_manifest']==t['manifest'] and
          all(digest(d/k)==v for k,v in x['files'].items()) and x['sequences']==56 and x['periods']==1736
          and x['invalid_per_target']==35 and x['exhaustive_paths']==169088 and len(x['bounds_unsat'])==4
          and not x['translation_proved'] and p['source']==digest(d/'adaptive.py') and
          p['profile']['calibration']==[digest(d/f'calibration{i}.json') for i in (1,2,3)]
          and p['profile']['per_bit_ns']==697699 and p['profile']['minimum_rates_ns'][1][4]==-613006
          and p['profile']['lookup_calls']==2232 and t['changed_vs_old']['wins']==24 and
          t['all_vs_ordinary']['wins']==96 and plan['previous_report']==digest(d/'reprice-test.json')
          and c['plan']==digest(d/'confirmation-plan.json') and c['source']==digest(d/'paired.hepta')
          and c['checker']==digest(d/'confirmation.py') and c['controls_per_host']==36
          and c['refused_per_host']==19 and not c['adopted'] and not c['performance_proved']
          and c['files']==[digest(d/f'held-price{i}.json') for i in range(1,5)]
          and c['rows']['retirement']['strict_cost_ceiling_ns']==25597226
          and c['rows']['retirement']['zero_cost_decision']['wins']==[8,7,7,8]
          and c['rows']['interleaved']['zero_cost_decision']['wins']==[0]*4
          and [k for k,v in c['rows'].items() if v['zero_cost_decision']['decision']=='review']==['retirement'],
          'recalibrated measurements')


if __name__=='__main__':
    signed_review_and_windows()
    lower_and_platform()
    scalar_specialization()
    finite_schedule()
    main_sse_and_installation()
    first_pass_and_android()
    worker_holds()
    android_and_superset()
    compact_and_direct()
    registration_and_replay()
    paired_and_constructed()
    controller_observations()
    current_pairs()
    workspace_and_continuation()
    linear_and_batch()
    cross_bootstrap()
    paired_emission()
    cold_review()
    arm_worker_current()
    composite()
    historical()
    unit()
    primitive()
    collection_replay()
    private_pair()
    cross_kit()
    borrowed()
    boolean()
    workload()
    current_package()
    normalize()
    arm_objects()
    current_replay()
    arm_binding()
    split()
    exports()
    collection()
    named()
    bulk()
    blocks()
    link()
    cold()
    objects()
    worker()
    shared()
    copy_range()
