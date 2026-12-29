"""Cross-check the retained projections. Run original gates for fresh qualification."""
from hashlib import sha256
import json
from pathlib import Path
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
    authors = read('authoring-d458514.json')
    require(authors['head']==first and authors['results']==dict(assembly_accepted=439,
            assembly_round_trip=439,json_accepted=56) and authors['exceptions']=={}, 'syntax')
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
    pair = read('local-pair-d458514.json')['local_result']
    require(len(pair['tool_calls'])==12 and sum(pair['tool_calls'].values())==42
            and pair['bytes']==[17816,13720] and not pair['formal_endpoint_qualified'], 'local pair')
    require(read('scalar/leaf-proof.json')['head']==first and
            read('scalar/explicit-proof.json')['head']==second, 'timing source')
    subprocess.run([sys.executable,'-IB',str(here/'scalar/validate.py')],check=True)
    print('The retained projections agree within their stated scope.')

if __name__ == '__main__':
    main()
