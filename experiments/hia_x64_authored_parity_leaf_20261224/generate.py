"""Explicit finite pure HIA native scalar instruction record producer. No old profile change.
The host chooses typed instruction records and packages actual HIA-returned bytes; no host target encoder.
"""
from pathlib import Path
import ctypes,hashlib,json,struct,subprocess,sys
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
H=Path(__file__).resolve().parent
sha=lambda b: hashlib.sha256(b).hexdigest()
wire=lambda z:json.dumps(z,sort_keys=True,separators=(',',':')).encode()
REGS=(0,1,2,6,7)
CORE_SHA='08078f07f8cf81d784b53b6c83d736bfe873adccad9ff61db5a08cf02c8c7490'
SOURCE_SHA='dcaade5ef53534ec36931e50a298f725391cbab69666363c596e535bb3c943ed'

def need(x,m):
 if not x:raise ValueError(m)

def shape(c):
 # Exact fixed function/operation/dataflow pattern, parameterized only by two admitted constants.
 reference=assemble_program((H/'parity_select.hepta').read_bytes());need(reference.sha256==CORE_SHA,'exact reference Core')
 d=c.as_dict();e=reference.as_dict();need(c.structured_bytes is None,'primitive Core only')
 b=d['functions'][0]['blocks'][0];mask=b['ops'][0]['attrs']['value'];factor=b['ops'][6]['attrs']['value']
 need(type(mask) is int and 1<=mask<=255 and type(factor) is int and 0<=factor<=2147483647,'finite immediate domain')
 e['functions'][0]['blocks'][0]['ops'][0]['attrs']['value']=mask;e['functions'][0]['blocks'][0]['ops'][6]['attrs']['value']=factor
 need(d==e,'exact typed source/dataflow shape only')
 return mask,factor

def records(c):
 mask,factor=shape(c)
 return [(1,1,2,0,mask),(1,2,0,7,0),(1,3,0,6,0),(1,3,6,7,0),(1,5,0,0,factor),(1,4,0,6,0),(1,6,0,0,0)]

def expected_record(tag,k,d,s,i):
 # Independent byte expectation used only for actual component differential; never supplies target bytes.
 if tag!=1 or d not in REGS or s not in REGS:return b''
 if k==1:return bytes([0xf6,0xc2,i]) if d==2 and s==0 and 1<=i<=255 else b''
 if k==5:
  if not 0<=i<=2147483647:return b''
  width=1 if i<=127 else 4
  return bytes([0x48,0x6b if width==1 else 0x69,0xc0+8*d+s])+i.to_bytes(width,'little')
 if i:return b''
 if k in (2,4):return bytes([0x48,0x89 if k==2 else 0x01,0xc0+8*s+d])
 if k==3:return bytes([0x48,0x0f,0x45,0xc0+8*d+s])
 if k==6:return b'\xc3' if d==s==0 else b''
 return b''

def decode_word(w):
 if w==0:return b''
 n=w>>56;need(1<=n<=7 and (w&((1<<56)-1)) < 1<<(8*n),'native length/padding');return w.to_bytes(8,'little')[:n]

