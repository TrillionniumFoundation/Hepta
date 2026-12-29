# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check both surfaces, full scalar allowlist, independent Core order, barriers and trivia."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hoist as h
from hoist_corpus import choices
from rename import digest, invoke, pinned, require, wire
from rename_corpus import native

EXAMPLE = (HERE / "hoist-example.hia.inc").read_text()
WIDTHS = """hia-asm.v2 hepta.hia.program.v9 arithmetic
fn run(x:u8,y:u8,p:bool,q:bool) -> (u8) effects() entry(start)
block start(*)
  base:u8 = const 77
  a:u8 = const 3
  b:u8 = int.add.wrap(x,y)
  c:u8 = int.sub.wrap(x,y)
  d:u8 = int.mul.wrap(x,y)
  e:u8 = bit.and(x,y)
  f:u8 = bit.or(x,y)
  g:u8 = bit.xor(x,y)
  h:u8 = bit.not(x)
  i:bool = compare.eq(x,y)
  j:bool = compare.ne(x,y)
  k:bool = compare.le(x,y)
  l:bool = compare.lt(x,y)
  m:bool = compare.ge(x,y)
  n:bool = compare.gt(x,y)
  o:bool = bool.not(p)
  r:bool = bool.and(p,q)
  s:bool = bool.or(p,q)
  t:u8 = select(p,x,y)
  ret(t)
end
"""
DAG = """hia-asm.v2 hepta.hia.program.v9 dag
fn run(x:u8,y:u8) -> (u8) effects() entry(take)
block take(*)
  a:u8 = int.add.wrap(x,y)
  b:u8 = const 41
  c:u8 = bit.not(b)
  d:u8 = int.sub.wrap(a,c)
  e:u8 = bit.and(x,y)
  f:u8 = bit.xor(e,e)
  g:bool = compare.lt(a,b)
  h:u8 = select(g,d,f)
  ret(h)
end
"""
CROSS = """hia-asm.v2 hepta.hia.program.v9 edge
fn run(x:u8,y:u8) -> (u8) effects() entry(first)
block first(*)
  a:u8 = int.add.wrap(x,y)
  jump join(a,y)
block join(p:u8,q:u8)
  b:u8 = bit.and(p,q)
  c:u8 = bit.or(p,q)
  ret(b)
end
"""
TEMPLATE = """hia-asm.v2 hepta.hia.program.v9 crossing
fn run(x:u8,y:u8,dst:mutbuf) -> (u8) effects({effects}) entry(first)
block first(*)
  a:u8 = bit.and(x,y)
  {between}
  b:u8 = bit.or(x,y)
  ret(b)
end
{rest}"""
CASES = {
    "trap": ("trap", "trapValue:u8 = int.add.checked(x,y)", ""),
    "zero_results": ("write", "_ = buffer.fill(dst,x)", ""),
    "cast": ("", 'c:u32 = int.cast(x) {"mode":"wrap"}', ""),
    "loan": ("", "view:readbuf = borrow.read(dst)\n  _ = loan.end(view)", ""),
    "buffer": ("", "size:usize = buffer.len(dst)", ""),
    "empty_call": ("", "_ = call noop()", """fn noop() -> () effects() entry(s)
block s(*)
  ret()
end
"""),
    "pair": ("", "left:u8,right:u8 = call pair(x,y)", """fn pair(x:u8,y:u8) -> (u8,u8) effects() entry(s)
block s(*)
  ret(x,y)
end
"""),
}


