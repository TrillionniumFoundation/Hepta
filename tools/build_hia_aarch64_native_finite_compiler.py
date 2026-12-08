"""Construct a fresh development bootstrap and native A64-output compiler.

This executes the original B0 -> B1 -> B2 -> B3 construction. It is deliberately
not the original full cold qualification and creates no fabricated cold report.
The complete source and all native construction receipts remain in the output.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.qualify_hia_selfhost import build_seed, compile_stage
from tools.build_hia_selfhost_aarch64 import build_development
from tools.hia_aarch64_native_finite_inputs import canonical, current_sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    report = {"schema": "hepta.hia.aarch64-native-finite-bootstrap.v1", "passed": False,
              "scope": "DEVELOPMENT_CONSTRUCTION_ONLY", "full_cold_qualified": False,
              "native_target_executed": False, "installed_release_qualified": False,
              "automatic_retries": 0, "stages": []}
    try:
        before = current_sources()
        source = (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        (output / "original-selfhost.hepta").write_bytes(source)
        report["source_sha256"] = sha256(source).hexdigest()
        (output / "source-before.json").write_bytes(canonical(before))
        previous, receipt = build_seed(output, source)
        report["seed"] = receipt
        images = []
        for label in ("B1", "B2", "B3"):
            previous, receipt = compile_stage(output, label, previous, source,
                image_format="seed-shared" if label == "B1" else "flat-x86-64",
                workspace_fill=0x5a if label == "B3" else 0)
            report["stages"].append(receipt)
            images.append(previous.read_bytes())
        if not images[0] == images[1] == images[2]:
            raise ValueError("original B1/B2/B3 fixed-point bytes differ")
        if any(r["forbidden_compiler_modules_loaded"] for r in report["stages"]):
            raise ValueError("a native successor imported a host compiler")
        bootstrap_sha = sha256(images[2]).hexdigest()
        manifest = build_development(output / "native-A64", previous,
                                     bootstrap_sha256=bootstrap_sha)
        if current_sources() != before or (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes() != source:
            raise ValueError("compiler construction source changed")
        raw = manifest.read_bytes()
        report.update(passed=True, source_inventory_equal=True,
                      bootstrap_sha256=bootstrap_sha, compiler_manifest=str(manifest),
                      compiler_manifest_sha256=sha256(raw).hexdigest())
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report["elapsed_ns"] = time.monotonic_ns() - started
    (output / "REPORT.json").write_bytes(canonical(report))
    print(json.dumps({key: report[key] for key in (
        "passed", "compiler_manifest", "compiler_manifest_sha256", "error") if key in report}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
