"""Author the explicit unsigned checked-shift native proof coordinator.

The old coordinator is an immutable complete input.  Only the reachable shared
transport, observation, obligation and canonicalization functions are retained,
with their complete typed bodies unchanged.  A new entry admits only HIAPRF04,
profile 7 and HIAPSU04; it never widens the legacy verifier's profile mapping.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_safe_core_elf_inventory_native import REFUSAL_IDS
from tools.generate_hia_artifact_publication import document as compile_document
from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS

ROOT = Path(__file__).resolve().parents[1]
LEGACY_PATH = "examples/hia_bootstrap/supplied_safe_core_proof.hepta"
LEGACY_SHA256 = "63b34549ea1c5a1125bc596fd5970c72c7391fb85c981f512c317f7d7c1e1d3b"
OUTPUT_PATH = "examples/hia_bootstrap/supplied_checked_shift_proof.hepta"
PROFILE = 7
REQUEST_MAGIC = int.from_bytes(b"HIAPRF04", "little")
SUBJECT_MAGIC = int.from_bytes(b"HIAPSU04", "little")
RECEIPT_MAGIC = int.from_bytes(b"HIAPRR04", "little")
FAILURE_MAGIC = int.from_bytes(b"HIAPRX04", "little")
MODE_MAGIC = int.from_bytes(b"HIAFPM04", "little")
MODE_SLOT, LAST_CLOCK_SLOT = 1040, 1048
OBJECT_TEXT_OFFSET_SLOT = 1064
OBJECT_ELF_IDENT = int.from_bytes(b"\x7fELF\x02\x01\x01\x00", "little")
OBJECT_TEXT_NAME = int.from_bytes(b".text\x00", "little")
OBJECT_SECTION_LIMIT = 64
REGISTER_MODE_SLOT, REGISTER_DEPTH_SLOT = 1024, 1032
TYPED_REQUEST_SLOT, SIMD_ISA_SLOT = 256, 264
UNSIGNED_SHIFT_FLAG = 1
REQUEST_HEAD, RECEIPT_HEAD = 48, 464
FILE_LIMIT, INPUT_LIMIT = 8 << 20, 48 + 3 * (8 << 20)
INPUT_CAP, OUTPUT_LIMIT, WORK_OFFSET, WORK_LIMIT = 25169920, 1 << 21, 27267072, 1 << 20
HEADER, SUBJECT, BINDING, MACHINE = 4096, 8192, 147456, 221184
OBSERVATION, FRAME, OBLIGATION, DIGEST, DIGEST_WORK = 245760, 270336, 458752, 704512, 708608
SUBJECT_HEADER, SUBJECT_CAP, NAME_LIMIT = 320, 131392, 256
BIND_CAP, MACHINE_CAP, OBLIGATION_CAP, PROJECTION_OUTPUT = 65704, 10296, 221184, 10808
BIND_DIAGNOSTIC_REPLY = int.from_bytes(b"HIAEBNX1", "little")
BIND_REPLY = int.from_bytes(b"HIAEBNR1", "little")
MACHINE_MAGIC = int.from_bytes(b"HIAMOP01", "little")
OBLIGATION_REPLY = int.from_bytes(b"HIAPROR1", "little")
SAT, UNSAT = 1, 2
DEADLINE, OUTSIDE_PROFILE, INCOMPLETE = 3, 4, 5
BAD_CLOCK, CHILD_FAILURE = 1, 2
MAX_U64, MAX_SECONDS = (1 << 64) - 1, ((1 << 64) - 1) // 1000000000
LOADER_SECTION_REFUSAL = REFUSAL_IDS["loader_section_unreviewed"]

# These are fixed identities inside the complete SHA-bound retained program.
# Their typed signatures, complete call closure and complete bodies are checked
# before composing the new entry.  No generic or cross-version alias is added.
STUB_BINDINGS = {
    "digest_inputs": "f3", "bind_export": "f5", "join_observations": "f19",
    "first_obligation": "f20", "send_obligation": "f21", "canonical_wire": "f24",
    "dispatch": "f26", "copy_output": "f27", "now": "f28",
    "uint": "f72", "get": "f73", "put": "f75",
}
RETAINED_NAMES = (
    "f3", "f5", "f19", "f20", "f21", "f24", "f26", "f27", "f28", "f43",
    "f72", "f73", "f74", "f75", "f76", "f77", "f78", "f79", "f80", "f81",
    "f82", "f83", "f84", "f85", "f86", "f87", "f88", "f89", "f90", "f91",
    "f92", "f93", "f94", "f95", "f96",
)

SOURCE = '''

def prove(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 33554432 and length(o) == 16777216:
        put(w, 48, 262144)
        put(w, 56, 64)
        return canonical_wire(s, o, w)
    if length(o) != OUTPUT_LIMIT or length(w) != WORK_LIMIT:
        return 0
    phase = get(w, 0)
    if phase == 0:
        return admit(s, w)
    if get(w, MODE_SLOT) != MODE_MAGIC or get(w, 160) != PROFILE or get(w, TYPED_REQUEST_SLOT) != 1:
        return 0
    if get(w, REGISTER_MODE_SLOT) != 1 or get(w, SIMD_ISA_SLOT) != 0:
        return 0
    if valid_clock(w) == 0 or now(w) < get(w, LAST_CLOCK_SLOT):
        return failure(o, w, phase, INCOMPLETE, BAD_CLOCK)
    clock = now(w)
    put(w, LAST_CLOCK_SLOT, clock)
    if clock >= get(w, 128):
        return failure(o, w, phase, DEADLINE, 0)
    if get(w, 72) != 0:
        return failure(o, w, phase, INCOMPLETE, CHILD_FAILURE)
    result = proof_step(s, o, w, phase)
    if result != 0:
        return result
    return failure(o, w, phase, INCOMPLETE, 0)

def proof_step(s:readbuf, o:mutbuf, w:mutbuf, phase:u64) -> u64:
    if phase <= 3:
        return digest_inputs(o, w, phase)
    if phase == 4:
        return bind_subject(o, w)
    if phase == 5:
        return digest_text(s, o, w)
    if phase == 6:
        return observe_machine(o, w)
    if phase == 7:
        return join_observations(w)
    if phase == 8:
        return first_obligation(w)
    if phase == 9:
        return receive_obligation(o, w)
    if phase == 10:
        end = get(w, 224)
        span = get(w, 248)
        obj = get(w, 144)
        if get(w, 64) != 32 or end > length(o) - 72:
            return 0
        start = get(w, OBJECT_TEXT_OFFSET_SLOT)
        if start < 64 or start > obj or span == 0 or span > obj - start:
            return 0
        if object_text_offset(s, REQUEST_HEAD + get(w, 136), obj, span) != start:
            return 0
        put(o, end, get(w, 152))
        copy_output(o, w, DIGEST, end + 40, 32)
        return dispatch(w, 11, 6, REQUEST_HEAD + get(w, 136) + start, span, DIGEST, 32, DIGEST_WORK, 1088)
    if phase == 11:
        end = get(w, 224)
        if get(w, 64) != 32 or end > length(o) - 72:
            return 0
        copy_output(o, w, DIGEST, end + 8, 32)
        return end + 72
    return 0

def valid_clock(w:mutbuf) -> u64:
    seconds = get(w, 112)
    nanos = get(w, 120)
    if nanos >= 1000000000 or seconds > MAX_SECONDS:
        return 0
    if seconds * 1000000000 > MAX_U64 - nanos:
        return 0
    return 1

def admit(s:readbuf, w:mutbuf) -> u64:
    if length(s) < REQUEST_HEAD or length(s) > INPUT_LIMIT:
        return 0
    if uint(s, 0, 8) != REQUEST_MAGIC or uint(s, 8, 8) != PROFILE:
        return 0
    budget = uint(s, 16, 8)
    core = uint(s, 24, 8)
    obj = uint(s, 32, 8)
    final = uint(s, 40, 8)
    if budget < 100 or budget > 60000:
        return 0
    if core == 0 or core > FILE_LIMIT or obj < 64 or obj > FILE_LIMIT or final < 64 or final > FILE_LIMIT:
        return 0
    if length(s) != REQUEST_HEAD + core + obj + final or valid_clock(w) == 0:
        return 0
    clock = now(w)
    span = budget * 1000000
    if clock > MAX_U64 - span:
        return 0
    put(w, 128, clock + span)
    put(w, 136, core)
    put(w, 144, obj)
    put(w, 152, final)
    put(w, 160, PROFILE)
    put(w, TYPED_REQUEST_SLOT, 1)
    put(w, REGISTER_MODE_SLOT, 1)
    put(w, SIMD_ISA_SLOT, 0)
    put(w, MODE_SLOT, MODE_MAGIC)
    put(w, LAST_CLOCK_SLOT, clock)
    return dispatch(w, 1, 6, REQUEST_HEAD, core, DIGEST, 32, DIGEST_WORK, 1088)

def bind_subject(o:mutbuf, w:mutbuf) -> u64:
    size = get(w, 64)
    if size < SUBJECT_HEADER + 40 or size > SUBJECT_CAP or get(w, SUBJECT) != SUBJECT_MAGIC:
        return 0
    if get(w, SUBJECT + 16) != PROFILE or get(w, 160) != PROFILE:
        return 0
    arguments = get(w, SUBJECT + 8)
    paths = get(w, SUBJECT + 24)
    graph = get(w, SUBJECT + 32)
    name = get(w, SUBJECT + 40)
    if arguments > 6 or paths == 0 or paths > 1024 or name == 0 or name > NAME_LIMIT:
        return 0
    if graph != size - SUBJECT_HEADER or get(w, SUBJECT + 48) != 0 or get(w, SUBJECT + 56) != 0:
        return 0
    put(w, 168, graph)
    put(w, 176, arguments)
    put(w, 184, paths)
    return bind_export(o, w, SUBJECT + 64, name)

def digest_text(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    size = get(w, 64)
    if size == 40 and get(w, BINDING) == BIND_DIAGNOSTIC_REPLY:
        if get(w, BINDING + 8) == 2 and get(w, BINDING + 16) == LOADER_SECTION_REFUSAL and get(w, BINDING + 24) == 0 and get(w, BINDING + 32) == 0:
            return failure(o, w, 5, OUTSIDE_PROFILE, LOADER_SECTION_REFUSAL)
        return 0
    if size < 136 or size > BIND_CAP or get(w, BINDING) != BIND_REPLY:
        return 0
    span = get(w, BINDING + 24)
    offset = get(w, BINDING + 8)
    final = get(w, 152)
    if offset > final or span == 0 or span > final - offset:
        return 0
    object_start = object_text_offset(s, REQUEST_HEAD + get(w, 136), get(w, 144), span)
    if object_start == 0:
        return 0
    put(w, OBJECT_TEXT_OFFSET_SLOT, object_start)
    put(w, 192, size)
    put(w, 240, offset)
    put(w, 248, span)
    final_start = REQUEST_HEAD + get(w, 136) + get(w, 144)
    return dispatch(w, 6, 6, final_start + offset, span, DIGEST, 32, DIGEST_WORK, 1088)

def object_text_offset(s:readbuf, base:u64, obj:u64, span:u64) -> u64:
    if base > length(s) or obj < 64 or obj > length(s) - base or span == 0:
        return 0
    if uint(s, base, 8) != OBJECT_ELF_IDENT or uint(s, base + 8, 8) != 0:
        return 0
    if uint(s, base + 16, 2) != 1 or uint(s, base + 18, 2) != 62 or uint(s, base + 20, 4) != 1:
        return 0
    if uint(s, base + 52, 2) != 64 or uint(s, base + 58, 2) != 64:
        return 0
    table = uint(s, base + 40, 8)
    count = uint(s, base + 60, 2)
    names_index = uint(s, base + 62, 2)
    if count == 0 or count > OBJECT_SECTION_LIMIT or names_index == 0 or names_index >= count:
        return 0
    if table > obj or count > ((obj - table) >> 6):
        return 0
    strings = base + table + names_index * 64
    if uint(s, strings + 4, 4) != 3:
        return 0
    names = uint(s, strings + 24, 8)
    names_size = uint(s, strings + 32, 8)
    if names > obj or names_size < 6 or names_size > obj - names:
        return 0
    index = 0
    found = 0
    while index < count:
        row = base + table + index * 64
        name = uint(s, row, 4)
        if name >= names_size:
            return 0
        if names_size - name >= 6 and uint(s, base + names + name, 6) == OBJECT_TEXT_NAME:
            if found != 0 or uint(s, row + 4, 4) != 1 or uint(s, row + 8, 8) != 6 or uint(s, row + 16, 8) != 0:
                return 0
            start = uint(s, row + 24, 8)
            extent = uint(s, row + 32, 8)
            if start < 64 or start > obj or extent != span or extent > obj - start:
                return 0
            found = start
        index = index + 1
    return found

def observe_machine(o:mutbuf, w:mutbuf) -> u64:
    if get(w, 64) != 32:
        return 0
    copy_output(o, w, DIGEST, 176, 32)
    put(w, HEADER, MACHINE_MAGIC)
    put(w, HEADER + 8, get(w, 176))
    put(w, HEADER + 16, UNSIGNED_SHIFT_FLAG)
    return dispatch(w, 7, 3, WORK_OFFSET + HEADER, 24, MACHINE, MACHINE_CAP + 16,
                    WORK_OFFSET + BINDING, get(w, 192))

def receive_obligation(o:mutbuf, w:mutbuf) -> u64:
    size = get(w, 64)
    role = get(w, 216)
    if role > 4 or size < 120 or size > OBLIGATION_CAP or get(w, OBLIGATION) != OBLIGATION_REPLY:
        return 0
    if get(w, OBLIGATION + 8) != role:
        return 0
    expected = choose(role == 0, SAT, UNSAT)
    observed = get(w, OBLIGATION + 16)
    if observed != expected and (role < 3 or observed != SAT):
        return 0
    formula = get(w, OBLIGATION + 48)
    witness = get(w, OBLIGATION + 56)
    table = get(w, OBLIGATION + 64)
    if formula > size - 80 or witness > size - 80 - formula or table != size - 80 - formula - witness:
        return 0
    cursor = get(w, 224)
    if cursor < RECEIPT_HEAD or cursor > length(o) - 8 or size > length(o) - cursor - 8:
        return 0
    put(o, cursor, size)
    copy_output(o, w, OBLIGATION, cursor + 8, size)
    put(w, 224, cursor + 8 + size)
    if role == 4 or observed != expected:
        return finish(o, w, role, observed == expected)
    put(w, 216, role + 1)
    return send_obligation(w)

def finish(o:mutbuf, w:mutbuf, role:u64, exact:bool) -> u64:
    put(o, 0, RECEIPT_MAGIC)
    put(o, 8, choose(exact, 1, 2))
    put(o, 16, PROFILE)
    put(o, 24, get(w, 176))
    put(o, 32, get(w, 184))
    put(o, 40, role + 1)
    put(o, 48, get(w, 240))
    put(o, 56, get(w, 248))
    put(o, 72, get(w, REGISTER_DEPTH_SLOT))
    if exact and role == 4:
        return dispatch(w, 10, 7, REQUEST_HEAD, get(w, 136), DIGEST, 32, DIGEST_WORK, 1088)
    return get(w, 224)

def failure(o:mutbuf, w:mutbuf, phase:u64, status:u64, reason:u64) -> u64:
    if get(w, TYPED_REQUEST_SLOT) != 1 or phase < 4:
        return 0
    put(o, 0, FAILURE_MAGIC)
    put(o, 8, status)
    put(o, 16, PROFILE)
    put(o, 24, phase)
    put(o, 32, reason)
    at = 40
    while at < 80:
        put(o, at, 0)
        at = at + 8
    at = 176
    while at < RECEIPT_HEAD:
        put(o, at, 0)
        at = at + 8
    return RECEIPT_HEAD

'''

STUB_SOURCE = '''

def digest_inputs(o:mutbuf, w:mutbuf, phase:u64) -> u64:
    return 0
def bind_export(o:mutbuf, w:mutbuf, symbol:u64, name:u64) -> u64:
    return 0
def join_observations(w:mutbuf) -> u64:
    return 0
def first_obligation(w:mutbuf) -> u64:
    return 0
def send_obligation(w:mutbuf) -> u64:
    return 0
def canonical_wire(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return 0
def dispatch(w:mutbuf, phase:u64, role:u64, source:u64, size:u64, output:u64, capacity:u64, extra:u64, extent:u64) -> u64:
    return 0
def copy_output(o:mutbuf, w:mutbuf, source:u64, target:u64, size:u64) -> u64:
    return 0
def now(w:mutbuf) -> u64:
    return 0
def uint(s:readbuf, at:u64, size:u64) -> u64:
    return 0
def get(w:mutbuf, at:u64) -> u64:
    return 0
def put(w:mutbuf, at:u64, value:u64) -> u64:
    return 0

'''

def source_program():
    constants = {
        name: value for name, value in globals().items()
        if name.isupper() and type(value) is int
    }
    source = SOURCE + "\n" + STUB_SOURCE
    for name, value in sorted(constants.items(), key=lambda item: -len(item[0])):
        source = re.sub(r"\b" + re.escape(name) + r"\b", str(value), source)
    nodes = ast.parse(source).body
    if any(not isinstance(node, ast.FunctionDef) for node in nodes):
        raise ValueError("the proof source must consist of complete functions")
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError("duplicate proof function")
    return source

def _calls(function):
    return {op["attrs"]["function"] for block in function["blocks"] for op in block["ops"]
            if op["op"] == "call"}

def _signature(function):
    return (tuple(param["type"] for param in function["params"]),
            tuple(function["returns"]), tuple(function["effects"]))

def _replace_calls(function, names):
    result = deepcopy(function)
    for block in result["blocks"]:
        for op in block["ops"]:
            if op["op"] == "call":
                op["attrs"]["function"] = names[op["attrs"]["function"]]
    return result

def _closure(functions, roots):
    found = set(roots)
    while True:
        called = {target for name in found for target in _calls(functions[name])}
        if not called <= functions.keys():
            raise ValueError("the retained proof has an unresolved call")
        if called <= found:
            return found
        found.update(called)

def composition(legacy_source):
    if type(legacy_source) is not bytes or sha256(legacy_source).hexdigest() != LEGACY_SHA256:
        raise ValueError("the complete retained proof coordinator differs")
    legacy = assemble_program(legacy_source).as_dict()
    if legacy["schema"] != "hepta.hia.program.v8" or legacy["module"] != "supplied_safe_core_proof":
        raise ValueError("the retained proof program identity differs")
    originals = {fn["name"]: fn for fn in legacy["functions"]}
    if len(originals) != 97 or set(originals) != {"f" + str(i) for i in range(97)}:
        raise ValueError("the complete retained proof function domain differs")
    retained_names = _closure(originals, set(STUB_BINDINGS.values()))
    if retained_names != set(RETAINED_NAMES) or "f0" in retained_names:
        raise ValueError("the explicit retained transport closure differs")
    source = source_program()
    nodes = ast.parse(source).body
    authored = compile_document(source, "checked_shift_proof_extension")
    if len(nodes) != len(authored["functions"]):
        raise ValueError("the complete source/function relation differs")
    authored_names = {node.name: fn["name"] for node, fn in zip(nodes, authored["functions"])}
    authored_functions = {fn["name"]: fn for fn in authored["functions"]}
    names = {}
    for symbol, retained_name in STUB_BINDINGS.items():
        stub = authored_functions[authored_names[symbol]]
        if _signature(stub) != _signature(originals[retained_name]):
            raise ValueError("the retained typed proof signature differs: " + symbol)
        names[stub["name"]] = retained_name
    retained = [deepcopy(fn) for fn in legacy["functions"] if fn["name"] in retained_names]
    functions = list(retained)
    pending = [fn for fn in authored["functions"] if fn["name"] not in names]
    next_name = 97
    while pending:
        progressed = False
        for fn in list(pending):
            if not _calls(fn) <= names.keys():
                continue
            linked = _replace_calls(fn, names)
            linked["name"] = "f" + str(next_name)
            next_name += 1
            names[fn["name"]] = linked["name"]
            functions.append(linked)
            pending.remove(fn)
            progressed = True
        if not progressed:
            raise ValueError("the new proof functions contain an unresolved or recursive call")
    entry = names[authored_names["prove"]]
    result = {**legacy, "module": "supplied_checked_shift_proof",
              "functions": [next(fn for fn in functions if fn["name"] == entry)] +
                           [fn for fn in functions if fn["name"] != entry]}
    by_name = {fn["name"]: fn for fn in result["functions"]}
    if set(by_name) != _closure(by_name, {entry}):
        raise ValueError("the final proof contains an unbound or unreachable function")
    if [fn for fn in result["functions"] if fn["name"] in retained_names] != retained:
        raise ValueError("composition changed a complete retained proof function")
    counts = (len(result["functions"]), sum(len(fn["blocks"]) for fn in result["functions"]),
              sum(len(block["ops"]) for fn in result["functions"] for block in fn["blocks"]))
    if any(actual > capacity for actual, capacity in zip(
            counts, (MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS))):
        raise ValueError("the new coordinator exceeds the unchanged compiler capacity")
    assemble_program(render_assembly(result).encode())
    relation = {
        "schema": "hepta.hia.checked-shift-native-proof-composition.v1",
        "legacy_sha256": LEGACY_SHA256, "legacy_functions": 97,
        "retained_names": list(RETAINED_NAMES), "new_entry": entry,
        "symbols": {symbol: names[name] for symbol, name in authored_names.items()},
        "counts": dict(zip(("functions", "blocks", "operations"), counts)),
        "profile": PROFILE, "request_magic": "HIAPRF04", "subject_magic": "HIAPSU04",
        "receipt_magic": "HIAPRR04", "failure_magic": "HIAPRX04",
        "unsigned_machine_flags": UNSIGNED_SHIFT_FLAG,
        "object_text_identity": "unique binder-admitted .text section: actual offset and exact span",
        "object_text_offset_assumed": False,
        "legacy_profile_admission_widened": False,
        "native_execution_qualified": False,
        "installed_worker_profile_qualified": False,
    }
    return result, relation

def document(legacy_source):
    return composition(legacy_source)[0]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    document, relation = composition((ROOT / LEGACY_PATH).read_bytes())
    raw = render_assembly(document).encode()
    path = ROOT / OUTPUT_PATH
    if args.check:
        if not path.is_file() or path.read_bytes() != raw:
            raise ValueError("current checked-shift proof differs from its complete author")
    else:
        path.write_bytes(raw)
    print(json.dumps({"path": OUTPUT_PATH, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                      "checked": args.check, "composition": relation}, sort_keys=True))

if __name__ == "__main__":
    main()
