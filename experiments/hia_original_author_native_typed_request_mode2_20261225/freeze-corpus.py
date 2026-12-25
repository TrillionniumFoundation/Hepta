"""Freeze actual observed inputs and independent old witnesses; no native/compiler execution."""
from pathlib import Path
import json,gzip,hashlib,struct,runpy,collections
D=Path(__file__).resolve().parent;W=D.parent/'hia-wave64-native-expression-routing-plan';M=W/'actual-statement-pin-corrected-second';T=D.parent/'hia-wave65-native-signature-table-plan/actual-first'
H=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,d=None):
 b=gzip.decompress(p.read_bytes());assert d is None or H(b)==d;return json.loads(b)
wire=runpy.run_path(str(D/'wire-proposed.py'))
def raw(p,d):
 b=gzip.decompress(p.read_bytes());assert H(b)==d;return b
src=raw(M/'FRESH-SOURCE.bin.gz','42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71')
table=(T/'ACTUAL-TABLE.bin').read_bytes();assert H(table)=='9e3c3b29dbd6182d437b4dd85f337908bbbc97d716b0a08103ba661ffdaa8065'
vis=load(W/'FROZEN-EXISTING-VISITS.json.gz','c1901efeed05c93f8a4065ae7ca70c644dd908f67465932581fe659f323ff135')
roots={r['label']:r for r in load(M/'FRESH-PARSER.json.gz','d47d9148ee1aa2f39f7f59d0f1dcb0458e6e43e5b3e5f9365ae4e88eff6de954')}
routes={r['visit']:r for r in load(M/'REPORT.json.gz','8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1')['actual_visits']}
witness={r['visit']:r for r in load(T/'REPORT.json.gz','03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee')['actual_call_witnesses']}
rs=vis['original_visit_order'];sequence=vis['old_selected_native_plan_visit_order']
def input_for(v):
 x=rs[v];assert x['visit']==v
 root=roots[x['root_label']];r=routes[v]
 request=bytes.fromhex(root['actual_request_hex']);result=bytes.fromhex(root['actual_output_hex']);route=bytes.fromhex(r['actual_output_hex'])
 assert H(request)==x['actual_parser_request_sha256']==root['packet_sha256'] and H(result)==x['actual_parser_result_sha256']==root['actual_output_sha256'] and H(route)==r['actual_output_sha256']
 children=[]
 for c,typed in zip(x['old_observed_direct_child_visit_ids'],x['old_observed_child_results'],strict=True):
  ch=rs[c];assert ch['visit']==c and ch['old_observed_result']==typed and ch['parent']==v and ch['root_label']==x['root_label']
  children.append([ch['descriptor_ordinal'],*typed])
 return wire['frame'](r['slot'],r['statement'],r['ordinal'],request,result,src,route,table,children)
def independent_witness(v):
 x=rs[v];r=routes[v]
 frame=bytes.fromhex(x['old_actual_input_frame_hex']);semantic=bytes.fromhex(x['old_actual_semantic_receipt_hex'])
 assert H(frame)==x['old_actual_HIAEXP01_frame_sha256'] and H(semantic)==x['old_actual_HIAEXP01_receipt_sha256'] and len(frame)==392 and len(semantic)==184
 target=witness[v]['native_table_slot'] if x['kind']==6 else 0
 if x['kind']==6:assert witness[v]['old_actual_frame_sha256']==H(frame)
 expected=struct.pack('<8Q',wire['MAGIC'],1,r['slot'],r['statement'],r['ordinal'],target,392,0)+frame
 return expected,semantic
entries=[]
for i,v in enumerate(sequence):
 x=rs[v];assert x['old_native_plan_index']==i
 p=input_for(v);exp,sem=independent_witness(v)
 entries.append({'visit':v,'semantic_postorder':i,'packet_bytes':len(p),'packet_sha256':H(p),'independent_expected_output_sha256':H(exp),'independent_old_frame_sha256':H(exp[64:]),'independent_old_semantic_sha256':H(sem),'independent_target_slot':struct.unpack_from('<Q',exp,40)[0]})
