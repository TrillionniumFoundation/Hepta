"""Account for CLI, public compiler, classic and initialized-keyword acceptance gates."""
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
    for name, count in (('reg', 70), ('consumers', 37), ('kw', 5)):
        text = (work / (name + '.err')).read_text()
        tests = re.findall(r'^test_\w+ \((tests\..+)\) \.\.\. ok$', text, re.MULTILINE)
        if (not text.strip().endswith('OK') or len(tests) != count or len(set(tests)) != count
                or ids.intersection(tests)):
            raise ValueError('incomplete or overlapping original test set ' + name)
        ids.update(tests)
        groups[name] = {'tests': len(tests),
                        'ids_sha256': sha256(('\n'.join(sorted(tests)) + '\n').encode()).hexdigest()}
    cold, gate = [read(work / name) for name in ('cold1.json', 'keyword.json')]
    nested = read(Path(gate['nested_report_path']))
    keyword = read(work / 'keyword-gate/report.json')
    if (gate['status'] != 'KEYWORD_MODULE_QUALIFICATION_PASS' or len(gate['checks']) != 5
            or not all(gate['checks'].values()) or gate['qualification_wall_limit_seconds'] != 180
            or gate['nested_report_sha256'] != pin(Path(gate['nested_report_path']))
            or gate['cold_report']['sha256'] != pin(work / 'cold1.json')
            or nested['status'] != 'KEYWORD_MODULE_SELFHOST_PASS' or not all(nested['checks'].values())
            or len(nested['checks']) != gate['nested_check_count']
            or nested['source_manifest'] != cold['source_manifest']
            or keyword['status'] != 'PASS_NATIVE_KEYWORD_COMPILER_CONSUMER'
            or not keyword['original_inputs_preserved'] or len(keyword['observations']) != 5):
        raise ValueError('unqualified keyword family')
    classic = work / 'selected-elf/compiler-manifest.json'
    alternate = work / 'keyword-gate/keyword-compiler/compiler-manifest.json'
    initialized = nested['original_generations'][-1]['bundle']['sha256']
    if ((work / 'keyword-gate/classic-compiler/compiler-manifest.json').read_bytes() != classic.read_bytes()
            or read(alternate)['compiler_sha256'] != initialized
            or read(alternate)['schema'] != 'hepta.hia.program-selfhost-compiler.v2'
            or read(classic)['schema'] != 'hepta.hia.program-selfhost-compiler.v1'
            or read(classic)['compiler_sha256'] == initialized):
        raise ValueError('unexpected compiler family identity')
    evidence = {name: work / (name + '.json') for name in ('audit', 'controls', 'bounds', 'consumers')}
    rows = {name: read(p) for name, p in evidence.items()}
    if (not all(v['status'] == 'PASS' for v in rows.values())
            or rows['audit']['cold_report_sha256'] != pin(work / 'cold1.json')
            or rows['audit']['classic_selection_sha256'] != pin(classic)
            or rows['audit']['source_builder_manifest_sha256'] != pin(work / 'builder/build.json')
            or len(rows['controls']['refused']) != 44
            or len(rows['bounds']['cases']) != 44
            or sum(v['native_children'] for v in rows['audit']['profiles'].values()) != 82):
        raise ValueError('original audit, controls or direct command coverage')
    print(json.dumps({'schema': 'hepta.hia.native-core-cli-results.v1', 'status': 'PASS',
                      'groups': groups, 'unique_tests': len(ids), 'cold_checks': len(cold['checks']),
                      'keyword_checks': len(gate['checks']), 'keyword_nested_checks': len(nested['checks']),
                      'keyword_native_elapsed_ns': nested['wall_elapsed_ns'],
                      'keyword_qualification_sha256': pin(work / 'keyword.json'),
                      'keyword_bundle_sha256': initialized,
                      'compiler_manifests': {'classic': pin(classic), 'keyword': pin(alternate)},
                      'evidence_sha256': {name: pin(path) for name, path in evidence.items()},
                      'producer_inputs_preserved': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
