"""Re-emit frozen terminal interval choices using the Hepta register encoders."""
from pathlib import Path
import json
import struct
import sys
import argparse
import os

HERE = Path(__file__).resolve().parent
NAME = "wsp_terminal_interval"
X64, ARM64 = 0x8664, 0xaa64

def emit(machine, ops):
    from hepta.hia_machine_x64 import Code
    from hepta.hia_machine_aarch64_direct import A64Code
    c = Code() if machine == X64 else A64Code()
    for op, *args in ops:
        if op == "ret":
            c.ret()
        elif op == 'xor':
            assert machine==X64 and args[0]==args[1]
            c.xor(*args)
        elif op == "cmp":
            c.cmp(*args)
        elif machine == X64:
            d, s = args
            if op in ("mov32", "mov64"):
                c.move_immediate = "movabs" if op == "mov64" else "mov32_if_exact"
                c.mov_imm(d, s)
            elif op == "cmp.i8":
                c.alu_immediate = "imm8_if_exact"
                c.alu_imm("cmp", d, s)
            else:
                assert op in ("cmov.o","cmov.ge","cmov.l","cmov.a","cmov.b")
                c.cmov(op[5:], d, s)
        elif op == "tst.mag":
            assert args[1]==63
            c._word(0xf240f81f | (c._reg(args[0]) << 5))
        elif op == "ccmp.ls":
            assert args[2]==2
            c._word(0xfa409002 | (c._reg(args[1]) << 16) | (c._reg(args[0]) << 5))
        elif op == "movz":
            d, value, shift = args
            assert shift in (0,48) and not value & ~(65535 << shift)
            c._word(0xd2800000 | (shift//16 << 21) | ((value >> shift) << 5) | c._reg(d))
        elif op == "cmp.i":
            reg, imm = args
            assert 0 <= imm < 4096
            c._word(0xf100001f | (imm << 10) | (c._reg(reg) << 5))
            c.flags = "subtract"
        else:
            d, left, right = args
            cond = {"csel.eq":0,"csel.lo":3,"csel.hi":8,"csinc.ls":9,
                    "csel.lt":11,"csinc.le":13,"csel.ls":9}[op]
            n = 31 if left == "xzr" else c._reg(left)
            base = 0x9a800400 if op.startswith("csinc") else 0x9a800000
            c._word(base | (c._reg(right) << 16) | (cond << 12) | (n << 5) | c._reg(d))
    code, reloc = c.finalize()
    assert not reloc
    return code


def coff(machine, text):
    if machine == X64:
        from hepta.hia_windows_x64_scalar import _coff
        return _coff(text, NAME)
    assert machine == ARM64 and len(text)%4 == 0
    label = NAME.encode()+b"\0"
    return (struct.pack("<HHIIIHH", ARM64,1,0,60+len(text),1,0,0)
            + struct.pack("<8sIIIIIIHHI", b".text",0,0,len(text),60,0,0,0,0,0x60500020)
            + text + struct.pack("<IIIhHBBI", 0,4,0,1,32,2,0,4+len(label)) + label)



def envelope(text, tag):
    from hepta.hia_machine_elf import write_elf_object as x64
    from hepta.hia_machine_aarch64_elf import write_elf_object as a64
    from hepta.hia_machine_aarch64_macho import write_macho_object
    from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object, _elf
    symbols = [{"name":NAME,"global":True,"offset":0,"size":len(text)}]
    if tag in ("windows-x64","windows-arm64"):
        return coff(X64 if tag=="windows-x64" else ARM64,text)
    if tag=="linux-x64":
        return x64(text,symbols,[],text_alignment=16)
    if tag in ("aarch64-linux-android","aarch64-unknown-linux-gnu"):
        obj = a64(text,symbols,[],text_alignment=16)
        assert _elf(obj,NAME)[0]==text
        return obj
    apple = {"arm64-apple-macos13":"macos","arm64-apple-ios16":"ios",
             "arm64-apple-ios16-simulator":"ios-simulator"}
    obj = write_macho_object(text,symbols,[],platform=apple[tag])
    assert bind_supplied_arm64_scalar_object(obj,NAME,tag).text==text
    return obj


def section(raw, tag, text):
    if tag.startswith("windows-"):
        machine = X64 if tag=="windows-x64" else ARM64
        cpu, count, stamp, sym, num, opt, flags = struct.unpack_from("<HHIIIHH",raw)
        assert (cpu,count,stamp,num,opt,flags)==(machine,1,0,1,0,0)
        n, = struct.unpack_from("<I",raw,36)
        assert n==len(text) and sym==(60+n+3)&-4
        assert struct.unpack_from("<8sIIIIIIHHI",raw,20)==(
            b".text\0\0\0",0,0,n,60,0,0,0,0,0x60500020)
        assert not any(raw[60+n:sym]) and struct.unpack_from("<IIIhHBB",raw,sym)==(0,4,0,1,0x20,2,0)
        assert struct.unpack_from("<I",raw,sym+18)==(len(raw)-sym-18,)
        assert raw[sym+22:]==NAME.encode()+b"\0"
        return 60
    if raw[:4]==b"\x7fELF":
        assert raw[4:7]==b"\x02\x01\x01"
        assert struct.unpack_from("<HH",raw,16)==(1,62 if tag=="linux-x64" else 183)
        table, = struct.unpack_from("<Q",raw,40)
        size,count,index = struct.unpack_from("<3H",raw,58)
        assert size==64 and 1<=index<count<=128 and table+count*size<=len(raw)
        def entry(i):
            return struct.unpack_from("<IIQQQQIIQQ",raw,table+i*size)
        _,_,_,_,p,n,*_ = entry(index)
        names = raw[p:p+n]
        spans = []
        for i in range(count):
            a,ty,flags,addr,off,extent,link,info,align,pitch = entry(i)
            assert ty not in (4,9) or extent==0
            if names[a:names.index(b"\0",a)] == b".text":
                assert ty==1 and flags==6 and align==16 and extent==len(text)
                spans.append(off)
        one, = spans
        return one
    assert tag.startswith("arm64-apple-") and raw[:4]==b"\xcf\xfa\xed\xfe"
    # The dedicated HIA Mach-O binder checked the symbol, section and platform above.
    assert raw.count(text)==1
    return raw.index(text)


def main():
    assert not any(k.startswith(("HIA_","HEPTA_")) for k in os.environ)
    parser = argparse.ArgumentParser()
    parser.add_argument("--hepta",required=True,type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(HERE),str(args.hepta.resolve(strict=True))]
    import model
    from hepta import hia_agent_assembly as api
    from hepta.hia_program_native import emit_program_machine
    src = model.src
    doc = src.pinned("INTERVAL_SELECTOR.core.json",src.ORIGINAL)
    baseline = {}
    for value in (doc,src.rewrite(doc)):
        record, _ = src.admit(value,api)
        core = api.assemble_program((src.HERE/record["source"]).read_bytes())
        obj = emit_program_machine(core)
        assert obj.input_sha256==obj.core_sha256==record["core_sha256"]
        baseline[str(record["ops"])] = dict(core=core.sha256, object_sha256=obj.sha256,
                                             text_bytes=len(obj.text_bytes),object_bytes=len(obj.object_bytes))
    bindings = {"sysv":["linux-x64"],"win":["windows-x64"],
                "arm":["aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
                       "arm64-apple-ios16","arm64-apple-ios16-simulator","windows-arm64"]}
    observed = {}
    blobs = {}
    for target in model.REFERENCES:
        abi=model.abi_of(target)
        tags=bindings[abi]
        ops = [op for op,anchor,line in model.sequence(target,doc)]
        machine = ARM64 if abi=="arm" else X64
        text = emit(machine,ops)
        assert text==emit(machine,ops)
        report = model.check(target,text,doc)
        for tag in tags:
            raw = envelope(text,tag)
            assert raw==envelope(text,tag)
            start = section(raw,tag,text)
            loaded = raw[start:start+len(text)]
            assert loaded==text
            assert model.read(target,loaded,model.sequence(target,doc))==report["steps"]
            key = model.PLAN[target]+"-"+tag
            observed[key] = dict(leaf=target,object_sha256=src.digest(raw),object_bytes=len(raw),
                                 text_start=start,text_bytes=len(text),text_sha256=src.digest(text),
                                 cells=report["cells"],weight=report["weight"])
            blobs[key+(".obj" if tag.startswith("windows-") else ".o")] = raw
    if args.out:
        args.out.mkdir()
        for name,data in blobs.items():
            with (args.out/name).open("xb") as f:
                f.write(data)
    print(json.dumps(dict(ordinary=baseline,objects=observed,core=src.CANONICAL,
                          target_execution=False,linked=False),indent=2,sort_keys=True))


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -S -B")
    main()
