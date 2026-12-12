"""Select complete native relations for a new physical source generation.

The earlier 156-call and 104-call records remain exact historical records.
Their captured host inputs do not qualify a different host source generation.
This module verifies the six unchanged native source relations and records every
actual input difference before a separate complete physical replay is executed.
"""
from __future__ import annotations

import gzip
from pathlib import Path, PurePosixPath

from tools import hia_prepare_compiler_release_successor as products
from tools import hia_current_prepare_physical_evidence as retained_physical
from tools import hia_current_prepare_support_source as support

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_source_generation.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
OBSERVER = "tools/verify_hia_current_prepare_source_generation.py"
FREEZE = "docs/evidence/hia-nominal-complete-inputs-20261211/source-freeze.json"
FREEZE_PIN = {"bytes": 13219, "sha256": "f72101a68dfeb371b4b78829f180d1697d22261099122019f73170510ee3e906"}
CONTRACT = "tools/hia_selfhost_contract.py"
CONTRACT_PIN = {"bytes": 399812, "sha256": "d9727456b7f0abbb303cf1dc479fcc6cd518761b087599ec816e80cd1f642014"}
NATIVE_PATHS = tuple(products.NATIVE_PATHS)
SOURCES = tuple(dict.fromkeys((SELF, OBSERVER, FREEZE, CONTRACT,
                              *products.SOURCES, *retained_physical.SOURCES, *support.SOURCES)))
require, pin, canonical = products.require, products.pin, products.canonical


def default_read(name):
    return (ROOT / name).read_bytes()


def source_predecessors(read=None):
    """Verify all six native inverses without qualifying old host captures."""
    read = default_read if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing source-generation selector differs")
    reference = products.construction(read)
    actual = products.generated(read)
    require(all(read(name) == raw for name, raw in actual.items()),
            "complete current generated metadata/graph are not physical inputs")
    old = {name: products.admission.predecessor(name, read(name))
           for name in products.admission.NATIVE_PATHS}
    old[products.METADATA] = products.metadata_predecessor(actual[products.METADATA], reference)
    old[products.GRAPH] = products.transform_graph(
        actual[products.GRAPH], reference, actual[products.METADATA], inverse=True)
    require(set(old) == set(NATIVE_PATHS) and len(old) == 6,
            "complete current native relation domain differs")
    for name in products.admission.NATIVE_PATHS:
        require(old[name] != read(name) and products.admission.TRANSFORMS[name](old[name]) == read(name),
                "complete current native source inverse/replay differs: " + name)
    require(products.canonical(products.metadata_value(old[products.METADATA], reference)) ==
            actual[products.METADATA]
            and products.transform_graph(old[products.GRAPH], reference, actual[products.METADATA]) ==
                actual[products.GRAPH], "complete current metadata/graph forward replay differs")
    return old, reference


def _capture_comparison(read, record, prefix, expected_count):
    captures = {name.removeprefix(prefix): row for name, row in record["input_captures"].items()
                if name.startswith(prefix)}
    require(len(captures) == expected_count, "complete historical source reference domain differs")
    differences = {}
    for name, row in captures.items():
        path = PurePosixPath(name)
        require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
                "historical reference path is not canonical")
        recorded = {"bytes": row["bytes"], "sha256": row["sha256"]}
        require(len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "historical reference physical identity differs")
        actual = pin(read(name))
        if actual != recorded:
            differences[name] = {"historical_capture": recorded, "actual_current": actual}
    return {"complete_reference_captures": len(captures), "actual_differences": differences,
            "historical_host_qualification_transferred": False}


def capture_frozen_source_generation(read, report):
    """Capture frozen current producers and both complete earlier input domains."""
    require(read(SELF) == EXECUTED_SOURCE, "executing source-generation selector differs")
    raw = read(FREEZE)
    require(pin(raw) == FREEZE_PIN, "complete current nominal input freeze differs")
    freeze = products.json.loads(raw)
    require(freeze["schema"] == "hepta.hia.nominal-complete-input-freeze.v1"
            and freeze["whole_HIA_language_self_hosted"] is False
            and freeze["installed_package_qualified"] is False
            and freeze["matching_source_cold_qualified"] is False,
            "current producer freeze scope differs")
    domains = {}
    for field, count in (("production_files", 18), ("native_qualification_inputs", 57),
                         ("source_control_files", 4)):
        expected = freeze[field]
        require(type(expected) is dict and len(expected) == count,
                "complete current producer input domain differs: " + field)
        domains[field] = {}
        for name, identity in expected.items():
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
                    "current producer input path is not canonical")
            actual = pin(read(name))
            require(actual == identity, "complete current producer input differs: " + name)
            domains[field][name] = actual
    contract = pin(read(CONTRACT))
    require(contract == CONTRACT_PIN, "complete current selfhost contract differs")
    packed = read(retained_physical.REPORT)
    require(pin(packed) == retained_physical.REPORT_PIN, "historical physical reference differs")
    expanded = gzip.decompress(packed)
    require(pin(expanded) == retained_physical.EXPANDED_PIN
            and expanded == retained_physical._REPORT_BYTES
            and canonical(retained_physical._REPORT_VALUE) == expanded,
            "complete historical physical reference data differs")
    require(pin(read(retained_physical.OBSERVER)) == retained_physical.OBSERVER_PIN,
            "retained complete physical observer differs")
    reference = products.construction(read)
    report["source_generation"] = {
        "schema": "hepta.hia.current-prepare-source-generation-inputs.v1",
        "manifest": {"path": FREEZE, "identity": pin(raw)},
        "actual_current_inputs": domains,
        "selfhost_contract": {"path": CONTRACT, "identity": contract},
        "selector": {"path": SELF, "identity": pin(read(SELF))},
        "observer": {"path": OBSERVER, "identity": pin(read(OBSERVER))},
        "retained_physical_observer": {
            "path": retained_physical.OBSERVER, "identity": retained_physical.OBSERVER_PIN},
        "reference_comparisons": {
            "original_construction": _capture_comparison(read, reference, products.RECORDED_SOURCE, 158),
            "previous_physical_replay": _capture_comparison(
                read, retained_physical._REPORT_VALUE, retained_physical.RECORDED_SOURCE, 162)},
        "historical_records_requalified": False,
        "nominal_native_qualification_transferred": False,
        "nominal_source_controls_reexecuted": False,
        "historical_source_substitutions": False,
    }
    report["historical_reference_role"] = {
        "six_complete_native_source_predecessors": True,
        "expected_native_product_identity": True,
        "current_host_input_qualification": False,
        "current_physical_execution_qualification": False,
    }


def capture_source_generation(read, report):
    """Select actual current sources around the complete original freeze reader."""
    return support.capture_current_generation(read, report, capture_frozen_source_generation)

