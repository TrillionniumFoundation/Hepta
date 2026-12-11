"""Exact current Q2 depot records with complete historical source inverses.

Only record id 1 changes: its complete product length and four digest words.
All Q2 request checks, basenames, functions and other records remain unchanged.
This source author grants no native construction or delivery qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_proof_constructor_successor as products
from tools import generate_hia_background_rank_proof_depot_catalog as proof_author
from hepta import hia_loaded_source as loaded

SELF = "tools/hia_current_depot_catalogs.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
AUTHOR = "tools/generate_hia_background_rank_proof_depot_catalog.py"
AUTHOR_PIN = {"bytes": 2441, "sha256": "3a22cf7a03a59a100fbb809bfba9ca425fda1efe991b82e6caf5e4038e5953e5"}
PROOF = "examples/hia_bootstrap/background_rank_proof_depot_catalog.hepta"
CONSTRUCTOR = "examples/hia_bootstrap/native_runtime_depot_resource_catalog.hepta"
ROWS = {
    PROOF: {
        "product": "hia-rank-public-proof.bin",
        "before": {"bytes": 6707, "sha256": "3451c3f2b2c1f25a8cfc92127a20307dea7cdd7a2d0c2ddd12d288b97bf04319"},
        "after": {"bytes": 6706, "sha256": "25836093c5b9698df3f15329ff68feb9a8895e0d9fd0cf4c0ebd47fa6b0fe132"},
        "historical_product": "old_facade",
        "record_count": 1,
    },
    CONSTRUCTOR: {
        "product": "hia-nominal-constructor",
        "before": {"bytes": 16321, "sha256": "932283356a43d0d9334c6d4bc238821fb28e8b9c6f6bdbe140c100e8291272dc"},
        "after": {"bytes": 16318, "sha256": "65af0485567e8b26d56ff01ca8a085ca16b7e5ea731954bf99520499beb14a81"},
        "historical_product": "old_normalizer",
        "record_count": 4,
    },
}
SOURCES = (SELF, AUTHOR, PROOF, CONSTRUCTOR, products.SELF, products.METADATA, products.OLD_METADATA)
VALUES = ("v12", "v26", "v30", "v34", "v38")


def require(ok, message):
    if not ok:
        raise ValueError("current Q2 depot catalog: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable source required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identities(name, read=None):
    require(name in ROWS, "registered complete catalog required")
    products.metadata(read)
    row = ROWS[name]
    return products.CONSTANTS[row["historical_product"]], products.CONSTANTS["products"][row["product"]]


def words(identity):
    return (identity["bytes"], *struct.unpack("<4Q", bytes.fromhex(identity["sha256"])))


def _transform(raw, before, after):
    require(raw.count(b"\nfn f1(") == 1, "one complete record-id-1 emitter required")
    start = raw.index(b"\nfn f1(") + 1
    end = raw.index(b"\nend\n", start) + len(b"\nend\n")
    body, original = raw[start:end], raw[start:end]
    for variable, old, new in zip(VALUES, words(before), words(after), strict=True):
        prefix = ("  " + variable + ':u64 = const() {"value":').encode()
        prior, current = prefix + str(old).encode() + b"}\n", prefix + str(new).encode() + b"}\n"
        require(body.count(prior) == 1, "exact typed identity constant differs: " + variable)
        body = body.replace(prior, current, 1)
    require(sum(a != b for a, b in zip(original.splitlines(), body.splitlines(), strict=True)) == 5,
            "only five complete identity-constant lines may change")
    return raw[:start] + body + raw[end:]


def _proof_author(raw, identity):
    original = (ROOT / AUTHOR).read_bytes()
    require(pin(original) == AUTHOR_PIN, "complete original proof-catalog author differs")
    code = compile(original, str(proof_author.__file__), "exec", dont_inherit=True,
                   optimize=sys.flags.optimize)
    expected = {row.co_name: row for row in code.co_consts if type(row) is CodeType}
    for name in ("record", "source_program", "main"):
        function = getattr(proof_author, name)
        require(type(function) is FunctionType
                and loaded._code_shape(function.__code__) == loaded._code_shape(expected[name]),
                "original proof-catalog author executable code differs: " + name)
    old = products.CONSTANTS["old_facade"]
    prior = ({"id": 1, "artifact": ROWS[PROOF]["product"], **old},)
    require(proof_author.RESOURCES == prior, "complete original proof resource domain differs")
    source = proof_author.source_program
    namespace = dict(vars(proof_author), RESOURCES=({"id": 1, "artifact": ROWS[PROOF]["product"], **identity},))
    selected = FunctionType(source.__code__, namespace, source.__name__, source.__defaults__, source.__closure__)
    selected.__kwdefaults__ = source.__kwdefaults__
    require(loaded._code_shape(selected.__code__) == loaded._code_shape(source.__code__),
            "complete original proof author method changed")
    tree = proof_author.document(selected(), "background_rank_proof_depot_catalog")
    generated = proof_author.render_assembly(tree).encode()
    require(generated == raw and (ROOT / AUTHOR).read_bytes() == original,
            "complete source-author reproduction differs")


def forward(name, raw, read=None):
    require(name in ROWS and pin(raw) == ROWS[name]["before"],
            "complete historical catalog differs")
    before, after = identities(name, read)
    if name == PROOF:
        _proof_author(raw, before)
    current = _transform(raw, before, after)
    require(pin(current) == ROWS[name]["after"], "complete current catalog differs")
    if name == PROOF:
        _proof_author(current, after)
    return current


def predecessor(name, raw, read=None):
    require(name in ROWS and pin(raw) == ROWS[name]["after"],
            "complete current catalog is not registered")
    before, after = identities(name, read)
    original = _transform(raw, after, before)
    require(pin(original) == ROWS[name]["before"] and forward(name, original, read) == raw,
            "complete catalog inverse or forward replay differs")
    return original


def observation(read=None):
    read = read or (lambda name: (ROOT / name).read_bytes())
    require(read(SELF) == EXECUTED_SOURCE, "executing complete catalog relation differs")
    rows = {}
    for name, spec in ROWS.items():
        raw = read(name)
        old = predecessor(name, raw, read)
        before, after = identities(name, read)
        rows[name] = {"before": pin(old), "after": pin(raw), "product": spec["product"],
                      "previous_product": before, "current_product": after,
                      "changed_record_ids": [1], "changed_u64_constants": list(VALUES),
                      "record_count": spec["record_count"]}
    return {"schema": "hepta.hia.current-q2-depot-catalog-source.v1", "catalogs": rows,
            "complete_inverses_verified": True, "q2_protocol_changed": False,
            "basename_changed": False, "unrelated_records_changed": False,
            "native_execution_claimed": False, "historical_qualification_transferred": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        for name, spec in ROWS.items():
            path = ROOT / name
            raw = path.read_bytes()
            if pin(raw) == spec["before"]:
                current = forward(name, raw)
                path.write_bytes(current)
                require(path.read_bytes() == current, "complete generated source readback differs")
            else:
                predecessor(name, raw)
    print(json.dumps(observation(), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
