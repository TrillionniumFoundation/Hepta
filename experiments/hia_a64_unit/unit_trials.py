"""Controlled Linux / QEMU witnesses for the v6 and multi-result modules."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import unit_reference as ref
import signed_reference as signed
import local_trials as local
from read_export import linked_symbol
from hepta.hia_program_runtime import execute_program, HIAProgramTrap
from qualify_arm import checked, need, pin, record

C_DRIVER = "357fd7a19c1663a9245fed7ac31f51489550ed5eddb58e10e48722571576c67f"
TESTS = "02159aefa0c8e6078d4ed45f736b169caafcc3aa41c0a21b8c039911470daad4"


def link(out, obj, clang, ld, definitions):
    (out/"subject.o").write_bytes(obj)
    extra = ["-T","trial.ld"] if definitions else []
    for command in (
        [clang,"--target=aarch64-linux-gnu","-O2","-ffreestanding","-fno-stack-protector","-fno-builtin",
         "-fno-pic",*definitions,"-c","driver.c","-o","caller.o"],
        [ld,"-static","-e","_start","--build-id=none","-z","noexecstack",*extra,
         "caller.o","subject.o","-o","trial"]):
        p=subprocess.run(command,cwd=out,capture_output=True,timeout=30,env={"PATH":""})
        need(p.returncode==0 and not p.stdout and not p.stderr,"trial C link " + str(p.stderr[:100]))
    checked(out/"subject.o",pin(obj))
    return (out/"trial").read_bytes()


def pairs():
    values=[-(1<<31),-(1<<31)+1,-65537,-257,-11,-3,-2,-1,0,1,2,3,11,257,65537,(1<<31)-1]
    for a in values:
        for b in values:
            yield a,b


def signed_calls(out, raw, obj, clang, ld, qemu):
    need(obj==signed.oracle(raw),"explicit signed object")
    text,name=signed.reference(raw)
    need(name=="target","pinned signed target name")
    program=ref.src.asm.assemble_program(raw)
    out.mkdir(mode=0o700)
    (out/"driver.c").write_bytes(checked(HERE/"signed.c",C_DRIVER))
    final=link(out,obj,clang,ld,[])
    address,offset,actual=linked_symbol(final,name)
    need(actual==text,"linked signed text changed")
    calls=[]
    traps=Counter()
    for a,b in pairs():
        try:
            answer=execute_program(program,name,[a,b])["values"][0]
            status,want=0,struct.pack("<i",answer)
        except HIAProgramTrap as exc:
            traps[str(exc).split(":")[0][:64]]+=1
            status,want=86,b""
        data=struct.pack("<ii",a,b)
        run=subprocess.run([qemu,out/"trial"],input=data,capture_output=True,cwd=out,env={"PATH":""},timeout=5)
        need(run.returncode==status and not run.stderr and run.stdout==want,
             "interpreter comparison "+str((a,b,status,run.returncode,want.hex(),run.stdout.hex())))
        calls.append([a,b,status,want.hex()])
    checked(out/"trial",pin(final))
    checked(out/"driver.c",C_DRIVER)
    return dict(object=record(obj),linked=record(final),offset=offset,address=address,text=record(text),
                traps=dict(traps),cases=len(calls),outputs_sha256=pin(json.dumps(calls).encode()))


def component_cases():
    tests=ref.src.ROOT/"tests"
    checked(tests/"test_hia_bootstrap_components.py",TESTS)
    sys.path.insert(0,str(tests))
    import test_hia_bootstrap_components as old
    need(Path(old.__file__).resolve()==tests/"test_hia_bootstrap_components.py","component test source")
    def initial(length):
        return bytearray([165])*length
    for data in (b"",b"alpha_2 int.add.wrap 0123 -17 (){}[],:=->\n",b'"mode" "ok"',
                 old.constant_source(12345)):
        tokens=old.reference_tokens(data)
        result=b"".join(struct.pack("<III",*t) for t in tokens)
        yield "lex_assembly",data,initial(len(result)),len(tokens),result
    for data in (b'"unterminated',b'"raw\nline"',b'\xff',b'\0',b'# comment'):
        yield "lex_assembly",data,initial(128),old.INVALID,initial(128)
    yield "lex_assembly",b"alpha beta",initial(23),old.NO_SPACE,initial(23)
    for value in (0,1,127,128,0xffffffff,0x100000000,1<<63,(1<<64)-1):
        source=old.constant_source(value)
        ref.src.asm.assemble_program(source)
        expected=b"\x48\xb8"+value.to_bytes(8,"little")+b"\xc3"+bytes(initial(21))
        yield "compile_constant",source,initial(32),11,expected
    source=old.constant_source(123)
    for bad in (old.constant_source(-1),old.constant_source(1<<64),old.constant_source("01"),
                source.replace(b"ret(result)",b"ret(other)"),source.replace(b"u64",b"u32"),
                source.replace(b"const()",b"int.add.wrap()"),source.replace(b"exports(",b"exports ("),
                source.replace(b"\n",b"\r\n")):
        yield "compile_constant",bad,initial(16),old.INVALID,initial(16)
    yield "compile_constant",source,initial(10),old.NO_SPACE,initial(10)


def component_calls(out, raw, obj, clang, ld, qemu):
    need(obj==ref.oracle(raw),"private component object")
    doc,names=ref.admission(raw)
    text,offsets=ref.encode(doc)
    sizes=[b-a for a,b in zip(offsets,offsets[1:]+[len(text)],strict=True)]
    table=dict(zip(names,zip(offsets,sizes,strict=True),strict=True))
    before=local.inspect_elf(obj,".text",text,table)
    out.mkdir(mode=0o700)
    (out/"driver.c").write_bytes(checked(local.HERE/"driver.c",local.DRIVER))
    (out/"trial.ld").write_bytes(checked(local.HERE/"trial.ld",local.SCRIPT))
    # Restrict the dispatcher to the two audited entry points. Private
    # function calls inside this module keep their original calling convention.
    shapes=[local.signature(f) if name in ("lex_assembly","compile_constant") else 255
            for name,f in zip(names,doc["functions"],strict=True)]
    final=link(out,obj,clang,ld,["-DOFFSETS="+",".join(map(str,offsets)),
                                  "-DSIGNATURES="+",".join(map(str,shapes))])
    after=local.inspect_elf(final,".local_text",text,table)
    calls=[]
    for name,data,initial,status,expected in component_cases():
        packet=local.packet(names.index(name),[data,initial],len(initial))
        p=subprocess.run([qemu,out/"trial"],input=packet,capture_output=True,cwd=out,timeout=10,env={"PATH":""})
        want=struct.pack("<Q",status)+expected
        need(p.returncode==0 and not p.stderr and p.stdout==want,
             "component mismatch "+str((name,len(calls),p.returncode,len(want),len(p.stdout),p.stdout[:8].hex())))
        calls.append([name,pin(packet),pin(p.stdout)])
    checked(out/"trial",pin(final))
    return dict(object=before,linked=after,cases=len(calls),outputs_sha256=pin(json.dumps(calls).encode()))
