# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Revisit the exact positions whose bounded context had been refused."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from context_corpus import options
from context_remaining import PREVIOUS
from edit_context import prepare as bounded_context
from rename_corpus import BASE, INDEX, inventory
from whole_context import IMAGE, apply, defuse, digest, pinned, prepare, require, wire

CONTINUATION = "f58c6555c4a01c804101f88c26d71a420aad9ad565c0d57d2eff54e047fd5b35"


def scan(task):
    root, inputs, reader, editor, record, limit = task
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_edit_query import _reference_edit_slice
    from hepta.hia_program_tools import HIAEditRejected
    path, pin = record[:2]
    raw = pinned(inputs/path,pin)
    doc = assemble_program(raw).as_dict()
    cases = []
    for i,(selector, changes) in enumerate(options(doc)):
        if i == limit:
            break
        fn, = (f for f in doc["functions"] if f["name"] == selector["function"])
        block, index, operation = next((b,i,op) for b in fn["blocks"] for i,op in enumerate(b["ops"])
                                       if any(p["name"] == selector["output"] for p in op["out"]))
        try:
            _reference_edit_slice(fn, block, index, operation)
        except HIAEditRejected as exc:
            expected = str(exc)
        else:
            break
        try:
            bounded_context(reader, raw, pin, [selector])
        except HIAEditRejected as exc:
            require(str(exc) == expected, "bounded refusal drift")
        else:
            raise ValueError("unexpected bounded acceptance")
        view = prepare(reader, raw, pin, [selector])
        site = view["sites"][0]
        require(view["source"].encode() == raw and not view["bounded_slice"], "whole view")
        cycle = site["cfg_cycle"]
        if "cycle" in expected:
            require(len(cycle) >= 2 and cycle[0] == cycle[-1] == block["id"], "missing CFG cycle")
        request = [dict(view["template"]["edits"][0], changes=changes)]
        result = apply(reader, editor, raw, pin, view["query_sha256"], request)
        require(result["exact_inverse"] and result["receipt"]["claims"]["whole_module_rechecked"] and
                not result["receipt"]["interface_changes"], "unverified local change")
        cases.append(dict(selector=selector, ordinal=i+1, cycle=cycle, bounded_reason=expected,
                          query_sha256=view["query_sha256"], preview_sha256=digest(wire(result))))
    return dict(source=path, cases=cases)


def run(root, inputs, refs, reader, editor, jobs):
    base = json.loads(pinned(HERE/"context-586d7e1.json", PREVIOUS))
    more = json.loads(pinned(HERE/"context-remaining-586d7e1.json", CONTINUATION))
    for path, pin in ((reader,defuse.IMAGE),(editor,IMAGE)):
        pinned(path,pin)
    for name,pin in base["drivers"].items():
        pinned(HERE/name,pin)
    require(more["first_receipt_sha256"] == PREVIOUS, "references")
    records = inventory(refs)
    todo = [(root, inputs, reader, editor, r, more["selected_ordinal"] if r[0] == more["source"] else 16)
            for r in records]
    remaining = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, row in enumerate(pool.map(scan, todo),1):
            if row["cases"]:
                remaining.append(row)
            if i % 50 == 0 or row["cases"]:
                print(i, row["source"], len(row["cases"]), file=sys.stderr, flush=True)
    attempts = [c for r in remaining for c in r["cases"]]
    prior, = (r for r in remaining if r["source"] == more["source"])
    repeated = [[c["selector"],c["bounded_reason"]] for c in prior["cases"]]
    require(digest(wire(repeated)) == more["ordered_attempts"], "continuation replay")
    require(len(attempts) == base["skipped_queries"]+len(repeated)-16, "reproduced refusal count")
    return dict(schema="hepta.experimental.hia.whole-context-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                first_receipt=PREVIOUS, continuation_receipt=CONTINUATION, scanned=len(records),
                native_reader=defuse.IMAGE, editor=IMAGE, modules=len(remaining),
                ordinary_refusals_preserved=len(attempts), whole_previews=len(attempts),
                nonempty_cycles=sum(bool(r["cycle"]) for r in attempts),
                bounded_reasons=Counter(c["bounded_reason"] for c in attempts),
                sources={r["source"]:len(r["cases"]) for r in remaining}, ordered_checks=digest(wire(remaining)),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("whole_corpus.py","whole_context.py","context_remaining.py","context_corpus.py",
                          "edit_context.py","local_edit.py","defuse.py","rename.py","rename_corpus.py","bridge.py")},
                inputs_executed=False, writes_sources=False, equivalence_proved=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "defuse", "editor"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1,5), default=2)
    args = parser.parse_args()
    paths = (args.root,args.inputs or args.root,args.references,args.defuse,args.editor)
    print(json.dumps(run(*(p.resolve(strict=True) for p in paths), args.jobs), indent=2, sort_keys=True))
