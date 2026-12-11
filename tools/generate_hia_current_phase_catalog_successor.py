"""Materialize one complete original reader from its declared Git source."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_phase_catalog_successor as selected


def git(*arguments):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *arguments],
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'}, timeout=30)


def generate(*, write=False):
    path = ROOT / selected.FIXTURE
    if write:
        head = git('rev-parse', 'HEAD').decode().strip()
        for name in (selected.SELF, selected.AUTHOR, selected.TEST, selected.DOCUMENT,
                     selected.READER, selected.CONTROL):
            selected.require(git('show', head + ':' + name) == (ROOT / name).read_bytes(),
                             'commit complete phase consumer sources before authoring: ' + name)
        prior = git('show', selected.BASE_COMMIT + ':' + selected.READER)
    else:
        prior = path.read_bytes()
    actual = (ROOT / selected.READER).read_bytes()
    selected.require(selected.pin(prior) == selected.READER_PREDECESSOR
                     and selected.compose_reader(prior) == actual
                     and selected.reader_predecessor(actual) == prior,
                     'complete phase consumer source relation differs')
    if write:
        selected.require(not path.exists() or path.read_bytes() == prior,
                         'refuse replacing a different historical reader fixture')
        path.write_bytes(prior)
        path.chmod(0o644)
    return {'schema': selected.SCHEMA, 'status': selected.STATUS,
            'historical_fixture': {'path': selected.FIXTURE, 'bytes': len(prior),
                                   'sha256': selected.pin(prior)[1]},
            'current_reader': {'bytes': len(actual), 'sha256': selected.pin(actual)[1]},
            'native_execution_qualified': False, 'cold_qualified': False,
            'whole_native_delivery_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(write=args.write), sort_keys=True))


if __name__ == '__main__':
    main()