def check(root, tool):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map, assemble_program, canonicalize_assembly
    pinned(tool, h.IMAGE)
    source = pinned(tool.with_name("hoist.hepta"), h.SOURCE)
    results = []
    opcodes = set()
    reasons = Counter()
    positive = 0

    def trial(text, fn, moving, before, why=None):
        nonlocal positive
        raw = text.encode()
        program, locations = assemble_program_with_map(raw)
        if why:
            try:
                h.prepare(raw, program, locations, fn, moving, before)
            except h.Refused as err:
                require(str(err) == why, (why, str(err), moving, before))
            else:
                raise ValueError("hosted rule should refuse " + why)
            packet = h.command(fn, moving, before, raw)
            require(native(tool, packet) == (2, digest(b"")), ("native", why, moving, before))
            results.append([digest(packet), why])
            reasons[why] += 1
            return None
        changed, report = h.checked(tool, raw, program, locations, fn, moving, before)
        positive += 1
        opcodes.add(report["evidence"]["moving_opcode"])
        results.append([moving, before, report])
        return report["core_sha256"], changed

    def both(text, fn, moving, before, why=None):
        original = trial(text, fn, moving, before, why)
        canonical = trial(canonicalize_assembly(text)["source"], fn, moving, before, why)
        if original:
            require(original[0] == canonical[0], "v2 and v1 Core order")
            return original[1]

    for v in range(6, 10):
        text = EXAMPLE.replace("program.v9", f"program.v{v}")
        changed = both(text, "mix", "independent", "sum")
        rows = text.splitlines(keepends=True)
        expected = "".join(rows[:4] + rows[7:10] + rows[4:7] + rows[10:]).encode()
        require(changed == expected, "attached commentary")
    decorated = EXAMPLE.replace("  # ", "\t# 雪 # ").replace("XOR y", "XOR y α").replace(
        "\n", "\r\n").rstrip("\r\n").replace("sum,sum)\r\n", "sum,sum)\n")
    updated = both(decorated, "mix", "independent", "sum")
    rows = decorated.splitlines(keepends=True)
    require(updated == "".join(rows[:4]+rows[7:10]+rows[4:7]+rows[10:]).encode(), "physical spelling")
    for name in "abcdefghijklmnorst":
        both(WIDTHS, "run", name, "base")
    require(opcodes == h.PURE, "opcode coverage")
    both(CROSS, "run", "c", "b")
    both(CROSS, "run", "b", "a", "different_blocks")
    for move, before, why in (("a", "a", "move_earlier"), ("a", "b", "move_earlier"),
                              ("x", "a", "instruction_results"), ("b", "y", "instruction_results")):
        both(DAG, "run", move, before, why)
    duplicate = EXAMPLE + EXAMPLE[EXAMPLE.index("fn mix"):].replace("fn mix", "fn other")
    changed = both(duplicate, "other", "independent", "sum")
    require(changed.startswith(EXAMPLE.encode()), "same names in another function")
    for label, (effects, between, rest) in CASES.items():
        text = TEMPLATE.format(effects=effects, between=between, rest=rest)
        both(text, "run", "b", "a", "instruction_barrier")
        if label == "pair":
            both(text, "run", "right", "a", "instruction_barrier")
        if label == "trap":
            both(text, "run", "b", "trapValue", "instruction_barrier")
    for text in (EXAMPLE, canonicalize_assembly(EXAMPLE)["source"]):
        text = text.replace("  independent:", "  \t\n  independent:")
        trial(text, "mix", "independent", "sum", "layout_barrier")
    program, locations = assemble_program_with_map(DAG)
    core = program.as_dict()
    ops = core["functions"][0]["blocks"][0]["ops"]
    total, movable, *_ = choices(core, h.Groups(DAG.encode(), locations))
    count = 0
    names = set()
    for a, b in combinations(range(len(ops)), 2):
        anchor, moving = [op["out"][0]["name"] for op in (ops[a], ops[b])]
        crossed = {op["out"][0]["name"] for op in ops[a:b]}
        blocked = not crossed.isdisjoint(ops[b]["args"])
        both(DAG, "run", moving, anchor, "input_not_available" if blocked else None)
        if not blocked:
            count += 1
            names.add(moving)
    require((count, len(names)) == (total, movable), "exact small-DAG pair count")
    candidate, evidence = h.prepare(DAG.encode(), program, locations, "run", "e", "a")
    wrong, _ = h.prepare(DAG.encode(), program, locations, "run", "e", "b")
    for mismatch in (DAG.encode(), wrong, candidate.replace(b"bit.and", b"bit.xor")):
        other = assemble_program(mismatch)
        try:
            h.verify_core(program, other, evidence)
        except ValueError as error:
            require(str(error) == "Core permutation", "unexpected difference")
        else:
            raise ValueError("accepted a different well-typed Core")
    _, self_edit = trial(source.decode(), "hoist", "blank", "first")
    require(self_edit == (tool.parent/"self.hoist").read_bytes(), "self source")
    return dict(schema="hepta.experimental.hia.hoist-controls.v1", accepted=positive,
                refused=reasons, moving_opcodes=sorted(opcodes), controls=len(results),
                dag_ordered_pairs=28, dag_permitted=total, other_verified_programs_refused=3,
                self_candidate=digest(self_edit), ordered_checks=digest(wire(results)),
                source=h.SOURCE, image=h.IMAGE, executes_inputs=False,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("hoist.hia.inc", "hoist.sh", "hoist.py", "hoist_corpus.py",
                          "hoist-example.hia.inc", "qualify_hoist.py")})


if __name__ == "__main__":
    print(json.dumps(check(*(Path(n).resolve(strict=True) for n in sys.argv[1:])),
                     indent=2, sort_keys=True))
