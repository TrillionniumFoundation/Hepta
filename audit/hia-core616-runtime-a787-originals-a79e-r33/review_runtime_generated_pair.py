from pathlib import Path, PurePosixPath
import ast
import base64
import hashlib
import json
import re
import zipfile

ROOT = Path('/tmp/hia-root-current-blockers-a79e-r33')
ORIGINAL = ROOT/'runtime-generated-originals'
RUN = ORIGINAL/'source-pair-generation'
CORE = '616daa53ec42f0e155ece0bd0d0af9f102ffdbbc'
CORE_TREE = 'dbfe82ff7ffb87d2704f807741636a75695217ee'
SEED = 'aee6d010728ff90bca162b042bac357a3e1e6d80'
SEED_TREE = '04642f979549af3774a5a411c04cbe136b3d3ebe'


def load(name):
    return json.loads((RUN/name).read_bytes())


def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}


def check_pin(b, p):
    v=pin(b)
    assert all(v[k]==p[k] for k in p if k in v)


def tree(rows):
    top={}
    for path,value in rows.items():
        parts=path.split('/');node=top
        for part in parts[:-1]:node=node.setdefault(part,{})
        assert parts[-1] not in node
        node[parts[-1]]=value
    def rec(node):
        out=[]
        for name,value in node.items():
            leaf='git_blob' in value
            if leaf:
                mode=value['mode'];digest=value.get('actual_git_blob',value['git_blob'])
            else:mode='40000';digest=rec(value)
            out.append((name.encode()+(b'' if leaf else b'/'),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw=b''.join(v for _,v in sorted(out))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return rec(top)


report=load('REPORT.json');publication=load('PUBLICATION.json')
assert report['status']=='PASS_PROSPECTIVE_PUBLIC_SOURCE_GENERATION'
assert report['input_runtime']==publication['generation_parent']==SEED
assert report['core_commit']==publication['core_commit']==CORE
assert report['core_tree']==publication['core_tree']==CORE_TREE
assert report['owner_seconds']==180 and report['cleanup_seconds']==3 and report['whole_seconds']==570
assert report['elapsed_seconds']<=570 and report['closure']==[] and report['error'] is None
assert report['native_or_mcp_qualified'] is False and publication['source_generation_only'] is True
assert len(report['owners'])==3
owner_summaries=[]
for o in report['owners']:
    assert o['returncode']==0 and o['error'] is None and o['interrupted'] is False
    assert o['leader_reaped'] is True and o['observed_echild'] is True and o['group_remaining'] is False
    assert o['elapsed_seconds']<183
    owner=o['owner'];receipt=load(owner['receipt']);request=load(owner['request'])
    check_pin((RUN/owner['receipt']).read_bytes(),owner['receipt_pin'])
    check_pin((RUN/owner['request']).read_bytes(),owner['request_pin'])
    assert receipt['request_sha256']==pin((RUN/owner['request']).read_bytes())['sha256']
    assert receipt['status']=='OWNED_FORMAL_STEP_COMPLETED' and receipt['returncode']==0
    assert receipt['timed_out'] is False and receipt['owner_error'] is None
    assert receipt['cleanup_seconds']==request['cleanup_seconds']==3
    assert 0 < (request['deadline_ns']-request['started_ns'])/1e9 <= 180
    c=receipt['cleanup'];assert c['complete'] is True and c['observed_echild'] is True
    assert c['errors']==c['remaining_direct_children']==[] and c['deadline_exceeded'] is False
    owner_summaries.append({'name':o['name'],'seconds':o['elapsed_seconds'],'returncode':0,'ECHILD':True})

command_summaries=[]
for p in sorted((RUN/'commands').glob('*/COMMAND.json')):
    c=json.loads(p.read_bytes())
    assert c['returncode']==0 and c['timed_out'] is False
    assert c['maximum_seconds'] in (20,45,90,180)
    for stream in ('stdout','stderr'):check_pin((p.parent/stream).read_bytes(),c[stream])
    command_summaries.append({'label':p.parent.name,'seconds':c['elapsed_seconds'],'maximum_seconds':c['maximum_seconds']})
assert len(command_summaries)==27
driver=(ROOT/'runtime-successor-generation/after/.github/scripts/hia_cloud_source_pair.py').read_text()
counts=None
for n in ast.parse(driver).body:
    if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CONTROL_COUNTS' for t in n.targets):counts=ast.literal_eval(n.value)
assert counts and len(counts)==10
natural_counts={}
for label,count in counts.items():
    text=(RUN/'commands'/label/'stderr').read_text()
    observed=[int(n) for n in re.findall(r'(?m)^Ran ([0-9]+) tests? in ',text)]
    assert observed and observed[-1]==count and re.search(r'(?m)^OK\s*$',text)
    assert 'skipped=' not in text and not re.search(r'(?m)^FAILED',text)
    natural_counts[label]=observed

core_before=load('CORE_BEFORE.json');core_after=load('CORE_AFTER.json')
assert core_before==core_after and len(core_before)==7452 and tree(core_before)==CORE_TREE
expected_core=json.loads(Path('/tmp/hia-core-cost-r34/declarations-r3/COMBINED_PRODUCT_ROWS.json').read_bytes())
assert set(expected_core)==set(core_before)
for name,expected in expected_core.items():
    assert all(core_before[name][k]==expected[k] for k in ('bytes','sha256','git_blob','mode'))
    assert core_before[name]['actual_git_blob']==expected['git_blob']
before=load('RUNTIME_BEFORE.json');generated=load('RUNTIME_GENERATED.json');after=load('RUNTIME_AFTER.json')
assert generated==after and len(before)==len(after)==12530 and set(before)==set(after)
expected_runtime=json.loads((ROOT/'runtime-generation-seed-complete-git-inventory.json').read_bytes())['files']
assert set(before)==set(expected_runtime) and tree(before)==SEED_TREE
for name,expected in expected_runtime.items():
    assert before[name]['mode']==expected['mode'] and before[name]['actual_git_blob']==before[name]['git_blob']==expected['git_blob']
    for k in ('bytes','sha256'):
        if k in expected:assert before[name][k]==expected[k]
check_pin((RUN/'RUNTIME_BEFORE.json').read_bytes(),publication['before_rows'])
check_pin((RUN/'RUNTIME_GENERATED.json').read_bytes(),publication['after_rows'])
rows={r['path']:r for r in publication['files']}
physical_changes={n for n in before if before[n]!=after[n]}
byte_changes={n for n in before if before[n]['actual_git_blob']!=after[n]['actual_git_blob'] or before[n]['mode']!=after[n]['mode']}
assert set(rows)==physical_changes and len(rows)==report['publication_file_count']==20
assert physical_changes<=set(report['allowed_output_paths']) and len(byte_changes)==19
assert physical_changes-byte_changes=={'hia/native/README.md'}
payload_zip=RUN/'PUBLICATION_PAYLOAD.zip';check_pin(payload_zip.read_bytes(),report['publication_payload'])
payload={}
with zipfile.ZipFile(payload_zip) as z:
    assert z.testzip() is None and len(z.infolist())==21
    assert z.read('PUBLICATION.json')==(RUN/'PUBLICATION.json').read_bytes()
    assert set(z.namelist())=={'PUBLICATION.json'}|{'payload/'+name for name in rows}
    for name,row in rows.items():
        data=z.read('payload/'+name);check_pin(data,row['after'])
        assert row['mode']==before[name]['mode']==after[name]['mode']=='100644'
        assert all(row['before'][k]==before[name][k] for k in ('bytes','sha256','git_blob'))
        assert row['after']['git_blob']==after[name]['actual_git_blob']
        assert all(row['after'][k]==after[name][k] for k in ('bytes','sha256'))
        payload[name]=data
projection=load('PIN_PROJECTIONS.json');assert len(projection)==13
for p in projection:
    raw_before=base64.b64decode(p['before_base64'],validate=True)
    raw_after=base64.b64decode(p['after_base64'],validate=True)
    check_pin(raw_before,p['before']);check_pin(raw_after,p['after'])
    assert pin(raw_before)['git_blob']==before[p['path']]['actual_git_blob']
    assert raw_after==payload[p['path']]
pair=json.loads(payload['config/hia-source-pair.json'])
release=json.loads(payload['deploy/contracts/hia-release-pair.json'])
formal=json.loads(payload['deploy/contracts/hia-release-formal.json'])
assert pair['hepta_source_sha']==release['core']['commit']==formal['core_commit']==CORE
assert release['core']['tree']==CORE_TREE
assert pair['production_activated'] is False and formal['receipt_authorizes_execution'] is False
assert formal['full_language_formally_proved'] is False
assert pair['default_worker_installation']==json.loads((RUN/'commands/default-worker-observation/stdout').read_bytes())
assert pair['language_registry_sha256']==core_before['docs/HIA_LANGUAGE_REGISTRY.json']['sha256']
assert pair['selfhost_support_sha256']==core_before['docs/HIA_SELFHOST_CORE_SUPPORT.json']['sha256']
assert all(formal['workflow'][k]==core_before[formal['workflow']['path']][k] for k in ('bytes','sha256'))
assert pin(payload['tests/hia_arm64_subject_export.py'])['git_blob']=='3dddf36a55636d1c88428a6398f4fb0b6c1ab3d6'
assert pin(payload['tests/hia_arm64_github_qualification.py'])['git_blob']=='fa2bd83f3f08f4f59d1043e14fdc937d2d7750b6'

child_tree=tree(after)
destination=ROOT/'runtime-generated-publication-payload'
destination.mkdir(exist_ok=True,mode=0o700)
for name,data in payload.items():
    assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
    p=destination/name;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert p.read_bytes()==data
    else:p.write_bytes(data)
review={'schema':'hia.runtime.generated-source-pair.root-review.v1','status':'PASS_ORIGINALS_REVIEW',
        'generation_run':53171837760,'attempt':1,'generation_seed':SEED,'seed_tree':SEED_TREE,
        'core_commit':CORE,'core_tree':CORE_TREE,'expected_generated_runtime_tree':child_tree,
        'original_owner_seconds':180,'original_cleanup_seconds':3,'original_whole_seconds':570,
        'actual_whole_seconds':report['elapsed_seconds'],'owners':owner_summaries,
        'original_commands':command_summaries,'natural_control_counts':natural_counts,
        'outer_control_tests':sum(counts.values()),'complete_core_files':7452,'complete_runtime_files':12530,
        'explicit_projection_files':13,'regenerated_physical_paths':20,'actual_Git_leaf_changes':19,
        'same_byte_regenerated_path':'hia/native/README.md','publication_files':publication['files'],
        'full_source_closure':True,'whole_source_tree_reconstructed':True,'generator_rerun_by_review':False,
        'product_qualification_inherited':False,'native_or_MCP_product_qualification_by_generation':False}
out=ROOT/'runtime-generated-pair-root-review.json';out.write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':review['status'],'path':str(out),**pin(out.read_bytes()),'runtime_tree':child_tree,
                  'original_commands':27,'outer_control_tests':sum(counts.values()),'actual_Git_leaf_changes':19}))
