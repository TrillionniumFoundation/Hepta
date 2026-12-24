"""Independent narrow arm64 constant-division supplied-object refinement."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import struct

from .hia_arm64_object_validation import Budget, capture_regular, _solver_identity, _selection
from .hia_arm64_scalar_module_validation import _identity as core_checker_identity, bind_arm64_scalar_module_object
from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
from .hia_program import verify_program

PROFILE = "hepta.hia.program.arm64-constant-divide-leaf-explicit.v1"
TARGETS = frozenset(("arm64-apple-macos13", "aarch64-linux-android"))
MASK = (1 << 64) - 1
MAX_CORE = 131072
_RESERVED = frozenset(("main", "start", "_start", "_init", "_fini", "__gmon_start__", "__cxa_finalize", "__dso_handle"))

class Arm64ConstantDivisionRejected(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Arm64ConstantDivisionRejected("E_HIA_ARM64_CONSTANT_DIVIDE: " + reason)


def selection():
    _selection()
    require(selected_hosted_scalar_producer() is None, "separate profile refuses selected hosted owner")


def core_contract(source, budget):
    selection()
    require(type(source) is bytes and 0 < len(source) <= MAX_CORE, "bounded immutable canonical Core required")
    checked = verify_program(source)
    require(checked.canonical_bytes == source and checked.structured_bytes is None, "exact primitive canonical Core required")
    doc = checked.as_dict()
    require(doc["schema"] == "hepta.hia.program.v8" and len(doc["functions"]) == 1, "one primitive v8 function required")
    fn = doc["functions"][0]
    name = fn["name"]
    require(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", name) is not None and name not in _RESERVED
            and not name.startswith("__") and checked.scalar_entrypoints == frozenset((name,))
            and len(fn["params"]) == 1 and fn["params"][0]["type"] == "u64"
            and fn["returns"] == ["u64"] and fn["effects"] == ["trap"]
            and len(fn["blocks"]) == 1, "exact unsigned quotient public ABI and declared trap required")
    block = fn["blocks"][0]
    require(block["id"] == fn["entry"] and block["params"] == fn["params"]
            and len(block["ops"]) == 2 and block["term"]["op"] == "ret", "one exact checked-division block required")
    const, div = block["ops"]
    require(const["op"] == "const" and const["args"] == [] and set(const["attrs"]) == {"value"}
            and len(const["out"]) == 1 and const["out"][0]["type"] == "u64", "one unsigned literal divisor required")
    divisor = const["attrs"]["value"]
    require(type(divisor) is int and 2 <= divisor <= MASK, "checked divisor must be a nonzero u64 at least two")
    require(div["op"] == "int.div.checked" and div["attrs"] == {}
            and div["args"] == [fn["params"][0]["name"], const["out"][0]["name"]]
            and len(div["out"]) == 1 and div["out"][0]["type"] == "u64"
            and block["term"]["values"] == [div["out"][0]["name"]], "full checked quotient must be sole return")
    budget.check()
    return checked, name, divisor


def decode_text(text):
    """Decode every instruction, all register fields and immediate lanes; no emitter/plan input."""
    require(type(text) is bytes and 16 <= len(text) <= 28 and len(text) % 4 == 0,
            "closed 4..7 instruction leaf extent required")
    words = struct.unpack("<" + "I" * (len(text)//4), text)
    # Move-wide instructions write X9 only. First MOVZ zeroes all other lanes;
    # each subsequent MOVK updates exactly one higher lane.
    magic, previous, operations = 0, -1, []
    for index, insn in enumerate(words[:-3]):
        fixed = insn & ~((3 << 21) | (0xffff << 5))
        require(fixed == (0xd2800009 if index == 0 else 0xf2800009), "only MOVZ then MOVK X9 permitted")
        lane, imm = (insn >> 21) & 3, (insn >> 5) & 0xffff
        require(lane > previous and imm != 0, "nonzero strictly ascending 16-bit immediate lanes required")
        previous = lane
        magic |= imm << (16 * lane)
        operations.append({"op": "movz" if index == 0 else "movk", "destination": 9, "lane": lane, "imm16": imm})
    require(words[-3] == 0x9bc97c00, "only exact UMULH X0,X0,X9 permitted")
    # UBFM X0,X0,#immr,#63 is the 64-bit LSR alias, including shift 0.
    shift = (words[-2] >> 16) & 63
    require((words[-2] & ~(63 << 16)) == 0xd340fc00, "only exact LSR X0,X0,#shift permitted")
    require(words[-1] == 0xd65f03c0, "terminal RET X30 required")
    operations.extend(({"op": "umulh", "destination": 0, "inputs": [0, 9]},
                       {"op": "lsr", "destination": 0, "input": 0, "shift": shift},
                       {"op": "ret", "input": 30}))
    return magic, shift, operations


def identity(budget):
    selection()
    source = Path(__file__).absolute()
    require(not source.is_symlink(), "ordinary checker source required")
    return {"original_core_and_arm64_object_checker": core_checker_identity(budget),
            "new_decoder": capture_regular(source, 8*1024*1024, budget)}


def validate_arm64_constant_division_object(source, object_bytes, *, target, timeout_ms=15000):
    """Complete exact supplied object plus original Core, never re-emit or use plan."""
    import z3 as z
    budget=Budget(timeout_ms)
    require(type(target) is str and target in TARGETS, "explicit reviewed ARM64 target required")
    before=identity(budget); solver_before=_solver_identity(z,budget)
    checked,name,divisor=core_contract(source,budget)
    code,binding=bind_arm64_scalar_module_object(object_bytes,(name,),target)
    require(binding["exports"][name]["offset"] == 0 and binding["exports"][name]["size"] == len(code),
            "entire text must be one closed export")
    magic,shift,operations=decode_text(code)
    # Literal construction and UMULH/LSR decode above fixes exact integer semantics.
    # UMULH selects product bits 127:64, LSR divides that unsigned high word by 2**shift.
    ctx=z.Context(); n=z.Int("incoming_x0",ctx=ctx)
    product=n*magic; hi=product/(1 << 64); result=hi/(1 << shift)
    assumptions=(n >= 0,n <= MASK)
    checks=(("caller_parameter_domain_satisfiable", z.BoolVal(True,ctx=ctx), "sat"),
            ("umulh_product_and_full_x0_unsigned_extent", z.Not(z.And(product>=0,product<(1<<128),hi>=0,hi<=MASK,result>=0,result<=MASK)),"unsat"),
            ("full_x0_equals_original_checked_quotient", result != n/divisor,"unsat"))
    obligations=[]
    for label,claim,expected in checks:
        solver=z.SolverFor("QF_LIA",ctx=ctx); solver.set(timeout=budget.remaining_ms()); solver.add(*assumptions,claim)
        query=solver.to_smt2(); outcome=str(solver.check()); budget.check()
        row={"name":label,"expected":expected,"result":outcome,"smt2_sha256":sha256(query.encode()).hexdigest()}
        if outcome=="sat" and expected=="unsat":row["counterexample"]=str(solver.model().eval(n,model_completion=True))
        if outcome=="unknown":row["reason"]=solver.reason_unknown()
        obligations.append(row)
    # Structural noninterference: the closed decoded MOVZ/MOVK/UMULH/UBFM/RET
    # syntax determines all writes without an artificial tautological SMT query.
    writes=sorted({op["destination"] for op in operations if "destination" in op})
    require(writes == [0,9] and operations[-1] == {"op":"ret","input":30}, "closed integer state effects required")
    abi={"method":"complete-decoded-instruction-effect-check","gpr_writes":writes,
         "gpr_preserved":[i for i in range(31) if i not in writes],"sp_preserved":True,
         "lr_preserved_and_terminal_return":True,"nzcv_preserved":True,"fp_simd_untouched":True,
         "memory_accesses":0,"control_transfer_count":1}
    require(identity(budget)==before and _solver_identity(z,budget)==solver_before,"checker/solver identity changed")
    budget.check(); ok=all(o["result"]==o["expected"] for o in obligations)
    return {"schema":"hepta.hia.arm64-constant-divide-object-proof.v1","profile":PROFILE,"target":target,"ok":ok,
            "status":"verified_object_not_executed" if ok else "refuted_or_unknown","core_sha256":checked.sha256,
            "artifact_sha256":sha256(object_bytes).hexdigest(),"divisor":divisor,"decoded_magic":magic,"decoded_shift":shift,
            "object_binding":binding,"decoded_operations":operations,"obligations":obligations,"abi":abi,
            "checker":before,"solver":solver_before,"scope":{"supplied_object_only":True,"producer_used":False,"plan_used":False,
            "caller_precondition":"valid aligned original LR; entire decoded text unchanged and executable; normal unsigned LP64 scalar ABI",
            "whole_abi_proved":False,"whole_isa_proved":False,"execution_authorized":False,"native_execution_observed":False,
            "production_activated":False,"final_image_checked":False,"loaded_image_checked":False}}
