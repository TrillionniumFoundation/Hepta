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
from .hia_safe_core_elf import bind_final_artifact, bind_scalar_calls_artifact
from .hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from .hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT, bind_selfhost_scalar_artifact
from .hia_safe_core_source_calls_elf import (HIA_SOURCE_SCALAR_CALL_LAYOUT,
                                            HIA_SOURCE_U32_SCALAR_CALL_LAYOUT,
                                            bind_hia_source_scalar_calls_artifact,
                                            bind_hia_source_u32_scalar_calls_artifact)
from .hia_safe_core_static_elf import (HIA_SOURCE_STATIC_CALL_LAYOUT,
                                     bind_hia_source_static_calls_artifact,
                                     static_startup_obligations)
from .hia_safe_core_x64 import Executor
from . import hia_safe_core_compiler as _compiler
from .hia_safe_core_partitions import (STRATEGY as TERMINAL_PARTITION_STRATEGY,
                                       LIMITS as TERMINAL_PARTITION_LIMITS,
                                       PartitionUnsupported, build_plan as build_terminal_partition_plan)


SCHEMA = "hepta.hia.safe-core-machine-validation.v1"
PROFILE = "hia.safe-core.unsigned-acyclic-single-borrow.x86_64.v1"
ARTIFACT_PROFILE = "hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v1"
PROFILE_V2 = "hia.safe-core.unsigned-acyclic-single-borrow.x86_64.v2"
ARTIFACT_PROFILE_V2 = "hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v2"
PROFILE_V3 = "hia.safe-core.unsigned-acyclic-single-borrow-word64.x86_64.v3"
ARTIFACT_PROFILE_V3 = "hia.safe-core.unsigned-acyclic-single-borrow-word64.supplied-elf.x86_64.v3"
# A separate projection of v3 word instructions on the same supplied ELF
# layout. Selecting v3 alone retains the single-range ABI and proof scope.
MULTI_WORD_LAYOUT = "hia.borrowed-word-ranges.elf.v1"
MULTI_WORD_ARTIFACT_PROFILE = "hia.safe-core.unsigned-acyclic-borrowed-ranges-word64.supplied-elf.x86_64.v1"
LEAF_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.supplied-elf.x86_64.v1"
LEAF_IMMEDIATE_POLICY = "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1"
LEAF_IMMEDIATE_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1"
SELFHOST_SCALAR_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-selfhost-scalar.supplied-elf.x86_64.v1"
SCALAR_CALL_LAYOUT = "hia.scalar-calls.elf.v1"
SCALAR_CALL_ARTIFACT_PROFILE = "hia.safe-core.unsigned-straight-line-acyclic-calls.supplied-elf.x86_64.v1"
HIA_SOURCE_SCALAR_CALL_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-hia-source-calls.supplied-shared-elf.x86_64.v1"
HIA_SOURCE_U32_SCALAR_CALL_ARTIFACT_PROFILE = "hia.safe-core.pure-u32-hia-source-calls.supplied-shared-elf.x86_64.v1"
HIA_SOURCE_STATIC_CALL_ARTIFACT_PROFILE = "hia.safe-core.pure-u8-hia-source-calls.supplied-static-elf.x86_64.v1"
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
# This is the independent source model's closed word-memory inventory.  It
# deliberately does not import the producer's lowering or opcode selection.
WORD_MEMORY = {"buffer.load.u64.le": (False, "little"), "buffer.load.u64.be": (False, "big"),
               "buffer.store.u64.le": (True, "little"), "buffer.store.u64.be": (True, "big")}
OPERATIONS_V3 = OPERATIONS | WORD_MEMORY.keys()
SCALAR_CALL_OPERATIONS = OPERATIONS - {"buffer.len", "buffer.load", "buffer.store"}
LIMITS = {
    "functions": 1, "blocks": 16, "operations": 64, "abi_argument_words": 6,
    "borrowed_ranges": 1, "foreign_extent": 1 << 20, "machine_text_bytes": 65536,
    "stack_bytes": 16384, "machine_steps_across_paths": 65536, "machine_paths": 4096,
    "core_paths": 1024,
}
MULTI_WORD_LIMITS = {**LIMITS, "minimum_borrowed_ranges": 2, "borrowed_ranges": 3}
SCALAR_CALL_LIMITS = {**LIMITS, "functions": 4, "blocks": 4, "operations": 64,
                      "borrowed_ranges": 0, "source_call_sites": 32,
                      "expanded_operations": 256, "expanded_calls": 128}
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
WORD_MEMORY_CLAIMS = {
    "v9_borrowed_word64_le_be_refinement_checked": True,
    "eight_byte_access_bounds_and_abort_byte_effects_checked": True,
    "unaligned_word_access_in_independent_model_checked": True,
    "uninitialized_caller_memory_safety_proved": False,
    "v9_owned_word_memory_proved": False,
    "selfhost_word_memory_lowering_proved": False,
}
MULTI_WORD_CLAIMS = {
    **WORD_MEMORY_CLAIMS,
    "ordered_range_guards_and_mutable_alias_status_checked": True,
    "read_only_overlap_uses_one_caller_byte_array": True,
    "access_must_fit_one_permitted_range": True,
    "foreign_access_on_rejected_arguments_excluded": True,
}
ASSUMPTIONS = [
    "The caller obeys SysV AMD64, provides a live nonwrapping stack with 16 KiB available below RSP, and uses a conforming return address.",
    "For ABI-admitted nonempty borrowed ranges the caller supplies a live initialized allocation disjoint from the active stack; mutable ranges are exclusive for the synchronous call.",
    "The loader maps the inspected file bytes with the checked permissions and resolves the immediately bound abort slot to a nonreturning libc abort; hostile interposition is outside the contract.",
    "The independent Python Core/x86/ELF models, canonical Core verifier and the identified Z3 implementation are trusted; their refinement to the complete hardware ISA is not kernel-proved.",
    "Native traps are observed as nonreturning abort, with preceding caller-memory effects retained; distinct HIA trap codes are not promised by the existing native ABI.",
    "No concurrency, signals, hardware faults, stack exhaustion, timing, side-channel or arbitrary native-caller safety claim is made.",
]

