from pathlib import Path, PurePosixPath
import hashlib, io, json, re, tarfile

B = Path('/tmp/hia-F5-three-source-gates-author-96e358/collection-v1')
O = B / 'originals-69'
A = Path('/tmp/hia-F5-current203-ai395-adapter-96e358/gate-terminal-v1')
HEAD = '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
TREE = 'd7a247203c0a9237d73e170483f6de5a1235ad39'
PARENT = '2586e821a936bb980fb884f3b0cab641f037eb0c'

def pin(b):
    return dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())

def pinned(b, p):
    assert pin(b) == {k:p[k] for k in ('bytes','sha256')}

def git(kind, b):
    return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()

def unwrap(b):
    d=json.loads(b)
    assert not d.get('isError')
    return json.loads(d['content'][0]['text'])

def tree(rows):
    d={}
    for r in rows:
        path=PurePosixPath(r['path'])
        assert not path.is_absolute() and '..' not in path.parts
        node=d
        for p in path.parts[:-1]:
            node=node.setdefault(p,{})
            assert isinstance(node,dict)
        assert path.name not in node
        assert r['git_mode'] in ('100644','100755')
        assert r['mode']==int(r['git_mode'],8)&0o777
        node[path.name]=(r['git_mode'],r['git_blob'])
    def fold(node):
        entries=[]
        for name,val in node.items():
            directory=isinstance(val,dict)
            mode='40000' if directory else val[0]
            sha=fold(val) if directory else val[1]
            entries.append(((name+('/' if directory else '')).encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        return git('tree', b''.join(body for _,body in sorted(entries)))
    return fold(d)

def methods(b,n):
    s=b.decode('utf-8')
    lines=re.findall(r'^test_[^\n]*? \(([^\n]+)\) \.\.\. (.+)$',s,re.M)
    assert len(lines)==n==len({r[0] for r in lines}) and all(r[1]=='ok' for r in lines)
    totals=re.findall(r'^Ran (\d+) tests in ([0-9.]+)s$',s,re.M)
    assert len(totals)==1 and int(totals[0][0])==n and s.endswith('\nOK\n')
    return [r[0] for r in lines]

def owner(o):
    assert o['complete'] and o['observed_echild'] and o['cleanup_budget_seconds']==3
    for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'):
        assert not o[k]
    assert not o['external_operator_unit_cleanup_required']
    return len(o['reaped'])

archive=(B/'originals.tar.xz').read_bytes()
assert pin(archive)=={'bytes':932336,'sha256':'8bada4161028330478b804f83f5b536a80cca38bdc3c996636ccda8d58240752'}
raw_manifest=(B/'MANIFEST.json').read_bytes()
assert pin(raw_manifest)=={'bytes':23017,'sha256':'60b1976cb53e29d4d11f3345a664b032ef9c1f864ac1d6e98e61c97a3db68dbe'}
manifest=json.loads(raw_manifest)
catalog={r['path']:r for r in manifest['files']}
assert len(catalog)==len(manifest['files'])==69
assert sum(r['bytes'] for r in catalog.values())==manifest['original_bytes']==27096252
payload={}
with tarfile.open(fileobj=io.BytesIO(archive),mode='r:xz') as tf:
    ms=tf.getmembers()
    assert len(ms)==70==len({m.name for m in ms})
    assert set(m.name for m in ms)==set(catalog)|{'MANIFEST.json'}
    for m in ms:
        assert m.isfile() and not m.issym() and not m.islnk()
        b=tf.extractfile(m).read()
        assert b==(O/m.name).read_bytes() and len(b)==m.size
        if m.name=='MANIFEST.json':assert b==raw_manifest
        else:pinned(b,catalog[m.name]);payload[m.name]=b
spec=json.loads((B/'hia-audit-96e358051fdd-runtime-F5-three-source-gates-SPEC-v1.json').read_bytes())
assert len(spec)==69 and {r['member'] for r in spec}==set(payload)
for r in spec:pinned(payload[r['member']],r)
collection=json.loads((B/'RESULT.json').read_bytes())
assert collection['status']=='COMPLETE' and collection['pure_data_only']
assert collection['product_or_git_execution_count']==0 and not collection['source_or_product_modified']
assert collection['original_evidence_terminal_reread_equal'] and collection['full_archive_readback_equal']
pinned(archive,collection['archive']);pinned(raw_manifest,collection['manifest'])

gate_results={};maps=[];all_ids={};owner_count=0
expected=[('current203',2,600,720,False,'1a258c99023-e37d-1fb99','9b9fbdfb5ef35fbd7e2387337ace9f48c91607d7f78ee7c778f8eafe3c0f09f6'),('original393',4,1200,1320,True,'1a258d54524-e37d-1fd29','0370618b7111d19cb72439bc03b9f496d7d1651b5f7d8ea93169649d44e40461'),('merged180',8,900,1020,True,'1a258decbb7-e37d-1fe64','0d6fffb9b4bb80b579fadf7cf6ede6e5cb0bd9737187160dd2c6b95f78d42c99')]
for name,n,cap,hcap,passed,jid,digest in expected:
    def data(s):return payload[name+'/'+s]
    r=json.loads(data('RESULT.json'));q=json.loads(data('REQUEST.json'))
    launch=unwrap(data('LAUNCH.raw.json'));term=unwrap(data('TERMINAL.raw.json'))
    assert launch['job']['id']==term['job_id']==jid and launch['job']['request_digest']==digest and not launch['reused']
    for k in ('host','executable','args','cwd','idempotency_key'):assert q[k]==launch['job'][k]
    assert q['host']=='rog' and q['timeout_seconds']==hcap and q['memory_max_bytes']==17179869184 and q['nice']==5
    assert term['state']==('succeeded' if passed else 'failed') and term['exit_code']==(0 if passed else 1)
    assert term['output_complete'] and term['output_durable'] and term['terminal_publication_confirmed'] and not term['timed_out']
    assert r['passed']==passed and r['all_original_run_blocks_passed'] and r['original_job_budget_seconds']==cap
    assert (r['source_head'],r['source_tree'],r['source_parent'])==(HEAD,TREE,PARENT)
    assert not r['current_product_execution_qualified'] and not r['whole_native_stack_qualified'] and not r['github_actions_execution']
    raw=data('COMMIT.raw');pinned(raw,r['raw_commit_pin']);assert git('commit',raw)==HEAD
    hdr=raw.split(b'\n\n',1)[0].splitlines()
    assert hdr[0]==('tree '+TREE).encode() and [x[7:].decode() for x in hdr if x.startswith(b'parent ')]==[PARENT]
    workflow=data('WORKFLOW.yml');pinned(workflow,r['workflow_pin'])
    observed_maps=[]
    for phase in (('before','after') if passed else ('before',)):
        b=data('INPUTS-'+phase+'.json');pinned(b,r['source_'+phase]);m=json.loads(b)
        assert m['head']==HEAD and m['tree']==TREE
        assert len(m['files'])==len({x['path'] for x in m['files']})==9324
        assert sum(x['bytes'] for x in m['files'])==600353343 and tree(m['files'])==TREE
        row=next(x for x in m['files'] if x['path']==r['workflow'])
        pinned(workflow,row);assert git('blob',workflow)==row['git_blob']
        maps.append(b);observed_maps.append(pin(b))
    if passed:
        assert r['elapsed_seconds']<cap and r['all_source_bytes_modes_head_index_unchanged'] and r['raw_commit_before_after_equal']
    else:
        assert r['elapsed_seconds']>=cap and 'source_after' not in r and r['source_after_error']
        assert name+'/INPUTS-after.json' not in payload
    assert len(r['steps'])==n
    owners=[]
    for i,s in enumerate(r['steps']):
        assert s['exit_code']==0 and not s['timed_out']
        for ext,field in [('sh','script'),('stdout','stdout'),('stderr','stderr')]:pinned(data(f'step-{i:02d}.{ext}'),s[field])
        owners.append(s['process_ownership'])
    owners.extend([r['terminal_process_ownership'],r['terminal_process_ownership_after_source_seal']])
    reaped=sum(owner(x) for x in owners);owner_count+=len(owners)
    if name=='current203':ids=methods(data('step-01.stdout'),203)
    elif name=='original393':
        inner=json.loads(data('inner/result.json'))
        assert inner['passed'] and inner['original_timeout_seconds']==900 and inner['elapsed_seconds']<900
        assert inner['expected_tests']==inner['reported_tests']==393 and len(inner['original_selectors'])==47
        assert inner['all_original_test_modules_byte_identical']
        for flag in ('current_product_execution_qualified','physical_current_source_qualified','whole_native_stack_qualified'):assert not inner[flag]
        for ext in ('stdout','stderr'):pinned(data('inner/tests.'+ext),inner[ext])
        ids=methods(data('step-01.stdout'),8)+methods(data('step-02.stdout'),41)+methods(data('inner/tests.stderr'),393)
    else:ids=sum((methods(data(f'step-{i:02d}.stdout'),count) for i,count in zip(range(2,8),(35,51,27,37,11,19))),[])
    assert len(ids)==len(set(ids));all_ids[name]=ids
    gate_results[name]={'actual_passed':passed,'whole_workflow_seconds':r['elapsed_seconds'],'original_seconds':cap,'supervisor_seconds':hcap,'executions':len(ids),'unique_methods':len(set(ids)),'skipped':0,'strict_owners':len(owners),'reaped_descendants':reaped,'full_source_maps_read':len(observed_maps),'terminal_source_seal_complete':passed,'job_id':jid,'request_digest':digest,'result':pin(data('RESULT.json'))}
assert len(maps)==5 and len(set(maps))==1 and owner_count==20

araw=(A/'RESULT.json').read_bytes();a=json.loads(araw)
assert a['passed'] and a['all_original_run_blocks_passed'] and a['elapsed_seconds']<a['original_job_budget_seconds']==600
assert a['all_source_bytes_modes_head_index_unchanged'] and a['raw_commit_before_after_equal']
assert (a['source_head'],a['source_tree'],a['source_parent'])==(HEAD,TREE,PARENT)
assert not a['whole_native_stack_qualified'] and not a['current_product_execution_qualified']
assert a['source_before']==a['source_after'] and {k:a['source_before'][k] for k in ('bytes','sha256')}==pin(maps[0])
assert a['python_identity']['version'].startswith('3.14.4 ')
assert len(a['steps'])==2
for i,s in enumerate(a['steps']):
    assert s['exit_code']==0 and not s['timed_out']
    for ext,k in [('sh','script'),('stdout','stdout'),('stderr','stderr')]:pinned((A/f'step-{i:02d}.{ext}').read_bytes(),s[k])
    assert (A/f'step-{i:02d}.sh').read_bytes()==payload[f'current203/step-{i:02d}.sh']
    assert owner(s['process_ownership'])==0
assert owner(a['terminal_process_ownership'])==owner(a['terminal_process_ownership_after_source_seal'])==0
pinned((A/'COMMIT.raw').read_bytes(),a['raw_commit_pin'])
assert (A/'COMMIT.raw').read_bytes()==payload['current203/COMMIT.raw']
assert methods((A/'step-01.stdout').read_bytes(),203)==all_ids['current203']
report={'schema':'hepta.audit.root.F5-three-source-workflows-complete-and-AI203-logs.v1','status':'PASS_DATA_REVIEW','archive':pin(archive),'all_70_tar_members_and_all_69_original_local_bodies_read':True,'original_bytes':27096252,'complete_maps_reconstructed_to_published_tree':5,'source_head':HEAD,'source_tree':TREE,'workflow_gates':gate_results,'AI203':{'passed':True,'original_seconds':600,'whole_workflow_seconds':a['elapsed_seconds'],'unique_methods':203,'skipped':0,'ordered_method_ids_and_original_two_scripts_equal_to_ROG':True,'strict_owners':4,'result':pin(araw),'complete_source_maps_locally_read':False,'scope':'Full result, all script/stdout/stderr and raw commit read. Before/after source pin matches full ROG map; AI full map body awaits collector.'},'scope_limits':['Source workflows do not qualify native18, default distribution, runtime release or whole language.','ROG203 failed terminal seal is retained. AI host and Python patch differ; no single-variable causal attribution.','Source maps contain all path/size/hash/mode/blob records; this reader did not read all 600353343 source body bytes.']}
out=B/'ROOT-COMPLETE-READBACK.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'path':str(out),**pin(out.read_bytes()),'status':report['status'],'gate_results':gate_results},ensure_ascii=False))
