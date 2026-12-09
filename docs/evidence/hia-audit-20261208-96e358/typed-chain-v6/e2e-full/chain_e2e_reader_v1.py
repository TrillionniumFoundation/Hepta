"""Independently inspect all owned-chain E2E archive bytes and ELF; data only."""
from pathlib import Path,PurePosixPath
from hashlib import sha1,sha256
import argparse,io,json,os,stat,struct,tarfile,time,traceback
BASE=Path('/home/qq/hia-audit-96e358051fdd-verifier-chain-e2e-complete-evidence-v1')
OUT=Path('/home/qq/hia-audit-96e358051fdd-root-chain-e2e-complete-review-v1')
PINS={'originals.tar.xz':(4595760,'00969cb52ac49bcef19bddf57c1b2c19238d21e3cd8265f095ef3ed19b3572ab'),
'MANIFEST.json':(254457,'a2c1ab91aee6face651a90123a97482714439584b252cb83a0e9d5b634d09465'),
'DATA-REVIEW.json':(3105,'6cf58428ad9a9edf04845a0e4c71245d02b59df011e25ba0b596a09055e96e02'),
'RESULT.json':(712,'17ad19cf4a47012525d0439cc0f0d9e64e5ecba597f1bc674320fe5b1f43ad70')}
START=time.monotonic();DEADLINE=START+180;HELD={};BODIES={};created=False
report={'schema':'hepta.audit.chain-e2e.root-complete-archive-review.v1','passed':False,'data_only':True,'product_execution':False,'source_writes':False,'budget_seconds':180,'errors':[]}
def need(ok,message):
    if not ok:raise ValueError(message)
def tick():need(time.monotonic()<DEADLINE,'data180 deadline')
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def physical(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path,expected):
    tick();path=Path(path);need(path.is_absolute() and path.resolve(strict=True)==path,'input path')
    before=path.lstat();need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid(),'input file kind/owner')
    need(before.st_size==expected[0] and before.st_size<=16<<20,'input extent')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(physical(os.fstat(fd))==physical(before),'opened identity')
        chunks=[]
        while True:
            tick();chunk=os.read(fd,1048576)
            if not chunk:break
            chunks.append(chunk)
        raw=b''.join(chunks)
        need(physical(os.fstat(fd))==physical(before),'descriptor changed')
    finally:os.close(fd)
    need(physical(path.lstat())==physical(before),'path changed')
    need((len(raw),sha256(raw).hexdigest())==tuple(expected),'complete pin '+str(path))
    value=(raw,physical(before));need(str(path) not in HELD or HELD[str(path)]==value,'re-read differs')
    HELD[str(path)]=value
    return raw
def pairs(values):
    obj={}
    for k,v in values:need(k not in obj,'duplicate JSON key');obj[k]=v
    return obj
def bad_number(value):raise ValueError('nonfinite JSON '+value)
def doc(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad_number)
def obj(name):return doc(BODIES[name])
def encode(value):return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
def put(name,body):
    p=OUT/name
    with p.open('xb') as f:f.write(body);f.flush();os.fsync(f.fileno())
    p.chmod(0o600);need(p.read_bytes()==body,'output readback')
def match(name,row):
    need(pin(BODIES[name])=={k:row[k] for k in ('bytes','sha256')},'member/reference '+name)
def strict(owner):
    need(owner['complete'] and owner['observed_echild'] and owner['cleanup_budget_seconds']==3,'owner complete')
    need(owner['elapsed_seconds']<=3 and not owner['external_operator_unit_cleanup_required'],'owner budget')
    for k in ('errors','interrupted_signals','live_children_killed','remaining_direct_children'):need(owner[k]==[],'owner '+k)
def tree(rows):
    root={}
    for name,row in rows.items():
        p=PurePosixPath(name);need(not p.is_absolute() and p.as_posix()==name and all(x not in ('.','..','.git') for x in p.parts),'Git path')
        d=root
        for part in p.parts[:-1]:
            if part not in d:d[part]={}
            need(type(d[part]) is dict,'Git prefix');d=d[part]
        need(p.parts[-1] not in d and row['git_mode'] in ('100644','100755'),'Git leaf')
        d[p.parts[-1]]=(row['git_mode'],row['git_blob'])
    def walk(d):
        pieces=[]
        for n,x in sorted(d.items(),key=lambda kv:(kv[0]+('/' if isinstance(kv[1],dict) else '')).encode()):
            mode,oid=('40000',walk(x)) if isinstance(x,dict) else x
            pieces.append(mode.encode()+b' '+n.encode()+b'\0'+bytes.fromhex(oid))
        b=b''.join(pieces);return sha1(b'tree '+str(len(b)).encode()+b'\0'+b).hexdigest()
    return walk(root)
