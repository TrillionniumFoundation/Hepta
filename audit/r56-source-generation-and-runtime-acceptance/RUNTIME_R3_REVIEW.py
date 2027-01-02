#!/usr/bin/env python3
"""Read Runtime R3 originals, byte patches and trees; execute no project code."""
import ast, base64, collections, hashlib, io, json, re, time, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=Path('/tmp/hia-runtime-operator-matrix-r70')
START=time.monotonic()
def require(ok,label):
    if not ok: raise ValueError(label)
def git(kind,raw):
    return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(raw):
    return dict(bytes=len(raw),git_blob=git('blob',raw),sha256=hashlib.sha256(raw).hexdigest())
def match(raw,p,label):
    actual=pin(raw)
    require(all(actual[k]==p[k] for k in actual),label)
    return actual
def read(path,oid,sha,size):
    raw=path.read_bytes(); match(raw,dict(git_blob=oid,sha256=sha,bytes=size),str(path))
    return raw,json.loads(raw)
sr,s=read(SOURCE/'SOURCE_CANDIDATE_R3.json','185149621ae3c3e81d995943c46fe37261df965f','336cdd584cec1f010c707be8a2426897410d43336c7750e2f975e7ccb11cc396',999454)
hr,h=read(SOURCE/'COMPLETE_HANDOFF_R3.json','7f7f6a06dff4d29dc5744fb45ba7f81ebfc7eab8','dc2936d5a291852fa701534855c58d65c55de82a7b5d2a557b6a18e18733ae98',859526)
pr,peer=read(Path('/tmp/hia-runtime-r3-core-peer-a79e-r1/PEER_REVIEW.json'),'e2ac0db569dbdd248f9250c0d90294385056fbae','877af71d5142c5bba1118f2f6e33d68d836fe059ef9327c4cbc7ef558b790d07',44913)
br=(HERE/'RUNTIME_R3_API_BINDING.json').read_bytes(); b=json.loads(br); actual=b['binding']
require(actual['commit']==s['metadata']['base_runtime']=='b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b','actual base commit')
require(actual['root_tree']==s['metadata']['base_tree']=='4bb55b6fd915395247ab14ab4fb01ada6c7f32cf','actual base tree')
require((actual['before_files'],actual['before_bytes'],actual['after_files'],actual['after_bytes'])==(12533,496997881,12535,497111600),'complete counts')
require(len(actual['complete_subtrees'])==20 and len(s['files'])==9,'complete source domains')
direct={row['path']:row for row in b['direct_trees']}
leaves={prefix+'/'+row['path']:row for prefix,t in direct.items() if prefix for row in t['tree'] if row['type']=='blob'}
changes=[]; spans=0
for f in s['files']:
    path=f['path']; before=(f['before_utf8'] or '').encode(); after=f['after_utf8'].encode()
    match(after,f['after'],'after '+path)
    if f['before'] is None: require(path not in leaves and before==b'','new absent '+path)
    else:
        match(before,f['before'],'before '+path); row=leaves[path]
        require(row['sha']==f['before']['git_blob'] and row['size']==len(before) and row['mode']==f['mode'],'actual preimage '+path)
    current=before
    for x in f['reversible_spans']:
        match(current,x['input'],'span input '+path)
        old,new,offset=x['before_utf8'].encode(),x['after_utf8'].encode(),x['offset']
        require(current[offset:offset+len(old)]==old,'span preimage '+path)
        current=current[:offset]+new+current[offset+len(old):]
        match(current,x['output'],'span output '+path); spans+=1
    require(current==after,'full forward '+path)
    for x in reversed(f['reversible_spans']):
        old,new,offset=x['before_utf8'].encode(),x['after_utf8'].encode(),x['offset']
        require(current[offset:offset+len(new)]==new,'reverse preimage '+path)
        current=current[:offset]+old+current[offset+len(new):]
    require(current==before,'full reverse '+path)
    require((SOURCE/'candidate'/path).read_bytes()==after,'local final leaf '+path)
    changes.append(dict(path=path,before=f['before'],after=f['after'],spans=len(f['reversible_spans'])))
require(spans==27,'all 27 spans')
def treebytes(rows):
    rows=sorted(rows,key=lambda row:(row['path']+('/' if row['type']=='tree' else '')).encode())
    return b''.join((row['mode'].lstrip('0')+' '+row['path']).encode()+b'\0'+bytes.fromhex(row['sha']) for row in rows)
