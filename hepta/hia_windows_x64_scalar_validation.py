"""Independent COFF layout and Microsoft x64 integer leaf semantics.

No import of the emitter or its layout/encoding tables. The model is an
identified Python/Z3 model, not a full Intel ISA or Windows loader theorem.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import struct

from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular
from .hia_program import verify_program

TARGET = "x86_64-pc-windows-msvc"
PROFILE = "hepta.hia.windows-x64-coff-supplied-object-semantics.v1"
ASSUMPTIONS = [
    "Microsoft x64 caller supplies u64 values in RCX, RDX, R8, R9 in argument order.",
    "Entry stack is a live aligned Win64 call stack with a readable valid 8-byte return address and caller home space; text is mapped unchanged and executable.",
    "All initial GPRs are arbitrary except caller ABI obligations; nonvolatile GPRs and stack pointer are preserved until the final RET; only the architectural return-address read occurs.",
    "The identified Python/Z3/Core/object/decoder models are trusted; the model is not an independently machine-checked complete ISA specification.",
    "No PE linking, loader, unwind, SEH, CET, FP/SIMD, faults, concurrency, timing, side-channel, whole ABI or native Windows execution claim.",
]
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")


class Unsupported(ValueError):
    pass


def require(predicate, detail):
    if not predicate:
        raise Unsupported("E_HIA_WINDOWS_X64_OBJECT_PROOF: " + detail)


def _core(source):
    require(type(source) is bytes and 0 < len(source) <= 131072, "bounded immutable Core required")
    checked = verify_program(source)
    doc = checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"] == "hepta.hia.program.v8"
            and len(doc["functions"]) == 1, "exact primitive v8 single function required")
    fn = doc["functions"][0]
    name = fn["name"]
    require(_NAME.fullmatch(name) and not name.startswith("__")
            and name not in {"main", "start", "_start", "WinMain", "wWinMain", "DllMain",
                             "mainCRTStartup", "WinMainCRTStartup", "_DllMainCRTStartup"}
            and checked.scalar_entrypoints == frozenset({name}), "ordinary scalar export required")
    require(len(fn["params"]) <= 4 and all(p["type"] == "u64" for p in fn["params"])
            and fn["returns"] == ["u64"] and not fn["effects"] and len(fn["blocks"]) == 1,
            "bounded unsigned register leaf required")
    b = fn["blocks"][0]
    require(b["id"] == fn["entry"] and b["params"] == fn["params"]
            and b["term"]["op"] == "ret" and len(b["term"]["values"]) == 1
            and len(b["ops"]) <= 3, "one straight-line single-return block required")
    require(all(o["op"] in ("const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap")
                and len(o["out"]) == 1 and o["out"][0]["type"] == "u64" for o in b["ops"]),
            "unsupported Core operation")
    return checked, fn, b


def bind_windows_x64_scalar_object(data, *, export, target=TARGET):
    """Inspect every supplied object byte independently, with no re-emission."""
    require(target == TARGET and type(target) is str, "exact Windows MSVC x64 target required")
    require(type(export) is str and _NAME.fullmatch(export), "invalid expected export")
    require(type(data) is bytes and 83 <= len(data) <= 512, "ordinary bounded COFF extent required")
    machine, sections, timestamp, symbols, count, optional, flags = struct.unpack_from("<HHIIIHH", data)
    require((machine, sections, timestamp, count, optional, flags) == (0x8664, 1, 0, 1, 0, 0),
            "closed deterministic AMD64 object header required")
    name, vsize, vaddr, raw_size, raw_at, rel, line, relocations, lines, characteristics = \
        struct.unpack_from("<8sIIIIIIHHI", data, 20)
    require(name == b".text\0\0\0" and (vsize, vaddr, rel, line, relocations, lines) == (0, 0, 0, 0, 0, 0)
            and raw_at == 60 and 1 <= raw_size <= 64 and characteristics == 0x60500020,
            "one executable/read-only text section with no relocations or line records required")
    text_end = raw_at + raw_size
    require(symbols == (text_end + 3) // 4 * 4 and symbols + 22 <= len(data)
            and not any(data[text_end:symbols]), "symbol table must follow text with only bounded zero padding")
    raw_name, value, section, kind, storage, aux = struct.unpack_from("<8sIhHBB", data, symbols)
    require((value, section, kind, storage, aux) == (0, 1, 0x20, 2, 0),
            "sole ordinary external function symbol must bind text start and own all text")
    string_at = symbols + 18
    table_size = struct.unpack_from("<I", data, string_at)[0]
    require(table_size >= 4 and string_at + table_size == len(data), "exact string table extent required")
    string_data = data[string_at + 4:]
    expected = export.encode("ascii")
    if len(expected) <= 8:
        require(raw_name == expected.ljust(8, b"\0") and not string_data,
                "inline export name must match and no unbound strings")
    else:
        require(raw_name[:4] == bytes(4) and int.from_bytes(raw_name[4:], "little") == 4
                and string_data == expected + b"\0", "long external name offset/extent differs")
    text = data[raw_at:text_end]
    return text, {"format": "COFF", "target": TARGET, "machine": machine, "sections": [".text"],
                  "exports": {export: {"offset": 0, "size": len(text), "file_offset": raw_at,
                                       "text_sha256": sha256(text).hexdigest()}},
                  "imports": [], "relocations": 0, "complete_object_extent": len(data),
                  "object_sha256": sha256(data).hexdigest()}


def _decode_execute(text, z, context, initial, check):
    # Independent exact opcode/REX/ModRM decode. No memory addressing (mod!=3),
    # no prefix variants, no control transfer other than single terminal RET.
    volatile = {0, 1, 2, 8, 9, 10, 11}
    registers = list(initial)
    pc, count = 0, 0
    while pc < len(text):
        check()
        first = text[pc]
        pc += 1
        count += 1
        if first == 0xc3:
            require(pc == len(text), "RET must be sole terminal byte, no unreachable text")
            return registers, count
        require(first in (0x48, 0x49, 0x4c, 0x4d) and pc < len(text),
                "only reviewed REX.W integer register forms admitted")
        opcode = text[pc]
        pc += 1
        if 0xb8 <= opcode <= 0xbf:
            require(first in (0x48, 0x49) and pc + 8 <= len(text), "invalid movabs immediate encoding")
            dst = (opcode - 0xb8) + (8 if first & 1 else 0)
            require(dst in volatile, "nonvolatile or stack register destination refused")
            registers[dst] = z.BitVecVal(int.from_bytes(text[pc:pc+8], "little"), 64, ctx=context)
            pc += 8
            continue
        multiply = opcode == 0x0f
        if multiply:
            require(pc < len(text) and text[pc] == 0xaf, "unreviewed two-byte opcode")
            pc += 1
        else:
            require(opcode in (0x89, 0x01, 0x29), "unreviewed integer opcode")
        require(pc < len(text), "truncated ModRM")
        mode = text[pc]
        pc += 1
        require(mode >> 6 == 3, "memory operand not admitted")
        reg = ((mode >> 3) & 7) + (8 if first & 4 else 0)
        rm = (mode & 7) + (8 if first & 1 else 0)
        require(reg in volatile and rm in volatile, "nonvolatile or stack register access refused")
        if multiply:
            registers[reg] = z.simplify(registers[reg] * registers[rm])
        elif opcode == 0x89:
            registers[rm] = registers[reg]
        elif opcode == 0x01:
            registers[rm] = z.simplify(registers[rm] + registers[reg])
        else:
            registers[rm] = z.simplify(registers[rm] - registers[reg])
    raise Unsupported("E_HIA_WINDOWS_X64_OBJECT_PROOF: missing terminal RET")


def _expected(fn, block, z, context, initial):
    mapping = {parameter["name"]: initial[register]
               for parameter, register in zip(fn["params"], (1, 2, 8, 9))}
    operators = {"int.add.wrap": lambda a, b: a + b,
                 "int.sub.wrap": lambda a, b: a - b,
                 "int.mul.wrap": lambda a, b: a * b}
    for op in block["ops"]:
        identifier = op["op"]
        if identifier == "const":
            value = z.BitVecVal(op["attrs"]["value"], 64, ctx=context)
        else:
            value = operators[identifier](*(mapping[a] for a in op["args"]))
        mapping[op["out"][0]["name"]] = z.simplify(value)
    return mapping[block["term"]["values"][0]]


def _identity(budget):
    path = Path(__file__).absolute()
    require(not path.is_symlink(), "ordinary checker source required")
    return {"common": _checker_identity(budget),
            "windows_checker": capture_regular(path, 8 * 1024 * 1024, budget)}


def validate_windows_x64_scalar_object(source, data, *, target=TARGET, timeout_ms=15000):
    """Validate supplied immutable bytes. Unsupported, unknown, late, SAT counterexamples never pass."""
    budget = Budget(timeout_ms)
    result = {"schema": "hepta.hia.windows-x64-coff-scalar-object-validation.v1", "profile": PROFILE,
              "ok": False, "status": "unknown", "claims": {}, "obligations": [],
              "scope": {"supplied_object_only": True, "re_emission_used": False,
                        "execution_authorized": False, "native_windows_execution_observed": False,
                        "final_image_checked": False, "whole_abi_proved": False, "whole_isa_proved": False},
              "assumptions": list(ASSUMPTIONS)}
    try:
        result["checker_before"] = _identity(budget)
        checked, fn, block = _core(source)
        result.update(core_sha256=checked.sha256, input_sha256=sha256(source).hexdigest())
        text, binding = bind_windows_x64_scalar_object(data, export=fn["name"], target=target)
        result.update(object_binding=binding, object_sha256=binding["object_sha256"])
        import z3 as z
        result["solver_before"] = _solver_identity(z, budget)
        context = z.Context()
        initial = [z.BitVec("entry_r" + str(i), 64, ctx=context) for i in range(16)]
        final, count = _decode_execute(text, z, context, initial, budget.check)
        expected = _expected(fn, block, z, context, initial)
        nonvolatile_and_rsp = (3, 4, 5, 6, 7, 12, 13, 14, 15)
        result["decoded_instructions"] = count
        obligations = (
            ("full_rax_equals_core_u64_result", final[0] != expected),
            ("nonvolatile_gprs_and_rsp_unchanged_before_ret",
             z.Or(*(final[reg] != initial[reg] for reg in nonvolatile_and_rsp))),
        )
        for name, proposition in obligations:
            solver = z.Solver(ctx=context)
            solver.add(proposition)
            query = solver.to_smt2()
            require(len(query.encode()) <= 128 * 1024, "SMT query exceeds bound")
            row = {"name": name, "expected": "unsat", "smt2": query,
                   "smt2_sha256": sha256(query.encode()).hexdigest()}
            result["obligations"].append(row)
            solver.set(timeout=budget.remaining_ms())
            status = solver.check()
            row["result"] = str(status)
            budget.check()
            if status != z.unsat:
                result["status"] = "refuted" if status == z.sat else "unknown"
                if status == z.sat:
                    result["counterexample_gprs"] = [solver.model().eval(r, model_completion=True).as_long()
                                                       for r in initial]
                return result
        result["solver_after"] = _solver_identity(z, budget)
        result["checker_after"] = _identity(budget)
        require(result["solver_before"] == result["solver_after"]
                and result["checker_before"] == result["checker_after"], "identity changed")
        budget.check()
        result.update(ok=True, status="smt_validated_not_executed",
                      claims={"complete_object_and_text_bound": True,
                              "all_text_decoded_single_final_ret": True,
                              "register_only_no_data_memory_access_except_ret": True,
                              "modeled_nonvolatile_gprs_and_rsp_preserved_before_ret": True,
                              "full_rax_equals_core_u64_result": True})
    except Exception as error:
        result.update(ok=False, status="unsupported" if isinstance(error, Unsupported) else "unknown",
                      claims={}, error={"type": type(error).__name__, "message": str(error)})
    return result
