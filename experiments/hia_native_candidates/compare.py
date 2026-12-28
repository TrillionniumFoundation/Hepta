"""Re-admit the independent cold evidence and compare all stable runtime observations."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main(left, right):
    if left == right:
        raise ValueError('two independent directories required')
    runs = []
    for work in (left, right):
        files = {key: work / (key + '.json') for key in
                 ('cold1', 'matrix', 'controls', 'consumers', 'tests', 'bounds')}
        bodies = {key: json.loads(path.read_bytes()) for key, path in files.items()}
        gate = bodies.pop('cold1')
        matrix = bodies['matrix']
        tests = bodies['tests']
        roles = matrix['roles']
        if (gate['status'] != 'COLD_SELFHOST_REPLAY_PASS' or len(gate['checks']) != 11
                or not all(gate['checks'].values()) or gate['qualification_wall_limit_seconds'] != 180
                or gate['wall_elapsed_ns'] != matrix['cold_elapsed_ns']
                or pin(files['cold1']) != matrix['cold_report_sha256']
                or pin(work / 'builder/build.json') != matrix['source_builder_manifest_sha256']
                or pin(Path(__file__).with_name('original.json')) != matrix['reference_sha256']
                or pin(Path(__file__).with_name('bswap_reference.json')) != matrix['encoder_reference_sha256']
                or tests['sha256'] != {k: pin(files[k]) for k in ('matrix', 'controls', 'consumers')}
                or not all(body['status'] == 'PASS' for body in bodies.values())
                or len(roles) != 54 or set(roles) != set(bodies['consumers']['admissions_or_build_consumers'])
                or len(bodies['controls']['rejected']) != 34 or bodies['bounds']['requests'] != 383):
            raise ValueError('receipt identity or scope differs')
        for key, row in roles.items():
            for kind in ('ordinary', 'selected'):
                folder = work / kind / key
                path = folder / 'manifest.json'
                manifest = json.loads(path.read_bytes())
                if (pin(path) != row['manifest_sha256'] or pin(folder / manifest['image_path']) != row['image_sha256']
                        or manifest['source_sha256'] != row['source_sha256']):
                    raise ValueError('runtime product changed ' + key)
                if kind == 'selected':
                    folder /= 'native-source-builder'
                    proof = json.loads((folder / 'receipt.json').read_bytes())
                    if (pin(folder / 'manifest/stdout.bin') != row['manifest_sha256']
                            or pin(folder / 'source/stdout.bin') != row['wire_sha256']
                            or proof['source_builder_manifest_sha256'] != matrix['source_builder_manifest_sha256']):
                        raise ValueError('wrong native command provenance ' + key)
        runs.append({'digests': {key: pin(path) for key, path in files.items()},
                     'cold_elapsed_ns': matrix.pop('cold_elapsed_ns'),
                     'builder_record_sha256': matrix.pop('source_builder_manifest_sha256')})
        matrix.pop('cold_report_sha256')
        tests['sha256'].pop('matrix')
        if work == left:
            stable = bodies
        elif stable != bodies:
            raise ValueError('commands, products, controls, consumers or tests differ')
    if (runs[0]['builder_record_sha256'] == runs[1]['builder_record_sha256']
            or runs[0]['digests']['cold1'] == runs[1]['digests']['cold1']):
        raise ValueError('reused cold or builder receipt')
    print(json.dumps({'status': 'PASS', 'schema': 'hepta.hia.native-candidate-replay.v1',
                      'runs': runs, 'stable_sha256': sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
