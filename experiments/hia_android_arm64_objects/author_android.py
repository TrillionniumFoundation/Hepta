# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate two HIA programs for the fixed Android ARM64 comparison."""
from hashlib import sha256
from pathlib import Path
import sys


def verify(path, pin):
    if sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError(path.name)


MAIN = """
def main(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 8 or n > 1048576 or length(o) != 14680064 or length(w) != 6291456:
        return INVALID
    base = 2097152
    count = compile(s, o, w, 0, n, base)
    if count <= 8192 or count > 1048576:
        return INVALID
    if load_word(w,base) != 0x10102464c457f or load_word(w,base+24) != 0x4000f0:
        return INVALID
    end = load_word(w,base+96)
    if end < 8208 or end > count or (end & 3) != 0:
        return INVALID
    if load_word(w,base+104) != end or load_word(w,base+128) != count:
        return INVALID
    p = 8192
    while p < end:
        if (load_word(w,base+p) & 0xffe0001f) == 0xd4000001:
            return INVALID
        p = p+4
"""


def private(root, core, single):
    sys.path[:0] = [str(core), str(single), str(root/"experiments/hia_a64_self"), str(root)]
    verify(core/"author_entries.py", "948ce74dee4ec510247f008daf50bee066686b762aa1b89e527a9956e96c53bc")
    verify(single/"object_writer.py", "b322c708e28525318c2e58ca32754d9449e30cb953cc04dfdb230a394d5e053c")
    import author_entries
    import object_writer
    from author import source
    original = object_writer.PROGRAM
    body = original[original.index("    text_end ="):]
    body = body.replace("load_word(w,p)", "load_word(w,base+p)").replace("byte(w,p)", "byte(w,base+p)")
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    body += "\ndef section_names(o:mutbuf,p:u64) -> u64:\n"
    for i in range(0, len(names), 8):
        body += f"    store_word(o,p+{i},{int.from_bytes(names[i:i+8], 'little')})\n"
    body += "    return 0\n"
    return source(text=MAIN + body + author_entries.stubs(author_entries.HOST), module="android_private")


def typed(root, owned, emitters):
    sys.path[:0] = [str(emitters), str(owned), str(root)]
    verify(owned/"emit.py", "7da5ef4837b643f5849a6a53be795690458625c79c298f9305ae953ba7999b30")
    verify(emitters/"generate.py", "91e958de950c1beaa7e946dfb40c079e402eff3e709d57e5b786ac1ed3fbb561")
    import generate
    import emit
    # Keep ELF metadata. Share the Apple AArch64 frame record and code selection.
    text = emit.BODY
    if text.count("emit(w, 0xf90003fe)") != 2 or text.count("emit(w, 0xf94003fe)") != 2:
        raise ValueError("frame shape")
    text = text.replace("emit(w, 0xf90003fe)", "emit(w, 0xa9007bfd)")
    text = text.replace("emit(w, 0xf94003fe)", "emit(w, 0xa9407bfd)")
    text = generate.once(text, "        emit(w, 0x910043ea)",
                         "        emit(w, 0x910003fd)\n        emit(w, 0x910043ea)")
    emit.BODY = generate.once(text, "    b = child(w, blocks)\n    if enter_values",
                              "    emit(w, 0x910003fd)\n    b = child(w, blocks)\n    if enter_values")
    return generate.source(root, owned)


if __name__ == "__main__":
    create = {"three": private, "typed": typed}[sys.argv[1]]
    sys.stdout.buffer.write(create(*(Path(arg).resolve(strict=True) for arg in sys.argv[2:])))
