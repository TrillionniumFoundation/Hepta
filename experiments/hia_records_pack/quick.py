"""Specialize the common single-output profile while retaining the generic HIA fallback."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
SCATTER = runpy.run_path(str(HERE / "scatter.py"))
BASE = SCATTER["ORIGINAL"]
change = BASE["change"]


def shrink(program):
    for name in ("tokens", "pair", "pairs", "attrs", "mode", "literal_value", "callee"):
        program = change(program, f"def {name}(s:readbuf,o:mutbuf,w:mutbuf,at:u64)",
                         f"def {name}(s:readbuf,at:u64)")
        program = program.replace(f"{name}(s,o,w,", f"{name}(s,")
    return program


def fast_path(author):
    constant = author["constant"]
    code = ["def single(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:", "    pos = at", "    p0 = at+1"]
    code.extend(constant(b'{"out":[{"name":'))
    for key in (b',"type":', b'}],"op":', b',"args":'):
        n = 16 if key == b',"type":' else 8
        code.extend([f"    pos = token(s,pos+{n})", "    if pos == 0:", "        return 0"])
        code.extend(constant(key))
        if key == b'}],"op":':
            code.append("    p1 = pos+3")
    code.extend(["    p2 = pos+1", "    pos = tokens(s,pos+8)", "    if pos == 0:", "        return 0"])
    code.extend(constant(b',"attrs":'))
    code.extend(["    pos = attrs(s,pos+9)", "    if pos == 0 or pos >= length(s):", "        return 0",
                 "    if byte(s,pos) != 125:", "        return 0"])
    return SCATTER["writer"]("instruction", "\n".join(code)+"\n", author["TYPES"]["instruction"])


def generate(root, path, mode):
    if sha256(path.read_bytes()).hexdigest() != BASE["SOURCE"]:
        raise ValueError("word authoring source")
    sys.argv[1:] = [str(root)]
    author = runpy.run_path(str(path))
    emit = author["G"]["generate"]
    fallback = author["program"]()
    emit.__globals__.update(PROGRAM=author["specialized"]() + fallback, Builder=author["Bulk"])
    if sha256(emit()).hexdigest() != BASE["WORDS"]:
        raise ValueError("word baseline")
    program = shrink(SCATTER["scatter"](author))
    if mode == "single":
        sig = "def instruction(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:\n"
        program = change(program, sig, sig + "    quick = single(s,o,w,at)\n    if quick != 0:\n        return quick\n")
        program += "\n" + fast_path(author)
    emit.__globals__.update(PROGRAM=program + fallback)
    return emit()


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]))