def carrier(raw):
    value=doc(raw)
    if type(value) is dict and 'content' in value:
        texts=[x['text'] for x in value['content'] if x.get('type')=='text']
        need(len(texts)==1,'carrier one original text');return doc(texts[0])
    return value
def elf(raw,kind):
    need(len(raw)>=64 and raw[:7]==b'\x7fELF\x02\x01\x01','ELF header')
    values=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    et,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=values
    need(et==kind and machine==62 and version==1 and ehsize==64 and shsize==64 and 0<shnum<256,'ELF domain')
    need(shoff+shnum*64<=len(raw),'section bounds')
    sections=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*64) for i in range(shnum)]
    for sec in sections:
        need(not (sec[2]&1 and sec[2]&4),'writable executable section')
        if sec[1]!=8:need(sec[4]+sec[5]<=len(raw),'section file extent')
    if phnum:
        need(phsize==56 and phnum<64 and phoff+phnum*56<=len(raw),'program header bounds')
        for i in range(phnum):
            typ,pflags,offset,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',raw,phoff+i*56)
            need(offset+fs<=len(raw) and fs<=ms,'segment extent')
            need((pflags&3)!=3,'writable executable segment')
    selected=[s for s in sections if s[1]==(11 if kind==3 else 2)]
    need(len(selected)==1,'symbol table domain')
    syms=selected[0];need(syms[9]==24 and syms[5]%24==0 and syms[6]<len(sections),'symbol extent')
    strings=sections[syms[6]];need(strings[1]==3,'symbol string table')
    text=raw[strings[4]:strings[4]+strings[5]];defined=[];undefined=[]
    for offset in range(syms[4],syms[4]+syms[5],24):
        name,info,other,index,value,size=struct.unpack_from('<IBBHQQ',raw,offset)
        need(name<len(text),'symbol name offset')
        end=text.find(b'\0',name);need(end>=name and end-name<256,'symbol name extent')
        label=text[name:end].decode('ascii')
        if label and info>>4 in (1,2):
            (undefined if index==0 else defined).append(label)
    need(sorted(defined)==['main'] and sorted(undefined)==['calloc','free'],'ELF actual symbol set')
    return {'format':'ELF64-LE','machine':62,'type':et,'defined':sorted(defined),'undefined':sorted(undefined),'sections':shnum,'program_headers':phnum,'no_writable_executable_segment_or_section':True}
