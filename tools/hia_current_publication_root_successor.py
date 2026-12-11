"""Bind the three physical root sources to complete native construction evidence.

The retained source, graph assertions, and complete construction receipt remain
immutable. This author grants no cold, wheel, installed, or whole-release scope.
"""
from __future__ import annotations

import base64
from copy import deepcopy
import gzip
import json
from pathlib import Path

from tools import build_hia_current_publication_root as constructor
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_root_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
REPORT = "docs/hia_current_publication_root_evidence/candidate-construction.json.gz"
REPORT_PIN = {"bytes": 182763, "sha256": "d3306eaea291e3ec5de0d0a6c88418993ec8bd6f4924077bc17b8cbe03103278"}
EXPANDED_PIN = {"bytes": 1264124, "sha256": "8ef5d3b80bd531b3e514e655c48261e6ae1c59e33ae94df7407488dfbfb8eb48"}
FIXTURE = "tests/fixtures/hia_current_publication_root_predecessors.json.gz"
FIXTURE_PIN = {"bytes": 39780, "sha256": "090d52724c0d151190eaa82051f5b1b19849ecab3dd1519a226b3b8f794f3804"}
FIXTURE_EXPANDED_PIN = {"bytes": 224469, "sha256": "a0ee6d8dfb697c9b689936dcbe1d99d9292703b5b4acf24f83599eef9ff0c848"}
OBSERVER = constructor.SELF
OBSERVER_PIN = {"bytes": 20082, "sha256": "f2032457884bdc84e3cd24797f3da7ba843d235ba573881c94f73b7793e013c1"}
SOURCE_STATE = {"commit": "60e0b303f80b8fa05f9b096e4330dcde39591424",
                "tree": "e4418cb58cbe17e205541e6fedbcfb56e489cd4c"}
SOURCE_PREFIX = "/home/qq/hia-current-publication-root-873998/source-v2/"
CATALOG, CATALOG_SOURCE, GRAPH = constructor.CATALOG, constructor.CATALOG_SOURCE, constructor.GRAPH
NATIVE_PATHS = (CATALOG, CATALOG_SOURCE, GRAPH)
PRODUCT = "hia-generation-component-root.so"
PRODUCT_PIN = {"bytes": 12948240, "sha256": "2b01d82b0f137c7141cad9cea0f40c9f7f5850b9b9d0caeb84ee31e44fb87d96"}
GRAPH_PIN = {"bytes": 107716, "sha256": "e601730333f25d46ef0f51dea66a89fad5b32f88061ef1155554730ac55ca9ab"}
SOURCES = (SELF, REPORT, FIXTURE, OBSERVER, constructor.ENGINE, *NATIVE_PATHS)
require, pin, canonical = constructor.require, constructor.pin, constructor.canonical


def default_read(name):
    return (ROOT / name).read_bytes()


