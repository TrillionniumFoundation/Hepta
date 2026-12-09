from pathlib import Path
import hashlib, json, re, stat, tarfile

B = Path('/tmp/hia-F5-current203-ai395-adapter-96e358/collection-v1')
O = B / 'originals-27'
ROG = Path('/tmp/hia-F5-three-source-gates-author-96e358/collection-v1/originals-69')
def strict(raw):
    def pairs(rows):
        out = {}
        for k, v in rows:
            assert k not in out, k
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
def pin(b): return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
def take(row): return {k: row[k] for k in ('bytes', 'sha256')}
def gid(kind, b): return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def owner(row):
    assert row['complete'] and row['observed_echild'] and not row['external_operator_unit_cleanup_required']
    for k in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals', 'reaped'):
        assert row[k] == [], (k, row[k])
def tree_id(rows):
    dirs = {'': []}
    seen = set()
    for row in rows:
        path = row['path']; p = Path(path)
        assert path not in seen and path == p.as_posix() and not p.is_absolute() and '..' not in p.parts
        seen.add(path)
        assert row['git_mode'] in ('100644','100755') and row['mode'] == int(row['git_mode'],8)&0o777
        assert re.fullmatch('[0-9a-f]{40}', row['git_blob']) and re.fullmatch('[0-9a-f]{64}', row['sha256'])
        assert type(row['bytes']) is int and row['bytes'] >= 0
        parent = ''
        for part in p.parts[:-1]:
            nextdir = parent + '/' + part if parent else part
            if nextdir not in dirs:
                dirs[nextdir] = []
                dirs[parent].append((part, '40000', nextdir))
            parent = nextdir
        dirs[parent].append((p.name, row['git_mode'], row['git_blob']))
    hashes = {}
    for dirname in sorted(dirs, key=lambda x:(x.count('/'),len(x)), reverse=True):
        entries = dirs[dirname]
        assert len(entries) == len({r[0] for r in entries})
        body = b''
        for name, mode, target in sorted(entries, key=lambda x:(x[0]+('/' if x[1]=='40000' else '')).encode()):
            ident = hashes[target] if mode=='40000' else target
            body += mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(ident)
        hashes[dirname] = gid('tree',body)
    return hashes['']
def methods(raw):
    s=raw.decode(); rows=re.findall(r'^test_[^\n]*? \(([^\n]+)\) \.\.\. (.+)$',s,re.M)
    assert len(rows)==len({r[0] for r in rows})==203 and all(r[1]=='ok' for r in rows)
    assert len(re.findall(r'^Ran 203 tests in [0-9.]+s$',s,re.M))==1 and s.endswith('\nOK\n')
    assert not re.search(r'^(FAIL|ERROR|skipped)',s,re.M)
    return [r[0] for r in rows]

archive=(B/'originals.tar.xz').read_bytes()
assert pin(archive)=={'bytes':795144,'sha256':'cacc098843f10a3cabc66d66b26867820b91ba869b4113416b9d773c42098385'}
with tarfile.open(B/'originals.tar.xz') as tar:
    members=tar.getmembers()
    assert len(members)==len({x.name for x in members})==28
    assert all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
    bodies={x.name:tar.extractfile(x).read() for x in members}
manifest=strict(bodies['MANIFEST.json'])
assert pin(bodies['MANIFEST.json'])=={'bytes':9488,'sha256':'c4d4b92fb511547ea062bbf64a79538a85874f272268d4533c3a3274cc490bb8'}
assert bodies['MANIFEST.json']==(B/'MANIFEST.json').read_bytes()
assert manifest['original_file_count']==len(manifest['files'])==27
assert len({x['path'] for x in manifest['files']})==27
assert set(bodies)=={x['path'] for x in manifest['files']}|{'MANIFEST.json'}
spec=strict((B/'hia-audit-96e358051fdd-runtime-F5-current203-ai395-evidence-SPEC-v1.json').read_bytes())
assert len(spec)==len({x['member'] for x in spec})==27
spec={x['member']:x for x in spec}
assert set(spec)==set(bodies)-{'MANIFEST.json'}
for row in manifest['files']:
    name=row['path']; raw=bodies[name]
    assert raw==(O/name).read_bytes() and pin(raw)==take(row)==take(spec[name])
    ident=row['original_physical']
    assert len(ident)==7 and stat.S_ISREG(ident[2]) and ident[3]==1 and ident[4]==len(raw)
