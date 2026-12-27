"""Fixed-source qualification, exhaustive byte queries and negative controls."""

from __future__ import annotations

import argparse
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mapper as m  # noqa: E402

LOOP = "9d65972d72656209f2785f85be006561354714b110883129255ac1bc70c6a860"


def samples(tool):
    from tests import test_hia_plan_text as fixtures

    loop = (HERE / "loop.hepta").read_bytes()
    m.require(m.digest(loop) == LOOP, "loop")
    for name, src in [
        ("SOURCE", fixtures.SOURCE),
        ("FLOW", fixtures.FLOW),
        ("LOANS", fixtures.LOANS),
        ("BORROW", fixtures.BORROW),
        ("LOOP", loop),
    ]:
        source = src if type(src) is bytes else src.encode()
        base = tool.template(source, borrowed=(("length", 1024),) if name == "BORROW" else ())
        revised = (
            base.replace(b"r10 r11", b"r11 r10")
            .replace(b"align 1", b"align 32")
            .replace(b"movabs", b"mov32_if_exact")
            .replace(b"imm32", b"imm8_if_exact")
            .replace(b"select branch", b"select cmov_scalar")
        )
        if name == "FLOW":
            revised = fixtures.changed()
        if name == "LOOP":
            a, b = revised.split(b"block init")
            middle, last = b.split(b"block finish")
            revised = (
                a + b"block finish" + last.removesuffix(b"end\n") + b"block init" + middle + b"end\n"
            )
        yield name, source, base, revised


def exhaustive(obj, report):
    h = report["text_section"]
    off, total = h["file_offset"], h["bytes"]
    m.require(sum(v["bytes"] for v in report["counts"].values()) == total, "coverage")
    for i in range(total):
        row = m.lookup(report, off + i)
        insn, span = row["instruction"], row["span"]
        m.require(
            insn["pc"] + row["byte_in_instruction"] == i
            and span["start"] <= i < span["end"]
            and bytes.fromhex(insn["hex"])[row["byte_in_instruction"]] == obj[off + i]
            and (row["origin"] is not None) == (span["role"] in ("operation", "terminator")),
            "reverse",
        )
    m.require(not any(report["counts"]["other"].values()), "unsupported_region")


def control_cases(tool, cases):
    failures = {}

    def reject(name, reason, fn, *args):
        try:
            fn(*args)
        except ValueError as error:
            if reason == "parser":
                m.require(isinstance(error, tool.Rejected), "wrong_parser_error")
            else:
                m.require(isinstance(error, m.Rejected) and str(error) == reason, name)
            failures[name] = reason
            return
        raise AssertionError(name)

    def change(data, pos):
        return data[:pos] + bytes([data[pos] ^ 1]) + data[pos + 1 :]

    src, plan, obj, report = cases["FLOW.changed"]
    off = report["text_section"]["file_offset"]
    for role in m.GROUPS[:-1]:
        span = next(r for r in report["ranges"] if r["role"] == role)
        altered = change(obj, off + span["start"])
        reject("changed_" + role, "object_mismatch", m.compare_object, obj, altered)
    sh = struct.unpack_from("<Q", obj, 40)[0]
    for i, name in [(2, "relocation"), (3, "symbol"), (4, "string_table")]:
        pos = struct.unpack_from("<Q", obj, sh + 64 * i + 24)[0]
        reject("changed_" + name, "object_mismatch", m.compare_object, obj, change(obj, pos))
    for name, other in [
        ("section_table", change(obj, sh + 64 + 24)),
        ("truncated", obj[:-1]),
        ("extra", obj + b"x"),
        ("mutable", bytearray(obj)),
    ]:
        reject(name, "object_mismatch", m.compare_object, obj, other)
    reject("other_plan_elf", "object_mismatch", m.ledger, tool, src, plan, cases["FLOW.base"][2])
    reject("changed_input", "parser", tool.parse, b"# comment\n" + src, plan)
    reject(
        "changed_core",
        "parser",
        tool.parse,
        src,
        plan.replace(report["identity"]["core_sha256"].encode(), b"0" * 64),
    )
    for pos in [-1, True, off - 1, off + report["text_section"]["bytes"], len(obj)]:
        reject("offset_" + str(pos), "offset" if pos is True else "outside_text", m.lookup, report, pos)
    original = m.wire(report) + b"\n"
    modified_plan = plan.replace(b"limit text 2147483647", b"limit text 528")
    same, other = m.ledger(tool, src, modified_plan, obj)
    m.require(
        same == obj
        and other["identity"]["machine_plan_sha256"] == report["identity"]["machine_plan_sha256"]
        and other["identity"]["sidecar_sha256"] != report["identity"]["sidecar_sha256"],
        "same_elf",
    )
    reject("same_elf_different_sidecar", "index_mismatch", m.compare_index, other, original)
    source = tool.canonicalize_assembly(src)["source"].encode()
    canonical = (
        tool.template(source).split(b"entry scalar", 1)[0]
        + b"entry scalar"
        + plan.split(b"entry scalar", 1)[1]
    )
    same, v1 = m.ledger(tool, source, canonical, obj)
    m.require(same == obj and v1["identity"]["core_sha256"] == report["identity"]["core_sha256"], "v1")
    reject("same_elf_other_source", "index_mismatch", m.compare_index, v1, original)
    for name in ("source_line", "instruction", "range", "placement", "identity"):
        changed = deepcopy(report)
        path = "/functions/1/blocks/2/ops/1"
        if name == "source_line":
            changed["origins"][path]["source"]["line"] = 99
        elif name == "instruction":
            changed["instructions"][0]["hex"] = "00"
        elif name == "range":
            changed["ranges"][0]["end"] += 1
        elif name == "placement":
            changed["origins"][path]["placements"]["other"]["location"] = "stack"
        else:
            changed["identity"]["object_sha256"] = "0" * 64
        reject("forged_" + name, "index_mismatch", m.compare_index, report, m.wire(changed) + b"\n")
    jumps = [x for x in report["instructions"] if "destination" in x]
    branch = next(x for x in jumps if x["asm"].startswith("je "))
    wrong = deepcopy(report["instructions"])
    next(x for x in wrong if x["pc"] == branch["pc"])["asm"] = "je 0"
    text, h, _, rel = m.elf.inspect(obj)
    reject("wrong_decode", "branch_destination", m.elf.transfers, wrong, [], rel)
    bad = deepcopy(report["instructions"])
    reject("missing_relocation", "unbound_call", m.elf.transfers, bad, [], rel[1:])
    reject(
        "missing_fixups", "fixup_inventory", m.elf.transfers, deepcopy(report["instructions"]), [], rel
    )
    return failures


