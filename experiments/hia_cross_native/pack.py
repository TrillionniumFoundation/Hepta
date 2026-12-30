# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA object packer for one Linux x86-64 portable command."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from route import MODULES, literal

# r12 = base, r13 = length, r15 = payload. rbx is the selected kernel.
PIPE = r'''
def pipeline(o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = start
    label(w, PROCESS, pc)
    x86("4c 89 e7")
    x86("4c 89 ee")
    pc = address(o, pc, 2, 1)
    pc = immediate(o, pc, 1, MIB)
    pc = address(o, pc, 8, 2)
    pc = immediate(o, pc, 9, MIB)
    pc = invoke(o, w, pc, 2)
    pc = validate(o, w, pc)
    x86("83 f8 10")
    pc = branch(o, w, pc, 6, BAD)
    x86("83 e8 10")
    x86("41 89 c5")
    pc = address(o, pc, 15, 1)
    x86("49 8b 1f")
    x86("49 83 c7 10")
    x86("48 85 db")
    pc = branch(o, w, pc, 5, CLASSIFY)
    x86("4d 89 ee")
    pc = branch(o, w, pc, 16, WRITE)
    label(w, CLASSIFY, pc)
    x86("48 83 fb 0d")
    pc = branch(o, w, pc, 3, SOURCE)
    x86("48 83 fb 06")
    pc = branch(o, w, pc, 7, SELECT)
    label(w, SOURCE, pc)
    # Native HIA text to Core. Reserve eight bytes for the platform tag.
    x86("4c 89 ff")
    x86("4c 89 ee")
    pc = address(o, pc, 2, 3)
    x86("48 83 c2 08")
    pc = immediate(o, pc, 1, MIB)
    pc = address(o, pc, 8, 5)
    pc = immediate(o, pc, 9, MIB)
    pc = invoke(o, w, pc, 3)
    pc = validate(o, w, pc)
    x86("41 89 c5")
    x86("49 8b 4f f8")
    pc = address(o, pc, 15, 3)
    x86("49 89 0f")
    x86("48 83 fb 06")
    pc = branch(o, w, pc, 4, WINDOWS)
    x86("48 83 fb 0e")
    pc = branch(o, w, pc, 3, WINDOWS)
    x86("49 83 c5 08")
    pc = branch(o, w, pc, 16, SELECT)
    label(w, WINDOWS, pc)
    x86("49 83 c7 08")
    label(w, SELECT, pc)
    x86("4c 89 ff")
    x86("4c 89 ee")
    pc = address(o, pc, 2, 6)
    pc = immediate(o, pc, 1, MIB)
    pc = address(o, pc, 8, 7)
    pc = immediate(o, pc, 9, 3 * MIB)
'''

TAIL = r'''
    label(w, VALIDATE, pc)
    pc = validate(o, w, pc)
    x86("41 89 c6")
    return address(o, pc, 15, 6)
'''


def generate(root):
    sys.path[:0] = [str(root / "experiments/hia_a64_self"), str(root)]
    from author import source
    base = root / "experiments/hia_native_pipeline/author.py"
    if sha256(base.read_bytes()).hexdigest() != "a5edabe84f3403ccac19419ffd682b32321f84b6c84f72d82946b245214d2758":
        raise ValueError("packer template")
    p = runpy.run_path(str(base))["PACK"]
    names = dict(MAIN="hia_probe", SYMTAB=".symtab", STRTAB=".strtab",
                 RELA=".rela.text", STACK=".note.GNU-stack", TEXT=".text")
    for old, new in [("mode > 3:", "mode > 16:"), ("2048", "4096"), ("count = 5", "count = 18"),
                     ("128 + key * 8", "384 + key * 8"), ("w, 256", "w, 768"),
                     ("w, 264 +", "w, 776 +"), ("w, 272 +", "w, 784 +"),
                     ("count > 100 or load_word(w, 0) != 3:", "count > 200 or load_word(w, 0) != 16:"),
                     ("key > 9", "key > 31"), ("7 * MIB", "10 * MIB")]:
        if old not in p:
            raise ValueError(old)
        p = p.replace(old, new)
    pipeline = PIPE
    imports = []
    definitions = []
    arms = []
    for idx, name in enumerate(MODULES, 1):
        symbol = "S_" + name.upper()
        names[symbol] = "hia_" + name
        imports.append(f"        sym(o, symbols, {idx+1}, {symbol}, 0, 0)")
        definitions.append(f"        if mode == {idx}:\n            sym(o, symbols, 1, {symbol}, 1, end - start)")
        if idx < 3:
            continue
        pipeline += f'    x86("48 83 fb {idx:02x}")\n    pc = branch(o, w, pc, 4, {idx+13})\n'
        arms.append(f"    label(w, {idx+13}, pc)\n    pc = invoke(o, w, pc, {idx+1})\n"
                    "    pc = branch(o, w, pc, 16, VALIDATE)")
    p = (p[:p.index("        sym(o, symbols, 2, PREFIX")] + "\n".join(imports + ["    else:"] + definitions)
         + "\n" + p[p.index("    k = 0\n    while k < rela_size"):])
    pipeline += "    pc = branch(o, w, pc, 16, BAD)\n" + "\n".join(arms) + TAIL
    p = p[:p.index("def pipeline(")] + pipeline + "\n" + p[p.index("def output("):]
    strings = ("\0" + "\0".join(names.values()) + "\0").encode()
    values = {k: strings.index(v.encode()+b"\0") for k, v in names.items()}
    values.update(REQUEST=literal(b"HIACRS01"), STRING_SIZE=len(strings), MIB=1 << 20,
                  SUCCESS=1, BAD=2, SPACE=3, IO=4, USAGE=5, READ=6, PROCESS=7, WRITE=8,
                  FINISH=9, CLASSIFY=10, SELECT=11, WINDOWS=12, VALIDATE=13, SOURCE=14)

    def encode(m):
        data = bytes.fromhex(m[1])
        if not 1 <= len(data) <= 8:
            raise ValueError(m[1])
        return f"pc = emit(o, pc, {len(data)}, {literal(data)})"

    p = re.sub(r'x86\("([0-9a-f ]+)"\)', encode, p)
    p = re.sub(r"\b[A-Z_]+\b", lambda m: str(values.get(m[0], m[0])), p)
    for pos in range(0, len(strings), 8):
        p += f"    store_word(o, at + {pos}, {literal(strings[pos:pos+8])})\n"
    return source(text=p+"    return 0\n", module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
