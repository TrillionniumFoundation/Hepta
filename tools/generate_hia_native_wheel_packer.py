"""Author HIA ELF construction for the fixed native wheel transport/owners."""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

BRIDGE = bytes.fromhex('4989e731ff48be0020142000000000ba0300000041ba2200000049c7c0ffffffff4531c9b8090000000f05483d01f0ffff0f83090200004889c549bc00100400000000004901ec48c7850001000001000000bf0d000000488db50001000031d241ba08000000b80d0000000f054885c00f88ca010000498b0748ffc8488985000200004531c04531c94883f801724e498b77104983f8417315428a040684c0740d428884051802000049ffc0ebe54883bd00020000027225498b7718488dbd180200004c01c74983f9417311428a040e84c074094288040f49ffc1ebe94c8985080200004c898d10020000488dbd000200004b8d7408184c89e2b9400000004531c04531c9e8000000004883f8400f85170100004531ed31ff4b8d742c4048ba01000010000000004c29ea31c00f054883f8fc74e24885c00f880201000074184901c548ba00000010000000004939d50f87e3000000ebbf4d896c24104983c5404c89e748be0010001000000000ba01000000b80a0000000f054885c00f88bd0000004c89e74c89ee48ba00200410000000004801ea48b900001010000000004c8d850010000041b900000400e800000000bafdffffff4839d073764883f82072704989c648bf00200410000000004801ef48be0000101000000000ba01000000b80a0000000f054885c078534531ff4d39f77332bf0100000048be00200410000000004801ee4c01fe4c89f24c29fab8010000000f054883f8fc74d34885c07e1e4901c7ebc931ffeb1abf40000000eb13bf41000000eb0cbf11000000eb05bf4a000000b83c0000000f050f0b')
REQUEST_HOLE=262
ARCHIVE_HOLE=430
ROOT=Path(__file__).resolve().parents[1]

def prefix():
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
    load=struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,0,0,4096)
    stack=struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    assert len(header+load+stack)==176
    return header+load+stack+BRIDGE

def reference(archive,request):
    out=bytearray(prefix());out.extend(bytes((-len(out))%16));a=len(out);out.extend(archive);out.extend(bytes((-len(out))%16));r=len(out);out.extend(request)
    struct.pack_into('<QQ',out,96,len(out),len(out))
    struct.pack_into('<i',out,176+ARCHIVE_HOLE,a-176-ARCHIVE_HOLE-4)
    struct.pack_into('<i',out,176+REQUEST_HOLE,r-176-REQUEST_HOLE-4)
    return bytes(out)

def source_program():
    fixed=prefix();base=(len(fixed)+15)&~15
    source=f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<32 or word_load(s,0)!={int.from_bytes(b'HIANWP01','little')} or word_load(s,24)!=0:
        return 4294967295
    a=word_load(s,8)
    r=word_load(s,16)
    if a==0 or r==0 or a>1048576 or r>1048576 or a+r!=length(s)-32:
        return 4294967295
    rp=({base}+a+15)&18446744073709551600
    total=rp+r
    if length(o)<total:
        return 4294967294
    i=0
    while i<total:
        store(o,i,0)
        i=i+1
    fixed(o)
    word_store(o,96,total)
    word_store(o,104,total)
    put4(o,{176+ARCHIVE_HOLE},{base}-{176+ARCHIVE_HOLE+4})
    put4(o,{176+REQUEST_HOLE},rp-{176+REQUEST_HOLE+4})
    copy(s,32,o,{base},a)
    copy(s,32+a,o,rp,r)
    return total

def put4(o:mutbuf,at:u64,v:u64) -> u64:
    store(o,at,v&255)
    store(o,at+1,(v>>8)&255)
    store(o,at+2,(v>>16)&255)
    store(o,at+3,(v>>24)&255)
    return 0

def copy(s:readbuf,at:u64,o:mutbuf,dst:u64,n:u64) -> u64:
    i=0
    while n-i>=8:
        word_store(o,dst+i,word_load(s,at+i))
        i=i+8
    while i<n:
        store(o,dst+i,byte(s,at+i))
        i=i+1
    return 0

def fixed(o:mutbuf) -> u64:
'''
    for at in range(0,len(fixed),8):
        part=fixed[at:at+8]
        if len(part)==8:source+=f'    word_store(o,{at},{int.from_bytes(part,"little")})\n'
        else:
            for i,v in enumerate(part):source+=f'    store(o,{at+i},{v})\n'
    return source+'    return 0\n'

def main():
    p=ROOT/'examples/hia_bootstrap/native_wheel_packer.hepta';p.write_text(render_assembly(document(source_program(),'native_wheel_packer')))
    print(p,p.stat().st_size,flush=True)

if __name__=='__main__':main()
