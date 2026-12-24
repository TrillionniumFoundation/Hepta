"""Independent read-only complete native object/typed relocation and ELF payload audit."""
import hashlib,json,struct,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,stridx=struct.unpack_from('<HHH',raw,58);assert size==64 and 0<stridx<num
 rs=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)];s=rs[stridx];names=raw[s[4]:s[4]+s[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in rs}
def payload(raw,s):return raw[s[4]:s[4]+s[5]]
def objects(d,rows):
 result=[]
 for row in rows:
  i=row['module_index'];base=d/('module-'+str(i));ob=base.with_suffix('.o').read_bytes();assert sha(ob)==row['object_sha256'] and len(ob)==row['object_bytes']
  for ext,field in [('.hepta','source'),('.packet.bin','packet')]:
   b=base.with_suffix(ext).read_bytes();assert sha(b)==row[field+'_sha256'] and len(b)==row[field+'_bytes']
  s=sections(ob);t=payload(ob,s['.text']);strings=payload(ob,s['.strtab']);symraw=payload(ob,s['.symtab']);syms=[]
  for at in range(0,len(symraw),24):
   name,info,other,si,value,size=struct.unpack_from('<IBBHQQ',symraw,at);n=strings[name:strings.index(b'\0',name)].decode();syms.append((n,si,value,size,info,other))
  defined={n:(value,size) for n,si,value,size,info,other in syms if n and si and info&15==2}
  undefined={n for n,si,v,z,info,other in syms if n and not si}
  ordinary={n for n in defined if not n.startswith('.hia_slots_v1_effect0.')}
  assert ordinary==({f'm0_f{f:02}' for f in range(24)}|{'check_all'} if i==0 else set()) and all(n.startswith('.hia_slots_v1_effect0.') for n in undefined)
  rel=[]
  if '.rela.text' in s:
   rs=payload(ob,s['.rela.text'])
   for at in range(0,len(rs),24):
    offset,info,addend=struct.unpack_from('<QQq',rs,at);n,si,*_=syms[info>>32];assert info&0xffffffff==4 and addend==-4 and si==0 and n in undefined and t[offset-1]==0xe8 and t[offset:offset+4]==bytes(4)
    rel.append((offset,n,addend))
  assert len(rel)==len(undefined)==(48 if i==0 else 0) and len(defined)==(50 if i==0 else 24)
  result.append({'index':i,'text':t,'defined':defined,'undefined':undefined,'rel':rel,'object_sha256':sha(ob)})
 return result
def audit(d,row):
 exe=(d/'linked.elf').read_bytes();assert len(exe)==row['executable_bytes'] and sha(exe)==row['executable_sha256'] and struct.unpack_from('<HH',exe,16)==(2,62)
 assert sha((d/'workspace.json').read_bytes())==row['workspace_sha256'] and sha((d/'linked-core.json').read_bytes())==row['linked_core_sha256'] and sha((d/'build.json').read_bytes())==row['build_receipt_sha256']
 off=struct.unpack_from('<Q',exe,32)[0];size,num=struct.unpack_from('<HH',exe,54);ph=[struct.unpack_from('<IIQQQQQQ',exe,off+i*size) for i in range(num)]
 assert num==3 and size==56 and ph[0][0:3]==(1,5,0) and ph[0][3]==0x400000
 rx=exe[:ph[0][5]];rows=objects(d,row['modules']);placements={}
 for r in rows:
  text=r['text'];needle=text[:r['rel'][0][0]] if r['rel'] else text;at=rx.find(needle);assert at>=0 and rx.count(needle)==1
  placements[r['index']]=at
 assert placements[0]==256 and placements[2]+len(rows[2]['text'])==len(rx)
 pads=[]
 for i in range(2):
  end=placements[i]+len(rows[i]['text']);nxt=placements[i+1];assert nxt==((end+15)&-16) and rx[end:nxt]==bytes(nxt-end);pads.append(nxt-end)
 definitions={}
 for r in rows:
  for n,(v,z) in r['defined'].items():
   assert n not in definitions and v+z<=len(r['text']);definitions[n]=(r['index'],placements[r['index']]+v,z)
 unresolved=set().union(*(r['undefined'] for r in rows));assert len(unresolved)==48 and unresolved<=set(definitions)
 binds=[];complete=[]
 for r in rows:
  expected=bytearray(r['text']);base=placements[r['index']]
  for at,n,a in r['rel']:
   idx,sym,size=definitions[n];assert idx in (1,2);disp=sym+a-(base+at)
   expected[at:at+4]=struct.pack('<i',disp);binds.append({'symbol':n,'source_module':r['index'],'source_text_offset':at,'target_module':idx,'target_text_offset':sym-placements[idx],'relocated_disp32':disp})
  got=rx[base:base+len(expected)];assert got==expected
  complete.append({'module':r['index'],'text_bytes':len(expected),'linked_text_offset':base,'linked_text_sha256':sha(got),'defined_symbols':len(r['defined']),'undefined_symbols':len(r['undefined'])})
 assert sum(x['target_module']==1 for x in binds)==24 and sum(x['target_module']==2 for x in binds)==24
 return {'exact_native_elf_sha256':sha(exe),'rx_bytes':len(rx),'complete_module_text_placements':complete,'actual_typed_external_relocations':binds,'exact_zero_alignment_padding_bytes':pads,'all_relocated_text_bytes_independently_replayed':True,'original_no_additional_authority':True}
def main():
 p=Path(sys.argv[1]);d=p/'candidate';raw=(d/'report.json').read_bytes();assert sha(raw)==sys.argv[2];x=json.loads(raw)
 for role,v in x['roles'].items():
  r=d/role;m=json.loads((r/'manifest.json').read_bytes());assert sha((r/'manifest.json').read_bytes())==v['manifest_sha256'] and sha((r/m['image_path']).read_bytes())==v['image_sha256'] and sha((r/'build.json').read_bytes())==v['build_receipt_sha256']
 actual=audit(d/'positive',x['actual_positive']);control=audit(d/'wrong_expected_control',x['actual_wrong_expected_control'])
 assert actual['actual_typed_external_relocations']==control['actual_typed_external_relocations']
 o=json.loads((p/'owner.json').read_bytes());assert o['status']=='OWNED_PROCESS_COMPLETED' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild'] and not o['timed_out']
 x.update({'report_sha256':sha(raw),'independent_native_role_and_packet_object_executable_readback':True,'independent_positive_relocation_audit':actual,'independent_wrong_expected_relocation_audit':control,'owner':{'sha256':sha((p/'owner.json').read_bytes()),'status':o['status'],'returncode':o['returncode'],'cleanup_complete':o['cleanup']['complete'],'observed_echild':o['cleanup']['observed_echild'],'cleanup_elapsed_ns':o['cleanup']['elapsed_ns'],'qualification_wall_limit_seconds':180,'cleanup_wall_limit_seconds':3}})
 print(json.dumps(x,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
