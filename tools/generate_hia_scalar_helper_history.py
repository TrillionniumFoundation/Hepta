"""Retain the complete scalar-helper draft and all original controls as data."""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
from tools.hia_retained_git_sources import capture, wire

COMMIT = 'dbeb7559c148af938892b84fa227f24ac223ccf2'
FIXTURE = 'tests/fixtures/hia_scalar_helper_draft_history_v1.json'
PATHS = (
    'examples/hia_bootstrap/scalar_helper_module_frontend.hepta',
    'examples/hia_bootstrap/scalar_helper_module_object.hepta',
    'hepta/hia_scalar_helper_module_frontend_native.py', 'hepta/hia_scalar_helper_modules.py',
    'hepta/hia_scalar_helper_native_frontend.py', 'hepta/hia_scalar_helper_native_packet.py',
    'tests/test_hia_scalar_helper_modules_native.py',
    'tests/test_hia_scalar_helper_native_frontend.py', 'tests/test_hia_scalar_helper_native_packet.py',
    'tests/test_hia_scalar_modules_native.py',
    'tools/build_hia_scalar_helper_module_frontend.py', 'tools/build_hia_scalar_helper_module_object.py',
    'tools/compile_hia_scalar_helper_modules.py', 'tools/compile_hia_scalar_helper_native_frontend.py',
    'tools/compile_hia_scalar_helper_native_packet.py',
    'tools/generate_hia_scalar_helper_module_frontend.py', 'tools/generate_hia_scalar_helper_module_object.py',
    'tools/hia_compiler_scalar_helper_workspace.py',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = wire(capture(args.root, COMMIT, PATHS))
    path = args.root / FIXTURE
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit('complete original scalar-helper history differs')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    print(FIXTURE, len(raw), sha256(raw).hexdigest())