def summary(report):
    ident = report["identity"]
    ins = report["instructions"]
    return dict(
        text_bytes=report["text_section"]["bytes"],
        instruction_count=len(ins),
        object_sha256=ident["object_sha256"],
        object_bytes=ident["object_bytes"],
        sidecar_sha256=ident["sidecar_sha256"],
        source_sha256=ident["source_sha256"],
        core_sha256=ident["core_sha256"],
        machine_plan_sha256=ident["machine_plan_sha256"],
        index_sha256=m.digest(m.wire(report) + b"\n"),
        counts=report["counts"],
        relocations=sum("relocation" in r for r in ins),
        branches=sum("destination" in r for r in ins),
        back_edges=sum(r.get("destination", r["pc"]) < r["pc"] for r in ins),
        no_code=[p for p, q in report["origins"].items() if q.get("no_code")],
    )


def placement_observations(flow, sidecar):
    """Concrete register transfers for the exact changed() fixture, not a dataflow proof."""
    top = "/functions/1/blocks/0/term"
    right = "/functions/1/blocks/2/ops/"
    leaf = "/functions/0/blocks/0/"
    bindings = [
        ("choose", "x", "rbx", None, top, 2),
        ("choose", "flag", "r12", None, top, 1),
        ("choose", "two", "r12", right + "0", right + "2", 1),
        ("choose", "other", "rbx", right + "1", right + "2", 1),
        ("helper", "x", "r8", None, leaf + "ops/0", 2),
        ("helper", "copy", "r9", leaf + "ops/0", leaf + "term", 1),
    ]
    result = {}
    for fn, value, register, define, use, count in bindings:
        m.require(flow["plan"]["value_registers"][fn][value] == register, "expected_placement")
        symbol = "__hia_native_fn_" + ("0" if fn == "helper" else "1")

        def visible(path):
            return [
                r
                for r in flow["instructions"]
                if (region := flow["ranges"][r["range"]])["symbol"] == symbol
                and region["path"] == path
                and (path or region["role"] == "prologue")
            ]

        writes = [r["object_offset"] for r in visible(define) if r["asm"] == "mov " + register + ",rax"]
        reads = [
            r["object_offset"]
            for r in visible(use)
            if r["asm"] in ("mov rax," + register, "mov rcx," + register)
        ]
        line = flow["origins"][use]["placements"][value]["plan_line"]
        m.require(
            len(writes) == 1
            and len(reads) == count
            and sidecar.splitlines()[line - 1].decode() == "place " + value + " " + register,
            "physical_placement",
        )
        result[fn + "." + value] = dict(
            register=register, plan_line=line, write_offset=writes[0], read_offsets=reads
        )
    return result


