from pathlib import Path
import ctypes,hashlib,struct,os
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
def req(x,m):
 if not x:raise ValueError(m)
def verify_object(obj,code,name):
 req(obj[:6]==b'\x7fELF\x02\x01','ELF64 little-endian');header=struct.unpack_from('<16sHHIQQQIHHHHHH',obj)
 req(header[1]==1 and header[2]==62 and header[11]==64,'ET_REL x64 section header extent')
 shoff=header[6];num=header[12];strid=header[13];req(0<strid<num and shoff+64*num<=len(obj),'exact ELF section inventory extent')
 sec=[struct.unpack_from('<IIQQQQIIQQ',obj,shoff+64*i) for i in range(num)]
 def contents(s):req(s[4]+s[5]<=len(obj),'exact section file extent');return obj[s[4]:s[4]+s[5]]
 names=contents(sec[strid])
 def string(buf,a):req(a<len(buf) and b'\0' in buf[a:],'exact ELF string');return buf[a:buf.index(b'\0',a)].decode('ascii')
 ss={string(names,s[0]):(i,s) for i,s in enumerate(sec)};idx,t=ss['.text'];req(t[1]==1 and t[2]&7==6 and contents(t)==code and all(s[1] not in (4,9) or s[5]==0 for s in sec),'complete actual machine text exact no relocation')
 req(all(not(s[2]&4) or i==idx for i,s in enumerate(sec)),'sole executable .text')
 _,sym=ss['.symtab'];buf=contents(sym);strings=contents(sec[sym[6]]);req(sym[9]==24 and len(buf)%24==0,'exact symtab shape');func=[]
 for pos in range(0,len(buf),24):
  nm,info,other,sh,value,size=struct.unpack_from('<IBBHQQ',buf,pos)
  if info&15==2:func.append((string(strings,nm),info>>4,other,sh,value,size))
 req(func==[(name,1,0,idx,0,len(code))],'sole actual public named STT_FUNC')
 return {'text_offset':t[4],'text_bytes':len(code),'public_function':name,'relocations':0,'sections':list(ss)}
live=[]
def sealed_load(raw,names):
 fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed native artifact bytes')
 dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};identity=verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fd,fs,identity
def stable_identity(v):return {'file_bytes':v['file_bytes'],'seals':v['seals'],'symbols':v['symbols'],'serialized_evidence_is_authority':False}
