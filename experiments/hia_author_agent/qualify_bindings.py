# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check visible declarations across equivalent v1/v2 spellings and single-value edits."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_corpus as b
from qualify_rename import FLOW, LOAN
from rename import EXAMPLE, digest, invoke, pinned, require, wire
from rename_direct_corpus import EDITOR, native, rename

PAIR = """hia-asm.v2 hepta.hia.program.v9 pair
exports(select_b)
fn id_pair(left:u8,right:u8) -> (u8,u8) effects() entry(take)
block take(*)
  ret(left,right)
end
fn select_b(a:u8,b:u8) -> (u8) effects() entry(first)
block first(*)
  p:u8, q : u8 = call id_pair(a,b)
  ret(q)
end
"""
EMPTY = """hia-asm.v2 hepta.hia.program.v9 empty
fn run() -> () effects() entry(start)
block start(*)
  ret()
end
"""


def check(root, editor, listing):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
    from hepta.hia_program_runtime import execute_program
    pinned(editor, EDITOR)
    pinned(listing, b.BINDINGS)

    def inventory(raw):
        observed = invoke(listing, raw)
        require(observed == b.hosted(raw), "hosted position comparison")
        rows = [tuple(x.split("\t")) for x in observed.decode("ascii").splitlines()[1:]]
        return rows, {(fn, name, t) for _, fn, name, t in rows}

    cases = [
        ("pair", PAIR, "select_b", "q"), ("empty", EMPTY, None, None),
        ("flow", FLOW, "run", "z"), ("loan", LOAN, "view", "x"),
        ("spacing", EXAMPLE.replace("x:u8,y:u8", "x : u8, y :u8"), "blend", "v"),
    ]
    notes = []
    calls = 0
    for label, source, function, old in cases:
        baseline = None
        for text in (source, canonicalize_assembly(source)["source"]):
            raw = text.encode()
            rows, logical = inventory(raw)
            if not function:
                require(not rows, "empty function")
                candidate = raw
            else:
                candidate = rename(editor, raw, function, old, "selectedValue")
                edited, after = inventory(candidate)
                expected = [(role, fn, "selectedValue" if fn == function and name == old else name, t)
                            for role, fn, name, t in rows]
                require(edited == expected and len(after) == len(logical), "name-only change")
            before_core, after_core = assemble_program(raw), assemble_program(candidate)
            state = [sorted(logical), before_core.sha256, after_core.sha256]
            if baseline is None:
                baseline = state
            require(state == baseline, "surface equivalence")
            if label == "pair":
                for module in (before_core, after_core):
                    for x in range(256):
                        y = (255 - x)
                        require(execute_program(module, "select_b", [x, y])["result"] == y, "second result")
                        calls += 1
            notes.append([label, len(rows), len(logical), digest(wire(state))])

    refusals = [EXAMPLE.replace("hia-asm.v2", "hia-asm.v3"),
                EXAMPLE.replace("block start(*)", "block start("),
                EXAMPLE.replace("v:u8 =", "v =")]
    for source in refusals:
        require(native(listing, source.encode()) == (2, digest(b"")), "expected syntax refusal")
    return dict(schema="hepta.experimental.hia.bindings-controls.v1",
                editor=EDITOR, listing=b.BINDINGS, cases=notes, refused=len(refusals),
                multi_result_interpreter_calls=calls,
                drivers={n: digest((HERE / n).read_bytes()) for n in
                         ("bindings.hia.inc", "bindings.sh", "bindings_corpus.py",
                          "qualify_bindings.py", "qualify_rename.py")})


if __name__ == "__main__":
    print(json.dumps(check(*(Path(n).resolve(strict=True) for n in sys.argv[1:])),
                     indent=2, sort_keys=True))
