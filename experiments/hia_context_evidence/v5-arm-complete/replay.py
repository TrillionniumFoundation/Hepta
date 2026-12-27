"""Pinned plans, cross-language regression, exact return range and refusal tests."""

import gzip
import json
import os
import re
import subprocess

SIGN = 1 << 63
INF = 2047 << 52
RETURNS = ("core", "ref", "x86", "arm", "post")


def disassemble(state):
    """Repeat the GNU objdump boundary check from v5-leaf-plan/replay.py."""
    fd = os.memfd_create("leaf", os.MFD_CLOEXEC)
    try:
        obj = state["xobj"]
        assert os.write(fd, obj) == len(obj)
        data = subprocess.check_output(
            [
                "/usr/bin/objdump",
                "-dw",
                "-Mintel",
                "-j",
                ".text",
                f"/proc/self/fd/{fd}",
            ],
            pass_fds=(fd,),
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        ).decode()
    finally:
        os.close(fd)
    rows = re.findall(r"^\s*([a-f0-9]+):\t([a-f0-9 ]+)\t(.+)$", data, re.M)
    code = bytearray()
    for (pc, raw, asm), row in zip(rows, state["xlist"], strict=True):
        expected = {"mov32": "mov", "mov64": "movabs"}.get(
            row["op"], row["op"].replace(".", "")
        )
        assert (
            len(code) == int(pc, 16) == row["pc"]
            and bytes.fromhex(raw).hex() == row["hex"]
        )
        assert asm.removeprefix("rex ").split()[0] == expected and "[" not in asm
        code.extend(bytes.fromhex(raw))
    return bytes(code)


def values(r, state, args, expected, guard, eligible):
    """Check a concrete witness against each symbolic result. No native calls."""
    z = r.z
    env = [
        (name, r.arm.core.bv(val))
        for name, val in zip(state["args"], args, strict=True)
    ]

    def subst(expr):
        return z.simplify(z.substitute(expr, *env))

    assert z.is_true(subst(state["pre"]))
    if guard is not None:
        assert z.is_true(subst(guard)) if eligible else z.is_false(subst(guard))
    for key in RETURNS:
        assert subst(state[key]).as_long() == expected, (key, args)
    return [expected, *map(str, args)]


def quality(r, state, clear):
    z = r.z
    checks = []
    for key in RETURNS:
        word = state[key]
        checks.extend(
            [
                (key + "_seven_bits", z.UGT(word, 127)),
                (key + "_margin_implies_j", z.And((word & 32) != 0, (word & 16) == 0)),
                (key + "_clear_iff", (word == 0) != clear),
            ]
        )
    proof = r.arm.core.query(checks, "quality_range")
    rows = []
    # Each other bit is independently realizable. Set the high exponent of
    # mean for bit 0 and its sign independently, using +/-infinity as needed.
    for mask in range(128):
        if mask & 32 and not mask & 16:
            continue
        mean = (
            ((SIGN if mask & 2 else 0) | INF)
            if mask & 1
            else (SIGN + 1 if mask & 2 else 0)
        )
        args = [
            mean,
            SIGN + 1 if mask & 4 else 0,
            SIGN + 1 if mask & 8 else 0,
            0 if mask & 16 else 1,
            SIGN if mask & 32 else 0,
            1 if mask & 64 else 2,
        ]
        rows.append(values(r, state, args, mask, clear, mask == 0))
    assert len({row[0] for row in rows}) == 96
    return dict(
        proof=proof, reachable=len(rows), excluded_7bit=128 - len(rows), witnesses=rows
    )


