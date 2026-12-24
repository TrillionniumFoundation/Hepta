"""Explicit machine-plan candidate for a public x86-64 scalar leaf module.

The model/agent authors every physical instruction; no register allocator,
profitability search or implicit optimizer runs here. The old general direct
backend, v1-v5 plans and Agent/Runtime execution profiles are unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import tempfile
import time

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_arm64_object_validation import Budget, capture_regular
from .hia_machine_elf import write_elf_object
from .hia_program import HIAProgramRejected, _decode, verify_program
from .hia_scalar_leaf import _hosted_producer
from .hia_x64_scalar_leaf_module_validation import (
    TARGET, PROFILE as VALIDATION_PROFILE, _core, _selection, _identity as checker_identity,
    bind_x64_leaf_module_object, validate_x64_leaf_module_object,
)

PLAN_SCHEMA = "hepta.hia.agent.x86_64.scalar-leaf-module-plan.v1"
PROFILE = "hepta.hia.program.x86_64-scalar-leaf-module-hosted.v1"
MAX_INSTRUCTIONS = 64
MAX_ENTRY_BYTES = 1024
_REG = {"rax": 0, "rcx": 1, "rdx": 2, "rsi": 6, "rdi": 7, "r8": 8, "r9": 9, "r10": 10, "r11": 11}
_BINARY = {"mov": 0x89, "add": 0x01, "sub": 0x29, "mul": None}


class X64LeafPlanRejected(ValueError):
    def __init__(self, why, *, validation=None):
        super().__init__("E_HIA_X64_LEAF_MODULE_PLAN: " + why)
        self.validation = validation


def require(ok, why):
    if not ok:
        raise X64LeafPlanRejected(why)


def _scope():
    _selection()
    _hosted_producer()


def _producer_identity(budget):
    _scope()
    from .hia_program_native import _implementation_hash
    root = Path(__file__).absolute().parent
    files = {}
    for name in (Path(__file__).name, "hia_x64_scalar_leaf_module_validation.py",
                 "hia_arm64_object_validation.py", "hia_scalar_leaf.py", "artifact_publication.py"):
        path = root / name
        require(not path.is_symlink(), "producer sources must be ordinary installed files")
        files[name] = capture_regular(path, 8 * 1024 * 1024, budget)
    identity = {"source_files": files, "retained_backend_source_identity": _implementation_hash()}
    budget.check()
    return {**identity, "sha256": sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


def _reg(name):
    require(type(name) is str and name in _REG, "only explicit caller-clobbered integer registers are admitted")
    return _REG[name]


def _rex(wide, reg=0, index=0, base=0, force=False):
    value = 0x40 | (8 if wide else 0) | ((reg >> 3) << 2) | ((index >> 3) << 1) | (base >> 3)
    return bytes([value]) if value != 0x40 or force else b""


def _modrm(mode, reg, rm):
    return bytes([(mode << 6) | ((reg & 7) << 3) | (rm & 7)])


def _encode(row):
    require(type(row) is dict and type(row.get("op")) is str, "exact instruction object required")
    op = row["op"]
    if op == "ret":
        require(set(row) == {"op"}, "RET takes no arguments")
        return b"\xc3"
    if op == "zext8":
        require(set(row) == {"op", "dst", "src"}, "MOVZX8 requires explicit destination and source")
        dst, src = _reg(row["dst"]), _reg(row["src"])
        return _rex(False, reg=dst, base=src, force=src in (6, 7)) + b"\x0f\xb6" + _modrm(3, dst, src)
    require(op[-2:] in {"32", "64"}, "explicit 32- or 64-bit instruction required")
    kind = op[:-2]
    wide = op[-2:] == "64"
    if kind == "lea":
        require(set(row) == {"op", "dst", "base", "index"}, "LEA requires explicit destination, base and index")
        dst, base, index = _reg(row["dst"]), _reg(row["base"]), _reg(row["index"])
        require(base & 7 != 5 and index & 7 != 4, "displacement-free, scale-one base+index LEA required")
        return _rex(wide, dst, index, base) + b"\x8d" + _modrm(0, dst, 4) + bytes([((index & 7) << 3) | (base & 7)])
    if kind == "imm":
        require(set(row) == {"op", "dst", "value"}, "immediate requires explicit destination and unsigned literal")
        value, dst = row["value"], _reg(row["dst"])
        bits = 64 if wide else 32
        require(type(value) is int and 0 <= value < 1 << bits, "immediate is outside declared unsigned width")
        return _rex(wide, base=dst) + bytes([0xb8 | (dst & 7)]) + value.to_bytes(bits // 8, "little")
    require(kind in _BINARY and set(row) == {"op", "dst", "src"}, "only closed register arithmetic/transfer is admitted")
    dst, src = _reg(row["dst"]), _reg(row["src"])
    if kind == "mul":
        return _rex(wide, reg=dst, base=src) + b"\x0f\xaf" + _modrm(3, dst, src)
    return _rex(wide, reg=src, base=dst) + bytes([_BINARY[kind]]) + _modrm(3, src, dst)


def _plan(checked, functions, supplied):
    try:
        plan, _ = _decode(supplied)
    except HIAProgramRejected as exc:
        raise X64LeafPlanRejected("bounded plain JSON plan required") from exc
    require(type(plan) is dict and set(plan) == {"schema", "profile", "core_sha256", "functions"}
            and plan["schema"] == PLAN_SCHEMA and plan["profile"] == PROFILE
            and plan["core_sha256"] == checked.sha256, "exact explicit leaf plan schema, profile and Core identity required")
    table = plan["functions"]
    require(type(table) is dict and set(table) == {f["name"] for f in functions},
            "every public export requires its own exact machine instruction list")
    for name, rows in table.items():
        require(type(rows) is list and 1 <= len(rows) <= MAX_INSTRUCTIONS
                and rows[-1] == {"op": "ret"}, "one bounded final RET per function required")
        require(all(type(row) is dict and row.get("op") != "ret" for row in rows[:-1]),
                "no early return, branch or hidden machine instruction is permitted")
    return plan


@dataclass(frozen=True)
class X64LeafModuleMachine:
    object_bytes: bytes
    text_bytes: bytes
    plan_bytes: bytes
    core_sha256: str
    input_sha256: str
    producer_sha256: str
    exports: tuple[str, ...]


def emit_unverified_x64_leaf_module(program, *, machine_plan, timeout_ms=15000):
    """Encode an explicit instruction plan; never publish or grant authority."""
    _scope()
    budget = Budget(timeout_ms)
    before = _producer_identity(budget)
    checked = verify_program(program)
    admitted, functions = _core(checked.canonical_bytes, budget)
    require(admitted.sha256 == checked.sha256, "reverified canonical Core changed")
    plan = _plan(checked, functions, machine_plan)
    text, symbols = bytearray(), []
    for f in functions:
        budget.check()
        name = f["name"]
        start = len(text)
        body = b"".join(_encode(instruction) for instruction in plan["functions"][name])
        require(0 < len(body) <= MAX_ENTRY_BYTES, "leaf instruction bytes exceed bounded extent")
        text.extend(body)
        symbols.append({"name": name, "offset": start, "size": len(body), "global": True})
    exact_text = bytes(text)
    object_bytes = write_elf_object(exact_text, symbols, [], text_alignment=16)
    bound_text, binding = bind_x64_leaf_module_object(object_bytes, tuple(f["name"] for f in functions))
    require(bound_text == exact_text and all(binding["exports"][row["name"]]["offset"] == row["offset"]
                 and binding["exports"][row["name"]]["size"] == row["size"] for row in symbols),
            "independent complete object layout differs from emitted text")
    require(_producer_identity(budget) == before, "producer identity changed during emission")
    return X64LeafModuleMachine(object_bytes, exact_text,
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode(), checked.sha256, checked.input_sha256,
        before["sha256"], tuple(f["name"] for f in functions))


def build_verified_x64_leaf_module_object(program, output, *, machine_plan, timeout_ms=15000, timeout_seconds=60):
    """Create-only object publication after independent all-entry actual-byte proof."""
    require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
            and 0 < timeout_seconds <= 60 and type(timeout_ms) is int and 100 <= timeout_ms <= 60000,
            "build and proof require explicit finite deadlines")
    deadline = time.monotonic() + timeout_seconds
    def remaining():
        n = min(timeout_ms, int((deadline - time.monotonic()) * 1000))
        require(n >= 100, "original deadline exhausted")
        return n
    _scope()
    destination = Path(output).absolute()
    require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir()
            and destination.parent.resolve() == destination.parent, "output must be a new ordinary path with confined existing parent")
    before = _producer_identity(Budget(remaining()))
    checked = verify_program(program)
    image = emit_unverified_x64_leaf_module(checked, machine_plan=machine_plan, timeout_ms=remaining())
    require(before["sha256"] == image.producer_sha256, "producer identity changed before proof")
    report = validate_x64_leaf_module_object(checked.canonical_bytes, image.object_bytes, timeout_ms=remaining())
    if report.get("ok") is not True or report.get("status") != "smt_validated_not_executed":
        raise X64LeafPlanRejected("independent actual whole-object validation did not prove every entry", validation=report)
    require(report["profile"] == VALIDATION_PROFILE and report["core_sha256"] == image.core_sha256
            and report["object_binding"]["object_sha256"] == sha256(image.object_bytes).hexdigest()
            and report["object_binding"]["text_sha256"] == sha256(image.text_bytes).hexdigest()
            and set(report["entries"]) == set(image.exports), "proof result does not bind the exact emitted object")
    require(report.get("claims") == {
                "complete_text_partition": True, "all_public_entry_full_rax_modeled_refinement": True,
                "modeled_integer_callee_state_and_pre_ret_sp_preserved": True,
                "one_final_ret_no_other_control_or_explicit_data_memory_access": True}
            and report.get("scope") == {"supplied_object_only": True, "producer_used": False,
                "re_emission_used": False, "native_execution_observed": False, "execution_authorized": False,
                "linked_image_checked": False, "loaded_image_checked": False, "whole_abi_proved": False,
                "whole_isa_proved": False}
            and report["checker_before"] == report["checker_after"]
            and report["solver_before"] == report["solver_after"], "proof authority or captured identity differs")
    obligations = (("caller_stack_precondition_is_satisfiable", "sat"),
                   ("integer_callee_state_and_sp_before_ret_preserved", "unsat"),
                   ("full_rax_equals_zero_extended_core_result", "unsat"))
    for name, entry in report["entries"].items():
        require(entry["range"] == report["object_binding"]["exports"][name]
                and entry["one_terminal_ret"] is True and entry["no_explicit_stack_or_data_memory_access"] is True
                and len(entry["obligations"]) == len(obligations), "incomplete individual leaf proof")
        for obligation, (expected_name, expected_result) in zip(entry["obligations"], obligations):
            require(obligation["name"] == expected_name
                    and obligation["expected"] == obligation["result"] == expected_result
                    and sha256(obligation["smt2"].encode()).hexdigest() == obligation["smt2_sha256"],
                    "individual proof query or outcome differs")
    require(_producer_identity(Budget(remaining())) == before
            and checker_identity(Budget(remaining())) == report["checker_after"],
            "producer/checker identity changed before publication")
    with tempfile.TemporaryDirectory(prefix=".hia-x64-leaf-module-", dir=destination.parent) as directory:
        staged = Path(directory) / "module.o"
        with staged.open("xb") as stream:
            stream.write(image.object_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        published = False
        try:
            custody = publish_verified(staged, destination, image.object_bytes)
            published = True
            require(_producer_identity(Budget(remaining())) == before
                    and checker_identity(Budget(remaining())) == report["checker_after"],
                    "producer/checker identity changed during publication")
            verify_published(staged, destination, image.object_bytes)
            require(time.monotonic() < deadline, "publication exceeded original deadline")
        except BaseException:
            if published:
                withdraw_own_link(staged, destination)
            raise
    return {"schema": "hepta.hia.x86_64-scalar-leaf-module-object-build.v1", "profile": PROFILE,
            "plan_schema": PLAN_SCHEMA, "target": TARGET, "ok": True, "status": "verified_object_published_not_executed",
            "core_sha256": image.core_sha256, "input_sha256": image.input_sha256,
            "machine_plan_sha256": sha256(image.plan_bytes).hexdigest(), "producer_sha256": image.producer_sha256,
            "artifact_sha256": sha256(image.object_bytes).hexdigest(), "artifact_bytes": len(image.object_bytes),
            "text_sha256": sha256(image.text_bytes).hexdigest(), "text_bytes": len(image.text_bytes),
            "exports": list(image.exports), "output": str(destination), "publication_receipt": custody,
            "supplied_object_validation": report, "external_assembler_used": False, "external_linker_used": False,
            "llvm_codegen_used": False, "native_execution_observed": False, "execution_authorized": False,
            "mcp_producer_available": False, "old_plan_schemas_changed": False}
