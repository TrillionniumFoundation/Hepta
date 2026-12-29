"""Produce Mach-O files with the same published Android container and ARM64 text."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
LINK=HERE.parent/"hia_a64_link_delivery"
sys.path[:0]=[str(HERE),str(LINK)]
import link_flow as prior
from link_flow import old,need,pin,canonical,cold

PRIOR="4555704df5b23117a7d2d182c9a08656134e60410576f5c0cd3026a434b25df1"
NAME="arm64_object_container"


def make(root):
    s,base=prior.make(root)
    need(pin(canonical(base))==PRIOR,"original Android links")
    from plan import scalar_q
    from hepta.hia_program import verify_program
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    from tools.qualify_hia_macos_arm64_scalar import macho_function
    image,code=s.tools.images[NAME]
    files,outputs=s.package
    lines=["set -eu","umask 077","export LC_ALL=C",
           'check() { mark=$(sha256sum "$1") || exit 180; [ "$(printf %.64s "$mark")" = "$2" ] || exit 181; }']
    accesses=[]
    entries=[]
    for fixture in scalar_q.fixtures():
        name=fixture["name"]
        row=s.link.rows[name]
        original=s.tools.raw[NAME+"-"+name]
        checked=verify_program(scalar_q.canonical(fixture["document"]))
        direct=emit_macos_arm64_scalar_object(checked)
        obj=direct.object_bytes
        need(direct.text_bytes==row.body==macho_function(obj,name,len(row.body)) and
             original==pack("<8s7Q",b"HIAA64O1",1,len(name),len(row.body),0,0,0,0)+name.encode()+row.body,
             "same instruction sequence "+name)
        header=original[:8]+pack("<Q",2)+original[16:-len(row.body)]
        raw=header+row.body
        body=pack("<Q",len(obj))+obj
        key=row.key
        h=key+".darwin"
        files[h]=header
        lines.extend([f"check {key}.o {pin(row.obj)}",f"cat {h} > apple.in",
                      f"tail -c +65 {key}.o | head -c {len(row.body)} >> apple.in",
                      f"check apple.in {pin(raw)}",f"check d.artifact {pin(image)}",
                      "./d.artifact --audit --cursor=4104 < apple.in > apple.out 2> apple.audit",
                      "./d.artifact --cursor=4104 < apple.in > apple.plain 2> apple.err",
                      "[ ! -s apple.err ] && cmp apple.out apple.plain || exit 183",
                      f"check apple.plain {pin(body)}",f"check d.artifact {pin(image)}",
                      f"tail -c +9 apple.plain > {key}.macho",f"check {key}.macho {pin(obj)}",
                      f"cat apple.in apple.audit apple.out apple.plain {key}.macho"])
        accesses.append((name,raw,body,obj))
        entries.append([name,key,len(row.body),pin(row.body),len(obj),pin(obj),len(raw),pin(raw),pin(body)])
        outputs.add(key+".macho")
    outputs.update(("apple.in","apple.out","apple.audit","apple.plain","apple.err"))
    files["apple-driver"]=("\n".join(lines)+"\n").encode()
    files["driver"]+=b"sh apple-driver\n"
    need(all(b"\x7fELF" not in data and b"\xcf\xfa\xed\xfe" not in data for data in files.values())
         and all(row.body not in data for row in s.link.rows.values() for data in files.values()),
         "neither object nor program text upload")
    s.apple=SimpleNamespace(accesses=accesses,code=code)
    return s,dict(schema="hepta.hia.darwin-delivery-plan.v1",prior=PRIOR,container=pin(image),
                  wrapper=pin(files["apple-driver"]),entries=entries,inventory=old.flow.inventory(s,files))


def blocks(s,text=None):
    code=s.apple.code if text is None else text
    return [(name,raw+code+pack("<Q",0),pack("<Q",0)+code+body*2+obj) for name,raw,body,obj in s.apple.accesses]


def verify(s,raw):
    rows=blocks(s)
    n=old.span(rows)
    data=raw[-n:]
    s.darwin=old.metrics(rows,data)
    clocks,exports=prior.verify(s,raw[:-n])
    offset=0
    for (name,head,tail),(_,request,body,obj) in zip(rows,s.apple.accesses,strict=True):
        offset+=len(head)+8+len(tail)
        actual=data[offset-len(obj):offset]
        need(actual==obj,"actual Mach-O publication "+name)
        exports["macho-"+name]=actual
    need(len(exports)==48,"all exports")
    return clocks,exports


def report(s,files,clocks,exports):
    return dict(prior.report(s,files,clocks,exports),darwin=s.darwin)


def rebuild(s,doc):
    return prior.rebuild(s,doc)+old.render(blocks(s),doc["darwin"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(meta)),meta["inventory"]["driver"],len(meta["entries"]),flush=True)
    print(meta["entries"][0])
