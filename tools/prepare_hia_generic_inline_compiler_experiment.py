"""Write an isolated manifest for the already observed generic-inline-compiler audit build."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hepta.hia_generic_inline_compiler_experiment import _pin, prepare_compiler_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if not output.is_absolute():
        parser.error('--output must be an explicit absolute new path')
    raw = prepare_compiler_manifest(args.build_root)
    with output.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if output.read_bytes() != raw:
        raise ValueError('new compiler manifest readback differs')
    print(json.dumps({'path': str(output), **_pin(raw), 'native_components_run': 0,
                      'target_executed': False}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
