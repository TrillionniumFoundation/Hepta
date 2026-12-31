"""Build one explicit current native job-control product under an external owner."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.hia_current_worker_controller_products import Capture, decode
from tools.hia_current_worker_job_products import build


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    captured = Capture()
    try:
        raw = captured.read(Path(args.input))
        if hashlib.sha256(raw).hexdigest() != args.input_sha256:
            raise ValueError("current-job native product request differs")
        value = decode(raw)
        if type(value) is not dict or set(value) != {
                "context", "compiler", "cold_report", "role", "dependencies"}:
            raise ValueError("closed explicit current-job product request required")
        result, receipt = build(args.output, value["context"], value["compiler"],
            value["cold_report"], value["role"], embedded=value["dependencies"])
    finally:
        captured.close()
    print(json.dumps({"status": result["status"], "profile": result["profile"],
                      "role": result["role"], "receipt": receipt}, sort_keys=True))


if __name__ == "__main__":
    main()
