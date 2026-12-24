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
def bind_linked(raw,expected,binding):
 req(raw[:16]==b'\x7fELF'+bytes([2,1,1,0])+bytes(8),'ELF64 DSO');typ,mach,version=unpack(raw,'<HHI',16);req((typ,mach,version)==(3,62,1),'exact x64 shared object');off=unpack(raw,'<Q',40)[0];sz,num,si=unpack(raw,'<HHH',58);req(sz==64 and 0<si<num and off+num*sz==len(raw),'complete section table');rows=[unpack(raw,'<IIQQQQIIQQ',off+i*sz) for i in range(num)];t=rows[si];names=raw[t[4]:t[4]+t[5]];ss={names[x[0]:names.index(b'\0',x[0])].decode():x for x in rows};tx=ss['.text'];actual=raw[tx[4]:tx[4]+tx[5]];req(tx[1:3]==(1,6) and actual==expected and sum(bool(r[2]&4) for r in rows)==1 and not any(r[5] for r in rows if r[1] in (4,9)),'unchanged complete linked text, no relocations or other text')
 def symbols(symn,strn):
  sy=ss[symn];st=ss[strn];names=raw[st[4]:st[4]+st[5]];tab=raw[sy[4]:sy[4]+sy[5]];result=[];req(len(tab)%24==0,'exact symbol table extent')
  for at in range(0,len(tab),24):
   nm,info,vis,idx,val,size=unpack(tab,'<IBBHQQ',at);result.append((names[nm:names.index(b'\0',nm)].decode(),info,vis,idx,val,size))
  return result
 d=symbols('.dynsym','.dynstr');s=symbols('.symtab','.strtab');outer=binding['spans']['outer'];helper=binding['spans']['helper'];req(d==[('',0,0,0,0,0),('outer',18,0,rows.index(tx),tx[3]+outer['offset'],outer['size'])],'sole exact dynamic outer export');hp=[x for x in s if x[0]=='helper'];req(len(hp)==1 and hp[0][1]==2 and hp[0][3:]==(rows.index(tx),tx[3]+helper['offset'],helper['size']),'exact hidden helper linked symbol')
 phoff=unpack(raw,'<Q',32)[0];psz,pn=unpack(raw,'<HH',54);req(psz==56 and 0<pn<16,'bounded program headers');ph=[unpack(raw,'<IIQQQQQQ',phoff+i*psz) for i in range(pn)];rx=[r for r in ph if r[0]==1 and r[1]&1];stack=[r for r in ph if r[0]==0x6474e551];req(len(rx)==1 and rx[0][1]==5 and len(stack)==1 and stack[0][1]==6 and not any(r[0]==1 and r[1]&3==3 for r in ph),'RX only and no RWX with NX stack');seg=rx[0];req(seg[2]<=tx[4] and tx[4]+tx[5]<=seg[2]+seg[5] and tx[3]-seg[3]==tx[4]-seg[2],'exact linked mapping relation');return {'linked_sha256':sha(raw),'linked_text_sha256':sha(actual),'outer_text_offset':outer['offset'],'helper_text_offset':helper['offset'],'no_relocations':True,'sole_dynamic_export':'outer','hidden_helper':True,'RX_only':True,'NX_stack':True}