assert len(entries)==4068 and max(q['packet_bytes'] for q in entries)==41341 and sum(q['packet_bytes'] for q in entries)==128601226
byvisit={x['visit']:x for x in entries}
binv=next(v for v in sequence if rs[v]['kind']==3 and len(set(z[0] for z in rs[v]['old_observed_child_results']))==2)
formal=next(v for v in sequence if rs[v]['kind']==6 and witness[v]['native_table_slot']>1 and witness[v]['formal_count']>0)
builtin=next(v for v in sequence if rs[v]['kind']==6 and witness[v]['name']=='length')
alias=next(v for v in sequence if len(set(z[0] for z in rs[v]['old_observed_child_results']))<len(rs[v]['old_observed_child_results']))
mixed=next(v for v in sequence if any(j>=rs[v]['descriptor_ordinal'] for j in rs[v]['expected_child_ordinals_from_raw_descriptor']))
B,C,U,A=map(input_for,(binv,formal,builtin,alias))
def offsets(p):
 q=struct.unpack_from('<16Q',p);r=128+q[6];s=r+q[7];z=s+q[9];t=z+192;ch=t+28288;return r,s,z,t,ch
def word(p,off,val):
 assert 0<=off<=len(p)-8;return p[:off]+struct.pack('<Q',val)+p[off+8:]
def patch(p,off,b):
 assert 0<=off<=len(p)-len(b);return p[:off]+b+p[off+len(b):]
