"""Run the complete retained borrowed controls on explicit predecessor metadata.

The metadata is a whole pinned historical buffer, placed only in a separately
named fixture. The original receipt remains unchanged. Physical files retain their
capture rows. Existing bridge/generation fixtures and their original tests run
unchanged; no native or product qualification is transferred.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import tempfile

from tools import hia_common_operator_successor as current
from tests import hia_background_bridge_predecessor_controls as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_common_operator_predecessor_controls.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()


def fixture_inputs(read):
    metadata = read(current.METADATA)
    operator = current.metadata_operator(metadata)
    old_metadata = current.operator.metadata_retained(operator)
    current.checked_receipt(read(current.RECEIPT_PATH))
    current.require(current.pin(old_metadata) == current.operator.retained.CURRENT_METADATA,
                    'complete retained u64 metadata differs')
    return {current.METADATA: old_metadata}


def run(root=ROOT, *, suite='borrowed'):
    current.require(suite == 'borrowed', 'only the unchanged complete eight-method suite is selected')
    sources = (SELF, previous.SELF, current.SELF, current.METADATA, current.RECEIPT_PATH)
    with current.custody(root, sources=sources) as captured:
        current.require(captured[SELF][0] == EXECUTED_SOURCE
                        and captured[previous.SELF][0] == previous.EXECUTED_SOURCE,
                        'complete predecessor fixture owner differs')
        inputs = fixture_inputs(lambda name: captured[name][0])
        with tempfile.TemporaryDirectory(prefix='hia-common-operator-predecessor-') as directory:
            fixture = Path(directory) / 'source'
            shutil.copytree(root, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
            for name, raw in inputs.items():
                path = fixture / name
                path.chmod(path.stat().st_mode | 0o200)
                path.write_bytes(raw)
            result = previous.run(fixture, suite=suite)
            current.require(result['tests'] == 8 and all(result[key] == 0 for key in ('failures', 'errors', 'skips')),
                            'complete original borrowed assertion inventory differs')
        return dict(result, common_operator_fixture_inputs={name: dict(zip(('bytes', 'sha256'), current.pin(raw)))
                    for name, raw in inputs.items()}, current_physical_capture_rewritten=False,
                    native_execution_claimed=False, whole_cold_qualified=False,
                    whole_native_delivery_qualified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('borrowed',), required=True)
    args = parser.parse_args()
    print(json.dumps(run(suite=args.suite), sort_keys=True))


if __name__ == '__main__':
    main()
