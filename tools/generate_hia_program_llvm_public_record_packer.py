"""Native package of the fixed public native-record ownership entry."""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_multiversion_image_packer as base
ROOT=Path(__file__).resolve().parents[1]
BRIDGE=bytes.fromhex('b801000000eb0231c0535541544155415641574883ec58488904244989fc4989f54989d64989cf4c89c34c89cd4881fd000040000f85be0400004981ff800000000f82b10400004885db0f84a80400004d85f60f849f0400004889d84801e80f82930400004c89f24c01fa0f82870400004839d373094939c60f82790400004c89e24c01ea0f826d0400004d85ed0f84640400004d85e40f845b0400004939c4732e4839d3732948833c24010f85460400004981fd000000200f8539040000498d8424000040124839c30f85280400004c89f04c01f84939c4733b4939d6733648833c24010f850d0400004981fd000000200f8500040000498d8424002000004939c60f85ef0300004981ff800000000f85e203000031c0ba01000000f00fb153780f85d703000048833c24000f85680100004981fd800000000f85a603000048b8484941504c524231493904240f8592030000b97000000049833c0c000f858203000083c10881f98000000072ea49837c2408000f846b03000049837c2410000f845f03000049817c2418000100000f855003000049837c2420000f844403000049837c2428000f843803000049817c2430000000200f852903000049837c2438000f851d030000498b4424284805000040120f820c0300004839d80f8503030000b94000000049833c0c000f84f302000083c10883f97072ed31c983f978740b48833c0b000f85d902000083c10881f90000010072e5b8270000000f054885c00f8ebe0200004889431048b8484941504c52573148890348895b0848896b18488d05b8fdffff48894320498b44240848894328498b4424104889433048c7433800010000498b44242048894340498b44242848898380000000498b44243048898388000000498b442428482d0000200048898390000000eb7848b8484941504c5257314839030f853802000048395b080f852e02000048396b180f8524020000488d0537fdffff483943200f851302000048837b28000f840802000048837b30000f84fd01000048817b38000100000f85ef01000048837b40000f84e4010000b8270000000f05483943100f85d3010000488b04244889437048899b380100004c89a3400100004c89ab480100004c89b3500100004c89bb5801000048c783000100000000000048c78308010000000000004c89e74c89ee4c89f24c89f94989d84989e9e80000000085c00f847801000083f80a74dc83f8010f843501000083f8020f855c010000488b83a00000004885c00f84970000004883f8010f85420100004881bbc0000000004000000f8531010000488d8300100000483983b80000000f851d0100004883bbc8000000000f850f0100004883bbd0000000000f8501010000488b83a8000000488b93b0000000e81b0100000f82e8000000488bbba8000000488bb3b0000000488d9300100000b9004000004c8b43304c8b4b38ff532889c048898308010000e923ffffff488b83b0000000483b83c00000000f87a1000000488b83a8000000488b93b0000000e8bb0000000f8288000000488b83b8000000488b93b0000000e8ed0000007273488bb3a8000000488bbbb8000000488b8bb00000004839f774194889f04801c84839c7730b4889f84801c84839c67243fcf3a448c7830801000000000000e99efeffff49837e38007529498b7e08498b7610498b56184d8b56204d8b46284d8b4e30498b060f0548898308010000e96efeffffb8fdffffff89042431c08743788b0424eb0cb8fdffffffeb05b8fcffffff4883c458415f415e415d415c5d5bc34989c24901d2723f4c39e0720b4d89e34d01eb4d39da76314839d8720b4989db4901eb4d39da76214c8b9b600100004d85db74134c39d8720e4c039b6801000072054d39da7602f9c3f8c34989c24901d272f4ebc3')
HOLES={'policy': 871}
EXPORTS=(('hia_program_llvm_public_record', 0, 1384),)
EXPORT_SIZE=len(BRIDGE)
ROLES=('policy',)
RELOCATIONS=()
MAGIC=int.from_bytes(b'HIAPLRP1','little')
def fixed_parts():
 names=tuple(x[0] for x in EXPORTS);strings=b'\0'+b''.join(x.encode()+b'\0' for x in names)
 symbols=b''.join([bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0)]+[
  struct.pack('<IBBHQQ',strings.index(name.encode()+b'\0'),18,0,1,offset,size)for name,offset,size in EXPORTS])
 relas=b''
 header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
 rows=[bytes(64)]
 for name,kind,flags,size,link,info,align,extent in [
  ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,0,3,1,8,24),
  ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
  ('.shstrtab',3,0,len(base.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)]:
  rows.append(struct.pack('<IIQQQQIIQQ',base.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
 return header+BRIDGE,relas,symbols,strings,b''.join(rows)
def source_program():
 changes=dict(BRIDGE=BRIDGE,RELOCATIONS=RELOCATIONS,HOLES=HOLES,EXPORT_SIZE=EXPORT_SIZE,ROLES=ROLES,MAGIC=MAGIC,fixed_parts=fixed_parts)
 old={k:getattr(base,k)for k in changes}
 try:
  for k,v in changes.items():setattr(base,k,v)
  source=base.source_program()
 finally:
  for k,v in old.items():setattr(base,k,v)
 for a,b in [('length(s)<48','length(s)<24'),('uint(s,8,8)!=4','uint(s,8,8)!=1'),('total=48','total=24'),('while count<4:','while count<1:'),('at=48','at=24'),('while i<4:','while i<1:'),('if i!=3:','if i!=0:')]:
  assert a in source,a;source=source.replace(a,b)
 return source
def reference_object(flats):
 if len(flats)!=1 or not flats[0] or len(flats[0])>4194304:raise ValueError('one bounded actual public-record HIA policy required')
 prefix,relas,symbols,strings,sections=fixed_parts();raw=bytearray(prefix)
 raw.extend(bytes((-len(raw))%16));struct.pack_into('<i',raw,64+HOLES['policy'],len(raw)-64-HOLES['policy']-4);raw.extend(flats[0])
 if len(raw)-64>16777216:raise ValueError('preserved text limit')
 textsize=len(raw)-64;raw.extend(bytes((-len(raw))%8));offsets=[]
 for data in [relas,symbols,strings,base.SECTIONS]:offsets.append(len(raw));raw.extend(data)
 offsets.append(len(raw));raw.extend(bytes((-len(raw))%8));sh=len(raw);raw.extend(sections)
 struct.pack_into('<Q',raw,40,sh);struct.pack_into('<QQ',raw,sh+88,64,textsize)
 for i,off in enumerate(offsets,2):struct.pack_into('<Q',raw,sh+64*i+24,off)
 return bytes(raw)
def main():
 t=document(source_program(),'program_llvm_public_record_packer')
 p=ROOT/'examples/hia_bootstrap/program_llvm_public_record_packer.hepta';p.write_text(render_assembly(t))
 print(p.name,p.stat().st_size,len(t['functions']),sum(len(f['blocks'])for f in t['functions']),sum(len(b['ops'])for f in t['functions']for b in f['blocks']),flush=True)
 return t
if __name__=='__main__':main()
