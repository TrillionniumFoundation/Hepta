"""Build the finite HIA A64 scalar lowerer from a matching cold compiler.

The unchanged common builder admits the complete current-source cold report.
The Linux x86-64 image resolves original scalar SSA names and emits complete
A64 text. Core admission and packet marshalling remain hosted; this is not
an ARM-hosted compiler or a whole-backend selfhost qualification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import build as build_candidate


def build(output: Path, compiler: Path, cold_report: Path) -> Path:
    return build_candidate(output, compiler, cold_report, candidate="arm64-scalar-lowering")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    path = build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve())
    print(json.dumps({"status": "NATIVE_CANDIDATE_BUILT", "manifest": str(path)}))


if __name__ == "__main__":
    main()