def fosd(r, state, eligible, fallback):
    z = r.z
    parent, candidate = state["args"][:2]
    checks = [
        ("complement", eligible == fallback),
        ("distinct_if_eligible", z.And(eligible, parent == candidate)),
    ]
    for key in RETURNS:
        word = state[key]
        checks.extend(
            [
                (key + "_changes_iff", (word != parent) != eligible),
                (
                    key + "_candidate_iff",
                    (word == candidate) != z.Or(eligible, parent == candidate),
                ),
                (key + "_binary", z.And(word != parent, word != candidate)),
            ]
        )
    proof = r.arm.core.query(checks, "fosd_action")
    rows = []

    def edge(a, b, cdf, mean, scope, take):
        rows.append(
            values(r, state, [a, b, cdf, mean, scope], b if take else a, eligible, take)
        )

    for a in (1, 2, 3):
        for b in (0, 4, 5):
            edge(a, b, SIGN, 1, 1, True)
    edge(1, 4, 0, 1, 1, True)
    edge(1, 4, INF - 1, INF - 1, 1, True)
    for bad_cdf in (INF, INF + 1, SIGN + 1, SIGN | INF, (1 << 64) - 1):
        edge(1, 4, bad_cdf, 1, 1, False)
    for bad_mean in (0, SIGN, SIGN + 1, INF, INF + 1, SIGN | INF, (1 << 64) - 1):
        edge(1, 4, SIGN, bad_mean, 1, False)
    for a, b, scope in (
        (1, 2, 1),
        (0, 4, 1),
        (3, 3, 1),
        (1, 4, 0),
        (1, 4, 2),
        (4, 5, 1),
    ):
        edge(a, b, SIGN, 1, scope, False)
    return dict(proof=proof, action_pairs=9, witnesses=rows)


def change(q, field, old, new):
    assert q[field].count(old) == 1, (field, old)
    return {**q, field: q[field].replace(old, new)}


