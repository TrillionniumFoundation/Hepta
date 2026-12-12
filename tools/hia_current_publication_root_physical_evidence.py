"""Consume an immutable six-graph run as bounded component evidence.

The record qualifies only its declared physical construction. Every source
capture must still match the actual current bytes. Later reader composition is
captured separately and receives no execution authority from this record.
"""
from __future__ import annotations

import gzip
from pathlib import Path

from tools import hia_current_publication_root_replay_binding as replay

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_root_physical_evidence.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
REPORT = "docs/hia_current_publication_root_evidence/physical-current-root-release.json.gz"
REPORT_PIN = {'bytes': 239602, 'sha256': '4d2818611d8dd80f5ff7171f6adee57fe84feddcd188f616fb57a288164914d9'}
EXPANDED_PIN = {'bytes': 1756675, 'sha256': '57c3f17e1f15db564299902ca8fc9de3c3870400dab25cc4d5ccaaaf7f28f238'}
SOURCE_STATE = {'commit': '82a38ce80ebd7660948c6d982f64cb131ecf26c6', 'tree': 'd21129a880ca0cb404f628a0990e0b6b02d897ac'}
SOURCE_CAPTURE_COUNT = 458
OBSERVER = replay.OBSERVER
SOURCES = (SELF, REPORT, OBSERVER, replay.SELF)
_REPORT_BYTES = gzip.decompress((ROOT / REPORT).read_bytes())
_REPORT_VALUE = replay.json.loads(_REPORT_BYTES)
require, pin, canonical = replay.require, replay.pin, replay.canonical


def checked_record(read=None):
    read = (lambda name: (ROOT / name).read_bytes()) if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing current physical evidence consumer differs")
    packed = read(REPORT)
    require(pin(packed) == REPORT_PIN, "complete current physical evidence archive differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN and raw == _REPORT_BYTES
            and canonical(_REPORT_VALUE) == raw,
            "complete current physical evidence or loaded record differs")
    record = _REPORT_VALUE
    require(record["schema"] == replay.SCHEMA and record["scope"] == replay.SCOPE
            and record["passed"] is True
            and record["source_before"] == record["source_after"] == SOURCE_STATE,
            "complete recorded construction source or scope differs")
    require(all(record[name] is False for name in replay.FALSE_CLAIMS)
            and record["candidate_source_overrides"] == {}
            and all(record[name] is True for name in ("component_inputs_rebuilt",
                "complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                "complete_source_author_inverses_verified")),
            "current physical component evidence broadened its scope")
    inputs = replay.RootInputs(read)
    require(record["source_binding"] == inputs.record()
            and record["observer"] == pin(inputs.read(OBSERVER))
            and record["binding"] == pin(inputs.read(replay.SELF))
            and record["retained_constructor"] == replay.release.previous.constructor.ENGINE_PIN
            and record["component_constructor"] == replay.COMPONENT_CONSTRUCTOR_PIN
            and record["inputs"] == {
                "compiler": replay.release.previous.constructor.engine.COMPILER_PIN,
                "source_builder": replay.release.previous.constructor.engine.BUILDER_PIN,
                "seed_report": replay.SEED_PIN},
            "complete recorded physical sources or native input identity differs")
    require(set(record["strict_replays"]) == set(replay.STAGES),
            "all three complete physical graph stages are required")
    for stage in replay.STAGES:
        rows = record["strict_replays"][stage]
        require(len(rows) == 2 and rows[0] == rows[1],
                "both complete recorded physical graph replays are required")
        for row in rows:
            inputs.check_observation(stage, row)
    require(record["current_products"] == replay.PRODUCTS
            and record["budget_seconds"] == 1830
            and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830,
            "recorded complete physical products or original caps differ")
    inputs.check_native_calls(record["native_calls"])
    for call in record["native_calls"]:
        require(0 <= call["elapsed_seconds"] < 120,
                "recorded native call exceeded its original cap")
    source_root = Path(record["source_root"])
    captures = {Path(name).relative_to(source_root).as_posix(): row
                for name, row in record["input_captures"].items()
                if Path(name).is_relative_to(source_root)}
    require(len(captures) == SOURCE_CAPTURE_COUNT and set(captures) == set(record["source_inputs"])
            and set(inputs.captures) <= set(captures),
            "complete recorded physical source capture domain differs")
    for name, row in captures.items():
        require(pin(inputs.read(name)) == record["source_inputs"][name]
                == {key: row[key] for key in ("bytes", "sha256")}
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "actual current bytes differ from the complete recorded physical capture: " + name)
    require(record["consumption"] == {
        "schema": "hepta.hia.current-publication-root-replay-consumption.v1",
        "source": SOURCE_STATE, "products": replay.PRODUCTS,
        "complete_physical_component_evidence_checked": True,
        "whole_release_qualified": False, "production_activated": False,
        "serialized_evidence_is_execution_authority": False},
        "complete recorded physical consumption differs")
    inputs.verify()
    return record
