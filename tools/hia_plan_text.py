"""Agent-authored sidecar for the direct Linux x86-64 v5 machine-plan backend.

This is an offline tool. It neither links nor executes its output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_agent_assembly import MAX_SOURCE_BYTES, assemble_program, canonicalize_assembly
from hepta.hia_machine_plan import (
    ALIGNMENTS, ALU_CHOICES, LEAF_VALUE_REGISTERS, MACHINE_V5, MOVE_CHOICES, SCRATCH,
    SELECT_CHOICES, VALUE_REGISTERS, MachinePlanRejected, compact_frame_witness, validate_plan,
)
from hepta.hia_native_byte_abi import MAX_EXTENT, MAX_RANGES, normalize_exports
from hepta.hia_program_native import TARGET, _emit_program_machine_scoped, emit_program_machine
from hepta.hia_source_map import _MachineSourceCapture

HEADER = "hia-machine.v1"
LOCATIONS = ("stack", *VALUE_REGISTERS, *LEAF_VALUE_REGISTERS)
LIMIT = 4 * 1024 * 1024
MAX_BUDGET = (1 << 31) - 1
TARGET_LINE = f"target {TARGET} sysv-amd64 elf64-et-rel"
CHOICES = {"move_immediate": MOVE_CHOICES, "alu_immediate": ALU_CHOICES, "scalar_select": SELECT_CHOICES}


class Rejected(ValueError):
    def __init__(self, code, message, line=None, **data):
        super().__init__(message)
        self.details = dict(code=code, message=message, line=line, **data)


def profile():
    return {"syntax": HEADER, "target": TARGET_LINE, "plan": MACHINE_V5,
            "source": ["hia-asm.v2", "hia-asm.v1"], "canonical": "hia-asm.v1",
            "instructions": {k: sorted(v) for k, v in CHOICES.items()},
            "function_alignment": sorted(ALIGNMENTS), "places": LOCATIONS,
            "entry": {"scalar": True, "borrowed_bytes": {"max_extent": MAX_EXTENT,
                       "max_ranges": MAX_RANGES, "return": "u32", "explicit_exports": 1,
                       "caller_requires_live_sized_allocations": True}},
            "scratch_permutation": sorted(SCRATCH), "max_plan_bytes": LIMIT,
            "max_source_bytes": MAX_SOURCE_BYTES, "max_budget": MAX_BUDGET,
            "executes_target": False, "links_object": False, "selects_winner": False}


def definitions(block):
    yield from block["params"]
    for op in block["ops"]:
        yield from op["out"]


def identity(source):
    normalized = canonicalize_assembly(source)
    program = assemble_program(normalized["source"])
    if program.sha256 != normalized["core_sha256"]:
        raise Rejected("core", "normalized Core mismatch")
    return program, [HEADER, TARGET_LINE, "source " + normalized["source_sha256"],
                     "canonical " + normalized["canonical_source_sha256"], "core " + program.sha256]


def effects(fn):
    return "effects " + (",".join(fn["effects"]) or "-")


def template(source, *, borrowed=()):
    program, rows = identity(source)
    exports = normalize_exports(borrowed, program)
    if len(exports) > 1:
        raise Rejected("entry", "only one explicit borrowed entry is supported")
    rows.append("entry borrowed %s %d" % exports[0] if exports else "entry scalar")
    rows.extend([f"limit text {MAX_BUDGET}", f"limit frame {MAX_BUDGET}", "scratch r10 r11",
                 "align 1", "move_immediate movabs", "alu_immediate imm32", "scalar_select branch"])
    for fn in program.as_dict()["functions"]:
        rows.extend(["function " + fn["name"], effects(fn)])
        for block in fn["blocks"]:
            rows.append("block " + block["id"])
            rows.extend("place " + p["name"] + " stack" for p in definitions(block))
        rows.append("end")
    raw = ("\n".join(rows) + "\n").encode("ascii")
    if len(raw) > LIMIT:
        raise Rejected("limit", "text plan too large")
    return raw


class Reader:
    def __init__(self, data):
        if type(data) is not bytes or len(data) > LIMIT:
            raise Rejected("limit", "bounded immutable plan bytes required")
        if not data.endswith(b"\n") or re.search(rb"[^ -~\n]", data) or data.count(b"\n") > 262144:
            raise Rejected("format", "expected printable ASCII rows with LF terminators")
        self.rows = data[:-1].decode("ascii").split("\n")
        self.line = 0

    def take(self, key, count=0):
        self.line += 1
        row = self.rows[self.line - 1] if self.line <= len(self.rows) else ""
        parts = row.split(" ")
        prefix = key.split(" ")
        if parts[:len(prefix)] != prefix or len(parts) != len(prefix) + count or "" in parts:
            raise Rejected("syntax", "unexpected row", self.line, expected=key, operands=count)
        return parts[len(prefix):]

    def one(self, key, allowed):
        value, = self.take(key, 1)
        if value not in allowed:
            raise Rejected("choice", key, self.line, expected=sorted(allowed)[:32])
        return value

    def budget(self, name):
        value, = self.take("limit " + name, 1)
        if not re.fullmatch(r"[1-9][0-9]{0,9}", value) or int(value) > MAX_BUDGET:
            raise Rejected("budget", name, self.line, minimum=1, maximum=MAX_BUDGET)
        return int(value)


def parse(source, data):
    reader = Reader(data)
    program, header = identity(source)
    for row in header:
        reader.take(row)
    if reader.rows[reader.line:reader.line + 1] == ["entry scalar"]:
        reader.take("entry scalar")
        exports = ()
    else:
        name, size = reader.take("entry borrowed", 2)
        if not re.fullmatch(r"[1-9][0-9]{0,6}", size) or int(size) > MAX_EXTENT:
            raise Rejected("extent", "invalid borrowed extent", reader.line, minimum=1, maximum=MAX_EXTENT)
        exports = normalize_exports(((name, int(size)),), program)
    limits = {key: reader.budget(key) for key in ("text", "frame")}
    scratch = reader.take("scratch", 2)
    if set(scratch) != SCRATCH:
        raise Rejected("scratch", "expected a permutation of r10 and r11", reader.line)
    plan = {"schema": MACHINE_V5, "core_sha256": program.sha256,
            "scratch_registers": dict(zip(("r10", "r11"), scratch)),
            "function_alignment": int(reader.one("align", {str(v) for v in ALIGNMENTS})),
            "instruction_selection": {k: reader.one(k, allowed) for k, allowed in CHOICES.items()},
            "function_order": [], "block_order": {}, "value_registers": {}}
    remaining = {f["name"]: f for f in program.as_dict()["functions"]}
    lines = {}
    while remaining:
        name = reader.one("function", remaining)
        fn = remaining.pop(name)
        reader.take(effects(fn))
        plan["function_order"].append(name)
        order = plan["block_order"][name] = []
        mapping = plan["value_registers"][name] = {}
        blocks = {b["id"]: b for b in fn["blocks"]}
        while blocks:
            label = reader.one("block", blocks)
            order.append(label)
            for p in definitions(blocks.pop(label)):
                value = p["name"]
                loc = reader.one("place " + value, LOCATIONS)
                lines[name, value] = reader.line
                if loc != "stack":
                    mapping[value] = loc
        reader.take("end")
    if reader.line != len(reader.rows):
        raise Rejected("syntax", "unexpected trailing row", reader.line + 1)
    return program, plan, limits, lines, exports


def placements(source, data, function, value):
    """One-edit neighbours under v5 admission only. No implicit plan changes."""
    program, plan, _, lines, _ = parse(source, data)
    if (function, value) not in lines:
        raise Rejected("value", "unknown function or SSA value")
    line = lines[function, value]
    mapping = plan["value_registers"][function]
    current = mapping.get(value, "stack")
    accepted, rejected = [], {}
    for loc in LOCATIONS:
        if loc == "stack":
            mapping.pop(value, None)
        else:
            mapping[value] = loc
        try:
            validate_plan(program, plan)
        except MachinePlanRejected as exc:
            rejected[loc] = str(exc)
        else:
            accepted.append(loc)
    return {"function": function, "value": value, "line": line, "current": current,
            "sidecar_sha256": hashlib.sha256(data).hexdigest(),
            "admissible": accepted, "excluded": rejected,
            "object_checked": False, "budgets_checked": False}


def build(source, data):
    program, draft, limits, _, exports = parse(source, data)
    plan = validate_plan(program, draft)
    frames = compact_frame_witness(program, plan)["functions"]
    for name, frame in frames.items():
        size = frame["planned_frame_bytes"]
        if size > limits["frame"]:
            raise Rejected("frame", "planned local frame exceeds limit", 8,
                           function=name, minimum=size)
    normalized = canonicalize_assembly(source, include_provenance=True)
    if program.sha256 != normalized["core_sha256"]:
        raise Rejected("identity", "source capture changed the verified Core")
    capture = _MachineSourceCapture(program, normalized["normalization_provenance"])
    try:
        image = _emit_program_machine_scoped(program, machine_plan=plan, source_capture=capture,
                                             foreign_buffer_exports=exports)
        mapping = capture.document(image)
    finally:
        capture.close()
    replay = emit_program_machine(program, machine_plan=plan, foreign_buffer_exports=exports)
    if (image.object_bytes != replay.object_bytes or image.text_bytes != replay.text_bytes
            or image.core_sha256 != program.sha256 or image.machine_plan_sha256 != replay.machine_plan_sha256
            or mapping["object_sha256"] != hashlib.sha256(replay.object_bytes).hexdigest()
            or mapping["machine_plan_sha256"] != image.machine_plan_sha256):
        raise Rejected("identity", "source map and canonical Core emission disagree")
    if len(image.text_bytes) > limits["text"]:
        raise Rejected("text", "machine text exceeds limit", 7, minimum=len(image.text_bytes))
    return image.object_bytes, {"schema": "hepta.hia.machine-sidecar.receipt.v1",
                                "sidecar_sha256": hashlib.sha256(data).hexdigest(),
                                "borrowed_exports": exports, "caller_owns_allocation_validity": bool(exports),
                                "machine_plan": plan, "limits": limits, "frames": frames,
                                "mapping": mapping, "canonical_object_bytes_equal": True,
                                "executed": False, "deployment_authorized": False}


def read(path, size):
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) > size:
        raise Rejected("limit", "file exceeds input limit", maximum=size)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("profile", "template", "choices", "check", "object"):
        p = actions.add_parser(action, allow_abbrev=False)
        if action != "profile":
            p.add_argument("source", type=Path)
        if action in ("choices", "check", "object"):
            p.add_argument("sidecar", type=Path)
        if action == "template":
            p.add_argument("--borrowed", nargs=2, metavar=("FUNCTION", "EXTENT"))
        if action == "choices":
            p.add_argument("function")
            p.add_argument("value")
    args = parser.parse_args(argv)
    try:
        if args.action == "profile":
            obj = profile()
        else:
            source = read(args.source, MAX_SOURCE_BYTES)
            if args.action == "template":
                borrowed = ()
                if args.borrowed:
                    name, size = args.borrowed
                    if not re.fullmatch(r"[1-9][0-9]{0,6}", size):
                        raise Rejected("extent", "expected a positive decimal extent")
                    borrowed = ((name, int(size)),)
                sys.stdout.buffer.write(template(source, borrowed=borrowed))
                return 0
            data = read(args.sidecar, LIMIT)
            if args.action == "choices":
                obj = placements(source, data, args.function, args.value)
            else:
                raw, obj = build(source, data)
                if args.action == "object":
                    sys.stdout.buffer.write(raw)
                    return 0
    except (ValueError, OSError) as exc:
        error = exc.details if isinstance(exc, Rejected) else {
            "code": getattr(exc, "code", type(exc).__name__), "message": str(exc),
            "line": getattr(exc, "line", None)}
        print(json.dumps({"error": error}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(obj, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
