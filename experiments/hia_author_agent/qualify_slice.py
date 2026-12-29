# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Demand controls for calls, CFG joins, loops, recursion and separate effects."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qualify_rename import FLOW, LOAN
from qualify_bindings import PAIR
from rename import EXAMPLE, digest, invoke, pinned, require, wire
from rename_corpus import native
from slice_report import check_shape, report, shape
from value_slice import Closure, Graph, IMAGE, SOURCE

TWICE = """hia-asm.v2 hepta.hia.program.v9 ordered
fn run(a:u8,b:u8,c:u8,d:u8) -> (u8) effects() entry(run)
block run(*)
  first:u8,skipLeft:u8 = call pair(a,b)
  skipRight:u8,last:u8 = call pair(c,d)
  result:u8 = int.add.wrap(first,last)
  ret(result)
end
fn pair(left:u8,right:u8) -> (u8,u8) effects() entry(take)
block take(*)
  ret(left,right)
end
"""
LOOP = """hia-asm.v2 hepta.hia.program.v9 loop
fn count(start:u8,limit:u8) -> (u8) effects() entry(initial)
block initial(*)
  jump again(start,limit)
block again(i:u8,last:u8)
  done:bool = compare.eq(i,last)
  one:u8 = const 1
  next:u8 = int.add.wrap(i,one)
  branch done finish(i) again(next,last)
block finish(result:u8)
  ret(result)
end
"""
RECURSIVE = """hia-asm.v2 hepta.hia.program.v9 recursive
fn main(a:u8,b:u8) -> (u8) effects() entry(init)
block init(*)
  result:u8 = call keep(a,b)
  ret(result)
end
fn keep(x:u8,y:u8) -> (u8) effects() entry(init)
block init(*)
  done:bool = compare.eq(x,y)
  branch done finish(x) recur(x,y)
block finish(now:u8)
  ret(now)
block recur(cur:u8,goal:u8)
  one:u8 = const 1
  step:u8 = int.add.wrap(cur,one)
  next:u8 = call keep(step,goal)
  ret(next)
end
"""
EFFECTS = """hia-asm.v2 hepta.hia.program.v9 effects
fn write(dst:mutbuf,x:u8,y:u8) -> (u8) effects(write,trap) entry(first)
block first(*)
  _ = buffer.fill(dst,x)
  out:u8 = int.add.wrap(x,x)
  extra:u8 = int.add.checked(out,y)
  ret(out)
end
"""
BORROW = """hia-asm.v2 hepta.hia.program.v9 read
fn load(src:readbuf) -> (u8) effects(read,trap) entry(first)
block first(*)
  view:readbuf = borrow.read(src)
  zero:usize = const 0
  out:u8 = buffer.load(view,zero)
  _ = loan.end(view)
  ret(out)
end
"""
NESTED = TWICE.replace("call pair(", "call swap(") + """fn swap(left:u8,right:u8) -> (u8,u8) effects() entry(s)
block s(*)
  x:u8,y:u8 = call pair(left,right)
  ret(y,x)
end
"""
ESCAPED = PAIR.replace("call id_pair(a,b)", r'call(a,b) {"function":"\u0069d_pair"}')
CONTROL = """hia-asm.v2 hepta.hia.program.v9 conditions
fn route(flag:bool,x:u8,y:u8) -> (u8) effects() entry(begin)
block begin(*)
  branch flag join(x,y) join(y,x)
block join(left:u8,right:u8)
  ret(left)
end
"""
CASES = [
    ("subtract", EXAMPLE, "blend", "v", ["x", "y"]),
    ("join", FLOW, "run", "z", ["x", "helper"]),
    ("loan", LOAN, "view", "x", ["x"]),
    ("pair", PAIR, "select_b", "q", ["b"]),
    ("escaped", ESCAPED, "select_b", "q", ["b"]),
    ("two_calls", TWICE, "run", "result", ["a", "d"]),
    ("nested_calls", NESTED, "run", "result", ["b", "c"]),
    ("loop", LOOP, "count", "result", ["start"]),
    ("recursion", RECURSIVE, "main", "result", ["a"]),
    ("effects", EFFECTS, "write", "out", ["x"]),
    ("borrow", BORROW, "load", "out", ["src"]),
    ("both_arms", CONTROL, "route", "left", ["x", "y"]),
]


