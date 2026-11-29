"""Emit the fixed native release-transition ELF using a HIA owner."""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = bytes.fromhex('48833c24010f858001000031ff48be0020442000000000ba0300000041ba2200000049c7c0ffffffff4531c9b8090000000f05483d01f0ffff0f83610100004889c549bc00100400000000004901ec48c7850001000001000000bf0d000000488db50001000031d241ba08000000b80d0000000f054885c00f88220100004531ed31ff4b8d342c48ba81004010000000004c29ea31c00f054883f8fc74e34885c00f88f900000074184901c548ba80004010000000004939d50f87da000000ebc04c89e748be0010401000000000ba01000000b80a0000000f054885c00f88bd0000004c89e74c89ee48ba00204410000000004801ea48b900000010000000004c8d850010000041b900000400e800000000bafdffffff4839d073764883f81872704989c648bf00204410000000004801ef48be0000001000000000ba01000000b80a0000000f054885c078534531ff4d39f77332bf0100000048be00204410000000004801ee4c01fe4c89f24c29fab8010000000f054883f8fc74d34885c07e1e4901c7ebc931ffeb1abf40000000eb13bf41000000eb0cbf11000000eb05bf4a000000b83c0000000f050f0b')
RELEASE_HOLE = 270

def prefix():
    header = struct.pack('<16sHHIQQQIHHHHHH', b'\x7fELF\x02\x01\x01'+bytes(9),
                         2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
    load = struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,0,0,4096)
    stack = struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    return header+load+stack+BRIDGE

def reference(image):
    raw = bytearray(prefix())
    raw.extend(bytes((-len(raw))%16))
    start = len(raw)
    raw.extend(image)
    struct.pack_into('<QQ',raw,96,len(raw),len(raw))
    struct.pack_into('<i',raw,176+RELEASE_HOLE,start-176-RELEASE_HOLE-4)
    return bytes(raw)

def source_program():
    fixed = prefix()
    start = (len(fixed)+15)&~15
    source = f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<17 or word_load(s,0)!={int.from_bytes(b'HIANRP01','little')}:
        return 4294967295
    size=word_load(s,8)
    if size==0 or size>1048576 or size!=length(s)-16:
        return 4294967295
    total={start}+size
    if length(o)<total:
        return 4294967294
    i=0
    while i<total:
        store(o,i,0)
        i=i+1
    fixed(o)
    word_store(o,96,total)
    word_store(o,104,total)
    put4(o,{176+RELEASE_HOLE},{start-176-RELEASE_HOLE-4})
    copy(s,16,o,{start},size)
    return total

def put4(o:mutbuf,at:u64,value:u64) -> u64:
    store(o,at,value&255)
    store(o,at+1,(value>>8)&255)
    store(o,at+2,(value>>16)&255)
    store(o,at+3,(value>>24)&255)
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
    for at in range(0,len(fixed),8):
        part=fixed[at:at+8]
        if len(part)==8:
            source+=f'    word_store(o,{at},{int.from_bytes(part,"little")})\n'
        else:
            for i,value in enumerate(part):
                source+=f'    store(o,{at+i},{value})\n'
    return source+'    return 0\n'

if __name__=='__main__':
    path=ROOT/'examples/hia_bootstrap/native_wheel_release_packer.hepta'
    path.write_text(render_assembly(document(source_program(),'native_wheel_release_packer')))
    print(path,path.stat().st_size,flush=True)
