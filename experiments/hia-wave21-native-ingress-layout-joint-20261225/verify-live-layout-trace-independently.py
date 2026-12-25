"""Independent frame/result hash join on actual original/selected live layout traces."""
import collections,gzip,hashlib,json,pathlib,re,struct
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;L=ROOT/'hia-author-layout-planner-prep/live-overlay-proof';sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((L/'INTERLEAVED-TRACE.json.gz').read_bytes());assert sha(raw)=='b914cb168ffe7ce00a611773bf3daacc28a3ac1365082988bbbfa175639310c7';trace=json.loads(raw);o=trace['original'];s=trace['selected'];assert len(o)==45110 and len(s)==19924;raw_receipt=gzip.decompress((L/'eight.json.gz').read_bytes());assert sha(raw_receipt)=='3a1a977dc0a91088e6d34c5982ed10aefcc631adad21de601db2cec0e2576272';report=json.loads(raw_receipt);native=report['layout_receipt'];assert report['all_seven_receipts_exact'] and native['native_calls']==19924 and native['native_entry_observed'] and not native['hosted_layout_recomputed'];events=native['events'];assert len(events)==126
T=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit');types={t:i+1 for i,t in enumerate(T)};opids={'value':1,'param':2,'fresh':3,'jump':4};MAGIC=int.from_bytes(b'HIALAY01','little');OUT=int.from_bytes(b'HIALYO01','little');workspace=sha(b'\x6b'*32)
def num(v,p):assert re.fullmatch(p+r'(0|[1-9][0-9]*)',v);return int(v[1:])+1
def no_depth(e):return {k:v for k,v in e.items() if k not in ('depth','parent')}
outer=[(i,x) for i,x in enumerate(o) if x['depth']==0];assert len(outer)==len(s) and all(no_depth(a)==no_depth(b) for (_,a),b in zip(outer,s));assert all(x['depth']==0 and x['parent'] is None for x in s)
counts=collections.Counter();nested=collections.Counter();binding={};idx=collections.Counter();previous={};first=set();boundary=collections.Counter();rows=[];aliases=subsets=0
for pos,((oi,x),selected) in enumerate(zip(outer,s)):
 name=x['function'];op=x['op'];before=x['before'];after=x['after'];inp=x['input'];out=x['result'];counts[op]+=1;binding.setdefault(name,{});m=binding[name]
 def key(k):return m.setdefault(k,len(m)+1)
 def env(v):return [(key(k),num(x[0],'v'),types[x[1]]) for k,x in v]
 if name in previous:
  prev=previous[name];assert prev['serial']==before['serial'],(name,pos,prev,before)
  if prev['block_count']!=before['block_count']:
   assert (prev['block_count'],before['block_count'])==(0,1) and name not in first,(name,pos,prev,before);first.add(name);boundary[name]+=1
 else:assert before['serial']==before['block_count']==0
 assert before['current_block']==after['current_block'];previous[name]=after
 end=outer[pos+1][0] if pos+1<len(outer) else len(o);children=o[oi+1:end];input_rows=[];keys=[];result_rows=[];next_slot=block_count=target=0;next_out=block_out=target_out=0
 if op=='value':
  assert len(inp)==1 and out==['v'+str(before['serial']),inp[0]] and after['serial']==before['serial']+1 and after['block_count']==before['block_count'] and not children
  next_slot=before['serial']+1;input_rows=[(0,0,types[inp[0]])];next_out=after['serial']+1;result_rows=[(0,num(out[0],'v'),types[out[1]])]
 elif op=='param':
  assert out=={'name':inp[0],'type':inp[1]} and before==after and not children
  input_rows=[(0,num(inp[0],'v'),types[inp[1]])];result_rows=[(0,num(out['name'],'v'),types[out['type']])]
 elif op=='fresh':
  n=len(inp);assert after['serial']==before['serial']+n and after['block_count']==before['block_count']+1 and len(children)==2*n and all(c['parent']==oi and c['depth']==1 and c['function']==name for c in children)
  assert out['env']==[[k,['v'+str(before['serial']+j),v[1]]] for j,(k,v) in enumerate(inp)];assert out['block']=={'id':'b'+str(before['block_count']),'params':[{'name':v[0],'type':v[1]} for k,v in out['env']],'ops':[]}
  for j,c in enumerate(children[:n]):
   nested['value']+=1;assert c['op']=='value' and c['input']==[inp[j][1][1]] and c['result']==out['env'][j][1] and c['before']['serial']==before['serial']+j and c['after']['serial']==before['serial']+j+1 and c['before']['block_count']==c['after']['block_count']==before['block_count']
  for j,c in enumerate(children[n:]):
   nested['param']+=1;assert c['op']=='param' and c['input']==out['env'][j][1] and c['result']==out['block']['params'][j] and c['before']==c['after'] and c['before']['serial']==after['serial'] and c['before']['block_count']==before['block_count']
  aliases+=len({v[0] for k,v in inp})<n;input_rows=env(inp);next_slot=before['serial']+1;block_count=before['block_count'];next_out=after['serial']+1;block_out=after['block_count'];target_out=num(out['block']['id'],'b');result_rows=env(out['env'])
 else:
  assert op=='jump' and before==after and not children;byname=dict(inp['env']);assert out=={'op':'jump','target':inp['target'],'args':[byname[k][0] for k in inp['keys']]};subsets+=len(inp['keys'])!=len(inp['env']);input_rows=env(inp['env']);keys=[key(k) for k in inp['keys']];next_slot=before['serial']+1;block_count=before['block_count'];target=num(inp['target'],'b');next_out=next_slot;block_out=block_count;target_out=target;result_rows=[(key(k),num(byname[k][0],'v'),types[byname[k][1]]) for k in inp['keys']]
 opcode=opids[op];frame=struct.pack('<8Q',MAGIC,1,opcode,next_slot,block_count,target,len(input_rows),len(keys))+b''.join(struct.pack('<3Q',*r) for r in input_rows)+b''.join(struct.pack('<Q',k) for k in keys);result=struct.pack('<7Q',OUT,1,opcode,next_out,block_out,len(result_rows),target_out)+b''.join(struct.pack('<3Q',*r) for r in result_rows)
 native_event=events[name][idx[name]];idx[name]+=1;assert native_event=={'op':opcode,'frame_sha256':sha(frame),'result_sha256':sha(result),'workspace_sha256':workspace,'return':len(result)},(name,pos,opcode)
 rows.append({'function':name,'global_outer_ordinal':pos,'original_event_ordinal':oi,'native_function_ordinal':idx[name]-1,'op':op,'frame_sha256':sha(frame),'result_sha256':sha(result)})
