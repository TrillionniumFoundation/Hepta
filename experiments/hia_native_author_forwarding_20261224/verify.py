"""Actual native author liveness -> forwarding -> fold, independent original comparisons."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
from copy import deepcopy
R,D,LM,FM=map(lambda x:Path(x).resolve(),sys.argv[1:5]);sys.path.insert(0,str(R))
from tools.generate_hia_selfhost import document,compact_authoring_cfg,fold_authoring_constants
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native
from relay import frame,apply,prune_liveness
from fixtures import controls
sha=lambda b:hashlib.sha256(b).hexdigest();build=json.loads((D/'built/BUILD.json').read_bytes());contract=validate_contract(R)
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==build['current_support_sha256']
image=(D/'built/first.image.bin').read_bytes();assert sha(image)==build['actual_image_sha256'] and image==(D/'built/repeat.image.bin').read_bytes() and sha((D/'forward.hepta').read_bytes())==build['source_sha256']
owner=NativeHiaJsonImage(image,build['actual_image_sha256']);owner._bind_manifest_source(build['source_sha256']);guard=bytes(range(32));refusals=[];rows=[]
def call(packet,cap,work,want):
 initial=(packet,b'\xa5'*cap,b'\x6b'*work);buffers=[ctypes.create_string_buffer(guard+x+guard) for x in initial];addresses=[ctypes.addressof(b)+32 for b in buffers]
 assert ctypes.string_at(owner._image_address,len(image))==image
 status=int(owner._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],work));assert status==want
 assert ctypes.string_at(owner._image_address,len(image))==image
 observed=[bytes(b.raw[:-1]) for b in buffers];assert all(x[:32]==guard and x[-32:]==guard for x in observed)
 source,output,workspace=(x[32:-32] for x in observed);assert source==packet
 if want==0xfffffffd:assert output==initial[1] and workspace==initial[2]
 return output,workspace

def forward(doc,label):
 pre,live=prune_liveness(doc,LM,sha(LM.read_bytes()));result=deepcopy(pre)
 for i,f in enumerate(pre['functions']):
  packet,names,br,er=frame(f);n,e,entry=struct.unpack_from('<3Q',packet,8);size=32+8*n+152*e
  out,w=call(packet,size+17,128+24,size);assert out[size:]==b'\xa5'*17 and w[128:]==b'\x6b'*24
  v,removed=apply(f,names,br,er,out[:size]);result['functions'][i]=v
  rows.append({'label':label,'function':f['name'],'native_liveness_receipt':live[i],'frame_sha256':sha(packet),'actual_output_hex':out[:size].hex(),'actual_output_sha256':sha(out[:size]),'actual_workspace_sha256':sha(w),'native_return':size,'blocks_before':n,'edges_before':e,'removed':removed,'blocks_after':len(v['blocks'])})
 verify_program(result);assert result==compact_authoring_cfg(doc)
 return result,pre
raw,names=document(compact=False);assert len(raw['functions'])==126
native,pre=forward(raw,'author');host=compact_authoring_cfg(raw);assert native==host
folded,fold_receipt=fold_authoring_constants_native(native,manifest=FM,manifest_sha256=sha(FM.read_bytes()));assert folded==fold_authoring_constants(host)
actual=render_assembly(folded).encode();assert actual==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
synth=controls();verify_program(synth)
# Initial fixture with an incoming entry edge is invalid original Core. Preserve its rejection; native is not invoked for it.
invalid_entry=deepcopy(synth);f=next(f for f in invalid_entry['functions'] if f['name']=='entry_preserved');f['blocks'][0]['term']['target']='start'
from hepta.hia_program import HIAProgramRejected
try:verify_program(invalid_entry)
except HIAProgramRejected as err:
 assert 'entry cannot have incoming CFG edges' in str(err);entry_refusal=str(err)
else:raise AssertionError('invalid original entry admitted')
after,pre_synth=forward(synth,'controls')
assert len(after['functions'])==10
# Structural expectations beyond original same-algorithm equality.
by={f['name']:f for f in after['functions']};assert len(by['parallel_branch']['blocks'])==2 and len(by['cycle']['blocks'])==3 and len(by['self_loop']['blocks'])==2 and len(by['entry_preserved']['blocks'])==2 and len(by['nonfirst_entry']['blocks'])==2 and len(by['resource']['blocks'])==2 and len(by['checked_effect_retained']['blocks'])==3 and len(by['max_chain']['blocks'])==2 and len(by['max_branch_edges']['blocks'])==256 and len(by['max_params']['blocks'])==2
# Raw controls against a valid liveness-pruned parallel branch frame. Full output/workspace and guards must remain unchanged.
packet,names0,br,er=frame(pre_synth['functions'][0]);n,e,entry=struct.unpack_from('<3Q',packet,8);size=32+8*n+152*e;eb=64+48*n;bb=64

def bad(label,raw,cap=size+17,work=152):
 o,w=call(raw,cap,work,0xfffffffd);refusals.append({'name':label,'packet_hex':raw.hex(),'output_bytes':cap,'workspace_bytes':work,'actual_status':0xfffffffd,'output_sha256':sha(o),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
def mutate(label,at,value):
 x=bytearray(packet);struct.pack_into('<Q',x,at,value);bad(label,bytes(x))
for label,at,value in [('magic',0,0),('zero_blocks',8,0),('blocks257',8,257),('edges513',16,513),('entry_outside',24,n),('reserved',32,1),('params17',bb,17),('slots2049',bb+8,2049),('slots_less_params',bb+8,0),('ops8193',bb+16,8193),('invalid_kind',bb+24,3),('noncanonical_first',bb+32,1),('wrong_edge_count',bb+40,1),('op_free_extra_slot',bb+8,16),('edge_source',eb,1),('edge_target',eb+8,n),('edge_argc17',eb+16,17),('edge_argc_wrong',eb+16,0),('edge_zero_arg',eb+24,0),('edge_arg_slot_outside',eb+24,2049),('edge_nonzero_padding',eb+24+8*15,1),('late_block_invalid_kind',bb+48*(n-1)+24,3),('late_edge_source',eb+152*(e-1),n)]:mutate(label,at,value)
bad('truncated',packet[:-1]);bad('trailing',packet+b'\0');bad('short_output',packet,size-1,152);bad('short_workspace',packet,size+17,127);bad('large_output',packet,80001,152);bad('large_workspace',packet,size+17,257)
owner._mapping.close();assert validate_contract(R)==contract
report={'build':build,'actual_function_calls':len(rows),'author_functions':126,'synthetic_functions':10,'actual_native_liveness_receipts':len(rows),'author_blocks_before':sum(x['blocks_before'] for x in rows if x['label']=='author'),'author_blocks_after':sum(x['blocks_after'] for x in rows if x['label']=='author'),'author_removed':sum(x['removed'] for x in rows if x['label']=='author'),'synthetic_removed':sum(x['removed'] for x in rows if x['label']=='controls'),'complete_compact_graph_equal':True,'native_fold_blocks':fold_receipt['actual_native_blocks'],'native_fold_receipt':fold_receipt,'final_author_bytes':len(actual),'final_author_sha256':sha(actual),'maximum_blocks':max(x['blocks_before'] for x in rows),'maximum_edges':max(x['edges_before'] for x in rows),'actual_rows':rows,'actual_raw_refusals':refusals,'initial_invalid_original_entry_refusal':entry_refusal,'matching_current_cold':False,'default_changed':False,'target_execution':False,'production':False}
(D/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('build','actual_rows','actual_raw_refusals','native_fold_receipt')},sort_keys=True))
