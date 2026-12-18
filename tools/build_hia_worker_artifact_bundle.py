"""Pin the existing artifact store into a v4 worker capsule without executing it."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))


def bind_artifact_bundle(output, base_bundle, artifact_manifest):
    from hepta import hia_native_helpers as authority
    from hepta.hia_worker_artifact_bundle import (
        SCHEMA, OPERATIONS, ArtifactBundleInputs, MAX_ARTIFACT_MANIFEST_BYTES,
        production_paths,
    )
    target = Path(output).absolute()
    base_path = authority._path(os.fspath(Path(base_bundle).absolute()))
    artifact_path = authority._path(os.fspath(Path(artifact_manifest).absolute()))
    base = authority._read(base_path, authority.MAX_BUNDLE_BYTES)
    artifact = authority._read(artifact_path, MAX_ARTIFACT_MANIFEST_BYTES)
    build = authority._decode(artifact.raw)
    if type(build) is not dict or not authority._digest(build.get("executable_sha256")):
        raise ValueError("artifact build must declare its exact executable digest")
    runtime = {name: sha256(authority._read(path, authority.MAX_SOURCE_BYTES).raw).hexdigest()
               for name, path in sorted(production_paths().items())}
    record = {"schema": SCHEMA, "target": authority.TARGET, "abi": authority.ABI,
              "base_bundle": str(base.path), "base_bundle_sha256": sha256(base.raw).hexdigest(),
              "artifact_manifest": str(artifact.path),
              "artifact_manifest_sha256": sha256(artifact.raw).hexdigest(),
              "artifact_executable_sha256": build["executable_sha256"],
              "artifact_operations": list(OPERATIONS), "runtime_sha256": runtime}
    admitted = ArtifactBundleInputs(record, target.parent)
    raw = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()
    if len(raw) > authority.MAX_BUNDLE_BYTES:
        raise ValueError("artifact capsule exceeds the original worker bundle bound")
    admitted.check_files()
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
    captured = authority._read(target, authority.MAX_BUNDLE_BYTES)
    if captured.raw != raw:
        raise ValueError("published artifact capsule bytes changed")
    admitted.check_files()
    return target, sha256(raw).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-bundle", type=Path, required=True)
    parser.add_argument("--artifact-manifest", type=Path, required=True)
    args = parser.parse_args()
    path, pin = bind_artifact_bundle(args.output, args.base_bundle, args.artifact_manifest)
    print(json.dumps({"manifest": str(path), "sha256": pin,
                      "production_activated": False, "native_program_executed": False}))