def wide(count):
    outputs = ",".join(f"v{i}:u8" for i in range(count))
    types = ",".join(["u8"] * count)
    returned = ",".join(["a"] * (count-1) + ["b"])
    return f"""hia-asm.v2 hepta.hia.program.v9 wide
fn main(x:u8,y:u8) -> (u8) effects() entry(first)
block first(*)
  {outputs} = call wide(x,y)
  ret(v{count-1})
end
fn wide(a:u8,b:u8) -> ({types}) effects() entry(first)
block first(*)
  ret({returned})
end
"""


def verify_case(graph, tool, label, fn, name, chosen):
    query = Closure(graph, fn, name)
    data = report(query, query.verify(tool))
    require(data["root_inputs"] == chosen and not data["rewrite_authorized"], "input demand")
    certificate = data["shape"]
    check_shape(graph, fn, name, json.loads(wire(certificate)))
    # Incomplete and strictly enlarged sets must both fail exact replay.
    extra = next((p for p in graph.types if p not in query.masks), next(iter(graph.fn_path.values())))
    bad = [dict(certificate, masks=certificate["masks"][1:]),
           dict(certificate, masks=certificate["masks"] + [[extra, 1]])]
    for candidate in bad:
        try:
            check_shape(graph, fn, name, candidate)
        except ValueError:
            continue
        raise ValueError("nonminimal certificate accepted")
    guards = data["branch_conditions"]
    barriers = data["effect_or_resource_barriers"]
    if label in ("loop", "recursion", "both_arms"):
        require(guards and data["memory_dependences_modeled"] is False, "guard retained separately")
    if label == "effects":
        require([(r["opcode"], r["effects"]) for r in barriers] ==
                [("buffer.fill", ["write"]), ("int.add.checked", ["trap"])], "effects")
        require(all(not x["on_data_path"] for x in barriers), "side operation")
        require(Counter(x["category"] for x in data["other_observations"]) ==
                {"operand": 2, "return": 1}, "bystander observations")
    if label == "borrow":
        require([r["opcode"] for r in barriers] == ["borrow.read", "buffer.load", "loan.end"]
                and barriers[2]["resource"] == "end_loan", "resource operations")
    if label == "loan":
        require(any(x["category"] == "returned_loan" for x in data["other_observations"]), "loan")
    if label in ("pair", "escaped"):
        require(len(data["operations"][0]["other_results"]) == 1 and
                len(data["operations"][0]["other_operands"]) == 1, "preserve full call shape")
    if label == "wide":
        require(max(query.masks.values()) == 1 << 63, "highest return bit")
    return data


def run(root, tool):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map, canonicalize_assembly
    pinned(tool, IMAGE)
    checks, roles = [], Counter()
    for label, case, fn, value, selected in CASES + [("wide", wide(63), "main", "v62", ["y"])]:
        baseline = None
        for text in (case, canonicalize_assembly(case)["source"]):
            raw = text.encode()
            graph = Graph(raw, *assemble_program_with_map(raw))
            data = verify_case(graph, tool, label, fn, value, selected)
            if baseline is None:
                baseline = data["shape"]
            require(baseline == data["shape"], "canonical shape " + label)
            roles.update(e[5] for e in baseline["edges"])
            checks.append([label, data["shape_sha256"], data["native_sha256"], digest(wire(data))])
    src = pinned(tool.with_name("slice.hepta"), SOURCE)
    graph = Graph(src, *assemble_program_with_map(src))
    query = Closure(graph, "slice", "valid")
    self_check = query.verify(tool)
    require(self_check == digest(tool.with_name("self.slice").read_bytes()), "self readback")
    # The valid 64-output case exceeds this tool's summary representation.
    assemble_program_with_map(wide(64))
    refuses = [("main", "v63", wide(64)), ("run", "join", FLOW), ("absent", "x", EXAMPLE),
               ("blend", "v", EXAMPLE.replace("v:u8 =", "v ="))]
    for fn, value, source in refuses:
        packet = f"slice {fn} {value}\n".encode() + source.encode()
        require(native(tool, packet) == (2, digest(b"")), "refusal")
    return dict(schema="hepta.experimental.hia.slice-controls.v1", image=IMAGE,
                core_pairs=len(checks)//2, certificate_checks=len(checks),
                certificate_refusals=2*len(checks), native_refusals=len(refuses), cases=checks,
                roles=roles, self_positions=len(graph.index), self_masks=len(query.masks),
                self_sha256=self_check, submitted_programs_executed=False, rewrites_applied=False,
                drivers={name: digest((HERE/name).read_bytes()) for name in (
                    "slice.hia.inc", "slice.sh", "value_slice.py", "slice_report.py",
                    "qualify_slice.py", "qualify_bindings.py", "qualify_rename.py")})


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), indent=2, sort_keys=True))
