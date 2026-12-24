import struct
def unwind(frame):
 if frame<=128:return bytes([1,7,1,0,7,((frame//8-1)<<4)|2,0,0])
 return bytes([1,7,2,0,7,1])+struct.pack('<H',frame//8)

def reference(text,name,frame):
 # Independent explicit PE/COFF x64 V1 frame-only reference:
 # https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64?view=msvc-180
 strings=bytearray(b'\0'*4);syms=[]
 for n,value,sec,typ,storage in [(name,0,1,0x20,2),('__hia_win_end',len(text),1,0,3),('__hia_win_unwind',0,2,0,3)]:
  b=n.encode()
  if len(b)<=8:field=b.ljust(8,b'\0')
  else:field=struct.pack('<II',0,len(strings));strings.extend(b+b'\0')
  syms.append(struct.pack('<8sIhHBB',field,value,sec,typ,storage,0))
 struct.pack_into('<I',strings,0,len(strings));raw=bytearray(bytes(140));h=[]
 for n,content,rel,flags in [(b'.text',text,b'',0x60500020),(b'.xdata',unwind(frame),b'',0x40300040),(b'.pdata',bytes(12),b''.join(struct.pack('<IIH',4*i,i,3) for i in range(3)),0x40300040)]:
  raw.extend(bytes((-len(raw))%4));off=len(raw);raw.extend(content);rat=len(raw) if rel else 0;raw.extend(rel);h.append(struct.pack('<8sIIIIIIHHI',n.ljust(8,b'\0'),0,0,len(content),off,rat,0,len(rel)//10,0,flags))
 raw.extend(bytes((-len(raw))%4));sym=len(raw);raw.extend(b''.join(syms));raw.extend(strings);raw[:20]=struct.pack('<HHIIIHH',0x8664,3,0,sym,3,0,0);raw[20:140]=b''.join(h);return bytes(raw)

def inspect_coff(raw,text,name,frame):
 h=struct.unpack_from('<HHIIIHH',raw,0);assert h[:3]==(0x8664,3,0) and h[4:]==(3,0,0);sym=h[3]
 sections=[struct.unpack_from('<8sIIIIIIHHI',raw,20+40*i) for i in range(3)]
 assert [s[0].rstrip(bytes(1)) for s in sections]==[b'.text',b'.xdata',b'.pdata']
 for s,content,flags in zip(sections,(text,unwind(frame),bytes(12)),(0x60500020,0x40300040,0x40300040)):
  assert s[3]==len(content) and s[-1]==flags and raw[s[4]:s[4]+s[3]]==content and s[4]%4==0
 assert sections[0][7]==sections[1][7]==0 and sections[2][7]==3
 relrows=[struct.unpack_from('<IIH',raw,sections[2][5]+10*i) for i in range(3)];assert relrows==[(4*i,i,3) for i in range(3)]
 st=sym+54;stsize=struct.unpack_from('<I',raw,st)[0];assert st+stsize==len(raw)
 for i,(want,val,sec,typ,storage) in enumerate([(name,0,1,0x20,2),('__hia_win_end',len(text),1,0,3),('__hia_win_unwind',0,2,0,3)]):
  rn,v,s,t,c,a=struct.unpack_from('<8sIhHBB',raw,sym+18*i);assert (v,s,t,c,a)==(val,sec,typ,storage,0)
  if rn[:4]==bytes(4):
   no=struct.unpack('<II',rn)[1];actual=raw[st+no:raw.index(0,st+no)].decode()
  else:actual=rn.rstrip(bytes(1)).decode()
  assert actual==want
 return {'coff_header':h,'sections':[{ 'name':s[0].rstrip(bytes(1)).decode(),'size':s[3],'offset':s[4],'reloc_count':s[7]} for s in sections],'relocs':relrows,'unwind_hex':unwind(frame).hex()}

def inspect_pe(raw,text,frame):
 assert raw[:2]==b'MZ';off=struct.unpack_from('<I',raw,0x3c)[0];assert raw[off:off+4]==b'PE\0\0';machine,nsec,*rest=struct.unpack_from('<HHIIIHH',raw,off+4);assert machine==0x8664;opt=off+24;optsize=rest[-2];assert struct.unpack_from('<H',raw,opt)[0]==0x20b;entry=struct.unpack_from('<I',raw,opt+16)[0]
 secs={}
 for i in range(nsec):
  row=struct.unpack_from('<8sIIIIIIHHI',raw,opt+optsize+40*i);secs[row[0].rstrip(bytes(1)).decode()]=row
 t=secs['.text'];x=secs['.xdata'];p=secs['.pdata'];assert entry==t[2] and raw[t[4]:t[4]+len(text)]==text and raw[x[4]:x[4]+8]==unwind(frame)
 pd=struct.unpack_from('<III',raw,p[4]);assert pd==(t[2],t[2]+len(text),x[2]),pd
 return {'pe_machine':machine,'entry_rva':entry,'pdata_rvas':pd,'xdata_hex':unwind(frame).hex(),'actual_pe_bytes':len(raw)}
