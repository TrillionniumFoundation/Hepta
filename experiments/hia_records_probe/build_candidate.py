"""Isolated native build of one pinned retained-reader probe candidate."""
import ast, hashlib, json, os, runpy, signal, stat, struct, subprocess, sys, time
from pathlib import Path
os.umask(0o077)
CONTEXT=json.loads(Path(os.environ['HIA_RECORDS_PROBE_CONTEXT']).read_bytes())
BASE=Path(CONTEXT['output'])
REF=Path(CONTEXT['reference'])
FROZEN=Path(CONTEXT['frozen'])
PRIOR=BASE/'compiler-build'
OUT=BASE/'candidate-build'
TRANSFORM=BASE/'group_opcode_probes.py'
assert not OUT.exists()
OUT.mkdir(mode=0o700)
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
assert sys.version_info[:3]==(3,14,4)
report={'schema':'audit.reader-single-probe-native-build.v1','status':'HOLD','commands':[],
        'benchmark_run':False,'cpu_gap_closed':False,'original_builder_only':True}
env={k:v for k,v in os.environ.items() if not k.startswith(('HIA_','HEPTA_','GIT_'))}
env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',TMPDIR=str(BASE/'tmp'))
def digest(raw): return hashlib.sha256(raw).hexdigest()
def pin(path,expected):
    raw=path.read_bytes()
    if digest(raw)!=expected: raise ValueError('identity mismatch '+str(path))
    return raw
