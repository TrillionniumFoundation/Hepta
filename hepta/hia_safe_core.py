"""All-input translation validation for a small, explicit direct-native profile.

The checker independently interprets admitted Core and *final linked machine
bytes*.  It asks Z3 whether any scalar inputs, caller bytes or ABI state can
change the return/abort outcome, caller memory, memory bounds or saved state.
Only UNSAT for every violation obligation passes. The independent decoder,
ELF parser, Core model, Z3 and libc/loader contract are a stated trust base;
this is not a Lean-kernel proof of a complete ISA or the whole HIA language.
"""
from __future__ import annotations

from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import tempfile
import time

from .hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from .hia_program import verify_program
from .hia_safe_core_elf import bind_final_artifact
from .hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from .hia_safe_core_selfhost_leaf_elf import (SELFHOST_SCALAR_LAYOUT as SELFHOST_LEAF_LAYOUT,
                                            bind_selfhost_scalar_artifact as bind_selfhost_leaf_artifact)
from .hia_safe_core_x64 import Executor


SCHEMA = "hepta.hia.safe-core-machine-validation.v1"
PROFILE = "hia.safe-core.unsigned-acyclic-single-borrow.x86_64.v1"
ARTIFACT_PROFILE = "hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v1"
PROFILE_V2 = "hia.safe-core.unsigned-acyclic-single-borrow.x86_64.v2"
ARTIFACT_PROFILE_V2 = "hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v2"
LEAF_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.supplied-elf.x86_64.v1"
LEAF_IMMEDIATE_POLICY = "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1"
LEAF_IMMEDIATE_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1"
SELFHOST_LEAF_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-selfhost-scalar.supplied-elf.x86_64.v1"
SELFHOST_SCALAR_ARTIFACT_PROFILE = "hia.safe-core.unsigned-acyclic-selfhost-scalar.no-import-elf.x86_64.v1"
SELFHOST_SCALAR_PROPERTY = "all-input unsigned scalar Core-to-final-image return refinement, unchanged caller bytes, bounded stack and SysV preservation"
ARTIFACT_PROPERTY = "all-input Core-to-final-image return/abort/caller-bytes refinement, memory bounds and SysV preservation"
ARTIFACT_OBLIGATIONS = (
    ("caller_contract_nonvacuous", "sat"),
    ("machine_memory_access_bounds", "unsat"),
    ("sysv_stack_alignment_and_preservation", "unsat"),
    ("all_inputs_reach_a_terminal_model_outcome", "unsat"),
    ("core_to_final_image_return_abort_and_caller_bytes", "unsat"),
)
PINNED_Z3_VERSION = "4.15.4"
WIDTHS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64, "bool": 1}
WIDTHS_V2 = {"u8": 8, "u16": 16, "u32": 32, "u64": 64, "usize": 64, "bool": 1}
LOANS = {"readbuf", "mutbuf"}
OPERATIONS = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "int.add.checked", "int.sub.checked",
                        "bit.and", "bit.or", "bit.xor", "bit.not", "bool.and", "bool.or", "bool.not",
                        "int.cast", "select", "buffer.len", "buffer.load", "buffer.store",
                        *["compare." + c for c in ("eq", "ne", "lt", "le", "gt", "ge")]})
LIMITS = {
    "functions": 1, "blocks": 16, "operations": 64, "abi_argument_words": 6,
    "borrowed_ranges": 1, "foreign_extent": 1 << 20, "machine_text_bytes": 65536,
    "stack_bytes": 16384, "machine_steps_across_paths": 65536, "machine_paths": 4096,
    "core_paths": 1024,
}
CLAIMS = {
    "all_input_refinement_in_independent_model": True,
    "exact_final_image_and_relocations_bound": True,
    "core_abort_and_foreign_memory_effects_preserved": True,
    "foreign_memory_access_bounds_checked": True,
    "sysv_saved_registers_and_stack_checked": True,
    "acyclic_model_termination_checked": True,
    "machine_checked_isa_refinement_proved": False,
    "python_checker_soundness_proved": False,
    "foreign_pointer_provenance_or_liveness_proved": False,
    "whole_language_soundness_proved": False,
    "timing_or_side_channels_proved": False,
    "serialized_receipt_authorizes_execution": False,
}
ASSUMPTIONS = [
    "The caller obeys SysV AMD64, provides a live nonwrapping stack with 16 KiB available below RSP, and uses a conforming return address.",
    "For ABI-admitted nonempty borrowed ranges the caller supplies a live initialized allocation disjoint from the active stack; mutable ranges are exclusive for the synchronous call.",
    "The loader maps the inspected file bytes with the checked permissions and resolves the immediately bound abort slot to a nonreturning libc abort; hostile interposition is outside the contract.",
    "The independent Python Core/x86/ELF models, canonical Core verifier and the identified Z3 implementation are trusted; their refinement to the complete hardware ISA is not kernel-proved.",
    "Native traps are observed as nonreturning abort, with preceding caller-memory effects retained; distinct HIA trap codes are not promised by the existing native ABI.",
    "No concurrency, signals, hardware faults, stack exhaustion, timing, side-channel or arbitrary native-caller safety claim is made.",
]

