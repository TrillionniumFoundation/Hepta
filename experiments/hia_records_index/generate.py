"""Inline checked indexed-name scans and test two-word line scanning."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"hia_records_lists"/"generate.py"
PRIOR="39c66e35baaa87926e5fa7fa19a478b9dbf8c529b4afd2677835632a44a2293f"
TYPES="76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d"
MODES=("types","digits","index","inline","lines","combo")


class Inline(ast.NodeTransformer):
    def __init__(self,selector):
        self.selector=selector
        self.sites=0

    def visit_Assign(self,node):
        call=node.value
        if not isinstance(call,ast.Call) or call.func.id!=self.selector:
            return node
        target,=node.targets
        src,a,b=map(ast.unparse,call.args)
        if src!="s" or b!="end" or target.id in {x.id for x in ast.walk(call) if isinstance(x,ast.Name)}:
            raise ValueError("unexpected scan")
        self.sites+=1
        indexed=self.selector=="indexed"
        test="scan_at < end and " if indexed else ""
        leader="scan_word & 255 == 118"
        if indexed:
            leader+=" or scan_word & 255 == 98"
        guard="""
        if limit == end:
            scanned = limit
        if limit < end:
            delimiter = byte(s,limit)
            if delimiter==44 or delimiter==58 or delimiter==40 or delimiter==32:
                scanned = limit
""" if indexed else """
        if limit <= end:
            scanned = limit
"""
        code=f"""
scan_at = {a}
scanned = 0
if {test}scan_at+8<=length(s):
    scan_word = load_word(s,scan_at)
    if {leader}:
        rest = scan_word>>8
        diff = (rest | (rest+0x0606060606060606)) ^ 0x3030303030303030
        mix = (diff | (rest^0x3030303030303030)) & 0xf0f0f0f0f0f0f0f0
        bad = (mix | (mix+0x7070707070707070)) & 0x8080808080808080
        bit = (bad & (0-bad))>>7
        count_digits = (bit*0x0001020304050607)>>56
        limit = scan_at + 1 + count_digits
{guard}
if scanned == 0:
    scanned = name_end(s,scan_at,end)
{target.id} = scanned
"""
        return ast.parse(code).body


def two_words(fn):
    loop=next(n for n in fn.body if isinstance(n,ast.While))
    if fn.name=="simple":
        code="""
if at+16<=end:
    left = load_word(s,at)
    right = load_word(s,at+8)
    control = (left | (left-0x2020202020202020) | right | (right-0x2020202020202020))
    if (control & 0x8080808080808080)==0:
        at = at+16
        width = width+16
        if width>16384:
            return 0
        continue
"""
    else:
        code="""
if at+16<=end:
    left = load_word(s,at)^0x0a0a0a0a0a0a0a0a
    right = load_word(s,at+8)^0x0a0a0a0a0a0a0a0a
    bits0 = (left-0x0101010101010101) & (left ^ 0xffffffffffffffff)
    bits1 = (right-0x0101010101010101) & (right ^ 0xffffffffffffffff)
    if ((bits0 | bits1) & 0x8080808080808080)==0:
        at = at+16
        continue
"""
    # The structured author accepts nested if/else and has no continue.
    first=ast.parse("advanced = 0\n"+code.replace("continue","advanced = 1")).body
    loop.body=first+[ast.If(test=ast.parse("advanced == 0",mode="eval").body,body=loop.body,orelse=[])]


def generate(root,previous,scan,mode):
    if sha256(PREVIOUS.read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("author")
    prior=runpy.run_path(str(PREVIOUS))
    passes=runpy.run_path(str(HERE.parent/"hia_records_thread"/"thread.py"))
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
        baseline=prior["generate"](root,previous,scan,"types")
        if sha256(baseline).hexdigest()!=TYPES:
            raise ValueError("baseline")
        if mode=="types":
            return baseline
        author.Builder,source=capture[-1]
        tree=ast.parse(source)
        nodes={n.name:n for n in tree.body}
        if mode in ("digits","inline","combo"):
            visitor=Inline("digits_end")
            visitor.visit(nodes["regular"])
            if visitor.sites!=4:
                raise ValueError("regular sites")
        if mode in ("index","inline","combo"):
            visitor=Inline("indexed")
            for name in ("compact","target","block","operation"):
                visitor.visit(nodes[name])
            if visitor.sites<3:
                raise ValueError("index sites")
        if mode in ("lines","combo"):
            for name in ("simple","newline"):
                two_words(nodes[name])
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
