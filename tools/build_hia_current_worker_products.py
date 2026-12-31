"""Build explicit current Worker prerequisites without accepting historical binaries."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.hia_current_worker_products import build, ROLE_INPUTS

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--compiler-sha256", required=True)
    parser.add_argument("--cold-report", required=True, type=Path)
    parser.add_argument("--cold-report-sha256", required=True)
    parser.add_argument("--materials", required=True, type=Path)
    parser.add_argument("--materials-sha256", required=True)
    parser.add_argument("--role", action="append", required=True, choices=tuple(ROLE_INPUTS))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    report, receipt = build(args.output, args.compiler, args.compiler_sha256,
                            args.cold_report, args.cold_report_sha256,
                            args.materials, args.materials_sha256, args.role)
    print(json.dumps({"status": report["status"], "receipt": receipt,
                      "products": report["products"],
                      "worker_release_qualified": False}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
