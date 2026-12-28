"""Regenerate the fused reader and specialize bounded token scans in its HIA source."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
GEN="88c4a53559909e3716a2acbf0ebe5dbd8f9c4a314c54a4e517d4aea61557f2f6"
FUSE="c776d6bad0671246face20e9cc262cd2106cec05da1bb02739f4c6d9819ca0d1"


def literal(data):
    return int.from_bytes(data,"little")


def prefix(data):
    if len(data)>8:
        raise ValueError(data)
    return f"(part & {(1<<(8*len(data)))-1}) == {literal(data)}"


def words(nodes):
    cases=[
        (b"const(",5),(b"call(",4),(b"select(",6),(b"bit.or(",6),(b"bit.xor(",7),
        (b"int.add.wrap(",12),(b"int.cast(",8),(b"compare.eq(",10),(b"compare.ne(",10),
        (b"buffer.store(",12),(b"buffer.load(",11),(b"compare.lt(",10),(b"int.sub.wrap(",12),
    ]
    body=["if start+8 <= length(s):","    part = load_word(s,start)"]
    for token,size in cases:
        if len(token)<=8:
            body.extend([f"    if start+{size}<end and {prefix(token)}:",f"        return start+{size}"])
        else:
            leading=literal(token[:8])
            tail=literal(token[-8:])
            body.extend([f"    if part=={leading} and start+{size}<end:",
                         f"        if load_word(s,start+{len(token)-8})=={tail}:",
                         f"            return start+{size}"])
    nodes["opcode_end"].body[:0]=ast.parse("\n".join(body)).body


def windows(nodes):
    node=nodes["parse"]
    loop,=[n for n in node.body if isinstance(n,ast.While)]
    i=next(k for k,n in enumerate(loop.body) if isinstance(n,ast.Assign) and n.targets[0].id=="end")
    if len([n for n in loop.body[:i] if isinstance(n,ast.While)])!=2:
        raise ValueError("line shape")
    loop.body[:i]=ast.parse("stop = newline(s,start)").body
    nodes["text_valid"].body[:0]=ast.parse("if simple(s)==1:\n    return 0").body
    return ast.parse("""
def newline(s:readbuf,at:u64) -> u64:
    end = length(s)
    while at+8<=end:
        probe = load_word(s,at)^0x0a0a0a0a0a0a0a0a
        bits = (probe-0x0101010101010101)&(probe^0xffffffffffffffff)&0x8080808080808080
        if bits!=0:
            low = (bits & (0-bits)) >> 7
            return at+((low*0x0001020304050607)>>56)
        at = at+8
    while at<end and byte(s,at)!=10:
        at = at+1
    return at

def simple(s:readbuf) -> u64:
    at = 0
    lines = 1
    width = 0
    end = length(s)
    while at+8<=end:
        octet = load_word(s,at)
        bits = (octet | (octet-0x2020202020202020)) & 0x8080808080808080
        if bits == 0:
            at = at+8
            width = width+8
            if width>16384:
                return 0
        else:
            low = (bits & (0-bits)) >> 7
            lane = (low*0x0001020304050607)>>56
            if width+lane>16384 or lines>=16384:
                return 0
            at = at+lane
            if byte(s,at)!=10:
                return 0
            lines = lines+1
            width = 0
            at = at+1
    while at<end:
        ch = byte(s,at)
        if ch==10:
            lines = lines+1
            width = 0
        else:
            if ch<32 or ch>=128:
                return 0
            width = width+1
        if lines>16384 or width>16384:
            return 0
        at = at+1
    return 1
""").body


def generate(root,previous,scan,fast,mode):
    for name,pin in (("generate.py",GEN),("fuse.py",FUSE)):
        if sha256((fast/name).read_bytes()).hexdigest()!=pin:
            raise ValueError(name)
    passes=runpy.run_path(str(HERE/"thread.py"))
    gen=runpy.run_path(str(fast/"generate.py"))
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author
    from tools.generate_hia_selfhost import compact_authoring_cfg,fold_authoring_constants
    builder,program,document=author.Builder,author.source_program,author.document
    capture=[]

    def observe():
        result=document()
        capture.append((author.Builder,author.source_program()))
        return result

    try:
        author.document=observe
        baseline=gen["generate"](root,previous,scan,"fused")
        if sha256(baseline).hexdigest()!=passes["BASE"]:
            raise ValueError("different author")
        author.Builder,source=capture[-1]
        tree=ast.parse(source)
        nodes={x.name:x for x in tree.body}
        if mode in ("opcode_window","regular"):
            words(nodes)
        tree.body.extend(windows(nodes))
        if mode=="regular":
            extra=runpy.run_path(str(HERE/"regular.py"))
            tree.body.extend(extra["fast_id"](nodes["regular"]))
            literal=runpy.run_path(str(fast/"fuse.py"))["literal"]
            extra["direct"](nodes["regular"],literal)
            extra["precheck"](nodes)
            extra["known_type"](nodes["regular"])
        code=ast.unparse(ast.fix_missing_locations(tree))
        author.source_program=lambda:code
        doc=document()
        doc["module"]="selfhost_exec"
        doc=compact_authoring_cfg(passes["optimize"](doc))
        doc=fold_authoring_constants(doc)
        return author.render_assembly(doc).encode()
    finally:
        author.Builder,author.source_program,author.document=builder,program,document


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("root","previous","scan","fast"):
        p.add_argument("--"+flag,type=Path,required=True)
    p.add_argument("mode",choices=("window","opcode_window","regular"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
