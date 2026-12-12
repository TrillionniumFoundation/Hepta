"""Independent closed ELF binding for a finite selfhost scalar body/wrapper.

The one public symbol covers the wrapper suffix; its one direct call targets
the unsymbolized body at text offset zero. All bytes are decoded independently,
both regions end in RET. The original v1 admits no other branches/calls;
the separate current v2 binds one exact capability-guard branch/trap prelude.
Neither profile admits imports or additional calls.
Producer metadata and previous receipts are not inputs to this binding.
"""
from __future__ import annotations

from .hia_safe_core_elf import require
from .hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact
from .hia_safe_core_x64 import decode

SELFHOST_SCALAR_LAYOUT = "hia.safe-core.pure-u8-selfhost-scalar.elf.x86_64.v1"
SELFHOST_CURRENT_SCALAR_LAYOUT = "hia.safe-core.pure-u8-selfhost-scalar.capability-guard.elf.x86_64.v2"


def bind_selfhost_scalar_artifact(object_bytes, final_bytes, export):
    """Bind one whole zero-import image and its exact internal call boundary."""
    bound = _bind_zero_import_scalar_artifact(object_bytes, final_bytes, export,
        layout=SELFHOST_SCALAR_LAYOUT, internal_prefix=True)
    code = decode(bound["text"], selfhost_scalar_forms=True)
    entry = bound["entry"]
    require(0 in code and entry in code, "body and wrapper must begin at exact instructions")
    body = [(pc, op) for pc, op in code.items() if pc < entry]
    wrapper = [(pc, op) for pc, op in code.items() if pc >= entry]
    require(body and wrapper and body[-1][0] + body[-1][1].size == entry and
            body[-1][1].op == wrapper[-1][1].op == "ret",
            "body/wrapper must exactly partition text and each end in RET")
    require(sum(op.op == "ret" for op in code.values()) == 2 and
            not any(op.op in {"jmp", "jcc", "ud2"} for op in code.values()),
            "selfhost scalar layout has unreviewed exits or branches")
    calls = {pc: op.args[0] for pc, op in code.items() if op.op == "call"}
    require(len(calls) == 1 and all(pc >= entry and target == 0 for pc, target in calls.items()),
            "wrapper must make exactly one direct call to the text-prefix body")
    bound["calls"] = calls
    bound["binding"].update(internal_body_range=[0, entry],
        public_wrapper_range=[entry, len(bound["text"])],
        internal_calls=[{"offset": pc, "target": target} for pc, target in calls.items()],
        instruction_profile="selfhost-scalar-exact-stack-probe-and-rax-mask.v1")
    return bound


def bind_current_selfhost_scalar_artifact(object_bytes, final_bytes, export):
    """Select the separate current capability-guard ABI; retain v1 unchanged.

    The guarded body has one exact TEST/JE/CMP/JAE/UD2/SUB prelude. The
    wrapper supplies the original capability word and has one exact call to
    that body. Every instruction, including both guard paths, remains part
    of the independent machine proof; a matching shape never discharges it.
    """
    bound = _bind_zero_import_scalar_artifact(object_bytes, final_bytes, export,
        layout=SELFHOST_CURRENT_SCALAR_LAYOUT, internal_prefix=True)
    text, entry = bound["text"], bound["entry"]
    require(37 <= entry < len(text), "current scalar body lacks its complete guarded frame")
    threshold = int.from_bytes(text[11:15], "little")
    guard = (bytes.fromhex("f7c2ff01000074094881fa") + text[11:15]
             + bytes.fromhex("73020f0b4881ea") + text[11:15])
    require(text[:26] == guard and text[26:33] == bytes.fromhex("554889e54881ec"),
            "current scalar complete capability guard or frame prefix differs")
    frame = int.from_bytes(text[33:37], "little")
    require(0 < frame <= 16384 and frame % 16 == 0
            and threshold == ((frame + 16) << 9) + 1,
            "current scalar guard does not name its complete frame budget")
    wrapper = bytes.fromhex("554889e54881ec500000004889f84825ff000000488945b0488d7db0488d75c0ba000100c0")
    call = entry + len(wrapper)
    wrapper += b"\xe8" + (-(call + 5)).to_bytes(4, "little", signed=True)
    wrapper += bytes.fromhex("488b45c04825ff000000c9c3")
    require(text[entry:] == wrapper,
            "current scalar complete capability-word wrapper differs")
    code = decode(text, selfhost_capability_forms=True)
    require(0 in code and entry in code and call in code,
            "current scalar partition is not at exact instruction boundaries")
    body = [(pc, op) for pc, op in code.items() if pc < entry]
    tail = [(pc, op) for pc, op in code.items() if pc >= entry]
    require(body and tail and body[-1][0] + body[-1][1].size == entry
            and body[-1][1].op == tail[-1][1].op == "ret"
            and sum(op.op == "ret" for op in code.values()) == 2,
            "current scalar body/wrapper do not exactly partition complete text")
    branches = {pc: (op.op, op.args) for pc, op in code.items()
                if op.op in {"jmp", "jcc", "ud2"}}
    require(branches == {6: ("jcc", (4, 17)), 15: ("jcc", (3, 19)), 17: ("ud2", ())},
            "current scalar guard is not the sole complete branch/trap domain")
    calls = {pc: op.args[0] for pc, op in code.items() if op.op == "call"}
    require(calls == {call: 0}, "current scalar wrapper has a different internal call")
    bound["calls"] = calls
    bound["binding"].update(internal_body_range=[0, entry],
        public_wrapper_range=[entry, len(text)], internal_calls=[{"offset": call, "target": 0}],
        instruction_profile="selfhost-scalar-capability-guard-disp8.v2",
        capability_guard={"bytes": 26, "frame_bytes": frame, "threshold": threshold,
                          "wrapper_word": 0xc0000100, "proved_by_shape": False})
    return bound


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
