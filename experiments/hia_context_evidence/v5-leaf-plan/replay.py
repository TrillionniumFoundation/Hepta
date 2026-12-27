"""Reproduce fixed cases, independent disassembly and controls. No object execution."""

from collections import Counter
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from client import HEPTA, bootstrap  # noqa: E402

ARCHIVES = {
    "leaf.json": "dca4e6c8da35f043fdcbdd028fdf0ae45ce1a9fe296b3ddadbfc76c752f9653a",
    "scalars.json.gz": "2f0f42fcb6d9a2ee2cf57c85c2c23ac7462621f26c5d4f16047e3726c61b1f8b",
}


def disassemble(obj, rows):
    """GNU objdump independently partitions emitted bytes; no file installation."""
    fd = os.memfd_create("leaf", os.MFD_CLOEXEC)
    try:
        assert os.write(fd, obj) == len(obj)
        data = subprocess.check_output(
            ["objdump", "-dw", "-Mintel", "-j", ".text", f"/proc/self/fd/{fd}"],
            pass_fds=(fd,),
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        ).decode()
    finally:
        os.close(fd)
    n = 0
    for line in data.splitlines():
        m = re.fullmatch(r"\s*([a-f0-9]+):\t([a-f0-9 ]+)\t(.+)", line)
        if not m:
            continue
        row = rows[n]
        need = {"mov32": "mov", "mov64": "movabs"}.get(
            row["op"], row["op"].replace(".", "")
        )
        assert int(m[1], 16) == row["pc"] and bytes.fromhex(m[2]).hex() == row["hex"]
        assert m[3].removeprefix("rex ").split()[0] == need and "[" not in m[3]
        n += 1
    assert n == len(rows)


