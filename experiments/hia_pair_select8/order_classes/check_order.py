"""Separate finite proof domain for a pair of pure u32 argument selectors."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine

# Truth of compare.op for x<y, x=y and x>y.
ORDERS = ("lt", "eq", "gt")
TRUTH = {"eq": (0, 1, 0), "ne": (1, 0, 1), "lt": (1, 0, 0),
         "le": (1, 1, 0), "gt": (0, 0, 1), "ge": (0, 1, 1)}
CASES = ((0, 1), (0, 0), (1, 0))
BASE = ROOT / "benchmarks/hia_checked_plan/minimum.hepta"
INPUT = "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b"


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def skeleton(ops, name):
    params = [{"name": n, "type": "u32"} for n in ("x", "y")]
    block = {"id": "start", "params": params, "ops": ops, "term": {"op": "ret", "values": [name]}}
    fn = {"name": "calculate", "blocks": [block], "entry": "start", "params": params,
          "returns": ["u32"], "effects": []}
    return {"schema": "hepta.hia.program.v9", "module": "selectcost", "exports": ["calculate"],
            "functions": [fn]}


def templates():
    for name in ("x", "y"):
        yield name, skeleton([], name), (name, "equal", name)
    for i, (rel, test) in enumerate(TRUTH.items()):
        for rev in (0, 1):
            a, b = ("y", "x") if rev else ("x", "y")
            compare = {"op": "compare." + rel, "args": ["x", "y"], "attrs": {},
                       "out": [{"name": "lt", "type": "bool"}]}
            select = {"op": "select", "args": ["lt", a, b], "attrs": {},
                      "out": [{"name": "result", "type": "u32"}]}
            signature = (a if test[0] else b, "equal", a if test[2] else b)
            yield bytes([i, rev]).hex(), skeleton([compare, select], "result"), signature


def classify(source):
    require(type(source) is bytes and 0 < len(source) <= 1024, "source extent")
    program = assemble_program(source)
    doc = program.as_dict()
    for key, template, signature in templates():
        if doc == template:
            return key, program, signature
    raise ValueError("outside the 14 admitted Core shapes")


def invoke(program, args):
    vm = _Machine(program, 32, 0, None, 8)
    value, = vm.invoke(vm.functions["calculate"], list(args))
    return value


def compare(left, right):
    a, b = classify(left), classify(right)
    for i, (u, v) in enumerate(zip(a[2], b[2], strict=True)):
        if u != v:
            args = CASES[i]
            x, y = invoke(a[1], args), invoke(b[1], args)
            require(x != y, "counterexample did not replay")
            return {"status": "different", "order": ORDERS[i], "input": list(args), "values": [x, y]}
    return {"status": "equal", "partition": list(a[2])}


def sources():
    raw = BASE.read_bytes()
    require(digest(raw) == INPUT, "fixture changed")
    v1 = raw.replace(b"hia-asm.v2", b"hia-asm.v1").replace(b"start(*)", b"start(x:u32,y:u32)")
    for i, relation in enumerate(TRUTH):
        for rev in (0, 1):
            src = v1.replace(b"compare.lt", b"compare." + relation.encode())
            if rev:
                src = src.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            yield bytes([i, rev]).hex(), src
    for name in ("x", "y"):
        yield name, v1.split(b"  lt:bool")[0] + f"  ret({name})\nend\n".encode()


def refusals(base):
    controls = {
        "width": base.replace(b"u32", b"u64"),
        "order": base.replace(b"compare.ne(x,y)", b"compare.ne(y,x)"),
        "repeated": base.replace(b"compare.ne(x,y)", b"compare.ne(y,y)"),
        "same_choice": base.replace(b"select(lt,x,y)", b"select(lt,x,x)"),
        "different_return": base.replace(b"ret(result)", b"ret(y)"),
        "extra_op": base.replace(b"  ret", b"  more:u32 = bit.or(x,x)\n  ret"),
        "function": base.replace(b"calculate", b"answer"),
        "module": base.replace(b"selectcost", b"renamed"),
        "successor": base.replace(b"ret(result)", b"jump done(result)\nblock done(a:u32)\n  ret(a)"),
    }
    for k, source in controls.items():
        assemble_program(source)
        try:
            classify(source)
        except ValueError as exc:
            require(str(exc) == "outside the 14 admitted Core shapes", "unexpected exclusion")
        else:
            raise ValueError("shape should be excluded: " + k)
    return sorted(controls)


def run():
    corpus = dict(sources())
    parameters = [0, 1, 45, 0x7fffffff, 0x80000000, 0x8000002d, 0xfffffffe, 0xffffffff]
    bindings, checks = {}, 0
    for label, source in corpus.items():
        key, program, signature = classify(source)
        require(key == label, "template mapping")
        for x, y in product(parameters, repeat=2):
            order = 0 if x < y else 1 if x == y else 2
            value = y if signature[order] == "y" else x
            require(invoke(program, (x, y)) == value, "boundary control")
            checks += 1
        bindings[label] = {"assembly": digest(source), "core": program.sha256, "partition": signature}
    matrix = {i: {j: compare(a, b) for j, b in corpus.items()} for i, a in corpus.items()}
    counts = Counter(item.get("order", "equal") for row in matrix.values() for item in row.values())
    require(counts == {"equal": 50, "lt": 98, "gt": 48}, "partition count")
    require(matrix["0100"]["x"]["status"] == "equal" and matrix["0100"]["y"]["status"] == "different",
            "wrong projection")
    return {"schema": "hia.selectcost.order-classes.v1", "bindings": bindings, "counts": dict(counts),
            "vm_boundary_checks": checks, "excluded_after_core_admission": refusals(corpus["0100"]),
            "matrix": {i: {j: item.get("order", "equal") for j, item in row.items()} for i, row in matrix.items()},
            "witness_for_order": dict(zip(ORDERS, CASES, strict=True)),
            "order": ORDERS, "driver": digest(Path(__file__).read_bytes()),
            "agent_receipt": False, "machine_refinement": False, "deployment_authority": False}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
