"""Experiment with typed block parameters and short edge arguments in HIA lists."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import textwrap


HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"hia_records_pairs"
PRIOR="14b15cf840a534b58e1a25a5f3dec773836ba92e1b51d648d3cdc77e1112ca86"
PAIRED="11fe2739202652d88903888b4436198d1044cb9ed9600e855eb3931e0dce1e7b"
MODES=("paired","types","suffix","tokens","join","aligned")


def word(token):
    return int.from_bytes(token,"little")


def short_types():
    src=["last = 0","tail = 0","mid = 0","if stop+8<=length(s):","    token = load_word(s,stop)"]
    for i,tag in enumerate((b"u64",b"mutbuf",b"readbuf",b"bool",b"u8",b"u32",b"usize")):
        key=b":"+tag
        size=len(key)
        bits=(1<<(size*8))-1
        encoded=b'","type":"'+tag+b'"}'
        cond="if" if not i else "elif"
        src+=[f"    {cond} token & {bits} == {word(key)}:",f"        last = stop + {size}",
              f"        tail = {word(encoded[-8:])}",f"        mid = {word(encoded[5:13])}"]
    src+=["if last==0 or last>end or (last<end and byte(s,last)!=44):",
          "    last = name_end(s,stop+1,end)","    tail = 0"]
    return ast.parse("\n".join(src)).body


def emit_typed(fallback):
    # The block type is already known. Write its fixed suffix in three
    # overlapping words. Both offsets stay inside the committed output.
    return ast.parse(f"""
if tail!=0 and stop-at<=7 and at+8<=length(s):
    store_word(o,out,{word(b'{"name":')})
    store_word(o,out+8,34 | (load_word(s,at)<<8))
    loc = out+9+stop-at
    store_word(o,loc,{word(b'","type"')})
    store_word(o,loc+5,mid)
    store_word(o,loc+3+last-stop,tail)
    out = loc+11+last-stop
else:
{textwrap.indent(fallback,"    ")}
""").body


def emit_plain(fallback):
    # The final word covers the quoted identifier and up to five bytes
    # of the existing prefix. Preserve those prefix bytes exactly. The
    # store cannot touch any bytes after the identifier.
    return ast.parse(f"""
if stop-at<=6 and at+8<=length(s) and out>=8:
    finish = out+stop-at+2
    shift = (6+at-stop)*8
    before = load_word(o,finish-8) & ((1<<shift)-1)
    packed = (load_word(s,at)<<8) | 34
    store_word(o,finish-8,before | ((packed<<shift)&0x00ffffffffffffff) | 0x2200000000000000)
    out = finish
else:
{textwrap.indent(fallback,"    ")}
""").body


def optimize(node,mode):
    loop,=[n for n in node.body if isinstance(n,ast.While)]
    first,typed,second=[i for i,n in enumerate(loop.body) if isinstance(n,ast.If) and
                        ast.unparse(n.test)=="typed == 1"]
    body=loop.body
    orig=body[first]
    if ast.unparse(orig.body[1])!="last = name_end(s, stop + 1, end)":
        raise ValueError("list parser")
    if mode=="types":
        orig.body[1:2]=short_types()
        return
    # Split the two output encodings without affecting validation order.
    header=body[typed].body
    common=body[typed+1:second]
    typedbody=ast.unparse(header+common+body[second].body)
    plainbody=ast.unparse(common+body[second].orelse)
    t,p=ast.parse(typedbody).body,ast.parse(plainbody).body
    if mode in ("suffix","join","aligned"):
        orig.body[1:2]=short_types()
        t=emit_typed(typedbody)
    if mode in ("tokens","join"):
        p=emit_plain(plainbody)
    if mode=="aligned":
        code="""
if stop-at==6 and at+8<=length(s):
    value = (load_word(s,at)<<8) & 0x00ffffffffffff00
    store_word(o,out,value | 0x2200000000000022)
    out = out+8
else:
"""
        p=ast.parse(code+textwrap.indent(plainbody,"    ")).body
    body[typed:second+1]=[ast.If(test=body[typed].test,body=t,orelse=p)]
    if mode in ("suffix","join","aligned"):
        # These variables are assigned on the typed arm only. Define the
        # other arm before its join for the structured authoring compiler.
        body[first:first]=ast.parse("mid=0\ntail=0").body


def generate(root,previous,scan,mode):
    if sha256((PREV/"generate.py").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("prior author")
    old=runpy.run_path(str(PREV/"generate.py"))
    passes=runpy.run_path(str(old["THREAD"]/"thread.py"))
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
        raw=old["generate"](root,previous,scan,"paired")
        if sha256(raw).hexdigest()!=PAIRED:
            raise ValueError("paired reader")
        if mode=="paired":
            return raw
        author.Builder,source=capture[-1]
        tree=ast.parse(source)
        optimize(next(f for f in tree.body if f.name=="compact"),mode)
        code=ast.unparse(ast.fix_missing_locations(tree))
        author.source_program=lambda:code
        doc=document()
        doc["module"]="selfhost_exec"
        doc=fold_authoring_constants(compact_authoring_cfg(passes["optimize"](doc)))
        return author.render_assembly(doc).encode()
    finally:
        author.Builder,author.source_program,author.document=builder,program,document


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","previous","scan"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("mode",choices=MODES)
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
