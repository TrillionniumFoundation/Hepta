"""Account for native scalar leaf producers and their actual final-byte consumers."""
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
    for name, count in (('reg', 97), ('consumer', 39)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold = read(work / 'cold1.json')
    selected_text = (work / 'selected.err').read_text()
    replay = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', selected_text, re.MULTILINE)
    if (not selected_text.strip().endswith('OK') or sorted(replay) != sorted(tests)):
        raise ValueError('different native consumer replay')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'selected')}
    audit, control, bounds, selected = [read(path) for path in evidence.values()]
    evidence['original'] = Path(__file__).with_name('original.json')
    original = read(evidence['original'])
    profiles = audit['profiles']
    counts = {'scalar_leaf_native': (26, 11, 15), 'scalar_leaf_immediates_native': (28, 13, 17)}
    if (cold['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(cold['checks']) != 11 or not all(cold['checks'].values())
            or cold['qualification_wall_limit_seconds'] != 180 or audit['cold_report_sha256'] != pin(work / 'cold1.json')
            or any(row['status'] != 'PASS' for row in (audit, control, bounds, selected))
            or any(row['source_builder_manifest_sha256'] != pin(work / 'builder/build.json') for row in (audit, selected))
            or any(row['production_activated'] for row in (audit, selected))
            or {k:(r['sealed_children'], r['source_count'], r['native_digests']) for k,r in profiles.items()} != counts
            or selected['builder_versions'] != [1, 1, 2, 1, 1] or selected['selected_replays'] != 39
            or selected['validation_count'] != 51 or selected['object_count'] != 51):
        raise ValueError('incomplete native leaf coverage')
    for name, profile in profiles.items():
        for method in ('selected-', 'ordinary-', 'api-'):
            folder = work / (method + name)
            if pin(folder / 'producer-manifest.json') != profile['manifest_sha256']:
                raise ValueError('leaf selection changed')
            for file, row in original[name]['identities'].items():
                if pin(folder / file) != row['sha256']:
                    raise ValueError('leaf executable changed')
    rejected = control['refused']
    if (len(rejected) != 146 or control['total_starts'] != 1567 or sum(v['starts'] == 0 for v in rejected.values()) != 62
            or not all(control[k] for k in ('own_publications_withdrawn', 'competitors_preserved',
                                           'native_child_diagnostics_retained'))
            or len(bounds['cases']) != 179 or len({(v['version'], v['case']) for v in bounds['cases']}) != 179
            or bounds['published']):
        raise ValueError('insufficient negative coverage')
    for role, count in (('v1', 26), ('v2', 28)):
        if any(rejected[role + '-changed-' + str(i)]['starts'] != i for i in range(1, count+1)):
            raise ValueError('missing command change ' + role)
    historical, native = work / 'default-consumers', work / 'selected-consumers'
    files = {}
    for suffix in ('.o', '.so'):
        left = {p.name: pin(p) for p in historical.glob('*' + suffix)}
        right = {p.name: pin(p) for p in native.glob('*' + suffix)}
        if left != right or len(right) != 51:
            raise ValueError('changed final image inventory ' + suffix)
        files[suffix] = sha256(json.dumps(right, sort_keys=True).encode()).hexdigest()
    for directory in (historical, native):
        packages = directory / 'packaging'
        archive, = (packages / 'sdist').glob('*.tar.gz')
        wheel, = (packages / 'wheels').glob('*.whl')
        if (read(packages / 'consumer.log') != selected['consumer']
                or selected['consumer']['actual_calls'] != 1024 or pin(wheel) != selected['wheel_sha256']
                or directory == native and pin(archive) != selected['sdist_sha256']):
            raise ValueError('installed control differs')
    print(json.dumps({'schema': 'hepta.hia.native-leaf-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'sealed_children': 54, 'native_digests': 32, 'native_manifests': 2,
                      'selected_replays': len(replay), 'wheel_replays': 2, 'installed_calls_per_run': 1024,
                      'same_final_objects': 51, 'same_linked_images': 51, 'file_inventory_sha256': files,
                      'refusals': len(rejected), 'negative_child_starts': control['total_starts'],
                      'command_cases': len(bounds['cases']), 'profiles': len(profiles),
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'host_verification_copy_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