MULTI_WORD_ASSUMPTIONS = [
    ASSUMPTIONS[0],
    "For an ABI-admitted call, nonempty ranges name live initialized storage disjoint from the active stack. Mutable ranges are exclusive for the synchronous call. Read-only ranges may overlap.",
    *ASSUMPTIONS[2:],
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
    "hia_safe_core.py", "hia_safe_core_compiler.py", "hia_safe_core_partitions.py", "hia_safe_core_x64.py", "hia_safe_core_elf.py",
    "hia_safe_core_leaf_elf.py", "hia_safe_core_selfhost_elf.py",
    "hia_safe_core_source_calls_elf.py", "hia_safe_core_static_elf.py",
    "elf_shared_abi.py", *CORE_ADMISSION_SOURCE_FILES,
)


def _checker_source_identity():
    """Identify the consumer models separately from producer provenance."""
    return {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in CHECKER_SOURCE_FILES}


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
    require(type(profile_version) is int and profile_version in (1, 2, 3),
            "Safe Core profile_version must be exactly 1, 2 or 3")
    return {1: (PROFILE, ARTIFACT_PROFILE, WIDTHS),
            2: (PROFILE_V2, ARTIFACT_PROFILE_V2, WIDTHS_V2),
            3: (PROFILE_V3, ARTIFACT_PROFILE_V3, WIDTHS_V2)}[profile_version]


