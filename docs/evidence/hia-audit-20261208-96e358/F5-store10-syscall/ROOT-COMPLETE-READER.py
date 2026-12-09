from pathlib import Path
from decimal import Decimal
import collections,hashlib,json,re,tarfile
R=Path('/tmp/hia-backend-F5-native18-replay-v2-96e358/store10-syscall-diagnostic-v1')
E=R/'complete-originals-v1'
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:assert k not in d;d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs)
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def take(row):return {k:row[k] for k in ('bytes','sha256')}
def gid(kind,raw):return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def owner(row):
 assert row['complete'] and row['observed_echild'] and not row['external_operator_unit_cleanup_required']
 assert all(row[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
archive=R/'complete-originals-v1.tar.xz';ap=pin(archive.read_bytes())
assert ap=={'bytes':1718508,'sha256':'fab1cffdb492ab8875baf18df50b4ee120ec2ff47af7627a5117dbe6050d909c'}
with tarfile.open(archive) as t:
 members=t.getmembers();assert len(members)==len({x.name for x in members})==16
 assert all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
 bodies={x.name:t.extractfile(x).read() for x in members}
manifest=strict(bodies['MANIFEST.json']);assert len(manifest)==15 and len({x['path'] for x in manifest})==15
assert set(bodies)=={x['path'] for x in manifest}|{'MANIFEST.json'}
assert sum(x['bytes'] for x in manifest)==24574256
for row in manifest:
 raw=bodies[row['path']];assert pin(raw)==take(row) and gid('blob',raw)==row['git_blob']
 assert raw==(E/row['path']).read_bytes()
assert bodies['MANIFEST.json']==(E/'MANIFEST.json').read_bytes()
r=strict(bodies['RESULT.json']);assert pin(bodies['RESULT.json'])=={'bytes':15434,'sha256':'55e92574135ff6c1bbff35b72c3d986d20a18e286e0583c85a3772f02bb663c9'}
assert r['passed'] is False and r['observation_complete'] and r['instrumented_execution']
assert r['elapsed_seconds']==176.91088508500252<r['operator_component_budget_seconds']==300
assert r['automatic_retries']==0 and r['no_skip'] and r['original_ten_unique_methods_preserved']
assert r['instrumentation_cost_not_removed_from_original_limits'] and r['instrumented_pass_cannot_replace_original_native18_failures']
for flag in ('original_native18_failure_replaced','original_native18_qualified','root_cause_proven','product_qualification','new_source_version_created','whole_native_stack_qualified'):assert r[flag] is False
for name,key in [('INPUTS','source'),('PRODUCTS','products'),('EXTRA-INPUTS','extra_inputs')]:
 assert bodies[name+'-before.json']==bodies[name+'-after.json']
 assert pin(bodies[name+'-before.json'])==take(r[key+'_before'])==take(r[key+'_after'])
source_map=strict(bodies['INPUTS-before.json']);inputs={row['path']:row for row in source_map['files']}
assert len(inputs)==len(source_map['files'])==9324 and sum(x['bytes'] for x in inputs.values())==600353343
assert pin(bodies['INPUTS-before.json'])['sha256']=='4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'
assert gid('commit',bodies['COMMIT.raw'])==r['source_head']=='18fe607db5f0c0b0b1ff950c7115e5d15e282095'
assert b'tree d7a247203c0a9237d73e170483f6de5a1235ad39\n'==bodies['COMMIT.raw'].splitlines(keepends=True)[0]
assert [x[7:].decode() for x in bodies['COMMIT.raw'].splitlines() if x.startswith(b'parent ')]==['2586e821a936bb980fb884f3b0cab641f037eb0c']
products=strict(bodies['PRODUCTS-before.json']);assert len(products)==101
owner(r['store10']['process_ownership']);owner(r['terminal_process_ownership']);owner(r['terminal_process_ownership_after_seal'])
assert r['store10']['exit_code']==1 and r['store10']['status']=='FAILED' and r['store10']['timed_out'] is False
assert pin(bodies['store10.strace'])==take(r['trace_output'])
assert pin(bodies['original-store-command.sh'])==r['original_store_block']
assert pin(bodies['store10.sh'])==r['diagnostic_shell']
for name,row in r['outputs'].items():assert pin(bodies[name])==take(row)
methods=re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. (ok|ERROR|FAIL)$',bodies['store10.stderr'].decode(),re.M)
assert len(methods)==len({x[0] for x in methods})==10
assert collections.Counter(x[1] for x in methods)=={'ok':5,'ERROR':4,'FAIL':1}
assert [{'id':name,'terminal_text':status} for name,status in methods]==r['method_records']
trace=bodies['store10.strace'];assert pin(trace)=={'bytes':18979864,'sha256':'be6263924b59d0e45d47294db19b56a890bd1fb1c223c2aab1da36065be635fa'}
lines=trace.decode().splitlines();assert len(lines)==141825
calls=[];events=[];pending={}
ns=lambda s:int(Decimal(s)*1000000000)
for n,line in enumerate(lines,1):
 m=re.fullmatch(r'(\d+)\s+(\d+\.\d+)\s+(.*)',line);assert m,(n,line)
 pid,at,body=int(m[1]),ns(m[2]),m[3]
 if body.startswith(('--- ','+++ ')):
  events.append((pid,at,n,body));continue
 resumed=re.match(r'^<\.\.\. (\w+) resumed>(.*)$',body)
 if resumed:
  assert pid in pending
  name,start,startline,unfinished=pending.pop(pid);assert name==resumed[1]
  text=unfinished.removesuffix(' <unfinished ...>')+resumed[2]
 else:
  head=re.match(r'^(\w+)\(',body);assert head,(n,body)
  name,start,startline=head[1],at,n
  if body.endswith('<unfinished ...>'):
   assert pid not in pending;pending[pid]=(name,start,startline,body);continue
  text=body
 duration=re.search(r' <([0-9]+\.[0-9]+)>$',text)
 ret=text.rsplit(' = ',1)[1] if ' = ' in text else None
 calls.append({'pid':pid,'name':name,'entry_unix_ns':start,'line_start':startline,'line_end':n,'text':text,'return_text':ret,'elapsed_seconds':float(duration[1]) if duration else None})
assert not pending and len(calls)==139468
unknown=[x for x in calls if x['return_text']=='?'];exits=[x for x in unknown if x['name'] in ('exit','exit_group')];killed=[x for x in unknown if x['name'] not in ('exit','exit_group')]
assert len(unknown)==105 and len(exits)==101 and len(killed)==4
matrixraw=(R/'failure-matrix-v2/FAILURE-MATRIX.json').read_bytes();matrix=strict(matrixraw)
assert pin(matrixraw)=={'bytes':290096,'sha256':'0c99f1e389894c286ef03f1a56cce1916c7ae5da839b4679f1acd9896a1a7fd5'}
assert matrix['parsed_records']==len(calls) and matrix['records_with_observed_return_value']==139363
assert matrix['no_return_exit_records']==101 and matrix['unmatched_trace_lines']==matrix['pending_without_terminal_trace_record']==0
index={(x['pid'],x['line_start'],x['line_end']):x for x in calls}
line_reference_count=0;record_reference_count=0
def refs(x):
 global line_reference_count,record_reference_count
 if isinstance(x,dict):
  if 'line' in x and 'text' in x:
   original=lines[x['line']-1]
   if 'pid' in x and 'observed_unix_ns' in x:
    event=re.fullmatch(r'(\d+)\s+(\d+\.\d+)\s+(.*)',original);assert event
    assert int(event[1])==x['pid'] and ns(event[2])==x['observed_unix_ns'] and event[3]==x['text']
   else:assert original==x['text']
   line_reference_count+=1
  if all(k in x for k in ('pid','name','line_start','line_end','text','entry_unix_ns')):
   actual=index[(x['pid'],x['line_start'],x['line_end'])]
   assert all(actual[k]==x[k] for k in actual if k in x);record_reference_count+=1
  for v in x.values():refs(v)
 elif isinstance(x,list):
  for v in x:refs(v)
refs(matrix)
syncs=[x for x in calls if x['name']=='fsync' and x['elapsed_seconds'] is not None and x['elapsed_seconds']>3]
assert [(x['pid'],x['elapsed_seconds']) for x in syncs]==[(1952939,3.5006),(1957405,4.833415)]
assert not [x for x in calls if x['pid']==1952479 and x['name']=='fsync']
assert [x['elapsed_seconds'] for x in calls if x['pid']==1955815 and x['name']=='fsync' and x['elapsed_seconds'] is not None]==[2.16655]
assert [x['elapsed_seconds'] for x in calls if x['pid']==1955495 and x['name']=='fsync' and x['elapsed_seconds'] is not None]==[1.237084]
assert any(x['pid']==1955495 and x['name']=='fsync' for x in killed)
for row in matrix['static_sources_checked_against_actual_F5_map']:
 raw=Path(row['read_from']).read_bytes();assert pin(raw)==take(row)==take(inputs[row['path']]) and gid('blob',raw)==row['git_blob']==inputs[row['path']]['git_blob']
peerpath=Path('/tmp/hia-runtime-F5-store-static-96e358/fresh-init-flock-independent-review-v1/REPORT.json');peer=strict(peerpath.read_bytes())
assert peer['trace']==pin(trace) and peer['product_executions']==0
lock_refs=0
for row in peer['selected_calls']:
 for key in ('entry','opened_directory','resumed','thread_origin'):
  number,text=row[key];assert lines[number-1]==text;lock_refs+=1
 assert 'CLONE_THREAD' in row['thread_origin'][1] and 'LOCK_EX <unfinished' in row['entry'][1] and 'LOCK_NB' not in row['entry'][1]
 assert 'tmp3xkruqgb/new' in row['opened_directory'][1]
 p=next(x for x in calls if x['pid']==row['tid'] and x['line_start']==row['entry'][0]);assert p['elapsed_seconds']==float(row['strace_elapsed_seconds'])
for key in ('first_lock_holder','native_child_lock'):
 number,text=peer[key];assert lines[number-1]==text;lock_refs+=1
assert 'LOCK_EX|LOCK_NB' in peer['native_child_lock'][1] and '<0.000006>' in peer['native_child_lock'][1]
status=strict((R/'AUTHORITY-read-002.raw.json').read_bytes());assert status['job_id']=='1a258c21224-e37d-1fa94' and status['state']=='failed' and status['exit_code']==1
assert status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed'] and not status['timed_out']
out={'schema':'hepta.audit.root-F5-Store10-trace-complete-readback.v1','passed_data_review':True,'diagnostic_product_passed':False,'archive':ap,'manifest':pin(bodies['MANIFEST.json']),
 'complete_originals':15,'complete_original_bytes':24574256,'full_trace':pin(trace),'trace_lines':len(lines),'independently_joined_syscall_records':len(calls),'observed_return_records':139363,'exit_without_return':101,'killed_outstanding_calls':4,'unmatched_lines':0,'pending_records':0,
 'all_matrix_original_line_references_checked':line_reference_count,'all_matrix_call_records_checked':record_reference_count,'independent_lock_original_line_references_checked':lock_refs,'matrix':pin(matrixraw),'lock_peer_report':pin(peerpath.read_bytes()),
 'methods':{'unique':10,'ok':5,'ERROR':4,'FAIL':1,'skipped':0},'strict_owners':3,'full_source_map':9324,'full_unchanged_product_map':101,'full_static_source_bodies_read':5,
 'finding':'No returned fsync above 3s in either failed 3s initializer or direct CLI. The public-tools outer failure is an inner initializer deadline. Three overlapping ~12.99s blocking directory locks are Python claim threads, not native nonblocking retries. Some trace-filter gaps remain unclassified.',
 'limits':['Instrumented run only; earlier uninstrumented failures retain unknown cause','Overlapping syscall durations are not summed as wall or CPU time','No durability or validation change justified by this evidence','No new product execution, no timeout relaxation, no product qualification'],
 'new_product_execution':False}
path=R/'ROOT-COMPLETE-TRACE-READBACK.json';raw=(json.dumps(out,sort_keys=True,indent=2)+'\n').encode();assert not path.exists();path.write_bytes(raw);print(json.dumps({'path':str(path),**pin(raw),'passed':True}))
