"""Complete WSP scalar contracts shared by x86-64 and AArch64.

The cross-target check extends v5-leaf-contract/review.py. The nine-line
grammar is the unchanged v1 parser. The three CCMP modules are pinned.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
A = HERE.parent / "v5-arm-leaf"
X = HERE.parent / "v5-leaf-plan"
NEW = HERE.parent / "v5-arm-ccmp"
QU = "wsp_quality_gate"
FO = "wsp_local_fosd_select"
COUNTS = {"weighted": 4, "wsp_clock_select": 4, QU: 6, FO: 5}
MODULES = "3a46a2f202559832a771ca43c8ee3e52f1c851c80056c6c893f6b5dd723b48b9"


def sha(raw):
    return sha256(raw).hexdigest()


def wire(v):
    return json.dumps(
        v, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
    ).encode()


def files():
    path = HERE / "modules.sha256"
    data = path.read_bytes()
    if path.resolve(strict=True) != path or sha(data) != MODULES:
        raise ValueError("module lock")
    for line in data.decode().splitlines():
        pin, name = line.split("  ")
        p = HERE.parent / name
        if p.resolve(strict=True) != p or not p.is_file() or sha(p.read_bytes()) != pin:
            raise ValueError("module identity")


def setup(roots):
    global arm, x86, contract, require, z, anchors
    if not (
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode
        and sys.version_info[:2] == (3, 12)
    ):
        raise SystemExit("use CPython 3.12 -I -S -B")
    sys.pycache_prefix = os.devnull
    files()
    original = sys.path[:]
    try:
        sys.path.extend([str(NEW), str(A), str(HERE)])
        import verify as arm
        import contract

        require = contract.require
        anchors = json.loads((HERE / "anchors.json").read_bytes())
        recheck, head = arm.setup(roots)
        sys.path.append(str(X))
        from hia_leaf_plan import compiler as x86

        require(
            head == anchors["hepta"] == "0785eef9cebb818efdf88cfb31617acaeb839466",
            "checkout",
        )
        z = arm.core.z
        modules = [
            (contract, HERE / "contract.py"),
            (arm, A / "verify.py"),
            (arm.core, A / "core.py"),
        ]
        modules.extend(
            (m, NEW / (m.__name__ + ".py"))
            for m in (arm.encoder, arm.decode, arm.machine)
        )
        modules.extend(
            (
                sys.modules["hia_leaf_plan" + ("." + n if n != "__init__" else "")],
                X / "hia_leaf_plan" / (n + ".py"),
            )
            for n in ("__init__", "base", "model", "compiler")
        )
        require(
            all(Path(m.__file__).resolve(strict=True) == file for m, file in modules),
            "loaded_module",
        )
    finally:
        sys.path[:] = original

    def complete():
        files()
        recheck()

    return complete


def check(q, details=None):
    keys = {"source", "contract", "x86_64", "aarch64"}
    require(
        type(q) is dict
        and set(q) == keys
        and all(type(v) is str and 0 < len(v) <= 65536 for v in q.values()),
        "fields",
        allowed=sorted(keys),
    )
    src = arm.core.read_source(q["source"])
    name = src.fn["name"]
    allowed = list(COUNTS)
    require(name in allowed, "entry", allowed=allowed)
    xs = x86.read_source(q["source"])
    canonical = src.normalized["source"]
    identity = src.normalized["core_sha256"]
    require(
        xs.normalized["source"] == canonical
        and xs.normalized["core_sha256"] == identity
        and xs.fn == src.fn
        and canonical.startswith("hia-asm.v1 "),
        "core_mismatch",
    )
    ax, xx = arm.core.read_source(canonical), x86.read_source(canonical)
    require(
        ax.normalized["core_sha256"] == xx.normalized["core_sha256"] == identity
        and xx.fn == ax.fn == src.fn,
        "canonical",
    )
    args = [z.BitVec("arg_" + str(i), 64) for i in range(len(src.fn["params"]))]
    params = {p["name"]: var for p, var in zip(src.fn["params"], args, strict=True)}
    pre, post, caps, witness = contract.parse(q["contract"], identity, params, z)
    require(
        identity == anchors["cores"][name],
        "unreviewed_core",
        2,
        required=anchors["cores"][name],
    )
    core_value = arm.core.core(src.fn, args)[0]
    require(len(args) == COUNTS[name], "arity")
    ref = arm.core.spec(name, args)
    # Both backends verify named values and returns without relying on the precondition.
    xf, xobj = x86.check(xs, q["x86_64"])
    xr = xf["receipt"]
    require(x86.emit(xx, q["x86_64"])[0] == xobj, "x86_canonical")
    xtext = x86.model.object_code(xobj, name, xr["alignment"])
    events = []
    xres, _ = x86.model.machine(xtext, args, events)
    body, steps = arm.encoder.emit(src, q["aarch64"])
    require(
        (body, steps)
        == arm.encoder.emit(ax, q["aarch64"])
        == arm.encoder.emit(src, q["aarch64"]),
        "a64_canonical",
    )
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
        require(
            all(u <= cap for u, cap in zip(usage[arch], caps[arch], strict=True)),
            "resource",
            row,
            arch=arch,
            observed=usage[arch],
            allowed=caps[arch],
        )
    checks = [
        ("x86_core", xres != core_value),
        ("a64_core", ares != core_value),
        ("core_rule", core_value != ref),
        ("cross", xres != ares),
        ("post_core", z.And(pre, core_value != post)),
        ("post_x86", z.And(pre, xres != post)),
        ("post_arm", z.And(pre, ares != post)),
    ]
    phase = "cross_target_return"
    if name in (QU, FO):
        # Separate the unconditional equalities from the guarded postconditions.
        # This is a fixed decomposition, never a retry after an unknown result.
        groups = {
            "unconditional": arm.core.query(checks[:4], phase),
            "postconditions": arm.core.query(checks[4:], phase),
        }
        require(all(p["z3"] == p["cvc5"] == "unsat" for p in groups.values()), "proof")
        proof = dict(
            groups=groups,
            assertions=sum(p["assertions"] for p in groups.values()),
            z3="unsat",
            cvc5="unsat",
        )
    else:
        proof = arm.core.query(checks, phase)
    if details is not None:
        # Local replay metadata only. The wire response never contains machine bytes.
        details.update(
            args=args,
            pre=pre,
            post=post,
            core=core_value,
            ref=ref,
            x86=xres,
            arm=ares,
            xlist=xf["instructions"],
            xobj=xobj,
            arm_text_sha256=sha(body),
            arm_forms=forms,
            canonical=canonical,
        )
    return dict(
        ok=True,
        entry=name,
        core=identity,
        canonical_sha256=sha(canonical.encode()),
        inputs={k: sha(v.encode()) for k, v in q.items()},
        objects=bindings,
        usage=usage,
        caps=caps,
        effects=[],
        local_stack=0,
        witness=witness,
        proof=proof,
        named_values={"x86_64": xr["proof"], "aarch64": aproof},
        maps={"x86_64": xr["instructions_sha256"], "aarch64": arm.core.digest(amap)},
        executed=False,
    )


def diagnostic(field, error, q):
    d = dict(error.details)
    d["field"] = field
    if field == "contract" and d.get("code") == "resource":
        d.update(
            exceeded=[
                label
                for label, u, v in zip(
                    ("text_bytes", "instructions"), d["observed"], d["allowed"]
                )
                if u > v
            ]
        )
    if field == "contract" and any(
        str(v).startswith("post_") for v in d.get("lines", [])
    ):
        d["line"] = 8
    line = d.get("line") or d.get("plan_line") or d.get("source_line")
    if line is None and field in ("x86_64", "aarch64"):
        line = next((n for n in d.get("lines", []) if type(n) is int), None)
    if type(line) is int and line > 0 and type(q) is dict and type(q.get(field)) is str:
        rows = q[field].splitlines(keepends=True)
        if line <= len(rows):
            start = len("".join(rows[: line - 1]).encode())
            d["edit_span"] = {
                "line": line,
                "byte_start": start,
                "byte_end": start + len(rows[line - 1].rstrip("\r\n").encode()),
            }
    return dict(ok=False, executed=False, diagnostic=d)


def checked(q):
    try:
        return check(q)
    except contract.Error as e:
        field = {"entry": "source", "arity": "source", "fields": "request"}.get(
            e.details["code"], "contract"
        )
        return diagnostic(field, e, q)
    except arm.core.Reject as e:
        field = {
            "profile": "source",
            "source": "source",
            "cross_target_return": "contract",
        }.get(e.details["phase"], "aarch64")
        return diagnostic(field, e, q)
    except x86.Reject as e:
        return diagnostic(
            "source" if e.details["phase"] in ("source", "profile") else "x86_64", e, q
        )
    except (
        ValueError,
        OverflowError,
        RecursionError,
        TypeError,
        IndexError,
        KeyError,
        UnicodeError,
    ):
        return dict(
            ok=False,
            executed=False,
            diagnostic=dict(code="malformed", phase="request", field="request"),
        )


def example(name, *, v2=False):
    require(name in COUNTS, "entry")
    if name in (FO, QU):
        (item,) = [
            r
            for r in json.loads((X / "cases/leaf.json").read_bytes())
            if r["name"] == name
        ]
        require(
            item["source"] == (A / "samples" / (name + ".hepta")).read_text(),
            "source_reference",
        )
        return dict(
            source=(HERE / (name + ".v2.hepta")).read_text() if v2 else item["source"],
            contract=(HERE / (name + ".contract")).read_text(),
            x86_64=item["plan"],
            aarch64=(NEW / (name + ".plan")).read_text(),
        )
    require(not v2, "example_version")
    clock = name == "wsp_clock_select"
    return dict(
        source=(A / "samples" / (name + ".hepta")).read_text(),
        contract=anchors["legacy_clock_contract" if clock else "weighted_contract"],
        x86_64=(X / "samples" / (name + ".plan")).read_text(),
        aarch64=(
            A / "samples" / (name + ("_ccmp.plan" if clock else ".plan"))
        ).read_text(),
    )


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate_key")
    return result


def request(raw):
    try:
        require(type(raw) is bytes and len(raw) <= 262144, "request_size")
        return checked(json.loads(raw.decode(), object_pairs_hook=unique))
    except contract.Error as e:
        return diagnostic("request", e, None)
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        return dict(
            ok=False,
            executed=False,
            diagnostic=dict(code="json", phase="request", field="request"),
        )


def main(argv):
    if len(argv) < 3:
        raise SystemExit(
            "review.py H Z CV [--check | --example [{quality,fosd} [--v2]]]"
        )
    args = argv[3:]
    if (
        args
        and args not in (["--check"], ["--example"])
        and not (
            len(args) in (2, 3)
            and args[0] == "--example"
            and args[1] in ("quality", "fosd")
            and args[2:] in ([], ["--v2"])
        )
    ):
        raise SystemExit("unknown action")
    finish = setup(argv[:3])
    status = 0
    if not args:
        sys.path.insert(0, str(HERE))
        from replay import campaign

        result = campaign(sys.modules[__name__])
    elif args == ["--check"]:
        result = request(sys.stdin.buffer.read(262145))
        status = 0 if result["ok"] else 2
    elif args == ["--example"]:
        result = example("wsp_clock_select")
    else:
        result = example(QU if args[1] == "quality" else FO, v2=len(args) == 3)
    finish()
    if args:
        print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    else:
        sys.stdout.buffer.write(wire(result) + b"\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
