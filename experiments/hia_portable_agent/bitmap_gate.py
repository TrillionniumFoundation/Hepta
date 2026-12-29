"""Offline opt-in evidence check. No workload execution or live policy changes."""
from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bitmap_shift as shift
from bitmap_shift import app, loop, native, need, pin, wire

SCHEMA = "hepta.hia.bitmap-gate.v1"
PROGRAM = "26f4a82a96159fe7bc3ed87402e0fbfb114bb564f7808215d70b9dcb09866169"
PINS = {
    "bitmap_gate.hepta": "6481edc2a6fe425c0e90b2f3f8171ec609060031",
    "bitmap_qualifies.hepta": "8d3a544b3905677ccb1520c2eb4b3b39bb9724a3",
    "shift-482101.json": "162536a954a0f97ae0ecee313849138ed38974df",
    "shift-482102.json": "ef9b71365e9bf9f1a4aef74597c993c1572aa13f",
    "shift-482103.json": "cb218eaa6128e8611d57c1dd4207d644c991463e",
    "shift-482104.json": "98862c17e96a7119a695f4ce80a13f21c066036f",
    "shift-482105.json": "bc3d28997088a5b0beec74fff77b07da30f53777",
    "shift-482106.json": "458785712012967c2180d8215c94b75b3d824063",
    "shift-482107.json": "f2edc0b1bb7952296cb9cd46d69bf7fd7db451a1",
    "shift-482108.json": "e7ed41349185f731c666bf7e2df91ced83fee7a9",
    "shift.score.json": "d2b875049ffe6273664c2bbbdb4ab8beac1931d3",
    "bitmap_shift.py": "1c440a5398fd3706b05315d98b941d9d94ef4bdb",
}
HOST = "691257418e9cca90b377c8406121797f56ba2c9c230b7b829169be3bb50a8108"
CLANG = "68ba7963adf08270945bd2e7c027eb4efcd4bc924851b3b98a4c2ba0f1b0f484"
INCUMBENTS = ("clangxx_routed", "hia_adaptive", "clangxx_adaptive")
BUDGET = ("model_upper_ns", "other_upper_ns", "minimum_saving_ns")
FLAGS = ("target", "portfolio", "volume", "installed", "incumbent", "known_budget")
FULL = (1 << 64)-1


def fixed(name):
    data = (HERE/name).read_bytes()
    need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == PINS[name], name)
    return data


def evidence():
    """Rebuild all 32 individual balances per incumbent, including full fees."""
    fixed("bitmap_shift.py")
    shift.verify()
    score = json.loads(fixed("shift.score.json"))
    need(score["prediction_met"] is False and score["cpu_changes"] == 0, "suite identity")
    ledgers = {k: [] for k in INCUMBENTS}
    for seed in shift.SEEDS:
        run = json.loads(fixed(f"shift-{seed}.json"))
        need(all(run[k] == v for k, v in shift.identity().items()) and run["seed"] == seed,
             "measurement identity")
        need(run["host"]["image"] == HOST and run["clangxx"]["image"] == CLANG, "application")
        metric = shift.balance(run)
        need(metric == run["metrics"] == score["runs"][str(seed)], "replay balance")
        for variant in shift.VARIANTS:
            selected = [r for r in run["observations"] if r["group"] in ("shared", variant)]
            fees = metric[variant]["selection_ns"]
            for turn in (0, 1):
                total = {k: sum(r["ns"][turn][i] for r in selected)+fees.get(k, 0)
                         for i, k in enumerate(shift.PANEL)}
                for k in INCUMBENTS:
                    ledgers[k].append((total[k], total["hia_routed"]))
    need(all(len(rows) == 32 and all(0 < min(a, b) <= max(a, b) <= FULL for a, b in rows)
             for rows in ledgers.values()), "complete signed balances")
    return ledgers


def target():
    return dict(cpu="AMD Ryzen AI MAX+ 395", affinity=1, platform="Linux x86_64",
                abi=app.SCHEMA, host_sha256=HOST, clangxx_sha256=CLANG, selector_sha256=native.SELECTOR,
                emitter_sha256=native.prior.EMITTER, linker_sha256=loop.LINKER,
                verification_receipt_sha256=native.policy.RECEIPT)


def portfolio(variant):
    weights = shift.WEIGHTS if variant == "shifted" else "1"*20
    return [list(key) for key, n in zip(sorted(native.CASES), weights, strict=True) for _ in range(int(n))]


