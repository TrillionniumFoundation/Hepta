"""Two HIA leaves and fixed parent bindings for the FD component loader.

The parent resolves all hia_engine_* imports to its existing native bodies.
Only dlopen/dlsym/dlclose remain libc imports; no caller can choose an entry.
"""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_program_llvm_engine_binding_packer as full
ROOT=Path(__file__).resolve().parents[1]
ROLES=('loader','catalog')
MAGIC=int.from_bytes(b'HIALLFS2','little')
IMPORTS=full.IMPORTS+('hia_engine_stable_file','hia_engine_sha256_stream','hia_engine_native_mapping')
BRIDGE=full.OUTER
HOLES={'loader':[full.OUTER_HOLES['policy']],'catalog':[full.OUTER_HOLES['catalog']]}
RELOCATIONS=full.RELOCATIONS+((full.OUTER_HOLES['stable'],'hia_engine_stable_file'),(full.OUTER_HOLES['sha'],'hia_engine_sha256_stream'),(full.OUTER_HOLES['mapping'],'hia_engine_native_mapping'))
SHARED_PINS={
 'hia_engine_stable_file':dict(bytes=130848,sha256='d28c858278190e501e99683c24613a1f7db790b67c063a78c2ce7e2f92ebf789'),
 'hia_engine_sha256_stream':dict(bytes=33264,sha256='d18077e7a13f00859e61101cf487ae579def62df2f5288066dfbb305ae386bfc'),
 'hia_engine_native_mapping':dict(bytes=80848,sha256='39b2175453bda3f81ce233c5fe31290e22e0d6f83b69fd57c46d396a6cf895f3')}
def fixed_parts():
 strings=bytearray(b'\0');positions={}
 for name in('hia_program_llvm_engine_binding',*IMPORTS):
  positions[name]=len(strings);strings.extend(name.encode()+b'\0')
 symbols=[bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0),struct.pack('<IBBHQQ',positions['hia_program_llvm_engine_binding'],18,0,1,0,len(BRIDGE))]
 symbols.extend(struct.pack('<IBBHQQ',positions[name],16,0,0,0,0)for name in IMPORTS);symbols=b''.join(symbols)
 relas=b''.join(struct.pack('<QQq',at,((3+IMPORTS.index(name))<<32)|4,-4)for at,name in RELOCATIONS)
 header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
 rows=[bytes(64)]
 for name,kind,flags,size,link,info,align,extent in(
  ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,len(relas),3,1,8,24),
  ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
  ('.shstrtab',3,0,len(full.common.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)):
  rows.append(struct.pack('<IIQQQQIIQQ',full.common.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
 return header+BRIDGE,relas,symbols,bytes(strings),b''.join(rows)
def source_program():
 values=dict(ROLES=ROLES,MAGIC=MAGIC,BRIDGE=BRIDGE,HOLES=HOLES,fixed_parts=fixed_parts)
 saved={key:getattr(full.generic,key)for key in values}
 try:
  for key,value in values.items():setattr(full.generic,key,value)
  source=full.generic.source_program()
 finally:
  for key,value in saved.items():setattr(full.generic,key,value)
 for old,new in(('length(s)<48','length(s)<32'),('uint(s,8,8)!=4','uint(s,8,8)!=2'),('total=48','total=32'),
  ('while count<4:','while count<2:'),('at=48','at=32'),('while i<4:','while i<2:'),('if i!=3:','if i!=1:')):
  assert old in source,old;source=source.replace(old,new)
 return source
def reference_object(parts):
 if len(parts)!=2 or any(not x or len(x)>4194304 for x in parts):raise ValueError('two bounded HIA leaves')
 prefix,relas,symbols,strings,sections=fixed_parts();raw=bytearray(prefix)
 for role,part in zip(ROLES,parts):
  raw.extend(bytes((-len(raw))%16))
  for at in HOLES[role]:struct.pack_into('<i',raw,64+at,len(raw)-64-at-4)
  raw.extend(part)
 n=len(raw)-64
 if n>16777216:raise ValueError('original 16MiB text')
 raw.extend(bytes((-len(raw))%8));tail=[]
 for data in(relas,symbols,strings,full.common.SECTIONS):tail.append(len(raw));raw.extend(data)
 tail.append(len(raw));raw.extend(bytes((-len(raw))%8));sh=len(raw);raw.extend(sections)
 struct.pack_into('<Q',raw,40,sh);struct.pack_into('<QQ',raw,sh+88,64,n)
 for i,at in enumerate(tail,2):struct.pack_into('<Q',raw,sh+i*64+24,at)
 return bytes(raw)
def main():
 t=document(source_program(),'program_llvm_engine_binding_shared_packer')
 assert len(t['functions'])<=128 and all(len(f['blocks'])<256 for f in t['functions'])
 assert sum(len(f['blocks'])for f in t['functions'])<=1536
 assert sum(len(b['ops'])for f in t['functions']for b in f['blocks'])<=8192
 p=ROOT/'examples/hia_bootstrap/program_llvm_engine_binding_shared_packer.hepta';p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
