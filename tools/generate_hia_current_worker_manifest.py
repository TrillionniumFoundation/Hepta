"""Create or check one explicit current native Worker manifest authoring output."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.generate_hia_current_worker_capsule_recipes import Capture, json_bytes
from tools.hia_current_worker_manifest import PROTOCOL, render, source_inventory, source_admission_scope

REPORT_SCHEMA = "hepta.hia.current-native-worker-manifest-authoring.v1"


def write_new(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            if count <= 0:
                raise OSError("incomplete generated output")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    capture = Capture()
    try:
        context_raw = capture.read(args.context)
        context = json_bytes(context_raw)
        source, table, spec, stats, generated = render(capture, context)
        products = {
            "source_current_worker_manifest.hepta": source.encode(),
            "current_worker_manifest_tables.hiastd": table,
            "HIA_CURRENT_WORKER_MANIFEST_RECORDS.json": (json.dumps(spec, sort_keys=True, indent=2) + "\n").encode(),
            "NATIVE_SOURCE_INVENTORY.hiastd": source_inventory(spec["sources"]),
        }
        products.update({Path(name).name: raw for name, raw in generated.items()})
        report = dict(schema=REPORT_SCHEMA, status="AUTHORED", protocol=PROTOCOL,
            source_admission_scope=source_admission_scope(),
            core=context["core"], context_sha256=sha256(context_raw).hexdigest(), stats=stats,
            products={name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                      for name, raw in products.items()},
            native_execution=False, complete_worker_authority=False,
            worker_release_qualified=False, installed_execution_qualified=False,
            request_recovery_qualified=False)
        products["REPORT.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        capture.close()
        target = args.output
        if not target.is_absolute() or target.parent.resolve(strict=True) != target.parent:
            raise ValueError("output needs an existing canonical absolute parent")
        if args.check:
            if target.resolve(strict=True) != target or not target.is_dir():
                raise ValueError("generated output directory differs")
            if {p.name for p in target.iterdir()} != set(products):
                raise ValueError("generated output member set differs")
            for name, raw in products.items():
                if capture.read(target / name) != raw:
                    raise ValueError("generated native manifest output differs: " + name)
        else:
            target.mkdir(mode=0o700)
            for name, raw in products.items():
                write_new(target / name, raw)
        capture.close()
        print(json.dumps({"status": "CHECKED" if args.check else "AUTHORED",
                          "protocol": PROTOCOL, "stats": stats}, sort_keys=True))
        return 0
    finally:
        capture.close()


if __name__ == "__main__":
    raise SystemExit(main())
