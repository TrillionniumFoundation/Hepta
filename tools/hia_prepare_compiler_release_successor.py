"""Bind complete current prepare construction to six reversible source edges.

The first-admission metadata and all 768 original graph operations remain
recoverable. Actual current native sources and their recorded products are
checked independently; historical semantic qualifications are not transferred.
"""
from __future__ import annotations

from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path

from tools import generate_hia_prepare_compiler_admission as admission
from tools import hia_prepare_admission_release_successor as previous
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_prepare_compiler_release_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
REPORT = "docs/hia_prepare_compiler_release_evidence/native-construction.json.gz"
REPORT_PIN = {"bytes": 139651, "sha256": "53b916a51e35c18a9ffa28a0c160744ed4d75235a84649db1b29bf843bc7c4c8"}
EXPANDED_PIN = {"bytes": 1090999, "sha256": "dd1185210c82b055642523b359b52ffe2126735bf6fa1fe199d3f305504a57dd"}
OBSERVER = "tools/build_hia_current_prepare_products.py"
OBSERVER_PIN = {"bytes": 12990, "sha256": "b4c939816066a540de64710f3a2534e8cf43ea368832a9bbb76165fb4b17c4c1"}
RETAINED_OBSERVER = "tools/build_hia_current_generation_depots.py"
RETAINED_OBSERVER_PIN = {"bytes": 30108, "sha256": "26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7"}
RECORDED_SOURCE = "/home/qq/hia-current-generation-products-873998/source-3869d0beb/"
METADATA, GRAPH = previous.METADATA, previous.GRAPH
NATIVE_PATHS = (*admission.NATIVE_PATHS, METADATA, GRAPH)
PRODUCT = "hia-generation-prepare.so"
PRODUCT_PIN = {"bytes": 5649168, "sha256": "bf23e09352978ff7d5ba8d958efb1c834043be2f6bdbdca3605732599057f5aa"}
COMPILER_PIN = {"bytes": 646696, "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
BUILDER_PIN = {"bytes": 819827, "sha256": "a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb"}
SEED_PIN = {"bytes": 771867, "sha256": "56cd02fb9d93b36eefcf4a3e0bfa6a8d2179577f297be6330190125ddb0b6e2e"}
SOURCES = (SELF, REPORT, OBSERVER, RETAINED_OBSERVER, *NATIVE_PATHS,
           "tools/generate_hia_prepare_compiler_admission.py", previous.SELF)
_REPORT_BYTES = gzip.decompress((ROOT / REPORT).read_bytes())
_REPORT_VALUE = json.loads(_REPORT_BYTES)


def require(condition, message):
    if not condition:
        raise ValueError("current prepare production: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def default_read(name):
    return (ROOT / name).read_bytes()


def construction(read=None):
    read = default_read if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing complete author source differs")
    packed = read(REPORT)
    require(pin(packed) == REPORT_PIN, "complete compressed construction evidence differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN and raw == _REPORT_BYTES
            and canonical(_REPORT_VALUE) == raw,
            "complete canonical construction evidence or loaded data differs")
    record = _REPORT_VALUE
    require(record["schema"] == "hepta.hia.current-prepare-sidecar-native-construction.v1"
            and record["scope"] == "COMPLETE_CURRENT_COMPONENT_CONSTRUCTION",
            "complete construction schema or scope differs")
    for name in ("passed", "complete_captured_inputs_unchanged",
                 "two_current_constructions_identical", "complete_original_graph_inverses_verified"):
        require(record[name] is True, "complete native construction did not pass: " + name)
    for name in ("source_modified", "historical_source_substitutions",
                 "historical_qualification_transferred", "whole_cold_qualified",
                 "whole_release_qualified", "same_installation_qualified",
                 "native_recipe_qualification_claimed"):
        require(record[name] is False, "construction scope was broadened: " + name)
    require(record["source_before"] == record["source_after"]
            and record["inputs"] == {"compiler": COMPILER_PIN, "source_builder": BUILDER_PIN,
                                     "seed_report": SEED_PIN},
            "complete source or compiler/builder provenance differs")
    require(pin(read(OBSERVER)) == record["observer"] == OBSERVER_PIN
            and pin(read(RETAINED_OBSERVER)) == record["retained_observer"] == RETAINED_OBSERVER_PIN,
            "complete actual and retained construction authors differ")
    require(record["budget_seconds"] == 1830 and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830 and len(record["native_calls"]) == 156,
            "actual complete native execution domain differs")
    for ordinal, call in enumerate(record["native_calls"]):
        require(call["ordinal"] == ordinal and call["returncode"] == 0
                and call["stderr"] == pin(b"") and call["sealed_memfd"] is True
                and call["environment"] == {"PATH": ""}
                and call["per_call_limit_seconds"] == 120
                and 0 <= call["elapsed_seconds"] < 120,
                "an actual native call or bounded execution receipt differs")
    shapes = {"generation_prepare": (768, 246, PRODUCT),
              "generation_sidecar": (1250, 392, "hia-generation-sidecar-component.so")}
    require(set(record["strict_replays"]) == set(record["discovery"]) == set(shapes),
            "both complete native component graphs are required")
    for stage, (nodes, comparisons, product) in shapes.items():
        rows, discovery = record["strict_replays"][stage], record["discovery"][stage]
        require(len(rows) == 2 and rows[0] == rows[1], "independent complete graph replays differ")
        for row in rows:
            require(row["nodes"] == nodes and row["original_publications"] == 1
                    and len(row["comparisons"]) == comparisons
                    and all(x["matched"] is True and x["left"] == x["right"] for x in row["comparisons"])
                    and row["literal_edits"] == []
                    and row["native_recipe_qualification_claimed"] is False
                    and set(row["publications"]) == {product}
                    and row["publications"] == discovery["publications"],
                    "a strict complete graph comparison or publication differs")
    require(record["strict_replays"]["generation_prepare"][0]["publications"] == {PRODUCT: PRODUCT_PIN}
            and len(record["discovery"]["generation_prepare"]["literal_edits"]) == 19
            and record["discovery"]["generation_sidecar"]["literal_edits"] == [],
            "actual current prepare product or complete identity-edit domain differs")
    require(set(record["prepare_source_relations"]) == set(admission.NATIVE_PATHS),
            "complete four compiler-admission source edges are required")
    for name in admission.NATIVE_PATHS:
        current = read(name)
        old = admission.predecessor(name, current)
        require(old != current and admission.TRANSFORMS[name](old) == current
                and record["prepare_source_relations"][name] == {"before": pin(old), "after": pin(current)},
                "complete native source inverse/replay differs: " + name)
    return record


def metadata_value(old, record):
    require(pin(old) == previous.CONSTANTS["after"][METADATA],
            "complete first-admission metadata predecessor differs")
    return {
        "schema": "hepta.hia.prepare-compiler-admission-release-successor.v1",
        "scope": "actual complete current native component construction",
        "historical": {"path": METADATA, "identity": pin(old), "utf8": old.decode()},
        "native_construction": {"path": REPORT, "compressed": REPORT_PIN, "expanded": EXPANDED_PIN,
            "observer": {"path": OBSERVER, "identity": OBSERVER_PIN}, "source": record["source_before"]},
        "native_source_relations": record["prepare_source_relations"],
        "native_inputs": record["inputs"], "products": {PRODUCT: PRODUCT_PIN},
        "subjects": record["discovery"]["generation_prepare"]["subjects"],
        "original_graph": previous.CONSTANTS["after"][GRAPH],
        "original_graph_nodes": 768, "original_graph_comparisons": 246, "original_graph_publications": 1,
        "current_native_source_substitutions": False, "complete_native_graph_replays": 2,
        "native_construction_passed": True, "later_compiler_admission_migrated": True,
        "old_semantic_qualifications_transferred": False,
        "complete_generation_semantics_qualified": False, "whole_native_release_qualified": False,
    }


def metadata_predecessor(raw, record):
    if pin(raw) == previous.CONSTANTS["after"][METADATA]:
        return raw
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.prepare-compiler-admission-release-successor.v1",
            "current prepare production metadata schema differs")
    old = value["historical"]["utf8"].encode()
    require(canonical(metadata_value(old, record)) == raw,
            "complete current metadata inverse/replay differs")
    return old


def literal_changes(record, metadata):
    changes = deepcopy(record["discovery"]["generation_prepare"]["literal_edits"])
    old, new = previous.CONSTANTS["after"][METADATA], pin(metadata)
    changes.extend((
        {"node": 763, "handle": 516, "role": "metadata", "field": "sha256",
         "before_hex": old["sha256"], "after_hex": new["sha256"]},
        {"node": 766, "handle": 518, "role": "metadata", "field": "bytes",
         "before_hex": old["bytes"].to_bytes(8, "little").hex(),
         "after_hex": new["bytes"].to_bytes(8, "little").hex()},
    ))
    require(len(changes) == 21 and len({row["node"] for row in changes}) == 21,
            "complete current product and metadata literal domain differs")
    return changes


def transform_graph(raw, record, metadata, *, inverse=False):
    publications, nodes = parse_graph(raw)
    require(publications == 1 and len(nodes) == 768 and max(row[1] for row in nodes) == 521
            and sum(row[0] == 8 for row in nodes) == 246 and encode_graph(publications, nodes) == raw,
            "complete canonical prepare graph domain differs")
    if not inverse:
        require(pin(raw) == previous.CONSTANTS["after"][GRAPH],
                "complete first-admission prepare graph predecessor differs")
    result = list(nodes)
    for row in literal_changes(record, metadata):
        before, after = bytes.fromhex(row["before_hex"]), bytes.fromhex(row["after_hex"])
        old, new = (after, before) if inverse else (before, after)
        index, handle = row["node"], row["handle"]
        require(len(old) == len(new) and old != new and nodes[index] == (12, handle, (), old),
                "complete labelled literal differs: " + row["role"] + ":" + row["field"])
        result[index] = (12, handle, (), new)
    out = encode_graph(publications, result)
    require(len(out) == len(raw) == 44769, "complete graph extent differs")
    if inverse:
        require(pin(out) == previous.CONSTANTS["after"][GRAPH]
                and transform_graph(out, record, metadata) == raw,
                "complete original graph inverse/replay differs")
    return out


def generated(read=None):
    read = default_read if read is None else read
    record = construction(read)
    old_metadata = metadata_predecessor(read(METADATA), record)
    metadata = canonical(metadata_value(old_metadata, record))
    actual = read(GRAPH)
    old_graph = (actual if pin(actual) == previous.CONSTANTS["after"][GRAPH]
                 else transform_graph(actual, record, metadata, inverse=True))
    graph = transform_graph(old_graph, record, metadata)
    require(metadata_predecessor(metadata, record) == old_metadata
            and transform_graph(graph, record, metadata, inverse=True) == old_graph,
            "complete six-source generation inverses differ")
    return {METADATA: metadata, GRAPH: graph}


def predecessors(read=None):
    read = default_read if read is None else read
    record = construction(read)
    actual = generated(read)
    require(all(read(name) == raw for name, raw in actual.items()),
            "complete generated metadata/graph are not the actual physical inputs")
    old = {name: admission.predecessor(name, read(name)) for name in admission.NATIVE_PATHS}
    old[METADATA] = metadata_predecessor(actual[METADATA], record)
    old[GRAPH] = transform_graph(actual[GRAPH], record, actual[METADATA], inverse=True)
    captures = {name.removeprefix(RECORDED_SOURCE): row for name, row in record["input_captures"].items()
                if name.startswith(RECORDED_SOURCE)}
    require(len(captures) == 158, "complete current construction source capture domain differs")
    for name, row in captures.items():
        physical = read(name)
        comparison = old[name] if name in (METADATA, GRAPH) else physical
        require(pin(comparison) == {"bytes": row["bytes"], "sha256": row["sha256"]}
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][6] == row["bytes"],
                "complete construction input differs: " + name)
    require(set(old) == set(NATIVE_PATHS) and len(old) == 6,
            "complete production relation domain differs")
    return old, record
