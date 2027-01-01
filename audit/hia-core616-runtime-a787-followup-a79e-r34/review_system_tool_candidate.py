from pathlib import Path
import ast,base64,hashlib,json,re,stat,zipfile
R=Path('/tmp/hia-root-current-blockers-a79e-r34')
S=Path('/tmp/hia-core616-root-static-source-r33')
A=Path('/tmp/hia-core-system-tools-a79e-r1')
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
p=json.loads((R/'system-tool-production-original.json').read_bytes())
i=json.loads((R/'system-tool-inventory-original.json').read_bytes())
c=json.loads((R/'system-tool-complete-original.json').read_bytes())
files=p['files']+[i['file'],c['file']]
assert len(files)==len({f['path'] for f in files})==6
for f in files:
    after=f['after_text'].encode();assert pin(after)==f['after']
    if f['before'] is None:
        assert not (S/f['path']).exists() and f['path']=='tests/test_hia_current_root_system_tools.py'
        continue
    before=f['before_text'].encode();assert pin(before)==f['before'] and (S/f['path']).read_bytes()==before
    current=before
    for span in f['spans']:
        a=span['before_text'].encode();b=span['after_text'].encode()
        assert current.count(a)==1;current=current.replace(a,b,1)
    assert current==after
    for span in reversed(f['spans']):
        a=span['before_text'].encode();b=span['after_text'].encode()
        assert current.count(b)==1;current=current.replace(b,a,1)
    assert current==before
    if f['path'].endswith('.py'):ast.parse(after)
view=next(f for f in files if f['path']=='tools/hia_current_release_source_view.py')
def method(source,name):
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='Capture')
    return ast.dump(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
assert all(method(view['before_text'],n)==method(view['after_text'],n) for n in ['read','pinned'])
assert sum(len(f.get('spans',[])) for f in files)==8
raw=(A/'handoff/ORIGINALS.zip').read_bytes()
assert raw==base64.b64decode(p['archive']['base64'],validate=True)
assert pin(raw)=={k:p['archive'][k] for k in ['bytes','sha256','git_blob']}
with zipfile.ZipFile(A/'handoff/ORIGINALS.zip') as z:
    assert z.testzip() is None and len(z.infolist())==p['archive']['member_count']==50
    expected={m['path']:m for m in p['archive']['members']};assert set(z.namelist())==set(expected)
    total=0
    for info in z.infolist():
        b=z.read(info);m=expected[info.filename];assert pin(b)=={k:m[k] for k in ['bytes','sha256','git_blob']}
        mode=info.external_attr>>16;assert stat.S_ISREG(mode) and stat.S_IMODE(mode)==m['zip_mode']
        assert stat.S_IMODE(m['native9']['st_mode'])==m['source_mode'] and m['native9']['st_size']==len(b)
        total+=len(b)
    assert total==p['archive']['uncompressed_bytes']
t=json.loads((A/'unit-r2/TEST_REPORT.json').read_bytes())
assert t['status']=='PASS' and t['tests_run']==116 and t['errors']==t['failures']==0 and t['skips']==[]
assert len(t['ids'])==len(set(t['ids']))==116 and len(t['events'])==232
assert t['events']==[e for name in t['ids'] for e in [{'event':'start','id':name},{'event':'success','id':name}]]
stderr=(A/'unit-r2/stderr.bin').read_text()
assert re.search(r'(?m)^Ran 116 tests in ',stderr) and re.search(r'(?m)^OK\s*$',stderr)
assert json.loads((A/'unit-r2/BEFORE.json').read_bytes())==json.loads((A/'unit-r2/AFTER.json').read_bytes())
unit=json.loads((A/'unit-r2/REPORT.json').read_bytes())
assert unit['status']=='PASS' and unit['returncode']==0 and unit['timed_out'] is False
assert unit['seconds']==180 and unit['cleanup_seconds']==3 and unit['elapsed_seconds']<180
assert unit['ECHILD'] is True and unit['group_absent'] is True and unit['cleanup_errors']==[]
real=json.loads((A/'REAL_REPORT.json').read_bytes());final=json.loads((A/'REAL_FINAL.json').read_bytes())
assert real['status']==final['status']=='PASS_METADATA_ONLY'
assert real['seconds']==180 and real['cleanup_seconds']==3 and real['closure']==[] and real['ECHILD'] is True
assert real['product_executions']==real['tool_executions']==real['system_mutations']==real['security_policy_operations']==0
assert real['tools_before']==real['tools_after']
assert real['original_refusals']==real['default_refusals_after_tool_admission']=={n:"ValueError('bounded private regular file required')" for n in ['git','strace']}
for role,record in real['captures'].items():
    assert record['path']=='/usr/bin/'+role
    origin=record['system_tool_origin'];physical=record['physical']
    assert origin['role']==role and origin['physical']==physical
    assert physical['st_uid']==physical['st_gid']==0 and physical['st_nlink']==2
    assert stat.S_ISREG(physical['st_mode']) and stat.S_IMODE(physical['st_mode'])==0o755
    assert set(origin['parents'])=={'/','/usr','/usr/bin'}
    for row in origin['parents'].values():
        assert row['st_uid']==row['st_gid']==0 and stat.S_ISDIR(row['st_mode']) and stat.S_IMODE(row['st_mode'])==0o755
q=pin((A/'REAL_REPORT.json').read_bytes());assert all(q[k]==final['report'][k] for k in ['bytes','sha256'])
assert c['metadata']['original_selector_count']==220 and c['metadata']['candidate_selector_count']==221
assert c['metadata']['no_budget_edit'] is True and c['metadata']['all_original_selectors_in_original_order'] is True
assert c['metadata']['only_one_run_string_changed'] is True
out={'schema':'hia.system-tool-candidate.independent-root-review.v1','status':'PASS_SOURCE_AND_ORIGINALS_REVIEW','baseline':'616daa53ec42f0e155ece0bd0d0af9f102ffdbbc',
 'files':[{k:f[k] for k in ['path','before','after']} for f in files],'reversible_spans':8,'private_read_and_pinned_AST_unchanged':True,'archive_originals_checked':50,
 'local_tests':{'python':t['python'],'tests':116,'failures':0,'errors':0,'skips':0,'seconds':unit['elapsed_seconds'],'fixture_owner_projection':t['fixture_owner_projection'],'source_files_unchanged':True},
 'actual_machine_read':{'python':real['python'],'status':real['status'],'seconds':final['elapsed_seconds'],'roles':['git','strace'],'private_original_and_default_refusals_preserved':True,'closure':[],'tool_executions':0,'product_executions':0,'system_mutations':0,'security_policy_operations':0},
 'CI_selectors':{'before':220,'after':221,'old_order_unchanged':True,'original_budget_unchanged':True},'official_derived_writers_run':False,'new_complete_source_tree_published':False,'installation_qualified':False}
dest=R/'system-tool-candidate-root-review.json';dest.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':out['status'],'path':str(dest),**pin(dest.read_bytes()),'files':6,'tests':116,'original_members':50}))
