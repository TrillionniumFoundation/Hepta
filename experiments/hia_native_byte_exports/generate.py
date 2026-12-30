"""Author a wide HIA compiler with opt-in borrowed SysV byte exports."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("compiler source context changed: " + old[:54])
    return text.replace(old, new)


def frame(code):
    # [3001344,3145728) is unused by the wide compiler. At 3001344
    # keep the requested extent (zero selects the entire existing API).
    code = once(code, "    put(w, 432, 1)\n", """    put(w, 3001344, 0)
    if length(s) >= 8:
        if byte(s, 0) == 72 and byte(s, 1) == 66 and byte(s, 2) == 69 and byte(s, 3) == 49:
            extent = load_word(s, 0) >> 32
            if extent == 0 or extent > 1048576:
                return 4294967295
            put(w, 3001344, extent)
    put(w, 432, 1)
""")
    code = once(code, """        store(w, 48, phase)
        next_token(s, w)
        expect(s, w, 300)""", """        store(w, 48, phase)
        if get(w, 3001344) != 0:
            state_put32(w, 0, 8)
            next_token(s, w)
            read_exports(s, w)
            if get(w, 640) != 1 or state_get32(w, 40) != 0:
                return 4294967295
        else:
            next_token(s, w)
        expect(s, w, 300)""")
    code = once(code, """        expect(s, w, 10)
        read_exports(s, w)""", """        expect(s, w, 10)
        if get(w, 3001344) == 0:
            read_exports(s, w)
        else:
            if byte(w, 232) != 1 or state_get32(w, 8) == 397:
                return 4294967295""")
    return once(code, """        j = 0
        while j < get(w, fb + 24):
            if scalar_type(get(w, fb + 48 + j * 8)) == 0 or get(w, fb + 48 + j * 8) == 16:
                return fail(w, 68)
            j = j + 1""", """        j = 0
        ranges = 0
        while j < get(w, fb + 24):
            kind = get(w, fb + 48 + j * 8)
            if kind == 6 or kind == 7:
                ranges = ranges + 1
                if get(w, 3001344) == 0 or ranges > 8 or get(w, fb + 184) != 1 or get(w, fb + 32) != 3:
                    return fail(w, 68)
            else:
                if scalar_type(kind) == 0 or kind == 16:
                    return fail(w, 68)
            j = j + 1""")


# Public byte ABI. Error paths return before the Core call. Each failure
# sequence is MOVABS RAX, status<<32, LEAVE, RET (12 bytes).
GUARDS = """
def byte_reject(o:mutbuf, w:mutbuf, status:u64) -> u64:
    emit_bytes(o, w, 0xb848, 2)
    emit8(o, w, status << 32)
    emit_bytes(o, w, 0xc3c9, 2)
    return 0

def byte_range(o:mutbuf, w:mutbuf, disp:u64) -> u64:
    mem(o, w, 139, 1, 5, disp + 8)
    # cmp rcx,extent and jbe ok
    emit_bytes(o, w, 0xf98148, 3)
    emit4(o, w, get(w, 3001344))
    emit_bytes(o, w, 0x0c76, 2)
    byte_reject(o, w, 1)
    # test rcx,rcx and jz done (+41)
    emit_bytes(o, w, 0x2974c98548, 5)
    mem(o, w, 139, 0, 5, disp)
    # test rax,rax and jnz ok
    emit_bytes(o, w, 0x0c75c08548, 5)
    byte_reject(o, w, 2)
    # add rax,rcx and jnc ok
    emit_bytes(o, w, 0x0c73c80148, 5)
    byte_reject(o, w, 3)
    return 0

def byte_pair(o:mutbuf, w:mutbuf, a:u64, b:u64) -> u64:
    # Empty ranges are disjoint. Both ends already fit.
    mem(o, w, 139, 1, 5, a + 8)
    emit_bytes(o, w, 0x3d74c98548, 5)
    mem(o, w, 139, 2, 5, b + 8)
    emit_bytes(o, w, 0x3174d28548, 5)
    # a.end <= b.start
    mem(o, w, 139, 0, 5, a)
    emit_bytes(o, w, 0xc80148, 3)
    mem(o, w, 139, 1, 5, b)
    emit_bytes(o, w, 0x1b76c83948, 5)
    # b.end <= a.start
    emit_bytes(o, w, 0xd10148, 3)
    mem(o, w, 139, 0, 5, a)
    emit_bytes(o, w, 0x0c76c13948, 5)
    byte_reject(o, w, 4)
    return 0

def byte_guards(o:mutbuf, w:mutbuf, fb:u64, base:u64) -> u64:
    n = get(w, fb + 24)
    i = 0
    while i < n:
        k = get(w, fb + 48 + i * 8)
        if k == 6 or k == 7:
            byte_range(o, w, base + i * 16)
        i = i + 1
    i = 0
    while i < n:
        left = get(w, fb + 48 + i * 8)
        if left == 6 or left == 7:
            j = i + 1
            while j < n:
                right = get(w, fb + 48 + j * 8)
                if (right == 6 or right == 7) and (left == 7 or right == 7):
                    byte_pair(o, w, base + i * 16, base + j * 16)
                j = j + 1
        i = i + 1
    return 0
"""


def capture(code):
    start = code.index("def export_wrapper(")
    first = code.index("        if i == 0:", start)
    end = code.index("        normalize(o, w, get(w, fb + 48 + i * 8))", first)
    # Share the existing register and stack capture. A loan consumes two
    # external ABI words, but exactly one 16-byte internal argument slot.
    grab = "\ndef capture_word(o:mutbuf, w:mutbuf, i:u64) -> u64:\n"
    grab += "\n".join(line[4:] for line in code[first:end].splitlines())+"\n    return 0\n"
    code = code[:first] + "        capture_word(o, w, word)\n" + code[end:]
    code = once(code, """    emit4(o, w, frame_size)
    i = 0
    while i < count:
        capture_word""", """    emit4(o, w, frame_size)
    i = 0
    word = 0
    while i < count:
        capture_word""")
    code = once(code, """        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        i = i + 1
    mem(o, w, 141, 7, 5, 0 - frame_size)""", """        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        kind = get(w, fb + 48 + i * 8)
        word = word + 1
        if kind == 6 or kind == 7:
            capture_word(o, w, word)
            mem(o, w, 137, 0, 5, 0 - frame_size + i * 16 + 8)
            word = word + 1
        i = i + 1
    if get(w, 3001344) != 0:
        byte_guards(o, w, fb, 0 - frame_size)
    mem(o, w, 141, 7, 5, 0 - frame_size)""")
    return code + grab + GUARDS


def generate(root):
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as g
    from tools.hia_selfhost_cli import _bytes
    wide = runpy.run_path(str(root/'experiments/hia_wide_direct/generate.py'))
    emitter = runpy.run_path(str(root/'experiments/hia_partition_next/backend.py'))['emit']
    original = g.source_program()
    if sha256(original.encode()).hexdigest() != wide['SOURCE']:
        raise ValueError("unexpected compiler input")
    text = wide['widen'](wide['entry'](original, _bytes))
    output = emitter(g, capture(frame(text)))
    return output.replace(b" selfhost\n", b" selfhost_exec\n", 1)


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
