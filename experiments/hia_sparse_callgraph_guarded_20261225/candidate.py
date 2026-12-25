"""Explicit opt-in sparse call-graph source experiment; never selects default."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import textwrap

PINS = {
    "tools/generate_hia_selfhost.py":"c787053c81b789bf929f93ab5f716b31358f934ce01107434c6bcc784f653fb3",
    "tools/generate_hia_selfhost_keyword_modules.py":"dfbc6a6ce1f59eb40ffdb10ea8c9bc0dfa0273f833635d4e0188b0c6f62501a2",
    "examples/hia_bootstrap/selfhost.hepta":"30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
    "examples/hia_bootstrap/selfhost_keyword_core.hepta":"d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942",
}

# These are the literal post-source_program private ABI expressions, not
# inferred state layouts. Source transformation refuses any anchor changes.
OLD = """while target < 128:
    if byte(w, 858368 + f * 128 + target) != 0:
        if target >= n:
            return fail(w, 55)
        if get(w, 874752 + target * 8) == 0:
            ready = 0
    target = target + 1
"""
FAST = """if sparse == 1:
    while target < 128:
        packed = get(w, 858368 + f * 128 + target)
        index = target
        while packed != 0:
            if (packed & 255) != 0:
                if index >= n:
                    return fail(w, 55)
                if get(w, 874752 + index * 8) == 0:
                    ready = 0
            packed = packed >> 8
            index = index + 1
        target = target + 8
else:
"""
PROLOGUE = """sparse = 0
packed = 0
index = 0
# Non-trapping buffer.len. All possible graph words and readiness slots
# fit and are mutually disjoint on this arm. Original scalar fallback
# remains unchanged on every shorter or non-admitted function count.
if n <= 128 and length(w) >= 875776:
    sparse = 1
"""

def require(v,m):
    if not v:
        raise ValueError(m)

def digest(raw):return sha256(raw).hexdigest()

def transformed(node):
    # Only the graph scan and read-only scalar fast guard may differ.
    original=ast.unparse(node)
    old=textwrap.indent(OLD, " "*16).rstrip()
    require(original.count(old)==1, "original graph scan anchor changed")
    require(original.count("    pending = 0\n    while step < n:")==1,
            "original row-order prologue changed")
    new=original.replace("    pending = 0\n    while step < n:",
                         "    pending = 0\n"+textwrap.indent(PROLOGUE," "*4)+"    while step < n:",1)
    replacement=textwrap.indent(FAST+textwrap.indent(OLD," "*4)," "*16).rstrip()
    new=new.replace(old,replacement,1)
    # Verify that replacing the actual new block and prologue reconstructs
    # the original normalized AST, including exact fallback byte loop.
    inverse=new.replace(replacement,old,1).replace(textwrap.indent(PROLOGUE," "*4),"",1)
    require(ast.dump(ast.parse(inverse).body[0])==ast.dump(node),"inverse AST differs")
    return ast.parse(new).body[0]

def selected_nodes(nodes):
    require(len(nodes)==126,"original compiler function inventory")
    matches=[i for i,n in enumerate(nodes) if n.name=="check_calls"]
    require(len(matches)==1,"unique original checker")
    i=matches[0]
    after=list(nodes);after[i]=transformed(nodes[i])
    require([j for j,(a,b) in enumerate(zip(nodes,after,strict=True))
             if ast.dump(a)!=ast.dump(b)]==[i],"only exact checker AST change")
    return after,i

def fixture(nodes, lower):
    # Retain the actual author definitions and transitive called helpers.
    # Wrapper adds no checks or writes and reports the original return.
    defs={n.name:n for n in nodes}
    wanted={"check_calls"}
    while True:
        enlarged=wanted | {x.func.id for name in wanted for x in ast.walk(defs[name])
                           if isinstance(x,ast.Call) and isinstance(x.func,ast.Name)
                           and x.func.id in defs}
        if enlarged==wanted:break
        wanted=enlarged
    entry=ast.parse("def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    return check_calls(w)\n").body[0]
    return lower([entry]+[n for n in nodes if n.name in wanted],"sparse_callgraph_probe")

def generate(root,out):
    import sys
    sys.path.insert(0,str(root))
    from tools import generate_hia_selfhost as legacy
    from tools import generate_hia_selfhost_keyword_modules as keyword
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    for rel,pin in PINS.items():
        require(digest((root/rel).read_bytes())==pin,"exact source pin "+rel)
    require((legacy.CBASE,legacy.CSTATE)==(858368,874752),"exact graph layout")
    out.mkdir(mode=0o700)
    details={}
    profiles=(("classic", "selfhost",ast.parse(legacy.source_program()).body),
              ("keyword","selfhost_keyword_core",keyword.semantic_nodes()))
    for profile,module,nodes in profiles:
        after,index=selected_nodes(nodes)
        old_doc=keyword.lower(nodes,module)
        old=render_assembly(old_doc).encode()
        require(old==(root/"examples/hia_bootstrap"/(module+".hepta")).read_bytes(),
                "ordinary author exact "+profile)
        new_doc=keyword.lower(after,module)
        changed=[b["name"] for a,b in zip(old_doc["functions"],new_doc["functions"],strict=True) if a!=b]
        require(changed==["f"+str(index)],"only changed exact checker Core "+profile)
        new=render_assembly(new_doc).encode()
        assemble_program(new)
        old_probe=render_assembly(fixture(nodes,keyword.lower)).encode()
        new_probe=render_assembly(fixture(after,keyword.lower)).encode()
        assemble_program(old_probe); assemble_program(new_probe)
        for label,raw in (("original.hepta",old),("candidate.hepta",new),
                          ("original-probe.hepta",old_probe),("candidate-probe.hepta",new_probe)):
            with (out/(profile+"-"+label)).open("xb") as f:f.write(raw)
        old_blocks=sum(len(f["blocks"]) for f in old_doc["functions"])
        new_blocks=sum(len(f["blocks"]) for f in new_doc["functions"])
        require(new_blocks<=1536,"candidate exceeds original block limit")
        details[profile]={"old_source_sha256":digest(old),"new_source_sha256":digest(new),
                          "old_probe_sha256":digest(old_probe),"new_probe_sha256":digest(new_probe),
                          "changed_function":changed[0],"old_blocks":old_blocks,"new_blocks":new_blocks}
    require(render_assembly(legacy.document()[0]).encode()==(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),
            "ordinary classic author unchanged")
    require(render_assembly(keyword.lower(keyword.semantic_nodes(),"selfhost_keyword_core")).encode()==
            (root/"examples/hia_bootstrap/selfhost_keyword_core.hepta").read_bytes(),
            "ordinary keyword author unchanged")
    with (out/"generation.json").open("x") as f:
        json.dump({"pins":PINS,"profiles":details,"default_unchanged":True},f,sort_keys=True,indent=2);f.write("\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--explicit-sparse-callgraph",action="store_true",required=True)
    a=p.parse_args()
    generate(a.root.resolve(),a.output.resolve())
