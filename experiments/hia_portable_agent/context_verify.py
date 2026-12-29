"""Check a context product as data. Neither the producer nor the image is run."""
from __future__ import annotations

from base64 import b64decode, b64encode
from functools import lru_cache
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from context_artifact import planner, wire, pin, loop, need, FRAMES
import packed_loop as packed
import wide_fusion as wide
import sad_trial as sad
import proof_ranges as ranges

SCHEMA = "hepta.hia.context-verification.v1"
SAFETY = dict(execution_authorized=False, replacement_enabled=False, live_memory_checked=False,
              target_measured=False, caller_contract_proven=False, compiler_provenance_proven=False,
              full_isa_proved=False, product_executed=False, fallback="original")


def symbolic(fn, inputs):
    """Pure straight-line unsigned SSA. Reject any unknown operation."""
    block, = fn["blocks"]
    need(block["id"] == fn["entry"] and block["params"] == fn["params"] and
         fn["effects"] == [] and block["term"]["op"] == "ret", "function shape")
    widths = {"u8": 8, "u32": 32, "u64": 64}
    values = {p["name"]: z.Extract(widths[p["type"]]-1, 0, v)
              for p, v in zip(fn["params"], inputs, strict=True)}
    for op in block["ops"]:
        name = op["op"]
        out, = op["out"]
        args = [values[v] for v in op["args"]]
        if name == "int.cast":
            a, = args
            need(op["attrs"] == {"mode": "wrap"} and widths[out["type"]] >= a.size(), "widen only")
            value = z.ZeroExt(widths[out["type"]]-a.size(), a)
        else:
            need(not op["attrs"], "plain operation")
            if name == "select":
                test, a, b = args
                value = z.If(test, a, b)
            else:
                a, b = args
                need(name in ("int.add.wrap", "int.sub.wrap", "compare.lt"), "modeled operation")
                value = z.ULT(a, b) if name == "compare.lt" else a+b if name == "int.add.wrap" else a-b
        values[out["name"]] = value
    result, = block["term"]["values"]
    return values[result]


def source_step(request, expression, width):
    """Compare actual supplied Core with the arithmetic consumed by the loop checker."""
    rows = [z.BitVec("field"+str(i), 64) for i in range(6)]
    actual = z.BitVecVal(0, width)
    identities = []
    for term in request["terms"]:
        source = term["source"]
        core = loop.assemble_program(source)
        fn, = core.as_dict()["functions"]
        first = term.get("offset", 0)
        args = rows[first:first+len(fn["params"])]
        value = symbolic(fn, args)
        need(value.size() == width, "result width")
        actual = actual-value if term.get("sign") == "-" else actual+value
        identities.append(core.sha256)
    if expression == "sad":
        a, b = [v & 255 for v in rows[:2]]
        expected = z.If(z.UGE(a, b), a-b, b-a)
    else:
        need(len(expression) in (3, 5, 7, 9, 11) and
             expression[::2] == "abcdef"[:len(expression[::2])], "slot order")
        expected = z.BitVecVal(0, width)
        for sign, row in zip("+"+expression[1::2], rows):
            need(sign in "+-", "coefficient")
            value = z.Extract(width-1, 0, row)
            expected = expected+value if sign == "+" else expected-value
    step = loop.proof.obligation("supplied_core_to_row", actual != expected, rows)
    return identities, step


