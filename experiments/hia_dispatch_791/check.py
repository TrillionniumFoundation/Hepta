"""Read back the linked image and exercise only pinned compiler inputs. Never run user code."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

MODULES=("prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat "
         "render.flat render-flat.flat enum lower pack linker fp64 wide legacy").split()
SYMS=("probe prefix normalize emit frontend gate admit version render render_flat "
      "records tasks pack link fp64 wide legacy").split()
COMMAND="157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
BUNDLE="7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca"
ORIGINAL="e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9"
EXTENDED="4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2"
RESEARCH=[
    ("hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta", b"HBW1",
     "9ee31c2c1c9125c5104fea04249b54b5df15dbc50117b33bd3a7d4812aa28e13",
     "243add10a0b9841c1bb1f75a46139c30d0465fce18b0b0341419b1e8e5ae9453"),
    ("hia_live_scalar_a_20261221_0b80/selector.hepta", b"HBW1",
     "b9854aa06387c267f55b202a95b3d403a864e7b004693ff78ddea99f110e5ba8",
     "e75f0c0510c6dca1a29de96b5fccb77b3f7a06c5f55edb750aaa180f553587f5"),
    ("hia_newlp_f64_native_20261221_0b80/source/residual85.hepta", b"HBF1",
     "fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa",
     "22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd")]


def digest(data):
    return sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(path, expected):
    data=path.read_bytes()
    require(digest(data)==expected, path.name)
    return data


def word(n):
    return struct.pack("<Q", n)


def blob(data):
    return word(len(data))+data


def assemble(command, data, status=0, argv=()):
    result=subprocess.run([command,*argv], input=data, capture_output=True, timeout=120,
                          env={"LC_ALL":"C","PATH":""})
    require(result.returncode==status and not result.stderr,
            f"{command.name} {data[:12]!r}: expected {status}, got {result.returncode}")
    require(bool(result.stdout)==(status==0),"output/status mismatch")
    return result.stdout


def inspect_image(build, exe):
    # Reconstruct every interval from separate HIA ET_REL objects. These checks
    # accept only this static x86-64 layout, including absence of PT_INTERP.
    header=struct.unpack_from("<16sHHIQQQIHHHHHH",exe)
    require(header==(b"\x7fELF\x02\x01\x01"+bytes(9),2,62,1,0x4000e8,64,0,0,64,56,3,0,0,0),
            "ELF header")
    code,data,stack=[struct.unpack_from("<IIQQQQQQ",exe,64+56*i) for i in range(3)]
    require(code==(1,5,0,0x400000,0x400000,code[5],code[5],4096),"RX load")
    base=0x400000+len(exe)
    require(data==(1,6,len(exe),base,base,0,0,4096),"empty RW load")
    require(stack==(0x6474e551,6,0,0,0,0,0,16),"non-executable stack")
    startup=bytes.fromhex("31ed4883e4f0e80d0000004889c7b83c0000000f050f0b00")
    require(exe[232:256]==startup,"ELF startup")
    blocks=[]
    fixes=[]
    cursor=256
    for i,name in enumerate(["entry",*MODULES]):
        obj=(build/f"objects/{name}.o").read_bytes()
        shoff=struct.unpack_from("<Q",obj,40)[0]
        require(struct.unpack_from("<HH",obj,16)==(1,62) and
                struct.unpack_from("<HHH",obj,58)==(64,6,4),"ELF object shape")
        sections=[struct.unpack_from("<IIQQQQIIQQ",obj,shoff+64*j) for j in range(6)]
        def section(index):
            off,size=sections[index][4:6]
            require(off+size<=len(obj),"section extent")
            return obj[off:off+size]
        text,rel,sym,strings=map(section,(1,2,3,4))
        require(sections[1][1:5]==(1,6,0,64) and sections[1][8]==16,"executable section")
        require(not section(5) and not sections[5][2],"GNU stack section")
        symbols=list(struct.iter_unpack("<IBBHQQ",sym))
        require(symbols[0]==(0,0,0,0,0,0),"initial symbol")
        refs=SYMS if i==0 else [SYMS[i]]
        for j,(record,want) in enumerate(zip(symbols[1:],refs,strict=True)):
            key=record[0]
            require(strings[key:].split(b"\0",1)[0]==("hia_"+want).encode(),"symbol name")
            require(record[1:]==(18,0,int(j==0),0,0 if j else len(text)),"symbol binding")
        if i==0:
            fixes=list(struct.iter_unpack("<QQq",rel))
            require(len(fixes)==22,"entry relocation count")
        else:
            require(not rel and (build/f"objects/{name}.raw").read_bytes()==text,
                    "kernel text or unexpected relocation")
        start=(cursor+15)&~15
        require(exe[cursor:start]==bytes(start-cursor),"nonzero alignment gap")
        cursor=start+len(text)
        blocks.append((name,start,text))
    require(cursor==code[5] and len(exe)==((cursor+4095)&~4095)
            and exe[cursor:]==bytes(len(exe)-cursor),"unexpected image tail")
    linked=bytearray(blocks[0][2])
    last=0
    calls=[]
    for loc,info,addend in fixes:
        idx=(info>>32)-1
        require(info & 0xffffffff==4 and addend==-4 and 1<=idx<len(blocks),"PLT32 binding")
        require(last<loc and loc+4<=len(linked) and linked[loc-1:loc+4]==b"\xe8"+bytes(4),
                "call placeholder")
        struct.pack_into("<i",linked,loc,blocks[idx][1]-(256+loc+4))
        calls.append(blocks[idx][0])
        last=loc+4
    require(set(calls)==set(MODULES),"unreferenced kernel")
    records=[]
    for name,start,text in blocks:
        body=bytes(linked) if name=="entry" else text
        require(exe[start:start+len(body)]==body,f"linked interval {name}")
        records.append(dict(module=name,offset=start,size=len(body),sha256=digest(body)))
    return dict(calls=calls,intervals=records,relocations=len(fixes),file_bytes=len(exe))


def variation(build, cli, bundle):
    # A changed literal in the source for the next generation's dispatcher
    # must alter that module's bytes. The alternative image is NEVER run.
    old=(build/"src/pack.hepta").read_bytes()
    needle=str(int.from_bytes(b"HBF1","little")).encode()
    alt=old.replace(needle,str(int.from_bytes(b"HBF2","little")).encode())
    require(old.count(needle)==1 and bundle.count(blob(old))==1,"variant occurrence")
    revised=bundle.replace(blob(old),blob(alt))
    variant=assemble(cli,revised)
    raw=assemble(build/"initial",alt)
    changed=assemble(build/"pack",b"HIAXKL06"+word(12)+raw)
    objects=[changed if name=="pack" else (build/f"objects/{name}.o").read_bytes()
             for name in ("entry",*MODULES)]
    packet=b"HIALNK01"+word(len(objects))+word(9)+word(0)+b"hia_probe"+b"".join(map(blob,objects))
    compare=assemble(build/"link",packet)
    require(variant==compare and digest(variant)!=COMMAND,"source dependence")
    return dict(source_sha256=digest(revised),elf_sha256=digest(variant),
                separate_link_identical=True,executed=False)

def check(build, original, extended, runtime):
    exe=pinned(build/"hia-dispatch",COMMAND)
    bundle=pinned(build/"rebuild.bundle",BUNDLE)
    require(bundle==b"HIABLD02"+b"".join(blob((build/f"src/{n}.hepta").read_bytes())
                                           for n in MODULES),"rebuild source order")
    for n in ("g1","g2","g3"):
        pinned(build/n,COMMAND)
    pinned(build/"initial",EXTENDED)
    pinned(build/"pack","ec21af816b58b46ee0f1f822cc9353b0fbd76fbe6d4d2fe352df3242d208b7b3")
    pinned(build/"link","9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4")
    image=inspect_image(build,exe)
    report=dict(schema="hepta.hia.experiment.dispatch-791.v1",sha256=COMMAND,
                bundle_sha256=BUNDLE,bundle_bytes=len(bundle),image=image,
                generations_equal=3,rejections={},routes=[])
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        cli=Path(temp)/"hia-dispatch"
        cli.write_bytes(exe)
        cli.chmod(0o500)
        previous=Path.cwd()
        os.chdir(temp)
        try:
            require(assemble(cli,bundle)==exe,"self rebuild")
            for folder,sha,payload in [
                (original,ORIGINAL,"19c32e410f01c83ea7ddc2a43b50fd2b2f37c81b3daca00aaa46d0acbd3b2fdb"),
                (extended,EXTENDED,"89232257cc0c6c0e4834a0c2ecb748f73ff930f527255a9942ed7ac75d772f6d")]:
                old=pinned(folder/"rebuild.bundle",payload)
                require(digest(assemble(cli,old))==sha,"legacy rebuild")
            report["legacy_rebuilds"]=[ORIGINAL,EXTENDED]
            example=pinned(original/"example.hepta",
                           "b3b99632b4244c764df57bc9894662caaea91e72ba77ddd170de5c22d937e84e")
            ordinary=assemble(cli,example)
            require(digest(ordinary)=="56ca81d5f67ecc527f273746704316b4d068f1dd008306bf19f9f40eed98354a",
                    "ordinary example")
            require(ordinary==assemble(build/"initial",example),"ordinary identity")
            overlap=assemble(cli,b"HBW1"+example)
            require(overlap!=ordinary,"profile not selected on intersection")
            report["overlap"]=dict(ordinary_sha256=digest(ordinary),wide_sha256=digest(overlap))
            refused={
                "empty":(b"",2),"unknown":(b"HBX1"+example,2),
                "empty_fp64":(b"HBF1",2),"empty_wide":(b"HBW1",2),
                "fp64_on_scalar":(b"HBF1"+example,2),
                "nested_tags":(b"HBF1HBW1"+example,2),
                "wide_total_limit":(b"HBW1"+bytes((1<<20)-3),3),
                "fp64_total_limit":(b"HBF1"+bytes((1<<20)-3),3),
                "zero_module":(b"HIABLD02"+word(0),2),
                "oversized_module":(b"HIABLD02"+blob(bytes((1<<20)+1)),3),
                "bundle_limit":(b"HIABLD02"+bytes((4<<20)-7),3),
                "missing_last_byte":(bundle[:-1],2),
                "trailing_byte":(bundle+b"x",2),
                "unknown_version":(b"HIABLD03"+word(8),2)}
            for rel,tag,source,expected in RESEARCH:
                raw=pinned(runtime/"experiments/weight"/rel,source)
                obj=assemble(cli,tag+raw)
                require(digest(obj)==expected,"fixed route bytes")
                refused["default_"+Path(rel).stem]=(raw,2)
                wrong=b"HBF1" if tag==b"HBW1" else b"HBW1"
                refused["wrong_"+Path(rel).stem]=(wrong+raw,2)
                record=dict(source=rel,profile=tag.decode(),object_sha256=expected,
                            source_sha256=source,object_bytes=len(obj))
                if tag==b"HBW1":
                    v2=raw.replace(b"hia-asm.v1",b"hia-asm.v2",1)
                    v2=re.sub(rb'const\(\) \{"value":([0-9]+)\}',rb'const \1',v2)
                    require(assemble(cli,tag+v2)==obj,"v2 disagreement")
                    record["v2_same_object"]=True
                report["routes"].append(record)
            for name,(data,code) in refused.items():
                assemble(cli,data,code)
                report["rejections"][name]=code
            assemble(cli,example,64,("--unsupported",))
            report["rejections"]["argv"]=64
            report["variation"]=variation(build,cli,bundle)
            require(list(Path(temp).iterdir())==[cli],"compiler created an extra file")
        finally:
            os.chdir(previous)
    return report


if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("check.py BUILD ORIGINAL EXTENDED RUNTIME")
    print(json.dumps(check(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:])),
                     sort_keys=True,indent=2))