def _profile(checked, image=None, *, foreign_buffer_exports=(), profile_version=1, multi_word=False):
    _, _, widths = _profile_configuration(profile_version)
    require(checked.structured_bytes is None, "an explicit primitive Core is required")
    document = checked.as_dict()
    schemas = ({"hepta.hia.program.v9"} if profile_version == 3 else
               {"hepta.hia.program.v" + str(i) for i in range(1, 9)})
    require(document["schema"] in schemas and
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
    if multi_word:
        require(multi_word is True and profile_version == 3 and image is None
                and 2 <= loan_count <= 3, "borrowed word ranges require two or three v9 ranges")
        require("exports" not in document, "a nominal export cannot acquire a borrowed ABI")
        require(any(op["op"] in WORD_MEMORY for block in fn["blocks"] for op in block["ops"]),
                "borrowed word ranges require an explicit v9 word access")
    else:
        require(loan_count <= 1, "one borrowed range is admitted")
    require(sum(2 if p["type"] in LOANS else 1 for p in fn["params"]) <= 6,
            "at most six ABI argument words are admitted")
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
            require(op["op"] in (OPERATIONS_V3 if profile_version == 3 else OPERATIONS),
                    "operation lies outside Safe Core: " + op["op"])
            require(op["op"] != "int.cast" or op["attrs"]["mode"] == "wrap" or profile_version in (2, 3),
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


def _scalar_call_profile(checked):
    """Independent call-by-value expansion for a closed, nonrecursive scalar DAG.

    The verifier expands only single-block functions with one scalar result.
    Hygienic names preserve simultaneous argument binding and repeated calls;
    a callee trap terminates the entire current invocation. This is part of the
    trusted source semantics, not an optimizer or a call to the machine producer.
    """
    require(checked.structured_bytes is None, "scalar calls require explicit primitive Core")
    document = checked.as_dict()
    functions = document["functions"]
    require(document["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"} and
            2 <= len(functions) <= SCALAR_CALL_LIMITS["functions"],
            "scalar-call profile requires two to four primitive v8/v9 functions")
    exports = document.get("exports")
    require(type(exports) is list and len(exports) == 1,
            "scalar calls require exactly one explicit exported entry")
    by_name = {fn["name"]: fn for fn in functions}
    require(exports[0] in by_name, "scalar-call entry is not a defined function")
    graph, operation_count, call_count = {}, 0, 0
    for fn in functions:
        require(len(fn["params"]) <= 6 and len(fn["returns"]) == 1 and
                fn["returns"][0] in WIDTHS_V2 and set(fn["effects"]) <= {"trap"},
                "scalar-call signatures require unsigned scalars and only trap effects")
        require(len(fn["blocks"]) == 1, "scalar-call functions must be straight-line")
        block = fn["blocks"][0]
        require(block["id"] == fn["entry"] and block["params"] == fn["params"] and
                block["term"]["op"] in {"ret", "trap"},
                "scalar-call blocks require exact entry arguments and return/trap")
        types = [p["type"] for p in fn["params"]] + fn["returns"]
        graph[fn["name"]] = []
        for op in block["ops"]:
            require(op["op"] in SCALAR_CALL_OPERATIONS | {"call"},
                    "operation lies outside the scalar-call profile: " + op["op"])
            types.extend(p["type"] for p in op["out"])
            operation_count += 1
            if op["op"] == "call":
                graph[fn["name"]].append(op["attrs"]["function"])
                call_count += 1
        require(all(typ in WIDTHS_V2 for typ in types),
                "scalar-call profile excludes borrowed, owned and signed values")
    require(operation_count <= SCALAR_CALL_LIMITS["operations"] and
            1 <= call_count <= SCALAR_CALL_LIMITS["source_call_sites"],
            "scalar-call source operation/call budget exceeded")
    visiting, done = set(), set()

    def visit(name):
        require(name in by_name and name not in visiting,
                "recursive or unresolved scalar call")
        if name in done:
            return
        visiting.add(name)
        for target in graph[name]:
            visit(target)
        visiting.remove(name)
        done.add(name)

    visit(exports[0])
    require(done == set(by_name), "every scalar-call function must be reachable from the entry")
    return _expand_scalar_calls(by_name, exports, graph, operation_count, call_count)


def _expand_scalar_calls(by_name, exports, graph, operation_count, call_count):
    """Expand an already admitted closed graph without changing source declarations."""
    expanded, serial, expanded_calls = [], 0, 0
    terminal = None

    def invoke(name, arguments):
        nonlocal serial, expanded_calls, terminal
        fn = by_name[name]
        # bind the complete argument list before introducing any callee name
        environment = {param["name"]: value for param, value in zip(fn["params"], arguments)}
        block = fn["blocks"][0]
        for op in block["ops"]:
            args = [environment[name] for name in op["args"]]
            if op["op"] == "call":
                expanded_calls += 1
                require(expanded_calls <= SCALAR_CALL_LIMITS["expanded_calls"],
                        "scalar-call expansion budget exceeded")
                value = invoke(op["attrs"]["function"], args)
                if terminal is not None:
                    return None
                environment[op["out"][0]["name"]] = value
            else:
                outputs = []
                for output in op["out"]:
                    serial += 1
                    fresh = "scalar_call_value_" + str(serial)
                    outputs.append({"name": fresh, "type": output["type"]})
                    environment[output["name"]] = fresh
                expanded.append({**op, "args": args, "out": outputs, "attrs": dict(op["attrs"])})
                require(len(expanded) <= SCALAR_CALL_LIMITS["expanded_operations"],
                        "scalar-call expanded operation budget exceeded")
        if block["term"]["op"] == "trap":
            terminal = dict(block["term"])
            return None
        return environment[block["term"]["values"][0]]

    entry = by_name[exports[0]]
    # Input names may have the same spelling as our generated names. Rename
    # every entry input first so no authored identifier can capture an output.
    params = [{"name": "scalar_call_input_" + str(index), "type": p["type"]}
              for index, p in enumerate(entry["params"])]
    result = invoke(entry["name"], [p["name"] for p in params])
    term = terminal if terminal is not None else {"op": "ret", "values": [result]}
    block = {"id": "entry", "params": params, "ops": expanded, "term": term}
    reference = {**entry, "params": params, "entry": "entry", "blocks": [block]}
    metadata = {"entry": entry["name"], "functions": list(by_name), "call_graph": graph,
                "source_operation_count": operation_count, "source_call_sites": call_count,
                "expanded_operations": len(expanded), "expanded_calls": expanded_calls,
                "source_semantics": "independent hygienic call-by-value expansion"}
    return reference, {"entry": block}, metadata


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


def _hia_source_call_core_profile(checked, fn, blocks, *, static_entry):
    """Narrow the existing independent call model to actually reviewed HIA forms.

    The shared profile admits one u8 argument. The static profile instead
    admits a zero-argument exported entry; its callees still take one u8.
    Neither profile admits traps, resources, loops or unmodelled u32 moves.
    """
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8",
            "HIA source call proof requires explicit primitive Core v8")
    operations = {"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                  "bit.and", "bit.or", "bit.xor", "bit.not"}
    for function in document["functions"]:
        parameter_count = 0 if static_entry and function["name"] == fn["name"] else 1
        require(len(function["params"]) == parameter_count and
                all(parameter["type"] == "u8" for parameter in function["params"]) and
                function["returns"] == ["u8"] and function["effects"] == [],
                "HIA source calls require the explicit pure u8 entry/callee signatures")
        block = function["blocks"][0]
        require(block["term"]["op"] == "ret" and
                all(op["op"] in operations | {"call"} and len(op["out"]) == 1 and
                    op["out"][0]["type"] == "u8" for op in block["ops"]),
                "HIA source calls require normally returning pure u8 operations")
    block = blocks[fn["entry"]]
    require(block["term"]["op"] == "ret" and
            all(op["op"] in operations and len(op["out"]) == 1 and
                op["out"][0]["type"] == "u8" for op in block["ops"]),
            "expanded HIA source call semantics differ from the pure u8 profile")


def _hia_source_u32_call_core_profile(checked, fn, blocks):
    """Select a distinct pure-u32 shared-call domain after ordinary admission.

    The existing u8 shared/static source profiles remain unchanged. This
    profile has one u32 argument/result, exact wrapping add/sub and no
    static process-result interpretation, traps, resources or control cycles.
    """
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8",
            "HIA source u32 call proof requires explicit primitive Core v8")
    operations = {"const", "int.add.wrap", "int.sub.wrap"}
    for function in document["functions"]:
        require(len(function["params"]) == 1 and function["params"][0]["type"] == "u32"
                and function["returns"] == ["u32"] and function["effects"] == [],
                "HIA source u32 calls require the explicit pure u32 entry/callee signatures")
        block = function["blocks"][0]
        require(block["term"]["op"] == "ret" and
                all(op["op"] in operations | {"call"} and len(op["out"]) == 1 and
                    op["out"][0]["type"] == "u32" for op in block["ops"]),
                "HIA source u32 calls require normally returning pure u32 operations")
    block = blocks[fn["entry"]]
    require(block["term"]["op"] == "ret" and
            all(op["op"] in operations and len(op["out"]) == 1 and
                op["out"][0]["type"] == "u32" for op in block["ops"]),
            "expanded HIA source call semantics differ from the pure u32 profile")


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
        self.inputs, self.words, self.loans = {}, [], []
        self.loan = None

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
                self.inputs[name] = (first, length, typ)
                self.loans.append(self.inputs[name])
            else:
                self.inputs[name] = self.normalized(first, typ)
        self.loan = self.loans[0] if len(self.loans) == 1 else None

    def reference(self, fn, blocks, extent, *, internal=None):
        z = self.z
        outcomes, path = [], z.BoolVal(True, ctx=self.ctx)

        def outcome(kind, path, memory, value=None):
            outcomes.append(dict(kind=kind, path=z.simplify(path), memory=memory,
                                 value=self.bv(0) if value is None else value))

        # Check every numeric range in argument order, before any alias
        # decision. Invalid words remain modeled inputs with packed status.
        # An internal compiler function takes an already admitted descriptor.
        # It has no foreign wrapper or packed-status return convention.
        loans = self.loans if internal is None else ()
        for pointer, length, typ in loans:
            for code, bad in ((1, z.UGT(length, extent)), (2, z.And(length != 0, pointer == 0)),
                              (3, z.And(length != 0, z.ULT(pointer + length, pointer)))):
                outcome("return", z.And(path, bad), self.memory, self.bv(code << 32))
                path = z.simplify(z.And(path, z.Not(bad)))
        # Empty intervals never conflict. Two nonempty read-only intervals
        # may share any bytes. Every other overlap returns ABI_ALIAS before
        # the first caller-memory access, even if Core would itself abort.
        for i, (p, n, left) in enumerate(loans):
            for q, m, right in loans[i + 1:]:
                if left == right == "readbuf":
                    continue
                alias = z.And(n != 0, m != 0, z.ULT(p, q + m), z.ULT(q, p + n))
                outcome("return", z.And(path, alias), self.memory, self.bv(4 << 32))
                path = z.simplify(z.And(path, z.Not(alias)))
        self.ranges_admitted = path
        pending = [(blocks, fn["entry"], 0, dict(self.inputs), self.memory, path, ())]
        paths = 0
        while pending:
            blocks, ident, ip, env, memory, path, frames = pending.pop()
            if internal is not None and z.is_false(z.simplify(path)):
                continue
            self.check_time()
            paths += 1
            require(paths <= 1024, "Core path budget exceeded")
            block = blocks[ident]
            types = {p["name"]: p["type"] for p in block["params"]}
            called = False
            for index_op in range(ip, len(block["ops"])):
                operation = block["ops"][index_op]
                self.check_time()
                name, attrs = operation["op"], operation["attrs"]
                args = [env[p] for p in operation["args"]]
                out = operation["out"]
                typ = out[0]["type"] if out else None
                value, trap = None, None
                if name == "call" and internal is not None:
                    # Each caller retains its own locals. Only the one mutable
                    # byte array and the explicit arguments cross the call.
                    callee, target_blocks = internal[attrs["function"]]
                    require(len(frames) < 3 and len(args) == len(callee["params"]) and len(out) == 1,
                            "unexpected compiler buffer call")
                    incoming = {p["name"]: value for p, value in zip(callee["params"], args)}
                    frame = (blocks, ident, index_op + 1, env, out[0]["name"])
                    pending.append((target_blocks, callee["entry"], 0, incoming, memory, path, frames + (frame,)))
                    called = True
                    break
                if name == "const":
                    value = self.bv(int(attrs["value"]))
                elif name.startswith("int.add.") or name.startswith("int.sub."):
                    a, b = args
                    value = self.normalized(a + b if name.startswith("int.add.") else a - b, typ)
                    if name.endswith("checked"):
                        trap = z.ULT(value, a) if name.startswith("int.add.") else z.ULT(a, b)
                elif name == "int.mul.wrap":
                    value = self.normalized(args[0] * args[1], typ)
                elif (name == "int.shr.checked" or internal is not None and name == "int.shl.checked") and typ == "u64":
                    # Only the explicit compiler projection admits this operation.
                    # Core traps on a large count. x86 independently masks CL.
                    trap = z.UGE(args[1], self.bv(64))
                    value = z.LShR(args[0], args[1]) if name == "int.shr.checked" else args[0] << args[1]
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
                elif name in WORD_MEMORY:
                    pointer, length, permission = args[0]
                    index = args[1]
                    write, order = WORD_MEMORY[name]
                    # Never validate an access by computing index + 8 in a
                    # wrapping word.  The entire range is admitted before any
                    # byte is read or written, including an unaligned access.
                    trap = z.Or(z.UGT(index, length), z.ULT(length - index, self.bv(8)))
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                    trap = None
                    if write:
                        require(permission == "mutbuf", "reference cannot write a read-only loan")
                        for byte in range(8):
                            shift = byte if order == "little" else 7 - byte
                            memory = z.Store(memory, pointer + index + self.bv(byte),
                                             z.Extract(8 * shift + 7, 8 * shift, args[2]))
                    else:
                        values = [z.Select(memory, pointer + index + self.bv(byte)) for byte in range(8)]
                        value = z.Concat(*(reversed(values) if order == "little" else values))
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
            if called:
                continue
            term = block["term"]
            if term["op"] == "ret":
                result = env[term["values"][0]]
                if frames:
                    parent, key, resume, saved, target = frames[-1]
                    pending.append((parent, key, resume, {**saved, target: result}, memory, path, frames[:-1]))
                else:
                    outcome("return", path, memory, result)
            elif term["op"] == "trap":
                outcome("abort", path, memory)
            else:
                edges = [(term, path)] if term["op"] == "jump" else [
                    (term["then"], z.And(path, env[term["cond"]] != 0)),
                    (term["else"], z.And(path, env[term["cond"]] == 0))]
                for edge, guard in edges:
                    values = [env[name] for name in edge["args"]]
                    incoming = {p["name"]: value for p, value in zip(blocks[edge["target"]]["params"], values)}
                    pending.append((blocks, edge["target"], 0, incoming, memory, z.simplify(guard), frames))
        return outcomes

    def merge(self, outcomes, *, allow_empty=False):
        z = self.z
        require(outcomes or allow_empty, "model has no terminal outcome")
        result, memory = self.bv(0), self.memory
        for row in outcomes:
            result = z.If(row["path"], row["value"], result)
            memory = z.If(row["path"], row["memory"], memory)
        aborts = z.Or(*[row["path"] for row in outcomes if row["kind"] == "abort"], z.BoolVal(False, ctx=self.ctx))
        coverage = z.Or(*[row["path"] for row in outcomes], z.BoolVal(False, ctx=self.ctx))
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
                                profile_version=1, artifact_layout=None, scalar_instruction_profile=None,
                                final_refinement_strategy=None, compiler_entry=None):
    """Independently check exact object/final ELF bytes, without importing an emitter.

    Object text, symbols, relocations and loader state are decoded from the supplied
    bytes.  The compiler is neither invoked nor assumed correct.  This accepts a
    noncanonical encoding only when the independent model proves all obligations;
    producer receipts and matching hashes never substitute for that computation.
    The explicit compiler fragment layout takes a complete pinned compiler Core
    and image pair plus one compiler_entry. Its claim covers only the selected
    public wrapper or internal buffer closure at the recorded original offsets.
    """
    require(type(object_bytes) is bytes and type(final_bytes) is bytes,
            "object and final image must be immutable bytes, not mutable buffers or subclasses")
    require(type(timeout_ms) is int and 100 <= timeout_ms <= 60000, "timeout must be 100..60000 milliseconds")
    require(final_refinement_strategy is None or type(final_refinement_strategy) is str
            and final_refinement_strategy == TERMINAL_PARTITION_STRATEGY,
            "unsupported final refinement strategy")
    require(artifact_layout is None or type(artifact_layout) is str and
            artifact_layout in {LEAF_LAYOUT, SELFHOST_SCALAR_LAYOUT, SCALAR_CALL_LAYOUT, MULTI_WORD_LAYOUT,
                                HIA_SOURCE_SCALAR_CALL_LAYOUT, HIA_SOURCE_STATIC_CALL_LAYOUT,
                                HIA_SOURCE_U32_SCALAR_CALL_LAYOUT, _compiler.LAYOUT, _compiler.BUFFER_LAYOUT},
            "unknown supplied-artifact layout")
    require(scalar_instruction_profile is None or type(scalar_instruction_profile) is str and
            scalar_instruction_profile == LEAF_IMMEDIATE_POLICY,
            "unknown scalar instruction policy")
    require(scalar_instruction_profile is None or artifact_layout == LEAF_LAYOUT,
            "a scalar instruction policy requires the explicit leaf layout")
    checked = verify_program(document)
    _, artifact_profile, widths = _profile_configuration(profile_version)
    hia_source_calls = artifact_layout in {HIA_SOURCE_SCALAR_CALL_LAYOUT, HIA_SOURCE_STATIC_CALL_LAYOUT,
                                          HIA_SOURCE_U32_SCALAR_CALL_LAYOUT}
    hia_source_u32_calls = artifact_layout == HIA_SOURCE_U32_SCALAR_CALL_LAYOUT
    static_calls = artifact_layout == HIA_SOURCE_STATIC_CALL_LAYOUT
    scalar_calls = artifact_layout == SCALAR_CALL_LAYOUT or hia_source_calls
    call_profile = None
    multi_word = artifact_layout == MULTI_WORD_LAYOUT
    internal = artifact_layout == _compiler.BUFFER_LAYOUT
    fragment = internal or artifact_layout == _compiler.LAYOUT
    require(fragment or compiler_entry is None, "compiler entry requires explicit compiler fragment layout")
    if fragment:
        require(profile_version == 2 and final_refinement_strategy is None,
                "compiler fragments require explicit v2 scalar widths and complete unpartitioned queries")
        if internal:
            fn, blocks, scope, closure = _compiler.buffer_reference(checked, compiler_entry, foreign_buffer_exports)
            artifact_profile = _compiler.BUFFER_PROFILE
        else:
            fn, blocks, scope = _compiler.reference(checked, compiler_entry, foreign_buffer_exports)
            artifact_profile = _compiler.PROFILE
    elif multi_word:
        require(profile_version == 3 and final_refinement_strategy is None,
                "borrowed word ranges require v3 and the original five queries")
        fn, blocks = _profile(checked, foreign_buffer_exports=foreign_buffer_exports,
                              profile_version=profile_version, multi_word=True)
        artifact_profile = MULTI_WORD_ARTIFACT_PROFILE
    elif scalar_calls:
        require(profile_version == 2 and foreign_buffer_exports == (),
                "scalar-call layout requires explicit unsigned profile version 2 without borrowed ranges")
        fn, blocks, call_profile = _scalar_call_profile(checked)
        artifact_profile = SCALAR_CALL_ARTIFACT_PROFILE
        if hia_source_u32_calls:
            _hia_source_u32_call_core_profile(checked, fn, blocks)
            artifact_profile = HIA_SOURCE_U32_SCALAR_CALL_ARTIFACT_PROFILE
        elif hia_source_calls:
            _hia_source_call_core_profile(checked, fn, blocks, static_entry=static_calls)
            artifact_profile = (HIA_SOURCE_STATIC_CALL_ARTIFACT_PROFILE if static_calls else
                                HIA_SOURCE_SCALAR_CALL_ARTIFACT_PROFILE)
    else:
        fn, blocks = _profile(checked, foreign_buffer_exports=foreign_buffer_exports,
                             profile_version=profile_version)
    leaf = artifact_layout == LEAF_LAYOUT
    selfhost_scalar = artifact_layout == SELFHOST_SCALAR_LAYOUT
    if leaf or selfhost_scalar:
        require(profile_version == 1 and foreign_buffer_exports == (),
                "zero-import scalar layouts have their own v1 scalar-only proof profiles")
        _leaf_core_profile(fn, blocks)
        if selfhost_scalar:
            require(checked.as_dict()["schema"] == "hepta.hia.program.v8",
                    "selfhost scalar proof requires explicit primitive Core v8")
            artifact_profile = SELFHOST_SCALAR_ARTIFACT_PROFILE
        else:
            artifact_profile = (LEAF_IMMEDIATE_ARTIFACT_PROFILE if scalar_instruction_profile is not None
                                else LEAF_ARTIFACT_PROFILE)
    identity = _checker_source_identity()
    checker_identity = identity
    binder = bind_selfhost_scalar_artifact if selfhost_scalar else bind_scalar_leaf_artifact if leaf else bind_final_artifact
    call_binder = (bind_hia_source_static_calls_artifact if static_calls else
                   bind_hia_source_u32_scalar_calls_artifact if hia_source_u32_calls else
                   bind_hia_source_scalar_calls_artifact if hia_source_calls else
                   bind_scalar_calls_artifact)
    binding = (_compiler.bind(object_bytes, final_bytes, scope) if fragment else
               call_binder(object_bytes, final_bytes, fn["name"],
                                        len(call_profile["functions"])) if scalar_calls else
               binder(object_bytes, final_bytes, fn["name"]))
    try:
        z = importlib.import_module("z3")
    except ImportError as exc:
        raise SafeCoreRejected("pinned z3-solver is unavailable; no proof result") from exc
    solver_identity = _solver_identity(z)
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)
    t = _Theory(z, timeout_ms, widths=widths)
    t.arguments(fn)
    extent = None if not foreign_buffer_exports else foreign_buffer_exports[0][1]
    reference = t.reference(fn, blocks, extent, internal=closure) if internal else t.reference(fn, blocks, extent)
    ranges = ({"borrowed_ranges": tuple(t.loans), "ranges_admitted": t.ranges_admitted}
              if multi_word else {})
    if fragment:
        ranges = {"_compiler_ranges": binding["ranges"]}
        if internal:
            ranges["_buffer_backedges"] = scope["backedge_limit"]
    machine = Executor(t, binding, t.words, t.loan, **ranges, selfhost_scalar_forms=selfhost_scalar or hia_source_calls,
                       word_memory_forms=profile_version == 3, acyclic_scalar_calls=scalar_calls or fragment,
                       selfhost_u32_forms=hia_source_u32_calls,
                       selfhost_u32_arithmetic_forms=hia_source_u32_calls)
    if leaf:
        _leaf_machine_profile(machine, binding, scalar_instruction_profile=scalar_instruction_profile)
    observed = machine.run()
    # The abstract stack is keyed by exact offsets.  Foreign data is a separate
    # array only under this explicit disjointness premise; numeric ABI guards
    # are still modelled and proved for every invalid pointer/length word pair.
    assumptions = [z.UGE(machine.sp, 16384), z.ULE(machine.sp, (1 << 64) - 16),
                   machine.sp & t.bv(15) == 8]
    if multi_word:
        # No pairwise disjointness or guard success is assumed. Rejected
        # inputs impose no stack-separation premise and grant no byte access.
        for pointer, length, _ in t.loans:
            disjoint = z.Or(length == 0, z.ULE(pointer + length, machine.sp - 16384),
                            z.UGE(pointer, machine.sp + 8))
            assumptions.append(z.Implies(t.ranges_admitted, disjoint))
    elif t.loan is not None:
        pointer, length, typ = t.loan
        admitted = z.And(z.ULE(length, extent), z.Or(length == 0, z.And(pointer != 0, z.UGE(pointer + length, pointer))))
        disjoint = z.Or(length == 0, z.ULE(pointer + length, machine.sp - 16384), z.UGE(pointer, machine.sp + 8))
        assumptions.append(z.Implies(admitted, disjoint))
        if internal:
            # Materialize the private caller contract. Offsets, data words
            # and initialized loan bytes remain arbitrary even on abort.
            assumptions.append(admitted)
            regions = ((machine.inptr, 8 * len(t.words)), (machine.outptr, 8))
            for base, size in regions:
                assumptions.extend([base != 0, z.UGE(base + size, base),
                    z.Or(z.ULE(base + size, machine.sp - 16384), z.UGE(base, machine.sp + 8)),
                    z.Or(length == 0, z.ULE(pointer + length, base), z.UGE(pointer, base + size))])
            assumptions.append(z.Or(z.ULE(machine.inptr + regions[0][1], machine.outptr),
                                    z.ULE(machine.outptr + 8, machine.inptr)))
    rc, ra, rv, rm = t.merge(reference)
    # A supplied scalar-call candidate may fault on every path. Retain that
    # as empty terminal coverage so the existing memory/coverage obligations
    # produce a refutation with exact subject identity and counterexample.
    mc, ma, mv, mm = t.merge(observed, allow_empty=scalar_calls)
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
    if internal:
        address = z.BitVec("arbitrary_data_address", 64, ctx=t.ctx)
        end = pointer + length
        for size in (1, 8):
            absolute = z.And(z.UGE(length, size), z.UGE(end, pointer), z.UGE(address, pointer),
                             z.ULE(address, end), z.UGE(end - address, size))
            obligations.append((f"compiler_buffer_absolute_bounds_width_{size}",
                                absolute != machine._compiler_access(address, size), "unsat"))
        obligations.extend([
            ("compiler_buffer_return_reachable", z.And(rc, mc, z.Not(ra), z.Not(ma)), "sat"),
            ("compiler_buffer_abort_reachable", z.And(ra, ma), "sat")])
        if compiler_entry in _compiler.PARTIAL_WRITES:
            obligations.append(("compiler_buffer_changed_bytes_before_abort_reachable",
                                z.And(ra, ma, rm != t.memory, mm != t.memory), "sat"))
    elif fragment:
        # Prove that neither the selected Core nor its exact wrapper/body
        # invokes an external abort. Its PLT entry need never be traversed.
        obligations.append(("compiler_scalar_entry_always_returns", z.Or(ra, ma), "unsat"))
    startup_domain = None
    if static_calls:
        startup_domain, startup = static_startup_obligations(t)
        require(tuple((name, expected) for name, _, expected in startup) == (
            ("static_startup_contract_nonvacuous", "sat"),
            ("static_startup_establishes_sysv_stack_contract", "unsat"),
            ("static_return_restores_aligned_startup_stack", "unsat"),
            ("static_exit_status_preserves_normalized_u8_result", "unsat")),
            "the declared and executed static startup obligations differ")
        obligations.extend(startup)
    reports = []

    def report(status, *, complete):
        subject = {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                   "object_sha256": sha256(object_bytes).hexdigest(),
                   "final_image_sha256": sha256(final_bytes).hexdigest(),
                   "entry_symbol": fn["name"], "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports]}
        if leaf or selfhost_scalar or scalar_calls or multi_word or fragment:
            subject["artifact_layout"] = artifact_layout
        if fragment:
            subject["compiler_fragment"] = scope
            if internal:
                subject["entry_symbol"] = scope["internal_symbol"]
        if scalar_instruction_profile is not None:
            subject["scalar_instruction_profile"] = scalar_instruction_profile
        if final_refinement_strategy is not None:
            subject["final_refinement_strategy"] = final_refinement_strategy
        claims = dict(CLAIMS) if complete else {}
        if internal and complete:
            del claims["acyclic_model_termination_checked"]
            claims.update(internal_buffer_closure_checked=True, finite_path_exhaustion_checked=True,
                          internal_argument_and_result_slots_checked=True,
                          exact_nested_call_return_sites_checked=True, public_wrapper_checked=False,
                          whole_compiler_semantics_proved=False, f0_refinement_proved=False,
                          dynamic_loader_lookup_proved=False, live_mapping_observed=False,
                          execution_authority_granted=False)
        elif fragment and complete:
            claims.update(exact_selected_scalar_closure_checked=True, all_selected_inputs_return=True,
                          exact_nested_call_return_sites_checked=True,
                          whole_compiler_semantics_proved=False, f0_refinement_proved=False,
                          dynamic_loader_lookup_proved=False, live_mapping_observed=False,
                          execution_authority_granted=False)
        if profile_version == 3 and complete:
            claims.update(MULTI_WORD_CLAIMS if multi_word else WORD_MEMORY_CLAIMS)
        if leaf and complete:
            claims.update(no_explicit_stack_or_caller_memory_access=True,
                          no_calls_imports_or_relocations=True, entire_function_is_straight_line=True)
        if selfhost_scalar and complete:
            claims.update(zero_imports_and_relocations=True,
                          one_internal_call_with_exact_body_wrapper_partition=True,
                          stack_accesses_checked_in_independent_model=True,
                          full_rax_result_normalized_for_arbitrary_argument_high_bits=True)
        if scalar_calls and complete:
            claims.update(straight_line_unsigned_call_dag_refinement_checked=True,
                          repeated_shared_callee_calls_checked=True,
                          exact_nested_call_return_sites_checked=True,
                          recursive_calls_proved=False, branching_function_calls_proved=False,
                          looping_function_calls_proved=False)
        if hia_source_calls and complete:
            claims.update(zero_imports_and_relocations=True,
                          complete_private_body_and_public_wrapper_partition_checked=True,
                          full_rax_result_normalized_for_arbitrary_argument_high_bits=not static_calls,
                          hia_producer_provenance_proved=False)
        if static_calls and complete:
            claims.update(zero_argument_static_startup_composition_checked=True,
                          normalized_u8_to_linux_exit8_relation_checked=True,
                          whole_static_file_and_permissions_bound=True,
                          shared_object_callable=False,
                          live_mapping_observed=False,
                          kernel_loader_or_syscall_proved=False)
        assumptions = list(MULTI_WORD_ASSUMPTIONS if multi_word else ASSUMPTIONS)
        if internal:
            assumptions = [ASSUMPTIONS[0],
                "Control enters the recorded hidden body. RDI names initialized input words (data pointer, length, then u64 arguments). RSI names one writable u64 result slot. No public wrapper is assumed.",
                "Both live caller regions are non-null, nonwrapping, mutually disjoint and separate from the active stack and data. The exclusive initialized mutable loan has length at most 1048576. When nonempty it is live, non-null, nonwrapping and separate from the active stack.",
                *ASSUMPTIONS[2:]]
        elif fragment:
            assumptions = [ASSUMPTIONS[0],
                "Control enters the selected public wrapper at its recorded address in the unmodified linked image. Startup and dynamic symbol lookup are outside the proof.",
                ASSUMPTIONS[3], ASSUMPTIONS[5]]
        if leaf or selfhost_scalar or hia_source_calls:
            assumptions = [ASSUMPTIONS[0],
                "The conforming loader maps the checked closed zero-import ELF with the inspected permissions; no external call semantics are assumed.",
                ASSUMPTIONS[3], ASSUMPTIONS[5]]
        if static_calls:
            assumptions = [ASSUMPTIONS[3], *binding["binding"]["startup_assumptions"]]
        checker = {"name": "hepta.hia_safe_core.validate_safe_core_artifact",
                   "source_identity": checker_identity, "solver": solver_identity,
                   "producer_reemission_used": False}
        if final_refinement_strategy is not None:
            checker["final_refinement_strategy"] = final_refinement_strategy
            checker["final_partition_limits"] = dict(TERMINAL_PARTITION_LIMITS)
        return {"schema": SCHEMA, "profile": artifact_profile, "ok": status == "smt_validated",
                "status": status, "complete": complete,
                "artifact_input_profile": artifact_profile,
                "validation_mode": "independent_supplied_bytes", "subject": subject,
                "property": ("Selected hidden buffer closure under the internal caller contract: " + ARTIFACT_PROPERTY
                             if internal else "Selected compiler scalar closure only: " + ARTIFACT_PROPERTY if fragment else
                             ARTIFACT_PROPERTY + "; zero-argument static startup composition to Linux exit8"
                             if static_calls else ARTIFACT_PROPERTY),
                "checker": checker, "unproved_obligations": [dict(row) for row in UNPROVED_OBLIGATIONS],
                "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                "core_schema": checked.as_dict()["schema"], "backend_implementation_sha256": None,
                "source_identity": identity, "solver": solver_identity, "image_binding": binding["binding"],
                "function": fn["name"], "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports],
                "model_counts": {**({"maximum_machine_backedges": machine.max_backedges} if internal else {}),
                                 "decoded_instructions": len(machine.code), "symbolic_machine_steps": machine.steps,
                                 "machine_terminal_paths": len(observed), "core_terminal_paths": len(reference),
                                 "maximum_observed_stack_bytes": -machine.minimum_stack_offset},
                "obligations": list(reports), "claims": claims,
                "assumptions": assumptions,
                "limits": dict(_compiler.BUFFER_LIMITS if internal else _compiler.LIMITS if fragment else SCALAR_CALL_LIMITS if scalar_calls else
                               MULTI_WORD_LIMITS if multi_word else LIMITS),
                **({"scalar_call_profile": call_profile} if scalar_calls else {}),
                "elapsed_seconds": time.monotonic() - t.started}

    def check_deadline():
        try:
            t.check_time()
        except SafeCoreRejected as exc:
            raise SafeCoreRejected("validation deadline expired; no completed proof",
                                   validation=report("unknown", complete=False)) from exc

    query_bytes_total = 0

    def prove_query(index, name, violation, expected, query_assumptions, *,
                    output_rows, aggregate=None, details=None):
        nonlocal query_bytes_total
        check_deadline()
        solver = z.Solver(ctx=t.ctx)
        solver_timeout_ms = max(1, int((t.deadline - time.monotonic()) * 1000))
        solver.set(timeout=solver_timeout_ms)
        solver.add(*query_assumptions, violation)
        query_bytes = (solver.sexpr() + "\n(check-sat)\n").encode()
        require(len(query_bytes) <= 16 * 1024 * 1024, "SMT query byte budget exceeded")
        if final_refinement_strategy is not None:
            if len(query_bytes) > TERMINAL_PARTITION_LIMITS["aggregate_query_bytes"] - query_bytes_total:
                raise SafeCoreRejected("partition aggregate SMT query byte budget exceeded",
                                       validation=report("unknown", complete=False))
        query_bytes_total += len(query_bytes)
        query_hash = sha256(query_bytes).hexdigest()
        filename = f"{index:02d}-{name}.smt2"
        if retained is not None:
            with (retained / filename).open("xb") as stream:
                stream.write(query_bytes)
        started = time.monotonic()
        result = str(solver.check())
        elapsed_seconds = time.monotonic() - started
        # Preserve the solver diagnostic before the shared deadline gate can
        # reject the run. This records an UNKNOWN; it does not make it pass.
        reason_unknown = solver.reason_unknown() if result == "unknown" else None
        row = {"name": name, "result": result, "expected": expected,
               "query_sha256": query_hash, "elapsed_seconds": elapsed_seconds,
               "solver_timeout_ms": solver_timeout_ms, "reason_unknown": reason_unknown}
        if details is not None:
            row.update(details)
        output_rows.append(row)
        if aggregate is not None:
            aggregate["completed_subqueries"] = len(output_rows)
            aggregate["elapsed_solver_seconds"] += elapsed_seconds
            if result != expected:
                aggregate.update(result=result, failed_subobligation=name,
                                 reason_unknown=reason_unknown)
        if retained is not None:
            row["query_file"] = filename
            (retained / (filename + ".result.json")).write_text(json.dumps(row, indent=2) + "\n")
        check_deadline()
        if result != expected:
            counterexample = None
            if result == "sat":
                model = solver.model()
                counterexample = {"abi_words": [model.eval(v, model_completion=True).as_long() for v in t.words],
                                  "initial_rsp": model.eval(machine.sp, model_completion=True).as_long(),
                                  "obligation": name}
                if static_calls and index >= len(ARTIFACT_OBLIGATIONS):
                    counterexample.update({symbol: model.eval(z.BitVec(symbol, 64, ctx=t.ctx),
                                                              model_completion=True).as_long()
                                           for symbol in ("static_initial_rsp", "static_callee_result_rax")})
            raise SafeCoreRejected(name + ": " + result + (" (" + reason_unknown + ")" if result == "unknown" else ""),
                                   counterexample=counterexample,
                                   validation=report("refuted" if counterexample is not None else "unknown", complete=False))

    for index, (name, violation, expected) in enumerate(obligations):
        if final_refinement_strategy is not None and index == 4:
            # The original five obligation names and all first four formulas
            # remain unchanged. Only the final refinement proof is decomposed.
            # The complete actual outcome lists from BOTH models are bound;
            # no hand-written Core guard can omit a machine abort/fault path.
            aggregate = {"name": name, "result": "unknown", "expected": expected,
                         "strategy": final_refinement_strategy, "complete": False,
                         "completed_subqueries": 0, "elapsed_solver_seconds": 0.0,
                         "subobligations": []}
            reports.append(aggregate)
            try:
                plan = build_terminal_partition_plan(t, reference, observed, check_time=check_deadline)
            except PartitionUnsupported as exc:
                aggregate["unsupported_reason"] = str(exc)
                raise SafeCoreRejected("terminal partition unsupported: " + str(exc),
                                       validation=report("unknown", complete=False)) from exc
            aggregate["partition"] = plan.metadata()
            for query in plan.queries:
                prove_query(index, query.name, query.violation, "unsat",
                            [*assumptions, query.guard], output_rows=aggregate["subobligations"],
                            aggregate=aggregate,
                            details={"parent_obligation": name, "core_path": query.core_path,
                                     "machine_path": query.machine_path})
            # No time budget resets: plan construction, all structural and
            # per-cell queries, retention and final identity checks share t.
            check_deadline()
            aggregate.update(result="unsat", complete=True)
        else:
            prove_query(index, name, violation, expected,
                        [startup_domain] if static_calls and index >= len(ARTIFACT_OBLIGATIONS) else assumptions,
                        output_rows=reports)
    require(identity == _checker_source_identity() and solver_identity == _solver_identity(z),
            "checker or solver source changed during validation")
    check_deadline()
    return report("smt_validated", complete=True)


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
            "status": "smt_validated_not_executed", "claims": dict(report["claims"])}
