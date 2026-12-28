"""Bounded whole-word parenthesis scans and compact identifier emission for Core assembly."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
THREAD=HERE.parent/"hia_records_thread"
BASE="002ff61567c98aa745cd641c691a2742c23a6f4aab1e7240ebd7a44e4c664377"
SOURCE="34bdc7f45d117fc7ccc9aab99e52d0b2600e256c6bcf863731a7eee83b62813c"
DRIVER="a66b718e806b46309d4e590add0893e3926202d025fc130c23fd8da562425347"
PASSES="7080ecc4c079c1facb0f4271b0b697de0f514fd16d96cd4d25539f641d24f926"
MODES=("regular","paren","names","paired","short","both")


def parens(nodes):
    fn=nodes["close_paren"]
    i=next(i for i,v in enumerate(fn.body) if isinstance(v,ast.While))
    fn.body[i:i]=ast.parse("""
while at+8<=end:
    octet = load_word(s,at)
    probe = (octet & 0xfefefefefefefefe)^0x2828282828282828
    bits = (probe-0x0101010101010101)&(probe^0xffffffffffffffff)&0x8080808080808080
    if bits!=0:
        low = (bits & (0-bits)) >> 7
        lane = (low*0x0001020304050607)>>56
        if byte(s,at+lane)==40:
            return 18446744073709551615
        return at+lane
    at = at+8
""").body


def names(tree,nodes):
    # On an unusual suffix the full recognizer still decides whether
    # another name byte, rather than a delimiter, follows.
    tree.body.extend(ast.parse("""
def indexed(s:readbuf,start:u64,end:u64) -> u64:
    if start<end and start+8<=length(s):
        word = load_word(s,start)
        if word&255==118 or word&255==98:
            rest = word>>8
            diff = ((rest | (rest+0x0606060606060606)) ^ 0x3030303030303030)
            mix = (diff | (rest^0x3030303030303030)) & 0xf0f0f0f0f0f0f0f0
            bad = (mix | (mix+0x7070707070707070)) & 0x8080808080808080
            bit = (bad & (0-bad))>>7
            n = (bit*0x0001020304050607)>>56
            stop = start+1+n
            if stop==end:
                return stop
            if stop<end:
                tag = byte(s,stop)
                if tag==44 or tag==58 or tag==40 or tag==32:
                    return stop
    return name_end(s,start,end)
""").body)
    for fn in ("block","target","operation","compact"):
        for call in ast.walk(nodes[fn]):
            if isinstance(call,ast.Call) and call.func.id=="name_end" and ast.unparse(call.args[1])!="stop + 1":
                call.func.id="indexed"


class Short(ast.NodeTransformer):
    # Only the committed, successful encoding path has guaranteed
    # continuation bytes after a short identifier. Attributes can end
    # at the closing brace and therefore keep their exact-length copy.
    def visit_Expr(self,node):
        call=node.value
        if not isinstance(call,ast.Call) or call.func.id!="transfer":
            return node
        _,_,target,source,count=map(ast.unparse,call.args)
        if source not in ("start","stop + 1","rhs","op + 1","a + 1","b + 1"):
            return node
        return ast.parse(f"""
if {count}<=8 and {source}+8<=length(s):
    store_word(o,{target},load_word(s,{source}))
else:
    {ast.unparse(node)}
""").body


def generate(root,previous,scan,mode,thread=THREAD):
    if sha256((thread/"generate.py").read_bytes()).hexdigest()!=DRIVER or \
       sha256((thread/"thread.py").read_bytes()).hexdigest()!=PASSES:
        raise ValueError("reader source")
    prior=runpy.run_path(str(thread/"generate.py"))
    passes=runpy.run_path(str(thread/"thread.py"))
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
        baseline=prior["generate"](root,previous,scan,"regular")
        author.Builder,source=capture[-1]
        if sha256(baseline).hexdigest()!=BASE or sha256(source.encode()).hexdigest()!=SOURCE:
            raise ValueError("prior reader")
        if mode=="regular":
            return baseline
        if mode not in MODES:
            raise ValueError("mode")
        tree=ast.parse(source)
        nodes={n.name:n for n in tree.body}
        if mode in ("paren","paired","both"):
            parens(nodes)
        if mode in ("names","paired","both"):
            names(tree,nodes)
        if mode in ("short","both"):
            Short().visit(nodes["regular"])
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
    for name in ("root","previous","scan","thread"):
        p.add_argument("--"+name,type=Path,required=name!="thread",default=THREAD if name=="thread" else None)
    p.add_argument("mode",choices=MODES)
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
