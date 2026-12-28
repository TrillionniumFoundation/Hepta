"""Account for Controller tools product identity, CLI roles, tests and refusal accounting."""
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
    need((len(reg), len(original)) == (106, 11) and reg.isdisjoint(original) and original == replay, 'test IDs')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'selected')}
    audit, controls, bounds, selected = [read(path) for path in evidence.values()]
    evidence['original'] = Path(__file__).with_name('original.json')
    reference = read(evidence['original'])
    need(all(item['status'] == 'PASS' for item in (audit, controls, bounds, selected))
         and identity == audit['cold_report_sha256'] == controls['cold_report_sha256']
         == selected['cold_report_sha256'], 'identity')
    need(len(reference) == 12 and reference == audit['files'] and len(audit['abi']) == 12
         and len(audit['sealed_commands']) == 29 and audit['python_compiler_or_abi_children'] == 0
         and len(audit['retained_adapter_replay']) == 20
         and selected['native_abi_calls'] == 12 and selected['tests'] == len(replay), 'children')
    for name, row in audit['abi'].items():
        packed = name.startswith('pack-')
        path = 'packed/' + name[5:] if packed else 'compiled/' + name + '.image.bin'
        need(row['unused_tail_intact'] and row['workspace_bytes'] == (0 if packed else 1 << 20)
             and row['output_sha256'] == reference[path]['sha256']
             and row['bytes'] == reference[path]['bytes'], name)
    need(len(controls['refused']) == 81 and controls['total_starts'] == 1123
         and sum(v['starts'] == 0 for v in controls['refused'].values()) == 20
         and controls['competitors_preserved'] and controls['own_publications_withdrawn']
         and controls['native_child_diagnostics_retained'], 'refusals')
    need(Counter(row['returncode'] for row in bounds['cases']) == {0: 7, 2: 88, 3: 5, 64: 4}, 'limits')
    print(json.dumps({'schema': 'hepta.hia.native-controller-tools-evidence.v1', 'status': 'PASS',
                      'cold_report_sha256': identity, 'cold_wall_ns': cold['wall_elapsed_ns'], 'cold_checks': 11,
                      'tests': len(reg | original), 'tests_sha256': fingerprint(reg | original),
                      'selected_replays': len(replay), 'selected_replays_sha256': fingerprint(replay),
                      'sealed_child_processes': 29, 'identity_files': 12, 'rejections': 81, 'boundary_cases': 104,
                      'hosted_admission_and_publication': True, 'production_activated': False,
                      'whole_toolchain_native': False,
                      'reports': {name: pin(path) for name, path in evidence.items()}}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
