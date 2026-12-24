"""Read-only independent expected typed-symbol inventory and every exact rel32/link byte."""
import hashlib,json,struct,sys,collections
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return p.read_bytes()
def h(p):return sha(read(p))
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,stridx=struct.unpack_from('<HHH',raw,58);assert size==64 and 0<stridx<num
 rs=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)];ss=rs[stridx];names=raw[ss[4]:ss[4]+ss[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in rs}
def payload(raw,s):return raw[s[4]:s[4]+s[5]]
def symbol(m,f,arity):return f'.hia_slots_v1_effect0.m{len(m):04x}{m}f{len(f):04x}{f}p{arity:02x}'+('04'*arity)+'r04'
def expectations(workspace):
 mods=workspace['modules'];lookup={m['core']['module']:{f['name']:len(f['params']) for f in m['core']['functions']} for m in mods};res=[]
 for i,m in enumerate(mods):
  n=m['core']['module'];defs={symbol(n,f,lookup[n][f]) for f in m['exports']};imports={z['alias']:symbol(z['module'],z['symbol'],lookup[z['module']][z['symbol']]) for z in m['imports']}
  calls=collections.Counter(imports[z['attrs']['function']] for f in m['core']['functions'] for b in f['blocks'] for z in b['ops'] if z['op']=='call' and z['attrs']['function'] in imports)
  res.append({'name':n,'typed_defined':defs,'undefined':set(imports.values()),'external_calls':calls,'ordinary_defined':{'check_all'} if i==0 else set()})
 return res
def objects(d,rows,expect):
 result=[]
 for row in rows:
  i=row['module_index'];base=d/('module-'+str(i));ob=read(base.with_suffix('.o'));assert sha(ob)==row['object_sha256'] and len(ob)==row['object_bytes']
  for ext,key in [('.hepta','source'),('.packet.bin','packet')]:
   b=read(base.with_suffix(ext));assert sha(b)==row[key+'_sha256'] and len(b)==row[key+'_bytes']
  s=sections(ob);text=payload(ob,s['.text']);align=s['.text'][8];assert align==16
  strings=payload(ob,s['.strtab']);symraw=payload(ob,s['.symtab']);syms=[]
  for at in range(0,len(symraw),24):
   na,info,other,si,value,size=struct.unpack_from('<IBBHQQ',symraw,at);n=strings[na:strings.index(b'\0',na)].decode();syms.append((n,si,value,size,info,other))
  defs={n:(value,size) for n,si,value,size,info,other in syms if n and si and info==18};und={n for n,si,value,size,info,other in syms if n and not si}
  e=expect[i];assert set(defs)==e['typed_defined']|e['ordinary_defined'] and und==e['undefined']
  rel=[]
  if '.rela.text' in s:
   rs=payload(ob,s['.rela.text'])
   for at in range(0,len(rs),24):
    offset,info,addend=struct.unpack_from('<QQq',rs,at);n,si,*_=syms[info>>32]
    assert info&0xffffffff==4 and addend==-4 and si==0 and n in und and text[offset-1]==0xe8 and text[offset:offset+4]==bytes(4)
    rel.append((offset,n,addend))
  assert collections.Counter(n for _,n,_ in rel)==e['external_calls']
  assert len({o for o,_,_ in rel})==len(rel)
  result.append({'index':i,'name':e['name'],'text':text,'defined':defs,'undefined':und,'rel':rel,'align':align})
 assert len(result)==5
 return result
def audit(d,row):
 exe=read(d/'linked.elf');assert sha(exe)==row['executable_sha256'] and len(exe)==row['executable_bytes'] and struct.unpack_from('<HH',exe,16)==(2,62)
 for n,k in [('workspace.json','workspace_sha256'),('linked-core.json','linked_core_sha256'),('build.json','build_receipt_sha256')]:assert h(d/n)==row[k]
 workspace=json.loads(read(d/'workspace.json'));expected=expectations(workspace);rows=objects(d,row['modules'],expected)
 off=struct.unpack_from('<Q',exe,32)[0];size,num=struct.unpack_from('<HH',exe,54);ph=[struct.unpack_from('<IIQQQQQQ',exe,off+i*size) for i in range(num)];assert num==3 and size==56 and ph[0][0:4]==(1,5,0,0x400000)
 rx=exe[:ph[0][5]];placements={}
 for r in rows:
  t=r['text'];holes=sorted(x[0] for x in r['rel']);intervals=[];start=0
  for a in holes:intervals.append((start,a));start=a+4
  intervals.append((start,len(t)));a,b=max(intervals,key=lambda z:z[1]-z[0]);needle=t[a:b];assert len(needle)>64 and rx.count(needle)==1;placements[r['index']]=rx.find(needle)-a
 assert placements[0]==256 and placements[4]+len(rows[4]['text'])==len(rx)
 padding=[]
 for i in range(4):
  end=placements[i]+len(rows[i]['text']);nxt=placements[i+1];align=rows[i+1]['align'];assert nxt==((end+align-1)&-align) and rx[end:nxt]==bytes(nxt-end);padding.append(nxt-end)
 defs={}
 for r in rows:
  i=r['index']
  for n,(v,z) in r['defined'].items():assert n not in defs and v+z<=len(r['text']);defs[n]=(i,placements[i]+v,z)
 bindings=[];complete=[];edges=collections.Counter()
 for r in rows:
  i=r['index'];base=placements[i];data=bytearray(r['text'])
  for at,n,a in r['rel']:
   j,s,z=defs[n];assert i!=j;delta=s+a-(base+at);data[at:at+4]=struct.pack('<i',delta);edges[(r['name'],rows[j]['name'])]+=1
   bindings.append({'symbol':n,'source_module':r['name'],'source_text_offset':at,'target_module':rows[j]['name'],'target_text_offset':s-placements[j],'rel32':delta})
  got=rx[base:base+len(data)];assert got==data
  complete.append({'module':r['name'],'module_index':i,'linked_text_offset':base,'text_bytes':len(got),'linked_text_sha256':sha(got),'defined_global_symbols':len(r['defined']),'undefined_typed_symbols':len(r['undefined'])})
 assert len(bindings)==200
 return {'linked_elf_sha256':sha(exe),'rx_bytes':len(rx),'complete_module_text_placements':complete,'exact_zero_alignment_padding_bytes':padding,'external_call_edges':[{ 'source':a,'target':b,'actual_call_sites':n} for (a,b),n in sorted(edges.items())],'actual_typed_relocations':bindings,'all_text_bytes_independently_replayed':True}
def main():
 p=Path(sys.argv[1]);d=p/'candidate';r=read(d/'report.json');assert sha(r)==sys.argv[2];x=json.loads(r);assert x['status']=='ACTUAL_ORIGINAL_TYPED_FIVE_MODULE_DIAMOND_NATIVE_PASS'
 for role,v in x['roles'].items():
  f=d/role;m=json.loads(read(f/'manifest.json'));assert h(f/'manifest.json')==v['manifest_sha256'] and h(f/m['image_path'])==v['image_sha256'] and h(f/'build.json')==v['build_receipt_sha256']
 pos=audit(d/'positive',x['positive']);neg=audit(d/'wrong_expected_control',x['wrong_expected_control'])
 assert pos['actual_typed_relocations']==neg['actual_typed_relocations']
 observed={(z['source'],z['target']):z['actual_call_sites'] for z in pos['external_call_edges']};expected={(r['name'],t):n for r in x['fixture']['module_infos'] for t,n in r['expected_external_call_sites_by_module'].items()};assert observed==expected
 q=json.loads(read(p/'owner.json'));assert q['status']=='OWNED_PROCESS_COMPLETED' and q['returncode']==0 and q['cleanup']['complete'] and q['cleanup']['observed_echild'] and not q['timed_out'];assert not (d/'wrong_typed_signature').exists()
 x.update({'report_sha256':sha(r),'independent_role_module_packet_object_executable_readback':True,'independent_positive_relocation_audit':pos,'independent_wrong_expected_relocation_audit':neg,'owner':{'sha256':h(p/'owner.json'),'status':q['status'],'returncode':q['returncode'],'cleanup_complete':q['cleanup']['complete'],'observed_echild':q['cleanup']['observed_echild'],'cleanup_elapsed_ns':q['cleanup']['elapsed_ns'],'qualification_wall_limit_seconds':180,'cleanup_wall_limit_seconds':3}})
 print(json.dumps(x,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
