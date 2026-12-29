"""Cross-check the retained projections. Run original gates for fresh qualification."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]

def require(ok, text):
    if not ok:
        raise ValueError(text)

def read(name):
    return json.loads((here / name).read_bytes())

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def check_chain(rev, target):
    chain = here / ('hia-m3-chain-'+rev+'.json')
    m = read(chain)
    runpy.run_path(str(root/'docs/evidence/hia-native-f94386a/check.py'))['check_chain'](chain, target)
    a = read('hia-m3-agent-'+rev+'.json')
    require(a['head']==target and a['status']=='M3_TO_PRIVATE_AGENT_PASS' and
            a['chain_sha256']==m['private_chain_sha256'] and not a['active_service_changed'] and
            not a['worker_objects_executed'] and a['connections']==0, 'agent scope or chain')
    require(a['m3_manifest_sha256']==m['steps'][4]['manifest_sha256'] and
            a['release_controls']==dict(positive=4, negative=19, status='PASS'), 'installed selection')
    for worker in m['steps'][-3:]:
        c = worker['compiler']
        require(c['object_sha256']==a['worker_object_sha256'] and
                c['source_sha256']==a['compiler_source_sha256'] and
                not c['full_compiler_execution_claimed'], 'worker object')
    require(a['flat_sha256']==read('cold-'+rev+'.json')['base'][-1]['sha256'], 'cross-host B3')

def main():
    cores = {}
    for rev in ('main','d458514','1d4bfca'):
        inventory = read('inventory-'+rev+'.json')
        cold = read('cold-'+rev+'.json')
        require(inventory['head']==cold['head'] and inventory['tree']==cold['tree'], 'tree')
        require(not inventory['support_mismatches'] and inventory['support_pins']==(2191 if rev=='main' else 2197)
                and inventory['author_pins']==220, 'source contract')
        require(set(inventory['author_mismatches'])==({'hepta/hia_agent_contract.py',
                'hepta/hia_native_helpers.py'} if rev=='main' else set()), 'author contract')
        require(cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['outer_checks']==11 and
                cold['inner_checks']==5157 and cold['limit_seconds']==180 and
                0<cold['wall_elapsed_ns']<180000000000, 'cold checks')
        a,b,c = [v['sha256'] for v in cold['base']]
        x,y,z = [v['sha256'] for v in cold['modified']]
        require(a==b==c and x!=y==z and c!=z, 'fixed point')
        cores[rev] = cold['head']
    first, second = cores['d458514'], cores['1d4bfca']
    check_chain('d458514',first)
    check_chain('1d4bfca',second)
    retry = read('cold-c53a47f.json')
    earlier = read('cold-1d4bfca.json')
    require(retry['head']=='c53a47f1727609d48b5a8464fc41dfc03d2b9bc7' and
            retry['status']=='COLD_SELFHOST_REPLAY_PASS' and retry['outer_checks']==11 and
            retry['inner_checks']==5157 and retry['limit_seconds']==180 and
            0<retry['wall_elapsed_ns']<180000000000 and
            all(earlier[k]==retry[k] for k in ('base','modified')), 'local cold retry')
    authors = read('authoring-d458514.json')
    require(authors['head']==first and authors['results']==dict(assembly_accepted=439,
            assembly_round_trip=439,json_accepted=56) and authors['exceptions']=={}, 'syntax')
    combine = runpy.run_path(str(here/'compare_profiles.py'))['combine']
    flat = read('flat-1d4bfca.json')
    extra = read('nonflat-1d4bfca.json')
    coverage = read('joined-1d4bfca.json')
    require(combine(flat,extra)==coverage and coverage['head']==second and
            coverage['same_machine_bytes']==413 and len(coverage['both_refused'])==26
            and coverage['unresolved']==[] and coverage['assembly_inputs']==439, 'native corpus')
    require(flat['files']==authors['files'] and
            all(flat[k+'_bytes']==authors['accepted_assembly_bytes'][k] for k in ('v1','v2')),
            'syntax totals')
    alternate = read('alternate-1d4bfca.json')
    buffers = read('buffer-1d4bfca.json')
    require(alternate['head']==buffers['head']==second and
            coverage['both_refused']==[r['path'] for r in alternate['rows']], 'refusal set')
    dev = {r['path'] for r in alternate['rows'] if r['development']['exit']==0}
    host = {r['path'] for r in alternate['rows'] if r['hosted']['status']=='emitted'}
    residual = {r['path']:r for r in alternate['rows'] if r['hosted']['status']=='refused'}
    require(len(dev)==7 and len(host)==18 and dev<=host and len(residual)==8 and
            alternate['counts']==dict(development_emitted=7,development_refused=19,
                hosted_emitted=18,hosted_refused=8,neither_emitted=8), 'alternative routes')
    require(set(residual)=={r['path'] for r in buffers['rows']} and
            [r['original_control_count'] for r in buffers['rows']]==[16,16,16,16,1068,29,8,22],
            'buffer cases')
    for row in buffers['rows']:
        require(row['core_sha256']==residual[row['path']]['core_sha256'] and
                row['foreign_buffer_exports'] and all(len(row[k])==64 for k in
                ['object_sha256','shared_sha256']), 'buffer identities')
    formal = read('lean-d458514.json')
    require(formal['source']['head']==first and len(formal['formal_inventory']['models'])==9
            and formal['formal_inventory']['theorem_count']==126, 'Lean models')
    release = read('encoder-d458514.json')
    calls = read('encoder-callers-d458514.json')
    require(release['source_checkout']['head']==calls['source_checkout']==first and
            release['source_stable'] and calls['source_stable'] and
            release['encoding_manifest_sha256']==calls['manifest_sha256'], 'encoder')
    require(release['query_replay']['script_sha256']==digest(here/'replay_encoder_queries.py') and
            release['query_replay']['counts']==dict(core=9,machine=45,execution=405), 'queries')
    require([s['encoder'] for s in release['stages']]==['reference','pinned HIA','reference'] and
            release['same_native_images_after_selection_and_rollback'] and
            all(s['cases']['inline']['inputs']==256 for s in release['stages']), 'release stages')
    rebuild = root/'examples/hia_native_rebuild'
    p = read(rebuild/'evidence.json')
    require(p['revision']==second and digest(rebuild/'run.py')==p['script']['sha256'] and
            p['cold_report']['sha256']==read('cold-1d4bfca.json')['private_report_sha256'], 'native rebuild')
    require(p['B3']==p['B4'] and len(p['rounds'])==2 and
            all(r['direct_matches']==16 and r['selfhost']==p['B3'] and
                r['encoder']['sha256']==calls['native_image_sha256'] for r in p['rounds']), 'images')
    proposal = read('leaf-proposal-1d4bfca-summary.json')
    require(proposal['compiler_revision']==second and all(digest(root/path)==pin for path,pin in
            proposal['inputs'].items()), 'proposal source')
    wide = read('wide-1d4bfca.json')
    trial = root/'experiments/hia_wide_direct'
    require(wide['head']==second and wide['native_driver']==digest(trial/'native.sh') and
            wide['reference']==digest(trial/'direct.json') and wide['native_inventory']==digest(trial/'native.list')
            and wide['seed']==p['direct_reference']['selfhost.exec']['sha256'] and
            wide['roles']==64 and wide['unique_sources']==wide['sums']['text_equal']==wide['linked_reference_matches']==62
            and len(wide['metered'])==3, 'wide developer compiler')
    failures = read('local-timeouts.json')
    require(len(failures)==7 and failures[0]['manifest_sha256']==failures[1]['manifest_sha256']
            and [x['timeout_seconds'] for x in failures]==[45,45,45,180,180,45,45] and
            all(x['cleanup_complete'] and x['status']=='QUALIFICATION_TIMEOUT' for x in failures),
            'local timing scope')
    current = read('cold-1d4bfca.json')
    require([(r['head'],r['stage'],r['worker_index']) for r in failures[5:]]==
            [(second,'core-worker',35),(second,'json-worker',37)], 'local worker timeouts')
    for failure in failures[3:5]:
        require(failure['partial_original_images']==[r['sha256'] for r in current['base']+current['modified']]
                and not failure['qualification_passed'], 'partial images')
    probe = root/'examples/hia_worker_cost'
    costs = read(probe/'evidence.json')
    bench = costs['measurements']
    require(bench['description']['description_script_sha256']==digest(probe/'description.py')
            and bench['read-snapshots']['candidate_sha256']==digest(root/'hepta/hia_program_selfhost.py'),
            'cost probe inputs')
    for model in bench.values():
        require(model['head']==second and model['harness_sha256']==digest(probe/'read_snapshots.py')
                and model['cold_report_sha256']==p['cold_report']['sha256']
                and model['b3_sha256']==p['B3']['sha256'], 'cost probe compiler')
        times = model['timings']
        for route, rows in times['wall_process_ns'].items():
            for index, key in enumerate(('median_wall_ms','median_process_ms')):
                require(round(median(r[index] for r in rows)/1e6,3)==times[key][route], 'median')
    rt = read('runtime-48532f5-verified.json')
    require(rt['runtime']=='48532f57f92e9ea1b30174df2f2efdd168a1ee92' and rt['hepta']==first and
            rt['source_pair']['hepta_source_sha']==first and rt['source_pair']['tool_count']==12 and
            rt['clean_before_after'] and not rt['release_build_attestation'] and
            sum(rt['tests'].values())==rt['passed']==545, 'runtime gates')
    binding = read('runtime-48532f5-binding.json')
    ledger, choice = binding['ledger'],binding['selection']
    require(binding['hepta']==first and binding['runtime']==rt['runtime'] and
            ledger['journal_checks']['passed']==18 and ledger['helper_checks']['passed']==9 and
            ledger['fixture_only'] and not ledger['production_activated'] and
            choice['historical_test_catalog_sha256']!=choice['current_catalog_sha256'] and
            not choice['current_ab_qualification'], 'runtime selection scope')
    devices = read('hia-platform-observation.json')
    other = read('hia-linux-aarch64-observation.json')
    apple = read('hia-ios-xcode-observation.json')
    require(devices['source_commit']==other['source_commit']==apple['source_commit']==first and
            digest(here/'hia-platform-observation.json')==other['same_source_platform_observation_sha256'],
            'platform observation')
    require(devices['object_count']==55 and len(devices['common_programs'])==11 and
            sum(v['logical_calls'] for v in devices['common_programs'])==868 and
            apple['test_count']==4 and not devices['ios_execution'], 'device coverage')
    require(len(other['scalar_programs'])==2 and all(r['all_expected_results'] and r['cases']==868 for r in
            [devices['linux_x86_64'],devices['apple']['stdout']['macos'],*other['scalar_programs']]),
            'scalar coverage')
    require(len(other['emulated_suites'])==2 and all(x['passed'] and x['case_count']==933
            and not x['physical_device_execution'] for x in other['emulated_suites']), 'emulation')
    phone = read('hia-android-physical-c075072.json')
    obs = phone['observation']
    require(phone['head']=='c075072bad3ac3f5d8034fe82f4987a2dbe0c660' and
            phone['source_tree']=='61d7f53ca49fe5ec27176ee6eb66f211fb6f5bfe' and
            phone['status']=='PASS' and phone['cleanup_status']=='CONFIRMED' and
            phone['device_cleanup_confirmed'] and phone['post_cleanup_device_path_absent'] and
            not phone['device']['emulator_detected'] and phone['device']['usb'] and
            phone['device']['api']==36 and phone['device']['abi']=='arm64-v8a', 'physical Android')
    require(obs['cases']==868 and obs['all_expected_results'] and obs['android_integer_abi_observed']
            and obs['actual_loaded_bytes_equal_before_after'] and obs['loaded_mapping_permissions_observed']
            and not phone['bionic_jni_or_app_delivery_qualified'], 'Android scope')
    backend = 'android-arm64-scalar-object-hosted'
    require(set(phone['programs'])=={x['name'] for x in devices['common_programs']}, 'Android inventory')
    for r in devices['common_programs']:
        item = phone['programs'][r['name']]
        require(item['core_sha256']==r['core_sha256'] and item['assembly_sha256']==r['source_sha256'] and
                item['cases_sha256']==r['cases_sha256'] and item['calls']==r['logical_calls'] and
                item['object_sha256']==r['objects'][backend] and
                item['text_sha256']==r['text_sha256_by_backend'][backend], 'Android program '+r['name'])
    mobile = root/'experiments/hia_scalar_android_runtime'
    jni = read(mobile/'result.json')
    require(jni['source_commit']==phone['head'] and jni['source_tree']==phone['source_tree'] and
            jni['calls']==3472 and jni['phases']==4 and jni['jni_invocations_of_scalar_cases']==1736 and
            jni['cases_per_phase']==868 and jni['programs']==11 and not jni['app_installed'] and
            not jni['app_lifecycle_tested'] and jni['observations']['cleanup_confirmed'] and
            jni['objects']=={k:v['object_sha256'] for k,v in phone['programs'].items()} and
            digest(mobile/'observed.stdout')==jni['oracle_sha256'], 'Android runtime evidence')
    pair = read('local-pair-d458514.json')['local_result']
    require(len(pair['tool_calls'])==12 and sum(pair['tool_calls'].values())==42
            and pair['bytes']==[17816,13720] and not pair['formal_endpoint_qualified'], 'local pair')
    require(read('scalar/leaf-proof.json')['head']==first and
            read('scalar/explicit-proof.json')['head']==second, 'timing source')
    subprocess.run([sys.executable,'-IB',str(here/'scalar/validate.py')],check=True)
    print('The retained projections agree within their stated scope.')

if __name__ == '__main__':
    main()
