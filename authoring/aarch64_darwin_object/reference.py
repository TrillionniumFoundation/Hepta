"""Independent complete canonical ELF-to-Mach-O oracle for the new HIA owner."""
from __future__ import annotations
import re,struct
CAP=1048576
NAMES=b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0"
def inspect(raw):
 assert isinstance(raw,bytes) and 512<=len(raw)<=CAP
 h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
 assert h[0]==b"\x7fELF\x02\x01\x01"+bytes(9) and h[1:6]==(1,183,1,0,0)
 sh=h[6];assert 64<=sh<=len(raw)-448 and len(raw)==sh+448 and sh%8==0
 assert h[7:]==(0,64,0,0,64,7,4)
 sections=[struct.unpack_from("<IIQQQQIIQQ",raw,sh+i*64) for i in range(7)]
 assert sections[0]==(0,)*10
 text_size=sections[1][5];assert 0<text_size<=len(raw)-64 and text_size%4==0
 symoff=(64+text_size+7)&-8
 symsize=sections[2][5];assert symsize%24==0 and 72<=symsize<=132*24
 count=symsize//24;stroff=symoff+symsize;assert stroff<len(raw)
 strsize=sections[3][5];assert 1<strsize<=len(raw)-stroff
 namesoff=stroff+strsize;assert namesoff<=len(raw)-60
 reloff=(namesoff+60+7)&-8
 relsize=sections[6][5];assert relsize%24==0 and relsize<=len(raw) and reloff+relsize==sh
 expected=[(0,)*10,(1,1,6,0,64,text_size,0,0,16,0),(7,2,0,0,symoff,symsize,3,2,8,24),(15,3,0,0,stroff,strsize,0,0,1,0),(23,3,0,0,namesoff,60,0,0,1,0),(33,1,0,0,namesoff+60,0,0,0,1,0),(49,4,0,0,reloff,relsize,2,1,8,24)]
 assert sections==expected
 assert raw[64+text_size:symoff]==bytes(symoff-64-text_size)
 assert raw[namesoff:namesoff+60]==NAMES and raw[namesoff+60:reloff]==bytes(reloff-namesoff-60)
 syms=[struct.unpack_from("<IBBHQQ",raw,symoff+i*24) for i in range(count)]
 assert syms[0]==(0,)*6 and syms[1]==(0,3,0,1,0,0)
 imports=2 if relsize else 0;exports=count-2-imports;assert 1<=exports<=128
 strings=raw[stroff:stroff+strsize];assert strings[0]==0
 names=[];pos=1
 for index,row in enumerate(syms[2:]):
  assert row[0]==pos
  end=strings.index(0,pos);name=strings[pos:end]
  assert re.fullmatch(rb"[A-Za-z_][A-Za-z_0-9]*",name) and name not in names
  if index<exports:
   assert row[1:4]==(18,0,1) and row[4]%4==0 and row[5]%4==0
   assert 0<=row[4]<text_size and 0<row[5]<=text_size-row[4]
  else:assert row[1:]==(18,0,0,0,0) and name==(b"calloc" if index==exports else b"free")
  names.append(name);pos=end+1
 assert pos==len(strings)
 relocations=[struct.unpack_from("<QQq",raw,reloff+i*24) for i in range(relsize//24)]
 previous=-1
 for at,info,addend in relocations:
  assert previous<at<=text_size-4 and at%4==0
  assert (info&0xffffffff)==283 and info>>32 in (exports+2,exports+3) and addend==0
  assert raw[64+at:68+at]==struct.pack("<I",0x94000000);previous=at
 return {"text":raw[64:64+text_size],"symbols":syms[2:],"names":names,"exports":exports,"imports":imports,"relocations":relocations}
def convert(raw):
 value=inspect(raw);code=value["text"];count=len(value["symbols"]);relocs=value["relocations"]
 codeoff=320;reloff=(codeoff+len(code)+7)&-8;symoff=reloff+8*len(relocs);stroff=symoff+16*count
 strings=b"\0"+b"".join(b"_"+n+b"\0" for n in value["names"])
 strings+=bytes((-len(strings))%8)
 total=stroff+len(strings);assert total<=CAP
 out=bytearray(total)
 struct.pack_into("<8I",out,0,0xfeedfacf,0x100000c,0,1,4,280,0,0)
 struct.pack_into("<II16sQQQQiiII",out,32,0x19,152,b"",0,len(code),codeoff,len(code),7,7,1,0)
 struct.pack_into("<16s16sQQ8I",out,104,b"__text",b"__TEXT",0,len(code),codeoff,4,reloff,len(relocs),0x80000400,0,0,0)
 struct.pack_into("<6I",out,184,2,24,symoff,count,stroff,len(strings))
 struct.pack_into("<20I",out,208,11,80,0,0,0,value["exports"],value["exports"],value["imports"],*([0]*12))
 struct.pack_into("<6I",out,288,0x32,24,1,0x000b0000,0x000b0000,0)
 out[codeoff:codeoff+len(code)]=code
 for i,(at,info,_) in enumerate(reversed(relocs)):struct.pack_into("<II",out,reloff+8*i,at,0x2d000000|((info>>32)-2))
 stringpos=1
 for i,(row,name) in enumerate(zip(value["symbols"],value["names"])):
  exported=i<value["exports"]
  struct.pack_into("<IBBHQ",out,symoff+16*i,stringpos,15 if exported else 1,1 if exported else 0,0,row[4])
  stringpos+=len(name)+2
 out[stroff:]=strings
 return bytes(out),{"text_bytes":len(code),"symbols":count,"exports":value["exports"],"imports":value["imports"],"relocations":len(relocs),"text_offset":codeoff,"relocation_offset":reloff,"symbol_offset":symoff,"string_offset":stroff,"string_bytes":len(strings),"output_bytes":total}
