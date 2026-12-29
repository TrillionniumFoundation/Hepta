# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Continue the bounded-context search after the first sixteen individual choices."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse
from context_corpus import options
from edit_context import prepare
from local_edit import IMAGE, preview
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

PREVIOUS = "0f60abd99c0664891fb24fd3f5bea30f21e6051d00ddc621397de1f7e07722a8"


def run(root, inputs, refs, reader, editor):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_tools import HIAEditRejected
    first = json.loads(pinned(HERE/"context-586d7e1.json", PREVIOUS))
    pinned(reader, defuse.IMAGE)
    pinned(editor, IMAGE)
    for name, pin in first["drivers"].items():
        pinned(HERE/name, pin)
    matrix = {r[0]:r for r in inventory(refs)}
    remaining, = first["unavailable"]
    path, pin, surface = matrix[remaining["path"]][:3]
    raw = pinned(inputs/path, pin)
    prior = []
    for selector, changes in options(assemble_program(raw).as_dict()):
        try:
            view = prepare(reader, raw, pin, [selector])
        except HIAEditRejected as exc:
            prior.append([selector, str(exc)])
            continue
        result = preview(editor, raw, pin, [dict(view["template"]["edits"][0], changes=changes)])
        require(view["query_sha256"] == result["batch"]["query_sha256"] and result["exact_inverse"] and
                result["untouched_bytes_preserved"], "context selection")
        require(len(remaining["prior"]) == 16 and prior[:16] == remaining["prior"], "first sixteen choices")
        coverage = Counter(first["candidates"])
        coverage[surface] += 1
        require(coverage == Counter(row[2] for row in matrix.values()), "combined coverage")
        return dict(schema="hepta.experimental.hia.context-completion.v1", revision=BASE,
                    pinned_matrix=INDEX, first_receipt_sha256=PREVIOUS, completed=coverage,
                    total=sum(coverage.values()), native_reader=defuse.IMAGE, editor=IMAGE,
                    source=remaining["path"], selector=selector, changes=changes,
                    selected_ordinal=len(prior)+1, earlier_refusals=Counter(x[1] for x in prior),
                    ordered_attempts=digest(wire(prior)), query_sha256=view["query_sha256"],
                    context_sha256=digest(wire(view)), preview_sha256=digest(wire(result)),
                    driver_sha256=digest(Path(__file__).read_bytes()), limits_modified=False,
                    inputs_executed=False, writes_sources=False, equivalence_proved=False)
    raise ValueError("no accepted bounded context")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "defuse", "editor"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    args = parser.parse_args()
    paths = (args.root,args.inputs or args.root,args.references,args.defuse,args.editor)
    print(json.dumps(run(*(p.resolve(strict=True) for p in paths)), indent=2, sort_keys=True))