def main():
 out=Path(sys.argv[1]).resolve();out.mkdir();encoder_raw=(H/'encode.hepta').read_bytes();encoder=assemble_program(encoder_raw)
 need(encoder.sha256=='e124161277cbe29e1050662755aa931057ef84fccf0d2efb8eafd39e9bb9cedd','exact native encoder Core')
 oo=out/'encoder.o';ss=out/'encoder.so';a=build_program_machine(encoder,oo,kind='object');b=build_program_machine(encoder,ss,kind='shared',linker='/usr/bin/ld')
 need(a['object_sha256']==b['object_sha256']==sha(oo.read_bytes()) and b['artifact_sha256']==sha(ss.read_bytes()),'actual HIA Direct native encoder artifact')
 lib=ctypes.CDLL(str(ss));native=lib.encode;native.argtypes=[ctypes.c_uint64]*5;native.restype=ctypes.c_uint64
 # All 5 admitted low registers, all opcode class pairings and immediate boundaries, exact invalid inputs.
 cases=[]
 for k in range(1,7):
  for d in REGS:
   for s in REGS:
    ims=(0,1,127,128,255,256,2147483647,2147483648,(1<<64)-1) if k in (1,5) else (0,1,(1<<64)-1)
    cases.extend((1,k,d,s,i) for i in ims)
 cases.extend((tag,k,d,s,i) for tag in (0,2,(1<<64)-1) for k,d,s,i in ((1,2,0,1),(2,0,7,0),(5,0,0,1000),(6,0,0,0)))
 cases.extend((1,k,d,s,i) for k,d,s,i in ((0,0,0,0),(7,0,0,0),(2,3,7,0),(2,0,4,0),(3,8,0,0),(5,0,15,1000),(6,0,1,0),(1,2,1,1)))
 obs=[]
 for p in cases:
  z=native(*p);act=decode_word(z);want=expected_record(*p);need(act==want,('native instruction mismatch',p,act.hex(),want.hex()));obs.append({'packet':p,'native_word':z,'native_bytes':act.hex(),'refused':not bool(act)})
 # Actual output bytes from native HIA encode() only; no expected_record() used for target assembly.
 original=(H/'parity_select.hepta').read_bytes();need(sha(original)==SOURCE_SHA,'exact source bytes')
 inputs={'parity':original,'mask128-factor127':original.replace(b'"value":1}',b'"value":128}').replace(b'"value":1000}',b'"value":127}'),'mask255-factor2147483647':original.replace(b'"value":1}',b'"value":255}').replace(b'"value":1000}',b'"value":2147483647}')}
 rows={}
 for label,raw in inputs.items():
  core=assemble_program(raw);p=records(core);packet=struct.pack('<Q',len(p))+b''.join(struct.pack('<5Q',*v) for v in p)
  words=[native(*r) for r in p];text=b''.join(decode_word(w) for w in words);need(all(words) and 1<=len(text)<=64,'all actual instruction records encoded');obj=write_elf_object(text,[{'name':'edge_swap','offset':0,'size':len(text),'global':True}],[],text_alignment=16)
  bound,binding=bind_x64_leaf_module_object(obj,('edge_swap',));need(bound==text,'actual component bytes exactly bound in existing independent ELF binder')
  (out/(label+'.hepta')).write_bytes(raw);(out/(label+'.core.json')).write_bytes(core.canonical_bytes);(out/(label+'.packet')).write_bytes(packet);(out/(label+'.text')).write_bytes(text);(out/(label+'.o')).write_bytes(obj)
  rows[label]={'source_sha256':sha(raw),'core_sha256':core.sha256,'packet_sha256':sha(packet),'records':p,'native_words':words,'text_sha256':sha(text),'text_bytes':len(text),'actual_native_text':text.hex(),'object_sha256':sha(obj),'object_length':len(obj),'binding':binding}
 refused=[]
 for label,raw in [('wrong_dataflow',original.replace(b'select(swapped,b,a)',b'select(swapped,a,b)')),('factor_outside',original.replace(b'"value":1000}',b'"value":2147483648}')),('mask_outside',original.replace(b'"value":1}',b'"value":256}')),('wrong_predicate',original.replace(b'compare.ne',b'compare.eq'))]:
  try:records(assemble_program(raw))
  except ValueError as e:refused.append({'case':label,'reason':str(e),'no_output':True})
  else:raise AssertionError('unexpected source shape acceptance')
 (out/'native-record-observations.json').write_bytes(wire(obs));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_HIA_AUTHORED_PURE_X64_PACKET_ENCODER','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','encoder_source_sha256':sha(encoder_raw),'encoder_core_sha256':encoder.sha256,'encoder_object_sha256':sha(oo.read_bytes()),'encoder_linked_sha256':sha(ss.read_bytes()),'encoder_machine_text_sha256':a['machine_text_sha256'],'encoder_source_functions':len(encoder.as_dict()['functions']),'native_record_calls':len(obs)+sum(len(r['records']) for r in rows.values()),'native_record_controls':len(obs),'native_refusals':sum(z['refused'] for z in obs),'record_observations_sha256':sha((out/'native-record-observations.json').read_bytes()),'source_refusals':refused,'target_rows':rows,'native_HIA_instruction_bytes_only':True,'host_plan_only':True,'existing_ELF_container_only':True,'old_profile_changed':False,'native_B3':False,'production':False}))
 print(json.dumps({'summary':{k:v['actual_native_text'] for k,v in rows.items()},'controls':len(obs),'refused':sum(z['refused'] for z in obs),'source_refusals':len(refused)},sort_keys=True))
if __name__=='__main__':main()
