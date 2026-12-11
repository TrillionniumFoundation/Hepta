"""Bind final physical current graphs to complete actual native replays."""
from __future__ import annotations
import gzip
from pathlib import Path
from tools import hia_prepare_compiler_release_successor as products

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_physical_evidence.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
REPORT = "docs/hia_prepare_compiler_release_evidence/physical-current-graphs.json.gz"
REPORT_PIN = {"bytes": 97163, "sha256": "a5f1afda140657ad32843eb207d82128384534317aa3438362d5bedec976aed0"}
EXPANDED_PIN = {"bytes": 760604, "sha256": "90daef3b9e506cc9bc03508426197161078808186bb4aa96da2944901bcd0f4f"}
OBSERVER = "tools/verify_hia_current_prepare_products.py"
OBSERVER_PIN = {"bytes": 7943, "sha256": "03468675f76f338ea91a4c1f8b76089a245085df90e3296f6d1de81923aa887b"}
RECORDED_SOURCE = "/home/qq/hia-current-prepare-binding-v2-873998/source/"
SOURCE_STATE = {"commit": "ed03c94f5bc27447847601f2199edca14b6c48a2",
                "tree": "3041eebbaed859c775f6fec61f54f6faa7533a9e"}
SOURCES = (SELF, REPORT, OBSERVER)
_REPORT_BYTES = gzip.decompress((ROOT / REPORT).read_bytes())
_REPORT_VALUE = products.json.loads(_REPORT_BYTES)


def checked_record(read=None):
    read = products.default_read if read is None else read
    require, pin = products.require, products.pin
    require(read(SELF) == EXECUTED_SOURCE, "executing physical evidence author differs")
    packed = read(REPORT)
    require(pin(packed) == REPORT_PIN, "complete physical compressed evidence differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN and raw == _REPORT_BYTES
            and products.canonical(_REPORT_VALUE) == raw, "complete physical evidence or loaded data differs")
    record = _REPORT_VALUE
    require(record["schema"] == "hepta.hia.current-prepare-production-graph-replay.v1"
            and record["scope"] == "COMPLETE_CURRENT_PHYSICAL_COMPONENT_CONSTRUCTION"
            and record["source_before"] == record["source_after"] == SOURCE_STATE,
            "complete actual physical construction scope differs")
    for name in ("passed", "complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                 "complete_source_author_inverses_verified"):
        require(record[name] is True, "physical current replay did not pass: " + name)
    for name in ("source_modified", "historical_source_substitutions", "historical_qualification_transferred",
                 "whole_cold_qualified", "whole_release_qualified", "same_installation_qualified",
                 "native_recipe_qualification_claimed"):
        require(record[name] is False, "physical component scope broadened: " + name)
    require(record["inputs"] == {"compiler": products.COMPILER_PIN, "source_builder": products.BUILDER_PIN,
                                 "seed_report": products.SEED_PIN}
            and record["construction_evidence"] == {"compressed": products.REPORT_PIN,
                                                     "expanded": products.EXPANDED_PIN},
            "complete native construction provenance differs")
    require(pin(read(OBSERVER)) == record["observer"] == OBSERVER_PIN
            and pin(read(products.OBSERVER)) == record["current_constructor"] == products.OBSERVER_PIN
            and pin(read(products.RETAINED_OBSERVER)) == record["retained_constructor"] == products.RETAINED_OBSERVER_PIN,
            "complete actual physical graph authors differ")
    require(record["budget_seconds"] == 1830 and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830 and len(record["native_calls"]) == 104,
            "complete bounded physical native-call domain differs")
    for ordinal, call in enumerate(record["native_calls"]):
        require(call["ordinal"] == ordinal and call["returncode"] == 0 and call["stderr"] == pin(b"")
                and call["sealed_memfd"] is True and call["environment"] == {"PATH": ""}
                and call["per_call_limit_seconds"] == 120 and 0 <= call["elapsed_seconds"] < 120,
                "an actual physical graph native receipt differs")
    old, construction = products.predecessors(read)
    require(record["source_edges"] == {name: {"current": pin(read(name)),
                "historical_predecessor": pin(old[name])} for name in products.NATIVE_PATHS},
            "complete six physical graph source edges differ")
    shapes = {"generation_prepare": (768, 246), "generation_sidecar": (1250, 392)}
    require(set(record["strict_replays"]) == set(shapes), "both physical current graphs are required")
    for stage, (nodes, comparisons) in shapes.items():
        rows = record["strict_replays"][stage]
        graph_name = "examples/hia_bootstrap/release_stage_" + stage + ".hiastd"
        require(len(rows) == 2 and rows[0] == rows[1], "independent complete physical replays differ")
        for row in rows:
            require(row["graph"] == pin(read(graph_name)) and row["nodes"] == nodes
                    and row["original_publications"] == 1 and len(row["comparisons"]) == comparisons
                    and all(x["matched"] is True and x["left"] == x["right"] for x in row["comparisons"])
                    and row["literal_edits"] == [] and row["native_recipe_qualification_claimed"] is False
                    and row["publications"] == construction["strict_replays"][stage][0]["publications"],
                    "complete actual graph, comparisons or publication differs")
    captures = {name.removeprefix(RECORDED_SOURCE): row for name, row in record["input_captures"].items()
                if name.startswith(RECORDED_SOURCE)}
    require(len(captures) == 162 and set(products.NATIVE_PATHS) <= set(captures),
            "complete 162-source physical construction domain differs")
    for name, row in captures.items():
        require(pin(read(name)) == {"bytes": row["bytes"], "sha256": row["sha256"]}
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "actual complete physical construction input differs: " + name)
    return record
