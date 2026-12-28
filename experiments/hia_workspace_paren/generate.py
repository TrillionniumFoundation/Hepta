"""Specialize comma-separated decimal SSA names and typed list entries in the paren reader."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import FunctionType

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/"hia_records_pairs"
AUTHOR="14b15cf840a534b58e1a25a5f3dec773836ba92e1b51d648d3cdc77e1112ca86"
BASE="23b0122718554f9f3b49fc635cd398cd6fa5e540572acef82ab6c937d9b366a0"
MODES=("paren","digits","types","listed")


def specialize(nodes,mode):
    loop,=[x for x in nodes["compact"].body if isinstance(x,ast.While)]
    def replace(seq,field,text):
        index,=[i for i,x in enumerate(seq) if isinstance(x,ast.Assign) and x.targets[0].id==field
               and isinstance(x.value,ast.Call) and x.value.func.id=="name_end"]
        seq[index:index+1]=ast.parse(text).body

    if mode in ("digits","listed"):
        # Numeric suffixes can cross the untrusted list bound during a
        # probe, never the input. Only a proven delimiter or end commits.
        replace(loop.body,"stop","""
stop = at
if at+8<=length(s):
    octets = load_word(s,at)
    if octets&255==118:
        suffix = octets>>8
        marks = (suffix | (suffix-0x3030303030303030) | (0x3939393939393939-suffix)) & 0x8080808080808080
        bit = (marks & (0-marks))>>7
        limit = at+1+((bit*0x0001020304050607)>>56)
        if limit==end:
            stop = limit
        if limit<end:
            tag = byte(s,limit)
            if tag==44 or tag==58:
                stop = limit
if stop==at:
    stop = name_end(s,at,end)
""")
    if mode in ("types","listed"):
        parts,=[n.body for n in loop.body if isinstance(n,ast.If)
               and any(isinstance(x,ast.Assign) and x.targets[0].id=="last" for x in n.body)]
        text="last=stop+1\nif stop+9<=length(s):\n    kind=load_word(s,stop+1)\n"
        for pos,key in enumerate((b"u64",b"mutbuf",b"readbuf",b"bool")):
            size=len(key)
            mask=(1<<(size*8))-1
            # A longer identifier sharing a type prefix must use the
            # normal resolver. Only the exact token is accepted here.
            condition="elif" if pos else "if"
            text+=f"    {condition} (kind & {mask})=={int.from_bytes(key,'little')} and stop+{size+1}<=end:\n"
            text+=f"        if stop+{size+1}==end or byte(s,stop+{size+1})==44:\n"
            text+=f"            last=stop+{size+1}\n"
        text+="if last==stop+1:\n    last=name_end(s,stop+1,end)\n"
        replace(parts,"last",text)


def generate(root,mode):
    if mode not in MODES or sha256((PARENT/"generate.py").read_bytes()).hexdigest()!=AUTHOR:
        raise ValueError("pinned author and mode")
    prior=runpy.run_path(str(PARENT/"generate.py"))
    original=prior["generate"]
    def change(nodes):
        prior["parens"](nodes)
        specialize(nodes,mode)
    build=FunctionType(original.__code__,dict(original.__globals__,parens=change),argdefs=original.__defaults__)
    raw=build(root,HERE.parent/"hia_records_reader",HERE.parent/"hia_records_scan","paren")
    if mode=="paren" and (sha256(raw).hexdigest()!=BASE or raw!=(PARENT/"paren.hepta").read_bytes()):
        raise ValueError("different parenthesis baseline")
    return raw


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(),sys.argv[2]))
