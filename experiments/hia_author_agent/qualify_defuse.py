# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Typed def-use controls, each in both authoring and canonical syntax."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse as du
from bindings_corpus import BINDINGS
from qualify_bindings import PAIR, EMPTY
from qualify_rename import FLOW, LOAN
from rename import EXAMPLE, digest, expected_core, invoke, pinned, require, wire
from rename_corpus import native
from rename_direct_corpus import EDITOR, rename

REPEATED = """# 雪 and several identical names
hia-asm.v2 hepta.hia.program.v9 mix
fn mix(x:u8,enabled:bool) -> (u8) effects() entry(x)
block x(*)
  y:u8 = int.add.wrap(x,x) # x,x
  branch enabled scale(x,y) skip(x)
block scale(a:u8,b:u8)
  z:u8 = int.mul.wrap(a,b)
  ret(z)
block skip(c:u8)
  ret(c)
end
"""
SPACED = """hia-asm.v2 hepta.hia.program.v9 second
fn run(x : u8, z : u8) -> (u8) effects() entry(start)
block start(x : u8, z : u8)
    one:u8 = const 1
    a:u8 = int.add.wrap(x,one)
    b:u8 = int.add.wrap(x,a)    # x
    ret(b)
end
"""


def logical(rows):
    return [[row[k] for k in du.FIELDS[:9]] for row in rows if row["kind"] != "echo"]


def check(root, editor, listing, tool):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import (assemble_program, assemble_program_with_map,
                                          canonicalize_assembly, HIAAssemblyRejected)
    pinned(editor, EDITOR)
    pinned(listing, BINDINGS)
    pinned(tool, du.IMAGE)
    receipts = []
    sites, kinds = Counter(), Counter()
    for case, author in [("branch", FLOW), ("loan", LOAN), ("pair", PAIR),
                         ("repeated", REPEATED), ("explicit", SPACED)] + [
                             ("core-v" + str(i), EXAMPLE.replace("v9", "v" + str(i))) for i in range(6, 10)]:
        baseline = None
        for spelling in (author, canonicalize_assembly(author)["source"]):
            raw = spelling.encode()
            program, positions = assemble_program_with_map(raw)
            declarations = [line.split("\t") for line in
                            invoke(listing, raw).decode("ascii").splitlines()[1:]]
            selected = list(dict.fromkeys((fn, name, typ) for _, fn, name, typ in declarations))
            state = [program.sha256]
            trace = []
            for fn, name, typ in selected:
                rows = du.checked(tool, raw, program, positions, fn, name)
                require(rows[0]["type"] == typ, "typed row")
                kinds.update(r["kind"] for r in rows)
                sites.update(r["site"] for r in rows)
                if (case, fn, name) == ("repeated", "mix", "x"):
                    require([(r["site"], r["item"]) for r in rows if r["kind"] == "use"]
                            == [("arg", 0), ("arg", 1), ("then", 0), ("else", 0)], "edge multiplicity")
                if (case, fn, name) == ("branch", "run", "helper"):
                    require([r["site"] for r in rows if r["kind"] == "use"] == ["arg", "else"],
                            "ignore callee and label names")
                if (case, name) == ("pair", "q"):
                    require(rows[0]["opcode"] == "call" and rows[0]["item"] == 1, "second output")
                if (case, name) in (("pair", "p"), ("explicit", "z")):
                    require(not any(r["kind"] == "use" for r in rows), "unused value")
                if (case, name) == ("loan", "x"):
                    loan, = (r for r in rows if r["kind"] == "loan")
                    require(raw[loan["start"]:loan["end"]] ==
                            (br"\u0078" if spelling == author else b"x"), "loan spelling")
                new = "chosenValue"
                changed = rename(editor, raw, fn, name, new)
                require(du.edit(raw, rows, new) == changed, "all physical edit ranges")
                after, updated = assemble_program_with_map(changed)
                require(after.canonical_bytes == expected_core(program, fn, {name: new}).canonical_bytes,
                        "alpha equivalence")
                views = du.checked(tool, changed, after, updated, fn, new)
                require(views == [{**row, "name": new, **{k: observed[k] for k in du.FIELDS[10:]}}
                                  for row, observed in zip(rows, views, strict=True)], "roles after edit")
                state.append([logical(rows), after.sha256])
                trace.append([digest(du.table(rows)), digest(du.table(views)), digest(changed)])
            if baseline is None:
                baseline = state
            require(baseline == state, "canonical def-use equivalence")
            receipts.append([case, spelling.split("hia-asm.")[1][:2], len(selected),
                             digest(wire(state)), digest(wire(trace))])

    original = pinned(tool.with_name("defuse.hepta"), du.SOURCE)
    edited = tool.with_name("edited.hepta").read_bytes()
    for raw, name, file in ((original, "source", "before.tsv"), (edited, "inputBytes", "after.tsv")):
        rows = du.checked(tool, raw, *assemble_program_with_map(raw), "usages", name)
        require(du.table(rows) == tool.with_name(file).read_bytes(), "self query")

    requests = [
        ("uses blend x\n", EXAMPLE.replace("hia-asm.v2", "hia-asm.v3")),
        ("uses blend missing\n", EXAMPLE), ("uses missing x\n", EXAMPLE),
        ("uses run x\n", EMPTY), ("uses blend v\n", EXAMPLE.replace("v:u8 =", "v =")),
        ("uses blend x\n", EXAMPLE.replace("block start(*)", "block start(")),
        ("uses run join\n", FLOW), ("uses select_b id_pair\n", PAIR),
    ]
    for cmd, text in requests:
        require(native(tool, (cmd + text).encode()) == (2, digest(b"")), "expected native refusal")
    # Syntax output has no admission authority. Require the hosted path to
    # reject duplicate functions, wrong types and unknown operands.
    invalid = [EXAMPLE + EXAMPLE[EXAMPLE.index("fn "):], EXAMPLE.replace("v:u8 =", "v:bool ="),
               EXAMPLE.replace("ret(v)", "ret(other)")]
    for src in invalid:
        try:
            assemble_program(src)
        except HIAAssemblyRejected:
            continue
        raise ValueError("Core control accepted")
    require(set(sites) == {"formal", "block", "result", "arg", "return", "jump", "then", "else",
                           "cond", "origin"}, "role coverage")
    return dict(schema="hepta.experimental.hia.defuse-controls.v1", defuse=du.IMAGE,
                editor=EDITOR, listing=BINDINGS, cases=receipts, native_refusals=len(requests),
                hosted_refusals=len(invalid), kinds_before_edit=kinds, sites_before_edit=sites,
                matched_renames=kinds["def"], checked_queries=2 * kinds["def"] + 2,
                drivers={n: digest((HERE / n).read_bytes()) for n in
                         ("defuse.hia.inc", "defuse.sh", "defuse.py", "qualify_defuse.py",
                          "qualify_bindings.py", "qualify_rename.py")}, outputs_executed=False)


if __name__ == "__main__":
    print(json.dumps(check(*(Path(x).resolve(strict=True) for x in sys.argv[1:])),
                     sort_keys=True, indent=2))
