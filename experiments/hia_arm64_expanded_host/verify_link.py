# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent Core body, ELF, assembly and static call checks, no application execution."""
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from census import run,digest
from entry import MODULES,entry
from host_model import model
from verify import check,pinned


def layout(lengths):
    # Assemble a textual reference for the static entry with direct calls.
    # LLD resolves all 16 relocations from independently computed offsets.
    with tempfile.TemporaryDirectory() as tmp:
        header=b"\x7fELF\x02\x01\x01"+bytes(9)
        raw=pack("<16sHHIQQQIHHHHHH",header,2,183,1,0x401000,64,0,0,64,56,3,0,0,0)
        asm=entry()[1].encode()
        subprocess.run(["clang-21","--target=aarch64-linux-gnu","-x","assembler","-c","-","-o","entry.o"],
                       input=asm,cwd=tmp,check=True,timeout=20)
        cmd=["ld.lld","-m","aarch64elf","--oformat=binary","-Ttext=0x401000","-o","out","entry.o"]
        end=8192
        for module,length in zip(MODULES,lengths,strict=True):
            cmd.append("--defsym=hia_"+module+"="+hex(0x400000+end))
            end+=length
        subprocess.run(cmd,cwd=tmp,check=True,timeout=20)
        entry_code=(Path(tmp)/"out").read_bytes()
    padded=(end+65535)//65536*65536
    raw+=pack("<II6Q",1,5,0,0x400000,0x400000,end,end,65536)
    raw+=pack("<II6Q",1,6,padded,0x2000000,0x2000000,0,10<<20,65536)
    raw+=pack("<II6Q",0x6474e551,6,0,0,0,0,0,16)
    check(len(entry_code)==680 and padded+0x400000<0x2000000,"layout")
    return (raw.ljust(4096,b"\0")+entry_code).ljust(8192,b"\0"),padded


def verify(root,source,build):
    product=model(root)
    linker=build/"join"
    full=pinned(build/"hia-cross","7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3")
    driver=pinned(linker,"f3ca98efbdc8e385856f44539407d9dcdf958c9db657f65147b7cbd2b6b8724a")
    check(driver==product((HERE/"join.hepta.inc").read_bytes())[0],"linker")
    chunks=[]
    for name in MODULES:
        target=build/"route-arm" if name=="route" else source/(name+".hepta")
        image,body=product(target.read_bytes())
        check(image==(build/(name+".elf")).read_bytes() and body==(build/(name+".text")).read_bytes(),name)
        chunks.append(body)
    sizes=list(map(len,chunks))
    prefix,padded=layout(sizes)
    check((prefix+b"".join(chunks)).ljust(padded,b"\0")==full,"all bytes")
    # Shift downstream BL displacements without executing any modified image.
    for count in (1,4,9):
        shifted=sizes[:]
        shifted[count-1]+=4
        fresh=run(linker,pack("<16Q",*shifted))
        check(fresh!=prefix and fresh==layout(shifted)[0],"offset control")
    for n in (0,1,786436):
        check(not run(linker,pack("<16Q",n,*sizes[1:])),"bad length")
    check(not run(linker,pack("<15Q",*sizes[1:])),"missing length")
    check(not run(linker,driver[:-1]),"incomplete body")
    print(json.dumps(dict(bytes=len(full),sha256=digest(full),modules=len(chunks),prefix=digest(prefix),
                          entry_bytes=680,relocated=3,rejected=5),sort_keys=True))


if __name__=="__main__":
    verify(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