@lru_cache(maxsize=32)
def limits(strategy, width, count):
    if strategy in ("serial", "split"):
        return [loop.bounds(width, count)]
    if strategy == "packed":
        return [packed.bounds((count+1)//2)]
    if strategy in ("avx2", "avx512"):
        bits = 256 if strategy == "avx2" else 512
        saved = json.loads(loop.fixed(HERE/"inventory-static.json", ranges.cache.RECEIPT, 1 << 20))
        query, = [r["reads"] for r in saved["checks"] if r["bits"] == bits]
        details = ranges.decompose(bits, query)
        return [dict(name=r["lemma"], result=r["result"], smt2_sha256=r["query"],
                     instance_sha256=r["instance"]) for r in details["lemmas"]] + [query]
    need(strategy in ("sad_one", "sad_four"), "covered strategy")
    return sad.arithmetic()


def machine(expression, width, strategy, text):
    count = len(expression[::2])
    if expression == "sad":
        need(strategy in ("sad_one", "sad_four") and width == 64 and
             text == sad.reference(1 if strategy == "sad_one" else 4), "image template")
        relation = "sad_template_and_arithmetic"
        steps = []
    elif strategy in ("serial", "split"):
        step, _ = loop.transition(expression, width, "stream", strategy, text)
        relation, steps = "decoded_scalar_step", [step]
    elif strategy == "packed":
        relation = "decoded_packed_step"
        steps = [packed.transition(expression, width, text)]
    else:
        need(strategy in ("avx2", "avx512"), "wide template")
        bits = 256 if strategy == "avx2" else 512
        sha = wide.transition(bits, width, expression, text)
        relation = "four_row_template_and_projection"
        steps = [dict(name="four_row_"+str(bits), smt2_sha256=sha, result="unsat")]
    # The ledger still contains every use. Key cached proofs only by the
    # arguments their formulas depend on. The object-specific step above
    # always runs, including repeated submissions and grouped expressions.
    if strategy in ("serial", "split"):
        key = ("serial", width, count)
    elif strategy == "packed":
        key = ("packed", 0, 2*((count+1)//2))
    elif expression == "sad":
        key = ("sad_one", 0, 0)
    else:
        key = (strategy, 0, 0)
    return relation, steps + limits(*key)


def binary(product, field):
    raw = product[field+"_b64"]
    data = b64decode(raw, validate=True)
    need(b64encode(data).decode("ascii") == raw, "canonical product bytes")
    return data


def verify(args):
    need(z.get_version_string() == "4.15.4", "reviewed solver")
    need(set(args) == {"request", "proof_key", "timing_key", "product"}, "selection fields")
    request = planner.read_request(wire(args["request"]))
    plan = planner.plan_context(request)
    need(plan["status"] == "candidates", "current contract")
    selected, = [c for c in plan["candidates"] if c["proof_key"] == args["proof_key"]
                 and c["timing_key"] == args["timing_key"]]
    product = args["product"]
    need(set(product) == {"receipt", "object_b64", "image_b64"}, "whole product")
    receipt = product["receipt"]
    compiler = receipt["compiler"]
    need(compiler in (loop.COMPILER, FRAMES), "recognized producer identifier")
    obj, image = binary(product, "object"), binary(product, "image")
    ref = selected["reference"]
    need(pin(obj) == ref["object_sha256"] and pin(image) == ref["image_sha256"], "reference identities")
    expression, width = plan["plan"], plan["width"]
    symbol = "sad_bytes" if expression == "sad" else "fold_loop"
    bound = loop.bind_scalar_leaf_artifact(obj, image, symbol)
    text = bound["text"]
    need(pin(text) == ref["text_sha256"] and bound["entry"] == 0 and
         bound["text_vaddr"] == 4096, "object to image")
    expected = dict(schema="hepta.hia.context-artifact.v1", request_sha256=pin(wire(request)),
                    semantic_key=plan["semantic_key"], source_sha256=plan["source_sha256"],
                    proof_key=args["proof_key"], timing_key=args["timing_key"], plan=selected["name"],
                    symbol=symbol, compiler=compiler, reference=ref, requires=selected["requires"],
                    object_bytes=len(obj), image_bytes=len(image), text_bytes=len(text),
                    execution_authorized=False, replacement_enabled=False,
                    host_features_measured=False, caller_contract_proven=False)
    need(wire(receipt) == wire(expected), "receipt agreement")
    identities, source = source_step(request, expression, width)
    need(identities == [v["core"] for v in plan["inputs"]], "supplied Core identities")
    relation, steps = machine(expression, width, selected["name"], text)
    obligations = [source, *steps]
    need(all(item["result"] == "unsat" for item in obligations), "incomplete checks")
    return dict(schema=SCHEMA, status="checked_under_contract", semantic_key=plan["semantic_key"],
                proof_key=args["proof_key"], timing_key=args["timing_key"], cores=identities,
                checker_sha256=pin(Path(__file__).read_bytes()), z3=z.get_version_string(),
                request_sha256=pin(wire(request)), product_sha256=pin(wire(product)),
                receipt_sha256=pin(wire(receipt)), text_sha256=pin(text),
                relation=relation, obligations=obligations, **SAFETY)


def check(raw):
    try:
        return verify(planner.read_request(raw))
    except (ValueError, TypeError, KeyError, IndexError, OSError, AssertionError, RecursionError,
            OverflowError, z.Z3Exception):
        return dict(schema=SCHEMA, status="retain", reason="incomplete_or_inconsistent", **SAFETY)


if __name__ == "__main__":
    result = check(sys.stdin.buffer.read((1 << 17)+1))
    sys.stdout.buffer.write(wire(result)+b"\n")
    raise SystemExit(0 if result["status"] == "checked_under_contract" else 2)