def generate(root):
    tool, guard = m.setup(root)
    cases = {}
    files = {}
    for name, src, base, revised in samples(tool):
        files[f"cases/{name}/source.hepta"] = src
        for tag, sidecar in (("base", base), ("changed", revised)):
            obj, report = m.ledger(tool, src, sidecar)
            exhaustive(obj, report)
            for ext, payload in (("plan", sidecar), ("o", obj), ("json", m.wire(report) + b"\n")):
                files[f"cases/{name}/{tag}.{ext}"] = payload
            cases[name + "." + tag] = (src, sidecar, obj, report)
        original = cases[name + ".base"][3]
        m.require(
            original["identity"]["core_sha256"] == report["identity"]["core_sha256"]
            and original["identity"]["object_sha256"] != report["identity"]["object_sha256"],
            "pair",
        )
    flow = cases["FLOW.changed"][3]
    result = m.lookup(flow, 235)
    m.require(
        result["origin"]["source"]["line"] == 17
        and result["origin"]["operation"] == "call"
        and result["instruction"]["relocation"]["symbol"] == "__hia_native_fn_0"
        and result["origin"]["placements"]["other"] == dict(plan_line=22, location="rbx"),
        "changed",
    )
    m.require(
        all(
            cases["LOANS." + k][3]["origins"]["/functions/0/blocks/0/ops/3"]["no_code"]
            for k in ("base", "changed")
        ),
        "loan",
    )
    loop_detail = {}
    for tag in ("base", "changed"):
        loop = cases["LOOP." + tag][3]
        sel = next(
            i
            for i, r in enumerate(loop["ranges"])
            if r["path"] and loop["origins"][r["path"]]["operation"] == "select"
        )
        row = [x for x in loop["instructions"] if x["range"] == sel]
        loop_detail[tag] = dict(
            branches=sum("destination" in x for x in row),
            conditional_moves=[x["asm"] for x in row if x["asm"].startswith("cmov")],
        )
        m.require(any(x.get("destination", x["pc"]) < x["pc"] for x in loop["instructions"]), "backedge")
    m.require(
        loop_detail["base"]["branches"] == 2
        and not loop_detail["base"]["conditional_moves"]
        and loop_detail["changed"]["branches"] == 0
        and len(loop_detail["changed"]["conditional_moves"]) == 1,
        "cmov",
    )
    failures = control_cases(tool, cases)
    guard()
    results = {k: summary(v[3]) for k, v in cases.items()}
    totals = {
        k: {
            metric: sum(v["counts"][k][metric] for v in results.values())
            for metric in ("bytes", "instructions")
        }
        for k in m.GROUPS
    }
    version = subprocess.check_output(["objdump", "--version"], timeout=5).decode().splitlines()[0]
    report = dict(
        schema="hia.v5.index-qualification.v1",
        commit=m.REV,
        tree=m.TREE,
        files=4611,
        inventory_sha256=m.INVENTORY,
        implementation_sha256=flow["identity"]["implementation_sha256"],
        scripts={x: m.digest((HERE / x).read_bytes()) for x in ("mapper.py", "elfscan.py", "verify.py")},
        objdump=version,
        cases=results,
        totals=totals,
        select_case=loop_detail,
        changed_register_transfers=placement_observations(flow, cases["FLOW.changed"][1]),
        total_bytes=sum(v["text_bytes"] for v in results.values()),
        total_instructions=sum(v["instruction_count"] for v in results.values()),
        total_relocations=sum(v["relocations"] for v in results.values()),
        total_branches=sum(v["branches"] for v in results.values()),
        checked_every_text_offset=True,
        negative_controls=failures,
        negative_count=len(failures),
        full_source_coverage=False,
        relocations_resolved=False,
        linked=False,
        executed=False,
        semantic_proof=False,
    )
    files["observed.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    return files


def archive(files):
    for name in ("README.md", "mapper.py", "elfscan.py", "verify.py", "loop.hepta"):
        files[name] = (HERE / name).read_bytes()
    files["SHA256SUMS"] = "".join(
        m.digest(v) + "  " + k + "\n" for k, v in sorted(files.items())
    ).encode()
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, raw in sorted(files.items()):
            z.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--zip", action="store_true")
    args = parser.parse_args()
    payload = generate(args.checkout)
    sys.stdout.buffer.write(archive(payload) if args.zip else payload["observed.json"])
