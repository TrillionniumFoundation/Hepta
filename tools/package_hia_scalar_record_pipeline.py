"""Pin existing, same-cold native owners for the explicit scalar record path.

This data-only packager compiles/loads/executes no image. First build the five
owner manifests and the existing four-stage pipeline with their original
qualified-cold builders. The resulting operator SHA is independent input to
the runtime wrapper; creating this manifest grants no new qualification.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
import os

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))


def package(output, *, compiler, cold_report, pipeline, selectors):
    from hepta import hia_core_api
    from hepta import hia_scalar_record_pipeline_source as source
    from hepta.hia_program_selfhost import _path, _read, _OutputDirectory
    source._unselected(); source._source_root(ROOT); source.primitive._pipeline(ROOT)
    output = _path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("operator manifest must be a new ordinary file")
    selectors = {role: str(_path(path)) for role, path in selectors.items()}
    compiler, cold_report, pipeline = map(_path, (compiler, cold_report, pipeline))
    snapshots = {}; kinds = {}
    def read(path, kind):
        path = _path(path); key = str(path)
        item = _read(path, source.LIMITS[kind])
        if key in snapshots and (snapshots[key] != item or kinds[key] != kind):
            raise ValueError("repeated operator dependency changed or has conflicting roles")
        snapshots[key], kinds[key] = item, kind
        return item
    sources = source._graph(selectors, pipeline, compiler, cold_report, read)
    source._loaded_source_binding(ROOT, sources)
    value = {"schema": source.BUNDLE_SCHEMA, "profile": source.PROFILE, "target": source.TARGET,
        "source_root": str(ROOT), "compiler": str(compiler), "cold_report": str(cold_report),
        "selectors": selectors, "pipeline": str(pipeline), "source_manifest": sources,
        "files": [source._pin(snapshots[p], kinds[p]) for p in sorted(snapshots)]}
    raw = source.bounded_json_wire(value, source.MAX_BUNDLE)
    parent = _OutputDirectory(output.parent); own = None
    try:
        parent.check()
        with os.fdopen(os.open(output.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC,
                               0o600, dir_fd=parent.fd), "wb") as stream:
            info = os.fstat(stream.fileno()); own = (info.st_dev, info.st_ino)
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        parent.check()
        # Full runtime reader validates exactly the graph just packaged. This
        # is a separate host packaging operation, not a renewed compile budget.
        verified = source._bundle(output, source._sha(raw), time.monotonic() + 20)
        if (verified.manifest.raw != raw or verified.snapshots !=
                tuple(snapshots[p] for p in sorted(snapshots))):
            raise ValueError("operator graph changed while packaging")
        parent.check()
    except BaseException:
        # Trusted-local inode protection, not atomic conditional unlink against
        # an adversarial same-UID process or crash recovery.
        if own is not None:
            try:
                info = os.stat(output.name, dir_fd=parent.fd, follow_symlinks=False)
                if (info.st_dev, info.st_ino) == own:
                    os.unlink(output.name, dir_fd=parent.fd)
            except OSError:
                pass
        raise
    finally:
        parent.close()
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "compiler", "cold-report", "pipeline", "types", "helpers", "functions", "constructor", "outer"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = package(args.output, compiler=args.compiler, cold_report=args.cold_report,
        pipeline=args.pipeline, selectors={role: getattr(args, role) for role in
            ("types", "helpers", "functions", "constructor", "outer")})
    print(result)


if __name__ == "__main__":
    main()
