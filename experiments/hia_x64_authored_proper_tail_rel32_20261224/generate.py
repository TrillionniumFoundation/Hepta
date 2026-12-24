"""Actual pure HIA authored direct CALL and tail JMP rel32 layout, separate tag4."""
import ctypes,hashlib,json,struct,sys
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from bind import bind
H=Path(__file__).resolve().parent;REGS=(0,2,3,6,7);sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(x,m):
 if not x:raise ValueError(m)
def shape(c):
 a=c.as_dict();b=assemble_program((H/'internal.hepta').read_bytes()).as_dict();f=next(x for x in a['functions'] if x['name']=='helper');factor=f['blocks'][0]['ops'][0]['attrs']['value'];need(type(factor) is int and 0<=factor<=2147483647,'bounded factor');next(x for x in b['functions'] if x['name']=='helper')['blocks'][0]['ops'][0]['attrs']['value']=factor;need(a==b and c.structured_bytes is None,'exact two typed source bodies and call graph');return factor

def reference(tag,k,d,s,i,a):
 if tag!=4 or d not in REGS or s not in REGS:return b''
 if k in (7,8):
  if d or s or not 0<=i<=65530 or not 0<=a<=65535 or not(a<i or a>i+5 or (k==8 and a==i+5)):return b''
  return bytes([0xe8 if k==7 else 0xe9])+(a-(i+5)).to_bytes(4,'little',signed=True)
 if a:return b''
 if k==5:
  if not 0<=i<=2147483647:return b''
  width=1 if i<=127 else 4;return bytes([0x48,0x6b if width==1 else 0x69,0xc0+d*8+s])+i.to_bytes(width,'little')
 if i:return b''
 if k in (3,4):return bytes([0x48,0x89 if k==3 else 1,0xc0+s*8+d])
 if k in (1,2):return bytes([0x53 if k==1 else 0x5b]) if d==3 and s==0 else b''
 if k==6:return b'\xc3' if d==s==0 else b''
 return b''
def unpack(w):
 if not w:return b''
 n=w>>56;need(1<=n<=7 and (w&((1<<56)-1))<1<<(8*n),'exact native response extent/padding');return w.to_bytes(8,'little')[:n]
def native_plan(c,order,encode):
 factor=shape(c);recipe={'outer':[(4,1,3,0,0,0),(4,3,3,2,0,0),'call_helper',(4,3,7,0,0,0),(4,3,6,3,0,0),(4,2,3,0,0,0),'tail_helper'],'helper':[(4,5,0,7,factor,0),(4,4,0,6,0,0),(4,6,0,0,0,0)]}
 # Layout uses native returned ordinary instruction lengths. CALL is explicitly a 5-byte record protocol; no host byte encoding.
 layout={};words={};at=0;calls=0
 for name in order:
  start=at;words[name]=[]
  for r in recipe[name]:
   if r in ('call_helper','tail_helper'):words[name].append((at,r,None));at+=5
   else:
    w=encode(*r);v=unpack(w);need(bool(v),'ordinary native selected instruction');words[name].append((at,r,w));at+=len(v);calls+=1
  layout[name]={'offset':start,'size':at-start}
 text=bytearray();records=[];rel=[]
 for name in order:
  for pc,r,w in words[name]:
   need(pc==len(text),'ordinary actual record alignment')
   if r in ('call_helper','tail_helper'):
    kind='tail' if r=='tail_helper' else 'call';target=layout['helper']['offset'];r=(4,8 if kind=='tail' else 7,0,0,pc,target);w=encode(*r);calls+=1;v=unpack(w);need(len(v)==5,'actual HIA computed complete signed rel32');rel.append({'kind':kind,'pc':pc,'target_offset':target,'native_word':w,'native_bytes':v.hex()})
   else:v=unpack(w)
   text.extend(v);records.append({'function':name,'pc':pc,'packet':r,'native_word':w,'actual_native_bytes':v.hex()})
 need(calls==len(records) and len(rel)==2,'actual native plan records/rel32 calls');raw=bytes(text);syms=[{'name':name,**layout[name],'global':name=='outer'} for name in order];obj=write_elf_object(raw,syms,[],text_alignment=16);t,b=bind(obj);need(t==raw,'independent exact ELF binding');return records,rel,raw,obj,b