assert sum(len(bodies[n]) for n in spec)==9637949
collector=strict((B/'RESULT.json').read_bytes())
assert collector['status']=='COMPLETE' and collector['pure_data_only'] and not collector['source_or_product_modified']
assert collector['archive']==pin(archive) and collector['manifest']==pin(bodies['MANIFEST.json'])
assert collector['original_file_count']==27 and collector['archive_member_count']==28 and collector['original_bytes']==9637949
assert collector['wall_seconds']==2.4237316381186247<120 and collector['product_or_git_execution_count']==0
assert collector['full_archive_readback_equal'] and collector['original_evidence_terminal_reread_equal']
for key,name in [('collector','hia-audit-96e358051fdd-runtime-F5-current203-ai395-evidence-collector-v1.py'),('spec','hia-audit-96e358051fdd-runtime-F5-current203-ai395-evidence-SPEC-v1.json')]:
    assert collector[key]==pin((B/name).read_bytes())
def parsed(name):return strict(bodies[name])
def carrier(name):return strict(parsed(name)['content'][0]['text'])

head='18fe607db5f0c0b0b1ff950c7115e5d15e282095'; tree='d7a247203c0a9237d73e170483f6de5a1235ad39'; parent='2586e821a936bb980fb884f3b0cab641f037eb0c'
r=parsed('gate/RESULT.json')
assert pin(bodies['gate/RESULT.json'])=={'bytes':5893,'sha256':'0ecc23e9df379efd489ee8f13ada09758c1457768fd62c8d433011759cbe43a0'}
assert r['passed'] and r['all_original_run_blocks_passed'] and r['all_source_bytes_modes_head_index_unchanged'] and r['raw_commit_before_after_equal']
assert r['elapsed_seconds']==285.8228902351111<r['original_job_budget_seconds']==600
assert (r['source_head'],r['source_tree'],r['source_parent'])==(head,tree,parent)
assert all(r[k] is False for k in ('current_product_execution_qualified','whole_native_stack_qualified','github_actions_execution'))
raw=bodies['gate/COMMIT.raw']; assert gid('commit',raw)==head and pin(raw)==r['raw_commit_pin']
headers=raw.split(b'\n\n',1)[0].splitlines()
assert headers[0]==b'tree '+tree.encode() and [x[7:].decode() for x in headers if x.startswith(b'parent ')]==[parent]
assert bodies['gate/INPUTS-before.json']==bodies['gate/INPUTS-after.json']
for side in ('before','after'):
    raw=bodies['gate/INPUTS-'+side+'.json']; doc=strict(raw);rows=doc['files']
    assert pin(raw)==take(r['source_'+side]) and len(rows)==9324 and sum(x['bytes'] for x in rows)==600353343
    assert doc['head']==head and doc['tree']==tree and tree_id(rows)==tree
source={x['path']:x for x in rows}
workflow=bodies['source/hia-current-caller-sources.yml']
assert pin(workflow)==r['workflow_pin']==take(source['.github/workflows/hia-current-caller-sources.yml'])
assert gid('blob',workflow)==source['.github/workflows/hia-current-caller-sources.yml']['git_blob']
assert b'timeout-minutes: 10\n' in workflow
lines=workflow.decode().splitlines(); scripts=[]
for i,line in enumerate(lines):
    if line.startswith('        run: '):
        rest=line[len('        run: '):]
        if rest!='|': scripts.append((rest+'\n').encode())
        else:
            block=[]
            for nextline in lines[i+1:]:
                if not nextline.startswith('          '):break
                block.append(nextline[10:])
            scripts.append(('\n'.join(block)+'\n').encode())
assert len(r['steps'])==len(scripts)==2
for i,step in enumerate(r['steps']):
    assert step['exit_code']==0 and not step['timed_out'] and step['elapsed_seconds']<step['timeout_seconds']<=600
    owner(step['process_ownership'])
    for suffix,key in [('sh','script'),('stdout','stdout'),('stderr','stderr')]:
        assert pin(bodies[f'gate/step-{i:02d}.{suffix}'])==take(step[key])
    assert bodies[f'gate/step-{i:02d}.sh']==scripts[i]==(ROG/f'current203/step-{i:02d}.sh').read_bytes()
    assert bodies[f'gate/step-{i:02d}.stderr']==b''
owner(r['terminal_process_ownership']);owner(r['terminal_process_ownership_after_source_seal'])
ids=methods(bodies['gate/step-01.stdout']); assert ids==methods((ROG/'current203/step-01.stdout').read_bytes())

e=parsed('environment/PREPARATION.json')
assert e['passed'] and e['errors']==[] and e['identity_returncode']==0 and e['source_and_copy_inventory_unchanged'] and e['new_regular_inodes_disjoint']
assert e['elapsed_seconds']==18.17640703683719<e['preparation_budget_seconds']==900
assert not e['package_installation_executed'] and not e['product_protocols_executed']
owner(e['identity_process_owner']);owner(e['terminal_process_owner'])
envs={}
for label, prefix in [('SOURCE','source'),('PRIVATE','private')]:
    before=bodies[f'environment/{label}-VENV-before.json'];after=bodies[f'environment/{label}-VENV-after.json']
    assert before==after and pin(before)==e[prefix+'_before']==e[prefix+'_after']
    envs[label]=strict(before);assert len(envs[label])==2388
