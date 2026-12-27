"""Offline v5 ELF ownership ledger and checked reverse lookups. No linker or loader."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import elfscan as elf  # noqa: E402
from elfscan import require, digest, Rejected  # noqa: E402

REV = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
GROUPS = ("operation", "terminator", "prologue", "wrapper", "trap_stub", "padding", "other")


def wire(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def setup(root):
    require(
        __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "use -I -S -B"
    )
    require(not any(v and k.startswith(("HIA_", "HEPTA_")) for k, v in os.environ.items()), "selectors")
    sys.pycache_prefix = os.devnull
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_REPLACE_OBJECTS="1",
        LC_ALL="C",
    )
    root = Path(root).resolve()
    helper = root / "tools/hia_core_source_identity.py"
    require(not helper.is_symlink() and digest(helper.read_bytes()) == HELPER, "helper")
    check = runpy.run_path(str(helper))["_source_state"]

    def guard():
        state = check()
        require(
            state["head"] == REV
            and state["tree"] == TREE
            and not state["status"]
            and len(state["files"]) == 4611
            and digest(wire(state["files"])) == INVENTORY,
            "checkout",
        )

    guard()
    sys.path.insert(0, str(root))
    from tools import hia_plan_text

    require(Path(hia_plan_text.__file__) == root / "tools/hia_plan_text.py", "module")
    return hia_plan_text, guard


def observed(m, program, plan, exports, provenance, raw, mapping):
    """Observe a separate replay using the backend's own per-emitter capture extension."""

    class Extra(m._MachineSourceCapture):
        def function_class(self, base):
            parent = super().function_class(base)
            capture = self

            class Watch(parent):
                def render(self):
                    name = self.fn["name"]
                    require(name not in capture.labels, "duplicate_function")
                    capture.labels[name] = (
                        self.trap,
                        {b["id"]: self.block_label(b["id"]) for b in self.fn["blocks"]},
                    )
                    return super().render()

            return Watch

    c = Extra(program, provenance)
    c.labels = {}
    try:
        image = m._emit_program_machine_scoped(
            program, machine_plan=plan, foreign_buffer_exports=exports, source_capture=c
        )
        require(image.object_bytes == raw and c.document(image) == mapping, "independent_replay")
        labels = c.code.labels
        require(digest(wire(labels)) == mapping["label_table_sha256"], "labels")
        symbols = [
            dict(name=r["name"], offset=r["offset"], size=r["size"], public=r["global"])
            for r in c.emitter.symbols
        ]
        positions = {
            fn: (labels[trap], {b: labels[tag] for b, tag in blocks.items()})
            for fn, (trap, blocks) in c.labels.items()
        }
        return symbols, c.code.relocations, positions, c.records
    finally:
        c.close()


def check_term(term, rows, blocks, trap):
    jumps = [r for r in rows if "destination" in r]
    dest = [r["destination"] for r in jumps]
    kind = term["op"]
    if kind == "ret":
        require(not jumps and [r["hex"] for r in rows[-2:]] == ["c9", "c3"], "return")
    elif kind == "branch":
        require(
            len(jumps) == 3
            and jumps[-1] == rows[-1]
            and jumps[0]["hex"].startswith("0f84")
            and all(r["hex"].startswith("e9") for r in jumps[1:])
            and dest
            == [jumps[1]["pc"] + 5, blocks[term["then"]["target"]], blocks[term["else"]["target"]]],
            "conditional_edges",
        )
    else:
        require(
            kind in ("jump", "trap")
            and dest == [trap if kind == "trap" else blocks[term["target"]]]
            and jumps[0] == rows[-1]
            and rows[-1]["hex"].startswith("e9"),
            "jump_edge",
        )


def compare_object(expected, supplied):
    require(type(supplied) is bytes and supplied == expected, "object_mismatch")


def compare_index(report, encoded):
    require(type(encoded) is bytes and encoded == wire(report) + b"\n", "index_mismatch")


