"""Consume a real HIA caller with eight internal and one cross-object CALL26 relocations."""
from pathlib import Path
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rela_author import (prior,old,pin,need,canonical,cold,pack,caller,write_source,link_source,
                         expected,WRITER,PATCHER,LENGTH,ALIGNED)

PRIOR="4555704df5b23117a7d2d182c9a08656134e60410576f5c0cd3026a434b25df1"


def make(root):
    s,base=prior.make(root)
    need(pin(canonical(base))==PRIOR,"original zero-relocation inputs")
    import cli
    c=caller()
    writer=write_source(c)
    linker=link_source(c,s.link.rows)
    programs={"r-writer":writer,"r-linker":linker}
    images={k:cli.product(src) for k,src in programs.items()}
    files,outputs=s.package
    lines=["set -eu","umask 077","export LC_ALL=C",
           'check() { v=$(sha256sum "$1") || exit 210; [ "$(printf %.64s "$v")" = "$2" ] || exit "$3"; }']
    commands=[]
    def call(tag,app,source,request,path,body,status=0,plain=False):
        exe,code=s.images["stage3"] if app=="../source/stage3" else images[app]
        prefix="" if app.startswith("..") else "./"
        pos=len(commands)
        lines.extend([f"check {app} {pin(exe)} {120+pos}",f"check {source} {pin(request)} {160+pos}","status=0",
                      f"{prefix}{app} --audit < {source} > {path} 2> r.audit || status=$?",
                      f'[ "$status" = {status} ] || exit {70+pos}',f"check {path} {pin(body)} {210+pos}",
                      "printf '%03d' \"$status\"",f"cat {source} r.audit {path}"])
        if plain:
            lines.extend([f"{prefix}{app} < {source} > r.normal 2> r.err",
                          f"[ ! -s r.err ] && cmp {path} r.normal || exit 252","cat r.normal"])
        lines.extend([f"check {app} {pin(exe)} {120+pos}",f"check {source} {pin(request)} {160+pos}"])
        commands.append((tag,app,code,request,body,status,plain))
    for name,src in programs.items():
        files[name+".hepta"]=src
        outputs.add(name)
        call("build-"+name,"../source/stage3",name+".hepta",src,name,images[name][0])
        lines.append("chmod 500 "+name)
    outputs.update(("r.audit","r.normal","r.err","r.caller","r.input","r.bad","r.out"))
    call("emit","r-writer","caller",c.base,"r.caller",c.obj,plain=True)
    cases=[]
    for idx,row in enumerate(s.link.rows.values()):
        key=row.key
        path="r."+key
        outputs.add(path)
        flag=pack("<Q",idx)
        files[key+".unit"]=flag
        lines.append(f"cat {key}.unit caller r.caller {key}.o > r.input")
        image,text=images[path]=expected(c,row.body)
        call("link-"+key,"r-linker","r.input",flag+c.base+c.obj+row.obj,path,image)
        lines.append(f"chmod 500 {path}")
        call("run-"+key,path,key+".cases",row.query,"r.out",row.answer,plain=True)
        cases.append([row.name,key,len(row.body),pin(row.body),pin(text),pin(image),len(row.answer)//8,pin(row.answer)])
    first=next(iter(s.link.rows.values()))
    for name,(at,value,raw) in c.damaged.items():
        lines.extend([f"head -c {at} r.caller > r.bad",f"printf '\\{value:03o}' >> r.bad",
                      f"tail -c +{at+2} r.caller >> r.bad","cat a.unit caller r.bad a.o > r.input"])
        call(name,"r-linker","r.input",bytes(8)+c.base+raw+first.obj,"r.out",b"",status=75)
    files["r-driver"]=("\n".join(lines)+"\n").encode()
    files["driver"]+=b"sh r-driver\n"
    need(not set(files).intersection(outputs) and all(b"\x7fELF" not in raw and
         all(row.body not in raw for row in s.link.rows.values()) for raw in files.values()),
         "source and data only")
    s.rela=SimpleNamespace(c=c,programs=programs,images=images,commands=commands)
    return s,dict(schema="hepta.hia.relocation-plan.v1",prior=PRIOR,inventory=old.flow.inventory(s,files),
                  adapter=pin(files["r-driver"]),writer=WRITER,patcher=PATCHER,
                  programs={k:[len(v),pin(v),len(images[k][0]),pin(images[k][0]),len(images[k][1]),pin(images[k][1])]
                            for k,v in programs.items()},object=[len(c.obj),pin(c.obj)],locations=[c.rela,c.sh,LENGTH,ALIGNED],
                  text=pin(c.raw),symbols=c.symbols,relocations=c.rel,cases=cases,
                  controls={k:[a,v,pin(d)] for k,(a,v,d) in c.damaged.items()},
                  observations=[[tag,app,len(code),pin(code),len(request),pin(request),len(out),pin(out),status,plain]
                                for tag,app,code,request,out,status,plain in commands])


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(meta)),meta["inventory"]["driver"],len(meta["observations"]),meta["object"])