def main():
 out=Path(sys.argv[1]);out=out.resolve();out.mkdir();raw=(H/'tail_encoder.hepta').read_bytes();c=assemble_program(raw);need(c.sha256=='685f837bcdd1662192f45fa22b7772d95166377cceea30bb9bb57e8d80f27351','exact encoder Core');o=out/'encoder.o';so=out/'encoder.so';a=build_program_machine(c,o,kind='object');b=build_program_machine(c,so,kind='shared',linker='/usr/bin/ld');need(a['object_sha256']==b['object_sha256']==sha(o.read_bytes()) and b['artifact_sha256']==sha(so.read_bytes()),'actual pure HIA encoder Direct object');native=ctypes.CDLL(str(so)).encode_tail;native.argtypes=[ctypes.c_uint64]*6;native.restype=ctypes.c_uint64
 records=[(4,k,d,s,i,0) for k in (1,2,3,4,5,6) for d in REGS for s in REGS for i in ((0,1,127,128,1000,2147483647,2147483648,(1<<64)-1) if k==5 else (0,1,(1<<64)-1))];records += [(4,k,0,0,pc,target) for k in (7,8) for pc in (0,1,5,10,127,128,32768,65529,65530,65531,65535,1<<63,(1<<64)-1) for target in (0,1,5,6,10,127,128,32768,65529,65530,65535,65536,1<<63,(1<<64)-1)];records += [(4,k,d,s,10,20) for k in (7,8) for d in REGS for s in REGS if d or s];records += [(tag,k,d,s,i,a) for tag in (0,1,2,3,5,(1<<64)-1) for k,d,s,i,a in ((7,0,0,10,30),(8,0,0,10,15),(3,3,2,0,0),(6,0,0,0,0))];records += [(4,k,d,s,i,a) for k,d,s,i,a in ((9,0,0,0,0),(0,0,0,0,0),(3,4,0,0,0),(4,0,8,0,0),(5,0,0,100,1),(1,3,0,0,1),(6,0,0,0,1))]
 obs=[]
 for rec in records:
  w=native(*rec);z=unpack(w);need(z==reference(*rec),'actual native packet differential');obs.append({'packet':rec,'native_word':w,'actual_bytes':z.hex(),'refused':not bool(z)})
 original=(H/'internal.hepta').read_bytes();rows={};source_ref=[]
 for variant,source in [('factor17',original),('factor128',original.replace(b'"value":17}',b'"value":128}'))]:
  core=assemble_program(source);stock=out/(variant+'-stock.o');stockso=out/(variant+'-stock.so');a=build_program_machine(core,stock,kind='object');b=build_program_machine(core,stockso,kind='shared',linker='/usr/bin/ld');need(a['object_sha256']==b['object_sha256']==sha(stock.read_bytes()) and b['artifact_sha256']==sha(stockso.read_bytes()),'same exact source stock machine')
  for direction,order in [('forward',('outer','helper')),('backward',('helper','outer'))]:
   label=variant+'-'+direction;r,rel,text,obj,bindrow=native_plan(core,order,native);packet=struct.pack('<Q',len(r))+b''.join(struct.pack('<6Q',*z['packet']) for z in r)
   for ext,data in [('.hepta',source),('.core.json',core.canonical_bytes),('.packet',packet),('.text',text),('.o',obj)]:(out/(label+ext)).write_bytes(data)
   rows[label]={'source_sha256':sha(source),'core_sha256':core.sha256,'packet_sha256':sha(packet),'native_records':r,'native_call_displacement_records':rel,'native_text':text.hex(),'text_sha256':sha(text),'text_bytes':len(text),'object_sha256':sha(obj),'binding':bindrow,'stock_object_sha256':a['object_sha256'],'stock_linked_sha256':b['artifact_sha256'],'stock_text_bytes':a['machine_text_bytes']}
 for name,raw in [('wrong_call_order',original.replace(b'call(first,n)',b'call(n,first)')),('wrong_helper_factor',original.replace(b'"value":17}',b'"value":2147483648}')),('changed_helper_op',original.replace(b'int.add.wrap',b'int.sub.wrap')),('changed_export',original.replace(b'exports(outer)',b'exports(helper,outer)'))]:
  try:shape(assemble_program(raw))
  except ValueError as e:source_ref.append({'case':name,'reason':str(e),'no_output':True})
  else:raise AssertionError('unexpected source shape')
 (out/'record-controls.json').write_bytes(wire(obs));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_HIA_AUTHORED_X64_CALL_AND_TAIL_REL32_PACKETS','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','encoder_source_sha256':sha((H/'tail_encoder.hepta').read_bytes()),'encoder_core_sha256':c.sha256,'encoder_object_sha256':sha(o.read_bytes()),'encoder_linked_sha256':sha(so.read_bytes()),'native_record_controls':len(obs),'native_record_refusals':sum(x['refused'] for x in obs),'native_record_calls':len(obs)+sum(len(z['native_records']) for z in rows.values()),'native_actual_target_rel32_transfers':sum(len(z['native_call_displacement_records']) for z in rows.values()),'record_controls_sha256':sha((out/'record-controls.json').read_bytes()),'source_refusals':source_ref,'target_rows':rows,'old_profiles_changed':False,'native_B3':False,'production':False}));print('native controls',len(obs),'refusals',sum(x['refused'] for x in obs),'objects',[(k,v['native_text'],v['native_call_displacement_records']) for k,v in rows.items()])
if __name__=='__main__':main()