def node(p,i):return offsets(p)[0]+64+256*(i-1)
def sig(p,i):return offsets(p)[3]+64+224*(i-1)
def coord(p):return struct.unpack_from('<Q',p,40)[0]
controls=[]
def refusal(label,p,cap=473,work=16,origin=None):
 controls.append({'label':label,'packet_hex':p.hex(),'packet_sha256':H(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'expected':'native_mode2_refusal','origin':origin})
def m(label,p,off,v):refusal(label,word(p,off,v))
for label,cut in [('input_short_header',127),('input_truncated',len(B)-1)]:refusal(label,B[:cut])
refusal('input_extra',B+b'\0');refusal('input_over_1MiB',B+b'\0'*(1048577-len(B)))
for label,off,val in [('bad_magic',0,0),('bad_version',8,2),('bad_mode',16,1),('bad_function_zero',24,0),('bad_function_127',24,127),('bad_statement_zero',32,0),('bad_statement_513',32,513),('bad_descriptor_zero',40,0),('bad_descriptor_oob',40,129),('bad_request_extent',48,95),('bad_result_extent',56,319),('bad_source_slice_start',64,struct.unpack_from('<Q',B,64)[0]+1),('bad_source_slice_length',72,0),('bad_source_slice_overflow',72,2**64-1),('bad_route_extent',80,191),('bad_table_extent',88,28287),('child_count_17',96,17),('child_extent_mismatch',104,1),('reserved_header_14',112,1),('reserved_header_15',120,1)]:m(label,B,off,val)
r,s,route,t,ch=offsets(B);i=coord(B);p=node(B,i);n=struct.unpack_from('<Q',B,p+40)[0]
for label,off,val in [('parser_header_magic',r,0),('parser_header_count',r+8,0),('parser_header_root',r+16,0),('parser_token_base',144,0),('parser_token_span',200,0),('parser_node_kind',p,7),('parser_node_subtype',p+8,0),('parser_node_child_range',p+48,129),('parser_node_self_child',p+48,i),('parser_node_unused_child',p+48+8*n,1)]:m(label,B,off,val)
# Exact prior malformed topology payload: prior parser guard runs before mode2 route.
old=load(W/'FROZEN-MODE1-CORPUS.json.gz','7af78242aa5178b64b5527306d4f3bac243c1b14f010479dbe2ca98045b9640a')
for label,oldlabel in [('parser_node_duplicate_parent','36-shared-child'),('parser_node_disconnected_cycle','38-disconnected-cycle')]:
 q=next(x for x in old['controls'] if x['label']==oldlabel);p0=bytes.fromhex(q['packet_hex']);assert H(p0)==q['packet_sha256']
 header=list(struct.unpack_from('<16Q',p0));header[2]=2;header[10:]=[192,28288,2,48,0,0]
 payload=p0[128:];assert len(payload)==sum(header[6:8])+header[9]
 refusal(label,struct.pack('<16Q',*header)+payload+B[route:],origin={'prior_actual_mode1_control':oldlabel,'prior_packet_sha256':H(p0),'appendage_reference_visit':binv})
residual=next(v for v in range(len(rs)) if rs[v]['kind']==1)
refusal('selected_residual_node',input_for(residual))
callee=struct.unpack_from('<Q',C,offsets(C)[2]+48)[0];m('selected_callee_name',C,40,callee)
m('invalid_callee_leaf',C,node(C,callee),2)
for label,off,val in [('route_magic',route,0),('route_version',route+8,2),('route_function',route+16,127),('route_statement',route+24,0),('route_descriptor',route+32,0),('route_kind',route+40,6),('route_callee',route+48,1),('route_count',route+56,0),('route_padding',route+64+16,1)]:m(label,B,off,val)
v0,v1=struct.unpack_from('<2Q',B,route+64);refusal('route_child_order',patch(B,route+64,struct.pack('<2Q',v1,v0)))
p=sig(C,witness[formal]['native_table_slot']);t=offsets(C)[3];nn,arity=struct.unpack_from('<2Q',C,p+8)
for label,off,val in [('table_magic',t,0),('table_version',t+8,2),('table_mode',t+16,1),('table_count',t+24,125),('table_stride',t+32,223),('table_reserved',t+40,1),('table_row_ordinal',p,0),('table_name_zero',p+8,0),('table_name_over64',p+8,65),('table_formal_arity17',p+16,17),('table_return_type0',p+24,0),('table_return_type17',p+24,17),('table_formal_type0',p+96,0),('table_formal_type17',p+96,17)]:m(label,C,off,val)
refusal('table_name_bad_ascii',patch(C,p+32,b'!'))
assert nn<64 and arity<16;refusal('table_name_nonzero_padding',patch(C,p+32+nn,b'X'));m('table_formal_tail',C,p+96+8*arity,1)
first=sig(C,1);second=sig(C,2)
refusal('table_duplicate_name',patch(C,second+32,C[first+32:first+96])[:second+8]+struct.pack('<Q',7)+patch(C,second+32,C[first+32:first+96])[second+16:])
refusal('table_first_not_compile',patch(C,first+32,b'x'))
refusal('table_builtin_shadow',patch(word(C,p+8,6),p+32,b'length'+b'\0'*58))
oldname=C[p+32:p+32+nn];newname=b'Z'+oldname[1:];assert newname!=oldname
assert all(newname!=table[64+224*j+32:64+224*j+32+struct.unpack_from('<Q',table,64+224*j+8)[0]] for j in range(126))
refusal('missing_ordinary_signature',patch(C,p+32,newname))
# Synthetic unknown builtin spelling at exact immutable lexical slice length;
# actual original source identity is never claimed for this negative packet.
r,s,z,t,ch=offsets(U);leaf=struct.unpack_from('<Q',U,z+48)[0];token=struct.unpack_from('<Q',U,node(U,leaf)+32)[0];base=struct.unpack_from('<Q',U,144)[0];span=struct.unpack_from('<Q',U,192+32*(token-base)+8)[0];start=(span&0xffffffff)-struct.unpack_from('<Q',U,64)[0]
assert U[s+start:s+start+6]==b'length';refusal('unknown_builtin_name',patch(U,s+start,b'xength'))
r,s,z,t,ch=offsets(B)
m('child_wrong_descriptor',B,ch,129)
refusal('child_order_swapped',patch(B,ch,B[ch+24:ch+48]+B[ch:ch+24]))
m('child_duplicate_descriptor',B,ch+24,struct.unpack_from('<Q',B,ch)[0])
for label,off,val in [('child_ssa0',ch+8,0),('child_ssa2049',ch+8,2049),('child_type0',ch+16,0),('child_type17',ch+16,17)]:m(label,B,off,val)
ch=offsets(A)[4];rows=list(struct.iter_unpack('<3Q',A[ch:]));seen={}
for i,(_,slot,ty) in enumerate(rows):
 if slot in seen:
  assert seen[slot]==ty;m('child_alias_conflicting_type',A,ch+24*i+16,1 if ty!=1 else 5);break
 seen[slot]=ty
else:raise AssertionError('actual alias absent')
for label,cap,work in [('output455',455,16),('output_over_1MiB',1048577,16),('workspace15',473,15),('workspace65',473,65)]:refusal(label,B,cap,work)
labels=set(x['label']for x in controls);proposed=json.loads((D/'CONTROLS-PROPOSED.json').read_text())
expected=set(proposed['native_mode2_refusal_labels'])-{'parser_node_depth'}|{'table_first_not_compile','child_alias_conflicting_type'}
assert labels==expected and len(labels)==len(controls),(expected-labels,labels-expected)
positives=[]
for label,v,cap,work in [('actual_exact_456_output',binv,456,16),('actual_output_457_tail',binv,457,16),('actual_output_1MiB_tail',binv,1048576,16),('actual_workspace16',binv,473,16),('actual_workspace64',binv,473,64),('actual_duplicate_SSA_slots_distinct_descriptors',alias,473,16),('actual_mixed_forward_reference_topology',mixed,473,16)]:
 positives.append({'label':label,'visit':v,'packet_sha256':byvisit[v]['packet_sha256'],'expected_output_sha256':byvisit[v]['independent_expected_output_sha256'],'capacity':cap,'workspace':work})
sem_controls=[]
def sem_control(label,p,expect):
 sem_controls.append({'label':label,'packet_hex':p.hex(),'packet_sha256':H(p),'packet_bytes':len(p),'expected_mode2_output_hex':expect.hex(),'expected_mode2_output_sha256':H(expect),'expected_old_semantic_refusal':True,'capacity':473,'workspace':16})
ch=offsets(B)[4];expected_bin,_=independent_witness(binv);sem_control('valid_mode2_old_semantic_bad_type_combination',word(B,ch+16,6),word(expected_bin,200,6))
p=sig(C,witness[formal]['native_table_slot']);arity=struct.unpack_from('<Q',C,p+16)[0];assert arity>0
mut=word(word(C,p+16,arity-1),p+96+8*(arity-1),0);expect,_=independent_witness(formal)
sem_control('valid_mode2_old_semantic_wrong_formal_arity',mut,word(word(expect,104,arity-1),328+8*(arity-1),0))
out={'status':'SOURCE_ONLY_FROZEN_AUTHENTIC_MODE2_INPUT_IDENTITIES_AND_INDEPENDENT_OLD_WITNESS','selected':entries,'malformed':controls,'positives':positives,'old_semantic_refusals':sem_controls,'excluded_proposed_control':{'label':'parser_node_depth','reason':'no separate isolated authentic depth>128 witness under unchanged token/node caps; existing unchanged native depth guard retained, actual prior disconnected path/cycle controls retained; no claim tested beyond these'},'authentic_counts':{'selected':4068,'bin':884,'compare':1105,'call':2079,'formal':1772,'builtin':307},'child_alias_type_consistency':True,'no_native_execution':True,'old_expected_frame_not_selected_input':True}
raw=pack(out);dest=D/'FROZEN-CORPUS.json.gz';assert not dest.exists();dest.write_bytes(gzip.compress(raw,mtime=0));print(json.dumps({'raw_bytes':len(raw),'raw_sha256':H(raw),'gzip_sha256':H(dest.read_bytes()),'refusals':len(controls),'positives':len(positives),'semantic_controls':len(sem_controls),'selected':len(entries)},sort_keys=True))
