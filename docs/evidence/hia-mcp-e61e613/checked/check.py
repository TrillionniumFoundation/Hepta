"""Check paired Linux and macOS Rust SSH reports and semantic negative controls."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_prepare import HEPTA, TREE, RUNTIME, PROFILES, BACKENDS, MANIFEST, IMAGE, sha, require

SCALAR = ('describe read artifact artifact artifact artifact context read artifact candidate '
          'verify emit emit verify verify verify evaluate read read read evaluate adopt adopt '
          'rollback rollback slot_status')
BORROWED = ('describe read read read artifact artifact artifact artifact context read artifact candidate '
            'verify emit emit evaluate verify verify evaluate evaluate read read read adopt adopt '
            'rollback rollback slot_status')
NEGATIVE = {'depth4':'unchecked_backend','word':'different_profile_same_backend','ranges':'manifest_digest'}
PRODUCER = {
    'repeated':'f5097ca82c64cd0a7b2200898d075c0f18b39ab1aa0beacfda9db20ae3556a96',
    'depth4':'bb03d2cff83baba3d84293704ae0f0dc3a657646b3b85123a2be77bb07144a63',
    'word':'346f8fb563b5b7c20ba24901805e8df1845536898a90a0d78a6a0c3a003da710',
    'ranges':'648073deae336c71acfbbc84368d756de33ecbc414dd27c26b69e2ce02371915',
}


def pin(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def valid(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None


def read_bundle(root, group, kind):
    rows = json.loads((root / (group+'-'+kind+'.json')).read_bytes())
    names = PROFILES if group != 'n3' else NEGATIVE
    require(set(rows) == {group+'-'+name for name in names}, 'case inventory')
    return {name:rows[group+'-'+name] for name in names}


def check_case(kind, name, c, w):
    local = kind == 'l3'
    borrowed = name in ('word','ranges')
    require(c['case'] == w['case'] == name and c['profile'] == w['profile'] == PROFILES[name],
            'execution selection')
    require(c['environment'] == ('private-local-ssh-v1' if local else 'independent-mac-linux')
            and c['schema'] == 'hepta.audit.checked-execution-ssh.v1'
            and w['schema'] == 'hepta.audit.checked-release-ssh-worker.v1'
            and c['production'] is w['production'] is False and c['unchanged_inventory'] is True
            and c['sources'] == dict(hepta=dict(commit=HEPTA,tree=w['hepta_tree']),runtime=RUNTIME)
            and w['hepta'] == HEPTA and w['hepta_tree'] == 'e328d8229e0cfeb39a149c1518c5c253786b29f2'
            and w['runtime_tree'] == c['runtime_tree'] == TREE
            and c['coordinator_sha256'] == sha(HERE/'checked_driver.py'), 'provenance')
    require((valid(w['fixture_cleanup_sha256']) if local else w['fixture_cleanup_sha256'] is None)
            and all(valid(record['journal_sha256']) for record in (c,w))
            and all(valid(c[field]) and c[field] == w[field] for field in
                    ('receipt_set_sha256','config_sha256','profile_sha256','driver_sha256'))
            and valid(w['raw_terminal_set_sha256']) and valid(w['checkout_inventory_sha256'])
            and valid(c['binary_sha256']), 'source and job digests')
    require(w['manifest_sha256'] == MANIFEST and w['image_sha256'] == IMAGE
            and w['pins'] == dict(worker_sha256='b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02',
                    catalog_sha256='e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9',
                    backend_sha256=BACKENDS[PROFILES[name]])
            and w['acceptance_profile']['id'] == 'hia-checked-release-v1'
            and valid(w['acceptance_profile']['sha256']), 'checked encoder identity')
    require(w['driver_calls'] == c['driver_calls'] == (27 if borrowed else 23)
            and w['terminal_jobs'] == c['terminal_jobs'] == (23 if borrowed else 21), 'original coverage')
    order = ['hia_'+t for t in (BORROWED if borrowed else SCALAR).split()]
    rows = w['sequence']
    require(rows == c['sequence'] and [v['tool'] for v in rows] == order
            and c['tool_counts'] == Counter(order), 'controller and Linux journal')
    require(all(v['status'] == ('rejected' if borrowed and i == 15 else 'completed')
                for i,v in enumerate(rows)) and w['denied'] == (
                    [['hia_evaluate','E_HIA_CLAIM_REQUIRED']] if borrowed else []), 'missing proof')
    ids = [r['report_sha256'] for r in rows]
    counts = Counter(ids)
    require(all(valid(k) and value in (1,2) for k,value in counts.items()) and len(counts) == w['terminal_jobs']
            and pin(sorted(counts)) == w['receipt_set_sha256'], 'raw Worker match')
    repeated = ['hia_'+s for s in ('emit','verify','evaluate','adopt','rollback')]
    require([order[ids.index(k)] for k,n in counts.items() if n == 2] == w['replayed'] == repeated
            and all(len({tool for tool,key in zip(order,ids) if key == k}) == 1 for k in counts),
            'duplicate job or missing replay')
    replays = [k for k in counts if order[ids.index(k)] in (*repeated,'hia_slot_status')]
    require(c['restart_report_sha256'] == replays and len(replays) == 8, 'restarted controller')
    require(w['claims'] == dict(core_admission='proved',behavior_equivalence='proved',lowering_refinement='proved')
            and w['native_checker'] == ('independent_safe_core_machine_validation' if borrowed else
                                       'independent_scalar_call_supplied_elf_validation')
            and w['native_artifact_sha256'] == PRODUCER[name]
            and w['native_cap_ms'] == 10000 and w['memory_cap_bytes'] == 536870912
            and w['solver'] == '4.15.4' and w['fresh_solver_replays'] == 50 and valid(w['ordered_queries_sha256'])
            and len(w['children_ns']) == w['distinct_children'] == 3
            and all(0 < int(x) < 10_000_000_000 for x in w['children_ns'])
            and sum(map(int,w['children_ns'])) < c['elapsed_ns'], 'independent validation')
    target = (bytes.fromhex('0102030405060708') if name == 'ranges' else (17).to_bytes(8,'big'))
    require(w['target_buffer_sha256'] == (sha256(target).hexdigest() if borrowed else None)
            and w['released_lease_rejected'] == 'E_HIA_LEASE'
            and w['adopted'] == dict(generation='1',epoch='1')
            and w['restored'] == dict(generation='0',epoch='2') and w['ending_leases'] == 0, 'lease or bytes')
    return set(ids)


def check_controls(data, linux_binary):
    require(len({row['terminal_sha256'] for row in data.values()}) == 3, 'distinct failure jobs')
    for case,row in data.items():
        require(row['case'] == case and row['variant'] == NEGATIVE[case]
                and row['exit_code'] == 2 and row['status'] == 'unknown' and not row['production']
                and row['observations'] == 3 and row['terminal_jobs'] == 1
                and row['same_failure_after_restart'] is row['empty_worker_state'] is True
                and row['binary_sha256'] == linux_binary and all(valid(row[k]) for k in
                    ('config_sha256','cleanup_sha256','originals_sha256','terminal_sha256','stderr_sha256')),
                'typed negative control')


def check_release(checkout=None):
    from checked_prepare import git
    entry = json.loads((HERE/'runtime_binding.json').read_bytes())
    commit = '38390c14a411840473924fc1e4f115adc921e4ca'
    require(entry['repository'] == 'TrillionniumFoundation/hepta-runtime'
            and entry['commit'] == commit and entry['tree'] == TREE and entry['parent'] == RUNTIME
            and entry['production'] is False and entry['hia_library_tests'] == 218
            and entry['rustc'] == '1.95.0', 'published source')
    if checkout:
        require(git(checkout,'rev-parse',commit+'^{tree}') == TREE
                and git(checkout,'rev-parse',commit+'^') == RUNTIME
                and git(checkout,'rev-parse',RUNTIME+'^{tree}') == entry['base_tree']
                and set(git(checkout,'diff','--name-only',RUNTIME,commit).splitlines()) == set(entry['changed_blobs'])
                and all(git(checkout,'rev-parse',commit+':'+path) == blob
                        for path,blob in entry['changed_blobs'].items()), 'Git source binding')
    return entry


def check_runs(folder,expected_builds=None):
    workers, jobs, binaries = {},set(),{}
    measured = json.loads((folder/'sources.json').read_bytes())
    require(measured['hepta'] == HEPTA and measured['runtime_tree'] == TREE
            and measured['worker_files'] > 0 and measured['production'] is False
            and measured['whole_server_contract_verified'] is False
            and measured['preflight_support_sha256'] == '9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e'
            and set(measured['measured']) == {kind+'-'+case for case in PROFILES for kind in ('l3','r3')},
            'checked selection inventory')
    controls = 0
    for kind in ('l3','r3'):
        controllers = read_bundle(folder,kind,'controller')
        workers[kind] = read_bundle(folder,kind,'worker')
        binary, = {r['binary_sha256'] for r in controllers.values()}
        binaries[kind] = binary
        for name,c in controllers.items():
            w = workers[kind][name]
            found = check_case(kind,name,c,w)
            require(measured['measured'][kind+'-'+name] == dict(config_sha256=c['config_sha256'],
                    profile_sha256=c['profile_sha256'],backend_sha256=w['pins']['backend_sha256'])
                    and measured['worker_sha256'] == w['pins']['worker_sha256']
                    and measured['catalog_sha256'] == w['pins']['catalog_sha256'], 'remeasured source binding')
            require(jobs.isdisjoint(found),'no shared receipts')
            jobs.update(found)
            for defect in ('claim','replay','outcome','query','link','cap','epoch','generation','issuer',
                           'image','installation','release','slot','child','runtime_tree','lease'):
                changed = deepcopy(w)
                other = deepcopy(c)
                if defect == 'claim':
                    changed['claims']['lowering_refinement'] = 'unsupported'
                elif defect == 'replay':
                    other['restart_report_sha256'].pop()
                elif defect == 'outcome':
                    for d in (other,changed):
                        d['sequence'][15]['status'] = 'completed' if name in ('word','ranges') else 'rejected'
                elif defect == 'query':
                    changed['fresh_solver_replays'] -= 1
                elif defect == 'link':
                    changed['sequence'][0]['report_sha256'] = '0'*64
                elif defect == 'cap':
                    changed['native_cap_ms'] += 1
                elif defect == 'epoch':
                    changed['restored']['epoch'] = '1'
                elif defect == 'generation':
                    changed['adopted']['generation'] = '0'
                elif defect == 'issuer':
                    changed['manifest_sha256'] = 'a'*64
                elif defect == 'image':
                    changed['native_artifact_sha256'] = 'a'*64
                elif defect == 'installation':
                    changed['pins']['backend_sha256'] = 'a'*64
                elif defect == 'release':
                    changed['acceptance_profile']['id'] = 'other'
                elif defect == 'slot':
                    changed['ending_leases'] = 1
                elif defect == 'child':
                    changed['distinct_children'] = 2
                elif defect == 'runtime_tree':
                    changed['runtime_tree'] = other['runtime_tree'] = 'b'*40
                elif defect == 'lease':
                    changed['released_lease_rejected'] = 'unrelated'
                try:
                    check_case(kind,name,other,changed)
                except ValueError:
                    controls += 1
                else:
                    raise ValueError('accepted contradiction ' + defect)
    if expected_builds is not None:
        require(binaries == expected_builds,'controller builds')
    require(len(jobs) == 176 and binaries['l3'] != binaries['r3'], 'two builds and eight runs')
    for name in PROFILES:
        left,right = workers['l3'][name],workers['r3'][name]
        require(all(left[k] == right[k] for k in ('pins','native_artifact_sha256','acceptance_profile',
                    'checkout_inventory_sha256','target_buffer_sha256','ordered_queries_sha256'))
                and all(left[k] != right[k] for k in ('journal_sha256','raw_terminal_set_sha256',
                    'config_sha256','profile_sha256','receipt_set_sha256')), 'independent instances')
    negative = read_bundle(folder,'n3','negative')
    check_controls(negative,binaries['l3'])
    for key in negative:
        for field,value in [('status','completed'),('terminal_jobs',2),('exit_code',0),('empty_worker_state',False),
                            ('same_failure_after_restart',False)]:
            bad = deepcopy(negative)
            bad[key][field] = value
            try:
                check_controls(bad,binaries['l3'])
            except ValueError:
                controls += 1
            else:
                raise ValueError('accepted negative control mutation')
    return dict(cases=8,terminal_jobs=len(jobs),logical_calls=216,restarted_replays=64,
                native_children=24,solver_replays=400,negative_jobs=3,
                contradictions_rejected=controls,production=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rerun',type=Path,help='check a separate set of five newly collected JSON bundles')
    p.add_argument('--runtime-checkout',type=Path,help='Verify the published Runtime Git tree and parent blobs')
    args = p.parse_args()
    release = check_release(args.runtime_checkout)
    if args.rerun is None:
        for line in (HERE/'SHA256SUMS').read_text().splitlines():
            expected,filename = line.split()
            require(sha(HERE/filename) == expected,'published digest mismatch '+filename)
    print(json.dumps(check_runs(args.rerun or HERE,None if args.rerun else release['builds']),sort_keys=True))