trees=[]; newtrees={}
for p in s['tree_proposal']['raw_trees']:
    prefix=p['path']; api=direct[prefix]
    before=base64.b64decode(p['before_raw_base64'],validate=True); after=base64.b64decode(p['after_raw_base64'],validate=True)
    require(treebytes(api['tree'])==before and git('tree',before)==p['before']==api['sha'],'original raw tree '+prefix)
    rows={r['path']:dict(r) for r in api['tree']}
    if prefix:
        for f in s['files']:
            parent,name=f['path'].rsplit('/',1)
            if parent==prefix: rows[name]=dict(path=name,mode=f['mode'],type='blob',sha=f['after']['git_blob'])
    else:
        for name,sha in newtrees.items(): rows[name]['sha']=sha
    require(treebytes(rows.values())==after and git('tree',after)==p['after'],'proposed raw tree '+prefix)
    if prefix: newtrees[prefix]=p['after']
    trees.append(dict(path=prefix,before=p['before'],after=p['after'],before_entries=len(api['tree']),after_entries=len(rows)))
require(trees[-1]['after']=='2cfe3d87270907dbc1d2e3ed44b820f7ff8f8994','proposed root')
def defs(text):
    result={}
    def visit(node,prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                name=prefix+child.name
                if not isinstance(child,ast.ClassDef): result[name]=ast.dump(child,include_attributes=False)
                visit(child,name+'.')
            else: visit(child,prefix)
    visit(ast.parse(text),''); return result
asts=[]
for d in s['ast']:
    f=next(f for f in s['files'] if f['path']==d['path']); before,after=defs(f['before_utf8']),defs(f['after_utf8'])
    found=dict(preserved=sorted(k for k in before.keys()&after.keys() if before[k]==after[k]),changed=sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]),added=sorted(after.keys()-before.keys()),removed=sorted(before.keys()-after.keys()))
    for k,v in found.items(): require(v==sorted(d[k]),'AST '+k+' '+f['path'])
    asts.append(dict(path=f['path'],**found))
methods={}
for f in s['files']:
    if f['path'].startswith('tests/'):
        before,after=defs(f['before_utf8'] or ''),defs(f['after_utf8'])
        old={k:v for k,v in before.items() if k.rsplit('.',1)[-1].startswith('test_')}
        new={k:v for k,v in after.items() if k.rsplit('.',1)[-1].startswith('test_')}
        require(all(new.get(k)==v for k,v in old.items()),'old test AST '+f['path'])
        methods[f['path']]=dict(old_count=len(old),new_count=len(new),names=sorted(new))