def review():
    args=argparse.ArgumentParser();args.add_argument('--self-sha256',required=True);a=args.parse_args()
    self_path=Path(__file__).resolve(strict=True);read(self_path,(self_path.stat().st_size,a.self_sha256))
    bodies={n:read(BASE/n,p) for n,p in PINS.items()}
    manifest=doc(bodies['MANIFEST.json']);need(manifest['schema']=='hepta.audit.exact-original-evidence-archive.v1','manifest schema')
    original=manifest['files'];need(len(original)==manifest['original_members']==503,'original count')
    need(sum(x['bytes'] for x in original.values())==91660076,'original bytes')
    need(pin(bodies['DATA-REVIEW.json'])==manifest['data_review'],'collector review pin')
    collection=doc(bodies['RESULT.json'])
    need(collection['passed'] and collection['product_executed'] is False
         and collection['archive_members']==505 and collection['original_members']==503
         and collection['uncompressed_bytes']==91917638 and collection['elapsed_seconds']<180,'bounded complete collection')
    need(pin(bodies['originals.tar.xz'])=={k:collection['archive'][k] for k in ('bytes','sha256')},'collection archive binding')
    expected=set(original)|{'MANIFEST.json','DATA-REVIEW.json'};seen=set();total=0;inventory={}
    with tarfile.open(fileobj=io.BytesIO(bodies['originals.tar.xz']),mode='r:xz') as archive:
        for member in archive:
            tick();name=member.name;p=PurePosixPath(name)
            need(name in expected and name not in seen and not p.is_absolute() and p.as_posix()==name and '..' not in p.parts,'tar name')
            need(member.isfile() and not member.sparse and member.uid==member.gid==0 and member.mtime==0,'tar file domain')
            row=original.get(name,{'bytes':PINS[name][0],'sha256':PINS[name][1],'mode':0o444}) if name not in original else original[name]
            need(member.size==row['bytes'] and 0<=member.size<=16<<20 and member.mode==row['mode'],'tar extent/mode')
            raw=archive.extractfile(member).read(member.size+1);need(pin(raw)=={k:row[k] for k in ('bytes','sha256')},'tar body '+name)
            seen.add(name);total+=len(raw);need(total<=91917638,'tar total bound');BODIES[name]=raw;inventory[name]=pin(raw)
    need(seen==expected and len(seen)==505 and total==91917638,'complete archive coverage')
    need(BODIES['MANIFEST.json']==bodies['MANIFEST.json'] and BODIES['DATA-REVIEW.json']==bodies['DATA-REVIEW.json'],'outer/inner metadata equal')
    result=obj('current/RESULT.json');baseline=obj('protocol/v2/BASELINE.json')
    need(result['passed'] and not result['errors'] and result['elapsed_seconds']<300,'actual outer success')
    need(result['aggregate_budget_seconds']==300 and result['original_compile_seconds']==20 and result['nominal_call_seconds']==30 and result['actual_machine_call_seconds']==20,'original budgets')
    labels=['00-environment','01-support-native-compiles','02-typed-json-to-native-ELF','03-actual-native-entry']
    need([s['label'] for s in result['steps']]==labels,'all actual phases')
    for step in result['steps']:
        need(step['passed'] and step['returncode']==0 and not step['errors'],'phase passed');strict(step['process_owner'])
        need(obj('current/'+step['label']+'.RESULT.json')==step,'phase original equals outer')
        for stream in ('stdout','stderr'):match('current/'+step['label']+'.'+stream,step[stream])
    strict(result['terminal_process_owner'])
    maps={}
    for stem,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('PRODUCTS','products'),('SUPPORT','support'),('PIPELINE','pipeline')]:
        before='current/'+stem+'-before.json';after='current/'+stem+'-after.json'
        match(before,result[key+'_before']);match(after,result[key+'_after']);need(BODIES[before]==BODIES[after],'complete map pair '+key);maps[stem]=obj(before)
    source=maps['INPUTS'];rows=source['files'];base={r['path']:r for r in obj('source-authority/DEVELOPMENT-INPUTS-before.json')['files']}
    need(len(rows)==9386 and sum(r['bytes'] for r in rows.values())==607641566 and len(base)==9372,'complete source sizes')
    need(source['head']==baseline['head']=='a5669cc24b26e524a57a8487032cb6b14850d03f','actual head')
    need(source['tree']==baseline['tree']=='7f09534e3ceb4c540da839b7f44119b3173c9b40','actual base tree')
    need(set(rows)==set(base)|set(baseline['new_files']) and not set(base)&set(baseline['new_files']) and len(baseline['new_files'])==14,'complete overlay domain')
    need(source['staged']=={n:{k:r[k] for k in ('git_mode','git_blob')} for n,r in base.items()},'actual index graph')
    for name,row in base.items():need(all(rows[name][k]==row[k] for k in ('bytes','sha256','git_mode','git_blob','mode')),'unchanged base '+name)
    need(tree(base)==baseline['tree'] and tree(rows)=='542f38c0e18eb2deddb3bb774bad2fd3f5d92e89','complete logical trees')
    commit=BODIES['source-authority/DEVELOPMENT-BASE-COMMIT.reconstructed.raw'];match('source-authority/DEVELOPMENT-BASE-COMMIT.reconstructed.raw',baseline['raw_commit'])
    need(sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==source['head'],'raw commit identity')
    selected={n[7:]:b for n,b in BODIES.items() if n.startswith('source/')}
    need(len(selected)==166,'selected source count')
    need(set(baseline['new_files'])<=set(selected),'all fourteen new source bodies')
    for name,raw in selected.items():
        need(pin(raw)=={k:rows[name][k] for k in ('bytes','sha256')},'selected source bytes')
        need(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[name]['git_blob'],'selected source Git blob')
        need(original['source/'+name]['physical']==rows[name]['physical'],'archived selected source identity')
    for directory,count in [('support',17),('pipeline',26)]:
        data=maps[directory.upper()];need(len(data)==count,'pipeline data count')
        need({n for n in BODIES if n.startswith('current/'+directory+'/')}=={'current/'+directory+'/'+n for n in data},'complete pipeline domain')
        for name,row in data.items():match('current/'+directory+'/'+name,row)
    products=maps['PRODUCTS'];need(set(products)==set(baseline['products']) and len(products)==151,'complete reused products')
    for name,row in products.items():match('prior-products/'+name,row)
    pipeline=obj('current/pipeline/PIPELINE-RESULT.json');call=obj('current/EXECUTION-RESULT.json');actual=call['actual_call'];negative=obj('current/pipeline/CHAIN-REFUSAL-RESULT.json')
    need(pipeline['passed'] and pipeline['native_json_frontend'] and pipeline['native_machine_code_emission'] and pipeline['native_shared_linker'],'native pipeline facts')
    need(not pipeline['host_IR_resolver_or_emitter'] and not pipeline['system_C_compiler_or_linker'] and pipeline['external_allocator_and_dynamic_loader_in_trusted_runtime'] and not pipeline['freestanding_allocation'],'TCB scope')
    need(call['passed'] and call['returncode']==0 and call['execution_timeout_seconds']==20 and actual['actual_ctypes_machine_code_call'] and actual['sealed_memfd'],'actual call facts')
    need(actual['argument']==actual['actual']==actual['expected']==42 and not actual['performance_measurement'],'one invocation only')
    match('current/actual-call.stdout',call['stdout']);match('current/actual-call.stderr',call['stderr']);need(obj('current/actual-call.stdout')==actual,'actual call original')
    library=BODIES['current/pipeline/record-example.so'];need(library==BODIES['current/pipeline/linked-unadmitted.bin'],'unadmitted/admitted bytes')
    need(pin(library)==actual['native_shared_library']=={k:pipeline['shared_library'][k] for k in ('bytes','sha256')},'loaded binary pin')
    need(pin(library)=={'bytes':13072,'sha256':'3ea50f6922c349904a08293a9a4f448814960059e50e794dc70b2dc316b7826e'},'known binary')
    elf_shared=elf(library,3);elf_object=elf(BODIES['current/pipeline/compile/core-json-program.o'],1)
    need(negative['passed'] and negative['all_refused_before_program_compile']
         and negative['native_refused_programs']==2 and len(negative['cases'])==2,'two original refusals')
    expected_errors={'chain_owner_used_after_push':('E_HIA_RESOURCE','use of consumed nominal value'),
                     'drop_chain_with_live_read_head':('E_HIA_LOAN','owner moved/dropped/returned while borrowed')}
    need({case['case'] for case in negative['cases']}==set(expected_errors),'exact negative case domain')
    for case in negative['cases']:
        prefix='current/pipeline/refusal-'+case['case']+'/'
        wanted=': '.join(expected_errors[case['case']])
        need(case['passed'] and case['stage']=='nominal' and case['actual_refusal']==wanted
             and case['exact_native_stdin_and_stdout_retained']
             and not case['program_compile_started'] and not case['object_or_library_created'],'precompile refusal boundary')
        need(case['native_capture']['executable_sha256']==baseline['products']['nominal']['sha256'],'selected nominal owner')
        stdin=BODIES[prefix+'nominal-input.json']
        for kind in ('admission','diagnostic'):
            capture=case['native_capture'][kind];raw=BODIES[prefix+'nominal-'+kind+'.stdout']
            need(capture['returncode']==2 and capture['leader_reaped'] and capture['wall_seconds']<30
                 and capture['stdout_complete'] and capture['stderr_complete'] and capture['stderr_bytes']==0
                 and capture['runtime_executable_dependencies']==[],'bounded original native refusal')
            need(pin(stdin)=={'bytes':capture['stdin_bytes'],'sha256':capture['stdin_sha256']}
                 and capture['stdin_written_bytes']==len(stdin)
                 and pin(raw)=={'bytes':capture['stdout_bytes'],'sha256':capture['stdout_sha256']},'full negative raw streams')
        need(not BODIES[prefix+'nominal-admission.stdout'],'no admitted output')
        diagnostic=obj(prefix+'nominal-diagnostic.stdout')
        need(diagnostic=={'diagnostics':[{'code':'E_DRIVER','message':wanted,'phase':'driver'}],
                          'ok':False,'status':'error'},'independently decoded complete diagnostic')
    limits={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576};compiles={}
    for prefix,role,suffix in [('support','frontend','.image.bin'),('support','shared-linker','.image.bin'),('pipeline/compile','core-json-program','.o')]:
        root='current/'+prefix+'/'+role;r=obj(root+'.receipt.json')
        need(r['status']=='returned' and r['source_unchanged'] and r['forbidden_compiler_modules_loaded']==[] and r['abi_status']==0,'compile complete')
        need(r['image_sha256']==baseline['products']['compiler']['sha256'] and r['limits']==limits and r['wall_elapsed_ns']<20000000000,'original compile limits')
        need(r['workspace_header']['64']<=128 and r['workspace_header']['80']<=1536 and r['workspace_header']['112']<=8192,'original Core capacities')
        need(pin(BODIES[root+'.input.bin'])=={'bytes':r['input_bytes'],'sha256':r['input_sha256']},'complete compile stdin')
        need(pin(BODIES[root+'.output.bin'])=={'bytes':1048576,'sha256':r['output_sha256']},'complete compiler workspace output')
        need(pin(BODIES[root+suffix])=={'bytes':r['produced_bytes'],'sha256':r['produced_sha256']},'produced image')
        need(BODIES[root+'.output.bin'][:r['produced_bytes']]==BODIES[root+suffix],'actual complete output prefix')
        compiles[role]={'input':pin(BODIES[root+'.input.bin']),'output':pin(BODIES[root+'.output.bin']),'image':pin(BODIES[root+suffix]),'wall_elapsed_ns':r['wall_elapsed_ns']}
    need(pipeline['frontend_receipt']['native_compile_receipt']==obj('current/pipeline/compile/core-json-program.receipt.json'),'pipeline receipt same')
    typed=obj('current/pipeline/TYPED-LINK-RECEIPT.json')
    need(pin(BODIES['current/pipeline/TYPED-LINK-RECEIPT.json'])==pipeline['typed_link_receipt']
         and typed['status']=='NATIVE_ADMITTED_UNPUBLISHED'
         and typed['native_type_identity_checked_before_erasure'] and typed['nominal_profile']==4
         and typed['parameter_field_origins_checked_by_native_nominal_owner'],'positive type identity and nominal admission')
    need([x['stage'] for x in typed['stages']]==['framing','types','functions','materializer','nominal','exports','primitive'],'admission order')
    for key in ('host_json_value_graph','host_type_or_function_resolver','host_nominal_or_primitive_fallback'):
        need(typed[key] is False,'no host semantic fallback')
    need(pin(BODIES['current/pipeline/primitive-core.json'])==pipeline['primitive_core']
         =={'bytes':typed['linked_core_bytes'],'sha256':typed['linked_core_sha256']},'exact primitive Core')
    nominal=typed['nominal_owner'];capture=nominal['capture']
    need(capture['returncode']==0 and capture['leader_reaped'] and capture['stdout_complete']
         and capture['stderr_complete'] and capture['stderr_bytes']==0 and capture['wall_seconds']<30
         and nominal['kernel_executable_seals']==15 and not nominal['host_semantic_fallback'],'positive nominal execution')
    need(nominal['executable_sha256']==baseline['products']['nominal']['sha256']
         and nominal['compiler_sha256']==baseline['products']['compiler']['sha256'],'positive selected products')
    need(pin(BODIES['current/pipeline/positive-nominal/nominal-input.json'])
         =={'bytes':capture['stdin_bytes'],'sha256':capture['stdin_sha256']},'complete positive native stdin')
    need(pin(BODIES['current/pipeline/positive-nominal/nominal-admission.stdout'])
         =={'bytes':capture['stdout_bytes'],'sha256':capture['stdout_sha256']},'complete positive native stdout')
    metadata=obj('collector/METADATA.json')
    need(pin(BODIES['collector/collector.py'])=={'bytes':29262,'sha256':'8d2b530049b562d0bf9af59b1b6326f935c930b48953292812bfe43ebe02cc7a'}
         and pin(BODIES['collector/METADATA.json'])=={'bytes':150358,'sha256':'c72d05a5aa34d5fd27f568122c74396329516ceb80424ae590ea78bd294ddb38'},'complete fixed collector inputs')
    need(set(selected)==set(metadata['source_bodies']) and len(selected)==166,'exact declared source domain')
    for name,row in metadata['source_bodies'].items():match('source/'+name,row)
    for name,digest in nominal['source_sha256'].items():
        need(rows[name]['sha256']==digest and 'source/'+name in BODIES,'complete nominal source')
    need(set(typed['native_owner_source_bindings'])=={'framing','types','functions','materializer','exports','primitive'},'native owner roles')
    for role,row in typed['native_owner_source_bindings'].items():
        name=Path(row['source_path']).relative_to(Path(baseline['source'])).as_posix()
        current=rows[name];p=current['physical']
        need(row['source_bytes']==current['bytes'] and row['source_sha256']==row['admitted_source_sha256']==current['sha256']
             and row['source_physical']==[p[0],p[1],p[2],p[4],p[3],*p[6:]],'exact native owner source binding')
        need(any(v['sha256']==row['image_sha256'] and n.endswith('.image.bin') for n,v in products.items()),'actual native image binding')
    status=carrier(BODIES['authority/native-v2-status.original.json'])
    launch=carrier(BODIES['authority/native-v2-launch.original.json'])
    need(status['job_id']=='1a25b080a6b-e37d-232b7' and status['state']=='succeeded' and status['exit_code']==0,'actual E2E job')
    need(launch['job']['request_digest']=='53870a0d4b373be6ca2f3a244bc9326251cab459c706259caac1f0524f6654e8','exact native request')
    for label,job in metadata['jobs'].items():
        state=carrier(BODIES['authority/'+label+'-status.original.json'])
        begin=carrier(BODIES['authority/'+label+'-launch.original.json'])
        need(state['job_id']==begin['job']['id']==job['id']
             and state['state']==job['state'] and state['exit_code']==job['exit_code']
             and begin['job']['request_digest']==job['digest'] and begin['job']['idempotency_key']==job['key'],'exact original job authority')
        need(state['output_complete'] and state['output_durable']
             and state['terminal_publication_confirmed'] and not state['timed_out'],'complete authority publication')
    old=obj('history/native-v1/RESULT.json')
    need(not old['passed'] and old['errors'] and old['elapsed_seconds']<300,'old whole E2E failure retained')
    need([s['label'] for s in old['steps']]==labels,'old exact four phases')
    for i,step in enumerate(old['steps']):
        need(step['passed']==(i<3) and (step['returncode']==0)==(i<3),'original stage03 failed')
        strict(step['process_owner'])
        need(obj('history/native-v1/'+step['label']+'.RESULT.json')==step,'old original phase')
        for stream in ('stdout','stderr'):match('history/native-v1/'+step['label']+'.'+stream,step[stream])
    strict(old['terminal_process_owner'])
    for stem,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('PRODUCTS','products')]:
        before='history/native-v1/'+stem+'-before.json'
        after='history/native-v1/failure_'+key+'_after.json'
        match(before,old[key+'_before']);match(after,old['failure_'+key+'_after'])
        need(BODIES[before]==BODIES[after]==BODIES['current/'+stem+'-before.json'],'old exact failure after map')
    for directory in ('support','pipeline'):
        old_map=obj('history/native-v1/'+directory.upper()+'-before.json')
        prefix='history/native-v1/'+directory+'/'
        need({n[len(prefix):] for n in BODIES if n.startswith(prefix)}==set(old_map),'old complete product domain')
        for name,row in old_map.items():match(prefix+name,row)
    need(not BODIES['history/native-v1/actual-call.stdout']
         and b'non-entry library export escaped: write' in BODIES['history/native-v1/actual-call.stderr'],'full original observer error')
    need('history/native-v1/EXECUTION-RESULT.json' not in BODIES,'no invented v1 successful execution report')
    need(BODIES['history/native-v1/pipeline/record-example.so']==library,'same full original v1 and v2 machine code')
    need(BODIES['protocol/v1/chain-record-e2e-owner-v1.py']==BODIES['protocol/v2/chain-record-e2e-owner-v1.py'],'entire owner unchanged')
    need(actual['private_export_scope']=='THIS_ELF_DEFINED_DYNAMIC_SYMBOLS'
         and actual['private_library_exports_absent']==baseline['expected_absent_library_exports']
         and set(actual['private_library_exports_absent']).isdisjoint(elf_shared['defined']),'own ELF private exports scope')
    need(actual['shared_elf_inspection_at_call']==pipeline['shared_elf_inspection']
         and actual['shared_elf_inspection_at_call']['dynamic_exports']==elf_shared['defined']
         and actual['shared_elf_inspection_at_call']['unresolved_imports']==elf_shared['undefined'],'independent symbols match actual call')
    for version in ('v1','v2'):
        prep=obj('preparation/'+version+'/PREPARATION.json')
        need(prep['passed'] and not prep['errors'] and not prep['product_execution_performed']
             and prep['aggregate_seconds']==120 and prep['elapsed_seconds']<120
             and prep['input_count']==11 and len(prep['inputs'])==11,'two bounded pure preparations')
        for name,row in prep['inputs'].items():
            match('protocol/'+version+'/'+name,row)
            need(original['protocol/'+version+'/'+name]['mode']==0o600,'full protocol private mode')
    prep=obj('preparation/v2/PREPARATION.json')
    need(prep['prior_product_count']==151 and prep['originals_and_new_inputs_full_bytes_physical_unchanged']
         and prep['full9386_source_rechecked_against_actual362_physical_and_bytes']
         and prep['nominal_manifest_relative_executable_bound'],'same actual source and nominal manifest')
    need(prep['correction_scope']=='ELF_DEFINED_DYNAMIC_EXPORTS; NOT_DYNAMIC_HANDLE_DEPENDENCY_LOOKUP','only explicit observer scope repair')
    need(BODIES['prior-products/chain362:nominal/hia-nominal-constructor']==BODIES['prior-products/nominal'],'same complete nominal owner')
    put('MEMBER-READBACK.json',encode(inventory))
    report.update(archive_pin=pin(bodies['originals.tar.xz']),manifest_pin=pin(bodies['MANIFEST.json']),all505_members_read_and_matched=True,
      original_members=503,original_member_bytes=91660076,total_members=505,total_uncompressed_bytes=total,
      actual_job=status['job_id'],exact_request_digest=launch['job']['request_digest'],actual_elapsed_seconds=result['elapsed_seconds'],
      actual_four_steps_and_five_strict_owners=True,all_five_full_map_pairs_byte_equal=True,
      full_source_files=9386,full_source_bytes=607641566,logical_tree='542f38c0e18eb2deddb3bb774bad2fd3f5d92e89',
      selected_source_bodies_read=166,reused_product_bodies_read=151,support_bodies_read=17,pipeline_bodies_read=26,
      original_three_compile_complete_buffers=compiles,independent_ELF_object=elf_object,independent_ELF_shared=elf_shared,
      actual_argument=42,actual_return=42,exact_precompile_nominal_refusals={c['case']:c['actual_refusal'] for c in negative['cases']},independent_raw_diagnostic_decode=True,
      historical_failures_preserved=True,v1_same_ELF_and_original_stage03_error_retained=True,v1_whole_E2E_pass=False,v1_resolved_write_pointer_provider_observed=False,external_C_allocator_and_dynamic_loader_in_TCB=True,
      full_source608MB_bodies_read=False,full_venv_bodies_read=False,negative_raw_diagnostic_stdout_retained=True,nominal_intermediate_payloads_retained=True,
      fresh_cold_qualified=False,whole_language_qualified=False,performance_or_new_ABI_qualified=False,production_activated=False)
os.umask(0o077)
try:
    need(not OUT.exists() and OUT.parent.resolve(strict=True)==OUT.parent,'new private output')
    OUT.mkdir(mode=0o700);created=True
    review()
except BaseException as error:report['errors'].append(type(error).__name__+': '+str(error));report['traceback']=traceback.format_exc()
finally:
    try:
        for path,(raw,identity) in tuple(HELD.items()):
            need(read(Path(path),(len(raw),sha256(raw).hexdigest()))==raw and physical(Path(path).lstat())==identity,'terminal exact source input')
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report['terminal_echild']=True
        else:raise ValueError('unexpected child in data reader')
        tick();report['all_archive_and_protocol_input_bytes_physical_unchanged']=True
    except BaseException as error:report['errors'].append('terminal '+type(error).__name__+': '+str(error))
    report['elapsed_seconds']=time.monotonic()-START
    report['passed']=not report['errors'] and report.get('all505_members_read_and_matched') is True and report.get('terminal_echild') is True and report['elapsed_seconds']<180
    if created:put('RESULT.json',encode(report))
    print(json.dumps({'passed':report['passed'],'output':str(OUT),'elapsed_seconds':report['elapsed_seconds'],'errors':report['errors']},sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
