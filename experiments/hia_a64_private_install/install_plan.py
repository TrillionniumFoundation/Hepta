"""Apply version changes to 18 physical private files and use the approved installed binaries."""
from pathlib import Path
from types import SimpleNamespace
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from install_author import prior,products,inventory,policy,need,pin,cold,canonical,pack,old
from install_actions import adapter,scenario,lines

PREVIOUS="72ffc6800c49d1cd844340232501f53bddf5c00dad793b68cb108c790d75f8e9"

HEADER=["set -eu","umask 077","export LC_ALL=C",
        'check() { v=$(sha256sum "$1") || exit 201; [ "$(printf %.64s "$v")" = "$2" ] || exit "$3"; }']


def probe(s,state,files,outputs):
    body=HEADER+['printf "%s%s" "$1" "$2"','case "$1$2" in']
    commands={}
    for v in ("A","B"):
        for mode in ("full","smoke"):
            body.append(v+mode+")")
            ops=commands[v,mode]=[]
            def run(tag,app,path,request,result,target="i-out"):
                exe,code=state.slots[v][app][1]
                name="./"+v+"."+app
                code_pin=pin(exe)
                body.extend([f"check {name} {code_pin} 203",f"check {path} {pin(request)} 204",
                             f"{name} --audit < {path} > {target} 2> i-audit",
                             f"check {target} {pin(result)} 205",
                             f"{name} < {path} > i-plain 2> i-stderr",
                             f"[ ! -s i-stderr ] && cmp {target} i-plain || exit 206",
                             f"check {name} {code_pin} 207",f"check {path} {pin(request)} 208",
                             f"cat {path} i-audit {target} i-plain"])
                ops.append((tag,app,code,request,result))
            rows=list(s.link.rows.values())
            k=rows[-1]
            if mode=="full":
                run("self","compiler","../source/cli.hepta",cold.files()["cli.hepta"],s.images["stage3"][0])
                if v=="B":
                    for key in old.TOOLS:
                        run("rebuild-"+key,"compiler",key+".hepta",s.q.rows[key][1],s.q.rows[key][2])
                        body.append("cmp i-out B.tool-"+key)
                    body.append("sh i-encoder")
                    ops.append(("pipeline",None,None,None,None))
                    run("emit","writer","caller",s.link.caller,s.rela.c.obj,"i-caller")
                    body.append("cat k.unit caller i-caller i-k.o > i-args")
                    raw=pack("<Q",10)+s.link.caller+s.rela.c.obj+k.obj
                else:
                    body.append("printf k > i-args; cat caller k.o >> i-args")
                    raw=b"k"+s.link.caller+k.obj
                run("link","linker","i-args",raw,state.slots[v]["scalar-k"][1][0])
                body.append("cmp i-out "+v+".scalar-k")
            for row in (rows if mode=="full" else [k]):
                run("run-"+row.key,"scalar-"+row.key,row.key+".cases",row.query,row.answer)
            body.append(";;")
    body.extend(["*) exit 209 ;;","esac"])
    # The new pipeline writes to separate object and intermediate paths.
    pipeline=files["pipeline"].decode()
    for label in old.TOOLS:
        pipeline=pipeline.replace(label+".artifact","B.tool-"+label)
    def rename(m):
        new="i-"+m.group()
        outputs.add(new)
        return new
    pipeline=re.sub(r"(?<![\w.-])(?:p\d+|[a-k]\.o)(?![\w.-])",rename,pipeline)
    need(len(re.findall(r"> i-[a-k]\.o",pipeline))==11 and ".artifact" not in pipeline,
         "separate installed encoder pipeline")
    files["i-encoder"]=pipeline.encode()
    files["i-test"]=("\n".join(body)+"\n").encode()
    state.calls=commands


def make(root):
    import cli
    s,previous=prior.make(root)
    need(pin(canonical(previous))==PREVIOUS,"original device relocation plan")
    files,outputs=s.package
    state=s.install=SimpleNamespace(slots=products(s),tiny=pin(files["tiny.cases"]))
    source=files["i-policy.hepta"]=policy(state.slots)
    state.image=cli.product(source)
    state.source=source
    state.script,state.events,writes=scenario(state)
    probe(s,state,files,outputs)
    files["i-activate"]=adapter(state)
    files["i-scenario"]=state.script
    outputs.update("i-"+name for name in ("active","pending","next","stage","request","decision","measure","policy",
                    "out","audit","plain","stderr","caller","args"))
    outputs.update(v+"."+name for v,slot in state.slots.items() for name in slot)
    setup=HEADER+[f"check ../source/stage3 {cold.IMAGE} 210",f"check i-policy.hepta {pin(source)} 211",
                  "../source/stage3 --audit < i-policy.hepta > i-policy 2> i-audit",
                  f"check i-policy {pin(state.image[0])} 212","cat i-audit i-policy","chmod 500 i-policy",
                  "sh i-scenario"]
    files["i-setup"]=("\n".join(setup)+"\n").encode()
    files["driver"]+=b"sh i-setup\n"
    need(not set(files).intersection(outputs) and all(b"\x7fELF" not in raw and
         all(row.body not in raw for row in s.link.rows.values()) for raw in files.values()),
         "source and data only")
    return s,dict(schema="hepta.hia.private-install-plan.v1",prior=PREVIOUS,inventory=old.flow.inventory(s,files),
        files={k:pin(v) for k,v in files.items() if k.startswith("i-")},
        policy=[len(source),pin(source),len(state.image[0]),pin(state.image[0]),len(state.image[1]),pin(state.image[1])],
        slot_hashes={v:pin(inventory(slot)) for v,slot in state.slots.items()},
        slots={v:[[name,path,len(exe),pin(exe),len(code),pin(code)] for name,(path,(exe,code)) in slot.items()]
               for v,slot in state.slots.items()},actions=lines(state),writes=writes,
        probes={v+mode:[[tag,app,len(request),pin(request),len(result),pin(result)]
                        for tag,app,code,request,result in rows if app] for (v,mode),rows in state.calls.items()})


if __name__=="__main__":
    s,plan=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(plan)),plan["inventory"]["driver"],len(plan["actions"]),plan["policy"])