UNPROVED_OBLIGATIONS = [
    {"property": "complete_x86_hardware_refinement", "status": "unproved",
     "reason": "The independent instruction semantics and ELF/loader model are trusted Python implementations."},
    {"property": "whole_HIA_language_refinement", "status": "unproved",
     "reason": "Only the declared finite Safe Core profile is admitted."},
    {"property": "foreign_pointer_provenance_and_liveness", "status": "assumed",
     "reason": "The synchronous caller supplies the live private allocation and stack."},
    {"property": "concurrency_signals_faults_and_side_channels", "status": "unproved",
     "reason": "These observations lie outside the sequential return/abort/byte model."},
    {"property": "execution_authorization", "status": "not_granted",
     "reason": "A mathematical validation receipt does not authorize loading, execution or adoption."},
]
CHECKER_SOURCE_FILES = (
    "hia_safe_core.py", "hia_safe_core_x64.py", "hia_safe_core_elf.py",
    "hia_safe_core_leaf_elf.py", "hia_safe_core_selfhost_leaf_elf.py",
    "elf_shared_abi.py", *CORE_ADMISSION_SOURCE_FILES,
)

SELFHOST_SCALAR_OPERATIONS = OPERATIONS - {
    "int.add.checked", "int.sub.checked", "buffer.len", "buffer.load", "buffer.store",
}
SELFHOST_SCALAR_ASSUMPTIONS = [
    "The caller obeys SysV AMD64, provides a live nonwrapping stack with 16 KiB available below RSP, and uses a conforming return address.",
    "The entry receives at most six unsigned or boolean scalar words in the SysV integer registers; bits above each declared scalar width remain arbitrary and are not assumed zero.",
    "The loader maps the inspected no-import ELF bytes with the checked permissions and resolves the checked export to its bound entry; no imported function or libc abort semantics is used.",
    "The independent Python Core/x86/ELF models, canonical Core verifier and the identified Z3 implementation are trusted; their refinement to the complete hardware ISA is not kernel-proved.",
    "No concurrency, signals, hardware faults, stack exhaustion, timing, side-channel or arbitrary native-caller safety claim is made.",
]
SELFHOST_SCALAR_CLAIMS = {
    "all_input_refinement_in_independent_model": True,
    "exact_final_image_and_loader_metadata_bound": True,
    "no_imports_or_dynamic_relocations": True,
    "caller_memory_unchanged": True,
    "sysv_saved_registers_and_stack_checked": True,
    "acyclic_model_termination_checked": True,
    "machine_checked_isa_refinement_proved": False,
    "python_checker_soundness_proved": False,
    "whole_language_soundness_proved": False,
    "timing_or_side_channels_proved": False,
    "serialized_receipt_authorizes_execution": False,
    "service_evaluation_or_slot_lifecycle_qualified": False,
}
SELFHOST_SCALAR_LIMITS = dict(LIMITS, borrowed_ranges=0, foreign_extent=0,
                            primitive_schema="hepta.hia.program.v8", effects=0)
SELFHOST_SCALAR_UNPROVED_OBLIGATIONS = [row for row in UNPROVED_OBLIGATIONS
    if row["property"] != "foreign_pointer_provenance_and_liveness"] + [
        {"property": "caller_stack_provenance_and_liveness", "status": "assumed",
         "reason": "The SysV caller supplies the live private nonwrapping stack."}]


def _checker_source_identity():
    """Identify the consumer models separately from producer provenance."""
    return {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in CHECKER_SOURCE_FILES}


def _selfhost_scalar_checker_source_identity():
    identity = _checker_source_identity()
    name = "hia_safe_core_selfhost_elf.py"
    identity[name] = sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
    return identity


class SafeCoreRejected(ValueError):
    def __init__(self, message, *, counterexample=None, validation=None):
        super().__init__("E_HIA_SAFE_CORE: " + message)
        self.counterexample = counterexample
        self.validation = validation


def require(condition, message):
    if not condition:
        raise SafeCoreRejected(message)


def _source_identity():
    names = (*CHECKER_SOURCE_FILES, "hia_program_native.py", "hia_machine_x64.py",
             "hia_machine_elf.py", "hia_native_byte_abi.py")
    return {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in names}


