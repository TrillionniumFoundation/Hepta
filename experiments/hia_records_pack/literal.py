"""Fuse the constant envelope and exact delimiters on single-output instructions."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
QUICK = runpy.run_path(str(HERE / "quick.py"))
BASE = QUICK["BASE"]
change = QUICK["change"]


def constant(author):
    prefix = b'"const","args":[],"attrs":{"value":'
    code = ["def constant_body(s:readbuf,pos:u64) -> u64:"]
    code.extend(author["constant"](prefix))
    code += [f"    stop = atom(s,pos+{len(prefix)})", "    if stop == 0 or stop+1 >= length(s):",
             "        return 0", "    if byte(s,stop) != 125 or byte(s,stop+1) != 125:",
             "        return 0", "    return stop+1", ""]
    return "\n".join(code)


def generate(root, path):
    if sha256(path.read_bytes()).hexdigest() != BASE["SOURCE"]:
        raise ValueError("authoring source")
    sys.argv[1:] = [str(root)]
    author = runpy.run_path(str(path))
    emit = author["G"]["generate"]
    fallback = author["program"]()
    emit.__globals__.update(PROGRAM=author["specialized"]() + fallback, Builder=author["Bulk"])
    if sha256(emit()).hexdigest() != BASE["WORDS"]:
        raise ValueError("word baseline")
    program = QUICK["shrink"](QUICK["SCATTER"]["scatter"](author))
    sig = "def instruction(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:\n"
    program = change(program, sig, sig + "    quick = single(s,o,w,at)\n    if quick != 0:\n        return quick\n")
    quick = QUICK["fast_path"](author)
    start = quick.index("    p1 = pos+3\n") + len("    p1 = pos+3\n")
    end = quick.index("    dest =", start)
    tail = "".join("    "+line for line in quick[start:end].splitlines(keepends=True))
    quick = quick[:start] + """    stop = constant_body(s,pos+8)
    p2 = pos+16
    if stop != 0:
        pos = stop
    else:
""" + tail + quick[end:]
    emit.__globals__.update(PROGRAM=program+"\n"+quick+"\n"+constant(author)+"\n"+fallback)
    return emit()


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]), Path(sys.argv[2])))