assert all(idx[k]==len(v) for k,v in events.items()) and counts=={'value':8590,'param':8990,'fresh':1651,'jump':693} and nested=={'value':12593,'param':12593} and aliases==52 and subsets==12
raw_join=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(W/'FRAME-HASH-JOIN.json.gz').write_bytes(gzip.compress(raw_join,mtime=0));summary={'status':'PASS_INDEPENDENT_ACTUAL_INTERLEAVED_NATIVE_FRAME_HASH_AND_STATE_JOIN','actual_trace_sha256':sha(raw),'actual_eight_owner_raw_sha256':sha(raw_receipt),'all_19924_original_outer_to_selected_exact':True,'all_19924_native_frame_and_result_hashes_exact':True,'all_25186_original_nested_children_verified':True,'all_126_function_serial_continuity_exact':len(previous)==126,'only_unobserved_initial_b0_append_between_events':True,'initial_block_transitions_observed':sum(boundary.values()),'crossing_counts':dict(counts),'nested_counts':dict(nested),'alias_fresh':aliases,'subset_jump':subsets,'raw_join_sha256':sha(raw_join),'raw_join_bytes':len(raw_join),'current_cold':False,'default_changed':False,'no_generated_program_execution':True,'scope':'independent readback of actual #2166 source-overlay live receipt, not new native execution or installed claim'};(W/'REPORT.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True,indent=2))
