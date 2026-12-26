"""Generate the HIA source-only rebuild coordinator for hia-tools.

The previous generation supplies the compilers, planner and linker. The
coordinator processes a fixed ordered concatenation of complete HIA sources.
A successor is output data for independent verification. Neither the input
nor the intermediate output ever becomes a call target during a rebuild.
"""
from tools.generate_hia_elf_linker import SOURCE as LINK_HELPERS


MIB = 1 << 20
MAXIMUM = 8 * MIB
REQUEST = 4096
RESPONSE = REQUEST + MIB
PACKET = RESPONSE + MIB
STAGING = PACKET + MAXIMUM
STATE = 4096
REBUILD_WORKSPACE = STAGING + STATE + MIB
CLI_HEADER = 176
LARGE_CODE = 542
LARGE_START = LARGE_CODE - CLI_HEADER

# Each slot is a separately checked flat image, except large_entry, which
# is the fixed entry of the large CLI immediately followed by selfhost_large.
SLOTS = (
    "agent_tools", "agent_tools_link", "agent_tools_rebuild", "agent_stdio_dispatch",
    "core_json_frontend", "assembly_v2_frontend", "selfhost", "assembly_core_frontend",
    "primitive_import", "wide_import", "borrowed_import", "record_import", "enum_import",
    "task_import", "selfhost_five", "agent_tools_mcp", "agent_u8_table",
    "scalar_leaf_immediates_native", "agent_affine_leaf",
    "core_admission", "agent_arm_packet", "arm64_scalar_lowering", "arm64_object_container", "large_entry", "selfhost_large",
)
INPUTS = tuple(name for name in SLOTS if name not in ("wide_import", "large_entry"))
V9 = {"selfhost", "selfhost_five", "selfhost_large", "selfhost_exec", "assembly_core_frontend", "assembly_v2_frontend"}
WIDE = {"wide_import", "record_import", "enum_import", "task_import", "selfhost_five"}
STEPS = SLOTS[:-1]


def source_name(target):
    return {"wide_import": "primitive_import", "large_entry": "selfhost_large"}.get(target, target)


def heading(name):
    version = 9 if name in V9 else 8
    return f"hia-asm.v1 hepta.hia.program.v{version} {name}\n".encode()


def check_heading(role, name):
    expected = heading(name)
    text = f"    if index == {role}:\n        if at + {len(expected)} > length(s):\n            return 0\n"
    for i in range(0, len(expected), 8):
        chunk = expected[i:i+8]
        text += f"        if uint(s, at + {i}, {len(chunk)}) != {int.from_bytes(chunk, 'little')}:\n"
        text += "            return 0\n"
    return text + f"        return {len(expected)}\n"