def ledger(m, source, sidecar, raw=None):
    require(
        type(source) is bytes
        and 0 < len(source) <= 65536
        and type(sidecar) is bytes
        and 0 < len(sidecar) <= 65536,
        "inputs",
    )
    rebuilt, receipt = m.build(source, sidecar)
    # Only canonical reconstruction can reach objdump.
    if raw is not None:
        compare_object(rebuilt, raw)
    raw = rebuilt
    mapdoc = receipt["mapping"]
    program, draft, _, places, exports = m.parse(source, sidecar)
    plan = m.validate_plan(program, draft)
    normalized = m.canonicalize_assembly(source, include_provenance=True)
    provenance = normalized["normalization_provenance"]
    require(
        receipt["canonical_object_bytes_equal"]
        and receipt["machine_plan"] == plan
        and receipt["sidecar_sha256"] == digest(sidecar)
        and mapdoc["machine_plan_sha256"] == digest(wire(plan))
        and mapdoc["source_sha256"] == digest(source)
        and mapdoc["canonical_source_sha256"] == digest(normalized["source"].encode())
        and mapdoc["core_sha256"] == program.sha256 == digest(program.canonical_bytes)
        and mapdoc["normalization_provenance_sha256"] == digest(wire(provenance))
        and mapdoc["object_sha256"] == digest(raw)
        and mapdoc["object_bytes"] == len(raw)
        and mapdoc["operation_inventory_complete"]
        and not mapdoc["all_machine_bytes_mapped"],
        "identity",
    )
    syms, rels, layout, captures = observed(m, program, plan, exports, provenance, raw, mapdoc)
    text, section, functions, relocations = elf.inspect(raw)
    require(
        syms == functions
        and rels == relocations
        and section == mapdoc["text_section"]
        and len(text) == mapdoc["machine_text_bytes"]
        and digest(text) == mapdoc["machine_text_sha256"],
        "elf_observation",
    )
    rows = elf.disassemble(raw, text)
    elf.transfers(rows, mapdoc["rel32_fixups"], relocations)
    index = {r["pc"]: i for i, r in enumerate(rows)}
    index[len(text)] = len(rows)
    core = program.as_dict()["functions"]
    hidden = {fn["name"]: "__hia_native_fn_" + str(i) for i, fn in enumerate(core)}
    require(
        [r["name"] for r in functions if not r["public"]] == [hidden[n] for n in plan["function_order"]],
        "function_order",
    )
    nodes = {row["path"]: row for row in mapdoc["nodes"]}
    parser = {row["path"]: row for row in provenance["nodes"]}
    captured = {row["path"]: row for row in captures}
    require(set(nodes) == set(captured) and len(nodes) == len(captures), "capture_inventory")
    cursor = 0
    spans = []
    origins = {}

    def add(a, b, role, symbol=None, path=None):
        nonlocal cursor
        require(role in GROUPS and a == cursor and a in index and b in index and a < b, "partition")
        part = rows[index[a] : index[b]]
        require(part and part[0]["pc"] == a, "instruction_boundary")
        for r in part:
            r["range"] = len(spans)
            r["object_offset"] = section["file_offset"] + r["pc"]
        spans.append(dict(start=a, end=b, role=role, symbol=symbol, path=path, sha256=digest(text[a:b])))
        cursor = b
        return part

    def origin(path, op):
        pair = parser[path]
        a = pair["source"]
        b = pair["canonical"]
        require(pair["kind"] in ("instruction", "terminator"), "parser_kind")
        for at, raw_source in ((a, source), (b, normalized["source"].encode())):
            before = raw_source[: at["byte_start"]]
            fragment = raw_source[at["byte_start"] : at["byte_end"]]
            require(
                at["line"] == at["end_line"] == before.count(b"\n") + 1
                and at["column"] == len(before.rsplit(b"\n", 1)[-1].decode()) + 1
                and fragment.strip()
                and b"\r" not in fragment
                and b"\n" not in fragment
                and at["end_column"] == at["column"] + len(fragment.decode()),
                "parser_span",
            )
        fn = a["function"]
        original = source[a["byte_start"] : a["byte_end"]].decode()
        results = [p["name"] for p in op.get("out", [])]
        values = set(op.get("args", []) + op.get("values", []) + results)
        if op["op"] == "branch":
            values.update([op["cond"], *op["then"]["args"], *op["else"]["args"]])
        hints = {
            name: dict(
                plan_line=places[fn, name], location=plan["value_registers"][fn].get(name, "stack")
            )
            for name in sorted(values)
        }
        origins[path] = dict(
            operation=op["op"], source=a, canonical=b, spelling=original, placements=hints
        )

    align = plan["function_alignment"]
    entry_labels = {}
    for sym in functions:
        start = sym["offset"]
        stop = start + sym["size"]
        name = sym["name"]
        require(start == cursor + (-cursor) % align and stop <= len(text), "alignment")
        if cursor < start:
            require(text[cursor:start] == b"\x90" * (start - cursor), "padding")
            add(cursor, start, "padding")
        if sym["public"]:
            wrapped = add(start, stop, "wrapper", name)
            require(
                [r["relocation"]["symbol"] for r in wrapped if "relocation" in r] == [hidden[name]],
                "ABI_call",
            )
            continue
        fi = int(name.removeprefix("__hia_native_fn_"))
        fn = core[fi]
        key = fn["name"]
        trap, labels = layout[key]
        order = plan["block_order"][key]
        entry_labels[key] = labels
        require(
            sorted(labels, key=labels.get) == order
            and len(set(labels.values())) == len(order)
            and start < min(labels.values()) <= max(labels.values()) < trap < stop,
            "block_order",
        )
        pro = add(start, min(labels.values()), "prologue", name)
        stack = sum(int(r["asm"].split(",")[1], 0) for r in pro if r["asm"].startswith("sub rsp,"))
        require(
            pro[0]["asm"] == "push rbp"
            and pro[1]["asm"] == "mov rbp,rsp"
            and stack == receipt["frames"][key]["planned_frame_bytes"]
            and pro[-1].get("destination") == labels[fn["entry"]],
            "prologue",
        )
        indexed = {b["id"]: (i, b) for i, b in enumerate(fn["blocks"])}
        for block_no, block_name in enumerate(order):
            bi, block = indexed[block_name]
            prefix = f"/functions/{fi}/blocks/{bi}"
            require(cursor == labels[block_name], "block_cursor")
            for oi, op in enumerate(block["ops"]):
                path = f"{prefix}/ops/{oi}"
                record = captured[path]
                node = nodes[path]
                origin(path, op)
                require(
                    node["source"] == parser[path]["source"]
                    and node["canonical"] == parser[path]["canonical"]
                    and record["begin"] == cursor,
                    "map_cursor",
                )
                end = record["end"]
                if end == cursor:
                    require(node["status"] == "no_code" and node["locations"] == [], "no_code")
                    origins[path]["no_code"] = True
                    continue
                (loc,) = node["locations"]
                base = section["file_offset"]
                require(
                    node["status"] == "mapped"
                    and (loc["section_offset_start"], loc["section_offset_end"]) == (cursor, end)
                    and (loc["object_file_offset_start"], loc["object_file_offset_end"])
                    == (base + cursor, base + end)
                    and loc["bytes_sha256"] == digest(text[cursor:end]),
                    "operation_span",
                )
                part = add(cursor, end, "operation", name, path)
                if op["op"] == "call":
                    require(
                        [r["relocation"]["symbol"] for r in part if "relocation" in r]
                        == [hidden[op["attrs"]["function"]]],
                        "call_identity",
                    )
            end = labels[order[block_no + 1]] if block_no + 1 < len(order) else trap
            path = prefix + "/term"
            origin(path, block["term"])
            term = add(cursor, end, "terminator", name, path)
            check_term(block["term"], term, labels, trap)
        tail = add(trap, stop, "trap_stub", name)
        require(
            len(tail) == 2 and tail[0]["relocation"]["symbol"] == "abort" and tail[1]["asm"] == "ud2",
            "stub",
        )
    if cursor < len(text):
        require(len(text) - cursor == (-cursor) % align and all(x == 144 for x in text[cursor:]), "tail")
        add(cursor, len(text), "padding")
    require(cursor == len(text) and all(r.get("range") is not None for r in rows), "full_coverage")
    require(
        [r["path"] for r in spans if r["role"] == "operation"]
        == [p for p in mapdoc["emission_order"] if nodes[p]["status"] != "no_code"],
        "emission_order",
    )
    by_role = {k: dict(bytes=0, instructions=0) for k in GROUPS}
    for r in rows:
        span = spans[r["range"]]
        role = span["role"]
        if "destination" in r:
            require(
                spans[rows[index[r["destination"]]]["range"]]["symbol"] == span["symbol"], "jump_symbol"
            )
        by_role[role]["bytes"] += len(r["hex"]) // 2
        by_role[role]["instructions"] += 1
    identity = {k: v for k, v in mapdoc.items() if k.endswith("_sha256")}
    identity.update(
        reader_sha256=digest((HERE / "elfscan.py").read_bytes()),
        mapper_sha256=digest(Path(__file__).read_bytes()),
        commit=REV,
        tree=TREE,
        inventory_sha256=INVENTORY,
        sidecar_sha256=digest(sidecar),
        receipt_sha256=digest(wire(receipt)),
        object_bytes=len(raw),
    )
    report = dict(
        schema="hia.v5.text-index.v1",
        identity=identity,
        text_section=section,
        functions=functions,
        block_offsets=entry_labels,
        plan=plan,
        frames=receipt["frames"],
        borrowed_exports=exports,
        ranges=spans,
        origins=origins,
        instructions=rows,
        counts=by_role,
        exhaustive_text_partition=True,
        all_machine_bytes_have_source=False,
        relocations_resolved=False,
        executed=False,
        proof=False,
    )
    return raw, report


