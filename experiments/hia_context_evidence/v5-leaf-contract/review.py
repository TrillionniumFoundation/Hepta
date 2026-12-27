"""Replay or check two explicit instruction plans and a shared return contract."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
X = HERE.parent / "v5-leaf-plan"
A = HERE.parent / "v5-arm-leaf"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def setup(roots):
    global arm, x86, contract, require, z
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use CPython 3.12 -I -S -B")
    for line in (HERE / "modules.sha256").read_text().splitlines():
        pin, rel = line.split("  ")
        path = HERE.parent / rel
        if path.resolve(strict=True) != path or sha(path.read_bytes()) != pin:
            raise ValueError("module identity")
    sys.path.extend([str(A), str(HERE)])
    import verify as arm
    import contract
    require = contract.require
    recheck, head = arm.setup(roots)
    sys.path.append(str(X))
    from hia_leaf_plan import compiler as x86
    require(head == "0785eef9cebb818efdf88cfb31617acaeb839466", "owner")
    z = arm.core.z
    return recheck


def check(q):
    keys = {"source", "contract", "x86_64", "aarch64"}
    require(type(q) is dict and set(q) == keys and all(type(v) is str and 0 < len(v) <= 65536
                                                      for v in q.values()), "fields", allowed=sorted(keys))
    src = arm.core.read_source(q["source"])
    name = src.fn["name"]
    allowed = ["weighted", "wsp_clock_select"]
    require(name in allowed, "entry", allowed=allowed)
    xs = x86.read_source(q["source"])
    canonical = src.normalized["source"]
    identity = src.normalized["core_sha256"]
    require(xs.normalized["source"] == canonical and xs.normalized["core_sha256"] == identity
            and xs.fn == src.fn and canonical.startswith("hia-asm.v1 "), "core_mismatch")
    ax, xx = arm.core.read_source(canonical), x86.read_source(canonical)
    require(ax.normalized["core_sha256"] == xx.normalized["core_sha256"] == identity
            and xx.fn == ax.fn == src.fn, "canonical")
    args = [z.BitVec("arg_"+str(i), 64) for i in range(len(src.fn["params"]))]
    params = {p["name"]: var for p, var in zip(src.fn["params"], args, strict=True)}
    pre, post, caps, witness = contract.parse(q["contract"], identity, params, z)
    core_value = arm.core.core(src.fn, args)[0]
    require(len(args) == 4, "arity")
    ref = arm.core.spec(name, args)
    # Both backends verify named values and returns without relying on the precondition.
    xf, xobj = x86.check(xs, q["x86_64"])
    xr = xf["receipt"]
    require(x86.emit(xx, q["x86_64"])[0] == xobj, "x86_canonical")
    xtext = x86.model.object_code(xobj, name, xr["alignment"])
    events = []
    xres, _ = x86.model.machine(xtext, args, events)
    body, steps = arm.encoder.emit(src, q["aarch64"])
    require((body, steps) == arm.encoder.emit(ax, q["aarch64"])
            == arm.encoder.emit(src, q["aarch64"]), "a64_canonical")
    bindings = {contract.X64: sha(xobj)}
    for target in arm.encoder.TARGETS:
        obj = arm.encoder.wrap(body, name, target)
        raw, _ = arm.encoder.bind(obj, name, target)
        require(raw == body and obj == arm.encoder.wrap(body, name, target), "object")
        bindings[target] = sha(obj)
    forms, listing = arm.decode.inspect(body, steps)
    aproof, amap = arm.machine.prove(src, forms, steps, listing)
    ares, _ = arm.machine.evaluate(forms, args, symbolic=True)
    usage = dict(x86_64=[len(xtext), len(events)], aarch64=[len(body), len(forms)])
    for row, arch in enumerate(("x86_64", "aarch64"), 5):
        require(all(u <= cap for u, cap in zip(usage[arch], caps[arch], strict=True)),
                "resource", row, arch=arch, observed=usage[arch], allowed=caps[arch])
    proof = arm.core.query([
        ("x86_core", xres != core_value), ("a64_core", ares != core_value),
        ("core_rule", core_value != ref), ("cross", xres != ares),
        ("post_core", z.And(pre, core_value != post)),
        ("post_x86", z.And(pre, xres != post)), ("post_arm", z.And(pre, ares != post)),
    ], "cross_target_return")
    return dict(ok=True, entry=name, core=identity, canonical_sha256=sha(canonical.encode()),
                inputs={k: sha(v.encode()) for k, v in q.items()}, objects=bindings,
                usage=usage, caps=caps, effects=[], local_stack=0, witness=witness,
                proof=proof, named_values={"x86_64": xr["proof"], "aarch64": aproof},
                maps={"x86_64": xr["instructions_sha256"], "aarch64": arm.core.digest(amap)},
                executed=False)


def checked(q):
    try:
        return check(q)
    except (contract.Error, arm.core.Reject, x86.Reject) as e:
        return dict(ok=False, diagnostic=e.details, executed=False)
    except (OverflowError, ValueError, RecursionError, TypeError, IndexError, KeyError, UnicodeError):
        return dict(ok=False, diagnostic=dict(code="malformed", phase="request"), executed=False)


def example(name, alternative=False, limited=False):
    contract_file = "tick_domain" if limited else name
    a = name + ("_ccmp" if alternative else "")
    return dict(source=(A / "samples" / (name+".hepta")).read_text(),
                contract=(HERE / (contract_file+".contract")).read_text(),
                x86_64=(X / "samples" / (name+".plan")).read_text(),
                aarch64=(A / "samples" / (a+".plan")).read_text())


def replay():
    reports = {}
    def record(key, item, expected=None):
        data = checked(item)
        if expected is None:
            require(data["ok"], "expected_accept", case=key, diagnostic=data.get("diagnostic"))
        else:
            require(not data["ok"] and data["diagnostic"]["code"] == expected,
                    "expected_refusal", case=key, expected=expected, got=data.get("diagnostic"))
        reports[key] = data
        return data

    weighted = example("weighted")
    tick = example("wsp_clock_select")
    ccmp = example("wsp_clock_select", True)
    domain = example("wsp_clock_select", True, True)
    w = record("weighted", weighted)
    c = record("clock", tick)
    d = record("clock_short", ccmp)
    narrow = record("clock_short_valid_ticks", domain)
    require(d["objects"] == narrow["objects"] and c["core"] == d["core"]
            and c["usage"]["aarch64"] == [20, 5] and d["usage"]["aarch64"] == [16, 4],
            "plan_binding")
    require(d["objects"][contract.X64] == c["objects"][contract.X64]
            and all(d["objects"][t] != c["objects"][t] for t in arm.encoder.TARGETS),
            "scope")
    v1 = arm.core.read_source(weighted["source"]).normalized["source"]
    norm = record("weighted_v1", dict(weighted, source=v1))
    v2 = tick["source"].replace("hia-asm.v1", "hia-asm.v2").replace("block entry(parent_word:u64,candidate_word:u64,actual_tick:u64,target_tick:u64)", "block entry(*)")
    sugar = record("clock_v2", dict(tick, source=v2))
    no_export = v2.replace("exports(wsp_clock_select)\n", "")
    record("export_not_sugar", dict(tick, source=no_export), "core")
    for a, b in ((w, norm), (c, sugar)):
        require(all(a[k] == b[k] for k in ("objects", "core", "canonical_sha256", "usage")),
                "author_syntax")

    def mutation(key, item, before, after, code, field="contract"):
        require(item[field].count(before) == 1, "mutation", case=key)
        record(key, dict(item, **{field: item[field].replace(before, after)}), code)
    mutation("empty_domain", tick, "requires true", "requires false", "witness_invalid")
    mutation("invalid_witness", domain, "0 1 6 6", "0 1 6 7", "witness_invalid")
    mutation("wrong_witness_length", domain, "0 1 6 6", "0 1 6", "witness_arity")
    mutation("not_a_word", weighted, "18446744073709551615", "18446744073709551616", "range")
    mutation("forged_core", tick, "877484ea", "f77484ea", "core")
    mutation("effect", weighted, "effects none", "effects write", "effects")
    mutation("local_stack", weighted, "stack-local 0", "stack-local 8", "stack")
    mutation("wrong_post", weighted, "sub add", "add add", "not_equivalent")
    mutation("tick_outside_domain", domain, "all ule $actual_tick 6 ule $target_tick 6",
             "true", "not_equivalent")
    mutation("tick_boundary", tick, "ule $actual_tick", "ult $actual_tick", "not_equivalent")
    mutation("self_reference", weighted, "$charge", "$result", "unbound_input")
    mutation("word_as_predicate", weighted, "requires true", "requires $gain", "sort")
    mutation("word_missing", weighted, " $charge", "", "expression_shape")
    mutation("predicate_as_word", weighted, "$charge", "true", "sort")
    mutation("too_many_terms", weighted, "$charge", "$charge 0", "extra_operands")
    mutation("deep", tick, "requires true", "requires "+"not "*17+"true", "expression_shape")
    mutation("noncanonical", weighted, "witness ", "witness  ", "field")
    mutation("duplicate", tick, "requires true", "requires true\nrequires true", "header")
    mutation("x86_text", weighted, "18 5", "13 5", "resource")
    mutation("x86_count", weighted, "18 5", "18 4", "resource")
    mutation("arm_text", weighted, "12 3", "11 3", "resource")
    mutation("arm_count", weighted, "12 3", "12 2", "resource")
    record("plan_too_long", dict(domain, aarch64=tick["aarch64"]), "resource")
    mutation("x86_result", weighted, "sub rax rcx", "add rax rcx", "not_equivalent", "x86_64")
    mutation("arm_result", weighted, "subs x0 x3", "subs x0 x2", "not_equivalent", "aarch64")
    record("unknown_key", dict(domain, extra="1"), "fields")
    return dict(reports=reports, pass_count=sum(v["ok"] for v in reports.values()),
                refusals=sum(not v["ok"] for v in reports.values()), executed=False)


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate_key")
    return d


def main(argv):
    if len(argv) != 3 and not (len(argv) == 4 and argv[3] in ("--check", "--example")):
        raise SystemExit("review.py HEPTA Z3 CVC5 [--check|--example]")
    recheck = setup(argv[:3])
    rc = 0
    if len(argv) == 3:
        out = replay()
    elif argv[3] == "--example":
        out = example("wsp_clock_select", True, True)
    else:
        try:
            raw = sys.stdin.buffer.read(256*1024+1)
            require(len(raw) <= 256*1024, "request_size")
            out = checked(json.loads(raw.decode("utf-8"), object_pairs_hook=unique))
        except contract.Error as e:
            out = dict(ok=False, diagnostic=e.details, executed=False)
        except (ValueError, RecursionError):
            out = dict(ok=False, diagnostic=dict(code="json", phase="request"), executed=False)
        if not out["ok"]:
            rc = 2
    recheck()
    print(json.dumps(out, sort_keys=True, indent=2, allow_nan=False))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