def _solver_identity(z):
    require(z.get_version_string() == PINNED_Z3_VERSION, "the pinned Z3 version is required")
    function = z.z3core.Z3_get_version.__defaults__[0].f
    libraries = [item for item in function._objects.values() if hasattr(item, "_name")]
    require(len(libraries) == 1, "ambiguous loaded solver library")
    library = Path(libraries[0]._name).resolve(strict=True)
    require(library.stat().st_size <= 128 * 1024 * 1024, "solver library size is outside the identity budget")
    digest = sha256()
    for path in sorted(Path(z.__file__).parent.glob("*.py")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return {"name": "Z3", "version": z.get_version_string(), "binding_sha256": digest.hexdigest(),
            "library_sha256": sha256(library.read_bytes()).hexdigest()}


def _profile_configuration(profile_version):
    require(type(profile_version) is int and profile_version in (1, 2),
            "Safe Core profile_version must be exactly 1 or 2")
    return ((PROFILE, ARTIFACT_PROFILE, WIDTHS) if profile_version == 1
            else (PROFILE_V2, ARTIFACT_PROFILE_V2, WIDTHS_V2))


def _profile(checked, image=None, *, foreign_buffer_exports=(), profile_version=1):
    _, _, widths = _profile_configuration(profile_version)
    require(checked.structured_bytes is None, "an explicit primitive Core is required")
    document = checked.as_dict()
    require(document["schema"] in {"hepta.hia.program.v" + str(i) for i in range(1, 9)} and
            len(document["functions"]) == 1, "Safe Core admits exactly one primitive function")
    fn = document["functions"][0]
    if image is not None:
        require(image.machine_plan_sha256 is None, "agent machine plans need a separate Safe Core profile")
        require(image.exports == (fn["name"],), "the machine export must exactly match the single Core function")
        foreign_buffer_exports = image.foreign_buffer_exports
    require(len(fn["returns"]) == 1 and fn["returns"][0] in widths,
            "exactly one scalar entry/return is required")
    require(set(fn["effects"]) <= {"read", "write", "trap"}, "unreviewed resource effects")
    loan_count = sum(p["type"] in LOANS for p in fn["params"])
    require(loan_count <= 1 and sum(2 if p["type"] in LOANS else 1 for p in fn["params"]) <= 6,
            "one borrowed range and at most six ABI argument words are admitted")
    if loan_count:
        require(type(foreign_buffer_exports) is tuple and len(foreign_buffer_exports) == 1 and
                type(foreign_buffer_exports[0]) is tuple and len(foreign_buffer_exports[0]) == 2 and
                foreign_buffer_exports[0][0] == fn["name"] and type(foreign_buffer_exports[0][1]) is int and
                1 <= foreign_buffer_exports[0][1] <= LIMITS["foreign_extent"] and fn["returns"] == ["u32"],
                "borrowed range requires an exact extent and the u32 packed-result ABI")
    else:
        require(foreign_buffer_exports == (), "scalar entry cannot carry a foreign range manifest")
    blocks = {block["id"]: block for block in fn["blocks"]}
    require(len(blocks) <= 16 and sum(len(b["ops"]) for b in blocks.values()) <= 64,
            "Safe Core block/operation budget exceeded")
    types = [p["type"] for p in fn["params"]] + fn["returns"]
    for block in blocks.values():
        types.extend(p["type"] for p in block["params"])
        for op in block["ops"]:
            require(op["op"] in OPERATIONS, "operation lies outside Safe Core: " + op["op"])
            require(op["op"] != "int.cast" or op["attrs"]["mode"] == "wrap" or profile_version == 2,
                    "checked casts are outside Safe Core v1")
            types.extend(p["type"] for p in op["out"])
    require(all(t in widths or t in LOANS for t in types), "type lies outside Safe Core")
    visiting, done = set(), set()

    def visit(name):
        require(name not in visiting, "loops or recursion lie outside Safe Core")
        if name in done:
            return
        visiting.add(name)
        term = blocks[name]["term"]
        require(term["op"] in {"ret", "trap", "jump", "branch"}, "unreviewed terminator")
        edges = [term] if term["op"] == "jump" else [term["then"], term["else"]] if term["op"] == "branch" else []
        for edge in edges:
            visit(edge["target"])
        visiting.remove(name)
        done.add(name)
    for name in blocks:
        visit(name)
    return fn, blocks


def _selfhost_scalar_profile(checked):
    """One shared admission rule for the proof and its explicit consumers."""
    fn, blocks = _profile(checked, profile_version=2)
    require(checked.as_dict()["schema"] == "hepta.hia.program.v8" and fn["effects"] == [] and
            len(fn["params"]) <= 6 and all(p["type"] in WIDTHS_V2 for p in fn["params"]),
            "selfhost scalar proof requires effect-free primitive v8 and at most six unsigned/bool words")
    for block in blocks.values():
        require(all(p["type"] in WIDTHS_V2 for p in block["params"]),
                "selfhost scalar block parameters must be unsigned or boolean")
        require(block["term"]["op"] in {"ret", "jump", "branch"},
                "selfhost scalar proof does not admit a trap terminator")
        for operation in block["ops"]:
            require(all(p["type"] in WIDTHS_V2 for p in operation["out"]),
                    "selfhost scalar operation results must be unsigned or boolean")
            require(operation["op"] in SELFHOST_SCALAR_OPERATIONS and
                    (operation["op"] != "int.cast" or operation["attrs"]["mode"] == "wrap"),
                    "selfhost scalar proof does not admit effects or checked arithmetic/casts")
    return fn, blocks


def _leaf_core_profile(fn, blocks):
    """Independent admission; the leaf producer/plan module is not imported."""
    require(len(fn["params"]) == 1 and fn["params"][0]["type"] == "u8" and
            fn["returns"] == ["u8"] and fn["effects"] == [] and len(blocks) == 1,
            "leaf proof requires one pure u8 parameter/result and one block")
    block = blocks[fn["entry"]]
    require(block["params"] == fn["params"] and block["term"]["op"] == "ret" and
            len(block["term"]["values"]) == 1,
            "leaf proof requires a straight-line scalar return")
    operations = {"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                  "bit.and", "bit.or", "bit.xor", "bit.not"}
    require(all(op["op"] in operations and len(op["out"]) == 1 and
                op["out"][0]["type"] == "u8" for op in block["ops"]),
            "operation or type lies outside the pure u8 leaf proof")



def _leaf_machine_profile(machine, binding, *, scalar_instruction_profile=None):
    """Check every instruction, including unused work; no calls/stack/memory."""
    rows = list(machine.code.items())
    require(len(rows) >= 3 and rows[-1][1].op == "ret" and
            rows[-2][1].op == "immediate_alu" and rows[-2][1].args == ("and", 0, 255),
            "leaf machine must normalize full RAX once immediately before RET")
    destinations, sources = {0, 1, 2, 8, 9}, {0, 1, 2, 7, 8, 9}
    for pc, instruction in rows[:-2]:
        op, args = instruction.op, instruction.args
        if op == "immediate_alu":
            require(scalar_instruction_profile == LEAF_IMMEDIATE_POLICY,
                    "body immediate ALU requires its explicit scalar instruction policy")
            require(type(args) is tuple and len(args) == 3 and type(args[0]) is str and
                    args[0] in {"add", "sub", "and", "or", "xor"} and
                    type(args[1]) is int and args[1] in destinations and
                    type(args[2]) is int and 0 <= args[2] <= 255,
                    "leaf body immediate has an unreviewed action, destination or literal")
            continue
        require(op in {"mov", "imm", "add", "sub", "imul", "and", "or", "xor", "not"},
                "leaf machine contains an unreviewed call, memory, stack or control operation")
        require(args[0] in destinations, "leaf machine writes outside its caller-clobbered registers")
        if op == "imm":
            require(binding["text"][pc] in (0x48, 0x49), "leaf immediate moves must use the 64-bit form")
        elif op != "not":
            require(args[1] in sources, "leaf machine reads outside its explicit scalar registers")



class _Theory:
    def __init__(self, z, timeout_ms, *, widths=WIDTHS):
        self.z, self.ctx = z, z.Context()
        self.widths = dict(widths)
        self.started = time.monotonic()
        self.deadline = self.started + timeout_ms / 1000
        self.memory = z.Array("initial_caller_bytes", z.BitVecSort(64, self.ctx), z.BitVecSort(8, self.ctx))
        self.inputs, self.words, self.loan = {}, [], None

    def check_time(self):
        require(time.monotonic() < self.deadline, "total validation deadline exhausted")

    def bv(self, value):
        return self.z.BitVecVal(value & ((1 << 64) - 1), 64, ctx=self.ctx)

    def normalized(self, value, typ):
        return self.z.simplify(value & self.bv((1 << self.widths[typ]) - 1))

    def arguments(self, fn):
        for param in fn["params"]:
            name, typ = param["name"], param["type"]
            first = self.z.BitVec("abi_word_" + str(len(self.words)), 64, ctx=self.ctx)
            self.words.append(first)
            if typ in LOANS:
                length = self.z.BitVec("abi_word_" + str(len(self.words)), 64, ctx=self.ctx)
                self.words.append(length)
                self.loan = (first, length, typ)
                self.inputs[name] = self.loan
            else:
                self.inputs[name] = self.normalized(first, typ)

    def reference(self, fn, blocks, extent):
        z = self.z
        outcomes, path = [], z.BoolVal(True, ctx=self.ctx)

        def outcome(kind, path, memory, value=None):
            outcomes.append(dict(kind=kind, path=z.simplify(path), memory=memory,
                                 value=self.bv(0) if value is None else value))

        if self.loan is not None:
            pointer, length, typ = self.loan
            for code, bad in ((1, z.UGT(length, extent)), (2, z.And(length != 0, pointer == 0)),
                              (3, z.And(length != 0, z.ULT(pointer + length, pointer)))):
                outcome("return", z.And(path, bad), self.memory, self.bv(code << 32))
                path = z.simplify(z.And(path, z.Not(bad)))
        pending = [(fn["entry"], dict(self.inputs), self.memory, path)]
        paths = 0
        while pending:
            ident, env, memory, path = pending.pop()
            self.check_time()
            paths += 1
            require(paths <= 1024, "Core path budget exceeded")
            block = blocks[ident]
            types = {p["name"]: p["type"] for p in block["params"]}
            for operation in block["ops"]:
                self.check_time()
                name, attrs = operation["op"], operation["attrs"]
                args = [env[p] for p in operation["args"]]
                out = operation["out"]
                typ = out[0]["type"] if out else None
                value, trap = None, None
                if name == "const":
                    value = self.bv(int(attrs["value"]))
                elif name.startswith("int.add.") or name.startswith("int.sub."):
                    a, b = args
                    value = self.normalized(a + b if name.startswith("int.add.") else a - b, typ)
                    if name.endswith("checked"):
                        trap = z.ULT(value, a) if name.startswith("int.add.") else z.ULT(a, b)
                elif name == "int.mul.wrap":
                    value = self.normalized(args[0] * args[1], typ)
                elif name in ("bit.and", "bool.and", "bit.or", "bool.or", "bit.xor"):
                    a, b = args
                    value = a & b if name.endswith("and") else a | b if name.endswith("or") and name != "bit.xor" else a ^ b
                elif name in ("bit.not", "bool.not"):
                    value = self.normalized(~args[0], typ)
                elif name == "int.cast":
                    value = self.normalized(args[0], typ)
                    if attrs["mode"] == "checked":
                        # Normalized unsigned inputs must fit the target before
                        # narrowing. Equal-width and widening casts never fail.
                        trap = z.UGT(args[0], self.bv((1 << self.widths[typ]) - 1))
                elif name.startswith("compare."):
                    a, b = args
                    relation = {"eq": lambda: a == b, "ne": lambda: a != b, "lt": lambda: z.ULT(a, b),
                                "le": lambda: z.ULE(a, b), "gt": lambda: z.UGT(a, b), "ge": lambda: z.UGE(a, b)}[name.split(".")[1]]()
                    value = z.If(relation, self.bv(1), self.bv(0))
                elif name == "select":
                    value = z.If(args[0] != 0, args[1], args[2])
                elif name == "buffer.len":
                    value = args[0][1]
                elif name in ("buffer.load", "buffer.store"):
                    pointer, length, permission = args[0]
                    index = args[1]
                    trap = z.UGE(index, length)
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                    trap = None
                    if name == "buffer.load":
                        value = z.ZeroExt(56, z.Select(memory, pointer + index))
                    else:
                        require(permission == "mutbuf", "reference cannot write a read-only loan")
                        memory = z.Store(memory, pointer + index, z.Extract(7, 0, args[2]))
                else:
                    raise SafeCoreRejected("missing independent Core semantics")
                if trap is not None:
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                if out:
                    require(len(out) == 1 and value is not None, "unsupported Core result shape")
                    env[out[0]["name"]], types[out[0]["name"]] = z.simplify(value), typ
            term = block["term"]
            if term["op"] == "ret":
                outcome("return", path, memory, env[term["values"][0]])
            elif term["op"] == "trap":
                outcome("abort", path, memory)
            else:
                edges = [(term, path)] if term["op"] == "jump" else [
                    (term["then"], z.And(path, env[term["cond"]] != 0)),
                    (term["else"], z.And(path, env[term["cond"]] == 0))]
                for edge, guard in edges:
                    values = [env[name] for name in edge["args"]]
                    incoming = {p["name"]: value for p, value in zip(blocks[edge["target"]]["params"], values)}
                    pending.append((edge["target"], incoming, memory, z.simplify(guard)))
        return outcomes

    def merge(self, outcomes):
        z = self.z
        require(outcomes, "model has no terminal outcome")
        result, memory = self.bv(0), self.memory
        for row in outcomes:
            result = z.If(row["path"], row["value"], result)
            memory = z.If(row["path"], row["memory"], memory)
        aborts = z.Or(*[row["path"] for row in outcomes if row["kind"] == "abort"], z.BoolVal(False, ctx=self.ctx))
        coverage = z.Or(*[row["path"] for row in outcomes])
        return coverage, aborts, result, memory


def validate_safe_core_image(document, image, final_bytes, *, timeout_ms=15000, query_directory=None,
                             profile_version=1):
    """Canonical build convenience wrapper; semantics are checked on supplied bytes."""
    from .hia_program_native import HIAProgramMachine, emit_program_machine
    checked = verify_program(document)
    require(isinstance(image, HIAProgramMachine), "a direct-native machine image is required")
    canonical_profile, _, _ = _profile_configuration(profile_version)
    _profile(checked, image, profile_version=profile_version)
    producer_identity = _source_identity()
    require(image == emit_program_machine(checked, foreign_buffer_exports=image.foreign_buffer_exports),
            "candidate image is not rederived from the exact Core")
    report = validate_safe_core_artifact(
        checked, image.object_bytes, final_bytes,
        foreign_buffer_exports=image.foreign_buffer_exports,
        timeout_ms=timeout_ms, query_directory=query_directory, profile_version=profile_version)
    require(producer_identity == _source_identity(), "producer source changed during validation")
    report["source_identity"] = producer_identity
    report["profile"] = canonical_profile
    report["backend_implementation_sha256"] = image.implementation_sha256
    report["producer_provenance"] = {"method": "canonical_reemission_identity",
                                     "semantic_proof": False}
    return report


def validate_safe_core_artifact(document, object_bytes, final_bytes, *,
                                foreign_buffer_exports=(), timeout_ms=15000, query_directory=None,
                                profile_version=1, artifact_layout=None, scalar_instruction_profile=None):
    """Independently check exact object/final ELF bytes, without importing an emitter.

    Object text, symbols, relocations and loader state are decoded from the supplied
    bytes.  The compiler is neither invoked nor assumed correct.  This accepts a
    noncanonical encoding only when the independent model proves all obligations;
    producer receipts and matching hashes never substitute for that computation.

    Explicit layouts select the straight-line leaf or the narrow u8 selfhost
    body/wrapper proof. The unsigned acyclic selfhost proof has a separate API.
    """
    return _validate_artifact(document, object_bytes, final_bytes,
        foreign_buffer_exports=foreign_buffer_exports, timeout_ms=timeout_ms,
        query_directory=query_directory, profile_version=profile_version, selfhost_scalar=False,
        overall_started=None, artifact_layout=artifact_layout,
        scalar_instruction_profile=scalar_instruction_profile)


def validate_selfhost_scalar_artifact(document, object_bytes, final_bytes, *,
                                      timeout_ms=15000, query_directory=None):
    """Prove only the explicit effect-free v8 scalar/no-import ELF profile.

    This accepts supplied bytes, invokes no compiler, and does not authorize
    loading, service evaluation, adoption or rollback. The existing direct
    abort/PLT profile is neither selected nor widened by this entry point.
    """
    started = time.monotonic()
    return _validate_artifact(document, object_bytes, final_bytes,
        foreign_buffer_exports=(), timeout_ms=timeout_ms, query_directory=query_directory,
        profile_version=2, selfhost_scalar=True, overall_started=started, artifact_layout=None,
        scalar_instruction_profile=None)


def _validate_artifact(document, object_bytes, final_bytes, *, foreign_buffer_exports,
                       timeout_ms, query_directory, profile_version, selfhost_scalar, overall_started,
                       artifact_layout, scalar_instruction_profile):
    require(type(object_bytes) is bytes and type(final_bytes) is bytes,
            "object and final image must be immutable bytes, not mutable buffers or subclasses")
    require(type(timeout_ms) is int and 100 <= timeout_ms <= 60000, "timeout must be 100..60000 milliseconds")
    require(artifact_layout is None or type(artifact_layout) is str
            and artifact_layout in {LEAF_LAYOUT, SELFHOST_LEAF_LAYOUT},
            "unknown supplied-artifact layout")
    require(scalar_instruction_profile is None or type(scalar_instruction_profile) is str
            and scalar_instruction_profile == LEAF_IMMEDIATE_POLICY,
            "unknown scalar instruction policy")
    require(scalar_instruction_profile is None or artifact_layout == LEAF_LAYOUT,
            "a scalar instruction policy requires the explicit leaf layout")
    leaf = artifact_layout == LEAF_LAYOUT
    selfhost_leaf = artifact_layout == SELFHOST_LEAF_LAYOUT
    require(type(selfhost_scalar) is bool and (not selfhost_scalar or artifact_layout is None),
            "independent selfhost scalar and explicit layout profiles cannot alias")
    overall_deadline = None if overall_started is None else overall_started + timeout_ms / 1000

    def check_preparation():
        if overall_deadline is not None:
            now = time.monotonic()
            if now >= overall_deadline:
                raise SafeCoreRejected("total validation deadline expired during preparation; no completed proof",
                    validation={"schema": SCHEMA, "profile": SELFHOST_SCALAR_ARTIFACT_PROFILE,
                        "ok": False, "status": "unknown", "complete": False, "claims": {},
                        "phase": "preparation", "total_wall_seconds": now - overall_started,
                        "model_elapsed_seconds": None})

    check_preparation()
    checked = verify_program(document)
    check_preparation()
    _, artifact_profile, widths = _profile_configuration(profile_version)
    fn, blocks = (_selfhost_scalar_profile(checked) if selfhost_scalar else
        _profile(checked, foreign_buffer_exports=foreign_buffer_exports, profile_version=profile_version))
    identity_provider = _checker_source_identity
    binder = bind_final_artifact
    checker_name = "hepta.hia_safe_core.validate_safe_core_artifact"
    property_text, claims, assumptions_text = ARTIFACT_PROPERTY, CLAIMS, ASSUMPTIONS
    unproved_obligations, limits = UNPROVED_OBLIGATIONS, LIMITS
    if selfhost_scalar:
        from .hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact
        binder = bind_selfhost_scalar_artifact
        identity_provider = _selfhost_scalar_checker_source_identity
        artifact_profile = SELFHOST_SCALAR_ARTIFACT_PROFILE
        checker_name = "hepta.hia_safe_core.validate_selfhost_scalar_artifact"
        property_text, claims, assumptions_text = (SELFHOST_SCALAR_PROPERTY,
            SELFHOST_SCALAR_CLAIMS, SELFHOST_SCALAR_ASSUMPTIONS)
        unproved_obligations = SELFHOST_SCALAR_UNPROVED_OBLIGATIONS
        limits = SELFHOST_SCALAR_LIMITS
    elif leaf or selfhost_leaf:
        require(profile_version == 1 and foreign_buffer_exports == (),
                "zero-import scalar layouts have their own v1 scalar-only proof profiles")
        _leaf_core_profile(fn, blocks)
        if selfhost_leaf:
            require(checked.as_dict()["schema"] == "hepta.hia.program.v8",
                    "selfhost scalar proof requires explicit primitive Core v8")
            binder = bind_selfhost_leaf_artifact
            artifact_profile = SELFHOST_LEAF_ARTIFACT_PROFILE
            claims = dict(CLAIMS, zero_imports_and_relocations=True,
                one_internal_call_with_exact_body_wrapper_partition=True,
                stack_accesses_checked_in_independent_model=True,
                full_rax_result_normalized_for_arbitrary_argument_high_bits=True)
            assumptions_text = [ASSUMPTIONS[0],
                "The conforming loader maps the checked closed zero-import ELF with the inspected permissions; no external call semantics are assumed.",
                ASSUMPTIONS[3], ASSUMPTIONS[5]]
        else:
            binder = bind_scalar_leaf_artifact
            artifact_profile = (LEAF_IMMEDIATE_ARTIFACT_PROFILE if scalar_instruction_profile is not None
                                else LEAF_ARTIFACT_PROFILE)
            claims = dict(CLAIMS, no_explicit_stack_or_caller_memory_access=True,
                          no_calls_imports_or_relocations=True, entire_function_is_straight_line=True)
            assumptions_text = [ASSUMPTIONS[0],
                "The conforming loader maps the checked single-function, zero-import ELF with the inspected permissions; no external call semantics are assumed.",
                ASSUMPTIONS[3], ASSUMPTIONS[5]]
    check_preparation()
    identity = identity_provider()
    check_preparation()
    checker_identity = identity
    binding = binder(object_bytes, final_bytes, fn["name"])
    check_preparation()
    try:
        z = importlib.import_module("z3")
    except ImportError as exc:
        raise SafeCoreRejected("pinned z3-solver is unavailable; no proof result") from exc
    check_preparation()
    solver_identity = _solver_identity(z)
    check_preparation()
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)
    t = _Theory(z, timeout_ms, widths=widths)
    if overall_deadline is not None:
        t.deadline = overall_deadline
        check_preparation()
    t.arguments(fn)
    extent = None if not foreign_buffer_exports else foreign_buffer_exports[0][1]
    reference = t.reference(fn, blocks, extent)
    machine = Executor(t, binding, t.words, t.loan, selfhost_scalar_forms=selfhost_leaf)
    if leaf:
        _leaf_machine_profile(machine, binding, scalar_instruction_profile=scalar_instruction_profile)
    observed = machine.run()
    # The abstract stack is keyed by exact offsets.  Foreign data is a separate
    # array only under this explicit disjointness premise; numeric ABI guards
    # are still modelled and proved for every invalid pointer/length word pair.
    assumptions = [z.UGE(machine.sp, 16384), z.ULE(machine.sp, (1 << 64) - 16),
                   machine.sp & t.bv(15) == 8]
    if t.loan is not None:
        pointer, length, typ = t.loan
        admitted = z.And(z.ULE(length, extent), z.Or(length == 0, z.And(pointer != 0, z.UGE(pointer + length, pointer))))
        disjoint = z.Or(length == 0, z.ULE(pointer + length, machine.sp - 16384), z.UGE(pointer, machine.sp + 8))
        assumptions.append(z.Implies(admitted, disjoint))
    rc, ra, rv, rm = t.merge(reference)
    mc, ma, mv, mm = t.merge(observed)
    false = z.BoolVal(False, ctx=t.ctx)
    obligations = [
        ("caller_contract_nonvacuous", z.BoolVal(True, ctx=t.ctx), "sat"),
        ("machine_memory_access_bounds", z.Or(*machine.faults, false), "unsat"),
        ("sysv_stack_alignment_and_preservation", z.Or(*machine.abi_faults, false), "unsat"),
        ("all_inputs_reach_a_terminal_model_outcome", z.Or(z.Not(rc), z.Not(mc)), "unsat"),
        ("core_to_final_image_return_abort_and_caller_bytes",
         z.Or(ra != ma, z.And(z.Not(ra), rv != mv), rm != mm), "unsat"),
    ]
    require(tuple((name, expected) for name, _, expected in obligations) == ARTIFACT_OBLIGATIONS,
            "the declared and executed obligation inventories differ")
    reports = []

    def report(status, *, complete):
        subject = {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                   "object_sha256": sha256(object_bytes).hexdigest(),
                   "final_image_sha256": sha256(final_bytes).hexdigest(),
                   "entry_symbol": fn["name"], "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports]}
        if leaf or selfhost_leaf:
            subject["artifact_layout"] = artifact_layout
        if scalar_instruction_profile is not None:
            subject["scalar_instruction_profile"] = scalar_instruction_profile
        checker = {"name": checker_name,
                   "source_identity": checker_identity, "solver": solver_identity,
                   "producer_reemission_used": False}
        result = {"schema": SCHEMA, "profile": artifact_profile, "ok": status == "smt_validated",
                "status": status, "complete": complete,
                "artifact_input_profile": artifact_profile,
                "validation_mode": "independent_supplied_bytes", "subject": subject,
                "property": property_text,
                "checker": checker, "unproved_obligations": [dict(row) for row in unproved_obligations],
                "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                "core_schema": checked.as_dict()["schema"], "backend_implementation_sha256": None,
                "source_identity": identity, "solver": solver_identity, "image_binding": binding["binding"],
                "function": fn["name"], "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports],
                "model_counts": {"decoded_instructions": len(machine.code), "symbolic_machine_steps": machine.steps,
                                 "machine_terminal_paths": len(observed), "core_terminal_paths": len(reference),
                                 "maximum_observed_stack_bytes": -machine.minimum_stack_offset},
                "obligations": list(reports), "claims": dict(claims) if complete else {},
                "assumptions": list(assumptions_text), "limits": dict(limits),
                "elapsed_seconds": time.monotonic() - t.started}
        if overall_started is not None:
            result.update(total_wall_seconds=time.monotonic() - overall_started,
                          model_elapsed_seconds=result["elapsed_seconds"],
                          deadline_scope="entry through report construction and final deadline check",
                          wall_budget_ms=timeout_ms)
        return result

    def check_deadline():
        try:
            t.check_time()
        except SafeCoreRejected as exc:
            raise SafeCoreRejected("validation deadline expired; no completed proof",
                                   validation=report("unknown", complete=False)) from exc

    for index, (name, violation, expected) in enumerate(obligations):
        check_deadline()
        solver = z.Solver(ctx=t.ctx)
        if overall_deadline is None:
            solver.set(timeout=max(1, int((t.deadline - time.monotonic()) * 1000)))
        solver.add(*assumptions, violation)
        query_bytes = (solver.sexpr() + "\n(check-sat)\n").encode()
        require(len(query_bytes) <= 16 * 1024 * 1024, "SMT query byte budget exceeded")
        query_hash = sha256(query_bytes).hexdigest()
        filename = f"{index:02d}-{name}.smt2"
        if retained is not None:
            with (retained / filename).open("xb") as stream:
                stream.write(query_bytes)
        if overall_deadline is not None:
            # Query construction, hashing and retention consume the same
            # entry budget. Do not give the solver their already spent time.
            check_deadline()
            remaining_ms = int((t.deadline - time.monotonic()) * 1000)
            if remaining_ms < 1:
                raise SafeCoreRejected("total validation deadline has no complete solver millisecond remaining",
                                       validation=report("unknown", complete=False))
            solver.set(timeout=remaining_ms)
            check_deadline()
        started = time.monotonic()
        result = str(solver.check())
        reports.append({"name": name, "result": result, "expected": expected,
                        "query_sha256": query_hash, "elapsed_seconds": time.monotonic() - started})
        if retained is not None:
            reports[-1]["query_file"] = filename
            (retained / (filename + ".result.json")).write_text(json.dumps(reports[-1], indent=2) + "\n")
        check_deadline()
        if result != expected:
            counterexample = None
            if result == "sat":
                model = solver.model()
                counterexample = {"abi_words": [model.eval(v, model_completion=True).as_long() for v in t.words],
                                  "initial_rsp": model.eval(machine.sp, model_completion=True).as_long(),
                                  "obligation": name}
            raise SafeCoreRejected(name + ": " + result + (" (" + solver.reason_unknown() + ")" if result == "unknown" else ""),
                                   counterexample=counterexample,
                                   validation=report("refuted" if counterexample is not None else "unknown", complete=False))
    require(identity == identity_provider() and solver_identity == _solver_identity(z),
            "checker or solver source changed during validation")
    check_deadline()
    result = report("smt_validated", complete=True)
    if overall_deadline is not None:
        check_deadline()
    return result


def build_safe_core(document, output, *, foreign_extent=None, linker="ld", timeout_ms=15000,
                    query_directory=None, profile_version=1):
    """Build privately, validate final bytes, then atomically publish those bytes."""
    from .artifact_publication import publish_verified, verify_published, withdraw_own_link
    from .hia_program_native import emit_program_machine, compile_program_machine
    checked = verify_program(document)
    functions = checked.as_dict()["functions"]
    require(len(functions) == 1, "Safe Core requires one function")
    exports = () if foreign_extent is None else ((functions[0]["name"], foreign_extent),)
    _profile(checked, foreign_buffer_exports=exports, profile_version=profile_version)
    image = emit_program_machine(checked, foreign_buffer_exports=exports)
    destination = Path(os.path.abspath(output))
    require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir(),
            "output must be a new path in an existing directory")
    with tempfile.TemporaryDirectory(prefix=".hia-safe-core-", dir=destination.parent) as temporary:
        candidate = Path(temporary) / "candidate.so"
        compilation = compile_program_machine(image, program=checked, output=candidate, linker=linker)
        data = candidate.read_bytes()
        report = validate_safe_core_image(checked, image, data, timeout_ms=timeout_ms,
                                          query_directory=query_directory, profile_version=profile_version)
        published = publish_verified(candidate, destination, data)
        try:
            verify_published(candidate, destination, data)
            require(report["source_identity"] == _source_identity(), "checker changed before final publication")
        except BaseException:
            withdraw_own_link(candidate, destination)
            raise
    return {"schema": "hepta.hia.safe-core-build.v1", "ok": True, "output": str(destination),
            "artifact_sha256": published["sha256"], "artifact_bytes": published["bytes"],
            "compilation": compilation, "validation": report,
            "status": "smt_validated_not_executed", "claims": dict(CLAIMS)}
