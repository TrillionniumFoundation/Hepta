"""Bind the complete current proof product at its retained release consumer.

Only two typed identity literals change. All 954 original native operations,
comparisons, publications and limits remain; the complete previous graph is
recoverable. This source relation grants no construction or semantic status.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_ndu_binding_release_successor as strict
from tools import hia_proof_constructor_successor as producer
from tools.hia_native_toolchain_binding import encode_graph, parse_graph

SELF = "tools/hia_proof_consumer_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
GRAPH = "examples/hia_bootstrap/release_stage_background_rank.hiastd"
STAGE = "background_rank"
PRODUCT = "hia-rank-public-proof.bin"
PREVIOUS_GRAPH = {"bytes": 54179, "sha256": "829d1e11df4e71c58dfda4ee6dc400c5eee836a6c96d540a40353827bf4f0edf"}
CURRENT_GRAPH = {"bytes": 54179, "sha256": "03f9b7458f03001c282b855fa04ddcb728bae97a6b5b950bb3d513bde9a343a6"}
SOURCES = (SELF, GRAPH, producer.SELF, producer.METADATA, producer.OLD_METADATA,
           strict.SELF, strict.PROFILE, strict.CONSTRUCTION, strict.OBSERVER, strict.SOURCE)
IDENTITY_NODES = ((939, 578, "bytes"), (942, 580, "sha256"))


def require(condition, message):
    if not condition:
        raise ValueError("current proof consumer: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identities(read=None):
    raw, record = producer.metadata(read)
    previous = record["historical_product_pins"][PRODUCT]
    current = record["current_products"][PRODUCT]
    require(previous == producer.CONSTANTS["old_facade"]
            and current == producer.CONSTANTS["products"][PRODUCT]
            and previous != current, "complete producer identity transition differs")
    require(record["successor_semantics_qualified"] is False
            and record["whole_native_release_qualified"] is False,
            "source identity selection cannot transfer qualification")
    return previous, current, pin(raw)


def literal(identity, field):
    return struct.pack("<Q", identity[field]) if field == "bytes" else bytes.fromhex(identity[field])


def _shape(raw):
    publications, nodes = parse_graph(raw)
    require(encode_graph(publications, nodes) == raw
            and publications == 2 and len(nodes) == 954,
            "complete retained native graph domain differs")
    required = {
        937: (11, 576, (), PRODUCT.encode("ascii")),
        938: (17, 577, (576,), b""),
        940: (8, 0, (577, 578), b""),
        941: (13, 579, (576,), b""),
        943: (8, 0, (579, 580), b""),
    }
    require(all(nodes[index] == expected for index, expected in required.items()),
            "complete import and identity comparisons differ")
    require([i for i, row in enumerate(nodes) if row[0] == 11 and row[3] == PRODUCT.encode("ascii")] == [937],
            "proof product import is not unique")
    return publications, nodes


def _replace(raw, before, after):
    publications, nodes = _shape(raw)
    selected = list(nodes)
    for index, handle, field in IDENTITY_NODES:
        require(nodes[index] == (12, handle, (), literal(before, field)),
                "exact original typed identity literal differs")
        selected[index] = (12, handle, (), literal(after, field))
    changed = [index for index, (old, new) in enumerate(zip(nodes, selected, strict=True)) if old != new]
    require(changed == [939, 942]
            and all(old[:3] == new[:3] for old, new in zip(nodes, selected, strict=True)),
            "a native operation, operand or unrelated assertion changed")
    result = encode_graph(publications, selected)
    require(len(result) == len(raw), "native graph extent changed")
    return result


def forward(raw, read=None):
    require(pin(raw) == PREVIOUS_GRAPH, "complete previous consumer graph differs")
    previous, current, _ = identities(read)
    # Recover the earlier strict-binder predecessor as well; its original
    # constants and construction evidence remain independently authoritative.
    profile = strict.load_profile(ROOT)
    require(profile["graphs"][STAGE]["current"] == PREVIOUS_GRAPH,
            "strict-binder historical endpoint differs")
    strict.predecessor(raw, STAGE, profile=profile)
    result = _replace(raw, previous, current)
    require(pin(result) == CURRENT_GRAPH, "complete current consumer graph differs")
    return result


def predecessor(raw, read=None):
    require(pin(raw) == CURRENT_GRAPH, "unregistered current proof consumer")
    previous, current, _ = identities(read)
    restored = _replace(raw, current, previous)
    require(pin(restored) == PREVIOUS_GRAPH and forward(restored, read) == raw,
            "complete previous graph inverse or current replay differs")
    return restored


def observation(raw, read=None):
    before = predecessor(raw, read)
    previous, current, metadata = identities(read)
    return {
        "schema": "hepta.hia.current-proof-consumer-source-relation.v1",
        "stage": STAGE, "path": GRAPH, "product": PRODUCT,
        "actual_current_graph": pin(raw), "historical_graph": pin(before),
        "producer_metadata": {"path": producer.METADATA, **metadata},
        "previous_product": previous, "current_product": current,
        "native_nodes": 954, "publications": 2, "changed_literal_nodes": [939, 942],
        "complete_graph_inverse_verified": True,
        "native_operations_changed": False, "comparisons_removed": False,
        "native_limits_changed": False, "historical_qualification_transferred": False,
        "native_execution_claimed": False, "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ROOT / GRAPH
    raw = path.read_bytes()
    if args.write and pin(raw) == PREVIOUS_GRAPH:
        current = forward(raw)
        path.write_bytes(current)
        require(path.read_bytes() == current, "complete author readback differs")
        raw = current
    print(json.dumps(observation(raw), sort_keys=True))


if __name__ == "__main__":
    main()
