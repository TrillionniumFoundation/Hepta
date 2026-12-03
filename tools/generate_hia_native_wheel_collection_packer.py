"""Author the native ELF packer for the immutable collection wheel stream."""
from pathlib import Path
from hashlib import sha256
import argparse
import struct
import subprocess
import tempfile
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]
BRIDGE_PATH = "tools/hia_native_wheel_collection_syscalls.S"

def template():
    with tempfile.TemporaryDirectory(prefix="hia-wheel-set-author-") as tmp:
        obj, binary = Path(tmp)/"carrier.o", Path(tmp)/"carrier.bin"
        subprocess.run(["as","--64",str(ROOT/BRIDGE_PATH),"-o",str(obj)],check=True,capture_output=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",str(obj),str(binary)],check=True,capture_output=True)
        rows = subprocess.check_output(["nm","-n",str(obj)],text=True).splitlines()
        symbols = {name:int(address,16) for address,kind,name in map(str.split,rows)}
        assert symbols["_start"] == 0
        assert "R_X86_64" not in subprocess.check_output(["objdump","-r",str(obj)],text=True)
        bridge = binary.read_bytes()
    header = struct.pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01"+bytes(9),2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
    load = struct.pack("<IIQQQQQQ",1,5,0,0x400000,0x400000,0,0,4096)
    stack = struct.pack("<IIQQQQQQ",0x6474e551,6,0,0,0,0,0,16)
    prefix = header+load+stack+bridge
    return prefix,176+symbols["archive_hole"]

def reference(policy):
    prefix,hole = template()
    result = bytearray(prefix)
    result.extend(bytes((-len(result))%16))
    start = len(result)
    result.extend(policy)
    struct.pack_into("<QQ",result,96,len(result),len(result))
    struct.pack_into("<i",result,hole,start-hole-4)
    return bytes(result)

def source_program():
    prefix,hole = template()
    base = (len(prefix)+15)&~15
    source = f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<32 or word_load(s,0)!={int.from_bytes(b"HIAWSP01","little")}:
        return 4294967295
    size = word_load(s,8)
    if word_load(s,16)!=0 or word_load(s,24)!=0:
        return 4294967295
    if size==0 or size>1048576 or size!=length(s)-32:
        return 4294967295
    total = {base}+size
    if length(o)<total:
        return 4294967294
    i = 0
    while i<{base}:
        store(o,i,0)
        i=i+1
    fixed(o)
    word_store(o,96,total)
    word_store(o,104,total)
    put4(o,{hole},{base-hole-4})
    copy(s,32,o,{base},size)
    return total

def put4(o:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<4:
        store(o,at+i,(value>>(i*8))&255)
        i=i+1
    return 0

def copy(s:readbuf,at:u64,o:mutbuf,dst:u64,size:u64) -> u64:
    i=0
    while size-i>=8:
        word_store(o,dst+i,word_load(s,at+i))
        i=i+8
    while i<size:
        store(o,dst+i,byte(s,at+i))
        i=i+1
    return 0

def fixed(o:mutbuf) -> u64:
'''
    for at in range(0,len(prefix),8):
        part = prefix[at:at+8]
        if len(part)==8:
            source += f"    word_store(o,{at},{int.from_bytes(part,'little')})\n"
        else:
            for j,value in enumerate(part):
                source += f"    store(o,{at+j},{value})\n"
    return source+"    return 0\n"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    raw=render_assembly(document(source_program(),"native_wheel_collection_packer")).encode()
    path=ROOT/"examples/hia_bootstrap/native_wheel_collection_packer.hepta"
    if args.check:
        assert path.read_bytes()==raw
    else:
        path.write_bytes(raw)
    print(path,len(raw),sha256(raw).hexdigest(),flush=True)

if __name__=="__main__":
    main()
