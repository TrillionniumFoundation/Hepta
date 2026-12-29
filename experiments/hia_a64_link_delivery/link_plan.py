"""Keep the encoder jobs unchanged and consume their .o files on the device that created them."""
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author_link import old,linked,template,linker,counterpart,CALLER,SLOT,START,SIZE,pin,cold,canonical,need

PRIOR="360155314dd122ebd5aaca359865bb8c3007bf214a7fbd5afe25f141fb7cebe7"


def make(root):
    s,plan=old.make(root)
    need(pin(canonical(plan))==PRIOR,"same four original encoder programs")
    from plan import scalar_q
    import cli
    source,caller,code,at,sites=template()
    need(pin(caller)==CALLER and len(code)==SLOT+SIZE and at==START and
         sites==[(1884+i*108,3036) for i in range(6)]+[(2564,SLOT),(2656,3840)],"fixed external call")
    rows={}
    cases=[]
    for i,f in enumerate(scalar_q.fixtures()):
        name=f["name"]
        obj=s.tools.objects[name]
        image,text,body=linked(caller,code,obj,name)
        query=bytearray()
        answer=bytearray()
        for case in f["cases"]:
            values=case["arguments"]
            query.extend(pack("<6Q",*values,*([0]*(6-len(values)))))
            answer.extend(pack("<Q",case["expected"]))
        counterpart_src=counterpart(f["document"])
        row=SimpleNamespace(name=name,key=chr(97+i),obj=obj,image=image,text=text,body=body,host=counterpart_src,
                            query=bytes(query),answer=bytes(answer))
        rows[name]=row
        cases.append([name,row.key,len(obj),pin(obj),len(body),pin(body),pin(text),pin(image),
                      len(f["cases"]),pin(row.query),pin(row.answer),pin(row.host)])
    need(len(rows)==11 and sum(r[8] for r in cases)==868,"complete original case set")
    link_src=linker([row.obj for row in rows.values()])
    builder=cli.product(link_src)
    files,outputs=s.package
    base=files["pipeline"].decode().splitlines()
    pipe=[]
    index=0
    for line in base:
        pipe.append(line)
        if line!="cat call.audit call.out call.normal":
            continue
        task=s.tools.rows[index]
        index+=1
        if task[1]!="arm64_object_container" or task[5]:
            continue
        row=rows[task[0].removeprefix("arm64_object_container-")]
        target=row.key+".o"
        pipe.extend([f"tail -c +9 call.out > {target}",f"check {target} {pin(row.obj)}"])
        outputs.add(target)
    need(index==len(s.tools.rows) and len(pipe)-len(base)==22,"eleven local outputs")
    files["pipeline"]=("\n".join(pipe)+"\n").encode()
    files.update({"caller.hepta":source,"linker.hepta":link_src})
    lines=["set -eu","umask 077","export LC_ALL=C",
           'check() { mark=$(sha256sum "$1") || exit 210; [ "$(printf %.64s "$mark")" = "$2" ] || exit "$3"; }']
    commands=[]
    def call(tag,app,identity,text,input_file,request,target,body,status=0,flag=0,plain=False):
        prefix="" if app.startswith("..") else "./"
        lines.extend([f"check {app} {identity} {180+len(commands)}",f"check {input_file} {pin(request)} {140+len(commands)}","code=0",
                      f"{prefix}{app} --audit < {input_file} > {target} 2> link.audit || code=$?",
                      f'[ "$code" = {status} ] || exit {220+len(commands)}',f"check {target} {pin(body)} {100+len(commands)}",
                      "printf '%03d' \"$code\"",f"cat {input_file} link.audit {target}"])
        if plain:
            lines.extend(["rc=0",f"{prefix}{app} < {input_file} > link.normal 2> link.err || rc=$?",
                          f'[ "$rc" = "$code" ] && [ ! -s link.err ] && cmp {target} link.normal || exit 213',
                          "printf '%03d' \"$rc\"","cat link.normal"])
        lines.extend([f"check {app} {identity} {180+len(commands)}",f"check {input_file} {pin(request)} {140+len(commands)}"])
        commands.append((tag,app,text,request,body,status,flag,plain))
    for name,src,output in (("caller",source,caller),("linker",link_src,builder[0])):
        call("build-"+name,"../source/stage3",cold.IMAGE,s.images["stage3"][1],
             name+".hepta",src,name,output)
    lines.append("chmod 500 linker")
    outputs.update(("linker","caller","link.in","link.audit","link.err","link.normal","link.out","refusal"))
    def apply(tag,request,target,body=b"",flag=0):
        call(tag,"linker",pin(builder[0]),builder[1],"link.in",request,target,body,
             status=0 if body else 75,flag=flag)
    a,b=list(rows.values())[:2]
    lines.append("printf a > link.in")
    apply("short",b"a","refusal",flag=1)
    lines.append("printf z > link.in; cat caller a.o >> link.in")
    apply("unknown",b"z"+caller+a.obj,"refusal",flag=1)
    lines.append("printf a > link.in; cat caller b.o >> link.in")
    apply("wrong-object",b"a"+caller+b.obj,"refusal")
    lines.append("printf ax > link.in; tail -c +2 caller >> link.in; cat a.o >> link.in")
    apply("wrong-caller",b"ax"+caller[1:]+a.obj,"refusal")
    lines.append("printf a > link.in; cat caller >> link.in; head -c 512 a.o >> link.in")
    apply("truncated",b"a"+caller+a.obj[:512],"refusal")
    for row in rows.values():
        prefix=row.key
        exe=prefix+".linked"
        outputs.add(exe)
        lines.append(f"printf {prefix} > link.in; cat caller {prefix}.o >> link.in")
        apply("link-"+prefix,prefix.encode()+caller+row.obj,exe,row.image)
        lines.append(f"chmod 500 {exe}")
        path=prefix+".cases"
        files[path]=row.query
        call("run-"+prefix,exe,pin(row.image),row.text,path,row.query,"link.out",row.answer,plain=True)
    files["tiny.cases"]=a.query[:47]
    call("short-cases","a.linked",pin(a.image),a.text,"tiny.cases",a.query[:47],"refusal",b"",75,1,True)
    files["link-driver"]=("\n".join(lines)+"\n").encode()
    files["driver"]+=b"sh link-driver\n"
    need(all(b"\x7fELF" not in data for data in files.values()) and
         all(row.body not in data for row in rows.values() for data in files.values()),"no image or target text transfer")
    s.link=SimpleNamespace(rows=rows,commands=commands,source=link_src,builder=builder,caller=caller,entry=source)
    return s,dict(schema="hepta.hia.link-delivery-plan.v1",prior=PRIOR,inventory=old.flow.inventory(s,files),
                  pipeline=pin(files["pipeline"]),adapter=pin(files["link-driver"]),caller=pin(caller),
                  entry=pin(source),linker=[len(link_src),pin(link_src),len(builder[1]),pin(builder[1]),pin(builder[0])],
                  slot=[START,SLOT,SIZE],sites=[list(row) for row in sites],cases=cases,
                  observations=[[tag,app,len(text),pin(text),len(raw),pin(raw),len(out),pin(out),status,flag,plain]
                                 for tag,app,text,raw,out,status,flag,plain in commands])


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(meta)),meta["inventory"]["driver"],len(meta["observations"]),meta["linker"])
