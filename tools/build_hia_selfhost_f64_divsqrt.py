"""Build the explicit finite-F64 div/sqrt native compiler from a matching cold B3.

Every component is compiled by the original native predecessor. Its HIA
packer builds the unchanged two-call adapter. The resulting compiler then
recompiles all three components and the unchanged classic source. It is a
new opt-in profile, never a substitute for the default or historical v95
compiler. A build receipt alone is not finite arithmetic qualification.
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

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost_f64_divsqrt as author
from tools.build_hia_selfhost_keyword_bundle import (
    SOURCE_PATHS as DEFAULT_SOURCE_PATHS, compile_components, pack_components,
    require_cold, TABLE_START, TABLE_END, TABLE_BYTES, table_bytes,
)
from tools.hia_finite_f64_divsqrt_contract import PROFILE, read_regular, snapshot
from tools.hia_selfhost_contract import PROFILE as PREDECESSOR_PROFILE
from tools.qualify_hia_selfhost import SOURCE as CLASSIC_SOURCE, compile_stage

SCHEMA = "hepta.hia.finite-f64-div-sqrt-native-bundle-build.v1"
STATUS = "NATIVE_FINITE_F64_DIV_SQRT_BUNDLE_BUILT_NOT_ARITHMETIC_QUALIFIED"


def digest(raw):
    return sha256(raw).hexdigest()


def build(output, compiler, cold_report):
    baseline, compiler_raw, cold_raw = require_cold(compiler, cold_report)
    before = snapshot()
    if any(before.get(path) != value for path, value in baseline.items()):
        raise ValueError("finite source capture differs from matching cold predecessor")
    component_sources = {key: read_regular(ROOT / path) for key, path in author.SOURCE_PATHS.items()}
    doc = author.document()
    inventory = author.source_inventory(doc)
    if render_assembly(doc).encode("utf-8") != component_sources["semantic"]:
        raise ValueError("finite semantic source differs from exact author")
    if any(author.SOURCE_PATHS[key] != DEFAULT_SOURCE_PATHS[key] for key in ("initializer", "packer")):
        raise ValueError("finite profile changed the original table/packer source paths")
    classic_raw = read_regular(CLASSIC_SOURCE)
    output = Path(output)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    images, receipts = compile_components(output, "B1-f64", compiler, component_sources)
    bundle, packing, inspection, frame_sha = pack_components(output, "B1-f64", images)
    successor, successor_receipts = compile_components(output, "B2-f64", bundle, component_sources)
    rebuilt, rebuilt_packing, rebuilt_inspection, rebuilt_frame_sha = pack_components(output, "B2-f64", successor)
    identical_components = {
        key: read_regular(images[key]) == read_regular(successor[key]) for key in images
    }
    if not all(identical_components.values()) or read_regular(bundle) != read_regular(rebuilt):
        raise ValueError("finite native successor failed exact component/bundle equality")
    classic, classic_receipt = compile_stage(output, "classic-from-f64", bundle, classic_raw)
    if read_regular(classic) != compiler_raw:
        raise ValueError("finite compiler changed unchanged-classic successor bytes")
    if (snapshot() != before or read_regular(compiler) != compiler_raw
            or read_regular(cold_report) != cold_raw or read_regular(CLASSIC_SOURCE) != classic_raw
            or any(read_regular(ROOT / author.SOURCE_PATHS[key]) != raw
                   for key, raw in component_sources.items())):
        raise ValueError("finite compiler input or source custody changed")
    record = {
        "schema": SCHEMA, "status": STATUS, "profile": PROFILE,
        "predecessor_profile": PREDECESSOR_PROFILE, "source_manifest": before,
        "cold_report_path": str(Path(cold_report).resolve()),
        "cold_report_sha256": digest(cold_raw),
        "bootstrap_compiler_path": str(Path(compiler).resolve()),
        "bootstrap_compiler_sha256": digest(compiler_raw),
        "semantic_inventory": inventory,
        "components": {
            key: {"source_path": author.SOURCE_PATHS[key],
                  "source_bytes": len(component_sources[key]),
                  "source_sha256": digest(component_sources[key]),
                  "image_path": images[key].name,
                  "image_bytes": len(read_regular(images[key])),
                  "image_sha256": digest(read_regular(images[key])),
                  "native_compile_receipt": receipts[key],
                  "successor_path": successor[key].name,
                  "successor_native_compile_receipt": successor_receipts[key],
                  "successor_image_identical": identical_components[key]} for key in images
        },
        "bundle_path": bundle.name, "bundle_sha256": digest(read_regular(bundle)),
        "bundle_bytes": len(read_regular(bundle)), "bundle_inspection": inspection,
        "native_packer_receipt": packing, "frame_sha256": frame_sha,
        "successor_bundle_path": rebuilt.name, "successor_bundle_identical": True,
        "successor_packer_receipt": rebuilt_packing,
        "successor_inspection": rebuilt_inspection, "successor_frame_sha256": rebuilt_frame_sha,
        "classic_source_sha256": digest(classic_raw),
        "classic_successor_path": classic.name,
        "classic_successor_identical": True, "classic_native_compile_receipt": classic_receipt,
        "table": {"start": TABLE_START, "end": TABLE_END, "bytes": TABLE_BYTES,
                  "expected_sha256": digest(table_bytes()), "old_record_count": 103,
                  "new_out_of_line_keywords": author.EXTRA_KEYWORDS},
        "selection": {"raw_three_buffer_abi": True, "hosted_json_selection": False,
                      "caller_supplied_keyword_table": False, "old_default_unchanged": True},
        "finite_arithmetic_qualified": False, "whole_hcsn_forward": False,
        "paired_evaluator_producer": False, "durable_phase_cost_receipt": False,
        "production_activated": False,
    }
    path = output / "build.json"
    with path.open("x") as stream:
        stream.write(json.dumps(record, sort_keys=True, indent=2) + "\n")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "compiler", "cold-report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve()))


if __name__ == "__main__":
    main()