assert bodies['environment/SOURCE-VENV-before.json']==bodies['environment/ORIGINAL-VENV-EXPECTED.json']
sem=lambda doc:{n:{k:v for k,v in row.items() if k!='physical'} for n,row in doc.items()}
assert sem(envs['SOURCE'])==sem(envs['PRIVATE'])
inodes={}
for label,doc in envs.items():
    actual=[]
    for name,row in doc.items():
        if row['kind']=='regular':
            p=row['physical'];assert stat.S_ISREG(p[2]) and p[3]==1 and p[4]==row['bytes'] and stat.S_IMODE(p[2])==row['mode']
            actual.append(tuple(p[:2]))
    assert len(actual)==len(set(actual))==2088
    inodes[label]=set(actual)
assert inodes['SOURCE'].isdisjoint(inodes['PRIVATE'])
identity=parsed('environment/environment.stdout')
assert bodies['environment/environment.stderr']==b'' and identity==e['actual_python']
assert identity['version'].startswith('3.14.4 ') and identity['dependencies']=={'jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3','z3-solver':'4.15.4.0'}
assert r['python_identity']['executable']==identity['executable'] and r['python_identity']['version']==identity['version']
assert all(identity['dependencies'][k]==v for k,v in r['python_identity']['dependencies'].items())
authority={}
for scope,job,request in [('gate','1a258ebcbed-e37d-1fff0','protocol/GATE-REQUEST.json'),('environment','1a258e9b94e-e37d-1ffb0','protocol/ENVIRONMENT-PREPARATION-REQUEST.json')]:
    launch=carrier(scope+'/LAUNCH.raw.json');terminal=carrier(scope+'/TERMINAL.raw.json');req=parsed(request)
    j=launch['job'];assert j['id']==terminal['job_id']==job and launch['reused'] is False and launch['launch']['ok']
    assert j['host']==req['host']=='ai395' and j['launch_state']=='launched'
    for k in ('args','cwd','executable','idempotency_key'):assert j[k]==req[k]
    assert type(j['request_fingerprint']) is int
    assert terminal['state']=='succeeded' and terminal['exit_code']==0 and terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
    assert all(terminal[k] is False for k in ('automatic_retry','cancelled','timed_out'))
    assert all(x is None for x in terminal['log_errors'].values()) and not any(terminal['log_truncated'].values())
    authority[scope]={'job':job,'request_digest':j['request_digest']}
req=parsed('protocol/GATE-REQUEST.json')
assert req['timeout_seconds']==720 and req['memory_max_bytes']==17179869184 and req['nice']==5 and 'cpu_quota_percent' not in req
assert authority['gate']['request_digest']=='04e667d26e482dbf55972dd87b56949130a53175bdb4c768821d7d9aacd975ca'
report={'schema':'hepta.audit.root-F5-current203-AI-complete.v1','passed_data_review':True,
 'archive':pin(archive),'manifest':pin(bodies['MANIFEST.json']),'original_file_count':27,'original_bytes':9637949,
 'all_original_bodies_and_archive_members_read':True,'complete_source_maps_before_after_equal':True,
 'both_full_source_maps_independently_reconstruct_tree':tree,'source_files':9324,'source_bytes':600353343,
 'actual_raw_commit':head,'sole_parent':parent,'two_scripts_equal_original_workflow_and_ROG':True,
 'ordered_method_ids_equal_ROG':True,'method_executions':203,'unique_methods':203,'skips':0,
 'actual_gate_seconds':r['elapsed_seconds'],'original_gate_seconds':600,'gate_supervisor_seconds':720,
 'strict_gate_owners':4,'strict_environment_preparation_owners':2,'full_preparation_venv_inventories_read':4,
 'venv_entries_per_inventory':2388,'regular_files_per_inventory':2088,'old_private_regular_inodes_disjoint':True,
 'actual_python':identity,'authority':authority,'new_product_or_native_execution':False,
 'limitations':['Complete 600353343 source body bytes not downloaded; full source inventories were read.',
 'Full venv inventory equality is preparation evidence; actual gate records Python version and dependency identities only.',
 'Earlier ROG 600-second failure retained; changing host and Python is not a controlled performance-cause experiment.',
 'Source-control gate success does not qualify all native products, runtime, platforms or whole-language selfhost.']}
out=B/'ROOT-COMPLETE-READBACK.json';raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();assert not out.exists();out.write_bytes(raw)
print(json.dumps({'path':str(out),**pin(raw),'passed':True}))
