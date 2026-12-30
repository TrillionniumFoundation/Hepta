# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare complete images, then run only the fixed arithmetic and scalar command examples."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from regression import NEW,command,pinned,digest,check

OLD="a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b"


def build_model(root,region,layout_dir):
    sys.path[:0]=[str(region),str(layout_dir)]
    import oracle,extend
    from model_entry import layout
    _,cli=extend.setup(root)
    def adapt(text,once):
        original=oracle.admit_units(text,once)
        return once(original,
            'all(v["name"] == "v"+str(j) for j, v in enumerate(f["params"]))',
            'len({number(v["name"]) for v in f["params"]})==len(f["params"])')
    return cli.bind(oracle.model,admit_units=adapt)(root),layout


def sample(ids,entry):
    ps=",".join(f"v{i}:u32" for i in ids)
    ins,out,tmp=entry
    first=f"v{ins}:readbuf,v{out}:mutbuf,v{tmp}:mutbuf"
    effect=" -> (u32) effects(read,write,trap) entry(b0)"
    args=",".join(f"v{i+10}" for i in range(len(ids)))
    lines=["hia-asm.v1 hepta.hia.program.v9 arguments",
           f"fn f0({first})"+effect,f"block b0({first})"]
    for i in range(len(ids)):
        lines.append('  v%d:u32 = const() {"value":%d}'%(10+i,2*i+7))
    lines+=['  v8:u32 = call('+args+') {"function":"f1"}',"  ret(v8)","end",
            f"fn f1({ps})"+effect, f"block b0({ps})",
            f"  v99:u32 = int.sub.wrap(v{ids[-1]},v{ids[0]})",
            "  ret(v99)","end"]
    return ("\n".join(lines)+"\n").encode()


def run(root,region,dual,old,new,census):
    product,layout=build_model(root,region,dual)
    from exercises import machine, PAD
    sys.path.insert(0,str(census))
    from fragments import complete
    before=old/"hia"
    after=new/"hia"
    pinned(before,OLD)
    tool=pinned(after,NEW)
    src=(new/"src/compiler.hepta").read_bytes()
    modules=[src]+[(old/"src"/(n+".hepta")).read_bytes() for n in ("join","plan")]
    bodies=[]
    for m in modules:
        image,body=product(m)
        check(command(before,m)==image==command(after,m),"component")
        bodies.append(body)
    header,size,entry=layout([len(b) for b in bodies])
    check(tool==(header+b"".join(bodies)).ljust(size,b"\0"),"layout")
    result=dict(compiler=NEW,modules=list(map(digest,modules)),entry_bytes=entry,objects={},tests=[])
    directory=root/"experiments/hia_arm64_scalar_command"
    prefix=directory/"entry.hepta.inc"
    raw=complete(root,prefix,prefix.read_bytes())
    check(command(before,raw,2)==b"","unexpected old output")
    expected,body=product(raw)
    check(command(after,raw)==expected and digest(expected)==
          "fdf92e0e0961376715d143bf7325c0f40f407342f740b6ddb872933780a9903d","merged")
    result.update(command=digest(expected),command_bytes=len(expected),code_bytes=len(body))
    with TemporaryDirectory() as folder:
        exe=Path(folder)/"case"
        exe.write_bytes(expected)
        exe.chmod(0o500)
        inp=pinned(directory/"portable.json","f05765f5066680eb4d67f71a1b30cb4b76d6715fbd1f30ef87095a9d6b5ea732")
        products=pinned(directory/"products.sha256","224db1638fc6e01606775068dc833c89df719a9b7de4110331a8ed5239d49368")
        table={key:val for val,key in (l.split() for l in products.decode().splitlines())}
        for name in ("linux64","android","macos13","ios16.0"):
            obj=command(exe,name.encode()+b"\n"+inp)
            check(digest(obj)==table[name+".o"],name)
            result["objects"][name]=digest(obj)
        for ids,entry_ids in [
            ([0,1],[0,1,2]),([1,0],[0,1,2]),([0,124],[0,1,2]),
            ([3,2,1,0],[2,1,0]),([1983,1984],[100,110,111]),
            ([0,3519],[3519,3518,3517]),(list(reversed(range(64))),[0,1,2])]:
            code=sample(ids,entry_ids)
            expect=PAD*(2*(len(ids)-1))
            image,_=product(code)
            machine(code,expect)
            check(command(after,code)==image,ids)
            old_ok=ids==list(range(len(ids))) and entry_ids==[0,1,2]
            check(command(before,code,0 if old_ok else 2)==(image if old_ok else b""),ids)
            exe.unlink()
            exe.write_bytes(image)
            exe.chmod(0o500)
            check(command(exe,b"")==expect,ids)
            result["tests"].append(dict(source=digest(code),elf=digest(image),
                                        arity=len(ids),length=len(expect),old=old_ok))
    # Pass both two-word buffer descriptors across a non-tail call.
    code=b"""hia-asm.v1 hepta.hia.program.v9 buffers
fn f0(v3519:readbuf,v1984:mutbuf,v22:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v3519:readbuf,v1984:mutbuf,v22:mutbuf)
  v0:u32 = call(v1984,v3519) {"function":"f1"}
  ret(v0)
end
fn f1(v34:mutbuf,v3518:readbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v34:mutbuf,v3518:readbuf)
  v0:usize = const() {"value":0}
  v1:usize = buffer.len(v3518)
  _ = buffer.copy_range(v34,v3518,v0,v0,v1)
  v2:u32 = int.cast(v1) {"mode":"wrap"}
  ret(v2)
end
"""
    from exercises import DATA
    machine(code,DATA)
    image,_=product(code)
    command(before,code,2)
    check(command(after,code)==image,"buffer parameters")
    with TemporaryDirectory() as folder:
        exe=Path(folder)/"buffer"
        exe.write_bytes(image)
        exe.chmod(0o500)
        lengths=[1,3,7,8,9,15,16,17,63,97,254,255,256,4096]
        for n in lengths:
            data=(DATA*(1+n//len(DATA)))[:n]
            check(command(exe,data)==data,("copy",n))
        result["buffers"]=dict(source=digest(code),image=digest(image),lengths=lengths)
    base=sample([0,124],[0,1,2])
    controls=[
        base.replace(b"v124",b"v0"),
        base.replace(b"v124",b"v3520"),
        base.replace(b"v124:u32",b"v7:u32",1),
        base.replace(b"v0:u32,v124:u32",b"v124:u32,v0:u32",1),
        base.replace(b"v124:u32",b"v124:u8",1),
        base.replace(b"v124:u32",b"v124:usize",1).replace(b"v124:u32",b"v124:u64"),
        base.replace(b"v0:readbuf",b"v0:mutbuf",1),
        base.replace(b"v0:u32,v124:u32",b"v0:u32",1),
        base.replace(b"v0:u32,v124:u32",b"v0:u32,v124:u32,v125:u32",1),
        sample(list(range(65)),[0,1,2])]
    for raw in controls:
        command(after,raw,2)
    result["rejected"]=list(map(digest,controls))
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
