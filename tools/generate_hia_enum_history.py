"""Retain the complete v7 enum component draft and original controls as data."""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
from tools.hia_retained_git_sources import capture, wire

COMMIT = '9edc26e5e1af676d639a956b95bd8268ebc9b9cd'
FIXTURE = 'tests/fixtures/hia_enum_draft_history_v1.json'
PATHS = (
    'docs/HIA_ENUM_WORKSPACE_V7.md',
    'examples/hia_bootstrap/core_enum_workspace.hepta',
    'examples/hia_bootstrap/core_enum_workspace_json.hepta',
    'examples/hia_bootstrap/core_enum_workspace_materializer.hepta',
    'hepta/hia_enum_workspace_json_native.py',
    'tests/hia_enum_workspace_cases.py',
    'tests/test_hia_enum_workspace_native.py',
    'tests/test_hia_enum_workspace_native_profile.py',
    'tests/fixtures/hia_enum_workspace_consumer.c',
    'tests/fixtures/hia_enum_workspace_source_successor_v1.json',
    'tools/build_hia_enum_workspace.py',
    'tools/generate_hia_enum_workspace.py',
    'tools/generate_hia_enum_workspace_json.py',
    'tools/generate_hia_enum_workspace_materializer.py',
    'tools/hia_enum_workspace_native_profile.py',
    'tools/hia_enum_workspace_source_successor.py',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = wire(capture(args.root, COMMIT, PATHS))
    target = args.root / FIXTURE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('complete original enum source domain differs')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    print(FIXTURE, len(raw), sha256(raw).hexdigest())
