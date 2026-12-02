"""Copy the two explicitly selected machine-proof sources into private tests.

The original manifests and native images stay selected. A copied Python package
has installed-package resource paths, so its selected HIA source bytes must be
present there before an actual proof can reach the intended identity control.
"""
from hashlib import sha256
import json
import os
from pathlib import Path

MACHINE_PROOF_SOURCES = (
    ("HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST",
     "examples/hia_bootstrap/safe_core_x64_decode.hepta",
     "hepta.hia.safe-core-x64-decode-native.v1"),
    ("HEPTA_HIA_CNF_MANIFEST", "examples/hia_bootstrap/cnf.hepta",
     "hepta.hia.cnf-native.v1"),
)


def copy_selected_machine_proof_sources(source_root, package):
    """Retain exact source/manifest binding for the current two-image workflow."""
    records = []
    for selector, relative, schema in MACHINE_PROOF_SOURCES:
        selected = os.environ.get(selector)
        if selected is None:
            continue
        manifest_path = Path(selected)
        manifest_bytes = manifest_path.read_bytes()
        manifest = json.loads(manifest_bytes)
        source = Path(source_root) / relative
        raw = source.read_bytes()
        digest = sha256(raw).hexdigest()
        if manifest.get("schema") != schema or manifest.get("source_sha256") != digest:
            raise AssertionError("selected native proof fixture source differs from its manifest")
        destination = Path(package) / "_data" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if destination.read_bytes() != raw:
                raise AssertionError("private proof fixture already contains different source bytes")
        else:
            with destination.open("xb") as stream:
                stream.write(raw)
        if destination.read_bytes() != raw:
            raise AssertionError("complete native proof fixture copy did not read back")
        if manifest_path.read_bytes() != manifest_bytes:
            raise AssertionError("selected native proof manifest changed during fixture creation")
        records.append({"selector": selector, "source": relative,
                        "bytes": len(raw), "sha256": digest})
    return records
