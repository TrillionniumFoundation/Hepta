"""Independent, finite ARM64 module object binding and per-entry semantics.

The v1 single-function checker retains its old admission. This explicit
module profile consumes one actual Mach-O/ELF object, including every symbol,
all text, and all metadata. It does not rebuild or split an object, link,
load or execute it, or authorize the Agent/Runtime to do so.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import time

from .hia_arm64_object_format import Arm64ObjectUnsupported, TARGETS, _align, _unpack, _zero_gaps, require
from .hia_arm64_object_machine import execute_arm64_scalar
from .hia_arm64_object_validation import (
    ASSUMPTIONS, Budget, MAX_CORE_BYTES, MAX_QUERY_BYTES, _checker_identity,
    _solver_identity, capture_regular,
)
from .hia_program import HIAProgramRejected, verify_program

PROFILE = "hepta.hia.arm64-scalar-module-supplied-object-semantics.v1"
WIDTHS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
OPERATIONS = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "int.cast"})
MAX_FUNCTIONS = 8
MAX_FUNCTION_TEXT = 4096
MAX_OBJECT = 65536
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")
_RESERVED = frozenset({"main", "start", "_start", "_init", "_fini", "__gmon_start__", "__cxa_finalize", "__dso_handle"})


def _table(names, prefix, initial):
    table = bytearray(initial)
    offsets = {}
    for name in names:
        offsets[name] = len(table)
        table.extend(prefix + name.encode("ascii") + b"\0")
    return bytes(table), offsets


def _complete_ranges(text, spans):
    cursor = 0
    records = {}
    for name, start, size in sorted(spans, key=lambda row: row[1]):
        require(start == cursor and start % 4 == 0 and 0 < size <= MAX_FUNCTION_TEXT
                and size % 4 == 0 and start + size <= len(text),
                "public function ranges must exactly partition all aligned text")
        code = text[start:start + size]
        records[name] = {"offset": start, "size": size, "text_sha256": sha256(code).hexdigest()}
        cursor += size
    require(cursor == len(text), "unbound text bytes are not admitted")
    return records


def _macho(data, names):
    count = len(names)
    require(_unpack(data, "<8I", 0) == (0xfeedfacf, 0x0100000c, 0, 1, 4, 280, 0, 0),
            "closed ARM64 MH_OBJECT header required")
    segment = _unpack(data, "<II16sQQQQiiII", 32)
    section = _unpack(data, "<16s16sQQIIIIIIII", 104)
    size, offset = section[3], section[4]
    require(offset == 320 and 0 < size <= MAX_FUNCTIONS * MAX_FUNCTION_TEXT
            and size % 4 == 0 and offset + size <= len(data)
            and segment == (0x19, 152, bytes(16), 0, size, offset, size, 7, 7, 1, 0),
            "exact one-segment complete text required")
    reloc = _align(offset + size, 8)
    require(section == (b"__text" + bytes(10), b"__TEXT" + bytes(10), 0, size,
                        offset, 4, reloc, 0, 0x80000400, 0, 0, 0),
            "zero-relocation Mach-O text contract differs")
    require(_unpack(data, "<6I", 184) == (0x32, 24, 1, 13 << 16, 0, 0),
            "explicit macOS 13 build target required")
    strings, string_indexes = _table(names, b"_", b"\0")
    sym, strings_at = reloc, reloc + count * 16
    require(_unpack(data, "<6I", 208) == (2, 24, sym, count, strings_at, len(strings))
            and strings_at + len(strings) == len(data) and data[strings_at:] == strings,
            "exact external definition and C-name inventory required")
    require(_unpack(data, "<20I", 232) == (0x0b, 80, 0, 0, 0, count, count, 0, *([0] * 12)),
            "unreviewed dynamic symbol entries")
    starts = []
    for i, name in enumerate(names):
        row = _unpack(data, "<IBBHQ", sym + i * 16)
        require(row[:4] == (string_indexes[name], 0x0f, 1, 0), "wrong public Mach-O symbol")
        starts.append((name, row[4]))
    starts.sort(key=lambda row: row[1])
    spans = [(name, start, (starts[i + 1][1] if i + 1 < count else size) - start)
             for i, (name, start) in enumerate(starts)]
    _zero_gaps(data, [(0, 312), (offset, offset + size), (sym, strings_at), (strings_at, len(data))])
    return data[offset:offset + size], spans, offset


def _elf(data, names):
    count = len(names)
    header = _unpack(data, "<16sHHIQQQIHHHHHH", 0)
    shoff = header[6]
    require(header == (b"\x7fELF" + bytes([2, 1, 1, 0]) + bytes(8), 1, 183, 1,
                       0, 0, shoff, 0, 64, 0, 0, 64, 7, 5)
            and shoff % 8 == 0 and shoff >= 64 and shoff + 7 * 64 == len(data),
            "closed AArch64 ELF object header and section extent required")
    rows = [_unpack(data, "<IIQQQQIIQQ", shoff + i * 64) for i in range(7)]
    require(rows[0] == (0,) * 10, "null ELF section differs")
    sections = (".text", ".rela.text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack")
    text_row = rows[1]
    size, offset = text_row[5], text_row[4]
    require(0 < size <= MAX_FUNCTIONS * MAX_FUNCTION_TEXT and size % 4 == 0
            and offset % 4 == 0 and offset + size <= len(data) and text_row[8] in (16, 32, 64),
            "bounded aligned complete ELF text required")
    strings, indexes = _table(names, b"", b"\0$x\0")
    section_strings = b"\0" + b"".join(name.encode("ascii") + b"\0" for name in sections)
    specs = ((1, 6, text_row[8], 0, 0, 0, size), (4, 0, 8, 24, 3, 1, 0),
             (2, 0, 8, 24, 4, 3, 24 * (3 + count)), (3, 0, 1, 0, 0, 0, len(strings)),
             (3, 0, 1, 0, 0, 0, len(section_strings)), (1, 0, 1, 0, 0, 0, 0))
    cursor, name_index = 64, 1
    intervals, contents = [(0, 64)], {}
    for name, row, spec in zip(sections, rows[1:], specs):
        typ, flags, alignment, entry, link, info, count_bytes = spec
        start = _align(cursor, alignment)
        require(row == (name_index, typ, flags, 0, start, count_bytes, link, info, alignment, entry)
                and start <= shoff - count_bytes, "closed ELF sections differ: " + name)
        contents[name] = data[start:start + count_bytes]
        if count_bytes:
            intervals.append((start, start + count_bytes))
        cursor = start + count_bytes
        name_index += len(name) + 1
    require(shoff == _align(cursor, 8), "ELF trailing gap differs")
    require(contents[".strtab"] == strings and contents[".shstrtab"] == section_strings,
            "ELF string inventories differ")
    sym = contents[".symtab"]
    require(_unpack(sym, "<IBBHQQ", 0) == (0, 0, 0, 0, 0, 0)
            and _unpack(sym, "<IBBHQQ", 24) == (0, 3, 0, 1, 0, 0)
            and _unpack(sym, "<IBBHQQ", 48) == (1, 0, 0, 1, 0, 0),
            "exact local $x and section symbol inventory required")
    spans = []
    for i, name in enumerate(names):
        row = _unpack(sym, "<IBBHQQ", 72 + i * 24)
        require(row[:4] == (indexes[name], 0x12, 0, 1), "wrong public STT_FUNC")
        spans.append((name, row[4], row[5]))
    intervals.append((shoff, len(data)))
    _zero_gaps(data, intervals)
    return contents[".text"], spans, offset


def bind_arm64_scalar_module_object(data, exports, target):
    """Bind the supplied combined object, not a list of per-function objects."""
    require(type(data) is bytes and 0 < len(data) <= MAX_OBJECT, "bounded immutable module object required")
    require(type(exports) is tuple and 1 <= len(exports) <= MAX_FUNCTIONS
            and all(type(name) is str and _NAME.fullmatch(name) for name in exports)
            and len(set(exports)) == len(exports), "bounded unique ordinary exports required")
    require(type(target) is str and target in TARGETS, "unknown ARM64 target")
    names = sorted(exports)
    text, spans, offset = (_macho(data, names) if target == "arm64-apple-macos13" else _elf(data, names))
    entries = _complete_ranges(text, spans)
    return text, {"target": target, "format": TARGETS[target], "object_sha256": sha256(data).hexdigest(),
                  "text_sha256": sha256(text).hexdigest(), "text_file_offset": offset,
                  "text_bytes": len(text), "exports": entries, "imports": [], "relocations": [],
                  "complete_text_partition": True, "final_image_checked": False, "loaded_image_checked": False}


def _admit(source, budget):
    require(type(source) is bytes and 0 < len(source) <= MAX_CORE_BYTES, "bounded immutable Core bytes required")
    budget.check()
    checked = verify_program(source)
    doc = checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"] == "hepta.hia.program.v8"
            and 1 <= len(doc["functions"]) <= MAX_FUNCTIONS, "bounded primitive v8 module required")
    require(checked.scalar_entrypoints == frozenset(f["name"] for f in doc["functions"]),
            "all module functions must be ordinary scalar exports")
    for f in doc["functions"]:
        require(f["name"] not in _RESERVED and not f["name"].startswith("__")
                and not f["effects"] and len(f["params"]) <= 6 and len(f["returns"]) == 1
                and all(p["type"] in WIDTHS for p in f["params"]) and f["returns"][0] in WIDTHS
                and len(f["blocks"]) == 1, "closed unsigned LP64 scalar entries only")
        b = f["blocks"][0]
        require(b["id"] == f["entry"] and b["params"] == f["params"] and b["term"]["op"] == "ret"
                and len(b["term"]["values"]) == 1 and len(b["ops"]) <= 64,
                "bounded independent straight-line function required")
        require(all(op["op"] in OPERATIONS and len(op["out"]) == 1 and op["out"][0]["type"] in WIDTHS
                    and (op["op"] != "int.cast" or op["attrs"] == {"mode": "wrap"})
                    for op in b["ops"]), "unsupported operation or nonwrapping cast")
    budget.check()
    return checked, doc["functions"]


def _result(z, context, function, initial, budget):
    def narrow(value, typ):
        width = WIDTHS[typ]
        return value if width == 64 else z.ZeroExt(64 - width, z.Extract(width - 1, 0, value))
    values = {param["name"]: narrow(initial[i], param["type"]) for i, param in enumerate(function["params"])}
    block = function["blocks"][0]
    for op in block["ops"]:
        budget.check()
        identifier = op["op"]
        if identifier == "const":
            value = z.BitVecVal(op["attrs"]["value"], 64, ctx=context)
        elif identifier == "int.cast":
            value = values[op["args"][0]]
        else:
            left, right = (values[arg] for arg in op["args"])
            value = left + right if identifier == "int.add.wrap" else left - right if identifier == "int.sub.wrap" else left * right
        output = op["out"][0]
        values[output["name"]] = z.simplify(narrow(value, output["type"]))
    return z.simplify(narrow(values[block["term"]["values"][0]], function["returns"][0]))


def _identity(budget):
    path = Path(__file__).absolute()
    if path.is_symlink():
        raise RuntimeError("module checker source must be an ordinary file")
    return {"common": _checker_identity(budget),
            "module": capture_regular(path, 8 * 1024 * 1024, budget)}


def validate_arm64_scalar_module_object(source, data, *, target, timeout_ms=15000):
    """One shared deadline and actual object identity, five obligations per entry."""
    budget = Budget(timeout_ms)
    answer = {"schema": "hepta.hia.arm64-scalar-module-object-validation.v1", "profile": PROFILE,
              "ok": False, "status": "unknown", "claims": {}, "entries": {},
              "assumptions": list(ASSUMPTIONS) + ["Every export is an independent straight-line body; usize is unsigned LP64."],
              "scope": {"supplied_object_only": True, "re_emission_used": False,
                        "split_objects_used": False, "native_execution_observed": False, "final_image_checked": False,
                        "loaded_image_checked": False, "execution_authorized": False, "whole_abi_proved": False,
                        "whole_isa_proved": False, "loaded_python_correspondence_proved": False,
                        "mcp_arm_proof_enabled": False}}
    try:
        answer["checker_before"] = _identity(budget)
        checked, functions = _admit(source, budget)
        answer["core_sha256"] = checked.sha256
        text, binding = bind_arm64_scalar_module_object(data, tuple(f["name"] for f in functions), target)
        answer["object_binding"] = binding
        import z3 as z
        answer["solver_before"] = _solver_identity(z, budget)
        query_bytes = 0
        for function in functions:
            budget.check()
            context = z.Context()
            initial = tuple(z.BitVec("entry_x" + str(i), 64, ctx=context) for i in range(31))
            sp = z.BitVec("entry_sp", 64, ctx=context)
            bv = lambda value: z.BitVecVal(value, 64, ctx=context)
            assumptions = z.And(z.UGE(sp, bv(576)), z.ULE(sp, bv((1 << 64) - 16)),
                                sp & bv(15) == bv(0), initial[30] & bv(3) == bv(0), initial[30] != bv(0))
            entry = binding["exports"][function["name"]]
            machine = execute_arm64_scalar(text[entry["offset"]:entry["offset"] + entry["size"]],
                                           z, context, initial, sp, budget.check)
            expected = _result(z, context, function, initial, budget)
            entry_report = {"range": entry, "frame_bytes": machine["frame_bytes"],
                            "instructions_executed": machine["instructions_executed"], "obligations": []}
            answer["entries"][function["name"]] = entry_report
            obligations = (
                ("caller_precondition_is_satisfiable", assumptions, "sat"),
                ("stack_accesses_within_owned_initialized_frame", z.Or(machine["memory_fault_normalization_counterexample"],
                    z.And(assumptions, machine["normalized_memory_fault"])), "unsat"),
                ("integer_callee_state_and_sp_preserved", z.And(assumptions, machine["abi_fault"]), "unsat"),
                ("complete_straight_line_returns_to_restored_lr", z.And(assumptions, machine["termination_fault"]), "unsat"),
                ("full_x0_equals_zero_extended_core_result", z.And(assumptions, machine["result"] != expected), "unsat"),
            )
            for name, proposition, wanted in obligations:
                solver = z.Solver(ctx=context)
                solver.add(proposition)
                query = solver.to_smt2()
                raw = query.encode()
                query_bytes += len(raw)
                if query_bytes > MAX_QUERY_BYTES:
                    raise RuntimeError("combined retained SMT query bound exhausted")
                row = {"name": name, "expected": wanted, "smt2": query, "smt2_sha256": sha256(raw).hexdigest()}
                entry_report["obligations"].append(row)
                solver.set(timeout=budget.remaining_ms())
                outcome = solver.check()
                row["result"] = str(outcome)
                budget.check()
                if str(outcome) != wanted:
                    normalization_failure = name == "stack_accesses_within_owned_initialized_frame" and outcome == z.sat and z.is_true(
                        solver.model().eval(machine["memory_fault_normalization_counterexample"], model_completion=True))
                    answer["status"] = "refuted" if outcome == z.sat and wanted == "unsat" and not normalization_failure else "unknown"
                    answer["error"] = {"entry": function["name"], "obligation": name}
                    return answer
        answer["solver_after"] = _solver_identity(z, budget)
        answer["checker_after"] = _identity(budget)
        if answer["solver_before"] != answer["solver_after"] or answer["checker_before"] != answer["checker_after"]:
            raise RuntimeError("checker or solver identity changed")
        budget.check()
        answer.update(ok=True, status="smt_validated_not_executed",
                      claims={"all_public_entries_modeled_and_validated": True, "complete_text_partition": True,
                              "bounded_private_stack_and_modeled_integer_abi": True})
    except Exception as error:
        answer.update(ok=False, claims={}, status=("unsupported" if isinstance(error, Arm64ObjectUnsupported)
                      else "rejected" if isinstance(error, HIAProgramRejected) else "unknown"),
                      error={"type": type(error).__name__, "message": str(error)})
    return answer
