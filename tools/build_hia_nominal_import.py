"""Build an explicitly selected HIA nominal importer with the W4 backend."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_five_result import BOOT, bootstrap_pair, digest
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost_cli import inspect_executable


PROFILES = {
    "task": {"schemas": ["hepta.hia.composite.v1", "hepta.hia.composite.v2"],
             "shape": "one cooperative task, owner+counter state, scalar result",
             "functions": 16, "blocks": 32, "cells": 512, "nodes": 32768},
    "enum": {"schemas": ["hepta.hia.composite.v1"],
             "shape": "one generic enum, 2..4 single-buffer variants, isolated match",
             "blocks": 32, "cells": 512, "nodes": 32768},
    "record": {"schemas": ["hepta.hia.composite.v1", "hepta.hia.composite.v3"],
               "shape": "one linear flat record, one scalar function",
               "fields": 8, "blocks": 32, "cells": 512, "nodes": 32768},
}


def capture(profile):
    if profile not in PROFILES:
        raise ValueError("unknown nominal profile")
    packers = (("task_cli_packer", "native_filter_packer") if profile == "task"
               else ("core_json_cli_packer",))
    modules = ("selfhost_five", profile + "_import", *packers)
    return {name: (BOOT / (name + ".hepta")).read_bytes() for name in modules}


def build(profile, output, compiler, cold_report):
    original = compiler.read_bytes()
    cold = cold_report.read_bytes()
    inventory = admit_cold_build(original, cold)
    sources = capture(profile)
    for key, raw in sources.items():
        if inventory.get("examples/hia_bootstrap/" + key + ".hepta") != digest(raw):
            raise ValueError("unqualified source " + key)
    executable = f"hia-import-{profile}-elf"
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        data, final, images = bootstrap_pair(Path(tmp), compiler, sources, profile + "_import", executable)
    if (compiler.read_bytes() != original or cold_report.read_bytes() != cold
            or current_sources() != inventory or sources != capture(profile)):
        raise ValueError("source changed during build")
    report = {
        "schema": "hepta.hia.nominal-import.v1", "target": "linux-x86_64",
        "base_compiler": digest(original), "cold": digest(cold),
        "sources": {k: digest(v) for k, v in sources.items()}, "images": images,
        "executable": inspect_executable(data), "profile": profile,
        "scope": PROFILES[profile], "output": "scalar ET_REL", "backend": digest(final),
        "fixed_point": ["W2", "W3", "W4"], "whole_compiler_correctness_proved": False,
        "default_compiler_changed": False, "runtime_python_required": False,
        "production_activated": False,
    }
    path = output / executable
    path.write_bytes(data)
    if path.read_bytes() != data:
        raise ValueError("importer readback")
    path.chmod(0o500)
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES), required=True)
    for key in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.profile, args.output, args.compiler, args.cold_report))
