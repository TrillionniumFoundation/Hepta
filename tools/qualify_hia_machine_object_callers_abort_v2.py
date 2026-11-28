"""Run the complete original Machine caller qualifier with a versioned abort observer."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.hia_machine_abort_observer import OwnedAbortObserver, snapshot
from tools import qualify_hia_machine_object_callers as original

ORIGINAL = ROOT / 'tools/qualify_hia_machine_object_callers.py'
ORIGINAL_SHA256 = '8c345d59cb08b126efc53a2f79cea238447081c249a05cb551a23b0f313aa131'


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--evidence', type=Path, required=True)
    selected, _ = parser.parse_known_args()
    directory = selected.evidence.resolve()
    if directory.exists():
        raise ValueError('abort observer evidence directory already exists')
    before = snapshot(ORIGINAL)
    if sha256(before[0]).hexdigest() != ORIGINAL_SHA256:
        raise ValueError('complete original Machine caller qualifier changed')
    report = {'schema': 'hepta.hia.machine-abort-observer-entry.v1', 'status': 'STARTED',
              'original_qualifier_sha256': ORIGINAL_SHA256,
              'original_argv': list(sys.argv), 'test_bodies_changed': False,
              'qualification_timeout_changed': False}
    observer = OwnedAbortObserver(ROOT, directory)
    try:
        with observer:
            result = original.main()
        if result != 0:
            raise ValueError('original complete caller qualifier failed')
        report['observer'] = observer.finish()
        report['status'] = 'PASS'
    except BaseException:
        report['status'] = 'FAIL'
        report['exception'] = traceback.format_exc()
    finally:
        try:
            report['original_qualifier_unchanged'] = snapshot(ORIGINAL) == before
            if not report['original_qualifier_unchanged']:
                report['status'] = 'FAIL'
        except BaseException:
            report['status'] = 'FAIL'
            report['final_source_error'] = traceback.format_exc()
        if directory.is_dir():
            path = directory / 'abort-observer.json'
            with path.open('x') as stream:
                stream.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
        else:
            report['status'] = 'FAIL'
            report['missing_original_evidence'] = True
        print(json.dumps(report, sort_keys=True), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
