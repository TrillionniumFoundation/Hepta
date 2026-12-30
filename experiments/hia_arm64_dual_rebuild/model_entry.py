# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test-only AArch64 layout model. No generated applications are invoked."""
from pathlib import Path
from struct import pack
import subprocess
import tempfile

from dual_entry import boot,MODULES


def layout(sizes):
    header=b"\x7fELF\x02\x01\x01"+bytes(9)
    prefix=pack("<16sHHIQQQIHHHHHH",header,2,183,1,0x401000,64,0,0,64,56,3,0,0,0)
    asm=boot()[1].encode()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["clang-21","--target=aarch64-linux-gnu","-x","assembler","-c","-","-o","entry.o"],
                       input=asm,cwd=tmp,check=True,timeout=25)
        cmd=["ld.lld","-m","aarch64elf","--oformat=binary","-Ttext=0x401000","-o","out","entry.o"]
        end=8192
        for name,size in zip(MODULES,sizes,strict=True):
            cmd.append("--defsym=hia_"+name+"="+hex(0x400000+end))
            end+=size
        subprocess.run(cmd,cwd=tmp,check=True,timeout=25)
        code=(Path(tmp)/"out").read_bytes()
    aligned=(end+65535)//65536*65536
    prefix+=pack("<II6Q",1,5,0,0x400000,0x400000,end,end,65536)
    prefix+=pack("<II6Q",1,6,aligned,0x2000000,0x2000000,0,26<<20,65536)
    prefix+=pack("<II6Q",0x6474e551,6,0,0,0,0,0,16)
    if len(code)>=4096 or aligned+0x400000>=0x2000000:
        raise ValueError("layout")
    return (prefix.ljust(4096,b"\0")+code).ljust(8192,b"\0"),aligned,len(code)
