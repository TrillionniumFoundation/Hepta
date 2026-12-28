"""Specialize bounded assembly list and attribute parsing in genuine Core HIA."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


OLD="cc4449ff8449bc9a46699e5b2caf7e5b1a863f483d3a57205473a071d847e404"
SCAN="61720da48627fcde807d0ec4e281f35d0e9b8e44dba8875f7165d7876e297185"
SOURCE="cbeaa61a62079662384a6a30d9ba62abc09546b435b6b00d4c384886521c163d"
FULL="3ad78cb817bcdc3acf7cafc18ac8db5bb44ac7d7ebebfc6c59e179a9c84dcf3f"


def word(raw):
    if len(raw)!=8:
        raise ValueError(raw)
    return int.from_bytes(raw,"little")


def fnv(raw):
    x=14695981039346656037
    for ch in raw:
        x=((x^ch)*1099511628211)%2**64
    return x


def lists():
    # On fallback the only bytes written are a prefix that the original
    # parser always writes. No cursor or workspace change is committed.
    return f"""
def compact(s:readbuf,o:mutbuf,w:mutbuf,start:u64,end:u64,typed:u64) -> u64:
    if start > end or end > length(s) or load_word(w,136)==1:
        return 0
    if start < end and byte(s,start)==32:
        start = start+1
    if start < end and byte(s,end-1)==32:
        end = end-1
    out = load_word(w,0)
    if out > 8388608:
        return 0
    bound = out + 2 + 10*(end-start)
    if bound>8388608 or bound>length(o):
        return 0
    store(o,out,91)
    out = out+1
    at = start
    count = 0
    while at < end:
        if count >= 256:
            return 0
        stop = name_end(s,at,end)
        if stop == at:
            return 0
        last = stop
        if typed == 1:
            if stop >= end or byte(s,stop) != 58:
                return 0
            last = name_end(s,stop+1,end)
            if last == stop+1:
                return 0
        if last < end and (byte(s,last) != 44 or last+1 == end):
            return 0
        if count != 0:
            store(o,out,44)
            out = out+1
        if typed == 1:
            store_word(o,out,{word(b'{"name":')})
            out = out+8
        store(o,out,34)
        length_name = stop-at
        transfer(o,s,out+1,at,length_name)
        out = out+1+length_name
        if typed == 1:
            store_word(o,out,{word(b'","type"')})
            store(o,out+8,58)
            store(o,out+9,34)
            length_type = last-stop-1
            transfer(o,s,out+10,stop+1,length_type)
            out = out+10+length_type
            store(o,out,34)
            store(o,out+1,125)
            out = out+2
        else:
            store(o,out,34)
            out = out+1
        at = last+1
        count = count+1
    store(o,out,93)
    store_word(w,0,out+1)
    store_word(w,232,end-start)
    return 1
"""


def attrs():
    # Recognized flat, compact objects use the same JSON atom admission
    # and leave exactly the same single-key scratch table and scanner state.
    return f"""
def attribute(s:readbuf,w:mutbuf,start:u64,end:u64) -> u64:
    if start+11>end or end>length(s) or end-start>31 or byte(s,end-1)!=125:
        return 0
    first = load_word(s,start)
    key = 0
    value_hash = 0
    if first == {word(b'{"value"')} and byte(s,start+8)==58:
        if json_atom(s,start+9,end-1) != end-1:
            return 0
        if end-start==12 and byte(s,start+9)==45 and byte(s,start+10)==48:
            return 0
        key = {fnv(b'value')}
        value_hash = key
    else:
        at = start
        if first == {word(b'{"mode":')} and byte(s,start+8)==34:
            key = {fnv(b'mode')}
            at = start+9
        else:
            if end-start<15 or first != {word(b'{"functi')} or load_word(s,start+5) != {word(b'ction":"')}:
                return 0
            key = {fnv(b'function')}
            at = start+13
        if byte(s,end-2)!=34:
            return 0
        value_hash = 14695981039346656037
        while at < end-2:
            ch = byte(s,at)
            if ch<32 or ch>126 or ch==34 or ch==92:
                return 0
            value_hash = (value_hash ^ ch)*1099511628211
            at = at+1
    slots = choose(end-start < 16,8,16)
    scope = start + 1
    slot = (key ^ (scope*1099511628211)) & (slots-1)
    fill_range(w,8192,slots*8,0)
    store_word(w,8192+slot*8,(scope<<32) | (start+2))
    store_word(w,4096,end)
    store_word(w,4128,0)
    store_word(w,4136,value_hash)
    store_word(w,4224,2)
    store_word(w,4232,5)
    store_word(w,4240,scope)
    return 1
"""


class CompactAttribute(ast.NodeTransformer):
    def visit_Assign(self,n):
        if not isinstance(n.value,ast.Call):
            return n
        name=n.value.func.id
        if name=="json_region":
            return ast.parse("""
quick = attribute(s,w,at,end)
result = 0
if quick == 0:
    result = json_region(s,w,at,end,2048,16)
""").body
        if name=="json_size":
            return ast.parse("""
canonical = end-at
if quick == 0:
    canonical = json_size(s,at,end)
""").body
        return n


def generate(root,previous,scan,mode):
    def checked(path,expected):
        if sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError(path.name)
        return runpy.run_path(str(path))
    old=checked(previous/"reader.py",OLD)
    base=checked(scan/"reader.py",SCAN)
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author
    builder,source=author.Builder,author.source_program
    try:
        old["generate"](root,"both")
        tree=ast.parse(author.source_program())
        nodes={n.name:n for n in tree.body}
        base["scans"](nodes)
        base["tokens"](nodes)
        def build():
            code=ast.unparse(ast.fix_missing_locations(tree))
            author.source_program=lambda:code
            doc=author.document()
            doc["module"]="selfhost_exec"
            return author.render_assembly(doc).encode()
        if sha256(build()).hexdigest()!=FULL or sha256(author.source_program().encode()).hexdigest()!=SOURCE:
            raise ValueError("baseline")
        if mode in ("lists","joint","early","fused"):
            tree.body.extend(ast.parse(lists()).body)
            nodes["list_json"].body[:0]=ast.parse("""
if compact(s,o,w,start,end,typed)==1:
    return 0
""").body
        if mode in ("attrs","joint","early","fused"):
            tree.body.extend(ast.parse(attrs()).body)
            CompactAttribute().visit(nodes["instruction"])
        if mode in ("early","fused"):
            body=nodes["line"].body
            loc=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and n.targets[0].id=="phase")
            body[loc+1:loc+1]=ast.parse("""
if phase==3 and load_word(w,16)==1 and (byte(s,start)==118 or byte(s,start)==95):
    return instruction(s,o,w,start,end)
""").body
        if mode=="fused":
            code=runpy.run_path(str(Path(__file__).with_name("fuse.py")))["fused"]()
            tree.body.extend(ast.parse(code).body)
            body[loc+1].body[:0]=ast.parse("""
if regular(s,o,w,start,end)==1:
    return 0
""").body
        return build()
    finally:
        author.Builder,author.source_program=builder,source


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","previous","scan"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("mode",choices=("lists","attrs","joint","early","fused"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
