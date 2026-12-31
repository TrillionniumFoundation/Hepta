"""Two HIA readers on all original reader controls; not six-language timing."""
from collections import Counter
import gzip,hashlib,json,os,runpy,signal,stat,struct,subprocess,sys,time
from pathlib import Path
os.umask(0o077)
CONTEXT=json.loads(Path(os.environ['HIA_RECORDS_PROBE_CONTEXT']).read_bytes())
BASE=Path(CONTEXT['output'])
REF=Path(CONTEXT['reference'])
BUILD=BASE/'candidate-build'
OUT=BASE/'native-controls'
assert not OUT.exists()
OUT.mkdir(mode=0o700)
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
report={'schema':'audit.reader-original-control-corpus.v1','status':'HOLD','sets':{},'invocations':0,
        'six_language_runner_executed':False,'benchmark_run':False,'cpu_gap_closed':False}
def digest(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(path,expected):
    raw=path.read_bytes();need(digest(raw)==expected,'identity mismatch '+str(path));return raw
def save():(OUT/'result.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
def source_check(label):
    raw=pin(BUILD/'reference-before-manifest.json',build['source_before']['reference']['manifest_sha256'])
    rows=json.loads(raw)
    for row in rows:
        p=REF/row['path'];st=p.lstat()
        need(stat.S_ISREG(st.st_mode) and not st.st_mode&0o022 and bool(st.st_mode&0o100)==(row['mode']=='100755'),'source mode '+row['path'])
        need(digest(p.read_bytes())==row['sha256'],'source bytes '+row['path'])
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
    for name,args,expected in [('head',['rev-parse','HEAD','HEAD^{tree}'],b'bc2d9beef63b957dff2ad3ebc0f4997cb814fb85\na6d3670d17b02ac176bd4a8715d98108ca2563a1\n'),('clean',['status','--porcelain=v1','--untracked-files=all'],b'')]:
        p=subprocess.run(['git','-C',str(REF),*args],env=env,capture_output=True,timeout=30)
        (OUT/(label+'-'+name+'.stdout')).write_bytes(p.stdout);(OUT/(label+'-'+name+'.stderr')).write_bytes(p.stderr)
        need(p.returncode==0 and not p.stderr and p.stdout==expected,'source '+label+' '+name)
    return {'head':'bc2d9beef63b957dff2ad3ebc0f4997cb814fb85','tree':'a6d3670d17b02ac176bd4a8715d98108ca2563a1','files':len(rows),'manifest_sha256':digest(raw)}
def invoke(path,frame):
    start=time.monotonic_ns();timed=False
    p=subprocess.Popen([path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        cwd=OUT,env={'PATH':'','LANG':'C'},start_new_session=True)
    try:out,err=p.communicate(input=frame,timeout=10)
    except subprocess.TimeoutExpired:
        timed=True;os.killpg(p.pid,signal.SIGKILL);out,err=p.communicate(timeout=3)
    report['invocations']+=1
    return {'returncode':p.returncode,'timed_out':timed,'elapsed_ns':time.monotonic_ns()-start,
            'stdout_bytes':len(out),'stderr_bytes':len(err)},out,err
FILES={
 'experiments/hia_records_matched/verify.py':'de783f1d1e77c06a38046c457f08e57e3e7687d254fc0f6c2934952215edeeb1',
 'experiments/hia_records_matched/matched.json':'da4f4b78fb2afa8fac3d6dea7fc454adcf5828acddaa749a1cef48591c3513e6',
 'experiments/hia_records_scan/check_reader.py':'4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240',
 'experiments/hia_records_fast/check_fast.py':'f6483395d6ee1c067bf22dc4ad53d37275791a4cb14ed783981591eee027d50a',
 'experiments/hia_records_lists/edges.py':'a241a436883e847a8c09ae434761a011756def6a4d0121f29510c827a4eb565d'}
TRANSCRIPTS={
 'syntax':(6350,'77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e'),
 'limits':(80,'dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8'),
 'extra':(1365,'6691307a0b6500da63f2517e99ad597f6b422f25c339bff8a2dab963c7e8d467'),
 'edges':(12256,'09d522c8de88ff5a7777b54c045764032537f4f264165156e769a1db57daf324')}
try:
    build=json.loads((BUILD/'result.json').read_bytes())
    need(build['status']=='PINNED_SINGLE_PROBE_NATIVE_BUILD_PASS' and not build.get('error') and build['source_before']==build['source_after'],'candidate build')
    owner=json.loads((BASE/'candidate-build-job-status.json').read_bytes())
    need(owner['state']=='succeeded' and owner['exit_code']==0 and owner['output_complete'] and owner['output_durable'] and owner['terminal_publication_confirmed'],'build owner')
    report['build_owner']=owner;report['build_report_sha256']=digest((BUILD/'result.json').read_bytes())
    report['source_before']=source_check('before');save()
    for name,value in FILES.items():pin(REF/name,value)
    pin(BUILD/'original-opcode.py.txt','98535ec08e358c0a7826a462ec73cc61e5c29d27503b20f16cbabf030a3c0970')
    pin(BUILD/'candidate-opcode.py.txt','2b8dcb7d6f14a4ad0c9eb7d9faa0cde5744a83490ff737d7689f83a87c2179a9')
    core_left=json.loads((BUILD/'original-core.json').read_bytes())
    core_right=json.loads((BUILD/'candidate-core.json').read_bytes())
    need({k:v for k,v in core_left.items() if k!='functions'}=={k:v for k,v in core_right.items() if k!='functions'},'Core top-level fields')
    need(len(core_left['functions'])==len(core_right['functions'])==81,'Core function count')
    need([i for i,(a,b) in enumerate(zip(core_left['functions'],core_right['functions'])) if a!=b]==[14],'Core difference scope')
    report['core_top_level_identical']=True
    original=BASE/'compiler-build/baseline-types.elf';candidate=BUILD/'candidate-types.elf'
    images=[(original,'5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5'),(candidate,'c73034788910a77fc5e218c320b32b7cb9166ead47368a6effadb99202dc6568')]
    need(build['candidate_image']['sha256']==images[1][1],'candidate pin')
    report['images']={p.name if p==candidate else 'original-types.elf':sha for p,sha in images}
    verify=runpy.run_path(str(REF/'experiments/hia_records_matched/verify.py'))
    need(verify['TRANSCRIPTS']==TRANSCRIPTS,'original transcript constants')
    generator=runpy.run_path(str(REF/'experiments/hia_records_scan/check_reader.py'))
    extra=runpy.run_path(str(REF/'experiments/hia_records_fast/check_fast.py'))['extra']
    edges=runpy.run_path(str(REF/'experiments/hia_records_lists/edges.py'))['tests']
    simple=generator['BASE']['SIMPLE'];total=0
    with (OUT/'cases.raw.gz').open('xb') as disk:
      with gzip.GzipFile(fileobj=disk,mode='wb',compresslevel=1,mtime=0) as rawlog:
        rawlog.write(b'HIA_READER_CONTROL_RAW_V1\n')
        for name,controls in [('syntax',generator['controls']()),('limits',generator['limits']()),('extra',extra(simple)),('edges',edges(simple))]:
            for path,sha in images:pin(path,sha)
            counts=Counter();stamp=hashlib.sha256();index=0
            for kind,frame,*expected in controls:
                answers=[invoke(path,frame) for path,sha in images]
                meta={'set':name,'index':index,'kind':kind,'input_bytes':len(frame),'expected':expected,
                      'responses':[a[0] for a in answers]}
                header=json.dumps(meta,sort_keys=True,separators=(',',':')).encode()
                rawlog.write(struct.pack('<Q',len(header))+header+frame)
                for row,out,err in answers:rawlog.write(out+err)
                for row,out,err in answers:
                    need(not row['timed_out'] and not err and row['returncode'] in (0,2,3) and bool(out)==(row['returncode']==0)
                         and (not expected or row['returncode']==expected[0]),repr((name,index,kind,digest(frame),row)))
                need((answers[0][0]['returncode'],answers[0][1])==(answers[1][0]['returncode'],answers[1][1]),repr((name,index,kind,digest(frame),'reader disagreement')))
                status,reply=answers[0][0]['returncode'],answers[0][1]
                stamp.update(hashlib.sha256(frame).digest()+hashlib.sha256(reply).digest()+bytes([status]))
                counts[kind+'_'+str(status)]+=1;index+=1;total+=1
                if total%500==0:
                    report['completed_cases']=total;save();print(json.dumps({'completed_cases':total,'set':name,'invocations':report['invocations']}),flush=True)
            need((sum(counts.values()),stamp.hexdigest())==TRANSCRIPTS[name],'original transcript '+name)
            report['sets'][name]={'counts':dict(counts),'cases':index,'transcript':stamp.hexdigest()}
            save();print(json.dumps({'completed_set':name,**report['sets'][name]},sort_keys=True),flush=True)
    need(total==20051 and report['invocations']==40102,'complete control corpus')
    report['completed_cases']=total
    for path,sha in images:pin(path,sha)
    for name,value in FILES.items():pin(REF/name,value)
    report['source_after']=source_check('after')
    need(report['source_before']==report['source_after'],'source changed')
    evidence=OUT/'cases.raw.gz'
    report['raw_evidence']={'bytes':evidence.stat().st_size,'sha256':digest(evidence.read_bytes())}
    report['status']='ORIGINAL_20051_READER_CONTROLS_PASS'
except BaseException as error:
    report['status']='HOLD';report['error']=type(error).__name__+': '+str(error);raise
finally:
    save();print(json.dumps(report,sort_keys=True),flush=True)
