"""Native fixed six-role Core resource-budget component packer."""
from pathlib import Path
import struct
from tools import generate_hia_multiversion_image_packer as base
from tools.generate_hia_program_llvm_budget_common import llvm,render_assembly
ROOT=Path(__file__).resolve().parents[1]
BRIDGE=bytes.fromhex('555341544155415641574883ec084989fc4989f54989d64989cf4c89c34c89cd4d85e40f84200200004d85f60f84170200004885db0f840e0200004983fd400f82040200004981ff000001000f82f70100004881fd000000080f85ea01000048f7c3070000000f85dd0100004c89e04c01e80f82d10100004c89f14c01f90f82c50100004889da4801ea0f82b90100004939cc73094939c60f82ab0100004939d473094839c30f829d0100004939d673094839cb0f828f01000048c704240000000048b8484941424749433149390424750a48c7042401000000eb0c4c89f731c0b900020000f3aa4c89e74c89ee4c89f24c89f94989d84989e9e80000000048833c24010f844401000085c00f843c01000083f801741d83f802744183f803745e83f804747b83f8050f8496000000e915010000498d7c2440498b7424104889dab9000080014c8d830000800641b900008001e800000000e9de0000004c89e74c89ee498d9600100000b9808000004989d84989e9e800000000e9bc0000004c89e74c89ee498d9600100000b9808000004989d84989e9e800000000e99a0000004c89e74c89ee498d96000001004c89f94881e9000001004989d84989e9e800000000eb76488dbb0080400731c0b9a0040000f3aa4983be1001000000750c498d7c2440498b742410eb264983be10010000017554498dbe00000100498bb6180100004c89f8482d000001004839c67738498b8620010000483de0ffff077729488d1403b9200000004c8d830080400741b9a0040000e80000000089c049898608010000e99ffeffffb8fdffffff4883c408415f415e415d415c5b5dc3')
ROLES=('owner','decode','graph','heap','report','hash')
HOLES=(251,340,374,408,447,567)
MAGIC=int.from_bytes(b'HIABGPK1','little')
HEADER=72
MODE_OFFSET=64
def fixed_parts():
    strings=b'\0hia_program_llvm_budget\0'
    symbols=b''.join([bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0),struct.pack('<IBBHQQ',1,18,0,1,0,len(BRIDGE))])
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
    rows=[bytes(64)]
    for name,kind,flags,size,link,info,align,extent in [
        ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,0,3,1,8,24),
        ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
        ('.shstrtab',3,0,len(base.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)]:
        rows.append(struct.pack('<IIQQQQIIQQ',base.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
    return header+BRIDGE,symbols,strings,b''.join(rows)
def reference_object(flats):
    if len(flats)!=6 or any(not x or len(x)>4194304 for x in flats):
        raise ValueError('six actual bounded HIA roles required')
    prefix,symbols,strings,sections=fixed_parts()
    raw=bytearray(prefix)
    for hole,flat in zip(HOLES,flats):
        raw.extend(bytes((-len(raw))%16))
        struct.pack_into('<i',raw,64+hole,len(raw)-64-hole-4)
        raw.extend(flat)
    if len(raw)-64>4194304:
        raise ValueError('preserved bounded component text domain')
    textsize=len(raw)-64;raw.extend(bytes((-len(raw))%8));offsets=[]
    for part in (b'',symbols,strings,base.SECTIONS):
        offsets.append(len(raw));raw.extend(part)
    offsets.append(len(raw));raw.extend(bytes((-len(raw))%8));sh=len(raw);raw.extend(sections)
    struct.pack_into('<Q',raw,40,sh);struct.pack_into('<QQ',raw,sh+88,64,textsize)
    for i,off in enumerate(offsets,2):struct.pack_into('<Q',raw,sh+64*i+24,off)
    return bytes(raw)
def reference_flat(flats):
    obj=reference_object(flats);sh=struct.unpack_from('<Q',obj,40)[0]
    n=struct.unpack_from('<Q',obj,sh+96)[0]
    return obj[64:64+n]
def source_program():
    prefix,symbols,strings,sections=fixed_parts();functions=[];calls={}
    for name,raw in (('prefix',prefix),('tail',symbols+strings+base.SECTIONS),('sections',sections),('bridge',BRIDGE)):
        calls[name],src=base.emitters(name,raw);functions.append(src)
    source=f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)<512:
        return 4294967294
    if length(s)<72 or uint(s,0,8)!={MAGIC} or uint(s,8,8)!=6 or uint(s,64,8)>1:
        return 4294967295
    total=72
    i=0
    while i<6:
        n=uint(s,16+i*8,8)
        if n==0 or n>4194304:
            return 4294967295
        write(w,i*8,n,8)
        total=total+n
        i=i+1
    if total!=length(s):
        return 4294967295
    layout(w)
    if get(w,256)-64>4194304:
        return 4294967295
    if uint(s,64,8)==1:
        return pack_flat(s,o,w)
    n=get(w,312)
    if length(o)<n:
        return 4294967294
    i=0
    while i<n:
        store(o,i,0)
        i=i+1
'''
    for key,at in (('prefix','0'),('tail','get(w,264)'),('sections','get(w,304)')):
        for fn in calls[key]:source+=f'    {fn}(o,{at})\n'
    source+='''    sections=get(w,304)
    write(o,40,sections,8)
    write(o,sections+88,64,8)
    write(o,sections+96,get(w,256)-64,8)
    write(o,sections+152,get(w,264),8)
    write(o,sections+216,get(w,272),8)
    write(o,sections+280,get(w,280),8)
    write(o,sections+344,get(w,288),8)
    write(o,sections+408,get(w,296),8)
'''
    for i,hole in enumerate(HOLES):source+=f'    write(o,{64+hole},get(w,{128+i*8})-{64+hole+4},4)\n'
    source+='''    at=72
    i=0
    while i<6:
        copy(s,o,at,get(w,128+i*8),get(w,i*8))
        at=at+get(w,i*8)
        i=i+1
    return get(w,312)
def layout(w:mutbuf) -> u64:
'''
    source+=f'    at=({len(prefix)}+15)&18446744073709551600\n'
    source+='''    i=0
    while i<6:
        write(w,128+i*8,at,8)
        at=at+get(w,i*8)
        if i!=5:
            at=(at+15)&18446744073709551600
        i=i+1
    write(w,256,at,8)
    at=(at+7)&18446744073709551608
    write(w,264,at,8)
    write(w,272,at,8)
'''
    source+=f'''    at=at+{len(symbols)}
    write(w,280,at,8)
    at=at+{len(strings)}
    write(w,288,at,8)
    at=at+{len(base.SECTIONS)}
    write(w,296,at,8)
    at=(at+7)&18446744073709551608
    write(w,304,at,8)
    write(w,312,at+448,8)
    return 0
def get(w:mutbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(w,at+i)<<(8*i))
        i=i+1
    return value
def pack_flat(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n=get(w,256)-64
    if length(o)<n:
        return 4294967294
    i=0
    while i<n:
        store(o,i,0)
        i=i+1
'''
    for fn in calls['bridge']:source+=f'    {fn}(o,0)\n'
    for i,hole in enumerate(HOLES):source+=f'    write(o,{hole},get(w,{128+i*8})-{64+hole+4},4)\n'
    source+='''    at=72
    i=0
    while i<6:
        copy(s,o,at,get(w,128+i*8)-64,get(w,i*8))
        at=at+get(w,i*8)
        i=i+1
    return n
'''
    return source+'\n'+'\n'.join(functions)+base.HELPERS
def main():
    d=llvm.document(source_program(),'program_llvm_budget_packer')
    f=len(d['functions']);b=sum(len(x['blocks'])for x in d['functions']);o=sum(len(y['ops'])for x in d['functions']for y in x['blocks'])
    assert f<=128 and b<=1536 and o<=8192 and all(len(x['blocks'])<256 for x in d['functions']),(f,b,o)
    p=ROOT/'examples/hia_bootstrap/program_llvm_budget_packer.hepta';p.write_text(render_assembly(d))
    print(p.name,p.stat().st_size,f,b,o,flush=True)
    return d
if __name__=='__main__':main()
