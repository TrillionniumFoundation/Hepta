"""Independent finite supplied x64 ELF object and exact linked internal call text custody."""
import hashlib,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def unpack(raw,fmt,at):
 n=struct.calcsize(fmt);req(0<=at<=len(raw)-n,'bounded ELF data');return struct.unpack_from(fmt,raw,at)
def aligned(k,a):return (k+a-1)//a*a
def strings(names):
 t=bytearray(b'\0');d={}
 for n in names:d[n]=len(t);t.extend(n.encode()+b'\0')
 return bytes(t),d
def bind(raw):
 req(type(raw) is bytes and 64<=len(raw)<=65536,'bounded immutable ELF');h=unpack(raw,'<16sHHIQQQIHHHHHH',0);off=h[6];req(h==(b'\x7fELF'+bytes([2,1,1,0])+bytes(8),1,62,1,0,0,off,0,64,0,0,64,7,5) and off%8==0 and off+448==len(raw),'exact closed ET_REL header')
 ss=[unpack(raw,'<IIQQQQIIQQ',off+64*i) for i in range(7)];req(ss[0]==(0,)*10,'null section');names=('.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack');st,sidx=strings(names);symstrings,symidx=strings(('helper','outer'));n=ss[1][5];req(0<n<=128,'complete finite text')
 specs=((1,6,16,0,0,0,n),(4,0,8,24,3,1,0),(2,0,8,24,4,3,96),(3,0,1,0,0,0,len(symstrings)),(3,0,1,0,0,0,len(st)),(1,0,1,0,0,0,0));cursor=64;contents={}
 for name,row,spec in zip(names,ss[1:],specs):
  typ,flags,al,entsz,link,info,size=spec;at=aligned(cursor,al);req(row==(sidx[name],typ,flags,0,at,size,link,info,al,entsz) and at+size<=off and not any(raw[cursor:at]),'exact ELF section '+name);contents[name]=raw[at:at+size];cursor=at+size
 req(off==aligned(cursor,8) and not any(raw[cursor:off]) and contents['.strtab']==symstrings and contents['.shstrtab']==st,'exact section names and no hidden bytes')
 table=contents['.symtab'];req(table[:24]==bytes(24) and unpack(table,'<IBBHQQ',24)==(0,3,0,1,0,0),'null and text-section symbols')
 spans={}
 for i,name,info,visibility in [(2,'helper',2,2),(3,'outer',18,0)]:
  s=unpack(table,'<IBBHQQ',i*24);req(s[:4]==(symidx[name],info,visibility,1) and 0<s[5]<=n and s[4]+s[5]<=n,'exact hidden local/public typed function');spans[name]={'offset':s[4],'size':s[5],'visibility':'hidden-local' if name=='helper' else 'public'}
 cur=0;text=contents['.text']
 for name in sorted(spans,key=lambda n:spans[n]['offset']):
  s=spans[name];req(s['offset']==cur,'function spans partition complete text');cur+=s['size'];s['text_sha256']=sha(text[s['offset']:cur])
 req(cur==n,'unbound executable bytes');return text,{'object_sha256':sha(raw),'text_sha256':sha(text),'text_offset':ss[1][4],'text_bytes':len(text),'spans':spans,'elf_relocations':[],'imports':[],'complete_text_partition':True}
