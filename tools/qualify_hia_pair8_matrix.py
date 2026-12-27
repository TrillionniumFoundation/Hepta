"""Cross-check 12 HIA Core programs against all 12 fresh pair8 images.

Run python -I -B tools/qualify_hia_pair8_matrix.py --output /new/report.json
on Linux x86-64 with GNU ld and the pinned Safe Core solver. This checks
the pinned Lean literals without running Lean or loading any generated ELF.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_pair8 import build_pair8
from hepta.hia_program import execute_program
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, PAIR8_ARTIFACT_PROFILE,
                                 SafeCoreRejected, _checker_source_identity, validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import PAIR8_LAYOUT, bind_pair8_artifact


MODEL = "experiments/hia_pair_select8/PairSelect8.lean"
REPLAY = "experiments/hia_pair_select8/linked-replay.json"
BASE = "benchmarks/hia_checked_plan/minimum.hepta"
ENCODER = "examples/hia_bootstrap/pair_select8.hepta"
PINS = {MODEL: "20687a884a522a3ac3489f57423534a287deaa1411af82ee22002338863b465a",
        REPLAY: "328bef5256232bbed0434dafb10d64d7c0211d2eaee9cca55807f8fbc406dabe",
        BASE: "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b",
        ENCODER: "17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11"}
RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")
# Only the input order can influence this selection. At a tie both
# results are equal. The two strict orders distinguish all four possible
# functions independently of the instruction condition code.
ORDERS = ((0, 1), (1, 0))
CLASSES = {(0, 1): "x", (1, 0): "y", (0, 0): "min", (1, 1): "max"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def literals(raw):
    pattern = (rb"^def body_([0-5])_([01]) : List UInt8 := "
               rb"\[((?:0x[0-9a-f]{2}, ){7}0x[0-9a-f]{2})\]$")
    rows = re.findall(pattern, raw, re.MULTILINE)
    table = {(int(r), int(d)): bytes(int(x, 16) for x in row.split(b", ")) for r, d, row in rows}
    require(len(rows) == len(table) == len(set(table.values())) == 12, "incomplete Lean literal inventory")
    return table


def vm(core, args):
    result = execute_program(core, "calculate", args, max_steps=8, max_heap_bytes=0, max_call_depth=1)
    require(result["status"] == "returned" and result["program_sha256"] == core.sha256,
            "incomplete Core replay")
    return result["result"]


def concrete(text, x, y):
    """Read the two argument selectors and condition from a pinned literal."""
    fallback = {0xf0: y, 0xf8: x}[text[1]]
    selected = {0xc7: x, 0xc6: y}[text[6]]
    take = {0x42: x < y, 0x43: x >= y, 0x44: x == y,
            0x45: x != y, 0x46: x <= y, 0x47: x > y}[text[5]]
    return selected if take else fallback


def prepare(inputs):
    table = literals(inputs[MODEL])
    history = json.loads(inputs[REPLAY])
    require(history["lean_source_sha256"] == PINS[MODEL] and history["status"] == "PASS",
            "historical Lean identity differs")
    previous = {item["request"]: item for item in history["bodies"]}
    require(len(previous) == 12, "incomplete historical table")
    subjects, artifacts = {}, {}
    for r, relation in enumerate(RELATIONS):
        for d in (0, 1):
            request = bytes((r, d))
            key = request.hex()
            source = inputs[BASE].replace(b"compare.lt", b"compare." + relation.encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            core = assemble_program(source)
            build = build_pair8(core)
            bound = bind_pair8_artifact(build.object_bytes, build.final_bytes, build.export)
            text = bound["text"]
            old = previous[key]
            require(build.export == "calculate" and build.request == request
                    and build.encoder_source_sha256 == PINS[ENCODER]
                    and build.core_sha256 == core.sha256 == old["subject"]["core_sha256"]
                    and build.input_sha256 == core.input_sha256
                    and old["condition"] == relation and old["reverse"] is bool(d)
                    and build.text_bytes == text == table[r, d] == bytes.fromhex(old["body"])
                    and digest(text) == old["linked_and_live_text_sha256"], "producer or literal mismatch")
            signature = tuple(vm(core, args) for args in ORDERS)
            require(signature == tuple(concrete(text, *args) for args in ORDERS), "ordering mismatch")
            subjects[key] = {"class": CLASSES[signature], "ordering_results": signature,
                             "relation": relation, "reverse": bool(d), "body": text.hex(),
                             "source_sha256": digest(source), "core_sha256": core.sha256,
                             "input_sha256": core.input_sha256, "text_sha256": digest(text),
                             "object_sha256": digest(build.object_bytes),
                             "final_image_sha256": digest(build.final_bytes)}
            artifacts[key] = (core, build, bound["binding"])
    require(Counter(row["class"] for row in subjects.values()) == {"x": 2, "y": 2, "min": 4, "max": 4},
            "unexpected behavior inventory")
    return subjects, artifacts


def replay(counterexample, source, candidate, text):
    words = counterexample["abi_words"]
    rsp = counterexample["initial_rsp"]
    require(counterexample["obligation"] == ARTIFACT_OBLIGATIONS[-1][0]
            and len(words) == 2 and all(type(w) is int and 0 <= w < 2**64 for w in words)
            and type(rsp) is int and 16384 <= rsp <= 2**64 - 16 and rsp % 16 == 8,
            "counterexample does not satisfy the caller contract")
    args = tuple(w & 0xffffffff for w in words)
    expected, observed = vm(source, args), vm(candidate, args)
    require(expected != observed == concrete(text, *args), "counterexample did not reproduce")
    return {"abi_words": [f"{w:016x}" for w in words], "source_u32": expected, "image_u32": observed}


def compare(source, candidate, subjects, artifacts, identity):
    program = artifacts[source][0]
    peer, build, binding = artifacts[candidate]
    match = subjects[source]["class"] == subjects[candidate]["class"]
    witness = None
    try:
        proof = validate_safe_core_artifact(program, build.object_bytes, build.final_bytes,
                                            profile_version=3, artifact_layout=PAIR8_LAYOUT)
    except SafeCoreRejected as error:
        if match or error.validation is None or error.counterexample is None:
            raise
        proof = error.validation
        witness = replay(error.counterexample, program, peer, build.text_bytes)
    subject = {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
               "entry_symbol": "calculate", "foreign_buffer_exports": [], "artifact_layout": PAIR8_LAYOUT,
               "object_sha256": subjects[candidate]["object_sha256"],
               "final_image_sha256": subjects[candidate]["final_image_sha256"]}
    expected = list(ARTIFACT_OBLIGATIONS)
    if not match:
        expected[-1] = (expected[-1][0], "sat")
    require(proof["subject"] == subject and proof["image_binding"] == binding
            and proof["profile"] == PAIR8_ARTIFACT_PROFILE and proof["source_identity"] == identity
            and proof["checker"]["producer_reemission_used"] is False
            and proof["status"] == ("smt_validated" if match else "refuted")
            and proof["complete"] is match and proof["ok"] is match and (witness is None) is match
            and [(q["name"], q["result"]) for q in proof["obligations"]] == expected,
            f"unexpected proof outcome at {source}/{candidate}")
    row = {"source": source, "image": candidate, "status": proof["status"],
           "final_query_sha256": proof["obligations"][-1]["query_sha256"]}
    if witness is not None:
        row["replayed_counterexample"] = witness
    return row, proof["solver"]


def run():
    inputs = {name: (ROOT / name).read_bytes() for name in PINS}
    require({name: digest(data) for name, data in inputs.items()} == PINS, "unreviewed input")
    files = ("hepta/hia_pair8.py", "hepta/hia_program_runtime.py", "hepta/hia_agent_assembly.py",
             "hepta/hia_machine_elf.py", "tools/qualify_hia_pair8_matrix.py")
    sources = {name: digest((ROOT / name).read_bytes()) for name in files}
    identity = _checker_source_identity()
    subjects, artifacts = prepare(inputs)
    linkers = {build.linker_sha256 for _, build, _ in artifacts.values()}
    require(len(linkers) == 1, "linker drift")
    rows, solver = [], None
    for source in subjects:
        for candidate in subjects:
            row, current = compare(source, candidate, subjects, artifacts, identity)
            require(solver is None or current == solver, "solver drift")
            solver = current
            rows.append(row)
    counts = Counter(row["status"] for row in rows)
    require(counts == {"smt_validated": 40, "refuted": 104}, "unexpected matrix")
    require(identity == _checker_source_identity() and
            all(digest((ROOT / k).read_bytes()) == v for k, v in {**PINS, **sources}.items()), "source drift")
    return {"schema": "hia.pair8.matrix.v1", "status": "PASS", "counts": dict(counts), "cells": len(rows),
            "counterexamples_replayed": sum("replayed_counterexample" in row for row in rows),
            "inputs": PINS, "sources": sources, "checker": identity, "solver": solver,
            "linker_sha256": linkers.pop(), "profile": PAIR8_ARTIFACT_PROFILE,
            "ordering_probes": ORDERS, "subjects": subjects, "rows": rows,
            "lean_literals_checked": True, "lean_kernel_invoked": False, "native_target_executions": 0,
            "execution_authority": False, "whole_language_proved": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = run()
    with args.output.open("x", encoding="utf-8") as out:
        out.write(json.dumps(report, sort_keys=True, indent=2) + "\n")
