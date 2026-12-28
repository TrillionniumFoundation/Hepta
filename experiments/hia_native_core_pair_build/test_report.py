"""Account for the Core patch, patch-result and workspace compiler deliveries."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work):
    groups = {}
    ids = set()
    for name, count in (('reg', 94), ('consumers', 54)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'selected-tests', 'pipeline')}
    rows = {name: read(path) for name, path in evidence.items()}
    evidence['original'] = Path(__file__).with_name('original.json')
    original = read(evidence['original'])
    audit, control, bounds, selected, pipeline = rows.values()
    profiles = audit['profiles']
    counts = {'patch': 37, 'patch_result': 37, 'workspace': 33}
    files = {'patch': 'hia-patch-core', 'patch_result': 'hia-patch-result', 'workspace': 'hia-workspace-elf'}
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or not all(v['status'] == 'PASS' for v in rows.values())
            or any(row['cold_report_sha256'] != pin(work / 'cold1.json') for row in (audit, pipeline))
            or any(row['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
                   for row in (audit, pipeline, selected))
            or any(row['production_activated'] for row in (audit, pipeline, selected))
            or pipeline['native_children'] != 53 or not pipeline['mandatory_complete_primitive_Core_admission']
            or pipeline['product_sha256'] != pin(work / 'selected/hia-workspace-compile')
            or {k:r['sealed_children'] for k,r in profiles.items()} != counts
            or sum(len(files) for files in original.values()) != 16
            or sum(len(p['runtime_manifests']) for p in profiles.values()) != 5
            or any(p['product_sha256'] != original[k][files[k]]['sha256'] for k,p in profiles.items())
            or any(p['receipt_sha256'] != pin(work / ('selected-' + k) / 'build.json') for k,p in profiles.items())):
        raise ValueError('incomplete native Core pair or predecessor coverage')
    for kind, files in original.items():
        for name, row in files.items():
            for origin in ('ordinary-', 'api-', 'selected-'):
                if pin(work / (origin + kind) / name) != row['sha256']:
                    raise ValueError('product changed ' + kind + '/' + name)
    refused = control['refused']
    if (len(refused) != 214 or control['total_starts'] != 3248 or sum(v['starts'] == 0 for v in refused.values()) != 71
            or not all(control[k] for k in ('own_publications_withdrawn', 'competitors_preserved',
                                           'native_child_diagnostics_retained'))
            or len(bounds['cases']) != 103 or len({(v['kind'], v['case']) for v in bounds['cases']}) != 103
            or bounds['published']):
        raise ValueError('insufficient negative coverage')
    for kind, count in counts.items():
        if any(refused[kind + '-changed-' + str(i)]['starts'] != i for i in range(1, count+1)):
            raise ValueError('missing command change ' + kind)
    replayed = selected['methods']
    wheels = selected['wheels']
    if (selected['selected_replays'] != 52 or {k:len(set(v)) for k,v in replayed.items()} != {
            'PatchConsumer': 13, 'ResultConsumer': 13, 'WorkspaceConsumer': 8, 'CorePatchCliNativeTests': 8,
            'CorePatchResultCliNativeTests': 10}
            or any(not any(test.endswith('.' + name) for test in ids) for group in replayed.values() for name in group)
            or wheels.keys() != {'patch', 'patch_result'} or len(set(wheels.values())) != 1
            or any(pin(work / (k+'.whl')) != v for k,v in wheels.items())):
        raise ValueError('incomplete native consumers')
    print(json.dumps({'schema': 'hepta.hia.native-core-pair-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'sealed_children': sum(counts.values()), 'pipeline_children': pipeline['native_children'],
                      'native_manifests': 5, 'prechange_reference_files': 16,
                      'selected_replays': selected['selected_replays'], 'wheel_replays': len(wheels),
                      'refusals': len(refused), 'negative_child_starts': control['total_starts'],
                      'command_cases': len(bounds['cases']), 'profiles': len(profiles),
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_verification_copy_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
