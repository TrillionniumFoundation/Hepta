"""Compare two independent ledger qualification and construction runs."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(*runs):
    observations = []
    for work in runs:
        raw = (work / 'report.json').read_bytes()
        report = json.loads(raw)
        cold = (work / 'cold1.json').read_bytes()
        cold_sha256 = sha256(cold).hexdigest()
        builder_sha256 = sha256((work / 'builder/build.json').read_bytes()).hexdigest()
        if (report['status'] != 'PASS' or report.pop('cold_report_sha256') != cold_sha256
                or report.pop('source_builder_manifest_sha256') != builder_sha256
                or json.loads(cold)['status'] != 'COLD_SELFHOST_REPLAY_PASS'):
            raise ValueError('incomplete or mismatched cold build')
        for key, group in report['qualification']['groups'].items():
            if group.pop('result_sha256') != sha256((work / key / 'RESULT.json').read_bytes()).hexdigest():
                raise ValueError('qualification evidence changed')
        observations.append({'report_sha256': sha256(raw).hexdigest(), 'cold_sha256': cold_sha256,
                             'builder_sha256': builder_sha256, 'cold_elapsed_ns': report.pop('cold_elapsed_ns')})
        if len(observations) == 1:
            reference = report
        elif reference != report:
            raise ValueError('different product, refusal or test evidence')
    if (len(observations) != 2 or observations[0]['cold_sha256'] == observations[1]['cold_sha256']
            or observations[0]['builder_sha256'] == observations[1]['builder_sha256']):
        raise ValueError('two independent cold and builder receipts required')
    print(json.dumps({'schema': 'hepta.hia.installed-ledger-native-replay.v1',
                      'status': 'PASS', 'runs': observations}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