def checked_record(read=None):
    read = default_read if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing complete root successor source differs")
    packed = read(REPORT)
    require(pin(packed) == REPORT_PIN, "complete candidate construction evidence differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN, "complete expanded candidate evidence differs")
    record = json.loads(raw)
    require(canonical(record) == raw, "complete candidate evidence is not canonical")
    require(record["schema"] == "hepta.hia.current-publication-root-native-construction.v1"
            and record["scope"] == "CANDIDATE_CURRENT_ROOT_COMPONENT_CONSTRUCTION"
            and record["source_before"] == record["source_after"] == SOURCE_STATE,
            "complete candidate construction source or scope differs")
    for name in ("passed", "candidate_source_overrides_explicit", "complete_captured_inputs_unchanged",
                 "complete_current_graph_replays_identical", "complete_graph_inverse_verified"):
        require(record[name] is True, "candidate construction did not pass: " + name)
    for name in ("physical_current_root_qualified", "whole_cold_qualified", "whole_release_qualified",
                 "same_installation_qualified", "historical_qualification_transferred", "source_modified"):
        require(record[name] is False, "candidate construction scope broadened: " + name)
    require(record["observer"] == pin(read(OBSERVER)) == OBSERVER_PIN
            and record["retained_engine"] == pin(read(constructor.ENGINE)) == constructor.ENGINE_PIN,
            "complete candidate and retained observer sources differ")
    require(record["budget_seconds"] == 1830 and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830 and len(record["native_calls"]) == 308,
            "complete bounded native construction domain differs")
    for ordinal, row in enumerate(record["native_calls"]):
        require(row["ordinal"] == ordinal and row["returncode"] == 0 and row["stderr"] == pin(b"")
                and row["sealed_memfd"] is True and row["environment"] == {"PATH": ""}
                and row["per_call_limit_seconds"] == 120 and 0 <= row["elapsed_seconds"] < 120,
                "complete actual native call differs")
    require(record["original_node_count"] == 1867 and record["original_comparison_count"] == 578
            and record["original_publication_count"] == 1
            and record["candidate_graph"] == GRAPH_PIN
            and record["current_products"] == {PRODUCT: PRODUCT_PIN},
            "complete original graph or current product domain differs")
    require(record["typed_identity_subjects"] == {
                **constructor.engine.TARGETS["generation_root"], **constructor.ADDITIONAL_TARGETS}
            and len(record["typed_identity_subjects"]) == 26,
            "complete retained and added identity subjects differ")
    rows = record["strict_replays"]
    require(len(rows) == 2 and rows[0] == rows[1], "two complete strict root observations differ")
    for row in rows:
        require(row["graph"] == GRAPH_PIN and row["nodes"] == 1867 and row["original_publications"] == 1
                and row["publications"] == {PRODUCT: PRODUCT_PIN}
                and row["native_recipe_qualification_claimed"] is False and row["literal_edits"] == []
                and len(row["comparisons"]) == 578
                and all(x["matched"] is True and x["left"] == x["right"] for x in row["comparisons"]),
                "complete strict graph, comparisons or publication differs")
    require(record["discovery"]["graph"] == constructor.GRAPH_PIN
            and len(record["discovery"]["comparisons"]) == 578
            and len(record["discovery"]["literal_edits"]) == 26,
            "complete retained discovery graph domain differs")
    require(record["component_construction"]["report"] == constructor.INPUT_REPORT_PIN
            and record["component_construction"]["source"] == constructor.INPUT_SOURCE
            and record["component_construction"]["products"] == constructor.PRODUCTS
            and record["component_construction"]["historical_qualification_transferred"] is False
            and len(record["component_construction"]["matched_current_source_inputs"]) == 162,
            "complete external physical component construction differs")
    require(len(record["input_captures"]) == 465
            and sum(name.startswith(SOURCE_PREFIX) for name in record["input_captures"]) == 460,
            "complete candidate input domain differs")
    return record


def original_sources(read=None):
    read = default_read if read is None else read
    packed = read(FIXTURE)
    require(pin(packed) == FIXTURE_PIN, "complete root source predecessor fixture differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == FIXTURE_EXPANDED_PIN, "expanded root source predecessor fixture differs")
    value = json.loads(raw)
    require(canonical(value) == raw and set(value) == set(NATIVE_PATHS),
            "complete canonical three-source predecessor domain differs")
    return {name: base64.b64decode(encoded, validate=True) for name, encoded in value.items()}


def transform_graph(raw, record, *, inverse=False):
    publications, nodes = parse_graph(raw)
    require(encode_graph(publications, nodes) == raw and publications == 1 and len(nodes) == 1867
            and sum(op == 8 for op, h, a, p in nodes) == 578,
            "complete canonical root graph shape differs")
    require(pin(raw) == (GRAPH_PIN if inverse else constructor.GRAPH_PIN),
            "complete root graph endpoint differs")
    result = list(nodes)
    edits = record["discovery"]["literal_edits"]
    require(len({row["node"] for row in edits}) == 26, "identity edit nodes overlap")
    for row in edits:
        before, after = bytes.fromhex(row["before_hex"]), bytes.fromhex(row["after_hex"])
        old, new = (after, before) if inverse else (before, after)
        require(row["subject"] in constructor.EXPECTED_AFFECTED_SUBJECTS
                and len(old) == len(new) == (32 if row["field"] == "sha256" else 8)
                and old != new and nodes[row["node"]] == (12, row["handle"], (), old),
                "complete typed root identity literal differs")
        result[row["node"]] = (12, row["handle"], (), new)
    out = encode_graph(publications, result)
    require(pin(out) == (constructor.GRAPH_PIN if inverse else GRAPH_PIN),
            "complete transformed root graph differs")
    return out


def generated(read=None):
    read = default_read if read is None else read
    record, old = checked_record(read), original_sources(read)
    require(pin(old[CATALOG]) == constructor.CATALOG_PIN and pin(old[GRAPH]) == constructor.GRAPH_PIN
            and set(record["candidate_sources"]) == {CATALOG, CATALOG_SOURCE},
            "complete original root/catalog source identities differ")
    author = constructor.catalog_author
    original = author.parse(old[CATALOG])

    def render(value):
        return author.render_assembly(author.document(
            author._source_program(value["components"]), "generation_component_identity_catalog")).encode()

    require(canonical(original) == old[CATALOG] and render(original) == old[CATALOG_SOURCE],
            "complete original catalog author reproduction differs")
    current = deepcopy(original)
    for index, ident, name in ((2, 3, "hia-generation-prepare.so"),
                              (4, 5, "hia-generation-sidecar-component.so")):
        row = current["components"][index]
        require(row["id"] == ident and row["artifact"] == name and row["source_directory"] == "",
                "complete retained component catalog record differs")
        row.update(constructor.PRODUCTS[name])
    inverse = deepcopy(current)
    for index in (2, 4):
        for field in ("bytes", "sha256"):
            inverse["components"][index][field] = original["components"][index][field]
    require(inverse == original, "unrelated component catalog field changed")
    result = {CATALOG: canonical(current), CATALOG_SOURCE: render(current),
              GRAPH: transform_graph(old[GRAPH], record)}
    for name in (CATALOG, CATALOG_SOURCE):
        require(record["candidate_sources"][name] == {"before": pin(old[name]), "after": pin(result[name])},
                "complete native catalog construction endpoints differ")
    require(transform_graph(result[GRAPH], record, inverse=True) == old[GRAPH],
            "complete original root graph inverse differs")
    return result, old, record


def predecessors(read=None):
    read = default_read if read is None else read
    current, old, record = generated(read)
    require(all(read(name) == raw for name, raw in current.items()),
            "complete generated root sources are not the actual physical inputs")
    for absolute, row in record["input_captures"].items():
        if not absolute.startswith(SOURCE_PREFIX):
            continue
        name = absolute.removeprefix(SOURCE_PREFIX)
        require(name and not name.startswith("/") and ".." not in Path(name).parts,
                "bounded complete captured source name required")
        physical = read(name)
        comparison = old[name] if name in old else physical
        require(pin(comparison) == {key: row[key] for key in ("bytes", "sha256")}
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "complete recorded source input differs: " + name)
    for name, identity in record["component_construction"]["matched_current_source_inputs"].items():
        require(pin(read(name)) == identity, "actual external component source differs: " + name)
    return old, record


if __name__ == "__main__":
    before, record = predecessors()
    print(json.dumps({"passed": True, "source_relations": len(before),
                      "complete_original_source_inputs": 460, "candidate_native_calls": 308,
                      "native_execution_claimed": False, "whole_release_qualified": False}, sort_keys=True))
