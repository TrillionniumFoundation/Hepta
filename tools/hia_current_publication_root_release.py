"""Author current root metadata and its complete four-source relationship.

The retained 9453 physical replay is evidence for that exact source snapshot.
Current physical execution must be repeated after changing host/tool sources.
This source author never promotes the historical receipt to current execution.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

from tools import hia_current_publication_root_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_root_release.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
METADATA = "docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json"
METADATA_BEFORE = {"bytes": 127611, "sha256": "d5810cb3f51e4849a798df2d898a073b0a7717b9c7c16cc93c34064c7c837fe8"}
REPORT = "docs/hia_current_publication_root_evidence/physical-current-root.json.gz"
REPORT_PIN = {"bytes": 142274, "sha256": "d9c384519d0daf19cdba68c528b9c5bae44ab6475d43b12c3c52d44b261a6fab"}
EXPANDED_PIN = {"bytes": 986484, "sha256": "623dedf7fbf16d9ceaa43e05a010a582d876df1c95c7b96ba2213f3ffedf9ef4"}
OBSERVER = "tools/verify_hia_current_publication_root.py"
OBSERVER_PIN = {"bytes": 7533, "sha256": "2fa4a045e7f8b24a307a3120619d66ddec2feb14ee6cd95decafe2d45b6a014f"}
SOURCE_STATE = {"commit": "9453e0aedb82c470faec2edf93a92997f71ce368",
                "tree": "1d34020d2007920ce9b2dc689131a82f9d132e34"}
SOURCE_PREFIX = "/home/qq/hia-current-publication-root-873998/source-physical-v1/"
NATIVE_PATHS = (*previous.NATIVE_PATHS, METADATA)
SOURCES = tuple(dict.fromkeys((SELF, METADATA, REPORT, OBSERVER, *previous.SOURCES)))
require, pin, canonical = previous.require, previous.pin, previous.canonical
parse_graph, encode_graph = previous.parse_graph, previous.encode_graph


def default_read(name):
    return (ROOT / name).read_bytes()


def physical_record(read=None):
    read = default_read if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing complete root release author differs")
    packed = read(REPORT)
    require(pin(packed) == REPORT_PIN, "complete retained physical root evidence differs")
    raw = gzip.decompress(packed)
    require(pin(raw) == EXPANDED_PIN, "complete expanded physical root evidence differs")
    record = json.loads(raw)
    require(canonical(record) == raw, "complete physical root evidence is not canonical")
    require(record["schema"] == "hepta.hia.current-publication-root-physical-replay.v1"
            and record["scope"] == "COMPLETE_CURRENT_PHYSICAL_ROOT_COMPONENT_CONSTRUCTION"
            and record["source_before"] == record["source_after"] == SOURCE_STATE,
            "retained physical root scope or source differs")
    for name in ("passed", "complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                 "complete_source_author_inverses_verified"):
        require(record[name] is True, "retained physical root replay did not pass: " + name)
    for name in ("historical_source_substitutions", "historical_qualification_transferred", "source_modified",
                 "whole_cold_qualified", "whole_release_qualified", "same_installation_qualified",
                 "native_recipe_qualification_claimed"):
        require(record[name] is False, "retained physical root scope broadened: " + name)
    require(record["candidate_source_overrides"] == {}
            and record["observer"] == pin(read(OBSERVER)) == OBSERVER_PIN
            and record["candidate_evidence"] == {"compressed": previous.REPORT_PIN,
                                                "expanded": previous.EXPANDED_PIN}
            and record["current_constructor"] == pin(read(previous.OBSERVER)) == previous.OBSERVER_PIN
            and record["retained_constructor"] == previous.constructor.ENGINE_PIN,
            "complete actual physical root source provenance differs")
    candidate = previous.checked_record(read)
    require(record["strict_replays"] == candidate["strict_replays"]
            and len(record["strict_replays"]) == 2
            and record["strict_replays"][0] == record["strict_replays"][1]
            and record["current_products"] == {previous.PRODUCT: previous.PRODUCT_PIN},
            "complete physical strict root comparisons or products differ")
    require(record["budget_seconds"] == 1830 and record["per_native_call_seconds"] == 120
            and 0 < record["elapsed_seconds"] < 1830 and len(record["native_calls"]) == 264,
            "complete bounded physical root execution domain differs")
    for ordinal, row in enumerate(record["native_calls"]):
        require(row["ordinal"] == ordinal and row["returncode"] == 0 and row["stderr"] == pin(b"")
                and row["sealed_memfd"] is True and row["environment"] == {"PATH": ""}
                and row["per_call_limit_seconds"] == 120 and 0 <= row["elapsed_seconds"] < 120,
                "complete actual physical root native call differs")
    require(len(record["input_captures"]) == 469
            and sum(name.startswith(SOURCE_PREFIX) for name in record["input_captures"]) == 464,
            "complete retained physical source capture domain differs")
    for row in record["input_captures"].values():
        require(len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "complete retained physical capture identity differs")
    # These captures remain evidence for SOURCE_STATE. They are not compared
    # with a later checkout and are never represented as later execution.
    return record


def metadata_value(old, record):
    require(pin(old) == METADATA_BEFORE, "complete original root metadata differs")
    return {
        "schema": "hepta.hia.current-publication-root-release-successor.v1",
        "scope": "complete source relationship and exact recorded root construction",
        "historical": {"path": METADATA, "identity": METADATA_BEFORE, "utf8": old.decode()},
        "recorded_native_construction": {"source": SOURCE_STATE,
            "path": REPORT, "compressed": REPORT_PIN, "expanded": EXPANDED_PIN,
            "observer": {"path": OBSERVER, "identity": OBSERVER_PIN},
            "native_calls": 264, "repository_source_captures": 464,
            "candidate_source_overrides": {}, "strict_replays": 2},
        "products": {previous.PRODUCT: previous.PRODUCT_PIN},
        "component_products": record["component_construction"]["products"],
        "subjects": record["strict_replays"][0]["subjects"],
        "publication_subjects": record["strict_replays"][0]["additional_subjects"],
        "original_root_graph": previous.constructor.GRAPH_PIN,
        "intermediate_physical_root_graph": previous.GRAPH_PIN,
        "original_graph_nodes": 1867, "original_graph_comparisons": 578,
        "original_graph_publications": 1,
        "recorded_native_construction_passed": True,
        "historical_qualification_transferred": False,
        "current_execution_qualified": False, "production_activated": False,
        "whole_release_passed": False, "whole_cold_qualified": False,
        "same_installation_qualified": False,
    }


def metadata_predecessor(raw, record):
    if pin(raw) == METADATA_BEFORE:
        return raw
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.current-publication-root-release-successor.v1",
            "complete current root metadata schema differs")
    old = value["historical"]["utf8"].encode()
    require(canonical(metadata_value(old, record)) == raw,
            "complete current root metadata inverse/replay differs")
    return old


def metadata_graph(raw, metadata, *, inverse=False):
    published, nodes = parse_graph(raw)
    require(published == 1 and len(nodes) == 1867 and sum(x[0] == 8 for x in nodes) == 578
            and encode_graph(published, nodes) == raw,
            "complete canonical root graph domain differs")
    if not inverse:
        require(pin(raw) == previous.GRAPH_PIN, "complete intermediate root graph differs")
    before, after = METADATA_BEFORE, pin(metadata)
    rows = ((1862, 1280, bytes.fromhex(before["sha256"]), bytes.fromhex(after["sha256"])),
            (1865, 1282, before["bytes"].to_bytes(8, "little"), after["bytes"].to_bytes(8, "little")))
    result = list(nodes)
    for index, handle, old, new in rows:
        old, new = (new, old) if inverse else (old, new)
        require(old != new and len(old) == len(new) and nodes[index] == (12, handle, (), old),
                "complete original metadata identity literal differs")
        result[index] = (12, handle, (), new)
    out = encode_graph(published, result)
    require(len(out) == len(raw) == 107716, "complete root graph extent differs")
    if inverse:
        require(pin(out) == previous.GRAPH_PIN and metadata_graph(out, metadata) == raw,
                "complete metadata graph inverse/replay differs")
    return out


def generated(read=None):
    read = default_read if read is None else read
    record = physical_record(read)
    intermediate, old, candidate = previous.generated(read)
    old[METADATA] = metadata_predecessor(read(METADATA), record)
    metadata = canonical(metadata_value(old[METADATA], record))
    current = dict(intermediate, **{METADATA: metadata})
    current[previous.GRAPH] = metadata_graph(intermediate[previous.GRAPH], metadata)
    require(metadata_predecessor(metadata, record) == old[METADATA]
            and metadata_graph(current[previous.GRAPH], metadata, inverse=True) == intermediate[previous.GRAPH]
            and previous.transform_graph(intermediate[previous.GRAPH], candidate, inverse=True) == old[previous.GRAPH],
            "complete four-source author inverses differ")
    return current, old, record


def predecessors(read=None):
    read = default_read if read is None else read
    current, old, record = generated(read)
    require(set(current) == set(old) == set(NATIVE_PATHS)
            and all(read(name) == raw for name, raw in current.items()),
            "complete four generated root inputs are not actual source")
    return old, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        current, old, record = generated()
        intermediate, _, _ = previous.generated()
        for name, target in current.items():
            raw = default_read(name)
            require(raw == target or raw == (old[name] if name == METADATA else intermediate[name]),
                    "source author refuses an unregistered input: " + name)
        for name, target in current.items():
            if default_read(name) != target:
                (ROOT / name).write_bytes(target)
    old, record = predecessors()
    print(json.dumps({"passed": True, "source_relations": len(old), "typed_graph_literal_changes": 28,
        "current_graph": pin(default_read(previous.GRAPH)), "current_metadata": pin(default_read(METADATA)),
        "recorded_physical_source": SOURCE_STATE, "current_execution_qualified": False,
        "whole_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
