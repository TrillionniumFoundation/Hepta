#!/usr/bin/env python3
"""Prepare a current compiler selection from existing normal build outputs.

This entry performs source/data validation and captures a manifest only. It
does not build another object, map code, call the compiler or execute a result.
The caller must bind the emitted manifest SHA256 explicitly when selecting it.
"""
from pathlib import Path
import argparse
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv=None):
    from hepta.hia_current_budgeted_core_compiler import prepare_compiler_manifest
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    raw = prepare_compiler_manifest(args.build_root)
    with args.output.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if args.output.read_bytes() != raw:
        raise ValueError('current compiler manifest readback differs')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
