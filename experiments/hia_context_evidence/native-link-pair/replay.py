"""Replay both unmodified v8 owners in the official VM, independent of the v9 controller."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import subprocess
from struct import pack,unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import bundle,capture,digest,read,require,tests,unique,wire
from run import CHECKOUT,CORE,HEAP,STEPS,assemble,checkout,parts,setup
from structure import split


def vm(program,args):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    fn = program.as_dict()["functions"][0]
    roots = [_Owner(-1-i,bytearray(x)) for i,x in enumerate(args)]
    mutable = [p["type"]=="mutbuf" for p in fn["params"]]
    views = [_View(r,w) for r,w in zip(roots,mutable,strict=True)]
    m = _Machine(program,STEPS,HEAP,None,256)
    result, = m.invoke(fn,views)
    require(not m.owners and not m.chains and m.loans_ended==m.loans_started and all(
            v.active and r.active and (w or bytes(r.data)==x)
            for v,r,w,x in zip(views,roots,mutable,args,strict=True)),"VM roots or ownership")
    return result,[bytes(r.data) for r in roots],m.steps


def stage(program,source,capacity):
    result,data,steps = vm(program,[source,b"\xa5"*4096,bytes(capacity)])
    out = data[1]
    require(64<=result<=len(out) and out[result:]==b"\xa5"*(len(out)-result),"owner refused original input")
    return out[:result],steps


def symbols(raw):
    sh, = unpack_from("<Q",raw,40)
    at,extent = unpack_from("<QQ",raw,sh+152)
    st,size = unpack_from("<QQ",raw,sh+216)
    strings = raw[st:st+size]
    defined,needed = [],[]
    for pos in range(at+48,at+extent,24):
        name,info,other,ndx,value,n = unpack_from("<IBBHQQ",raw,pos)
        require(info==18 and ndx in (0,1),"typed symbol kind")
        if other==2:
            (defined if ndx else needed).append(strings[name:strings.index(0,name)].decode("ascii"))
    return defined,needed


def padding(src,controller,produce,linker):
    # A real non-aligned caller. Keep it separate from the contiguous decoder obligations.
    from elftools.elf.elffile import ELFFile
    app_source = src["fixtures/pricing.app.hepta"].replace(
        b"  r:u64 = int.add.wrap(t,x)\n  ret(r)",b"  ret(t)")
    left = wire("app",[dict(alias="use",module="lib",symbol="price",params=["u64"]*4,returns=["u64"])],
                [dict(local="entry",symbol="entry")],app_source)
    right = wire("lib",[],[dict(local="price",symbol="price")],src["fixtures/pricing.lib.hepta"])
    status,data,steps = vm(controller,[left,right,b"\xa5"*16384])
    out = data[2]
    packet_size,extent = unpack_from("<QQ",out)
    require(status==0 and extent==4096 and not any(x!=0xa5 for x in out[16+packet_size+extent:]),"gap fixture")
    packet,image = out[16:16+packet_size],out[16+packet_size:16+packet_size+extent]
    a,b = split(packet)
    require(a==produce(left)[0] and b==produce(right)[0] and image==stage(linker,packet,16<<20)[0],
            "gap standalone replay")
    end, = unpack_from("<Q",image,96)
    text = image[256:end]
    left_size, = unpack_from("<Q",a,len(a)-448+96)
    right_size, = unpack_from("<Q",b,len(b)-448+96)
    require(left_size==303 and left_size+1+right_size==len(text),"one-byte alignment")
    script = b"SECTIONS { .text : { FILL(0x00) *(.text) } }\nINSERT BEFORE .fini;\n"
    with TemporaryDirectory(dir=HERE) as d:
        for name,value in (("app.o",a),("lib.o",b),("fill.ld",script)):
            (Path(d)/name).write_bytes(value)
        def link(*args):
            p = subprocess.run(["/usr/bin/ld","-shared","--build-id=none","-z","defs","-z","noexecstack",
                       *args,"-o","image.so","app.o","lib.o"],cwd=d,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                       timeout=8,check=True,capture_output=True)
            require(not p.stderr,"GNU gap diagnostic")
            elf = ELFFile(BytesIO((Path(d)/"image.so").read_bytes()))
            return elf.get_section_by_name(".text").data()
        default = link()
        zero = link("-T","fill.ld")
    changed = [i for i,(x,y) in enumerate(zip(default,text,strict=True)) if x!=y]
    require(changed==[303] and text[303]==0 and default[303]==0x90 and zero==text,"alignment policy")
    return dict(controller_vm_steps=steps,app_source_sha256=digest(app_source),packet_sha256=digest(packet),
        image_sha256=digest(image),text_bytes=len(text),text_sha256=digest(text),
        gnu_default_text_sha256=digest(default),gnu_zero_text_sha256=digest(zero),fill_script_sha256=digest(script),
        differing_offsets=changed,hia_fill=0,default_gnu_fill=144,entry_model=False,controlled_native=False)


def replay(root):
    from hepta.hia_scalar_modules import module_packet
    raw = read(HERE/"controlled.json")
    report = json.loads(raw,object_pairs_hook=unique)
    require(report["controller"]["core_sha256"]==CORE and report["generated_target_invoked"] is False,"scope")
    controller,_ = assemble(root)
    (_,emitter,_,_),(_,linker,_,_) = parts(root)
    sources = capture()
    cache = {}
    def produce(payload):
        if payload not in cache:
            cache[payload] = stage(emitter,payload,1<<20)
        return cache[payload]
    results,errors = [],[]
    for c,row in zip(tests(sources,module_packet),report["records"],strict=True):
        name = c["name"]
        require(row["name"]==name and row["core_status"]==c["status"],"paired case")
        if 1<=c["status"]<=4:
            continue
        a,b = c["arguments"][:2]
        left,ls = produce(a)
        right,rs = produce(b)
        aa,ab = symbols(left)
        ba,bb = symbols(right)
        item = dict(name=name,app_sha256=digest(left),lib_sha256=digest(right),
                    left_steps=ls,right_steps=rs,app_definitions=aa,app_imports=ab,lib_definitions=ba,lib_imports=bb)
        if c["status"]:
            if name=="duplicate_exact_definition":
                require(left==right and aa==ba,"duplicate replay")
            if name=="cycle":
                require(aa==bb and ab==ba and len(aa)==len(ab)==1,"reciprocal imports")
            if name in ("wrong_symbol","same_arity_wrong_type","wrong_provider_arity"):
                require(ab!=ba and len(ab)==len(ba)==1,"incompatible names")
            if name=="missing_reverse_import":
                require(ab==ba and bb!=aa,"missing secondary definition")
            if name=="third_call":
                require(unpack_from("<Q",left,len(left)-32)[0]==72,"three calls")
            errors.append(item)
            continue
        packet = pack("<8s3Q5s",b"HIALNK01",2,5,0,b"entry")+pack("<Q",len(left))+left+pack("<Q",len(right))+right
        require(packet.hex()==row["packet_hex"] and ab==ba and len(ba)==1 and not bb,"separate owners")
        image,link_steps = stage(linker,packet,16<<20)
        require(len(image)==4096 and image.hex()==row["image_hex"],"standalone linked executable")
        results.append(dict(**item,link_steps=link_steps,packet_sha256=digest(packet),image_sha256=digest(image)))
    control = padding(sources,controller,produce,linker)
    return dict(schema="hia.external.typed-pair.owners.v1",checkout=CHECKOUT,controlled_sha256=digest(raw),
                records=results,rejected_pairs_with_two_valid_objects=errors,padding_control=control,
                checker_sha256=digest(read(Path(__file__))),generated_target_invoked=False,
                distinct_standalone_emissions=len(cache))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--elf-dir",type=Path)
    root = setup(cli.parse_args())
    result = replay(root)
    checkout(root)
    sys.stdout.buffer.write(bundle(result))
