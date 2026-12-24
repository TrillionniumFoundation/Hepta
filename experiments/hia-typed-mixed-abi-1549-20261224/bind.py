"""Independent exact static ELF object relocation and complete loaded text binding."""
import struct
from packet import sha,require

def pin(b):return {'bytes':len(b),'sha256':sha(b)}
class ELF:
 def __init__(self,b,machine,kind):
  self.b=b;require(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(kind,machine),'ELF header identity');off=struct.unpack_from('<Q',b,40)[0];size,n,sti=struct.unpack_from('<HHH',b,58);require(size==64 and 0<sti<n<4096 and off+size*n<=len(b),'section extent');self.sec=[struct.unpack_from('<II4QII2Q',b,off+i*size) for i in range(n)];names=self.data(self.sec[sti]);self.by={self.string(names,s[0]):s for s in self.sec};sym=self.by['.symtab'];st=self.data(self.sec[sym[6]]);require(sym[9]==24 and sym[5]%24==0,'symbol table extent');self.syms=[(self.string(st,k),i,s,v,sz) for k,i,o,s,v,sz in struct.iter_unpack('<IBBHQQ',self.data(sym))];self.defs={name:(v,sz,s) for name,i,s,v,sz in self.syms if s and i&15==2 and sz};text=self.by['.text'];require(text[2]&4 and not text[2]&1,'RX text');
  if kind==2:
   po=struct.unpack_from('<Q',b,32)[0];pe,pn=struct.unpack_from('<HH',b,54);require(pe==56 and po+pn*pe<=len(b),'program headers');ph=[struct.unpack_from('<II6Q',b,po+i*pe) for i in range(pn)];require(not any(t==1 and flags&3==3 for t,flags,*_ in ph) and any(t==0x6474e551 and not flags&1 for t,flags,*_ in ph),'RWX or executable stack');self.ph=ph
 @staticmethod
 def string(b,n):
  require(0<=n<len(b),'string offset');e=b.find(b'\0',n);require(e>=n,'string terminator');return b[n:e].decode()
 def data(self,s):require(s[4]+s[5]<=len(self.b),'section extent');return self.b[s[4]:s[4]+s[5]]
 def file_at(self,addr,n):
  v=[s[4]+addr-s[3] for s in self.sec if s[3]<=addr and addr+n<=s[3]+s[5] and s[1]!=8 and s[2]&2];require(len(v)==1,'linked text file extent');return v[0]
 def symbol(self,name):
  found=[v for n,i,s,v,sz in self.syms if n==name and s and i&15==2];require(len(set(found))==1,'symbol target missing or ambiguous '+name);return found[0]

def bind(t,raw,linked,anchor,adapter=False,call_offsets=None):
 m=62 if t==0 else 183;o=ELF(raw,m,1);e=ELF(linked,m,2);text=o.data(o.by['.text']);off=o.defs[anchor][0];base=e.defs[anchor][0]-off;file=e.file_at(base,len(text));v=e.b[file:file+len(text)];patched=bytearray(v);records=[];seen=set();rels=list(struct.iter_unpack('<QQq',o.data(o.by['.rela.text']))) if '.rela.text' in o.by else []
 require(rels and (not adapter or len(rels)==len(call_offsets)),'exact relocation inventory');require(all(n in e.defs and e.defs[n][0]-base==val and e.defs[n][1]==size for n,(val,size,_) in o.defs.items()),'all original function spans exact')
 for at,info,add in rels:
  require(info>>32<len(o.syms) and at not in seen and 0<=at<len(text)-3,'relocation extent');seen.add(at);name=o.syms[info>>32][0];target=e.symbol(name);require(name in o.defs or (name in call_offsets.values() if adapter else name=='abort'),'explicit relocation target')
  if adapter:require(at in call_offsets and name==call_offsets[at],'adapter exact ordered raw entry target')
  if t==0:
   require(info&0xffffffff==4 and add==-4 and at>0 and text[at-1:at+4]==b'\xe8\0\0\0\0','exact x64 PLT32 CALL');disp=struct.unpack_from('<i',v,at)[0];require(v[at-1]==0xe8 and base+at+4+disp==target,'actual x64 linked CALL target');patched[at:at+4]=text[at:at+4]
  else:
   require(info&0xffffffff==283 and add==0 and at%4==0 and text[at:at+4]==b'\0\0\0\x94','exact A64 CALL26');w=struct.unpack_from('<I',v,at)[0];require(w>>26==37,'BL opcode');imm=w&0x3ffffff
   if imm&(1<<25):imm-=1<<26
   require(base+at+imm*4==target,'actual A64 linked BL target');disp=imm;patched[at:at+4]=text[at:at+4]
  records.append({'offset':at,'symbol':name,'target':target,'actual_disp':disp})
 require(bytes(patched)==text,'changed nonrelocation text');return {'object':pin(raw),'linked_text':pin(v),'original_text':pin(text),'linked_file_offset':file,'linked_virtual_base':base,'anchor_offset':off,'function_spans':len(o.defs),'relocations':records,'no_rwx':True,'nonexec_stack':True}
