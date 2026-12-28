"""Child for the pinned, locally rebuilt eight-export scalar artifact only."""
import ctypes
import json
import os
from pathlib import Path
import resource
from struct import pack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate import SLOT, digest, readers, require

SHARED = "d3fc95d72f9c05cd54615baa41ed81d935690beb2b97f3c42086b43077048bf0"
SCALAR_SOURCE = "792d3c09f56292d129bd5857e181a8c995c156a67ef3731d7ee2dd0ab574beeb"
SCALAR_CORE = "3b5b96e7d1fec62ba9708bbeea283c478ad4cb779c2833411e6f8eaa79d6b8f4"
VALUES = sorted(set(range(513)) | {(1 << n) + d for n in range(10, 64) for d in (-1, 0, 1)}
                | {0xffffffffffffffff, 0xaaaaaaaaaaaaaaaa, 0x5555555555555555})


def probe(root):
    _, obj = readers(root)
    from hepta.elf_shared_abi import ELFSharedABIRejected, inspect_owned_shared_elf
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.native_mapping_identity import verify_loaded_symbols

    original = obj.read(Path("slot-to-scalar.o"), obj.OBJECT)
    layout = obj.layout(original, obj.read(Path(SLOT), obj.FLAT))
    shared = obj.read(Path("scalar.so"), SHARED)
    abi = inspect_owned_shared_elf(shared, tuple(obj.EXPORTS))
    require(abi["unresolved_imports"] == [] and abi["dynamic_exports"] == obj.EXPORTS, "scalar ABI")
    try:
        inspect_owned_shared_elf(shared, ("f0", *obj.EXPORTS))
    except ELFSharedABIRejected as error:
        require("symbols differ from source" in str(error), "unexpected ABI refusal")
    else:
        raise ValueError("scalar library accepted with a compiler entry")
    core = assemble_program(obj.read(Path("slot-to-scalar.input.bin"), SCALAR_SOURCE))
    require(core.sha256 == SCALAR_CORE, "explicit scalar Core")
    machine = _Machine(core, 1_000_000, 0, None, 8)
    text = original[64:64 + layout["worker"]["text_bytes"]]
    require(shared.count(text) == 1, "linked text")
    start = shared.index(text) + layout["identity"]["body_bytes"]
    fd, seals = _sealed_executable(shared)
    try:
        library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        entries = {name: getattr(library, name) for name in obj.EXPORTS}
        mapping = verify_loaded_symbols(fd, entries)
        rows = {}
        for i, (name, entry) in enumerate(entries.items()):
            row = mapping["symbols"][name]
            require(row["file_offset"] == start + i * layout["worker"]["each_wrapper_bytes"],
                    "resolved entry offset")
            entry.argtypes, entry.restype = [ctypes.c_uint64], ctypes.c_uint64
            observed = bytearray()
            for word in VALUES:
                expected, = machine.invoke(machine.functions[name], [word])
                answer = entry(word)
                require(expected == answer, "VM/host disagreement at " + name)
                observed.extend(pack("<QQ", word, answer))
            rows[name] = {"cases": len(VALUES), "u64_pairs_sha256": digest(observed), **row}
        require(mapping == verify_loaded_symbols(fd, entries), "changed mapping")
    finally:
        os.close(fd)
    return {"shared_sha256": SHARED, "input_object_sha256": obj.OBJECT,
            "native_calls": len(rows) * len(VALUES), "vm_steps": machine.steps, "exports": rows,
            "sealed_descriptor_verified_before_and_after": True, "seals": seals,
            "f0_exported": False, "vm_disagreements": 0}


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (384 << 20, 384 << 20))
    print(json.dumps(probe(Path(sys.argv[1])), sort_keys=True))
