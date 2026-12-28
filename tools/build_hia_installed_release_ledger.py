"""Build the installed-release ledger from matching source-complete cold HIA.

Admission uses the common cold compiler contract. Compilation does not select
an installed Worker, recover an unknown owner, or transfer historical native
qualification to the new image. Run both finite qualification tools separately.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_installed_release_ledger_protocol import SOURCE_NAME
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_contract import PROFILE


def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None) -> Path:
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError("native source-builder manifest and SHA256 must be selected together")
    compiler_bytes = compiler.read_bytes()
    cold_bytes = cold_report.read_bytes()
    sources = admit_cold_build(compiler_bytes, cold_bytes)
    source_path = ROOT / SOURCE_NAME
    source = source_path.read_bytes()
    if sources.get(SOURCE_NAME) != sha256(source).hexdigest():
        raise ValueError("installed-release ledger differs from admitted cold source")
    if output.exists():
        raise ValueError("installed-release ledger output must be a new directory")
    native = None
    if source_builder_manifest is not None:
        from tools.hia_installed_release_build import IMAGE, LedgerBuild
        native = LedgerBuild(source_builder_manifest, source_builder_manifest_sha256,
                             compiler_bytes, cold_bytes, sources)
    output.mkdir(mode=0o700)
    if native is None:
        from tools.qualify_hia_selfhost import compile_stage
        image, receipt = compile_stage(output, "installed-release-ledger", compiler, source)
        image_bytes = image.read_bytes()
    else:
        image = output / IMAGE
        image_bytes = native.compile(output, compiler_bytes, source)
        receipt = native.receipt
    image_digest = sha256(image_bytes).hexdigest()

    def recheck():
        if (source_path.read_bytes() != source or compiler.read_bytes() != compiler_bytes
                or cold_report.read_bytes() != cold_bytes or current_sources() != sources
                or (native is None and image.read_bytes() != image_bytes)
                or receipt.get("produced_sha256") != image_digest):
            raise ValueError("installed-release ledger build inputs or output changed")
        if native is not None:
            native.check()

    recheck()
    manifest = {
        "schema": "hepta.hia.installed-release-ledger-native.v1",
        "source_sha256": sha256(source).hexdigest(),
        "image_path": image.name,
        "image_sha256": image_digest,
        "image_bytes": len(image_bytes),
        "compiler_sha256": sha256(compiler_bytes).hexdigest(),
    }
    report = {
        "schema": "hepta.hia.installed-release-ledger-build.v1",
        "status": "NATIVE_CANDIDATE_BUILT",
        "profile": PROFILE,
        "source_manifest": sources,
        "manifest": manifest,
        "cold_report_sha256": sha256(cold_bytes).hexdigest(),
        "native_compile_receipt": receipt,
        "matching_cold_source_admitted": True,
        "candidate_semantic_qualification": False,
        "historical_qualification_transferred": False,
        "journal_and_process_effect_adapters_hosted": True,
        "installed_worker_selection": False,
        "default_route_enabled": False,
        "unknown_owner_recovery_qualified": False,
        "whole_stack_rewritten_in_hia": False,
    }
    path = output / "manifest.json"
    if native is None:
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        (output / "build.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        from tools.build_hia_machine_encoding import _publish
        if native.manifest != manifest:
            raise ValueError("unexpected native ledger manifest identity")
        report.update(source_builder_manifest_sha256=source_builder_manifest_sha256,
                      python_compiler_children_started=0, runtime_manifest_generated_by_hia=True)
        serialized = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        _publish(output, {IMAGE: image_bytes, "build.json": serialized, "manifest.json": native.wire}, recheck)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-builder-manifest", type=Path)
    parser.add_argument("--source-builder-manifest-sha256")
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error("native source-builder manifest and SHA256 must be selected together")
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == "__main__":
    main()
