"""Official HIA source binding and all-input solver bridge.

Adapted from v5-leaf-plan. WSP specification from v5-wsp-timing/recertify.py.
"""

import hashlib
import json
from dataclasses import dataclass
import z3 as z
import cvc5

from hepta.hia_agent_assembly import (
    canonicalize_assembly,
    assemble_program,
    HIAAssemblyRejected,
)
from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS

HEADER = "hia-a64-leaf.v1"
TARGET = "target aarch64 aapcs64"
ARGUMENTS = tuple(f"x{i}" for i in range(6))
FLAGS = {
    "compare.eq": "eq",
    "compare.ge": "hs",
    "compare.gt": "hi",
    "compare.lt": "lo",
    "compare.le": "ls",
}
MAX_SOURCE = 32768
MAX_OPS = 128
OPS = {
    "int.add.wrap",
    "int.sub.wrap",
    "int.mul.wrap",
    "const",
    "bit.and",
    "bit.or",
    "bit.xor",
    *FLAGS.keys(),
    "bool.and",
    "bool.or",
    "select",
}
BLOCK = "/functions/0/blocks/0"
RET = BLOCK + "/term"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def wire(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
    ).encode()


def digest(value):
    return sha(wire(value))


class Reject(ValueError):
    def __init__(self, code, phase="model", **info):
        self.details = {"code": code, "phase": phase, **info}
        super().__init__(code)


def need(condition, code, phase="model", **info):
    if not condition:
        raise Reject(code, phase, **info)


@dataclass
class Source:
    source: bytes
    normalized: dict
    fn: dict
    header: list
    paths: dict
    operations: dict
    locations: dict
    constants: dict


def read_source(source):
    need(type(source) is str and 0 < len(source) <= MAX_SOURCE, "source_size", "source")
    raw = source.encode()
    need(len(raw) <= MAX_SOURCE, "source_size", "source")
    try:
        n = canonicalize_assembly(raw, include_provenance=True)
        p = assemble_program(raw)
        q = assemble_program(n["source"])
    except HIAAssemblyRejected as e:
        raise Reject(
            e.code,
            "source",
            message=str(e),
            source_span=e.source_span,
            source_line=e.line,
            column=e.column,
        ) from e
    need(
        p.canonical_bytes == q.canonical_bytes
        and p.sha256 == n["core_sha256"]
        and sha(raw) == n["source_sha256"],
        "normalization",
        "source",
    )
    doc = p.as_dict()
    need(
        p.structured_bytes is None
        and len(doc["functions"]) == 1
        and doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"),
        "one_primitive_v8_v9",
        "profile",
    )
    fn = doc["functions"][0]
    symbol = fn["name"]
    need(
        symbol not in IMPORTS | _LOADER_HOOKS and not symbol.startswith("__hia_"),
        "reserved_name",
        "profile",
    )
    need(
        1 <= len(fn["params"]) <= 6
        and all(v["type"] == "u64" for v in fn["params"])
        and fn["returns"] == ["u64"]
        and doc.get("exports", [symbol]) == [symbol],
        "scalar_abi",
        "profile",
    )
    need(not fn["effects"] and len(fn["blocks"]) == 1, "single_pure_block", "profile")
    b = fn["blocks"][0]
    need(
        b["params"] == fn["params"]
        and b["id"] == fn["entry"]
        and b["term"]["op"] == "ret"
        and len(b["ops"]) <= MAX_OPS,
        "block_shape",
        "profile",
    )
    paths = {a["name"]: f"/functions/0/params/{i}" for i, a in enumerate(fn["params"])}
    locations = {a["path"]: a for a in n["normalization_provenance"]["nodes"]}
    operations = {}
    constants = {}
    for i, row in enumerate(b["ops"]):
        path = BLOCK + f"/ops/{i}"
        need(
            row["op"] in OPS
            and len(row["out"]) == 1
            and row["out"][0]["type"] in ("u64", "bool"),
            "unsupported_operation",
            "profile",
            operation=row["op"],
            origin=locations[path],
        )
        name = row["out"][0]["name"]
        operations[name] = row["op"]
        paths[name] = path
        if row["op"] == "const":
            need(
                row["out"][0]["type"] == "u64",
                "constant_type",
                "profile",
                origin=locations[path],
            )
            constants[name] = row["attrs"]["value"]
    head = [HEADER, TARGET, "core " + p.sha256, "entry " + symbol]
    head += [f"bind {arg['name']} {reg}" for arg, reg in zip(fn["params"], ARGUMENTS)]
    return Source(raw, n, fn, head, paths, operations, locations, constants)


def bv(value):
    return z.BitVecVal(value, 64)


