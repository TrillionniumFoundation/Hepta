"""Actual native totality and expression flags, then complete native author chain."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
from unittest.mock import patch
R,D,LM,FM,CM=map(lambda x:Path(x).resolve(),sys.argv[1:6]);sys.path.insert(0,str(R))
from tools import generate_hia_selfhost as gen
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native
from schema import frame,MAGIC,KINDS,ROLES
from fixtures import modules
from reference import reference_flags
sha=lambda b:hashlib.sha256(b).hexdigest();build=json.loads((D/'built/BUILD.json').read_bytes());contract=validate_contract(R);assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==build['current_support_sha256']
image=(D/'built/first.image.bin').read_bytes();assert image==(D/'built/repeat.image.bin').read_bytes() and sha(image)==build['actual_image_sha256'] and sha((D/'total.hepta').read_bytes())==build['source_sha256']
owner=NativeHiaJsonImage(image,build['actual_image_sha256']);owner._bind_manifest_source(build['source_sha256']);guard=bytes(range(32));rows=[];refused=[]
def call(packet,cap,work,want):
 initial=(packet,b'\xa5'*cap,b'\x6b'*work);buffers=[ctypes.create_string_buffer(guard+x+guard) for x in initial];addr=[ctypes.addressof(b)+32 for b in buffers]
 assert ctypes.string_at(owner._image_address,len(image))==image
 status=int(owner._entry(addr[0],len(packet),addr[1],cap,addr[2],work));assert status==want,(status,want)
 assert ctypes.string_at(owner._image_address,len(image))==image
 a=[bytes(b.raw[:-1]) for b in buffers];assert all(x[:32]==guard and x[-32:]==guard for x in a);source,o,w=(x[32:-32] for x in a);assert source==packet
 if want==0xfffffffd:assert o==initial[1] and w==initial[2]
 return o,w

def probe(module,label):
 packet,names,objects,binding,br,er=frame(module);n,e,m,root=struct.unpack_from('<4Q',packet,8);size=32+n+m+1;work=n+m+1
 output,workspace=call(packet,size+17,work+24,size);assert output[size:]==b'\xa5'*17 and workspace[work:]==b'\x6b'*24
 magic,nn,mm,rounds=struct.unpack_from('<4Q',output);assert (magic,nn,mm)==(MAGIC,n,m) and 1<=rounds<=len(module.body)+1
 flags=output[32:32+n];members=output[32+n:size];assert all(v in (0,1,2,4,8,16) for v in flags) and all(v in (0,1) for v in members) and members[0]==0
 native_total=frozenset(name for name,v in zip(names,members,strict=True) if v)
 expected,ref_flags,ref_members=reference_flags(gen,module,names,objects)
 assert native_total==expected,(native_total,expected)
 if flags!=ref_flags:
  j=next(i for i,(a,b) in enumerate(zip(flags,ref_flags,strict=True)) if a!=b);raise AssertionError((label,j,ast.dump(objects[j]) if isinstance(objects[j],ast.AST) else repr(objects[j]),flags[j],ref_flags[j]))
 assert members==ref_members and workspace[:work]==flags+members
 rows.append({'label':label,'module_ast_sha256':sha(ast.dump(module,include_attributes=False).encode()),'frame_sha256':sha(packet),'frame_bytes':len(packet),'node_count':n,'child_refs':e,'identifier_count':m,'actual_output_hex':output[:size].hex(),'actual_output_sha256':sha(output[:size]),'actual_workspace_sha256':sha(workspace),'actual_membership':sorted(native_total),'actual_flags_counts':{str(k):flags.count(k) for k in (0,1,2,4,8,16)},'fixed_point_rounds':rounds,'actual_return_bytes':size})
 return native_total,flags,binding
module=ast.parse(gen.source_program());native_total,flags,binding=probe(module,'author');assert len(module.body)==126 and len(native_total)==6
original_raw,original_names=gen.document(compact=False);nodes=module.body;names=gen._source_function_names(nodes);sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};functions=[];queries=[]
def native_expr(builder,x):
 assert builder.total_calls==native_total and id(x) in binding
 decision=flags[binding[id(x)]-1]==1;queries.append({'node':binding[id(x)],'expression_total':decision});return decision
with patch.object(gen,'total_scalar_functions',side_effect=AssertionError('selected hosted fixed point forbidden')),patch.object(gen.Builder,'total_scalar_expression',native_expr):
 for node in nodes:
  b=gen.Builder(node,names,sigs,native_total);b.statements(node.body)
  functions.append({'name':names[node.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
raw={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':functions};verify_program(raw);assert raw==original_raw and names==original_names
compact,lr,fr=compact_authoring_cfg_native_forwarding(raw,liveness_manifest=LM,liveness_manifest_sha256=sha(LM.read_bytes()),forward_manifest=FM,forward_manifest_sha256=sha(FM.read_bytes()));assert compact==gen.compact_authoring_cfg(original_raw)
folded,cr=fold_authoring_constants_native(compact,manifest=CM,manifest_sha256=sha(CM.read_bytes()));assert folded==gen.fold_authoring_constants(gen.compact_authoring_cfg(original_raw))
actual=render_assembly(folded).encode();assert actual==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
for label,m in modules().items():
 t,f,b=probe(m,label)
 if label=='controls':assert t=={'downstream','upstream','bools'}
 if label=='max_128_call_chain':assert len(t)==128 and rows[-1]['fixed_point_rounds']==129
fixture=ast.parse('def f(x:u64)->u64:\n    return x+1\n');packet,name,obj,bindings,br,er=frame(fixture);n,e,m,root=struct.unpack_from('<4Q',packet,8);size=32+n+m+1;work=n+m+1;base=64+32*n

def bad(label,raw,cap=size+17,ws=work+24):
 output,w=call(raw,cap,ws,0xfffffffd);refused.append({'name':label,'packet_hex':raw.hex(),'output_bytes':cap,'workspace_bytes':ws,'actual_status':0xfffffffd,'output_sha256':sha(output),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
def mutate(label,at,value):
 x=bytearray(packet);struct.pack_into('<Q',x,at,value);bad(label,bytes(x))
name_idx=next(i for i,r in enumerate(br) if r[0]==KINDS['Name']);other_idx=next(i for i,r in enumerate(br) if r[0]==KINDS['Constant']);root_ref=br[-1][2]
for label,at,v in [('magic',0,0),('nodes0',8,0),('nodes24577',8,24577),('edges24576',16,24576),('ids22',24,22),('ids1025',24,1025),('wrong_root',32,n-1),('reserved',40,1),('kind0',64,0),('unknown_kind',64,254),('name_id_zero',64+32*name_idx+8,0),('name_id_outside',64+32*name_idx+8,m+1),('non_name_id',64+32*other_idx+8,1),('wrong_first_ref',64+16,1),('count_outside',64+24,e+1),('ref_child_zero',base,ROLES['args']<<16),('ref_child_forward',base,(ROLES['args']<<16)|n),('ref_bad_role',base,(254<<16)|(er[0]&65535)),('wrong_root_kind',64+32*(n-1),KINDS['Constant']),('top_role',base+8*root_ref,(ROLES['test']<<16)|(er[root_ref]&65535))]:mutate(label,at,v)
bad('truncated',packet[:-1]);bad('trailing',packet+b'\0');bad('short_output',packet,size-1,work+24);bad('short_workspace',packet,size+17,work-1);bad('large_output',packet,32769,work+24);bad('large_workspace',packet,size+17,32769)
for label,syntax in [('duplicate_function_name','def f(x:u64)->u64:\n    return x\ndef f(y:u64)->u64:\n    return y\n'),('reserved_intrinsic_definition','def byte(x:u64)->u64:\n    return x\n'),('top129','\n'.join(f'def f{i}(x:u64)->u64:\n    return x\n' for i in range(129)))]:
 x,*_=frame(ast.parse(syntax));nn,ee,mm=struct.unpack_from('<3Q',x,8);ss=32+nn+mm+1;ww=nn+mm+1;bad(label,x,ss+17,ww+24)
owner._mapping.close();assert validate_contract(R)==contract
report={'build':build,'author_functions':126,'author_total_membership':sorted(native_total),'actual_native_ast_calls':len(rows),'actual_ast_rows':rows,'actual_raw_refusals':refused,'actual_selected_builder_expression_queries':queries,'raw_author_core_exact':True,'native_liveness_receipts':len(lr),'native_forwarding_receipt':fr,'native_fold_receipt':cr,'final_author_bytes':len(actual),'final_author_sha256':sha(actual),'matching_current_cold':False,'default_changed':False,'target_execution':False,'production':False}
(D/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('build','actual_ast_rows','actual_raw_refusals','actual_selected_builder_expression_queries','native_forwarding_receipt','native_fold_receipt')},sort_keys=True))
