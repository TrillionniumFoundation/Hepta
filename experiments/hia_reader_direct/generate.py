"""Optimize token boundaries and delimited fields of the pinned fused HIA reader."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import FunctionType, SimpleNamespace

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"hia_records_fast"
FUSED = "1731a76e5aa0126d73058cea2f3e123495340b86fcdd786489d959d699a84c81"
FUSE = "c776d6bad0671246face20e9cc262cd2106cec05da1bb02739f4c6d9819ca0d1"
AUTHOR = "88c4a53559909e3716a2acbf0ebe5dbd8f9c4a314c54a4e517d4aea61557f2f6"


def first(mask):
    # Only bit seven of each byte is eligible. Isolate the lowest set bit
    # and count whole bytes below it. Wrapping u64 math yields 8 for zero.
    # A borrow may flag a later lane but cannot change the first hit.
    return f"(((((({mask} & (0-{mask}))-1) >> 7) & 0x0101010101010101) * 0x0101010101010101) >> 56)"


def add_lines(tree,nodes):
    fn=f"""
def line_end(s:readbuf,start:u64) -> u64:
    limit = length(s)
    while start+8<=limit:
        chunk = load_word(s,start) ^ 0x0a0a0a0a0a0a0a0a
        matches_lf = (chunk-0x0101010101010101) & (chunk ^ 0xffffffffffffffff) & 0x8080808080808080
        if matches_lf!=0:
            return start+{first("matches_lf")}
        start = start+8
    while start<limit:
        if byte(s,start)==10:
            return start
        start = start+1
    return start
"""
    tree.body.extend(ast.parse(fn).body)
    loop, = [n for n in nodes["parse"].body if isinstance(n,ast.While)]
    index = next(i for i,x in enumerate(loop.body) if isinstance(x,ast.Assign) and x.targets[0].id=="end")
    loop.body[:index]=ast.parse("stop=line_end(s,start)").body
    loop, = [n for n in nodes["text_valid"].body if isinstance(n,ast.While)]
    # Consume only the leading bytes in [32, 127]. Reuse the entire
    # scalar control/UTF-8 handler when the first byte is exceptional.
    original = loop.body[-1].orelse
    body=ast.parse(f"""
jump = 0
if at + 8 <= length(s):
    word = load_word(s,at)
    exceptional = (word | (word - 0x2020202020202020)) & 0x8080808080808080
    jump = {first("exceptional")}
if jump != 0:
    width = width+jump
    if width > 16384:
        return 4294967294
    at = at+jump
""").body
    body[-1].orelse=original
    loop.body=body


def parens(nodes):
    # Opening and closing parentheses differ only in bit zero. A nested
    # opening parenthesis is still a syntax error.
    nodes["close_paren"].body=ast.parse(f"""
if start>=end or byte(s,start)!=40:
    return 18446744073709551615
at = start+1
while at+8<=end:
    chunk = (load_word(s,at) & 0xfefefefefefefefe) ^ 0x2828282828282828
    hit = (chunk-0x0101010101010101) & (chunk ^ 0xffffffffffffffff) & 0x8080808080808080
    if hit!=0:
        p = at + {first("hit")}
        if byte(s,p)==41:
            return p
        return 18446744073709551615
    at = at+8
while at<end:
    ch = byte(s,at)
    if ch==41:
        return at
    if ch==40:
        return 18446744073709551615
    at = at+1
return 18446744073709551615
""").body


def direct(nodes):
    # Only a v1 instruction line in phase three, with exactly two leading
    # spaces, a v prefix and no trailing whitespace can skip line().
    # Preserve its exact fallback if regular() cannot emit this shape.
    loop, = [n for n in nodes["parse"].body if isinstance(n,ast.While)]
    loc = next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Assign) and n.targets[0].id=="result")
    loop.body[loc:loc+1]=ast.parse(f"""
result = 0
if start+8<=end and (load_word(s,start)&16777215)=={int.from_bytes(b"  v","little")} and byte(s,end-1)>32 and load_word(w,48)==3 and load_word(w,16)==1:
    if regular(s,o,w,start+2,end)==0:
        result=instruction(s,o,w,start+2,end)
else:
    result=line(s,o,w,start,end)
""").body


def digits(nodes):
    # The initial-character gate has already passed. Check the first
    # eight suffix bytes for ASCII digits, bounded by the read buffer.
    # Even a probe crossing the field boundary cannot extend its token.
    # The original loop handles all other possible identifier tails.
    body=nodes["name_end"].body
    loc = next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and n.targets[0].id=="at")
    body[loc:loc]=ast.parse(f"""
if start+9<=length(s):
    word=load_word(s,start+1)
    marks=(word | (word-0x3030303030303030) | (0x3939393939393939-word)) & 0x8080808080808080
    stop=start+1+{first("marks")}
    if stop>=end:
        return end
    if marks!=0:
        tail=byte(s,stop)
        if tail<48 or tail==58:
            return stop
""").body


def matches(nodes):
    # The original length check remains first. Constant keyword lengths
    # are positive. Read a full word only within s and mask unused bytes.
    # Each opcode shortcut proves an adjacent opening parenthesis.
    nodes["matches"].body[1:1]=ast.parse("""
if n<=8 and start+8<=length(s):
    if ((load_word(s,start)^a) & (0xffffffffffffffff >> ((8-n)*8)))==0:
        return 1
    return 0
""").body
    nodes["opcode_end"].body[:0]=ast.parse(f"""
if start+8<end:
    word=load_word(s,start)
    if word=={int.from_bytes(b"const() ","little")}:
        return start+5
    if (word & 0xffffffffff)=={int.from_bytes(b"call(","little")}:
        return start+4
    if word=={int.from_bytes(b"int.cast","little")} and byte(s,start+8)==40:
        return start+8
""").body


def enhance(tree, mode):
    nodes={node.name:node for node in tree.body}
    # The first render is the author's baseline self-check.
    if "regular" not in nodes or mode=="fused":
        return
    add_lines(tree,nodes)
    if mode=="direct":
        parens(nodes)
        direct(nodes)
        digits(nodes)
        matches(nodes)


def generate(root, mode):
    if mode not in ("fused", "lines", "direct"):
        raise ValueError("mode")
    for name,expected in (("generate.py",AUTHOR),("fuse.py",FUSE),("fused.hepta",FUSED)):
        if sha256((BASE/name).read_bytes()).hexdigest()!=expected:
            raise ValueError(name)
    author=runpy.run_path(str(BASE/"generate.py"))["generate"]

    def render(tree):
        enhance(tree, mode)
        return ast.unparse(ast.fix_missing_locations(tree))

    api=SimpleNamespace(**dict(vars(ast),unparse=render))
    build=FunctionType(author.__code__,dict(author.__globals__,ast=api))
    raw=build(root,HERE.parent/"hia_records_reader",HERE.parent/"hia_records_scan","fused")
    if mode=="fused" and sha256(raw).hexdigest()!=FUSED:
        raise ValueError("changed fused assembly")
    return raw


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(),sys.argv[2]))