def lookup(report, offset):
    require(type(offset) is int, "offset")
    text = report["text_section"]
    pc = offset - text["file_offset"]
    require(0 <= pc < text["bytes"], "outside_text")
    match = [r for r in report["instructions"] if r["pc"] <= pc < r["pc"] + len(r["hex"]) // 2]
    require(len(match) == 1, "lookup")
    row = match[0]
    span = report["ranges"][row["range"]]
    return dict(
        object_offset=offset,
        byte_in_instruction=pc - row["pc"],
        instruction=row,
        span=span,
        origin=report["origins"].get(span["path"]),
        identity=report["identity"],
    )


def read(path, limit):
    require(path.is_file() and not path.is_symlink(), "file")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    require(0 < len(raw) <= limit, "file_size")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("checkout", "source", "plan", "object"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--offset", type=lambda s: int(s, 0))
    args = parser.parse_args()
    try:
        m, guard = setup(args.checkout)
        _, report = ledger(
            m, read(args.source, 65536), read(args.plan, 65536), read(args.object, 1 << 20)
        )
        encoded = wire(report) + b"\n"
        if args.index:
            compare_index(report, read(args.index, 8 << 20))
        if args.offset is not None:
            require(args.index is not None, "index_required")
            encoded = wire(lookup(report, args.offset)) + b"\n"
        guard()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, Rejected) else "rejected_input_or_tool"
        print(json.dumps(dict(ok=False, error=reason)), file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