def request(variant="original", incumbent="clangxx_routed"):
    return dict(schema=SCHEMA, target=target(), portfolio=portfolio(variant),
                calls_per_cohort=256, installed=True, incumbent=incumbent,
                model_upper_ns=None, other_upper_ns=None, minimum_saving_ns=None)


def describe():
    return dict(schema=SCHEMA, flags=list(FLAGS), candidate="hia_routed", incumbents=list(INCUMBENTS),
                contexts={v: request(v) for v in shift.VARIANTS},
                terms="All amounts in ns per portfolio. Null means unknown. Include all extra "
                      "unmeasured costs in the upper bounds. A pass only supports offline review.")


def prepare(context, ledgers):
    need(type(context) is dict and set(context) == set(request()) and context["schema"] == SCHEMA,
         "request schema")
    need(type(context["incumbent"]) is str and type(context["installed"]) is bool and
         type(context["calls_per_cohort"]) is int and 0 <= context["calls_per_cohort"] <= FULL,
         "context types")
    values = [context[name] for name in BUDGET]
    need(all(v is None or type(v) is int and 0 <= v <= FULL for v in values), "u64 budget or null")
    matched = next((v for v in shift.VARIANTS if wire(context["portfolio"]) == wire(portfolio(v))), None)
    key = context["incumbent"]
    marks = (wire(context["target"]) == wire(target()), matched is not None,
             context["calls_per_cohort"] == 256, context["installed"], key in ledgers,
             None not in values)
    flags = sum(int(ok) << i for i, ok in enumerate(marks))
    rows = ledgers.get(key, [(0, 0)]*32)
    raw = pack("<68Q", flags, *(v or 0 for v in values), *(x for row in rows for x in row))
    floor = min(a-b for a, b in rows) if key in ledgers else None
    total = sum(values) if all(marks) else None
    accepted = total is not None and total < floor
    missing = [name for name, ok in zip(FLAGS, marks, strict=True) if not ok]
    reason = "unsupported" if missing else "positive_residual" if accepted else "insufficient_balance"
    meta = dict(context_sha256=pin(wire(context)), packet_sha256=pin(raw), incumbent=key,
                portfolio=matched, missing=missing, flags=flags, reason=reason,
                observed_minimum_ns=floor, required_ns=total,
                residual_ns=None if total is None else floor-total, expected=accepted)
    return raw, meta


def decide(context, ledgers, runner):
    raw, meta = prepare(context, ledgers)
    response = runner(raw)
    need(response == bytes([int(meta.pop("expected"))]), "HIA and integer arithmetic disagree")
    return dict(**meta, result="review" if response == b"\x01" else "retain",
                response_hex=response.hex(), deployed=False)


def validate_source():
    source, leaf = fixed("bitmap_gate.hepta"), fixed("bitmap_qualifies.hepta")
    need(source.endswith(leaf.split(b"\n", 2)[2]), "same typed function")
    info = {}
    for k, data in (("wrapper", source), ("qualifies", leaf)):
        core = loop.assemble_program(data)
        canonical = loop.render_assembly(core).encode()
        need(loop.assemble_program(canonical).canonical_bytes == core.canonical_bytes, "typed roundtrip")
        info[k] = dict(source=pin(data), core=core.sha256)
    return info


