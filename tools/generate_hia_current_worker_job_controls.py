"""Author current native job-control policies from an explicit captured context."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.hia_current_worker_controller_products import Capture, decode
from tools.hia_current_worker_job_control import author


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--context-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    captured = Capture()
    try:
        raw = captured.read(Path(args.context))
        if hashlib.sha256(raw).hexdigest() != args.context_sha256:
            raise ValueError("current job-control context differs")
        result, receipt = author(args.output, decode(raw))
    finally:
        captured.close()
    print(json.dumps({"status": result["status"], "profile": result["profile"],
                      "receipt": receipt}, sort_keys=True))


if __name__ == "__main__":
    main()
