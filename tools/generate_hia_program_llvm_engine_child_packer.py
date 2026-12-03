"""Native fixed LLVM engine product with eleven explicit algorithm leaves.

The original ten-role renderer and metadata body keep their exact six-argument
entry ABI. This packer emits only those leaves and the unchanged mechanical
renderer bridge. No Value arena, caller pointer or runtime loader is embedded.
"""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_multiversion_image_packer as base
from tools import generate_hia_program_llvm_packer as renderer

ROOT=Path(__file__).resolve().parents[1]
BRIDGE=renderer.BRIDGE
ROLES=renderer.ROLES+('metadata',)
FIXUPS=renderer.FIXUPS
EXPORTS=('hia_program_llvm','hia_program_llvm_metadata')
MAGIC=int.from_bytes(b'HIALLPE1','little')
COUNT=11
HEADER=112
T=176
assert len(ROLES)==COUNT and len(BRIDGE)==renderer.EXPORT_SIZE==514

def fixed_parts():
 strings=b'\0'+b''.join(name.encode('ascii')+b'\0'for name in EXPORTS)
 symbols=b''.join((bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0),
  struct.pack('<IBBHQQ',strings.index(EXPORTS[0].encode()+b'\0'),18,0,1,0,len(BRIDGE)),
  struct.pack('<IBBHQQ',strings.index(EXPORTS[1].encode()+b'\0'),18,0,1,0,0)))
 header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
 rows=[bytes(64)]
 for name,kind,flags,size,link,info,align,extent in (
  ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,0,3,1,8,24),
  ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
  ('.shstrtab',3,0,len(base.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)):
  rows.append(struct.pack('<IIQQQQIIQQ',base.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
 return header+BRIDGE,b'',symbols,strings,b''.join(rows)

def reference_object(parts):
 if len(parts)!=COUNT or any(not p or len(p)>4194304 for p in parts):
  raise ValueError('eleven bounded single-algorithm HIA leaves required')
 prefix,relas,symbols,strings,sections=fixed_parts();raw=bytearray(prefix);offsets={}
 for role,part in zip(ROLES,parts):
  raw.extend(bytes((-len(raw))%16));offsets[role]=len(raw);raw.extend(part)
 for role,at in FIXUPS:
  assert raw[64+at:68+at]==bytes(4)
  struct.pack_into('<i',raw,64+at,offsets[role]-64-at-4)
 n=len(raw)-64
 if n>16777216:raise ValueError('original text limit')
 raw.extend(bytes((-len(raw))%8));tail=[]
 for body in (relas,symbols,strings,base.SECTIONS):tail.append(len(raw));raw.extend(body)
 tail.append(len(raw));raw.extend(bytes((-len(raw))%8));sh=len(raw);raw.extend(sections)
 struct.pack_into('<QQ',raw,tail[1]+3*24+8,offsets['metadata']-64,len(parts[-1]))
 struct.pack_into('<Q',raw,40,sh);struct.pack_into('<QQ',raw,sh+88,64,n)
 for i,at in enumerate(tail,2):struct.pack_into('<Q',raw,sh+64*i+24,at)
 return bytes(raw)

def reference_flat(parts):
 raw=reference_object(parts);sh=struct.unpack_from('<Q',raw,40)[0];n=struct.unpack_from('<Q',raw,sh+96)[0]
 return raw[64:64+n]

def source_program():
 prefix,relas,symbols,strings,sections=fixed_parts();calls={};helpers=[]
 for name,raw in (('prefix',prefix),('tail',relas+symbols+strings+base.SECTIONS),('sections',sections),('bridge',BRIDGE)):
  calls[name],body=base.emitters(name,raw);helpers.append(body)
 s=f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)<512:
        return 4294967294
    if length(s)<{HEADER} or uint(s,0,8)!={MAGIC} or uint(s,8,8)!={COUNT} or uint(s,{HEADER-8},8)>1:
        return 4294967295
    total={HEADER}
    i=0
    while i<{COUNT}:
        n=uint(s,16+i*8,8)
        if n==0 or n>4194304:
            return 4294967295
        write(w,i*8,n,8)
        total=total+n
        i=i+1
    if total!=length(s):
        return 4294967295
    layout(w)
    if get(w,{T})-64>16777216:
        return 4294967295
    if uint(s,{HEADER-8},8)==1:
        return flat(s,o,w)
    n=get(w,{T+56})
    if length(o)<n:
        return 4294967294
    i=0
    while i<n:
        store(o,i,0)
        i=i+1
'''
 for name,at in (('prefix','0'),('tail',f'get(w,{T+8})'),('sections',f'get(w,{T+48})')):
  for fn in calls[name]:s+=f'    {fn}(o,{at})\n'
 s+=f'''    sh=get(w,{T+48})
    write(o,40,sh,8)
    write(o,sh+88,64,8)
    write(o,sh+96,get(w,{T})-64,8)
    write(o,get(w,{T+16})+80,get(w,{COUNT*8+10*8})-64,8)
    write(o,get(w,{T+16})+88,get(w,80),8)
'''
 for i in range(2,7):s+=f'    write(o,sh+{64*i+24},get(w,{T+8*(i-1)}),8)\n'
 for role,at in FIXUPS:s+=f'    write(o,{64+at},get(w,{COUNT*8+8*ROLES.index(role)})-{64+at+4},4)\n'
 s+=f'''    at={HEADER}
    i=0
    while i<{COUNT}:
        copy(s,o,at,get(w,{COUNT*8}+i*8),get(w,i*8))
        at=at+get(w,i*8)
        i=i+1
    return get(w,{T+56})

def layout(w:mutbuf) -> u64:
    at=({len(prefix)}+15)&18446744073709551600
    i=0
    while i<{COUNT}:
        write(w,{COUNT*8}+i*8,at,8)
        at=at+get(w,i*8)
        if i!={COUNT-1}:
            at=(at+15)&18446744073709551600
        i=i+1
    write(w,{T},at,8)
    at=(at+7)&18446744073709551608
    write(w,{T+8},at,8)
    write(w,{T+16},at,8)
    at=at+{len(symbols)}
    write(w,{T+24},at,8)
    at=at+{len(strings)}
    write(w,{T+32},at,8)
    at=at+{len(base.SECTIONS)}
    write(w,{T+40},at,8)
    at=(at+7)&18446744073709551608
    write(w,{T+48},at,8)
    write(w,{T+56},at+448,8)
    return 0

def flat(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n=get(w,{T})-64
    if length(o)<n:
        return 4294967294
    i=0
    while i<n:
        store(o,i,0)
        i=i+1
'''
 for fn in calls['bridge']:s+=f'    {fn}(o,0)\n'
 for role,at in FIXUPS:s+=f'    write(o,{at},get(w,{COUNT*8+8*ROLES.index(role)})-{64+at+4},4)\n'
 s+=f'''    at={HEADER}
    i=0
    while i<{COUNT}:
        copy(s,o,at,get(w,{COUNT*8}+i*8)-64,get(w,i*8))
        at=at+get(w,i*8)
        i=i+1
    return n

def get(w:mutbuf,at:u64) -> u64:
    return word_load(w,at)
'''
 return s+'\n'+'\n'.join(helpers)+base.HELPERS

def main():
 t=document(source_program(),'program_llvm_engine_child_packer')
 assert len(t['functions'])<=128
 assert sum(len(f['blocks'])for f in t['functions'])<=1536
 assert sum(len(b['ops'])for f in t['functions']for b in f['blocks'])<=8192
 assert all(len(f['blocks'])<256 for f in t['functions'])
 p=ROOT/'examples/hia_bootstrap/program_llvm_engine_child_packer.hepta'
 p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)

if __name__=='__main__':main()
