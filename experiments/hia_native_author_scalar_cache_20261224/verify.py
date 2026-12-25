"""Actual native cache decisions versus original Builder and complete author chain."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
from unittest.mock import patch
R,D,TM,LM,FM,CM=map(lambda x:Path(x).resolve(),sys.argv[1:7]);sys.path.insert(0,str(R))
from tools import generate_hia_selfhost as gen
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_totality_native import plan_author_scalar_totality
from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native
from hepta.hia_opcodes import OPCODES
from schema import Relay,slot,OP_NAMES,ROW,MAGIC
from fixtures import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest();assert tuple(OPCODES)==OP_NAMES;build=json.loads((D/'built/BUILD.json').read_bytes());contract=validate_contract(R);assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==build['current_support_sha256']
image=(D/'built/first.image.bin').read_bytes();assert image==(D/'built/repeat.image.bin').read_bytes() and sha(image)==build['actual_image_sha256'] and sha((D/'cache.hepta').read_bytes())==build['source_sha256']
owner=NativeHiaJsonImage(image,build['actual_image_sha256']);owner._bind_manifest_source(build['source_sha256']);guard=bytes(range(32));refused=[];reference={};native={}
def call(packet,cap=49,work=40,want=32):
 initial=(packet,b'\xa5'*cap,b'\x6b'*work);buffers=[ctypes.create_string_buffer(guard+x+guard) for x in initial];addr=[ctypes.addressof(b)+32 for b in buffers]
 assert ctypes.string_at(owner._image_address,len(image))==image
 status=int(owner._entry(addr[0],len(packet),addr[1],cap,addr[2],work));assert status==want,(status,want)
 assert ctypes.string_at(owner._image_address,len(image))==image
 a=[bytes(b.raw[:-1]) for b in buffers];assert all(x[:32]==guard and x[-32:]==guard for x in a);source,o,w=(x[32:-32] for x in a);assert source==packet and w==initial[2]
 if want==0xfffffffd:assert o==initial[1]
 else:assert o[32:]==initial[1][32:]
 return o,w

def make_event(b,relay,op,args,t,attrs,v=None,c=False):
 row=relay.event(b.block['id'],op,args,t,attrs,v,c);nextid=b.serial+1;packet=relay.packet(row,nextid);return row,nextid,packet
orig_op=gen.Builder.op;orig_c=gen.Builder.c

def ref_prepare(b,op,args,t,attrs,v=None,c=False):
 if not hasattr(b,'_ref_relay'):b._ref_relay=Relay()
 return make_event(b,b._ref_relay,op,args,t,attrs,v,c)
def ref_finish(b,row,nextid,packet,result):
 result_id=slot(result[0]) if result is not None else 0;reused=int(result_id>0 and b.serial+1==nextid);b._ref_relay.record(row,result_id)
 reference.setdefault(b.node.name,[]).append((row,nextid,sha(packet),reused,result_id))
def ref_op(b,op,args,t=None,**attrs):
 if getattr(b,'_inside_ref_c',False):return orig_op(b,op,args,t,**attrs)
 row,nextid,packet=ref_prepare(b,op,args,t,attrs);result=orig_op(b,op,args,t,**attrs);ref_finish(b,row,nextid,packet,result);return result
def ref_c(b,v,t='u64'):
 row,nextid,packet=ref_prepare(b,'const',[],t,{},v,True);b._inside_ref_c=True
 try:result=orig_c(b,v,t)
 finally:b._inside_ref_c=False
 ref_finish(b,row,nextid,packet,result);return result
with patch.object(gen.Builder,'op',ref_op),patch.object(gen.Builder,'c',ref_c):
 original_raw,original_names=gen.document(compact=False)
 ref_builder=gen.Builder(builder_node(),{},{});controls(ref_builder)
module=ast.parse(gen.source_program());native_total,total_flags,total_binding,total_receipt=plan_author_scalar_totality(module,manifest=TM,manifest_sha256=sha(TM.read_bytes()));queries=[]
class SelectedBuilder(gen.Builder):
 def __init__(self,*a,**kw):
  super().__init__(*a,**kw);self._native_relay=Relay()
 def total_scalar_expression(self,e):
  assert self.total_calls==native_total and id(e) in total_binding
  i=total_binding[id(e)];v=total_flags[i-1]==1;queries.append({'node':i,'expression_total':v});return v
 def decide(self,op,args,t,attrs,v=None,c=False):
  row,nextid,packet=make_event(self,self._native_relay,op,args,t,attrs,v,c);out,w=call(packet);magic,action,result,count=struct.unpack_from('<4Q',out)
  assert magic==MAGIC and action in (0,1) and count==len(self._native_relay.history)+1
  if action:
   assert t is not None and 0<result<nextid;value=('v'+str(result-1),t)
  else:
   assert result==(nextid if t is not None else 0)
   value=self.value(t) if t is not None else None
   if value is not None:assert slot(value[0])==result
   actual_attrs={'value':v} if c else attrs
   self.block['ops'].append({'op':op,'args':[a[0] for a in args],'out':[self.param(value)] if value is not None else [],'attrs':actual_attrs})
  self._native_relay.record(row,result)
  record={'row_hex':row.hex(),'next_id':nextid,'frame_sha256':sha(packet),'actual_output_hex':out[:32].hex(),'actual_output_sha256':sha(out[:32]),'actual_workspace_sha256':sha(w),'reuse':action,'result_id':result}
  events=native.setdefault(self.node.name,[]);ref=reference[self.node.name][len(events)];assert ref==(row,nextid,sha(packet),action,result),(self.node.name,len(events),ref[3:],action,result)
  events.append(record);return value
 def op(self,op,args,t=None,**attrs):return self.decide(op,args,t,attrs)
 def c(self,v,t='u64'):return self.decide('const',[],t,{},v,True)
nodes=module.body;names=gen._source_function_names(nodes);sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};functions=[]
with patch.object(gen,'total_scalar_functions',side_effect=AssertionError('hosted fixed point forbidden')),patch.object(gen.Builder,'total_scalar_expression',side_effect=AssertionError('hosted predicate forbidden')),patch.object(gen.Builder,'op',side_effect=AssertionError('hosted memo op forbidden')),patch.object(gen.Builder,'c',side_effect=AssertionError('hosted memo constant forbidden')):
 for n in nodes:
  b=SelectedBuilder(n,names,sigs,native_total);b.statements(n.body);functions.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 synth=SelectedBuilder(builder_node(),{},{});controls(synth)
assert set(native)==set(reference) and all(len(native[k])==len(reference[k]) for k in native)
raw={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':functions};verify_program(raw);assert raw==original_raw and names==original_names
compact,lr,fr=compact_authoring_cfg_native_forwarding(raw,liveness_manifest=LM,liveness_manifest_sha256=sha(LM.read_bytes()),forward_manifest=FM,forward_manifest_sha256=sha(FM.read_bytes()));assert compact==gen.compact_authoring_cfg(original_raw)
folded,cr=fold_authoring_constants_native(compact,manifest=CM,manifest_sha256=sha(CM.read_bytes()));assert folded==gen.fold_authoring_constants(gen.compact_authoring_cfg(original_raw));final=render_assembly(folded).encode();assert final==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
# Actual raw malformed controls on two-row typed history + current neutral request.
relay=Relay();r0=relay.event('b0','int.add.wrap',[('v0','u64'),('v1','u64')],'u64',{});relay.record(r0,3);r1=relay.event('b0','int.add.wrap',[('v0','u64'),('v1','u64')],'u64',{});packet=relay.packet(r1,4);at=64+ROW

def bad(label,raw,cap=49,work=40):
 out,w=call(raw,cap,work,0xfffffffd);refused.append({'name':label,'packet_hex':raw.hex(),'output_bytes':cap,'workspace_bytes':work,'actual_status':0xfffffffd,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
def mutate(label,at,value,source=packet):
 q=bytearray(source);struct.pack_into('<Q',q,at,value);bad(label,bytes(q))
for label,at0,value in [('magic',0,0),('count0',8,0),('count2049',8,2049),('next0',16,0),('next2049',16,2049),('reserved',24,1),('kind2',at,2),('block257',at+8,257),('opcode55',at+16,55),('type17',at+24,17),('argc17',at+32,17),('attrs5',at+40,5),('op_const_kind',at+48,1),('current_result',at+72,3),('history_result_zero',64+72,0),('history_result_future',64+72,4),('arg_zero_id',at+80,1),('arg_future_id',at+80,(4<<8)|1),('arg_type0',at+80,1<<8),('nonzero_arg_padding',at+80+8*15,1),('nonzero_attr_padding',at+208,1),('late_history_block',64+8,0)]:mutate(label,at0,value)
relay=Relay();rq=relay.event('b0','int.add.wrap',[('v0','u64'),('v1','u64')],'u64',{'mode':'wrap','value':1});pa=relay.packet(rq,3);base=64
for label,at0,value in [('attr_bad_kind',base+216,5),('attr_duplicate_key',base+240,1),('attr_string_sign',base+224,1),('attr_bad_key',base+208,0)]:mutate(label,at0,value,pa)
rc=relay.event('b0','const',[],'u64',{},True,True);pc=relay.packet(rc,3)
for label,at0,value in [('constant_bool2',base+64,2),('constant_resource_type',base+24,6),('constant_wrong_opcode',base+16,3),('constant_negative_bool',base+56,1)]:mutate(label,at0,value,pc)
bad('truncated',packet[:-1]);bad('trailing',packet+b'\0');bad('short_output',packet,31,40);bad('short_workspace',packet,49,15);bad('large_output',packet,65,40);bad('large_workspace',packet,49,65)
owner._mapping.close();assert validate_contract(R)==contract
counts={k:len(v) for k,v in native.items()};report={'build':build,'author_functions':126,'author_events':sum(v for k,v in counts.items() if k!='synthetic'),'synthetic_events':counts['synthetic'],'author_reuses':sum(x['reuse'] for k,v in native.items() if k!='synthetic' for x in v),'synthetic_reuses':sum(x['reuse'] for x in native['synthetic']),'actual_event_rows':native,'actual_raw_refusals':refused,'native_totality_receipt':total_receipt,'native_totality_queries':queries,'raw_author_core_exact':True,'native_liveness_receipts':len(lr),'native_forwarding_receipt':fr,'native_fold_receipt':cr,'final_author_bytes':len(final),'final_author_sha256':sha(final),'matching_current_cold':False,'default_changed':False,'target_execution':False,'production':False}
(D/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('build','actual_event_rows','actual_raw_refusals','native_totality_receipt','native_totality_queries','native_forwarding_receipt','native_fold_receipt')},sort_keys=True))
