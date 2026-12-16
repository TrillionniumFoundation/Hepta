from pathlib import Path
import ast,hashlib,json
R=Path('/tmp/hia-private-header-pipeline-package-normal-001')
O=Path('/tmp/runtime-private-header-normal1919-result-49834292719/package-normal-peer-001')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
old=(O/'RETAINED_OBSERVER.py').read_bytes();new=(R/'observer-v2/observe_normal.py').read_bytes()
assert pin(old)['git_blob']=='1f9e78e9baae6ad2a45336e907fb29d3f8b5e0bb'
assert pin(new)['git_blob']=='7d5f9fcb8f6ffe397e32a03efc74af3dab352e17'
edits=json.loads((R/'observer-v2/EDITS.json').read_bytes())
text=old.decode()
for e in edits:
 assert text.count(e['before'])==e['count']
 text=text.replace(e['before'],e['after'])
assert text.encode()==new
for e in reversed(edits):
 assert text.count(e['after'])==e['count']
 text=text.replace(e['after'],e['before'])
assert text.encode()==old
def functions(raw):
 lines=raw.splitlines(keepends=True)
 return {n.name:b''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
a,b=functions(old),functions(new)
unchanged=[n for n in a if a[n]==b[n]]
assert set(unchanged)=={'pin','save','stamp','snapshot','capture','changed','run'}
tail=b' finally:\n  if index_before is not None:'
assert old[old.index(tail):]==new[new.index(tail):]
raw=(R/'input-recovery-001/INPUT_TREE.json').read_bytes()
assert pin(raw)=={'bytes':2361829,'git_blob':'3231f0df10015142261a62ce76b6a8ffb9fb032d','sha256':'dec7af4c84183023fccf408c79588c29953168824b29b5195f55492682bb6543'}
index=json.loads(raw);entries=index['entries']
after=json.loads(Path('/tmp/runtime-private-header-normal1919-result-49834292719/SOURCE_AFTER_ROWS.json').read_bytes())
expected={x['path']:x for x in after}
assert len(entries)==len(expected)==11463 and sum(x['size'] for x in entries)==714015979
assert len({x['path'] for x in entries})==len(entries)
for x in entries:
 y=expected[x['path']]
 assert (x['sha'],x['mode'],x['size'])==(y['git_blob'],y['mode'],y['bytes']),x['path']
tree={}
for x in entries:
 cur=tree;parts=x['path'].split('/')
 for p in parts[:-1]:cur=cur.setdefault(p,{})
 assert parts[-1] not in cur;cur[parts[-1]]=(x['mode'],x['sha'])
def digest(d):
 es=[]
 for name,v in d.items():
  if isinstance(v,dict):mode,sha='40000',digest(v);key=name.encode()+b'/'
  else:mode,sha=v;key=name.encode()
  es.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
 v=b''.join(v for _,v in sorted(es));return hashlib.sha1(b'tree '+str(len(v)).encode()+b'\0'+v).hexdigest()
actual_tree=digest(tree);assert actual_tree=='2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a'
binding=json.loads((R/'observer-v2/BINDING.json').read_bytes())
assert binding['source_head']=='33ef0d377ebc55139013836de906d718ae2c94f9'
assert binding['source_tree']==actual_tree and binding['stage_seconds']==[180,180,180]
assert binding['term_seconds']==binding['kill_seconds']==3
assert binding['required_methods']==8 and binding['required_skips']==0
assert pin(a['run'])==binding['owner_full']
result={'schema':'hepta.runtime-peer.private-header1919-package-normal-observer.v1','status':'SOURCE_REVIEW_GO_FOR_ONE_NORMAL_GENERATE_CHECK_AND_EIGHT_SOURCE_CONTROLS','source':'33ef0d377ebc55139013836de906d718ae2c94f9','tree':actual_tree,'source_files':11463,'source_bytes':714015979,'observer':pin(new),'retained_observer':pin(old),'binding':pin((R/'observer-v2/BINDING.json').read_bytes()),'index':pin(raw),'complete_original_to_successor_forward_and_inverse':True,'literal_edit_rules':len(edits),'unchanged_helpers':unchanged,'owner_full':pin(a['run']),'finalization_tail_complete_bytes_equal':True,'all_index_entries_equal_actual_normal1919_after_rows':True,'stage_seconds':[180,180,180],'cleanup_seconds':[3,3],'expected_methods':8,'expected_skips':0,'project_imports_or_product_execution_by_peer':False,'whole_physical_source_check_to_be_performed_by_original_observer':True,'original_normal1918_failure_reclassified':False,'native_or_installed_qualification':False,'notes':['New exact source and explicit 1919 test class are bound in both the report and actual unittest selector.','The original three output write domain and full post-generation, post-check and post-control snapshots remain unchanged.','Normal author stdout must match actual three output byte digests; only the reader and two data outputs may change.','The unchanged owner retains the original timeout and process-group cleanup failure rules; historical descendant completeness remains false.','The frozen input index exactly matches all 11463 actual normal1919 after-map identities, and its complete Git Merkle root is recomputed.','These are source/data admission findings, not a result of the future normal package run.']}
raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(O/'REVIEW.json').write_bytes(raw)
print(json.dumps({'review':pin(raw),'index_rows':len(entries),'owner':result['owner_full'],'status':result['status']},sort_keys=True))