require([methods[p]['new_count'] for p in ('tests/test_hia_operator_release_package.py','tests/test_private_release_package.py','tests/test_operator_acceptance_matrix.py')]==[57,55,44],'natural test domains')
archive=base64.b64decode(h['metadata_archive']['base64'],validate=True)
match(archive,h['metadata_archive'],'complete original ZIP')
require(archive==(SOURCE/'PUBLIC_METADATA_ORIGINALS.zip').read_bytes(),'local original ZIP')
trials=[]
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    require(len(z.infolist())==len(set(z.namelist()))==h['metadata_archive']['members']==75,'75 complete ZIP members')
    require(z.testzip() is None,'all member CRCs'); total=0
    for t in s['trials']:
        name=t['directory']; require(len(t['complete_originals'])==9,'nine original files '+name)
        for m in t['complete_originals']: match(z.read(name+'/'+m['name']),m,'raw '+name+'/'+m['name']); total+=1
        get=lambda part:json.loads(z.read(name+'/'+part+'.json'))
        discovery,events,results,report=(get(n) for n in ('DISCOVERY','EVENTS','RESULTS','REPORT'))
        require(report==t['report'],'original report '+name)
        require(len(discovery)==len(set(discovery))==report['discovered'],'original discovery '+name)
        require(len(results)==report['completed'],'original completed '+name)
        require(dict(collections.Counter(r['outcome'] for r in results))=={k:v for k,v in report['counts'].items() if v},'original counts '+name)
        starts=[r['id'] for r in events if r['event']=='start']; stops=[r['id'] for r in events if r['event']=='stop']
        require(starts==stops==[r['id'] for r in results],'original events '+name)
        require(z.read(name+'/SOURCE_BEFORE.json')==z.read(name+'/SOURCE_AFTER.json') and report['source_unchanged'] is True,'raw complete bookends '+name)
        if report['status']=='PASS':
            require(discovery==starts and report['counts']==dict(error=0,failed=0,passed=report['discovered'],skipped=0),'actual full pass '+name)
            require(re.search(r'Ran '+str(len(discovery))+r' tests in [0-9.]+s\s+OK\s*$',z.read(name+'/stderr.bin').decode()),'original unittest ending '+name)
        require('no SSH' in report['execution_scope'] and 'local Python metadata' in report['execution_scope'],'scope '+name)
        trials.append(dict(directory=name,status=report['status'],discovered=len(discovery),completed=len(results),counts=report['counts'],elapsed_seconds=report['elapsed_seconds'],source_files=report['source_files'],raw_bookends_equal=True,originals=9))
    require(total==72,'all 72 raw files')
    final={r['path']:r for r in json.loads(z.read('metadata-v3-final/SOURCE_BEFORE.json'))}
    for f in s['files']: require(all(final[f['path']][k]==f['after'][k] for k in ('bytes','sha256','git_blob')),'101 final source '+f['path'])
    v2={r['path']:r for r in json.loads(z.read('metadata-v2-r3/SOURCE_BEFORE.json'))}; v2_bound=[]
    for f in s['files']:
        if f['path'].startswith(('deploy/','scripts/')) or f['path']=='tests/test_private_release_package.py':
            require(all(v2[f['path']][k]==f['after'][k] for k in ('bytes','sha256','git_blob')),'55 final production '+f['path']); v2_bound.append(f['path'])
    final_ids=json.loads(z.read('metadata-v3-final/DISCOVERY.json'))
    expected=['test_hia_operator_release_package.'+name for name in methods['tests/test_hia_operator_release_package.py']['names']]+['_operator_matrix_fixtures.'+name for name in methods['tests/test_operator_acceptance_matrix.py']['names']]
    require(sorted(final_ids)==sorted(expected),'actual 57+44 natural IDs')
    require(sorted(json.loads(z.read('metadata-v2-r3/DISCOVERY.json')))==sorted('test_private_release_package.'+name for name in methods['tests/test_private_release_package.py']['names']),'actual 55 natural IDs')
    require({r['directory'] for r in trials if r['status']=='FAIL'}=={'metadata-constructor-r1','metadata-v2-r1','metadata-v2-r2'},'all initial failures')
require(h['actual_host_runs']==h['actual_owner_runs']==h['service_changes']==h['git_ref_writes']==0 and h['unbound'] is True,'unexecuted product scope')
report=dict(schema='hia.runtime.r3.root-original-byte-review.v1',status='PASS',scope='read-only metadata, AST, byte patches and Git tree reconstruction; no project import or execution',source_packet=pin(sr),handoff=pin(hr),independent_peer=pin(pr),actual_api_binding=pin(br),actual_base_commit=actual['commit'],actual_base_tree=actual['root_tree'],complete_source_counts={k:actual[k] for k in ('before_files','before_bytes','after_files','after_bytes')},changes=changes,complete_reversible_spans=spans,raw_trees=trees,ast=asts,natural_method_domains=methods,complete_original_files=72,archive_members=75,trials=trials,v2_final_production_binding=v2_bound,observed_101_final_natural_methods=True,observed_55_v2_natural_methods=True,all_initial_failures_preserved=True,original_520_plus_16_rerun=False,source_publication_authorized_for_combination=True,new_runtime_commit=None,new_core_binding=None,source_tree_created=False,new_project_test_runs=0,actual_host_or_owner_runs=0,service_changes=0,remaining=['Bind actual final Core generated child and four existing identity configs in M directly on b5ef','Same-pair generation, strict Rust/product and real consumer gates remain separate','Observation producer authentication remains false; trusted original custody required'],reader_diagnostics=['Earlier shape-only probe treated metadata_archive.members (integer 75) as a list; no source or original changed'],elapsed_seconds=time.monotonic()-START)
raw=(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode(); (HERE/'RUNTIME_R3_REVIEW.json').write_bytes(raw)
print(json.dumps(dict(status='PASS',review=pin(raw),elapsed_seconds=report['elapsed_seconds'],source_files=9,byte_spans=27,original_files=72,trials=len(trials),actual_product_executions=0,new_runtime_commit=None),sort_keys=True))
