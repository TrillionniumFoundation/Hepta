from pathlib import Path
import hashlib,json,re,tarfile,io
B=Path(__file__).parent;O=B/'originals-69'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def git(kind,raw):return hashlib.sha1(kind+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def tree(rows):
 root={}
 for r in rows:
  p=Path(r['path']);assert not p.is_absolute() and '..' not in p.parts
  d=root
  for c in p.parts[:-1]:d=d.setdefault(c,{})
  assert p.name not in d and r['git_mode'] in ['100644','100755'] and r['mode']==int(r['git_mode'],8)&0o777
  d[p.name]=(r['git_mode'],r['git_blob'])
 def fold(d):
  xs=[]
  for k,v in d.items():
   if isinstance(v,dict):xs.append((k+'/',b'40000 '+k.encode()+b'\0'+bytes.fromhex(fold(v))))
   else:xs.append((k,v[0].encode()+b' '+k.encode()+b'\0'+bytes.fromhex(v[1])))
  return git(b'tree',b''.join(v for _,v in sorted(xs,key=lambda x:x[0].encode())))
 return fold(root)
def ids(raw,n):
 s=raw.decode();rs=re.findall(r'^test_[^\n]*? \(([^\n]+)\) \.\.\. (.+)$',s,re.M)
 assert len(rs)==len({x[0] for x in rs})==n and all(x[1]=='ok' for x in rs)
 ns=re.findall(r'^Ran (\d+) tests in ([0-9.]+)s$',s,re.M);assert len(ns)==1 and int(ns[0][0])==n and s.endswith('\nOK\n')
 return {'count':n,'distinct':n,'skipped':0,'seconds':float(ns[0][1]),'ids':[x[0] for x in rs]}
manifest=json.loads((B/'MANIFEST.json').read_bytes());assert len(manifest['files'])==69
spec={x['member']:x for x in json.loads((B/'hia-audit-96e358051fdd-runtime-F5-three-source-gates-SPEC-v1.json').read_bytes())}
assert set(spec)=={r['path'] for r in manifest['files']}
for r in manifest['files']:
 raw=(O/r['path']).read_bytes();assert pin(raw)=={k:r[k] for k in ['bytes','sha256']}=={k:spec[r['path']][k] for k in ['bytes','sha256']}
report={'schema':'hepta.audit.F5-three-original-source-workflows-complete-readback.v1','originals':69,'original_bytes':sum(x['bytes'] for x in manifest['files']),'archive':pin((B/'originals.tar.xz').read_bytes()),'workflows':{},'qualification_scope':'Independent original source-control workflows only. No product/native/cold/whole-language qualification. Failed current203 remains failed.'}
head='18fe607db5f0c0b0b1ff950c7115e5d15e282095';parent='2586e821a936bb980fb884f3b0cab641f037eb0c';tr='d7a247203c0a9237d73e170483f6de5a1235ad39';allmaps=[]
for g,n,cap,passed in [('current203',2,600,False),('original393',4,1200,True),('merged180',8,900,True)]:
 b=O/g;d=json.loads((b/'RESULT.json').read_bytes());assert d['passed']==passed and d['all_original_run_blocks_passed'] and d['original_job_budget_seconds']==cap
 assert d['source_head']==head and d['source_tree']==tr and d['source_parent']==parent
 assert not d['current_product_execution_qualified'] and not d['whole_native_stack_qualified'] and not d['github_actions_execution']
 raw=(b/'COMMIT.raw').read_bytes();assert git(b'commit',raw)==head
 headers=raw.split(b'\n\n',1)[0].splitlines();assert [x[7:].decode() for x in headers if x.startswith(b'parent ')]==[parent] and headers[0]==b'tree '+tr.encode()
 assert pin(raw)==d['raw_commit_pin'];assert pin((b/'WORKFLOW.yml').read_bytes())==d['workflow_pin']
 terminal=json.loads(json.loads((b/'TERMINAL.raw.json').read_bytes())['content'][0]['text']);assert terminal['exit_code']==(0 if passed else 1) and terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed'] and not terminal['timed_out']
 owners=[]
 for i,s in enumerate(d['steps']):
  assert s['exit_code']==0 and not s['timed_out']
  for ext,k in [('sh','script'),('stdout','stdout'),('stderr','stderr')]:assert pin((b/f'step-{i:02d}.{ext}').read_bytes())=={j:s[k][j] for j in ['bytes','sha256']}
  owners.append(s['process_ownership'])
 assert len(d['steps'])==n
 owners.extend([d['terminal_process_ownership'],d['terminal_process_ownership_after_source_seal']])
 for x in owners:assert x['complete'] and x['observed_echild'] and not x['live_children_killed'] and not x['remaining_direct_children'] and not x['errors']
 observed=[]
 for stage in (['before','after'] if passed else ['before']):
  raw=(b/f'INPUTS-{stage}.json').read_bytes();m=json.loads(raw);rows=m['files'];assert len(rows)==len({r['path'] for r in rows})==9324 and sum(r['bytes'] for r in rows)==600353343
  assert m['head']==head and m['tree']==tr and tree(rows)==tr
  assert pin(raw)=={k:d[f'source_{stage}'][k] for k in ['bytes','sha256']};observed.append(pin(raw));allmaps.append(raw)
 if passed:assert d['all_source_bytes_modes_head_index_unchanged'] and d['raw_commit_before_after_equal'] and d['elapsed_seconds']<cap
 else:assert not (b/'INPUTS-after.json').exists() and 'source_after' not in d and d['source_after_error'] and d['elapsed_seconds']>=600
 parts=[]
 if g=='current203':parts=[ids((b/'step-01.stdout').read_bytes(),203)]
 elif g=='original393':
  inn=json.loads((b/'inner/result.json').read_bytes());assert inn['passed'] and inn['original_timeout_seconds']==900 and inn['expected_tests']==inn['reported_tests']==393 and inn['elapsed_seconds']<900
  assert not inn['current_product_execution_qualified'] and not inn['physical_current_source_qualified'] and not inn['whole_native_stack_qualified']
  assert inn['all_original_test_modules_byte_identical'] and len(inn['original_selectors'])==47
  for ext in ['stdout','stderr']:assert pin((b/f'inner/tests.{ext}').read_bytes())==inn[ext]
  parts=[ids((b/'step-01.stdout').read_bytes(),8),ids((b/'step-02.stdout').read_bytes(),41),ids((b/'inner/tests.stderr').read_bytes(),393)]
 else:parts=[ids((b/f'step-{i:02d}.stdout').read_bytes(),num) for i,num in zip(range(2,8),[35,51,27,37,11,19])]
 combined=[x for p in parts for x in p['ids']];assert len(combined)==len(set(combined))
 report['workflows'][g]={'passed':passed,'elapsed_seconds':d['elapsed_seconds'],'original_seconds':cap,'blocks':n,'methods':parts,'method_executions':len(combined),'unique_methods':len(set(combined)),'skipped':0,'source_maps_fully_read_and_tree_reconstructed':observed,'terminal_source_seal_complete':passed,'strict_owners':len(owners),'adopted_descendants_reaped':sum(len(x['reaped']) for x in owners),'live_kills':0,'authoritative_job':terminal['job_id'],'actual_python':d['python_identity']['version']}
assert len(allmaps)==5 and len(set(allmaps))==1
report['all_five_full_source_maps_identical']=True
out=B/'COMPLETE-READBACK-REVIEW.json';assert not out.exists();out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(str(out),pin(out.read_bytes()))
print(json.dumps({k:{x:v[x] for x in ['passed','elapsed_seconds','method_executions','skipped','strict_owners','adopted_descendants_reaped']} for k,v in report['workflows'].items()},indent=2))
