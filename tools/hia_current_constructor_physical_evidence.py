"""Consume one newly recorded c6 run without changing historical evidence.

No old physical capture is projected into current bytes. This consumer is
closed until a complete, independently read back current report is published.
A component receipt is not authority to execute code or qualify a whole release.
"""
from __future__ import annotations
import gzip
from pathlib import Path
from tools import hia_current_constructor_component_replay as replay

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_physical_evidence.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
MANIFEST = "docs/hia_current_constructor_prepare_evidence/physical-manifest.json"
REPORT = "docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz"
# Filled only after the one real current-source run and full byte readback.
MANIFEST_PIN = {"bytes": 1121, "sha256": "1f3ce62efdd72d2ebe068652109866f52be0eb04bbf9bef979ca64ebbb6b5a9e"}
OBSERVER = replay.OBSERVER
SOURCES = (SELF, MANIFEST, REPORT, OBSERVER, replay.SELF)
require, pin, canonical = replay.require, replay.pin, replay.canonical
_manifest_path = ROOT / MANIFEST
_manifest_raw = _manifest_path.read_bytes() if _manifest_path.is_file() else b""
_manifest = replay.json.loads(_manifest_raw) if _manifest_raw else None
REPORT_PIN = _manifest["compressed"] if _manifest is not None else None
EXPANDED_PIN = _manifest["expanded"] if _manifest is not None else None
SOURCE_STATE = _manifest["source"] if _manifest is not None else None
SOURCE_CAPTURE_COUNT = _manifest["source_capture_count"] if _manifest is not None else 0
_REPORT_BYTES = gzip.decompress((ROOT / REPORT).read_bytes()) if _manifest is not None else b""
_REPORT_VALUE = replay.json.loads(_REPORT_BYTES) if _REPORT_BYTES else None


def checked_record(read=None, *, _author_memo=None):
    read = (lambda name: (ROOT / name).read_bytes()) if read is None else read
    require(MANIFEST_PIN is not None and _manifest is not None,
            "new complete c6 physical evidence has not been admitted")
    require(read(SELF) == EXECUTED_SOURCE
            and pin(read(MANIFEST)) == MANIFEST_PIN
            and read(MANIFEST) == _manifest_raw
            and canonical(_manifest) == _manifest_raw,
            "complete c6 evidence manifest or actual consumer differs")
    require(set(_manifest) == {"schema", "source", "compressed", "expanded",
        "source_capture_count", "products", "ordered_native_calls",
        "strict_graph_replays", "whole_release_qualified", "historical_qualification_transferred"}
        and _manifest["schema"] == "hepta.hia.current-constructor-physical-evidence-manifest.v1"
        and _manifest["products"] == replay.PRODUCTS
        and _manifest["ordered_native_calls"] == 368
        and _manifest["strict_graph_replays"] == 6
        and _manifest["whole_release_qualified"] is False
        and _manifest["historical_qualification_transferred"] is False,
        "complete c6 physical evidence scope differs")
    packed = read(REPORT)
    raw = gzip.decompress(packed)
    require(pin(packed) == REPORT_PIN and pin(raw) == EXPANDED_PIN
            and raw == _REPORT_BYTES and canonical(_REPORT_VALUE) == raw,
            "complete current physical report or loaded record differs")
    record = _REPORT_VALUE
    require(record["schema"] == replay.SCHEMA and record["scope"] == replay.SCOPE
            and record["passed"] is True
            and record["source_before"] == record["source_after"] == SOURCE_STATE,
            "complete current recorded construction source differs")
    require(all(record[name] is False for name in replay.FALSE_CLAIMS)
            and record["candidate_source_overrides"] == {}
            and all(record[name] is True for name in ("component_inputs_rebuilt",
                "complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                "complete_source_author_inverses_verified")),
            "current component evidence broadened its qualification")
    inputs = replay.RootInputs(read, _author_memo=_author_memo)
    require(record["source_binding"] == inputs.record()
            and record["observer"] == pin(inputs.read(OBSERVER))
            and record["binding"] == pin(inputs.read(replay.SELF))
            and record["retained_constructor"] == replay.ENGINE_PIN
            and record["component_constructor"] == replay.COMPONENT_CONSTRUCTOR_PIN,
            "complete current source author or construction binding differs")
    replay.check_provenance(record["input_provenance"], record["inputs"],
        native_contract=inputs.source_generation["source_generation"]["native_contract"])
    require(set(record["strict_replays"]) == set(replay.STAGES),
            "every current component stage is required")
    for stage in replay.STAGES:
        rows = record["strict_replays"][stage]
        require(len(rows) == 2 and rows[0] == rows[1],
                "both complete actual strict reconstructions are required")
        for row in rows:
            inputs.check_observation(stage, row)
    require(record["current_products"] == replay.PRODUCTS
            and record["budget_seconds"] == 1830 and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830,
            "complete actual product inventory or original deadline differs")
    inputs.check_native_calls(record["native_calls"])
    source_root = Path(record["source_root"])
    captures = {Path(name).relative_to(source_root).as_posix(): row
                for name, row in record["input_captures"].items()
                if Path(name).is_relative_to(source_root)}
    require(len(captures) == SOURCE_CAPTURE_COUNT
            and set(captures) == set(record["source_inputs"])
            and set(inputs.captures) <= set(captures),
            "complete current source capture inventory differs")
    for name, row in captures.items():
        require(pin(inputs.read(name)) == record["source_inputs"][name]
                == {key: row[key] for key in ("bytes", "sha256")}
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "actual source differs from the newly recorded physical input: " + name)
    expected_readback = {
        "schema": "hepta.hia.current-constructor-complete-call-readback.v1",
        "ordered_calls": 368, "strict_graph_replays": 6,
        "comparisons": 2 * sum(value[1] for value in replay.SHAPES.values()),
        "all_image_argument_input_output_bytes_checked": True,
        "all_original_graph_operations_and_comparisons_replayed": True,
        "native_calls_executed_by_readback": 0, "execution_authority_granted": False}
    require(record["consumption"] == {
        "schema": "hepta.hia.current-constructor-component-consumption.v1",
        "source": SOURCE_STATE, "products": replay.PRODUCTS,
        "complete_physical_component_evidence_checked": True,
        "readback": expected_readback, "whole_release_qualified": False,
        "production_activated": False, "serialized_evidence_is_execution_authority": False},
        "complete independent call-byte readback is missing")
    inputs.verify()
    return record
