"""Run the actual queued products, preserving the existing packet and cursor ABIs."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace,FunctionType
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from tool_plan import prepare,queue,events,flow,TOOLS,need,pin,canonical,cold,CLI
from recovery_flow import metrics,render


def pipeline(s,host=None):
    t=s.tools
    files={}
    outputs={"call.in","call.audit","call.err","call.out","call.normal"}
    lines=["set -eu","export LC_ALL=C","umask 077",
           'check() { mark=$(sha256sum "$1") || exit 180; [ "$(printf %.64s "$mark")" = "$2" ] || exit 181; }']
    addresses={tool:(label+".artifact",pin(t.images[tool][0])) for label,(tool,cap) in TOOLS.items()}
    if host:
        addresses=host
    links=[]
    seen={}
    def save(raw):
        name="input-"+pin(raw)[:24]
        need(name not in files or files[name]==raw,"unique data")
        files[name]=raw
        return name
    for i,(name,tool,n,digest,cap,status,rc,size,output,plain) in enumerate(t.rows):
        flags,parts=t.trials[name]
        exe,identity=addresses[tool]
        if parts:
            lines.append(": > call.in")
            for part in parts:
                if isinstance(part,bytes):
                    lines.append("cat "+save(part)+" >> call.in")
                else:
                    other,at,count=part
                    lines.append(f"tail -c +{at+1} {seen[other]} | head -c {count} >> call.in")
                    links.append([other,name,at,count])
            path="call.in"
        else:
            path=save(t.raw[name])
        option=" ".join(flags)
        lines.extend([f"check {exe} {identity}",f"check {path} {digest}","audit=0","plain=0",
                      f"./{exe} --audit {option} < {path} > call.out 2> call.audit || audit=$?",
                      f"./{exe} {option} < {path} > call.normal 2> call.err || plain=$?",
                      f'[ "$audit" = {status} ] && [ "$audit" = "$plain" ] && [ ! -s call.err ] || exit 182',
                      "cmp call.out call.normal || exit 183",f"check call.out {output}",
                      f"check {exe} {identity}",f"check {path} {digest}",
                      "printf '%03d%03d' \"$audit\" \"$plain\"","cat call.audit call.out call.normal"])
        if name in t.saved:
            saved="p"+str(i)
            seen[name]=saved
            lines.append("mv call.out "+saved)
            outputs.add(saved)
    files["pipeline"]=("\n".join(lines)+"\n").encode()
    need(len(links)==52,"eleven packets, ten lowerings and 31 fragments")
    return files,outputs,links


def make(root):
    s=prepare(root)
    files,outputs=flow.recipe(s)
    extra,paths,s.steps,ops=queue(s)
    tests,work,links=pipeline(s)
    for other in (extra,tests):
        need(not set(other).intersection(files),"disjoint input files")
        files.update(other)
    outputs.update(paths|work)
    files["driver"]+=f"check ../source/stage3 {cold.IMAGE} 207\nsh q-driver\nsh pipeline\n".encode()
    need(not set(files).intersection(outputs) and all(b"\x7fELF" not in data for data in files.values()),
         "source and data inputs only")
    s.package=files,outputs
    schedule=dict(schema="hepta.hia.tool-delivery-plan.v1",inventory=flow.inventory(s,files),
                  programs=s.docs,tools=s.tools.docs,requests=s.tools.rows,links=links,events=events(s.steps),
                  operations=ops,catalog=pin(s.q.catalog),config=pin(s.q.config),metadata=pin(s.q.metadata),
                  adapter=pin(files["q-worker"]),queue=pin(files["q-driver"]),pipeline=pin(files["pipeline"]),
                  subjects=pin((CLI/"subjects.json").read_bytes()),tasks=pin((CLI/"tasks.json").read_bytes()),
                  physical={k:[name,cap,pin(s.q.rows[k][0]),pin(s.q.rows[k][1]),pin(s.q.rows[k][2])]
                            for k,(name,cap) in TOOLS.items()},
                  objects={k:[len(data),pin(data)] for k,data in s.tools.objects.items()})
    return s,schedule


def queue_blocks(s,host=False):
    blocks=[]
    for name,key,request,body in s.steps:
        if not name:
            blocks.append(("",body,b""))
        elif host:
            blocks.append(("",b"000"+request+body,b""))
        else:
            text=s.images[key][1]
            blocks.append((name,b"000"+request+text+pack("<Q",len(body)),pack("<Q",0)+text+body))
    return blocks


def calls(s,local=None):
    blocks=[]
    for name,tool,n,digest,cap,status,rc,size,output,plain in s.tools.rows:
        code=s.tools.images[tool][1] if local is None else local[tool]
        body=s.tools.expected[name]
        need(len(body)==size and pin(body)==output,"known result "+name)
        flag=int(bool(status) and bool(cap))
        prefix=f"{status:03d}{status:03d}".encode()+code+pack("<Q",rc)
        blocks.append((name,prefix,pack("<Q",flag)+code+body*2))
    return blocks


def span(blocks):
    return sum(len(a)+len(b)+(8 if tag else 0) for tag,a,b in blocks)


def products(s,queue_data,call_data,local=None):
    out={}
    offset=0
    for tag,head,tail in queue_blocks(s,local is not None):
        if not tag and head.startswith(b"\x7fELF"):
            key=next(key for key,row in s.q.rows.items() if head==row[2])
            name="tool-"+TOOLS[key][0]
            actual=queue_data[offset:offset+len(head)]
            need(name not in out and actual==head,"published "+name)
            out[name]=actual
        offset+=len(head)+len(tail)+(8 if tag else 0)
    offset=0
    marker="arm64_object_container-"
    for (tag,head,tail),row in zip(calls(s,local),s.tools.rows,strict=True):
        offset+=len(head)+8+len(tail)
        if not tag.startswith(marker) or row[5]:
            continue
        name=tag[len(marker):]
        actual=call_data[offset-row[7]+8:offset]
        need(actual==s.tools.objects[name] and actual[:4]==b"\x7fELF","actual scalar ELF "+name)
        out["object-"+name]=actual
    need(len(out)==len(TOOLS)+11,"all published products")
    return out


def verify(s,raw):
    first,second=queue_blocks(s),calls(s)
    n,m=span(first),span(second)
    boot=raw[:-n-m]
    observed=raw[-n-m:-m]
    tests=raw[-m:]
    verify_boot=FunctionType(flow.verify.__code__,dict(flow.verify.__globals__,EXPORT=()))
    clocks,_=verify_boot(s,boot)
    s.queue=metrics(first,observed)
    s.pairs=metrics(second,tests)
    return clocks,products(s,observed,tests)


def report(s,files,clocks,exports):
    return dict(flow.report(s,files,clocks,exports),queue=s.queue,pairs=s.pairs)


def rebuild(s,doc):
    return (flow.rebuild(s,doc["samples"],{})+render(queue_blocks(s),doc["queue"])+
            render(calls(s),doc["pairs"]))


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)


if __name__=="__main__":
    s,plan=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(plan)),plan["inventory"]["driver"],len(plan["requests"]),len(plan["objects"]))
    print(span(queue_blocks(s)),span(calls(s)))
