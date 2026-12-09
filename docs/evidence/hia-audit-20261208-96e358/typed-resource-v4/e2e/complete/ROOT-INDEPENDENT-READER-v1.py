"""Independently inspect the complete retained resource E2E archive; data only."""
from pathlib import Path,PurePosixPath
from hashlib import sha1,sha256
import argparse,io,json,os,stat,struct,tarfile,time,traceback
BASE=Path('/home/qq/hia-audit-96e358051fdd-verifier-resource-record-e2e-complete-evidence-v3-recovery-v2')
OUT=Path('/home/qq/hia-audit-96e358051fdd-root-resource-e2e-complete-review-v1')
PINS={'originals.tar.xz':(4883224,'69c0f89e9160372a414c6b7d0dedd3258e382f422ad39670ad4f96f0ae23e24e'),
      'MANIFEST.json':(219379,'09ccea3a8da3b00bd4299884b2f6a831ba777f0b078821ad217f42a169295ce7'),
      'DATA-REVIEW.json':(19888,'30392c591cf78d60ada22f47e98ac98f2f20533679fca09fd891f493198bf08e')}
START=time.monotonic();DEADLINE=START+180;HELD={};BODIES={};created=False
report={'schema':'hepta.audit.resource-e2e.root-complete-archive-review.v1','passed':False,'data_only':True,'product_execution':False,'source_writes':False,'budget_seconds':180,'errors':[]}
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
    original=manifest['files'];need(len(original)==manifest['original_members']==447,'original count')
    need(sum(x['bytes'] for x in original.values())==76867145,'original bytes')
    need(pin(bodies['DATA-REVIEW.json'])==manifest['data_review'],'collector review pin')
    expected=set(original)|{'MANIFEST.json','DATA-REVIEW.json'};seen=set();total=0;inventory={}
    with tarfile.open(fileobj=io.BytesIO(bodies['originals.tar.xz']),mode='r:xz') as archive:
        for member in archive:
            tick();name=member.name;p=PurePosixPath(name)
            need(name in expected and name not in seen and not p.is_absolute() and p.as_posix()==name and '..' not in p.parts,'tar name')
            need(member.isfile() and not member.sparse and member.uid==member.gid==0 and member.mtime==0,'tar file domain')
            row=original.get(name,{'bytes':PINS[name][0],'sha256':PINS[name][1],'mode':0o444}) if name not in original else original[name]
            need(member.size==row['bytes'] and 0<=member.size<=16<<20 and member.mode==row['mode'],'tar extent/mode')
            raw=archive.extractfile(member).read(member.size+1);need(pin(raw)=={k:row[k] for k in ('bytes','sha256')},'tar body '+name)
            seen.add(name);total+=len(raw);need(total<=77106412,'tar total bound');BODIES[name]=raw;inventory[name]=pin(raw)
    need(seen==expected and len(seen)==449 and total==77106412,'complete archive coverage')
    need(BODIES['MANIFEST.json']==bodies['MANIFEST.json'] and BODIES['DATA-REVIEW.json']==bodies['DATA-REVIEW.json'],'outer/inner metadata equal')
    result=obj('current/RESULT.json');baseline=obj('protocol/current-v3/BASELINE.json')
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
    need(len(rows)==9358 and sum(r['bytes'] for r in rows.values())==604161609 and len(base)==9346,'complete source sizes')
    need(source['head']==baseline['head']=='0dd6168f0ac897f25cc1d6edb7e63a1e25e4966f','actual head')
    need(source['tree']==baseline['tree']=='e8272498015ac076ce1c105b455fd9e427ecad1e','actual base tree')
    need(set(rows)==set(base)|set(baseline['new_files']) and not set(base)&set(baseline['new_files']) and len(baseline['new_files'])==12,'complete overlay domain')
    need(source['staged']=={n:{k:r[k] for k in ('git_mode','git_blob')} for n,r in base.items()},'actual index graph')
    for name,row in base.items():need(all(rows[name][k]==row[k] for k in ('bytes','sha256','git_mode','git_blob','mode')),'unchanged base '+name)
    need(tree(base)==baseline['tree'] and tree(rows)=='0563162099c63bdf794db55e90212e74becd2d92','complete logical trees')
    commit=BODIES['source-authority/DEVELOPMENT-BASE-COMMIT.raw'];match('source-authority/DEVELOPMENT-BASE-COMMIT.raw',baseline['raw_commit'])
    need(sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==source['head'],'raw commit identity')
    selected={n[7:]:b for n,b in BODIES.items() if n.startswith('source/')}
    need(len(selected)==125,'selected source count')
    for name,raw in selected.items():
        need(pin(raw)=={k:rows[name][k] for k in ('bytes','sha256')},'selected source bytes')
        need(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[name]['git_blob'],'selected source Git blob')
        need(original['source/'+name]['physical']==rows[name]['physical'],'archived selected source identity')
    for directory,count in [('support',17),('pipeline',15)]:
        data=maps[directory.upper()];need(len(data)==count,'pipeline data count')
        need({n for n in BODIES if n.startswith('current/'+directory+'/')}=={'current/'+directory+'/'+n for n in data},'complete pipeline domain')
        for name,row in data.items():match('current/'+directory+'/'+name,row)
    products=maps['PRODUCTS'];need(set(products)==set(baseline['products']) and len(products)==83,'complete reused products')
    for name,row in products.items():match('prior-products/'+name,row)
    pipeline=obj('current/pipeline/PIPELINE-RESULT.json');call=obj('current/EXECUTION-RESULT.json');actual=call['actual_call'];negative=obj('current/pipeline/RESOURCE-REFUSAL-RESULT.json')
    need(pipeline['passed'] and pipeline['native_json_frontend'] and pipeline['native_machine_code_emission'] and pipeline['native_shared_linker'],'native pipeline facts')
    need(not pipeline['host_IR_resolver_or_emitter'] and not pipeline['system_C_compiler_or_linker'] and pipeline['external_allocator_and_dynamic_loader_in_trusted_runtime'] and not pipeline['freestanding_allocation'],'TCB scope')
    need(call['passed'] and call['returncode']==0 and call['execution_timeout_seconds']==20 and actual['actual_ctypes_machine_code_call'] and actual['sealed_memfd'],'actual call facts')
    need(actual['argument']==actual['actual']==actual['expected']==42 and not actual['performance_measurement'],'one invocation only')
    match('current/actual-call.stdout',call['stdout']);match('current/actual-call.stderr',call['stderr']);need(obj('current/actual-call.stdout')==actual,'actual call original')
    library=BODIES['current/pipeline/record-example.so'];need(library==BODIES['current/pipeline/linked-unadmitted.bin'],'unadmitted/admitted bytes')
    need(pin(library)==actual['native_shared_library']=={k:pipeline['shared_library'][k] for k in ('bytes','sha256')},'loaded binary pin')
    need(pin(library)=={'bytes':13072,'sha256':'16cbb1e2a6e21e9129a4ff66077b100a59a5fa9367237f5886013467076c727b'},'known binary')
    elf_shared=elf(library,3);elf_object=elf(BODIES['current/pipeline/compile/core-json-program.o'],1)
    need(negative['passed'] and negative['stage']=='nominal' and negative['actual_refusal']=='E_HIA_LOAN: owner moved/dropped/returned while borrowed','exact original refusal')
    need(not negative['program_compile_started'] and not negative['object_or_library_created'] and not negative['diagnostic_raw_stdout_separately_persisted'],'negative boundary')
    for kind in ('admission','diagnostic'):
        capture=negative['native_capture'][kind];need(capture['returncode']==2 and capture['leader_reaped'] and capture['wall_seconds']<30 and capture['stdout_complete'] and capture['stderr_complete'] and capture['stderr_bytes']==0,'negative capture')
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
    status=carrier(BODIES['authority/current-v3-status.raw.json']);launch=carrier(BODIES['authority/current-v3-launch.raw.json'])
    need(status['job_id']=='1a259bd40e1-e37d-2182c' and status['state']=='succeeded' and status['exit_code']==0,'actual authority')
    need(status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed'] and not status['timed_out'],'durable authority')
    need(launch['job']['id']==status['job_id'] and launch['job']['request_digest']=='999b2bd878d33cf54d9e50212f2af5bc5fe0d3d27fc6c288793ba8a00bc78d1b','exact launch digest')
    old=obj('history-v2/RESULT.json');need(not old['passed'] and old['errors'] and old['elapsed_seconds']<300,'prior failure retained')
    need([x['passed'] for x in old['steps']]==[True,True,False] and [x['label'] for x in old['steps']]==labels[:3],'prior call unexecuted')
    for step in old['steps']:strict(step['process_owner'])
    strict(old['terminal_process_owner'])
    need('history-v1/RESULT.json' not in BODIES and len(BODIES['authority/history-v1-process.stderr'])==874,'prior preproduct failure retained')
    put('MEMBER-READBACK.json',encode(inventory))
    report.update(archive_pin=pin(bodies['originals.tar.xz']),manifest_pin=pin(bodies['MANIFEST.json']),all449_members_read_and_matched=True,
      original_members=447,original_member_bytes=76867145,total_members=449,total_uncompressed_bytes=total,
      actual_job=status['job_id'],exact_request_digest=launch['job']['request_digest'],actual_elapsed_seconds=result['elapsed_seconds'],
      actual_four_steps_and_five_strict_owners=True,all_five_full_map_pairs_byte_equal=True,
      full_source_files=9358,full_source_bytes=604161609,logical_tree='0563162099c63bdf794db55e90212e74becd2d92',
      selected_source_bodies_read=125,reused_product_bodies_read=83,support_bodies_read=17,pipeline_bodies_read=15,
      original_three_compile_complete_buffers=compiles,independent_ELF_object=elf_object,independent_ELF_shared=elf_shared,
      actual_argument=42,actual_return=42,exact_precompile_nominal_refusal=negative['actual_refusal'],
      historical_failures_preserved=True,external_C_allocator_and_dynamic_loader_in_TCB=True,
      full_source604MB_bodies_read=False,full_venv_bodies_read=False,negative_raw_diagnostic_stdout_retained=False,nominal_intermediate_payloads_retained=False,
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
    report['passed']=not report['errors'] and report.get('all449_members_read_and_matched') is True and report.get('terminal_echild') is True and report['elapsed_seconds']<180
    if created:put('RESULT.json',encode(report))
    print(json.dumps({'passed':report['passed'],'output':str(OUT),'elapsed_seconds':report['elapsed_seconds'],'errors':report['errors']},sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