def coordinator(magic):
    n = len(SLOTS)
    frame = 16 + 16*n
    # The writable plan state stores next step, next source byte, packet
    # length and last source start. Staging 0 is the requested span and
    # staging 8 is the last result length written by the fixed ABI adapter.
    body = f"""def rebuild(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0 or length(s) > {MAXIMUM} or length(o) < {STAGING} or length(w) < 32:
        return 0
    index = get(w, 0)
    if index > {len(STEPS)}:
        return 0
    if index == 0:
        put(o, {PACKET}, {magic})
        put(o, {PACKET + 8}, {n})
        put(w, 16, {frame})
    else:
        if accept(o, w, index - 1) == 0:
            return 0
    if index == {len(STEPS)}:
        if get(w, 8) != length(s):
            return 0
        put(o, 0, get(w, 16))
        return 4
    if prepare(s, o, w, index) == 0:
        return 0
    put(w, 0, index + 1)
    if index == {SLOTS.index('large_entry')}:
        return 3
"""
    for role in STEPS:
        if role in WIDE:
            body += f"    if index == {SLOTS.index(role)}:\n        return 2\n"
    body += f"""    return 1

def accept(o:mutbuf, w:mutbuf, index:u64) -> u64:
    size = get(o, 8)
    total = get(w, 16)
    if size == 0 or size > {MIB} or total < {frame} or total > {MAXIMUM}:
        return 0
    base = {PACKET + 16} + index * 16
    put(o, base, index + 1)
    if index == {SLOTS.index('large_entry')}:
        if size <= {LARGE_CODE} or total + size - {CLI_HEADER} > {MAXIMUM}:
            return 0
        if get(o, {RESPONSE}) != 282584257676671 or get(o, {RESPONSE + 96}) != size or get(o, {RESPONSE + 104}) != size:
            return 0
        put(o, base + 8, {LARGE_START})
        put(o, base + 16, index + 2)
        put(o, base + 24, size - {LARGE_CODE})
        move(o, {RESPONSE + CLI_HEADER}, {PACKET} + total, size - {CLI_HEADER})
        put(w, 16, total + size - {CLI_HEADER})
    else:
        if total + size > {MAXIMUM}:
            return 0
        put(o, base + 8, size)
        move(o, {RESPONSE}, {PACKET} + total, size)
        put(w, 16, total + size)
    return 1

def move(o:mutbuf, start:u64, dest:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, dest + i, byte(o, start + i))
        i = i + 1
    return 0

def prepare(s:readbuf, o:mutbuf, w:mutbuf, index:u64) -> u64:
    at = get(w, 8)
    if index == {SLOTS.index('wide_import')}:
        at = get(w, 24)
    if at >= length(s):
        return 0
    off = check(s, at, index)
    if off == 0:
        return 0
    ending = boundary(s, at + off)
    if ending <= at + off or ending - at > {MIB} or byte(s, ending - 1) != 10:
        return 0
    if index == {SLOTS.index('large_entry')}:
        if ending != length(s):
            return 0
        executable(o)
        copy_bytes(s, o, at + off, {REQUEST + len(heading('selfhost_exec'))}, ending - at - off)
        put(o, 0, ending - at - off + {len(heading('selfhost_exec'))})
    else:
        copy_bytes(s, o, at, {REQUEST}, ending - at)
        put(o, 0, ending - at)
    put(w, 8, ending)
    put(w, 24, at)
    return 1

def boundary(s:readbuf, start:u64) -> u64:
    at = start
    while at < length(s):
        if byte(s, at) == 104 and byte(s, at - 1) == 10:
            if at + 8 <= length(s) and uint(s, at, 8) == {int.from_bytes(b'hia-asm.', 'little')}:
                return at
        at = at + 1
    return length(s)

def check(s:readbuf, at:u64, index:u64) -> u64:
"""
    # Split the per-source checks into small functions. Keep each group's
    # exact original order and indices, including the reused source.
    groups = ""
    for base in range(0, len(STEPS), 6):
        stop = min(len(STEPS), base + 6)
        body += f"    if index < {stop}:\n        return group{base}(s, at, index)\n"
        groups += f"\ndef group{base}(s:readbuf, at:u64, index:u64) -> u64:\n"
        for i in range(base, stop):
            groups += check_heading(i, source_name(STEPS[i]))
        groups += "    return 0\n"
    body += "    return 0\n" + groups + "\ndef executable(o:mutbuf) -> u64:\n"
    raw = heading("selfhost_exec")
    for i in range(0, len(raw), 8):
        chunk = raw[i:i+8]
        body += f"    write(o, {REQUEST + i}, {int.from_bytes(chunk, 'little')}, {len(chunk)})\n"
    return body + "    return 0\n" + LINK_HELPERS[LINK_HELPERS.index("\ndef uint("):]


def rebuild_calls(output, stage, emit, word, label, branch, call):
    """The only cross-component ABI here is (readbuf, mutbuf, mutbuf) -> u32.

    HIA builds the schedule, bounds each source, validates the result and
    constructs the link frame. This fixed adapter supplies independent spans
    and calls exactly one of three resident compilers or the resident linker.
    """
    state = stage + STAGING
    scratch = state + STATE

    def request(offset, limit):
        emit("49 8d bc 24")
        word(offset)
        emit("49 8b b4 24")
        word(stage)
        emit("48 85 f6")
        branch("0f 84", "invalid")
        emit("48 81 fe")
        word(limit)
        branch("0f 87", "space")

    def views(dest, size, tmp, capacity):
        emit("49 8d 94 24")
        word(dest)
        emit("b9")
        word(size)
        emit("4d 8d 84 24")
        word(tmp)
        emit("41 b9")
        word(capacity)

    def clear(offset):
        emit("49 8d bc 24")
        word(offset)
        emit("31 c0 b9")
        word(MIB)
        emit("fc f3 aa")

    label("next_source")
    emit("4c 89 e7 4c 89 ee")
    views(stage, STAGING, state, STATE)
    call("agent_tools_rebuild")
    emit("41 89 c6")  # r14d: operation chosen by the previous generation.
    clear(scratch)
    emit("41 83 fe 04")
    branch("0f 84", "link")
    clear(stage + RESPONSE)
    request(stage + REQUEST, MIB)
    views(stage + RESPONSE, MIB, scratch, MIB)
    for i, name in enumerate(("selfhost", "selfhost_five", "selfhost_large"), 1):
        emit(f"41 83 fe {i:02x}")
        branch("0f 85", "skip_" + name)
        call(name)
        branch("e9", "completed")
        label("skip_" + name)
    branch("e9", "invalid")
    label("completed")
    emit("85 c0")
    branch("0f 84", "invalid")
    emit("83 f8 fe")
    branch("0f 84", "space")
    emit("3d")
    word(MIB)
    branch("0f 87", "invalid")
    emit("89 c0 49 89 84 24")
    word(stage + 8)
    branch("e9", "next_source")
    label("link")
    request(stage + PACKET, MAXIMUM)
    views(output, MAXIMUM, scratch, MIB)
    call("agent_tools_link")
    emit("3d")
    word(CLI_HEADER)
    branch("0f 86", "invalid")
