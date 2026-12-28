"""Account for Agent stdio product identity, CLI roles, tests and refusal accounting."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def need(predicate, description):
    if not predicate:
        raise ValueError(description)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def tests(path):
    text = path.read_text()
    ids = re.findall(r'^test_\w+ \((tests\..+?)\) \.\.\. ok$', text, re.MULTILINE)
    need(text.strip().endswith('OK') and len(ids) == len(set(ids))
         and re.search(r'Ran ' + str(len(ids)) + r' tests in ', text), path.name)
    return set(ids)


def fingerprint(ids):
    return sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def main(work):
    cold = read(work / 'cold1.json')
    identity = pin(work / 'cold1.json')
    need(cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(cold['checks']) == 11
         and all(cold['checks'].values()) and cold['qualification_wall_limit_seconds'] == 180,
         'cold gate')
    reg, original, replay = [tests(work / (label + '.err')) for label in ('reg', 'consumer', 'selected')]
    need((len(reg), len(original)) == (102, 19) and reg.isdisjoint(original) and original == replay, 'test IDs')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'selected')}
    audit, controls, bounds, selected = [read(path) for path in evidence.values()]
    evidence['original'] = Path(__file__).with_name('original.json')
    reference = read(evidence['original'])
    need(all(item['status'] == 'PASS' for item in (audit, controls, bounds, selected))
         and identity == audit['cold_report_sha256'] == selected['cold_report_sha256']
         and len(reference) == 3 and selected['selected_profiles'] == ['flat', 'elf', 'exec']
         and selected['tests'] == len(replay) and not selected['production_activated']
         and not audit['production_activated'] and audit['hosted_validation_and_publication']
         and not audit['compile_or_pack_fallback'], 'qualification')
    products = set()
    for mode in selected['selected_profiles']:
        row = audit['profiles'][mode]
        pins = {path: info['sha256'] for path, info in reference[mode].items()}
        need(len(pins) == 6 and row['products'] == pins and row['sealed_children'] == 32
             and row['product_bytes'] == 1030627 and row['frame_bytes'] == 1029075
             and row['product_sha256'] == pins['hia-native']
             and all(controls['refused'][mode+'-changed-'+str(i)]['starts'] == i for i in range(1, 33)),
             mode)
        products.add(row['product_sha256'])
    need(len(products) == 3 and len(controls['refused']) == 207 and controls['total_starts'] == 2733
         and sum(v['starts'] == 0 for v in controls['refused'].values()) == 75
         and controls['competitors_preserved'] and controls['own_publications_withdrawn']
         and controls['native_child_diagnostics_retained'], 'refusals')
    need(Counter(row['returncode'] for row in bounds['cases']) == {0: 11, 2: 129, 3: 7, 64: 6}, 'limits')
    print(json.dumps({'schema': 'hepta.hia.native-agent-stdio-evidence.v1', 'status': 'PASS',
                      'cold_report_sha256': identity, 'cold_wall_ns': cold['wall_elapsed_ns'], 'cold_checks': 11,
                      'tests': len(reg | original), 'tests_sha256': fingerprint(reg | original),
                      'selected_replays': len(replay), 'selected_replays_sha256': fingerprint(replay),
                      'sealed_child_processes': 96, 'identity_files': 18, 'rejections': 207, 'boundary_cases': 153,
                      'hosted_admission_and_publication': True, 'production_activated': False,
                      'whole_toolchain_native': False,
                      'reports': {name: pin(path) for name, path in evidence.items()}}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
