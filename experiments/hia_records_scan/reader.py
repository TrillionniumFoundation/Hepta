"""Build checked eight-byte scans and inline name classification for the assembly reader."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


BASE_AUTHOR = "cc4449ff8449bc9a46699e5b2caf7e5b1a863f483d3a57205473a071d847e404"
BASE = "c6a2791deafaeea4daad3032186d7e40b3886f582d85633f51a751fd2325a007"
MODES = ("both","octets","tokens","full")


def scans(nodes):
    parser=nodes["parse"]
    lines,=[x for x in parser.body if isinstance(x,ast.While)]
    loop,=[x for x in lines.body if isinstance(x,ast.While)]
    # A word can be skipped only if no byte equals LF. Preserve the scalar tail.
    before=ast.parse("""
advance = True
while advance and stop + 8 <= length(s):
    probe = load_word(s,stop) ^ 0x0a0a0a0a0a0a0a0a
    if (probe - 0x0101010101010101) & (probe ^ 0xffffffffffffffff) & 0x8080808080808080 == 0:
        stop = stop + 8
    else:
        advance = False
""").body
    index=lines.body.index(loop)
    lines.body[index:index]=before
    valid=nodes["text_valid"]
    checked,=[x for x in valid.body if isinstance(x,ast.While)]
    # A block qualifies only if all bytes are in [32,127]. No UTF-8 or
    # control byte may leave the original scalar validation path.
    branch=ast.parse("""
plain = False
if at + 8 <= length(s):
    word = load_word(s,at)
    plain = ((word | (word - 0x2020202020202020)) & 0x8080808080808080) == 0
if plain:
    width = width + 8
    if width > 16384:
        return 4294967294
    at = at + 8
""").body
    branch[-1].orelse=checked.body
    checked.body=branch


def tokens(nodes):
    for name in ("name_end","opcode_end"):
        node=nodes[name]
        dot=" and ch != 46" if name=="opcode_end" else ""
        # Unsigned subtraction wraps. Folding ASCII case is valid only for
        # A through Z and a through z. An underscore remains admissible.
        node.body=ast.parse("""
if start >= end:
    return start
ch = byte(s,start)
if ch != 95 and (ch | 32) - 97 > 25:
    return start
at = start+1
while at < end:
    ch = byte(s,at)
    if ch != 95 and (ch | 32) - 97 > 25 and ch - 48 > 9"""+dot+""":
        return at
    at = at + 1
    if at - start > 128:
        return start
return at
""").body
    node=nodes["space"]
    at=ast.parse("""
if start >= end:
    return start
ch = byte(s,start)
if ch < 128 and ch != 9 and ch != 32:
    return start
""").body
    node.body[:0]=at


def generate(root,base,mode):
    path=base/"reader.py"
    if sha256(path.read_bytes()).hexdigest()!=BASE_AUTHOR:
        raise ValueError("original author")
    old=runpy.run_path(str(path))
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author
    builder,source=author.Builder,author.source_program
    try:
        current=old["generate"](root,"both")
        if sha256(current).hexdigest()!=BASE:
            raise ValueError("original optimized reader")
        if mode=="both":
            return current
        program=ast.parse(author.source_program())
        nodes={n.name:n for n in program.body}
        if mode in ("octets","full"):
            scans(nodes)
        if mode in ("tokens","full"):
            tokens(nodes)
        code=ast.unparse(ast.fix_missing_locations(program))
        author.source_program=lambda:code
        doc=author.document()
        doc["module"]="selfhost_exec"
        return author.render_assembly(doc).encode()
    finally:
        author.Builder,author.source_program=builder,source


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--base",type=Path,default=Path(__file__).resolve().parent.parent/"hia_records_reader")
    p.add_argument("mode",choices=MODES)
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
