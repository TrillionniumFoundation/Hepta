"""Cross-check two independent private run directories."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(left, right):
    if left == right:
        raise ValueError('need two distinct run directories')
    observations = []
    for folder in (left, right):
        cold, audit, tests = files = [folder / name for name in ('cold1.json', 'report.json', 'tests.json')]
        reports = [json.loads(p.read_bytes()) for p in files]
        fingerprints = {p.name: sha256(p.read_bytes()).hexdigest() for p in files}
        gate, result, counts = reports
        if (gate['status'] != 'COLD_SELFHOST_REPLAY_PASS' or not all(gate['checks'].values())
                or len(gate['checks']) != 11 or gate['qualification_wall_limit_seconds'] != 180
                or fingerprints['cold1.json'] != result['cold_report_sha256']
                or fingerprints['report.json'] != counts['report_sha256']
                or sha256((folder / 'selected/build.json').read_bytes()).hexdigest() != result['selected_receipt_sha256']
                or sha256((folder / 'builder/build.json').read_bytes()).hexdigest() != result['source_builder_manifest_sha256']
                or sha256((folder / 'ledger.json').read_bytes()).hexdigest() != counts['ledger_sha256']
                or result['status'] != 'PASS' or counts['status'] != 'PASS'):
            raise ValueError('cold gate or audit linkage')
        observations.append({'digests': fingerprints, 'cold_elapsed_ns': gate['wall_elapsed_ns'],
                             'builder_record_sha256': result.pop('source_builder_manifest_sha256')})
        result.pop('cold_elapsed_ns')
        result.pop('cold_report_sha256')
        result.pop('selected_receipt_sha256')
        counts.pop('report_sha256')
        reproducible = {'audit': result, 'consumers': counts}
        if folder == left:
            previous = reproducible
        elif reproducible != previous:
            raise ValueError('different products, envelopes, tests, refusals or native operation counts')
    if (observations[0]['builder_record_sha256'] == observations[1]['builder_record_sha256']
            or observations[0]['digests']['cold1.json'] == observations[1]['digests']['cold1.json']):
        raise ValueError('same cold evidence or builder record')
    print(json.dumps({'schema': 'hepta.hia.native-publisher-replay.v1', 'status': 'PASS',
                      'stable_digest': sha256(json.dumps(previous, sort_keys=True).encode()).hexdigest(),
                      'runs': observations}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*(Path(name).resolve(strict=True) for name in sys.argv[1:]))