def main():
    api = bootstrap(sys.argv[1:])
    from hia_leaf_plan.base import sha, wire, digest, RET
    from hia_leaf_plan.compiler import emit, read_source

    cases = []
    for file, expected in ARCHIVES.items():
        raw = (HERE / "cases" / file).read_bytes()
        assert sha(raw) == expected
        cases.extend(json.loads(gzip.decompress(raw) if file.endswith(".gz") else raw))
    assert len(cases) == 53 and len({r["core_sha256"] for r in cases[4:]}) == 47

    def sample(f):
        return (HERE / "samples" / f).read_text()

    w = json.loads(sample("weighted.check.json"))
    assert w["source"] == sample("weighted.hepta") == cases[4]["source"]
    assert w["plan"] == sample("weighted.plan") == cases[4]["plan"]
    assert sample("wsp_clock_select.plan") == cases[0]["plan"]
    assert sample("wsp_clock_select.hepta") == cases[0]["source"]
    assert api.handle(w)["ok"]  # load trusted Python dependencies before the audit
    auditing = False
    request_events = Counter()

    def audit(key, args):
        if auditing and (
            key
            in (
                "open",
                "os.system",
                "os.posix_spawn",
                "os.fork",
                "ctypes.dlopen",
                "subprocess.Popen",
            )
            or key.startswith("socket.")
        ):
            request_events[key] += 1

    sys.addaudithook(audit)

    def call(q):
        nonlocal auditing
        auditing = True
        try:
            value = (
                json.loads(api.handle_json(q)) if type(q) is bytes else api.handle(q)
            )
        finally:
            auditing = False
        assert value["executed"] is False
        return value

    def success(q):
        response = call(q)
        assert response["ok"], response.get("diagnostic", {}).get("code")
        return response

    catalog = success({"action": "catalog"})
    assert catalog["optimization"] == "none"
    ledger = []
    counts = Counter()
    roles = Counter()
    index = {}
    for row in cases:
        source, plan = row["source"], row["plan"]
        q = dict(action="check", source=source, plan=plan)
        profile = success(dict(action="describe", source=source))
        assert profile["core_sha256"] == row["core_sha256"] and plan.startswith(
            profile["plan_prefix"]
        )
        canonical = profile["canonical_v1"]
        assert (
            canonical.startswith("hia-asm.v1 ")
            and sha(canonical.encode()) == profile["canonical_sha256"]
        )
        a = success(q)
        b = success({**q, "source": canonical})
        r = a["receipt"]
        assert r["core_sha256"] == b["receipt"]["core_sha256"] == row["core_sha256"]
        assert (
            r["object_sha256"] == b["receipt"]["object_sha256"] == row["object_sha256"]
        )
        assert r["proof"] == b["receipt"]["proof"]
        assert r["proof"]["z3"] == r["proof"]["cvc5"] == "unsat"
        assert (
            r["instructions_sha256"]
            == digest(a["instructions"])
            == b["receipt"]["instructions_sha256"]
        )
        assert r["origin_table_sha256"] == digest(a["origins"])
        obj, text, _, _ = emit(read_source(source), plan)
        assert sha(obj) == row["object_sha256"] and sha(text) == r["text_sha256"]
        disassemble(obj, a["instructions"])
        p = 0
        for item in a["instructions"]:
            assert item["pc"] == p and item["object_start"] == r["text_offset"] + p
            p = item["end"]
            assert item["object_end"] == r["text_offset"] + p
            assert item["hex"] == obj[item["object_start"] : item["object_end"]].hex()
            assert item["direct"] or item["consumer_paths"]
            assert all(d < item["pc"] for d in item["depends_on"])
            for path in [
                item["constant_path"],
                item["direct"],
                *item["parameter_paths"],
                *item["consumer_paths"],
            ]:
                if path is None:
                    continue
                origin = a["origins"][path]
                for key, raw in (("source", source), ("canonical", canonical)):
                    t = origin[key]
                    assert 0 <= t["byte_start"] < t["byte_end"] <= len(raw.encode())
                    assert raw.encode()[: t["byte_start"]].count(b"\n") == t["line"] - 1
                assert b["origins"][path]["source"] == origin["canonical"]
            roles[item["role"]] += 1
            counts["direct" if item["direct"] else "consumer_only"] += 1
        assert p == len(text) == r["text_bytes"]
        assert (
            a["instructions"][-1]["direct"] == RET
            and a["instructions"][-1]["op"] == "ret"
        )
        counts["instructions"] += len(a["instructions"])
        counts["text_bytes"] += p
        counts["assertions"] += r["proof"]["assertions"]
        counts[source.split()[0]] += 1
        counts[source.split()[1]] += 1
        ledger.append(
            {
                "case": row["name"],
                "receipt_sha256": digest(r),
                "object_sha256": sha(obj),
                "instructions": len(a["instructions"]),
                "text_bytes": p,
            }
        )
        index[row["name"]] = a

    good = index["weighted"]
    wplan = w["plan"]
    alt = success({**w, "plan": sample("weighted.alt.plan")})
    assert alt["receipt"]["object_sha256"] != good["receipt"]["object_sha256"]
    assert alt["receipt"]["core_sha256"] == good["receipt"]["core_sha256"]
    extra = success(
        {**w, "plan": wplan.replace("\nret\n", "\nmov rax rax => result\nret\n")}
    )
    assert len(extra["instructions"]) == len(good["instructions"]) + 1
    assert extra["instructions"][-2]["decoded"] == ["mov", "rax", "rax"]
    history = good["receipt"]
    q = {**w, "action": "locate", "receipt": history}
    for i in range(history["text_bytes"]):
        off = history["text_offset"] + i
        hit = success({**q, "object_offset": off})
        assert (
            hit["instruction"]["pc"] + hit["byte_in_instruction"] == i
            and hit["direct_origin"]
        )
    probe = {**q, "object_offset": 74}
    spot = success(probe)
    assert (
        spot["direct_origin"]["source"]["line"] == 6
        and spot["instruction"]["plan_line"] == 13
    )
    shifted = "# 测试\r\n" + w["source"].replace("\n", "\r\n")
    fresh = success({**w, "source": shifted})
    moved = success({**probe, "receipt": fresh["receipt"], "source": shifted})
    assert moved["direct_origin"]["source"]["line"] == 7
    assert shifted.encode()[
        moved["direct_origin"]["source"]["byte_start"] :
    ].startswith(b"result:")
    assert fresh["receipt"]["object_sha256"] == history["object_sha256"]

    c = cases[0]
    clock = dict(action="check", source=c["source"], plan=c["plan"])
    ct = index[c["name"]]
    support = next(r for r in ct["instructions"] if r["role"] == "support")
    hit = success(
        {
            **clock,
            "action": "locate",
            "receipt": ct["receipt"],
            "object_offset": support["object_start"],
        }
    )
    assert (
        not hit["direct_origin"] and hit["consumer_origins"][0]["source"]["line"] == 11
    )
    assert ct["without_direct_anchor"]

    repairs = json.loads(sample("weighted.choices.json"))
    edits = success(repairs)
    assert (
        len(edits["accepted"]) == 1
        and len(edits["rejected"]) == 6
        and edits["selected"] is None
    )
    fix = edits["accepted"][0]
    applied = {**w, "action": "apply", "plan": repairs["plan"], "patch": fix["patch"]}
    repaired = success(applied)
    assert (
        repaired["plan"] == wplan and repaired["receipt"] == fix["receipt"] == history
    )
    custom = success(
        {**repairs, "alternatives": ["sub rax rcx => result", "sub rax rcx => product"]}
    )
    assert len(custom["accepted"]) == len(custom["rejected"]) == 1
    wider = success(json.loads(sample("wsp_clock_select.choices.json")))["accepted"]
    assert len(wider) == 1 and wider[0]["receipt"]["text_bytes"] == 22
    assert wider[0]["receipt"]["core_sha256"] == ct["receipt"]["core_sha256"]
    assert (
        success({**clock, "action": "apply", "patch": wider[0]["patch"]})["receipt"]
        == wider[0]["receipt"]
    )

    negative = {}

    def reject(label, expected, q):
        result = call(q)
        assert result["ok"] is False and result["diagnostic"]["code"] == expected, (
            label,
            result.get("diagnostic", {}).get("code"),
        )
        negative[label] = expected
        return result["diagnostic"]

    reject("object bytes", "fields", {**w, "object": "not accepted"})
    reject("read path", "fields", {**w, "path": "not accepted"})
    reject("unknown action", "action", {"action": "optimize"})
    reject(
        "duplicate key", "duplicate_key", b'{"action":"catalog","action":"describe"}'
    )
    reject("noninteger", "non_integer", b'{"action":"catalog","value":NaN}')
    reject("surrogate", "malformed", b'{"action":"describe","source":"\\ud800"}')
    reject("source cap", "source_size", {**w, "source": "a" * 32769})
    reject("plan cap", "ascii_lf_plan", {**w, "plan": "a" * 16385})
    reject("request cap", "request_size", b"x" * (api.REQ_LIMIT + 1))
    reject(
        "invalid opcode",
        "E_HIA_OPCODE",
        {**w, "source": w["source"].replace("int.mul.wrap", "int.div.wrap")},
    )
    reject("u32 abi", "scalar_abi", {**w, "source": w["source"].replace("u64", "u32")})
    reject(
        "trapping",
        "single_pure_block",
        {
            **w,
            "source": w["source"]
            .replace("effects()", "effects(trap)")
            .replace("int.mul.wrap", "int.mul.checked"),
        },
    )
    reject(
        "valid but unsupported",
        "unsupported_operation",
        {**w, "source": w["source"].replace("int.mul.wrap(x,gain)", "bit.not(x)")},
    )
    for label, expected, old, new in [
        ("target", "identity", "linux-gnu", "windows-msvc"),
        ("parameter", "identity", "bind x rdi", "bind x rsi"),
        ("core", "identity", history["core_sha256"], "0" * 64),
        ("entry", "identity", "entry weighted", "entry square"),
        ("alignment", "alignment", "align 16", "align 8"),
        ("line breaks", "ascii_lf_plan", "align 16\n", "align 16\r\n"),
        ("stack", "destination_register", "mov rax", "mov rsp"),
        ("preserved register", "destination_register", "mov rax", "mov rbx"),
        ("load", "source_register", "mov rax rdi", "mov rax [rdi]"),
        (
            "uninitialized",
            "uninitialized or forbidden register",
            "mov rax rdi",
            "mov rax r11",
        ),
        ("unsupported branch", "unknown_instruction", "sub rax rcx", "jmp somewhere"),
        ("undefined flags", "undefined flags", "add rdi rdx", "cmov.e rdi rdx"),
        ("anchor typo", "anchor", "=> product", "=> absent"),
        ("right result wrong attribution", "not_equivalent", "=> product", "=> total"),
        ("wrong result", "not_equivalent", "sub rax rcx", "add rax rcx"),
        ("unlinked support", "unused_support", "ret\n", "mov r11 rax => -\nret\n"),
        ("missing ret", "terminal", "ret\n", "nop\n"),
        ("immediate width", "immediate_width", "sub rax rcx", "sub.i8 rax 128"),
        ("shift width", "shift_count", "sub rax rcx", "shr rax 64"),
        ("literal typo", "unknown_literal", "sub rax rcx", "sub.i8 rax @absent"),
    ]:
        d = reject(label, expected, {**w, "plan": wplan.replace(old, new)})
        if label == "stack":
            assert d["plan_span"]["column"] == 5 and d["plan_line"] == 12
        if label == "right result wrong attribution":
            assert (
                d["plan_line"] == 10
                and d["origin"]["source"]["line"] == 5
                and d["lines"] == [10]
            )
    reject(
        "incorrect condition",
        "not_equivalent",
        {**clock, "plan": clock["plan"].replace("cmov.a ", "cmov.b ")},
    )
    reject(
        "wrong comparison anchor",
        "compare_anchor",
        {**clock, "plan": clock["plan"].replace("=> same_tick", "=> selected_word")},
    )
    reject("ELF metadata", "outside_text", {**probe, "object_offset": 63})
    reject("end-exclusive", "outside_text", {**probe, "object_offset": 78})
    reject("boolean offset", "offset", {**probe, "object_offset": True})
    reject("stale origin", "stale_receipt", {**probe, "source": shifted})
    reject(
        "stale object",
        "stale_receipt",
        {**probe, "receipt": {**history, "object_sha256": "0" * 64}},
    )
    reject(
        "stale plan", "stale_receipt", {**probe, "plan": sample("weighted.alt.plan")}
    )
    reject(
        "stale map",
        "stale_receipt",
        {**probe, "receipt": {**history, "instructions_sha256": "0" * 64}},
    )
    reject("stale patch", "stale_patch", {**applied, "plan": wplan})
    reject(
        "patched bad result",
        "not_equivalent",
        {**applied, "patch": {**applied["patch"], "new": "xor rax rcx => result"}},
    )
    reject(
        "multi-line edit",
        "alternatives",
        {**repairs, "alternatives": ["sub rax rcx => result\nret"]},
    )
    reject("reserved header", "edit_line", {**repairs, "line": 2})
    reject(
        "too many alternatives",
        "alternatives",
        {**repairs, "alternatives": [str(i) for i in range(9)]},
    )
    assert not request_events, request_events
    output = {
        "commit": HEPTA,
        "solvers": {"z3": "4.15.4", "cvc5": "1.3.1"},
        "fixed_plans": len(ledger),
        "unique_core": len({r["core_sha256"] for r in cases}),
        "scalar_general": {"plans": 49, "unique_core": 47},
        "objdump_cross_checks": len(ledger),
        "archive_sha256": ARCHIVES,
        "role_counts": dict(roles),
        "counts": dict(counts),
        "api_audit_events": dict(request_events),
        "target_executed": False,
        "weighted": {
            "receipt": history,
            "alternative": alt["receipt"],
            "lookup": spot,
            "repaired": fix["patch"],
            "rejected_alternatives": len(edits["rejected"]),
        },
        "clock_select": {"support_lookup": hit, "alternative": wider[0]},
        "negative_controls": negative,
        "negative_count": len(negative),
        "ledger": ledger,
    }
    sys.stdout.buffer.write(wire(output) + b"\n")


if __name__ == "__main__":
    main()
