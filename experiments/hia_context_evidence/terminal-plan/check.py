"""Check the WSP terminal rule on two ISAs. Never load or execute target artifacts."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ARM = HERE.parent / "v5-arm-leaf"
X86 = HERE.parent / "v5-leaf-plan"
CORE = "ccad7143de5da67d7049c47f6d753bcb2f390a891ff034823ca746b323824fc0"
NAME = "wsp_terminal_majority"


def sha(raw):
    return sha256(raw).hexdigest()


def setup(roots):
    global verify, compiler, z, bv
    data = (HERE / "inputs.sha256").read_bytes()
    assert sha(data) == "3a953808168b2b730c3ae5236eb68a547fb89d4a722b012e3baa63f4589c1603"
    for line in data.decode().splitlines():
        tag, path = line.split("  ")
        assert sha((HERE / path).read_bytes()) == tag
    assert sha(Path("/lib/x86_64-linux-gnu/libLLVM.so.19.1").read_bytes()) == (
        "3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a")
    sys.path[:0] = [str(ARM), str(X86)]
    import verify
    verify_again, head = verify.setup(roots)
    from hia_leaf_plan import compiler
    z, bv = verify.core.z, verify.core.bv
    return verify_again, head


def spec(name, x):
    assert name == NAME
    action, word = x
    invalid = z.And(word != bv(1 << 63), z.UGT(word, bv(0x3ff0000000000000)))
    majority = z.And(word != bv(1 << 63), z.UGT(word, bv(0x3fe0000000000000)))
    decision = z.If(majority, bv(5), bv(4))
    return z.If(z.UGT(action, bv(5)), bv(7),
                z.If(invalid, bv(6), z.If(z.ULT(action, bv(4)), action, decision)))


def negative(checked):
    try:
        checked()
    except (verify.core.Reject, compiler.Reject) as exc:
        return exc.details["code"]
    raise ValueError("mutant accepted")


def replay(roots):
    verify_again, head = setup(roots)
    source = (HERE / "terminal.hepta").read_text()
    x = compiler.read_source(source)
    arm = verify.core.read_source(source)
    assert x.normalized["core_sha256"] == arm.normalized["core_sha256"] == CORE
    assert x.fn == arm.fn and x.fn["name"] == NAME
    x1 = compiler.read_source(x.normalized["source"])
    a1 = verify.core.read_source(arm.normalized["source"])
    assert x1.normalized["core_sha256"] == a1.normalized["core_sha256"] == CORE

    args = [z.BitVec(f"arg_{i}", 64) for i in range(2)]
    outputs, refusals, records, objects = {}, {}, {}, {}
    for plan_file in ("x86.plan", "small.plan"):
        plan = (HERE / plan_file).read_text()
        record, obj = compiler.check(x, plan)
        assert obj == compiler.check(x1, plan)[1]
        text = compiler.model.object_code(obj, NAME, 16)
        result, _ = compiler.model.machine(text, args, [])
        outputs[plan_file] = result
        objects[plan_file] = obj
        records[plan_file] = record
        for before, after in [("cmov.e rsi", "cmov.ne rsi"), ("cmov.a rax rcx => -", "cmov.ae rax rcx => -"),
                              ("cmov.b rax rdi", "cmov.be rax rdi"), ("=> action_valid", "=> terminal")]:
            assert plan.count(before) == 1
            refusals[plan_file + ":" + before] = negative(
                lambda: compiler.check(x, plan.replace(before, after)))

    def assemble_arm(plan):
        body, steps = verify.encoder.emit(arm, plan)
        assert (body, steps) == verify.encoder.emit(a1, plan)
        forms, listing = verify.decode.inspect(body, steps)
        proof, rows = prove(arm, forms, steps, listing, verify.machine.evaluate)
        return body, forms, proof, rows

    plan = (HERE / "arm.plan").read_text()
    text, forms, proof, rows = assemble_arm(plan)
    outputs["arm.plan"] = verify.machine.evaluate(forms, args, symbolic=True)[0]
    for target in verify.encoder.TARGETS:
        obj = verify.encoder.wrap(text, NAME, target)
        assert verify.encoder.bind(obj, NAME, target)[0] == text
        objects[target] = obj
    records["arm.plan"] = dict(text_sha256=sha(text), text_bytes=len(text), proof=proof,
                               instructions=rows, origins=arm.locations, plan_sha256=sha(plan.encode()))
    for before, after in [("csel.eq x2", "csel.ne x2"), ("csel.hi x3 x6", "csel.hs x3 x6"),
                          ("csel.lo x3", "csel.ls x3"), ("x9", "x8")]:
        assert before in plan
        refusals["arm.plan:" + before] = negative(lambda: assemble_arm(plan.replace(before, after)))
    assert list(refusals.values()).count("not_equivalent") == 11
    assert refusals["arm.plan:x9"] == "register"

    sys.path.insert(0, str(HERE))
    import increment

    def compact(plan):
        body, steps = increment.emit(arm, plan)
        assert (body, steps) == increment.emit(a1, plan)
        forms, listing = increment.inspect(body, steps)
        proof, rows = prove(arm, forms, steps, listing, increment.evaluate)
        return body, forms, proof, rows

    plan = (HERE / "csinc.plan").read_text()
    text, forms, proof, rows = compact(plan)
    outputs["csinc.plan"] = increment.evaluate(forms, args, symbolic=True)[0]
    for target in verify.encoder.TARGETS:
        obj = verify.encoder.wrap(text, NAME, target)
        assert verify.encoder.bind(obj, NAME, target)[0] == text
        objects["csinc/" + target] = obj
    records["csinc.plan"] = dict(text_sha256=sha(text), text_bytes=len(text), proof=proof,
                                instructions=rows, origins=arm.locations, plan_sha256=sha(plan.encode()))
    for before, after in [("csinc.ls x3", "csinc.lo x3"), ("csinc.ls x0", "csinc.lo x0"),
                          ("csinc.ls x0 x3 x7", "csel.ls x0 x3 x7"), ("x7", "x8")]:
        assert before in plan
        refusals["csinc.plan:" + before] = negative(lambda: compact(plan.replace(before, after)))
    assert list(refusals.values()).count("not_equivalent") == 14
    assert refusals["csinc.plan:x7"] == "register"

    goal = spec(NAME, args)
    core_value = verify.core.core(arm.fn, args)[0]
    values = [core_value, *outputs.values()]
    queries = [(i, item != goal) for i, item in enumerate(values)]
    queries += [(i, item != core_value) for i, item in enumerate(values[1:], len(values))]
    agreed = verify.core.query(queries, "terminal-both")
    verify_again()
    return dict(core_sha256=CORE, hepta=head, name=NAME, records=records, agreement=agreed,
                objects={k: dict(bytes=len(v), sha256=sha(v)) for k, v in objects.items()},
                refused=refusals, target_execution=False), objects


# Adapted from v5-arm-leaf/machine.py. Bind the new rule locally.
def prove(src, forms, steps, listing, evaluate):
    from core import FLAGS, RET, core, need, query
    params = src.fn["params"]
    x = [z.BitVec(f"arg_{i}", 64) for i in range(len(params))]
    expected, values = core(src.fn, x)
    actual, trace = evaluate(forms, x, symbolic=True)
    checks = []
    ledger = []
    for i, (step, form, asm, (value, deps, incoming)) in enumerate(
        zip(steps, forms, listing, trace, strict=True)
    ):
        name = step["anchor"]
        path = None
        if form == ["ret"]:
            relation = actual != expected
            checks.extend(
                [
                    (step["line"], relation),
                    (step["line"], actual != spec(src.fn["name"], x)),
                ]
            )
            path = RET
        elif name != "-":
            target = values[name]
            path = src.paths[name]
            if form[0] in ("cmp", "cmp.i") or form[0].startswith("ccmp."):
                need(src.operations.get(name) in FLAGS, "predicate_anchor")
                value = value[FLAGS[src.operations[name]]]
            elif z.is_bool(target):
                target = z.If(target, bv(1), bv(0))
            checks.append((step["line"], value != target))
        ledger.append(
            dict(
                pc=i * 4,
                asm=asm,
                line=step["line"],
                producer=step["producer"],
                direct=path,
                consumers=[],
                depends_on=deps,
                constant=src.paths.get(step["constant"]),
                parameters=[src.paths[params[j]["name"]] for j in incoming],
            )
        )
    for row in reversed(ledger):
        paths = {row["direct"]} if row["direct"] else set(row["consumers"])
        need(paths, "unused_support")
        for pc in row["depends_on"]:
            need(0 <= pc < row["pc"] and pc % 4 == 0, "dependency")
            parent = ledger[pc // 4]
            parent["consumers"] = sorted(set(parent["consumers"]) | paths)
    proof = query(checks, "a64_values_core_and_rule")
    return proof, ledger


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and len(sys.argv) == 4):
        raise SystemExit("use python3 -I -S -B check.py HEPTA Z3 CVC5")
    result, _ = replay(sys.argv[1:])
    print(json.dumps(result, sort_keys=True, indent=2))