# Closed SSA interpreter and dual-solver bridge adapted from v5-wsp-timing.
def core(fn, x):
    # Interpret only the finite primitive vocabulary of this scalar profile.
    d = {a["name"]: b for a, b in zip(fn["params"], x, strict=True)}
    (block,) = fn["blocks"]
    assert fn["params"] == block["params"] and all(
        q["type"] == "u64" for q in fn["params"]
    )
    dispatch = {
        "int.add.wrap": lambda a, b: a + b,
        "int.sub.wrap": lambda a, b: a - b,
        "int.mul.wrap": lambda a, b: a * b,
        "bit.xor": lambda a, b: a ^ b,
        "bit.and": lambda a, b: a & b,
        "bit.or": lambda a, b: a | b,
        "select": z.If,
        "bool.or": z.Or,
        "bool.and": z.And,
        "compare.eq": lambda a, b: a == b,
        "compare.lt": z.ULT,
        "compare.le": z.ULE,
        "compare.gt": z.UGT,
        "compare.ge": z.UGE,
    }
    for r in block["ops"]:
        (out,) = r["out"]
        op = r["op"]
        v = (
            bv(r["attrs"]["value"])
            if op == "const"
            else dispatch[op](*[d[k] for k in r["args"]])
        )
        assert out["name"] not in d and (
            (z.is_bv(v) and out["type"] == "u64")
            or (z.is_bool(v) and out["type"] == "bool")
        )
        d[out["name"]] = v
    (out,) = block["term"]["values"]
    assert block["term"]["op"] == "ret"
    return d[out], d


def permute(predicate):
    """For cvc5 only, commute bvadd/bvmul in a shared DAG and prove both identities."""
    memo = {}
    count = 0
    ops = (z.Z3_OP_BADD, z.Z3_OP_BMUL)

    def walk(node):
        nonlocal count
        key = node.get_id()
        if key in memo:
            return memo[key]
        children = node.children()
        if not children:
            memo[key] = node
            return node
        kids = [walk(c) for c in children]
        if (
            node.decl().kind() in ops
            and len(kids) == 2
            and kids[0].hash() > kids[1].hash()
        ):
            kids.reverse()
            count += 1
        result = node.decl()(*kids)
        memo[key] = result
        return result

    sorted_predicate = walk(predicate)
    if not count:
        return predicate, 0
    x, y = z.BitVecs("lemma_x lemma_y", 64)
    return z.Or(sorted_predicate, x + y != y + x, x * y != y * x), count


def query(items, phase):
    """Reject any mismatched assertion. Unknown or timeout never counts as success."""
    need(bool(items), "empty assertions")
    predicate = z.Or(*[bad for _, bad in items])
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=2000)
    solver.add(predicate)

    def serialize(s):
        smt = "(set-logic QF_BV)\n" + s.sexpr() + "\n(check-sat)\n"
        need(len(smt) <= 2**20, "query limit")
        return smt

    original = serialize(solver)
    zans = solver.check()
    if zans == z.sat:
        model = solver.model()
        bad = [
            line
            for line, cond in items
            if z.is_true(model.eval(cond, model_completion=True))
        ]
        raise Reject("not_equivalent", phase, lines=bad)
    need(zans == z.unsat, "solver_unknown", phase, solver="z3")
    reordered, swaps = permute(predicate)
    printer = z.SolverFor("QF_BV")
    printer.add(reordered)
    smt = serialize(printer)
    other = cvc5.Solver()
    other.setOption("tlimit-per", "2000")
    parser = cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt, "hia-plan")
    answers = []
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        value = command.invoke(other, parser.getSymbolManager()).strip()
        if value:
            answers.append(value)
    need(answers == ["unsat"], "solver_inconclusive", phase, solver="cvc5")
    return {
        "z3_query_sha256": sha(original.encode()),
        "cvc5_query_sha256": sha(smt.encode()),
        "cvc5_commuted_bvadd_bvmul_nodes": swaps,
        "assertions": len(items),
        "z3": "unsat",
        "cvc5": "unsat",
    }


def spec(name, x):
    def finite(word):
        return z.Extract(62, 52, word) != 2047

    def negative(word):
        return z.Extract(63, 63, word) == 1

    def nonnegative(word):
        return z.Or(z.Not(negative(word)), z.Extract(62, 0, word) == 0)

    if name == "wsp_clock_select":
        parent, candidate, tick, want = x
        return z.If(z.And(tick == want, z.ULT(tick, bv(7))), candidate, parent)
    if name == "wsp_local_fosd_select":
        a, b, cdf, mean, scope = x
        allow = z.And(
            z.Or(a == 1, a == 2, a == 3),
            z.Or(b == 0, b == 4, b == 5),
            finite(cdf),
            nonnegative(cdf),
            finite(mean),
            nonnegative(mean),
            z.Extract(62, 0, mean) != 0,
            scope == 1,
        )
        return z.If(allow, b, a)
    if name == "weighted":
        value, gain, bias, charge = x
        return value * gain + bias - charge
    if name == "merge_bits":
        a, b, mask = x
        return (a & mask) | b
    assert name == "wsp_quality_gate"
    m, r, c, j, minimum, scope = x
    # The public diagnostic mask uses comparisons of binary64 encodings even
    # on nonfinite words. Semantic acceptance of the final mask is separate.
    errors = [
        z.Or(*[z.Not(finite(q)) for q in x[:5]]),
        z.Not(nonnegative(m)),
        z.Not(nonnegative(r)),
        z.Not(nonnegative(c)),
        z.Or(negative(j), z.ULE(j, minimum)),
        negative(minimum),
        scope != 2,
    ]
    result = bv(0)
    for k, cond in enumerate(errors):
        result = result | z.If(cond, bv(1 << k), bv(0))
    return result
