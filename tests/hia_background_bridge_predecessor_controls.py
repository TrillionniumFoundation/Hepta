"""Run unchanged generation controls on complete named bridge predecessors.

The fixture is explicitly historical data. Current physical sources are captured
before and after; neither current production files nor original tests change.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from tests.hia_current_caller_input_profile import Capture
from tests import hia_generation_predecessor_controls as previous
from tools import hia_background_bridge_successor as bridge

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_background_bridge_predecessor_controls.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()


def run(root=ROOT, *, suite='all'):
    root = Path(root).resolve(strict=True)
    capture = Capture(root)
    bridge.require(capture.read(SELF) == EXECUTED_SOURCE, 'executing historical fixture source differs')
    profile = bridge.load_profile(root, read=capture.read)
    predecessors = bridge.predecessors(capture.read, profile=profile)
    bridge.require(len(predecessors) == 9, 'complete bridge predecessor input domain differs')
    with tempfile.TemporaryDirectory(prefix='hia-bridge-predecessor-') as directory:
        fixture = Path(directory) / 'source'
        shutil.copytree(root, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
        for name, raw in predecessors.items():
            path = fixture / name
            path.chmod(path.stat().st_mode | 0o200)
            path.write_bytes(raw)
        result = previous.run(fixture, suite=suite)
        bridge.require(result['tests'] == (8 if suite == 'borrowed' else 56)
                       and all(result[key] == 0 for key in ('failures', 'errors', 'skips')),
                       'complete original historical assertion inventory differs')
    capture.verify()
    return dict(result, bridge_fixture_inputs=sorted(predecessors),
                bridge_physical_capture_rewritten=False, bridge_native_execution_claimed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('all', 'borrowed'), required=True)
    args = parser.parse_args()
    print(json.dumps(run(suite=args.suite), sort_keys=True))


if __name__ == '__main__':
    main()
