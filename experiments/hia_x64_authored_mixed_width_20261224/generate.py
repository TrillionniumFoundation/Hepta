"""Separate version2 pure HIA scalar packet generation; host plan records only."""
import ctypes,hashlib,json,struct,sys
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
H=Path(__file__).resolve().parent;REGS=(0,1,2,6,7);sha=lambda x:hashlib.sha256(x).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(x,m):
 if not x:raise ValueError(m)
def shape(c):
 original=assemble_program((H/'mixed.hepta').read_bytes());need(original.sha256=='5184caa7b8b0f2350e007d7a2fd4b8b5956d824dde1b79eec033228ce205ecc0','exact source template');a=c.as_dict();b=original.as_dict();k=a['functions'][0]['blocks'][0]['ops'][2]['op'];need(k in ('compare.lt','compare.ge'),'only unsigned complementary comparison');b['functions'][0]['blocks'][0]['ops'][2]['op']=k;need(a==b and c.structured_bytes is None,'exact mixed-width graph/ABI');return k
def selected(c):
 k=shape(c);return [(2,11,0,7,0),(2,7,1,6,0),(2,8,1,0,0),(2,9,0,6,0),(2,10 if k=='compare.lt' else 12,0,1,0),(2,4,0,2,0),(2,6,0,0,0)]
def reference(tag,k,d,s,i):
 if tag!=2 or i!=0 or d not in REGS or s not in REGS:return b''
 if k in (7,8,9):return bytes([{'7':0x89,'8':0x01,'9':0x39}[str(k)],0xc0+s*8+d])
 if k in (10,12):return bytes([0x0f,0x42 if k==10 else 0x43,0xc0+d*8+s])
 if k==11:return (b'\x40' if s in (6,7) else b'')+bytes([0x0f,0xb6,0xc0+d*8+s])
 if k==4:return bytes([0x48,0x01,0xc0+s*8+d])
 if k==6:return b'\xc3' if d==s==0 else b''
 return b''
def unpack(w):
 if w==0:return b''
 length=w>>56;need(1<=length<=7 and (w&((1<<56)-1))<1<<(8*length),'native response length/padding');return w.to_bytes(8,'little')[:length]
def main():
 out=Path(sys.argv[1]).resolve();out.mkdir();raw=(H/'mixed_encoder.hepta').read_bytes();core=assemble_program(raw);need(core.sha256=='a1cce75344aac31109a481bb9bd60ba17799560f9447d49b756504cc24dfb426','exact encoder Core')
 o=out/'encoder.o';so=out/'encoder.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');need(a['object_sha256']==b['object_sha256']==sha(o.read_bytes()) and b['artifact_sha256']==sha(so.read_bytes()),'actual HIA direct encoder bytes');native=ctypes.CDLL(str(so)).encode_mixed;native.argtypes=[ctypes.c_uint64]*5;native.restype=ctypes.c_uint64
 packets=[(2,k,d,s,i) for k in (4,6,7,8,9,10,11,12) for d in REGS for s in REGS for i in (0,1,(1<<64)-1)];packets += [(tag,k,d,s,i) for tag in (0,1,3,(1<<64)-1) for k,d,s,i in ((7,0,6,0),(11,0,7,0),(10,0,1,0),(6,0,0,0))];packets +=[(2,k,d,s,0) for k,d,s in ((0,0,0),(1,0,0),(13,0,0),(7,3,0),(8,0,4),(9,5,0),(10,0,8),(11,0,15),(12,9,1),(6,0,1))]
 obs=[]
 for packet in packets:
  w=native(*packet);z=unpack(w);need(z==reference(*packet),'native per-record differential');obs.append({'record':packet,'native_word':w,'actual_native_bytes':z.hex(),'refused':not bool(z)})
 original=(H/'mixed.hepta').read_bytes();rows={};refusals=[]
 for label,raw in [('lt',original),('ge',original.replace(b'compare.lt',b'compare.ge'))]:
  c=assemble_program(raw);records=selected(c);p=struct.pack('<Q',len(records))+b''.join(struct.pack('<5Q',*r) for r in records);ws=[native(*r) for r in records];need(all(ws),'native accepts all selected records');text=b''.join(unpack(w) for w in ws);obj=write_elf_object(text,[{'name':'mixed','offset':0,'size':len(text),'global':True}],[],text_alignment=16);t,bi=bind_x64_leaf_module_object(obj,('mixed',));need(t==text,'actual native text ELF exact');stock=out/(label+'-stock.o');stockso=out/(label+'-stock.so');a=build_program_machine(c,stock,kind='object');b=build_program_machine(c,stockso,kind='shared',linker='/usr/bin/ld');need(a['object_sha256']==b['object_sha256']==sha(stock.read_bytes()) and b['artifact_sha256']==sha(stockso.read_bytes()),'same Core current ordinary Direct stock')
  for ext,data in (('.hepta',raw),('.core.json',c.canonical_bytes),('.packet',p),('.text',text),('.o',obj)):(out/(label+ext)).write_bytes(data)
  rows[label]={'source_sha256':sha(raw),'core_sha256':c.sha256,'packet_sha256':sha(p),'native_record_words':ws,'records':records,'native_text':text.hex(),'text_sha256':sha(text),'text_bytes':len(text),'object_sha256':sha(obj),'binding':bi,'stock_object_sha256':a['object_sha256'],'stock_linked_sha256':b['artifact_sha256'],'stock_text_bytes':a['machine_text_bytes']}
 for label,raw in [('wrong_type',original.replace(b'x:u8',b'x:u32')),('changed_select',original.replace(b'select(choose,sum64,x64)',b'select(choose,x64,sum64)')),('wrong_compare',original.replace(b'compare.lt',b'compare.ne'))]:
  try:selected(assemble_program(raw))
  except ValueError as e:refusals.append({'case':label,'reason':str(e),'no_target_output':True})
  else:raise AssertionError('unexpected source shape')
 (out/'record-controls.json').write_bytes(wire(obs));(out/'generate.json').write_bytes(wire({'status':'ACTUAL_NATIVE_HIA_AUTHORED_MIXED_WIDTH_V2_RECORD_ENCODER','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','encoder_core_sha256':core.sha256,'encoder_source_sha256':sha((H/'mixed_encoder.hepta').read_bytes()),'encoder_object_sha256':sha(o.read_bytes()),'encoder_linked_sha256':sha(so.read_bytes()),'native_record_calls':len(obs)+14,'native_record_controls':len(obs),'native_record_refusals':sum(x['refused'] for x in obs),'record_controls_sha256':sha((out/'record-controls.json').read_bytes()),'source_refusals':refusals,'target_rows':rows,'old_profiles_changed':False,'native_B3':False,'production':False}));print({k:r['native_text'] for k,r in rows.items()},'records',len(obs),'refusals',sum(x['refused'] for x in obs))
if __name__=='__main__':main()
