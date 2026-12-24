"""Independent supplied-object semantics for explicit x64 integer leaf plans.

No producer, machine-plan, encoder or linker is used by this checker. This
finite Python/Z3 instruction model is not a complete x86 ISA or loaded-image
proof, and provides no execution authority.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct

from .hia_arm64_object_validation import Budget, MAX_CORE_BYTES, MAX_QUERY_BYTES, capture_regular, _solver_identity
from .hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from .hia_program import verify_program, HIAProgramRejected

PROFILE = "hepta.hia.x86_64-scalar-leaf-module-supplied-object-semantics.v1"
SCHEMA = "hepta.hia.x86_64-scalar-leaf-module-object-validation.v1"
TARGET = "x86_64-unknown-linux-gnu"
MAX_OBJECT = 65536
MAX_EXPORTS = 8
MAX_ENTRY_BYTES = 1024
MAX_INSTRUCTIONS = 64
_WIDTHS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
_OPERATIONS = frozenset(("const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "int.cast"))
_ARGS = (7, 6, 2, 1, 8, 9)
_WRITABLE = frozenset((0, 1, 2, 6, 7, 8, 9, 10, 11))
_CALLEE_AND_SP = (3, 4, 5, 12, 13, 14, 15)
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")
_RESERVED = frozenset(("main", "start", "_start", "_init", "_fini", "abort", "calloc", "malloc", "free", "memset", "memcpy", "memmove"))
ASSUMPTIONS = (
    "Linux x86-64 LP64 SysV integer entry; low declared argument bits determine Core values, all other initial register bits remain arbitrary.",
    "The caller supplies a valid return-address word on an ABI-aligned private stack; no external code or memory contents are otherwise modeled.",
    "Every supplied text byte belongs to exactly one defined public function; only closed register instructions and one final RET are decoded.",
    "Source snapshots identify checker and solver files, not loaded Python/native correspondence; the independent decoder, Core model and pinned Z3 are trusted.",
    "No linker, loaded mapping, other ISA instructions, faults, signals, side channels, time bounds or whole-program safety are proved.",
)


class LeafModuleUnsupported(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise LeafModuleUnsupported("E_HIA_X64_LEAF_MODULE_PROOF: " + why)


def _selection():
    from .hia_native_helpers import native_helpers_scope_active
    from .hia_scalar_call_execution_scope import require_reference_selection, selected_scalar_call_execution
    require(not native_helpers_scope_active() and not any(key.startswith("HEPTA_HIA_")
        and key.endswith("_MANIFEST") for key in os.environ), "no native helper selection is admitted")
    from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
    selected = selected_hosted_scalar_producer()
    if selected is None:
        require_reference_selection()
    else:
        from .hia_hosted_x64_leaf_module_producer import HostedX64LeafModulePlanProducer
        require(type(selected) is HostedX64LeafModulePlanProducer,
                "only the explicit x64 module plan adapter may select this producer")
        selected.check_selection()
    require(selected_scalar_call_execution() is None, "no selected scalar execution owner is admitted")


def _core(source, budget):
    require(type(source) is bytes and 0 < len(source) <= MAX_CORE_BYTES,
            "bounded immutable canonical primitive Core bytes required")
    budget.check()
    checked = verify_program(source)
    require(checked.canonical_bytes == source and checked.structured_bytes is None,
            "exact canonical primitive Core required")
    document = checked.as_dict()
    functions = document["functions"]
    require(document["schema"] == "hepta.hia.program.v8" and 1 <= len(functions) <= MAX_EXPORTS,
            "bounded explicit primitive-v8 module required")
    require(checked.scalar_entrypoints == frozenset(f["name"] for f in functions),
            "all independent functions must be ordinary public scalar exports")
    for f in functions:
        name = f["name"]
        require(_NAME.fullmatch(name) and name not in _RESERVED and not name.startswith("__")
                and not f["effects"] and len(f["params"]) <= 6
                and all(p["type"] in _WIDTHS for p in f["params"])
                and len(f["returns"]) == 1 and f["returns"][0] in _WIDTHS
                and len(f["blocks"]) == 1, "closed unsigned LP64 scalar ABI required")
        b = f["blocks"][0]
        require(b["id"] == f["entry"] and b["params"] == f["params"] and b["term"]["op"] == "ret"
                and len(b["term"]["values"]) == 1 and len(b["ops"]) <= 64,
                "only bounded straight-line single-return Core is admitted")
        for op in b["ops"]:
            require(op["op"] in _OPERATIONS and len(op["out"]) == 1 and op["out"][0]["type"] in _WIDTHS
                    and (op["op"] != "int.cast" or op["attrs"] == {"mode": "wrap"}),
                    "unsupported operation or nonwrapping cast")
    budget.check()
    return checked, functions


def _align(value, alignment):
    return (value + alignment - 1) & -alignment


def _unpack(data, fmt, at):
    extent = struct.calcsize(fmt)
    require(0 <= at <= len(data) - extent, "truncated ELF metadata")
    return struct.unpack_from(fmt, data, at)


def _strings(names):
    raw, positions = bytearray(b"\0"), {}
    for name in names:
        positions[name] = len(raw)
        raw.extend(name.encode("ascii") + b"\0")
    return bytes(raw), positions


def bind_x64_leaf_module_object(data, exports):
    """Inspect exact supplied object metadata, all text, symbols and padding."""
    require(type(data) is bytes and 64 <= len(data) <= MAX_OBJECT, "bounded immutable ELF64 object required")
    require(type(exports) is tuple and 1 <= len(exports) <= MAX_EXPORTS
            and all(type(x) is str and _NAME.fullmatch(x) for x in exports)
            and len(set(exports)) == len(exports), "unique bounded public export inventory required")
    names = sorted(exports)
    h = _unpack(data, "<16sHHIQQQIHHHHHH", 0)
    shoff = h[6]
    require(h == (b"\x7fELF" + bytes([2, 1, 1, 0]) + bytes(8), 1, 62, 1, 0, 0, shoff,
                  0, 64, 0, 0, 64, 7, 5) and shoff % 8 == 0 and shoff >= 64
            and shoff + 7 * 64 == len(data), "closed x86-64 ET_REL header and file extent required")
    rows = [_unpack(data, "<IIQQQQIIQQ", shoff + i * 64) for i in range(7)]
    require(rows[0] == (0,) * 10, "null section metadata differs")
    labels = (".text", ".rela.text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack")
    shstrings, shnames = _strings(labels)
    strings, name_offsets = _strings(names)
    size = rows[1][5]
    require(0 < size <= MAX_EXPORTS * MAX_ENTRY_BYTES, "bounded complete machine text required")
    specs = ((1, 6, 16, 0, 0, 0, size), (4, 0, 8, 24, 3, 1, 0),
             (2, 0, 8, 24, 4, 2, 24 * (2 + len(names))), (3, 0, 1, 0, 0, 0, len(strings)),
             (3, 0, 1, 0, 0, 0, len(shstrings)), (1, 0, 1, 0, 0, 0, 0))
    cursor, contents = 64, {}
    for label, row, (typ, flags, alignment, entsize, link, info, length) in zip(labels, rows[1:], specs):
        at = _align(cursor, alignment)
        require(row == (shnames[label], typ, flags, 0, at, length, link, info, alignment, entsize)
                and at <= shoff - length and not any(data[cursor:at]), "closed ELF section differs: " + label)
        contents[label] = data[at:at + length]
        cursor = at + length
    require(shoff == _align(cursor, 8) and not any(data[cursor:shoff])
            and contents[".strtab"] == strings and contents[".shstrtab"] == shstrings,
            "hidden padding, section names or symbol strings differ")
    table = contents[".symtab"]
    require(table[:24] == bytes(24)
            and _unpack(table, "<IBBHQQ", 24) == (0, 3, 0, 1, 0, 0), "null and text-section symbols differ")
    spans = []
    for i, name in enumerate(names, 2):
        sym = _unpack(table, "<IBBHQQ", i * 24)
        require(sym[:4] == (name_offsets[name], 0x12, 0, 1), "external function definition differs")
        spans.append((name, sym[4], sym[5]))
    text, entries, cursor = contents[".text"], {}, 0
    for name, start, length in sorted(spans, key=lambda t: t[1]):
        require(start == cursor and 0 < length <= MAX_ENTRY_BYTES and start + length <= len(text),
                "public functions do not exactly partition all executable bytes")
        code = text[start:start + length]
        entries[name] = {"offset": start, "size": length, "sha256": sha256(code).hexdigest()}
        cursor += length
    require(cursor == len(text), "unbound executable byte extent")
    return text, {"target": TARGET, "format": "ELF64", "object_sha256": sha256(data).hexdigest(),
                  "text_sha256": sha256(text).hexdigest(), "text_file_offset": rows[1][4], "text_bytes": len(text),
                  "exports": entries, "imports": [], "relocations": [], "complete_text_partition": True}


def decode_leaf(data):
    """Independent decoder; no external disassembler or encoder/plan import."""
    require(type(data) is bytes and 0 < len(data) <= MAX_ENTRY_BYTES, "bounded leaf bytes required")
    pc, instructions = 0, []
    def take(n):
        nonlocal pc
        require(0 < n <= len(data) - pc, "truncated instruction")
        raw = data[pc:pc + n]
        pc += n
        return raw
    def byte():
        return take(1)[0]
    while pc < len(data):
        start = pc
        opcode, rex = byte(), None
        if 0x40 <= opcode <= 0x4f:
            rex = opcode
            opcode = byte()
        wide, r, x, b = bool(rex is not None and rex & 8), bool(rex is not None and rex & 4), bool(rex is not None and rex & 2), bool(rex is not None and rex & 1)
        width = 64 if wide else 32
        def reg(n):
            require(n in _WRITABLE, "callee-save, stack or unreviewed register is forbidden")
            return n
        def binary_regs():
            m = byte()
            require(m >> 6 == 3 and not x, "only explicit register-register encoding is admitted")
            return reg(((m >> 3) & 7) + 8 * r), reg((m & 7) + 8 * b)
        if opcode == 0xc3:
            require(rex is None and pc == len(data), "one exact terminal RET required")
            instructions.append(("ret",))
            break
        elif 0xb8 <= opcode <= 0xbf:
            require(not r and not x and rex != 0x40, "noncanonical immediate encoding")
            dst = reg((opcode & 7) + 8 * b)
            instructions.append(("imm", width, dst, int.from_bytes(take(8 if wide else 4), "little")))
        elif opcode in (0x89, 0x01, 0x29):
            source, destination = binary_regs()
            require(rex != 0x40, "redundant register prefix")
            instructions.append(({0x89: "mov", 0x01: "add", 0x29: "sub"}[opcode], width, destination, source))
        elif opcode == 0x8d:
            m, sib = byte(), byte()
            require(m >> 6 == 0 and m & 7 == 4 and sib >> 6 == 0 and rex != 0x40,
                    "only LEA base+index scale-one, no displacement/memory read is admitted")
            require((sib & 7) != 5 and ((sib >> 3) & 7) != 4,
                    "RIP-relative or missing base/index is forbidden")
            destination = reg(((m >> 3) & 7) + 8 * r)
            base = reg((sib & 7) + 8 * b)
            index = reg(((sib >> 3) & 7) + 8 * x)
            instructions.append(("lea", width, destination, base, index))
        elif opcode == 0x0f:
            extension = byte()
            destination, source = binary_regs()
            if extension == 0xaf:
                require(rex != 0x40, "redundant multiply prefix")
                instructions.append(("mul", width, destination, source))
            elif extension == 0xb6:
                need_rex = source >= 8 or destination >= 8 or source in (6, 7)
                require(not wide and (rex is not None) == need_rex,
                        "MOVZX requires the exact low-byte register prefix")
                instructions.append(("zext8", 32, destination, source))
            else:
                require(False, "unreviewed extended opcode")
        else:
            require(False, "control-flow, stack, memory or unreviewed instruction")
        require(pc > start and len(instructions) < MAX_INSTRUCTIONS, "leaf instruction budget exceeded")
    require(instructions and instructions[-1] == ("ret",) and 1 <= len(instructions) <= MAX_INSTRUCTIONS,
            "missing explicit final return")
    return tuple(instructions)


def _narrow(z, value, width):
    return value if width == 64 else z.ZeroExt(64 - width, z.Extract(width - 1, 0, value))


def _core_result(z, context, f, initial, budget):
    values = {p["name"]: _narrow(z, initial[_ARGS[i]], _WIDTHS[p["type"]])
              for i, p in enumerate(f["params"])}
    block = f["blocks"][0]
    for op in block["ops"]:
        budget.check()
        kind = op["op"]
        if kind == "const":
            v = z.BitVecVal(op["attrs"]["value"], 64, ctx=context)
        elif kind == "int.cast":
            v = values[op["args"][0]]
        else:
            lhs, rhs = (values[arg] for arg in op["args"])
            v = lhs + rhs if kind == "int.add.wrap" else lhs - rhs if kind == "int.sub.wrap" else lhs * rhs
        dest = op["out"][0]
        values[dest["name"]] = z.simplify(_narrow(z, v, _WIDTHS[dest["type"]]))
    return z.simplify(_narrow(z, values[block["term"]["values"][0]], _WIDTHS[f["returns"][0]]))


def _machine(z, context, decoded, initial, budget):
    registers = list(initial)
    for row in decoded[:-1]:
        budget.check()
        op, width, dst, *args = row
        if op == "imm":
            value = z.BitVecVal(args[0], 64, ctx=context)
        elif op == "lea":
            value = registers[args[0]] + registers[args[1]]
        elif op == "zext8":
            value = _narrow(z, registers[args[0]], 8)
        elif op == "mov":
            value = registers[args[0]]
        else:
            rhs = registers[args[0]]
            value = registers[dst] + rhs if op == "add" else registers[dst] - rhs if op == "sub" else registers[dst] * rhs
        registers[dst] = z.simplify(_narrow(z, value, width))
    return registers


def _identity(budget):
    _selection()
    root = Path(__file__).absolute().parent
    names = sorted(set((*CORE_ADMISSION_SOURCE_FILES, Path(__file__).name, "hia_arm64_object_validation.py",
                        "hia_scalar_call_execution_scope.py", "hia_producer_scope_state.py",
                        "hia_compiler_producer.py", "hia_hosted_scalar_producer.py",
                        "hia_typed_workspace_producer.py", "hia_complete_pipeline_producer.py",
                        "hia_hosted_x64_leaf_module_producer.py")))
    files = {}
    for name in names:
        path = root / name
        require(not path.is_symlink(), "checker source must be a regular installed file")
        files[name] = capture_regular(path, 8 * 1024 * 1024, budget)
    return {"files": files, "sha256": sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


def validate_x64_leaf_module_object(source, object_bytes, *, timeout_ms=15000):
    """Prove exact supplied bytes, every export and full logical integer RAX.

    The caller owns the deadline. Unsupported, refuted or unknown never yields
    success. No linked or loaded image is admitted here.
    """
    budget = Budget(timeout_ms)
    report = {"schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "unknown",
              "assumptions": list(ASSUMPTIONS), "claims": {}, "entries": {},
              "scope": {"supplied_object_only": True, "producer_used": False, "re_emission_used": False,
                        "native_execution_observed": False, "execution_authorized": False,
                        "linked_image_checked": False, "loaded_image_checked": False,
                        "whole_abi_proved": False, "whole_isa_proved": False}}
    try:
        report["checker_before"] = _identity(budget)
        checked, functions = _core(source, budget)
        report["core_sha256"] = checked.sha256
        text, binding = bind_x64_leaf_module_object(object_bytes, tuple(f["name"] for f in functions))
        report["object_binding"] = binding
        import z3 as z
        report["solver_before"] = _solver_identity(z, budget)
        query_bytes = 0
        for f in functions:
            budget.check()
            name = f["name"]
            entry = binding["exports"][name]
            decoded = decode_leaf(text[entry["offset"]:entry["offset"] + entry["size"]])
            context = z.Context()
            initial = [z.BitVec("entry_register_" + str(i), 64, ctx=context) for i in range(16)]
            bv = lambda n: z.BitVecVal(n, 64, ctx=context)
            # At a conventional called SysV entry, [RSP] contains the valid
            # return-address word; alignment and nonwrapping pop are modeled.
            pre = z.And((initial[4] & bv(15)) == bv(8), z.UGT(initial[4], bv(0)),
                        z.ULE(initial[4], bv((1 << 64) - 9)))
            result = _machine(z, context, decoded, initial, budget)
            expected = _core_result(z, context, f, initial, budget)
            entry_report = {"range": entry, "instruction_count": len(decoded), "decoded": [list(row) for row in decoded],
                            "one_terminal_ret": True, "no_explicit_stack_or_data_memory_access": True,
                            "obligations": []}
            report["entries"][name] = entry_report
            obligations = (
                ("caller_stack_precondition_is_satisfiable", pre, "sat"),
                ("integer_callee_state_and_sp_before_ret_preserved",
                 z.And(pre, z.Or(*(result[i] != initial[i] for i in _CALLEE_AND_SP))), "unsat"),
                ("full_rax_equals_zero_extended_core_result", z.And(pre, result[0] != expected), "unsat"),
            )
            for key, proposition, wanted in obligations:
                solver = z.Solver(ctx=context)
                solver.add(proposition)
                query = solver.to_smt2()
                payload = query.encode()
                query_bytes += len(payload)
                require(query_bytes <= MAX_QUERY_BYTES, "combined SMT query budget exceeded")
                row = {"name": key, "expected": wanted, "smt2": query, "smt2_sha256": sha256(payload).hexdigest()}
                entry_report["obligations"].append(row)
                solver.set(timeout=budget.remaining_ms())
                outcome = solver.check()
                row["result"] = str(outcome)
                budget.check()
                if str(outcome) != wanted:
                    report["status"] = "refuted" if outcome == z.sat and wanted == "unsat" else "unknown"
                    report["error"] = {"entry": name, "obligation": key}
                    if report["status"] == "refuted":
                        model = solver.model()
                        row["counterexample_registers"] = [model.eval(reg, model_completion=True).as_long() for reg in initial]
                    return report
        report["solver_after"] = _solver_identity(z, budget)
        report["checker_after"] = _identity(budget)
        if report["solver_before"] != report["solver_after"] or report["checker_before"] != report["checker_after"]:
            raise RuntimeError("checker or solver identity changed during proof")
        budget.check()
        report.update(ok=True, status="smt_validated_not_executed", claims={
            "complete_text_partition": True, "all_public_entry_full_rax_modeled_refinement": True,
            "modeled_integer_callee_state_and_pre_ret_sp_preserved": True,
            "one_final_ret_no_other_control_or_explicit_data_memory_access": True})
    except Exception as error:
        report.update(ok=False, claims={}, status=("unsupported" if isinstance(error, LeafModuleUnsupported)
                      else "rejected" if isinstance(error, HIAProgramRejected) else "unknown"),
                      error={"type": type(error).__name__, "message": str(error)})
    return report
