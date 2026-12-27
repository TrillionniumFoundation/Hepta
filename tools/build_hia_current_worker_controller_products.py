"""Build one explicit current Core native MCP controller product."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.hia_current_worker_controller_products import (
    PRODUCTS, Capture, checked_pin, decode, build,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--input-sha256", required=True)
    args = parser.parse_args(argv)
    captured = Capture()
    raw = captured.read(args.input)
    import hashlib
    if hashlib.sha256(raw).hexdigest() != args.input_sha256:
        raise ValueError("explicit current controller request pin differs")
    request = decode(raw)
    if (type(request) is not dict or set(request) != {
            "schema", "output", "context", "compiler", "cold_report", "role", "dependencies"}
            or request["schema"] != "hepta.hia.current-native-worker-controller-build-request.v1"
            or request["role"] not in PRODUCTS):
        raise ValueError("closed current controller build request required")
    checked_pin(request["compiler"])
    checked_pin(request["cold_report"])
    try:
        result, receipt = build(request["output"], request["context"],
            request["compiler"], request["cold_report"], request["role"],
            dependencies=request["dependencies"])
    finally:
        captured.close()
    print(json.dumps({"status": result["status"], "role": result["role"],
                      "receipt": receipt}, sort_keys=True))


if __name__ == "__main__":
    main()
