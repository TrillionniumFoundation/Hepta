"""Regenerate the stock word scanner, its bounded active-state variant and isolated I/O probes."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
BACKEND = runpy.run_path(str(HERE / "backend.py"))
require = BACKEND["require"]
once = BACKEND["once"]
AUTHOR = "67cac991ed415bab06949f70f919c1450afbc10ddef6bd8f7a0a983ede12ab8b"
FAST = "d1fd8f92955e2772955275e1db93bc0e04597445cb515ae5aeacb16287f60667"


def bounded_rows(program, poison=False):
    # Every function is initialized before its declaration is recorded.
    # The DFS and active stacks access only pushed entries. Module slots
    # are assigned once per complete group before serialization.
    program = once(program, "    fill_range(w,0,131072,0)\n",
                   "    fill_range(w,0,131072,165)\n" if poison else "")
    program = once(program, "    groups = visit(w,count)", """    fill_range(w,24576,count*8,0)
    groups = visit(w,count)""")
    return once(program, "                store_word(w,80*n+8,start-1)", """                fill_range(w,n*80,80,0)
                fill_range(w,65536+n*256,256,0)
                store_word(w,80*n+8,start-1)""")


def fuse_lines(program):
    # The exclusive newline offset proves both 8-byte loads stay within
    # this line. Long declarations still use the original parser. A line
    # of this length cannot be the exact three-byte terminator.
    a = program.index("            if start + 4 <= i")
    b = program.index("\n        i = i + 1", a)
    slow = "\n".join("    " + line for line in program[a:b].splitlines())
    prefix = """            if closed == 0 and start + 16 <= i and (load_word(s,start) & 4294967295) != 1713401446:
                first = load_word(s,start) ^ 4412750543122677053
                next8 = load_word(s,start+8) ^ 4412750543122677053
                left = (first - 72340172838076673) & (first ^ 9259542123273814144) & 9259542123273814144
                right = (next8 - 72340172838076673) & (next8 ^ 9259542123273814144) & 9259542123273814144
                if (left | right) != 0:
                    hits = choose(left != 0,left,right)
                    low = (hits & (0 - hits)) >> 7
                    equals_at = start + choose(left != 0,0,8) + ((low * 9077982473797856) >> 61)
                    if equals_at + 7 <= i and (load_word(s,equals_at) & 72057594037862400) == 11378211814572032:
                        if line(s,w,start,i,n-1) != 1:
                            return 0
                    else:
                        store_word(w,(n-1)*80,load_word(w,(n-1)*80) + 1)
                else:
                    if line(s,w,start+16,i,n-1) != 1:
                        return 0
            else:
"""
    return program[:a] + prefix + slow + program[b:]


def probe(profile):
    # Probes are separate diagnostic commands. They cannot produce valid
    # partitions and never contribute to a timed planner pass.
    if profile == "drain":
        return """def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return 0
"""
    extra = "    fill_range(w,0,131072,0)\n" if profile == "clear" else ""
    return """def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 8 or length(w) < 131072:
        return 4294967295
    n = load_word(s,0)
    if n > length(o):
        return 4294967295
""" + extra + """    fill_range(o,0,n,0)
    return n
"""


def main():
    require(len(sys.argv) == 4, "arguments are ROOT FAST_SOURCE_DIRECTORY OUTPUT")
    root, fast, output = (Path(x).resolve() for x in sys.argv[1:])
    require(sha256((fast / "generate.py").read_bytes()).hexdigest() == AUTHOR, "changed planner author")
    source = (fast / "partition.hepta").read_bytes()
    require(sha256(source).hexdigest() == FAST, "changed word planner")
    module = runpy.run_path(str(fast / "generate.py"))
    from tools import generate_hia_selfhost as author
    output.mkdir(mode=0o700)

    def emit(program):
        header = BACKEND["HEADER"]
        raw = BACKEND["emit"](author, program)
        require(raw.startswith(header), "wrong assembly profile")
        return header[:-1] + b"_exec\n" + raw[len(header):]

    original = module["PROGRAM"]
    require(emit(original) == source, "regeneration differs")
    for key, program in (("active", bounded_rows(original)), ("poison", fuse_lines(bounded_rows(original, True))),
                         ("fused", fuse_lines(bounded_rows(original))), ("drain", probe("drain")),
                         ("shape", probe("shape")), ("clear", probe("clear"))):
        (output / (key + ".hepta")).write_bytes(emit(program))


if __name__ == "__main__":
    main()

