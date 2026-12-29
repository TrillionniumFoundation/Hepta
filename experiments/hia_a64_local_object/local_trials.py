"""Bind prechecked local objects without making any function symbol global."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from local_reference import admission, encode, oracle, src
from qualify_arm import checked, need, pin, record

DRIVER = "ca9a8003d4af2321bd2c2e7b90f9ce3aecd72b8fec9cda7a82ce934805f7eb44"
SCRIPT = "ea3aa4d7b679ddf585a645c66182bca3428053652bfbb3c79b48a6ef32e597f5"
MARGIN = "5590bc975afce7abe37f91e577a93c51093a330dcb20951c8cd9c094014862b9"
BIAS = "c77fa347f4598dbbb4937c17e2389ed39b2f2c9ef072456dba7cdb7cd4da4ad7"
MASK = (1<<64)-1


def fixture(key):
    source,pin_ = ("hia_read_bias_constructor",BIAS) if key=="read_bias_q48" else ("hia_maxmargin_q53",MARGIN)
    return json.loads(checked(src.ROOT/"examples"/source/"FIXTURE.private.json",pin_))


def inspect_elf(image, section, text, symbols):
    """Recover local symbols and exact RX bytes from the object or final unstripped trial."""
    def span(offset,size):
        need(0 <= offset <= offset+size <= len(image),"ELF bounds")
        return image[offset:offset+size]
    def unpack(fmt,offset):
        return struct.unpack(fmt,span(offset,struct.calcsize(fmt)))
    h=unpack("<16sHHIQQQIHHHHHH",0)
    linked = section==".local_text"
    need(h[0][:7]==b"\x7fELF\x02\x01\x01" and h[1:4]==(2 if linked else 1,183,1)
         and h[11]==64 and 1<h[12]<=64 and h[13]<h[12],"A64 ELF64")
    sections = [unpack("<IIQQQQIIQQ",h[6]+64*i) for i in range(h[12])]
    names = span(*sections[h[13]][4:6])
    index, = [i for i,s in enumerate(sections) if names[s[0]:names.index(0,s[0])]==section.encode()]
    s = sections[index]
    need(s[1:3]==(1,6) and span(*s[4:6])==text,"supplied text or section attributes changed")
    if linked:
        need(h[9]==56 and 0<h[10]<=16,"program headers")
        programs=[unpack("<IIQQQQQQ",h[5]+56*i) for i in range(h[10])]
        rx, = [p for p in programs if p[0]==1 and p[1]&1]
        need(rx[1]==5 and rx[2]<=s[4]<s[4]+s[5]<=rx[2]+rx[5] and s[4]-rx[2]==s[3]-rx[3],
             "linked section in single nonwritable RX segment")
        need([p[1] for p in programs if p[0]==0x6474e551]==[6] and all(p[0] not in (2,3) for p in programs),
             "static trial and nonexecutable stack")
    else:
        need(all(sec[5]==0 for sec in sections if sec[1] in (4,9)),"no external relocations")
    table, = [sec for sec in sections if sec[1]==2]
    need(table[9]==24 and not table[5]%24 and table[6]<len(sections),"symbol table")
    strings = span(*sections[table[6]][4:6])
    actual = {}
    for at in range(table[4],table[4]+table[5],24):
        name, info, other, sec, value, size = unpack("<IBBHQQ",at)
        if not linked:
            need(info<16,"all symbols local")
        if sec==index and (info&15)==2:
            name = strings[name:strings.index(0,name)].decode("ascii")
            need(name not in actual and info==2 and other==2 and size>0,"local hidden STT_FUNC")
            actual[name] = (value-s[3],size)
    need(actual==symbols,"local symbol offsets or sizes changed")
    return {"file":record(image),"offset":s[4],"text":record(text),"local_functions":len(actual)}


def signature(fn):
    types = [p["type"] for p in fn["params"]]
    need(len(types)<=4 and types.count("readbuf")<=1 and types.count("mutbuf")<=1,"trial argument budget")
    return len(types)+sum({"readbuf":1,"mutbuf":2}.get(t,0) << (8+2*i) for i,t in enumerate(types))


def build(out, raw, obj, clang, ld):
    out.mkdir(mode=0o700)
    need(obj==oracle(raw),"independent local object encoding")
    doc,names = admission(raw)
    text,offsets = encode(doc)
    sizes = [b-a for a,b in zip(offsets,offsets[1:]+[len(text)],strict=True)]
    symbols = dict(zip(names,zip(offsets,sizes,strict=True),strict=True))
    before = inspect_elf(obj,".text",text,symbols)
    (out/"driver.c").write_bytes(checked(HERE/"driver.c",DRIVER))
    (out/"trial.ld").write_bytes(checked(HERE/"trial.ld",SCRIPT))
    (out/"subject.o").write_bytes(obj)
    vector = lambda a:",".join(map(str,a))
    shapes = [signature(fn) for fn in doc["functions"]]
    for command in (
        [clang,"--target=aarch64-linux-gnu","-O2","-ffreestanding","-fno-stack-protector","-fno-builtin",
         "-fno-pic","-DOFFSETS="+vector(offsets),"-DSIGNATURES="+vector(shapes),"-c","driver.c","-o","caller.o"],
        [ld,"-static","-e","_start","--build-id=none","-z","noexecstack","-T","trial.ld",
         "caller.o","subject.o","-o","trial"]):
        p = subprocess.run(command,cwd=out,capture_output=True,timeout=30,env={"PATH":""})
        need(p.returncode==0 and not p.stdout and not p.stderr,"C caller or link " + str(p.stderr[:128]))
    checked(out/"subject.o",pin(obj))
    checked(out/"driver.c",DRIVER)
    checked(out/"trial.ld",SCRIPT)
    after = inspect_elf((out/"trial").read_bytes(),".local_text",text,symbols)
    return dict(object=before,linked=after,symbols=names,caller=record((out/"caller.o").read_bytes()))


def packet(id_, args, output_length):
    need(len(args)<=4,"argument count")
    read = write = b""
    fields = []
    for arg in args:
        if type(arg) is bytes:
            read=arg
            fields.extend((0,1))
        elif type(arg) is bytearray:
            write=bytes(arg)
            fields.extend((0,2))
        else:
            fields.extend((arg&MASK,0))
    need(len(read)<=16384 and len(write)==output_length<=16384,"trial buffer extents")
    return struct.pack("<12Q",id_,len(read),len(write),len(args),*fields,*([0]*(8-len(fields))))+read+write


def json_marks(raw,state):
    result = bytearray()
    for c in raw:
        mark=0
        if state==0:
            if c==34:
                state=1
                mark=1
            elif c in b"{}[],:":
                mark=c
        elif state==2:
            state=1
        elif c==34:
            state=0
            mark=2
        elif c==92:
            state=2
        result.append(mark)
    return state,bytes(result)


def arithmetic():
    blocks = ["hia-asm.v2 hepta.hia.program.v8 bounded_math"]
    tests = []
    for kind,bits in (("u8",8),("u32",32),("u64",64),("i64",64)):
        low = -(1<<63) if kind=="i64" else 0
        high = (1<<63)-1 if kind=="i64" else (1<<bits)-1
        for op,fn in (("add",lambda a,b:a+b),("sub",lambda a,b:a-b),("mul",lambda a,b:a*b)):
            name = op+"_"+kind
            blocks.extend([f"fn {name}(a:{kind},b:{kind}) -> ({kind}) effects(trap) entry(start)",
                           "block start(*)",f"  r:{kind} = int.{op}.checked(a,b)","  ret(r)","end"])
            for a,b in ((low,1),(high,1),(high,2),(high,high),(0,0),(low,high),(7,9),(low,low)):
                value = fn(a,b)
                tests.append((name,[a,b],value if low<=value<=high else None,b""))
    return ("\n".join(blocks)+"\n").encode(),tests


def workloads(key):
    if key in {"candidate","original"}:
        for x in range(256):
            yield "adjust",[x],((x^255)+3)&255,b""
    elif key=="root_coin":
        for x in (0,1,2147483648,4294967295):
            for y in (0,1,2147483648,4294967295):
                yield "root_action",[x,y],1 if x<y else 4,b""
    elif key=="scalars":
        for x,y in ((0,0),(1,MASK),(255,2),(1<<63,(1<<64)-2)):
            yield "hia_region_fold",[x,y],(x+y)&MASK,b""
            yield "hia_region_byte",[x&0xffffffff,y],(x+y)&255,b""
    elif key=="slot":
        yield "entry",[bytearray(1)],42,b"*"
        yield "entry",[bytearray()],None,b""
    elif key.startswith("scan"):
        pattern = bytes(range(256))*2
        for raw in (b"",b"\n",b"xyz\n\n",bytes(range(255,0,-1)),b"\xc0\x80\n\x80",
                    *(pattern[:k] for k in (7,8,9,31,63,64,65,127,128,129,256,512))):
            yield "count_lf",[raw],raw.count(10),b""
            yield "count_starts",[raw],sum(x&192!=128 for x in raw),b""
    elif key=="tasks":
        for raw in (b"",bytes(range(256)),br'{"abc":["\\","x\"y"],"z":123}',b'[[{,"a":"b'):
            bins = Counter(raw)
            yield "histogram",[raw,bytearray(2048),0],0,struct.pack("<256Q",*(bins[i] for i in range(256)))
            for seed in (0,1,2):
                state,expected = json_marks(raw,seed)
                yield "json_marks",[raw,bytearray(len(raw)),seed],state,expected
        yield "histogram",[b"abc",bytearray(8),0],8,bytes(8)
    elif key=="patch_f32":
        before=struct.pack("<ff",1.0,2.0)
        for index,old,new,status in ((1,0x40000000,0x40400000,0),(1,0,0,13),(1,0x40000000,0x7f800000,11),
                                      (2,0,0,12)):
            patch=b"P321"+struct.pack("<5I",1,2,index,old,new)
            expected = before if status else struct.pack("<ff",1.0,3.0)
            yield "patch_f32",[patch,bytearray(before)],status,expected
        yield "load32ro",[bytes(3),0],None,b""
    elif key in ("maxmargin_q53","read_bias_q48"):
        name = "program_maxmargin" if key=="maxmargin_q53" else "program_read_bias"
        for c in fixture(key)["cases"]:
            initial = bytearray([165])*c["output_length"]
            yield name,[bytes.fromhex(c["input_hex"]),initial],c["expected_status"],bytes.fromhex(c["expected_hex"])
    elif key=="affine159":
        for row in fixture(key)["rows"]:
            # Only the first 200 bytes have a defined expected value here.
            yield "affine159_q96",[bytes.fromhex(row["input_hex"]),bytearray([165])*232],0,bytes.fromhex(row["expected_hex"])
    elif key=="arithmetic":
        yield from arithmetic()[1]
    else:
        raise ValueError("unexpected workload")


def run_trials(key, out, raw, obj, clang, ld, qemu):
    summary = build(out,raw,obj,clang,ld)
    rows = []
    path = out/"trial"
    for name,args,expected,buffer in workloads(key):
        partial = key=="affine159"
        data = packet(summary["symbols"].index(name),args,232 if partial else len(buffer))
        p = subprocess.run([qemu,path],input=data,capture_output=True,cwd=out,env={"PATH":""},timeout=10)
        want = b"" if expected is None else struct.pack("<Q",expected&MASK)+buffer
        code = 86 if expected is None else 0
        need(p.returncode==code and not p.stderr and len(p.stdout)==len(want)+(32 if partial else 0)
             and p.stdout.startswith(want), "trial mismatch "+str((key,name,len(rows),code,p.returncode,
                 len(want),len(p.stdout),want[:8].hex(),p.stdout[:8].hex())))
        rows.append([name,code,pin(data),pin(p.stdout)])
    checked(path,summary["linked"]["file"]["sha256"])
    return dict(summary, cases=len(rows),traps=sum(r[1]==86 for r in rows),calls_sha256=pin(json.dumps(rows).encode()),
                checked_output_prefix_bytes=200 if key=="affine159" else None)