def save(): (OUT/'result.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
def run(label,args,raw=None,timeout=30,native=False):
    started=time.monotonic_ns()
    p=subprocess.Popen(list(map(str,args)),cwd=OUT,env={'PATH':'','LANG':'C'} if native else env,
        stdin=subprocess.PIPE if raw is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    timed=False
    try: out,err=p.communicate(input=raw,timeout=timeout)
    except subprocess.TimeoutExpired:
        timed=True;os.killpg(p.pid,signal.SIGKILL);out,err=p.communicate(timeout=3)
    (OUT/(label+'.stdout')).write_bytes(out);(OUT/(label+'.stderr')).write_bytes(err)
    row={'label':label,'command':list(map(str,args)),'returncode':p.returncode,
         'timed_out':timed,'timeout_seconds':timeout,'elapsed_ns':time.monotonic_ns()-started,
         'stdout_bytes':len(out),'stdout_sha256':digest(out),'stderr_bytes':len(err),'stderr_sha256':digest(err)}
    if raw is not None: row.update(input_bytes=len(raw),input_sha256=digest(raw))
    report['commands'].append(row);save();print(json.dumps(row,sort_keys=True),flush=True)
    if timed or p.returncode or err: raise ValueError('command failed '+label)
    return out
def snapshot(root,label,head,tree):
    got=run(label+'-head',['git','-C',root,'rev-parse','HEAD','HEAD^{tree}']).decode().splitlines()
    if got!=[head,tree]: raise ValueError('source commit '+label)
    if run(label+'-clean',['git','-C',root,'status','--porcelain=v1','--untracked-files=all']):
        raise ValueError('dirty source '+label)
    rows=[]
    index=run(label+'-index',['git','-C',root,'ls-files','--stage','-z'])
    for record in index.split(b'\0'):
        if not record: continue
        entry,name=record.split(b'\t',1);mode,oid,stage=entry.decode().split();path=root/name.decode();st=path.lstat()
        if mode not in ('100644','100755') or stage!='0' or not stat.S_ISREG(st.st_mode) or st.st_mode&0o022:
            raise ValueError('source mode '+str(path))
        if bool(st.st_mode&0o100)!=(mode=='100755'): raise ValueError('owner execute '+str(path))
        raw=path.read_bytes()
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=oid:
            raise ValueError('Git blob '+str(path))
        rows.append({'path':name.decode(),'mode':mode,'blob':oid,'bytes':len(raw),'sha256':digest(raw)})
    manifest=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
    (OUT/(label+'-manifest.json')).write_bytes(manifest)
    return {'head':head,'tree':tree,'tracked_files':len(rows),'manifest_sha256':digest(manifest)}
def elf(raw):
    if raw[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<HH',raw,16)!=(2,62): raise ValueError('not x86-64 ELF')
    pos=struct.unpack_from('<Q',raw,32)[0];size,count=struct.unpack_from('<HH',raw,54)
    types=[struct.unpack_from('<I',raw,pos+i*size)[0] for i in range(count)]
    if 1 not in types or 2 in types or 3 in types: raise ValueError('dynamic ELF')
    return {'bytes':len(raw),'sha256':digest(raw),'static_exec':True}
PINS={
 'experiments/hia_records_matched/matched.json':'da4f4b78fb2afa8fac3d6dea7fc454adcf5828acddaa749a1cef48591c3513e6',
 'experiments/hia_records_lists/generate.py':'39c66e35baaa87926e5fa7fa19a478b9dbf8c529b4afd2677835632a44a2293f',
 'experiments/hia_records_lists/types.hepta':'76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d',
 'experiments/hia_records_thread/thread.py':'7080ecc4c079c1facb0f4271b0b697de0f514fd16d96cd4d25539f641d24f926',
 'experiments/hia_records_thread/lexical.py':'1a863997d1af04b1f8e042f2a0bb5cae44400e3998ea675b691db061e6a2955c',
 'experiments/hia_records_scan/reader.py':'61720da48627fcde807d0ec4e281f35d0e9b8e44dba8875f7165d7876e297185',
 'experiments/hia_records_native/readers.py':'f563866cc3bd163e37947f21c7b5d6cee0243100df451f6ec4f31cfe9964a97e'}
try:
    report['compiler_precondition']='provided compiler bytes pinned to historical lanes-2; stock bootstrap is a separate prerequisite'
    before={
      'frozen':snapshot(FROZEN,'frozen-before','d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9','0d12ea4ccf46c7c3034001ca0c506814333580db'),
      'reference':snapshot(REF,'reference-before','bc2d9beef63b957dff2ad3ebc0f4997cb814fb85','a6d3670d17b02ac176bd4a8715d98108ca2563a1')}
    report['source_before']=before;save()
    for name,value in PINS.items(): pin(REF/name,value)
    pin(TRANSFORM,'c12002a40e645d2b05b6835182d4f55875f97f26c566b669417f62426c415583')
    pin(FROZEN/'tools/generate_hia_selfhost.py','46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce')
    pin(FROZEN/'tools/generate_hia_assembly_core_frontend.py','33065c5545227bd1639f0909607595d4f79cdd813f25da32db1f2edc4ea32bb5')
    compiler=PRIOR/'lanes-2.elf'
    pin(compiler,'4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d')
    baseline=run('baseline-reproduction',[compiler],pin(REF/'experiments/hia_records_lists/types.hepta',PINS['experiments/hia_records_lists/types.hepta']),timeout=30,native=True)
    if len(baseline)!=215979 or digest(baseline)!='5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5': raise ValueError('original reader byte reproduction')
    elf(baseline)
    (PRIOR/'baseline-types.elf').write_bytes(baseline);(PRIOR/'baseline-types.elf').chmod(0o500)
    sys.path.insert(0,str(FROZEN))
    from tools import generate_hia_assembly_core_frontend as author
    from tools.generate_hia_selfhost import compact_authoring_cfg,fold_authoring_constants
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    if Path(sys.modules['tools.generate_hia_selfhost'].__file__).resolve()!=FROZEN/'tools/generate_hia_selfhost.py':
        raise ValueError('wrong builder import')
    lists=runpy.run_path(str(REF/'experiments/hia_records_lists/generate.py'))
    passes=runpy.run_path(str(REF/'experiments/hia_records_thread/thread.py'))
    saved_builder,saved_program,saved_document=author.Builder,author.source_program,author.document
    capture=[]
    def observe():
        result=saved_document();capture.append((author.Builder,author.source_program()));return result
    try:
        author.document=observe
        historical=lists['generate'](FROZEN,REF/'experiments/hia_records_reader',REF/'experiments/hia_records_scan','types')
    finally: author.document=saved_document
    if historical!=pin(REF/'experiments/hia_records_lists/types.hepta',PINS['experiments/hia_records_lists/types.hepta']):
        raise ValueError('original generator byte identity')
    builder,source=capture[-1]
    if digest(source.encode())!='475dcfacbc48f472d925294212192a7b6df257ba6922b6d9e69ea4667dad4ec1':
        raise ValueError('original scalar source')
    (OUT/'original-scalar.py.txt').write_text(source)
    tree=ast.parse(source)
    if len(tree.body)!=81 or any(not isinstance(n,ast.FunctionDef) for n in tree.body): raise ValueError('original functions')
    target=next(i for i,n in enumerate(tree.body) if n.name=='opcode_end')
    if target!=14: raise ValueError('opcode function slot')
    original_text=ast.unparse(tree.body[target])+'\n'
    if digest(original_text.encode())!='98535ec08e358c0a7826a462ec73cc61e5c29d27503b20f16cbabf030a3c0970': raise ValueError('original opcode text')
    transform=runpy.run_path(str(TRANSFORM))['group_compare_probes']
    candidate_tree=ast.parse(source)
    candidate_tree.body[target]=transform(candidate_tree.body[target])
    candidate_text=ast.unparse(candidate_tree.body[target])+'\n'
    if digest(candidate_text.encode())!='2b8dcb7d6f14a4ad0c9eb7d9faa0cde5744a83490ff737d7689f83a87c2179a9': raise ValueError('candidate opcode text')
    for i,(a,b) in enumerate(zip(tree.body,candidate_tree.body)):
        if i!=target and ast.dump(a,include_attributes=False)!=ast.dump(b,include_attributes=False):
            raise ValueError('other scalar function changed')
    candidate_source=ast.unparse(ast.fix_missing_locations(candidate_tree))
    (OUT/'candidate-scalar.py.txt').write_text(candidate_source)
    (OUT/'original-opcode.py.txt').write_text(original_text);(OUT/'candidate-opcode.py.txt').write_text(candidate_text)
    def lower(scalar):
        author.Builder=builder;author.source_program=lambda:scalar
        doc=saved_document();doc['module']='selfhost_exec'
        doc=fold_authoring_constants(compact_authoring_cfg(passes['optimize'](doc)))
        checked=verify_program(doc);raw=author.render_assembly(doc).encode()
        if assemble_program(raw).canonical_bytes!=checked.canonical_bytes: raise ValueError('assembly round trip')
        return doc,raw
    try:
        original_doc,original_hia=lower(source)
        if original_hia!=historical: raise ValueError('unmodified captured builder reproduction')
        candidate_doc,candidate_hia=lower(candidate_source)
    finally: author.Builder,author.source_program,author.document=saved_builder,saved_program,saved_document
    if {k:v for k,v in original_doc.items() if k!='functions'}!={k:v for k,v in candidate_doc.items() if k!='functions'}: raise ValueError('Core top-level fields')
    left,right=original_doc['functions'],candidate_doc['functions']
    changed=[a['name'] for a,b in zip(left,right) if a!=b]
    if len(left)!=81 or len(right)!=81 or changed!=['f14']: raise ValueError('Core function change scope '+repr(changed))
    if {k:v for k,v in left[14].items() if k!='blocks'}!={k:v for k,v in right[14].items() if k!='blocks'}: raise ValueError('changed opcode interface')
    (OUT/'original-types.hepta').write_bytes(original_hia);(OUT/'candidate-types.hepta').write_bytes(candidate_hia)
    (OUT/'original-core.json').write_text(json.dumps(original_doc,sort_keys=True,separators=(',',':'))+'\n')
    (OUT/'candidate-core.json').write_text(json.dumps(candidate_doc,sort_keys=True,separators=(',',':'))+'\n')
    raw=run('candidate-compile',[compiler],candidate_hia,timeout=30,native=True);image=elf(raw)
    (OUT/'candidate-types.elf').write_bytes(raw);(OUT/'candidate-types.elf').chmod(0o500)
    def stats(doc): return {'functions':len(doc['functions']),'blocks':sum(len(f['blocks']) for f in doc['functions']),'ops':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
    report.update(changed_core_functions=changed,other_functions_identical=80,
      original_scalar_sha256=digest(source.encode()),candidate_scalar_sha256=digest(candidate_source.encode()),
      original_function_sha256=digest(original_text.encode()),candidate_function_sha256=digest(candidate_text.encode()),
      original_hia_sha256=digest(original_hia),candidate_hia_sha256=digest(candidate_hia),
      original_image=elf(baseline),candidate_image=image,original_stats=stats(original_doc),candidate_stats=stats(candidate_doc),
      original_core_verifier_pass=True,candidate_core_verifier_pass=True,roundtrip_pass=True)
    after={
      'frozen':snapshot(FROZEN,'frozen-after','d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9','0d12ea4ccf46c7c3034001ca0c506814333580db'),
      'reference':snapshot(REF,'reference-after','bc2d9beef63b957dff2ad3ebc0f4997cb814fb85','a6d3670d17b02ac176bd4a8715d98108ca2563a1')}
    if after!=before: raise ValueError('source changed')
    report['source_after']=after
    for name,value in PINS.items(): pin(REF/name,value)
    pin(TRANSFORM,'c12002a40e645d2b05b6835182d4f55875f97f26c566b669417f62426c415583')
    pin(compiler,'4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d')
    pin(PRIOR/'baseline-types.elf','5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5')
    pin(OUT/'candidate-types.elf',image['sha256'])
    report['status']='PINNED_SINGLE_PROBE_NATIVE_BUILD_PASS'
except BaseException as error:
    report['status']='HOLD';report['error']=type(error).__name__+': '+str(error);raise
finally:
    save();print(json.dumps(report,sort_keys=True),flush=True)
