"""Run unchanged original assertions on four explicit predecessor data files.

The complete physical current checkout is captured separately. No test body,
module globals or production source is rewritten in that checkout. The fixture
only exercises historical assertions; current native construction is separate.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools import hia_generation_composite_successor as composite
from tests.hia_current_caller_input_profile import Capture

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_generation_predecessor_controls.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINALS = {
    'tests/test_hia_borrowed_u64_bindings.py': (8, 5888, '7f2bfd58761a4f749692bcda351edefd46f0ae804a129e64dd645ade3f53e2d1'),
    'tests/test_hia_background_error_status.py': (15, 12254, 'cb3905619c2bf6572df3535f88afbcd32d02bec6021110e0aeffd5438a7d721f'),
    'tests/test_hia_background_rank_status.py': (12, 11017, 'ec9b161148b06dfa4a028d40e4169c9f0dd23d09d22ba99e9847d44103776520'),
    'tests/test_hia_ndu_binding_release_successor.py': (10, 7941, 'af33b9e15577d1a2f9ac2ed589f329ba50743271adf9b22c0247fc2bc3535dc4'),
    'tests/test_hia_current_native_source_profile.py': (11, 10139, 'b1204172e8f535b21a31b16200317f6a0f8fcff5f06acd26b8bf0e5b6ebadebc'),
}
require = composite.require


def run(root=ROOT, *, suite='all'):
    require(suite in ('all', 'borrowed'), 'unknown complete predecessor control suite')
    root = Path(root).resolve(strict=True)
    capture = Capture(root)
    require(capture.read(SELF) == EXECUTED_SOURCE, 'predecessor fixture differs from executing source')
    predecessors = composite.predecessors(capture.read)
    require(len(predecessors) == 4, 'complete generation predecessor domain differs')
    selected = (dict(ORIGINALS) if suite == 'all' else
                {name: value for name, value in ORIGINALS.items() if name.endswith('test_hia_borrowed_u64_bindings.py')})
    expected = sum(value[0] for value in selected.values())
    for name, (_, size, digest) in ORIGINALS.items():
        raw = capture.read(name)
        require((len(raw), sha256(raw).hexdigest()) == (size, digest),
                'complete original assertion source differs: ' + name)
    with tempfile.TemporaryDirectory(prefix='hia-generation-predecessor-') as directory:
        fixture = Path(directory) / 'source'
        shutil.copytree(root, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
        for name, raw in predecessors.items():
            path = fixture / name
            path.chmod(path.stat().st_mode | 0o200)
            path.write_bytes(raw)
        for name, (_, size, digest) in ORIGINALS.items():
            raw = (fixture / name).read_bytes()
            require((len(raw), sha256(raw).hexdigest()) == (size, digest),
                    'fixture changed an original assertion source: ' + name)
        modules = [name[:-3].replace('/', '.') for name in selected]
        code = ('import json,sys,unittest;sys.path.insert(0,' + repr(str(fixture)) + ');'
                's=unittest.defaultTestLoader.loadTestsFromNames(' + repr(modules) + ');'
                'assert s.countTestCases()==' + str(expected) + ';'
                'r=unittest.TextTestRunner(verbosity=2).run(s);'
                'assert r.testsRun==' + str(expected) + ' and r.wasSuccessful() and not r.skipped;'
                'print(json.dumps({"tests":r.testsRun,"failures":len(r.failures),"errors":len(r.errors),"skips":len(r.skipped)}))')
        process = subprocess.run([sys.executable, '-I', '-B', '-c', code], cwd=fixture,
                                 capture_output=True, timeout=110)
        sys.stderr.buffer.write(process.stderr)
        require(process.returncode == 0, 'unchanged predecessor assertion suite failed')
        observed = json.loads(process.stdout)
        require(observed == {'tests': expected, 'failures': 0, 'errors': 0, 'skips': 0},
                'predecessor fixture lost original assertions')
        for name in ORIGINALS:
            require((fixture / name).read_bytes() == capture.read(name),
                    'original assertion source changed at fixture terminal')
    capture.verify()
    return dict(observed, fixture_source_files=sorted(predecessors),
                physical_current_capture_rewritten=False, native_execution_claimed=False,
                whole_native_delivery_qualified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('all', 'borrowed'), required=True)
    args = parser.parse_args()
    print(json.dumps(run(suite=args.suite), sort_keys=True))


if __name__ == '__main__':
    main()