def budget_lemma():
    """Prove one guarded subtraction with a 65-bit suffix, then instantiate twice."""
    outcomes = {}
    def prove(name, statement, *premises):
        solver = z.SolverFor("QF_BV")
        solver.set(timeout=60000)
        solver.add(*premises)
        solver.add(z.Not(statement))
        result = solver.check()
        if result == z.unknown:
            raise ValueError(name+" unknown, "+solver.reason_unknown()+" (60000 ms)")
        if result == z.sat:
            raise ValueError(name+" sat, "+str(solver.model()))
        need(result == z.unsat, name+" unexpected proof status")
        outcomes[name] = "unsat"

    def wide(word):
        return z.ZeroExt(66-word.size(), word)

    x, y = z.BitVecs("x y", 64)
    tail = z.BitVec("tail", 65)
    # A 64-bit charge plus any 65-bit suffix fits in 66 bits. The
    # comparison against the wrapped difference is gated by y < x.
    step = z.And(z.ULT(y, x), z.ULT(wide(tail), wide(x-y))) == z.ULT(wide(y)+wide(tail), wide(x))
    prove("one_guard", step)
    pair = z.ZeroExt(1, x)+z.ZeroExt(1, y)
    combine = wide(pair) == wide(x)+wide(y)
    prove("sum_width", combine)

    flags, floor, model, extra, reserve = z.BitVecs("flags floor model extra reserve", 64)
    # These are instances of the two proved formulas with fresh, unconstrained
    # variables. No caller-provided hypotheses or timing values enter.
    second = z.substitute(step, (x, floor-model), (y, extra), (tail, z.ZeroExt(1, reserve)))
    charge = z.ZeroExt(1, extra)+z.ZeroExt(1, reserve)
    first = z.substitute(step, (x, floor), (y, model), (tail, charge))
    combine_costs = z.substitute(combine, (x, extra), (y, reserve))
    suffix = z.And(z.ULT(extra, floor-model), z.ULT(reserve, floor-model-extra))
    tail_ok = z.ULT(wide(extra)+wide(reserve), wide(floor-model))
    prove("second_guard", suffix == tail_ok, second)
    remaining = z.And(z.ULT(model, floor), tail_ok)
    full = z.ULT(wide(model)+wide(extra)+wide(reserve), wide(floor))
    prove("first_guard", remaining == full, first, combine_costs)

    # Retain the original complete assertion and its exact argument order.
    actual = z.And(flags == 63, z.ULT(model, floor), z.ULT(extra, floor-model),
                   z.ULT(reserve, floor-model-extra))
    balance = z.And(flags == 63, z.ULT(wide(model)+wide(extra)+wide(reserve), wide(floor)))
    prove("full", actual == balance, suffix == tail_ok, remaining == full)
    return dict(results=outcomes, timeout_ms_per_query=60000)


def fixtures(ledgers):
    for variant in shift.VARIANTS:
        for key, pairs in ledgers.items():
            start = request(variant, key)
            yield start
            floor = max(0, min(a-b for a, b in pairs))
            for a, b, c in ((0, 0, 0), (None, 0, 0), (0, None, 0), (0, 0, None),
                            (floor, 0, 0), (0, floor, 0), (0, 0, floor),
                            (max(floor-1, 0), 0, 0), (1, 2, max(0, floor-4)),
                            (1, 2, max(0, floor-3)), (FULL, FULL, FULL)):
                yield dict(start, model_upper_ns=a, other_upper_ns=b, minimum_saving_ns=c)
    valid = dict(request("original", "hia_adaptive"), model_upper_ns=0, other_upper_ns=0,
                 minimum_saving_ns=0)
    for change in (dict(calls_per_cohort=8), dict(installed=False), dict(incumbent="unknown"),
                   dict(portfolio=valid["portfolio"][:-1]), dict(target={}),
                   dict(target=dict(target(), affinity=0))):
        yield dict(valid, **change)


def check(ledgers, runner):
    cases = [decide(context, ledgers, runner) for context in fixtures(ledgers)]
    return dict(schema=SCHEMA, driver=pin(Path(__file__).read_bytes()), inputs=PINS,
                source=validate_source(), product=PROGRAM, context_sha256=pin(wire(describe())),
                subtraction=budget_lemma(), qualifying=sum(r["result"] == "review" for r in cases),
                floors_ns={k: min(a-b for a, b in rows) for k, rows in ledgers.items()},
                cases=cases)


def replay(path, ledgers):
    with path.open("rb") as handle:
        data = handle.read((1 << 20)+1)
    need(0 < len(data) <= 1 << 20, "gate report length")
    report = json.loads(data)
    replies = iter(report["cases"])
    expected = check(ledgers, lambda _: bytes.fromhex(next(replies)["response_hex"]))
    need(data == wire(expected)+b"\n", "gate replay")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--describe", action="store_true")
    action.add_argument("--decide", action="store_true", help="one JSON request from stdin")
    action.add_argument("--check", action="store_true")
    action.add_argument("--replay", type=Path)
    opts = parser.parse_args()
    if opts.describe:
        result = describe()
    elif opts.replay:
        result = replay(opts.replay, evidence())
    else:
        need(opts.compiler is not None, "fixed X required")
        compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
        ledgers = evidence()
        validate_source()
        with TemporaryDirectory(prefix="hia-gate-") as cwd:
            work = Path(cwd)
            program = loop.invoke(compiler, fixed("bitmap_gate.hepta"), work)
            need(pin(program) == PROGRAM, "gate program")
            def run(raw):
                return loop.invoke(program, raw, work)
            if opts.check:
                result = check(ledgers, run)
            else:
                data = sys.stdin.buffer.read(16385)
                need(0 < len(data) <= 16384, "request length")
                result = decide(json.loads(data), ledgers, run)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