def campaign(r):
    cases = {}
    controls = {}

    def refuse(label, q, field, code, *, at=None):
        assert label not in controls
        result = r.request(q if isinstance(q, bytes) else r.wire(q))
        assert result["ok"] is False and result["executed"] is False, label
        error = result["diagnostic"]
        assert error["field"] == field and error["code"] == code, (label, error)
        span = error.get("edit_span")
        if at:
            assert span and (at is True or span["line"] == at)
            line = q[field].encode()[span["byte_start"] : span["byte_end"]]
            assert line == q[field].splitlines()[span["line"] - 1].encode()
        controls[label] = dict(code=code, field=field, phase=error["phase"])
        if type(at) is int:
            controls[label]["line"] = at
        if "exceeded" in error:
            controls[label].update(exceeded=error["exceeded"], arch=error["arch"])
        return error

    def accepted(q):
        state = {}
        ans = r.check(q, state)
        assert ans["ok"] and not ans["executed"]
        assert len(ans["objects"]) == 6 and len(set(ans["objects"].values())) == 5
        assert (
            ans["objects"][r.arm.encoder.LINUX] == ans["objects"][r.arm.encoder.ANDROID]
        )
        for proof in (ans["proof"], *ans["named_values"].values()):
            assert proof["z3"] == proof["cvc5"] == "unsat"
        assert ans["proof"]["assertions"] == 7
        return ans, state

    archive = json.loads(gzip.decompress((r.A / "cases.json.gz").read_bytes()))
    for name in (r.QU, r.FO):
        q = r.example(name)
        ans, state = accepted(q)
        a = r.anchors["fixed"][name]
        assert ans["objects"] == a["objects"]
        assert ans["maps"]["aarch64"] == a["aarch64_map"]
        assert ans["named_values"]["aarch64"] == a["aarch64_proof"]
        assert state["arm_text_sha256"] == a["aarch64_text"]
        assert r.z.is_true(state["pre"])
        code = disassemble(state)
        assert [len(code), len(state["xlist"])] == ans["usage"]["x86_64"]
        v2 = r.example(name, v2=True)
        second, s2 = accepted(v2)
        assert q["source"].startswith("hia-asm.v1 ") and v2["source"].startswith(
            "hia-asm.v2 "
        )
        assert s2["canonical"] == state["canonical"]
        assert ans["inputs"]["source"] != second["inputs"]["source"]
        assert ans == {
            **second,
            "inputs": {**second["inputs"], "source": ans["inputs"]["source"]},
        }
        row = cases[name] = dict(
            receipt=ans,
            v2_input=second["inputs"]["source"],
            v2_reply=r.sha(r.wire(second)),
            objdump_x86_text_sha256=r.sha(code),
            arm_text_sha256=state["arm_text_sha256"],
        )
        replay = r.arm.check_cases(name, state["arm_forms"], archive)
        assert replay["matched"] == (320 if name == r.QU else 309)
        for args, expected in archive[name]:
            values(r, state, args, expected, None, None)
        row["frozen_workload"] = replay
        for arch, (size, count) in ans["caps"].items():
            assert ans["usage"][arch] == [size, count]
            for kind, sz, n in (
                ("text_bytes", size - 1, count),
                ("instructions", size, count - 1),
            ):
                bad = change(
                    q, "contract", f"{arch} {size} {count}", f"{arch} {sz} {n}"
                )
                d = refuse(
                    f"{name}_{arch}_{kind}",
                    bad,
                    "contract",
                    "resource",
                    at=5 if arch == "x86_64" else 6,
                )
                assert d["arch"] == arch and d["exceeded"] == [kind]
        previous = dict(q, aarch64=(r.A / "samples" / (name + ".plan")).read_text())
        d = refuse(name + "_old_too_large", previous, "contract", "resource", at=6)
        assert d["arch"] == "aarch64" and d["exceeded"] == [
            "text_bytes",
            "instructions",
        ]
        b, c = (152, 38) if name == r.QU else (84, 21)
        assert d["observed"] == [b, c]
        tight = "aarch64 %d %d" % tuple(ans["usage"]["aarch64"])
        loose = change(previous, "contract", tight, f"aarch64 {b} {c}")
        old, _ = accepted(loose)
        assert old["core"] == ans["core"] and old["usage"]["aarch64"] == [b, c]
        for target, obj in old["objects"].items():
            assert (obj == ans["objects"][target]) == (target == r.contract.X64)
        row["prior_arm"] = dict(
            usage=[b, c], reply=r.sha(r.wire(old)), proof=old["proof"]
        )
        guards = {}
        row["domains"] = {}
        for variant in (
            ["quality_clear"] if name == r.QU else ["fosd_eligible", "fosd_fallback"]
        ):
            domain = dict(q, contract=(r.HERE / (variant + ".contract")).read_text())
            restricted, context = accepted(domain)
            assert restricted["objects"] == ans["objects"]
            assert all(
                a.eq(b) for a, b in zip(state["args"], context["args"], strict=True)
            )
            guards[variant] = context["pre"]
            row["domains"][variant] = dict(
                input=restricted["inputs"]["contract"],
                proof=restricted["proof"],
                reply=r.sha(r.wire(restricted)),
            )
        if name == r.QU:
            row["range"] = quality(r, state, guards["quality_clear"])
            wrong = change(domain, "aarch64", "ccmp.lo x11 x7 2", "ccmp.lo x11 x7 0")
            refuse(
                "clear_does_not_mask_wrong_ccmp",
                wrong,
                "aarch64",
                "not_equivalent",
                at=True,
            )
        else:
            row["selection"] = fosd(
                r, state, guards["fosd_eligible"], guards["fosd_fallback"]
            )
            wrong = change(
                domain, "contract", f"witness 1 4 {SIGN} 0 1", f"witness 1 4 {SIGN} 1 1"
            )
            refuse("outside_fallback_guard", wrong, "contract", "witness_invalid", at=9)
    legacy = {}
    for name in ("weighted", "wsp_clock_select"):
        q = r.example(name)
        old, _ = accepted(q)
        legacy[name] = dict(request=r.sha(r.wire(q)), reply=r.sha(r.wire(old)))
    for key, val in legacy["wsp_clock_select"].items():
        assert val == r.anchors["legacy_" + key + "_sha256"]

    qu, fo = r.example(r.QU), r.example(r.FO)
    for label, q, field, old, new in (
        ("quality_x86_shift", qu, "x86_64", "shl rax 6", "shl rax 5"),
        ("quality_ccmp_flags", qu, "aarch64", "ccmp.lo x11 x7 2", "ccmp.lo x11 x7 0"),
        ("quality_mask", qu, "contract", "0 64", "0 32"),
        (
            "fosd_x86_choice",
            fo,
            "x86_64",
            "cmov.ne rax rdi => selected_action",
            "cmov.e rax rdi => selected_action",
        ),
        ("fosd_ccmp_mean", fo, "aarch64", "ccmp.lo x3 @zero 4", "ccmp.lo x3 @zero 0"),
        (
            "fosd_ccmp_actions",
            fo,
            "aarch64",
            "ccmp.ls x7 @three 2",
            "ccmp.ls x7 @three 0",
        ),
        (
            "fosd_disallow_minus_zero",
            fo,
            "contract",
            "eq $cdf_margin " + str(SIGN),
            "eq $cdf_margin 0",
        ),
        (
            "fosd_allow_zero_mean",
            fo,
            "contract",
            "ult 0 $mean_gain",
            "ule 0 $mean_gain",
        ),
    ):
        refuse(
            label,
            change(q, field, old, new),
            field,
            "not_equivalent",
            at=8 if field == "contract" else True,
        )

    for label, old, new, code, line in (
        ("version", "hia-leaf-contract.v1", "hia-leaf-contract.v2", "header", 1),
        ("core", r.anchors["cores"][r.FO], r.anchors["cores"][r.QU], "core", 2),
        ("effects", "none", "write", "effects", 3),
        ("stack", "stack-local 0", "stack-local 16", "stack", 4),
        ("missing_arg", "witness 1 4", "witness 4", "witness_arity", 9),
        ("word_out_of_range", "witness 1 4", "witness 1 " + str(1 << 64), "range", 9),
        ("empty_domain", "requires true", "requires false", "witness_invalid", 9),
        ("ill_typed", "requires true", "requires 1", "sort", 7),
        (
            "depth",
            "requires true",
            "requires " + "not " * 17 + "true",
            "expression_shape",
            7,
        ),
        (
            "tokens",
            "requires true",
            "requires " + "not " * 96 + "true",
            "expression_size",
            7,
        ),
        ("result_as_input", "ult 0 $mean_gain", "ult 0 $result", "unbound_input", 8),
    ):
        refuse(label, change(fo, "contract", old, new), "contract", code, at=line)
    refuse(
        "bad_abi", change(qu, "aarch64", "aapcs64", "sysv-amd64"), "aarch64", "identity"
    )
    refuse("wrong_arm_plan", dict(qu, aarch64=fo["aarch64"]), "aarch64", "identity")
    refuse(
        "language",
        change(qu, "source", "hia-asm.v1", "hia-asm.v3"),
        "source",
        "E_HIA_ASSEMBLY",
        at=1,
    )
    for label, arch, old, new, code in (
        (
            "x86_callee_saved",
            "x86_64",
            "shl rax 6",
            "shl rbx 6",
            "destination_register",
        ),
        ("x86_raw", "x86_64", "shl rax 6", "bytes 0 0", "unknown_instruction"),
        (
            "arm_platform_register",
            "aarch64",
            "movz x6 @sign",
            "movz x18 @sign",
            "register",
        ),
        (
            "arm_call",
            "aarch64",
            "movz x6 @sign 48",
            "bl routine",
            "unknown_instruction",
        ),
        (
            "arm_nzcv_width",
            "aarch64",
            "ccmp.lo x11 x7 2",
            "ccmp.lo x11 x7 16",
            "numeric_range",
        ),
        ("x86_abi", "x86_64", "sysv-amd64", "win64", "identity"),
    ):
        refuse(label, change(qu, arch, old, new), arch, code, at=True)
    # Change all three identity declarations together. The fixed Core allowlist must still fail.
    other = change(qu, "source", '{"value":64}', '{"value":128}')
    root = r.arm.core.read_source(other["source"]).normalized["core_sha256"]
    for f in ("contract", "x86_64", "aarch64"):
        other = change(other, f, r.anchors["cores"][r.QU], root)
    refuse("unreviewed_core", other, "contract", "unreviewed_core", at=2)
    for key in ("path", "execute", "object"):
        refuse("forbidden_" + key, {**qu, key: True}, "request", "fields")
    refuse("duplicate", b'{"source":"a","source":"b"}', "request", "duplicate_key")
    refuse("request_limit", b" " * 262145, "request", "request_size")
    refuse("encoding", b"\xff", "request", "json")
    return dict(
        hepta=r.anchors["hepta"],
        modules_sha256=r.MODULES,
        cases=cases,
        legacy=legacy,
        refused=len(controls),
        negative_controls=controls,
        executed=False,
    )
