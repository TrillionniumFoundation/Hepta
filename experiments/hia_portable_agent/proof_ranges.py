"""Decompose the existing four-row proof without changing its SMT assertion.

A fresh solver first proves each conditional lemma over arbitrary unsigned
64-bit operands. The final solver checks the previous, digest-pinned query
with only instances of these proven implications added. Unknown always fails.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import platform
import shutil
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inventory_cache as cache
from inventory_cache import (original, wide, base, loop, N, HORIZONS, REQUEST, pin, wire, clock,
                             observe, need)

SCHEMA = "hepta.hia.inventory.range-proof.v1"
SPAN = loop.SPAN
FULL = base.FULL


def script(regs, assertion):
    lines = ["(set-logic QF_BV)"]
    lines.extend(f"(declare-fun {v.decl().name()} () (_ BitVec 64))" for v in regs)
    lines.extend(["(assert " + assertion.sexpr() + ")", "(check-sat)", ""])
    return "\n".join(lines)


def check(smt, name, instances=()):
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=60000, random_seed=0)
    solver.from_string(smt)
    need(len(solver.assertions()) == 1, "one violation per query")
    if instances:
        solver.add(*instances)
    answer = solver.check()
    if answer == z.unknown:
        raise ValueError(name + ": " + solver.reason_unknown())
    need(answer == z.unsat, "counterexample " + name)


def read_failures(start, size):
    bad = []
    for off in range(0, 192, size):
        address = start + off
        end = address + size
        bad.extend([z.ULT(address, start), z.ULT(end, address),
                    z.UGT(end, start+192), address & 7 != 0])
    return bad


def decompose(bits, receipt):
    need(bits in (256, 512) and SPAN == N*48 and N == 32768, "fixed table")
    size = bits//8
    block, ptr = z.BitVecs("block ptr", 64)
    remaining = N - 4*block
    displacement = 192*block
    at = ptr + displacement
    valid_block = z.ULT(block, N//4)
    valid_origin = z.ULE(ptr, FULL-SPAN)
    pre = z.And(valid_block, valid_origin, ptr & 7 == 0)
    bad = [z.ULT(remaining, 4), z.UGE(remaining-4, remaining),
           (remaining-4 != 0) != z.ULT(block+1, N//4),
           z.ULT(at, ptr), z.UGT(at+192, ptr+SPAN), at+192 != ptr+192*(block+1)]
    bad.extend(read_failures(at, size))
    # Before adding any lemmas, bind the complete problem to the original
    # inventory-static.json query. No operand, premise or check is removed.
    smt = script([block, ptr], z.And(pre, z.Or(*bad)))
    digest = pin(smt.encode("ascii"))
    need(receipt == dict(name="four_row_bounds", result="unsat", smt2_sha256=digest),
         "changed address query")

    proofs, instances = [], []
    def prove(label, regs, premise, conclusion, substitutions=()):
        query = script(regs, z.And(premise, z.Not(conclusion)))
        check(query, label)
        implication = z.Implies(premise, conclusion)
        applied = z.substitute(implication, *substitutions) if substitutions else implication
        instances.append(applied)
        proofs.append(dict(lemma=label, result="unsat", query=pin(query.encode("ascii")),
                           instance=pin(applied.sexpr().encode("ascii"))))

    def offset_ok(d):
        return z.And(z.ULE(d, SPAN-192), d & 7 == 0)

    def block_start_ok(a):
        return z.And(z.ULE(a, FULL-192), a & 7 == 0)

    # 1. Establish the rank and range of the relative displacement without
    #    introducing a symbolic address into the multiplication by 192.
    prove("rank_and_offset", [block], valid_block,
          z.And(offset_ok(displacement), *[z.Not(b) for b in bad[:3]]))
    # 2. Prove the address recurrence as a modular identity for any block.
    prove("recurrence", [block, ptr], z.BoolVal(True), z.Not(bad[5]))
    # 3. A generic offset within the table cannot wrap either the starting
    #    address or the end of a complete block. Then substitute 192*block.
    d = z.BitVec("offset", 64)
    point = ptr+d
    prove("translate_no_wrap", [ptr, d], z.And(valid_origin, ptr & 7 == 0, offset_ok(d)),
          z.And(block_start_ok(point), z.Not(z.ULT(point, ptr)),
                z.Not(z.UGT(point+192, ptr+SPAN))), [(d, displacement)])
    # 4. Each vector read lies in a generic nonwrapping 192-byte block.
    a = z.BitVec("start", 64)
    prove("reads_no_wrap", [a], block_start_ok(a),
          z.And(*[z.Not(f) for f in read_failures(a, size)]), [(a, at)])
    # The original assertion must still be UNSAT. The added formulas are
    # conditional implications with universally proven antecedent handling.
    check(smt, "four_row_bounds", instances)

    # Independent concrete controls. The final read ending one byte too
    # late is illegal. Omitting the origin upper bound allows one-past wrap.
    last = z.BitVecVal(N//4-1, 64)
    origin = z.BitVecVal(256, 64)
    violation = z.And(pre, z.UGT(at+(192-size)+size+1, at+192))
    wrap = z.And(valid_block, ptr & 7 == 0, z.Not(valid_origin), z.Or(*bad))
    need(z.is_true(z.simplify(z.substitute(violation, (block, last), (ptr, origin)))),
         "one-byte overread control")
    need(z.is_true(z.simplify(z.substitute(wrap, (block, z.BitVecVal(0, 64)),
                                          (ptr, z.BitVecVal(FULL-SPAN+1, 64))))),
         "one-past wrap control")
    return dict(original=receipt, bits=bits, lemmas=proofs, final_result="unsat", controls=2)


def certify(context, compiler, paths, work):
    """Time the same single-plan review as inventory_cache.product(True)."""
    begin = clock()
    offer, proof = cache.approved(context)
    need(original.propose(context) == offer, "Core and fusion equivalence")
    checked = clock()
    tools = []
    for path, src, target in (
        (HERE/"wide_loop.hepta", wide.SOURCE, wide.PRODUCER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, src, 1 << 17)
        tool = loop.invoke(compiler, raw, work)
        need(pin(tool) == target, "pinned HIA producer")
        parsed = loop.assemble_program(raw)
        normal = loop.render_assembly(parsed).encode()
        need(loop.assemble_program(normal).canonical_bytes == parsed.canonical_bytes and
             loop.invoke(compiler, normal, work) == tool, "independent canonical rebuild")
        tools.append(tool)
    rebuilt = clock()
    emit, link = tools
    plan = offer["binding"]["plan"]
    obj = loop.invoke(emit, bytes.fromhex(offer["packets"]["256"]), work)
    image = loop.invoke(link, obj, work)
    need(pin(obj) == proof["object"] and pin(image) == proof["image"], "certified product")
    bound = loop.bind_scalar_leaf_artifact(obj, image, "fold_loop")
    code = bound["text"]
    symbol = {"name": "fold_loop", "offset": 0, "size": len(code), "global": True}
    need(bound["entry"] == 0 and bound["text_vaddr"] == 4096 and pin(code) == proof["text"] and
         code == wide.prefix(256) + wide.tail(plan, 64) and
         loop._reference_write_elf_object(code, [symbol], []) == obj, "whole object")
    wide.crosscheck(paths["objdump"], work, 256)
    need(wide.transition(256, 64, plan, code) == proof["step"], "arithmetic")
    emitted = clock()
    evidence = decompose(256, proof["reads"])
    end = clock()
    cost = dict(core=checked-begin, canonical_build=rebuilt-checked, emit_link_verify=emitted-rebuilt,
                address=end-emitted)
    need(sum(cost.values()) == end-begin, "cost accounting")
    return dict(proof=evidence, cost_ns=cost, total_ns=end-begin)


def identity(context):
    return dict(schema=SCHEMA, context=pin(wire(context)), driver=pin(Path(__file__).read_bytes()), base=cache.identity(context),
                solver=z.get_version_string())


def metrics(report):
    certificate = report["certification"]
    costs = certificate["cost_ns"]
    need(set(costs) == {"core", "canonical_build", "emit_link_verify", "address"} and
         all(type(x) is int and x > 0 for x in costs.values()) and
         sum(costs.values()) == report["recertification_ns"] == certificate["total_ns"],
         "audit budget")
    return dict(**cache.summary(report), recertification_breakdown_ns=costs)


def replay(path, context):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report size")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and
         0 <= report["seed"] < 1 << 32, "canonical report")
    need(all(report[k] == v for k, v in identity(context).items()), "identity")
    offer, proof = cache.approved(context)
    need(offer == original.propose(context), "verified request")
    plan = offer["binding"]["plan"]
    text = wide.prefix(256)+wide.tail(plan, 64)
    need(pin(text) == proof["text"] and wide.transition(256, 64, plan, text) == proof["step"]
         and decompose(256, proof["reads"]) == report["certification"]["proof"], "approved arithmetic")
    for expected, row in zip(cache.training(), report["training"], strict=True):
        need(all(row[k] == v for k, v in expected.items()), "training data or order")
    for j, (n, trace) in enumerate(zip(2*HORIZONS, report["traces"], strict=True)):
        seed = report["seed"]*4+j
        need(trace["tables"] == [meta for _, meta in original.holdout(seed)] and
             trace["order"] == pin(wire(list(original.sequence(seed, n)))), "test tables and order")
    result = metrics(report)
    need(result == report["metrics"], "statistics")
    return result


def run(opts, raw, context):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32 and context["horizons"] == list(HORIZONS), "fixed protocol")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True)
             for k in ("gxx", "ld", "objdump")}
    report = identity(context)
    with TemporaryDirectory(prefix="hia-inventory-cache-") as cwd, ExitStack() as stack:
        work = Path(cwd)
        if opts.static_only:
            report["certification"] = certify(context, compiler, paths, work)
            return report
        old, baseline, report["incumbent"] = original.incumbent(stack, compiler, work, paths)
        session = cache.Session(stack, compiler, paths, work, old)
        requests, routes = [], []
        for n in 2*HORIZONS:
            request, route = session.admit(raw, n)
            requests.append(request)
            routes.append(route)
        report.update(seed=opts.seed, training=session.training, requests=requests, traces=[],
                      frozen=pin(wire([cache.fit(session.training), requests])))
        # No test data or timings were available to the selector above.
        for j, (req, route) in enumerate(zip(requests, routes, strict=True)):
            seed = opts.seed*4+j
            tables = original.holdout(seed)
            trace = original.run_trace(seed, req["choice"], session.calls, tables, route)
            trace["order"] = pin(wire(list(original.sequence(seed, req["choice"]["horizon"]))))
            need(all(pin(bytes(table)) == meta["table"] for table, meta in tables), "input writes")
            trace["tables"] = [meta for _, meta in tables]
            report["traces"].append(trace)
        observe(*baseline)
        observe(*session.mapping)
        # Independently repeat the expensive AVX2-only verification after
        # the measured session so no newly generated code can seed the cache.
        report["certification"] = certify(context, compiler, paths, work)
        report["recertification_ns"] = report["certification"]["total_ns"]
        report["metrics"] = metrics(report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    action.add_argument("--prove", action="store_true")
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=950081)
    cli.add_argument("--gxx", default="g++")
    cli.add_argument("--ld", default="ld")
    cli.add_argument("--objdump", default="objdump")
    opts = cli.parse_args()
    raw = REQUEST.read_bytes()
    context = json.loads(raw)
    if opts.prove:
        report = json.loads(loop.fixed(HERE/"inventory-static.json", cache.RECEIPT, 1 << 20))
        result = [decompose(row["bits"], row["reads"]) for row in report["checks"]]
    else:
        result = replay(opts.replay, context) if opts.replay else run(opts, raw, context)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
