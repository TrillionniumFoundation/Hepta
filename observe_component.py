"""Finite native A/B. No complete cold or Runtime-pair qualification.

Four original native roots build one unchanged driver and both archive policies.
The original process owner bounds the component workload to 180+3 seconds.
"""
from __future__ import annotations
import argparse, ast, fcntl, gzip, hashlib, json, os, shutil, stat, struct
import subprocess, sys, time, traceback
from pathlib import Path
sys.dont_write_bytecode = True
HEAD = 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3'
TREE = '4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'
CANDIDATE_COMMIT = '50703155fb5593e5d402b62092489cd6e5bab40e'
CANDIDATE_GENERATION_HEAD = '307db4c5cc79d931f86914a502f2dde0895095b8'
CANDIDATE_ORIGINAL_POLICY_GIT = 'fc14affd404ab0138499dfd013b33031c31d6131'
PRIOR_ARTIFACT_LOSS = 'ad79f31a425cc0def70db93dbb7ad74c0c03a574'
CANDIDATE = dict(bytes=217398, git_blob='e1fbdc0ed0fbbfc8cc7faf328194330401ed7467', sha256='76b01a2c076733d744b50118b3d2812ad72ad05215f312537bb21615447b8ac8')
ORIGINAL = dict(bytes=218095, git_blob='9e25e4121e0c444e3d552cf2112bff8a9b2678b5', sha256='1f19a143d9df440e63ec56b28d7db7f5866aa6708538b53ce9a3ef5057189207')
UNCHANGED_DRIVER = dict(bytes=375043, git_blob='753d0cc5b3206d9e9297851e53df910f779f785b', sha256='d15aa49f56370ca3504f09ee880807856564853f193cb5a87d1d557a90df42fe')
ENV = dict(PATH='/usr/bin:/bin', LANG='C', LC_ALL='C', TZ='UTC', PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0')
U64 = (1 << 64) - 1
DURABLE = None
MAX_COMPRESSED = 12 << 20
RESERVE = 4 << 20

def durable_begin(path, create):
    global DURABLE
    selected=Path(path).absolute()
    anchor=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4')
    require(selected.is_relative_to(anchor),'durable evidence must use retained task volume')
    if create:
        require(not selected.exists() and shutil.disk_usage(selected.parent).free>=MAX_COMPRESSED+RESERVE,
                'new durable directory and 16 MiB actual evidence space required')
        selected.mkdir(mode=0o700); (selected/'objects').mkdir(mode=0o700)
    else: require(selected.is_dir() and (selected/'objects').is_dir(),'durable parent capture absent')
    DURABLE=selected

def persist(role,raw,mode=0o600):
    if DURABLE is None: return
    info=pin(raw); target=DURABLE/'objects'/(info['git_blob']+'.gz')
    if target.exists():
        encoded=read(target); require(gzip.decompress(encoded)==raw,'existing durable object differs')
    else:
        encoded=gzip.compress(raw,compresslevel=6,mtime=0)
        used=sum(p.stat().st_size for p in (DURABLE/'objects').iterdir())
        require(used+len(encoded)<=MAX_COMPRESSED and shutil.disk_usage(DURABLE).free>=len(encoded)+RESERVE,
                'durable evidence bound or reserved space exhausted')
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,'wb') as stream:
            stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
        require(gzip.decompress(read(target))==raw,'durable full object readback differs')
        directory=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(directory)
        finally: os.close(directory)
    event=dict(role=role,raw=info,mode=mode,object=target.name,compressed=pin(encoded),pid=os.getpid())
    fd=os.open(DURABLE/'CAPTURES.jsonl',os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'ab') as stream:
        stream.write(wire(event)); stream.flush(); os.fsync(stream.fileno())

def persist_small(path,name):
    path=Path(path)
    if not path.is_file(): return
    raw=read(path); persist(name,raw,stat.S_IMODE(path.stat().st_mode)); target=DURABLE/name
    if target.exists():
        require(read(target)==raw,'fixed durable original differs'); return
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())

def durable_check():
    events=[json.loads(line) for line in read(DURABLE/'CAPTURES.jsonl').splitlines()]; seen={}
    for event in events:
        name=event['object']
        if name not in seen:
            encoded=read(DURABLE/'objects'/name); raw=gzip.decompress(encoded)
            require(pin(encoded)==event['compressed'] and pin(raw)==event['raw'],'durable object readback differs')
            seen[name]=event['raw']
        else: require(seen[name]==event['raw'],'durable object alias differs')
    return dict(events=len(events),unique_objects=len(seen),raw_unique_bytes=sum(x['bytes'] for x in seen.values()),
                compressed_bytes=sum(p.stat().st_size for p in (DURABLE/'objects').iterdir()),
                full_object_readback=True,manifest=pin(read(DURABLE/'CAPTURES.jsonl')))

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()

def write(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, mode)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    os.chmod(path, mode)
    require(Path(path).read_bytes() == raw, 'published bytes differ')
    persist(str(path),raw,mode)
    return pin(raw)

def identity(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns]

def read(path):
    path = Path(path); before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'ordinary single-link file required')
    fd = os.open(path, os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        require(identity(os.fstat(fd)) == identity(before), 'opened identity differs')
        chunks=[]
        while True:
            block=os.read(fd,65536)
            if not block: break
            chunks.append(block)
        require(identity(os.fstat(fd)) == identity(before) == identity(path.lstat()), 'file changed during read')
        return b''.join(chunks)
    finally: os.close(fd)

def git(root,*args):
    p=subprocess.run(['/usr/bin/git','-C',str(root),*args],env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    require(p.returncode == 0 and not p.stderr,'source identity command failed')
    return p.stdout

def snapshot(root):
    require(git(root,'rev-parse','HEAD').decode().strip()==HEAD,'source HEAD differs')
    require(git(root,'rev-parse','HEAD^{tree}').decode().strip()==TREE,'source tree differs')
    raw=git(root,'cat-file','commit',HEAD)
    require(hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==HEAD,'raw commit differs')
    require(git(root,'status','--porcelain')==b'','source checkout not clean')
    rows=[]
    for item in git(root,'ls-tree','-rz','--full-tree',HEAD).split(b'\0'):
        if not item: continue
        header,name=item.split(b'\t',1); mode,kind,blob=header.decode().split(); path=name.decode()
        require(kind=='blob' and mode in ('100644','100755'),'source mode unsupported')
        st=(root/path).lstat(); observed=pin(read(root/path))
        require(observed['git_blob']==blob and stat.S_IMODE(st.st_mode)==(int(mode,8)&0o777),'source bytes/mode: '+path)
        rows.append(dict(path=path,mode=mode,**observed,physical=identity(st)))
    total=sum(row['bytes'] for row in rows)
    require(len(rows)==11239 and total==704286500,'complete source inventory differs')
    return dict(head=HEAD,tree=TREE,files=len(rows),bytes=total,entries=rows)

def check_fd(fd,raw,executable=False):
    st=os.fstat(fd)
    require(stat.S_ISREG(st.st_mode) and st.st_size==len(raw) and stat.S_IMODE(st.st_mode)==(0o500 if executable else 0o400) and fcntl.fcntl(fd,1034)&15==15 and os.pread(fd,len(raw)+1,0)==raw,'sealed input differs')

def sealed(name,raw,executable=False):
    fd=os.memfd_create(name,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        view=memoryview(raw)
        while view:
            amount=os.write(fd,view); require(amount>0,'sealed write failed'); view=view[amount:]
        os.fchmod(fd,0o500 if executable else 0o400); os.lseek(fd,0,os.SEEK_SET)
        fcntl.fcntl(fd,1033,15); check_fd(fd,raw,executable)
        return fd
    except BaseException: os.close(fd); raise

def load_decoder(root):
    path=root/'tools/qualify_hia_cold_qualification_codec_lz.py'; raw=read(path)
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='decode']
    require(len(nodes)==1,'unique original independent decoder')
    ns=dict(struct=struct,OLD=b'HIAQAZ01',NEW=b'HIAQAZ02',MAX_RAW=65504,MAX_ENCODED=65536)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns)
    return ns['decode'],pin(raw)

def fingerprint(raw):
    value=14695981039346656037; at=0
    while len(raw)-at>=8:
        value=((value^struct.unpack_from('<Q',raw,at)[0])*1099511628211)&U64; at+=8
    for byte in raw[at:]: value=((value^byte)*1099511628211)&U64
    return value

def decode_journal(raw,decode):
    at=0; parts=[]; boundaries={}; cache={}; counts=dict(physical_chunks=0,backrefs=0,raw_chunks=0)
    while at<len(raw):
        require(len(raw)-at>=33,'partial physical chunk')
        magic,size,payload,mode=struct.unpack_from('<8s3Q',raw,at)
        require(1<=size<=65504,'chunk size')
        if magic==b'HIAQAZ03':
            require(payload==8 and mode==3 and len(raw)-at>=40,'backref header')
            prior=struct.unpack_from('<Q',raw,at+32)[0]
            require(prior in boundaries and at-prior>=64,'prior complete raw chunk required')
            encoded,original=boundaries[prior]
            require(len(encoded)>=64 and prior+len(encoded)<=at and len(original)==size,'backref extent')
            key=fingerprint(encoded)
            require(cache.get(key&8191)==(key,prior+1,len(encoded)),'original bounded backref cache')
            part=decode(encoded); require(part==original,'backref decode'); count=40; counts['backrefs']+=1
        else:
            require(magic in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504 and payload+32<=len(raw)-at,'chunk extent')
            count=payload+32; encoded=raw[at:at+count]; part=decode(encoded)
            require(len(part)==size,'decoded extent'); boundaries[at]=(encoded,part)
            if count>=64:
                key=fingerprint(encoded); cache[key&8191]=(key,at+1,count)
            counts['raw_chunks']+=1
        parts.append(part); counts['physical_chunks']+=1; at+=count
    return b''.join(parts),counts

def plans(Plan):
    sample=bytes(range(256))*4; boundary=Plan(); imported=boundary.imported('sample')
    for amount in (0,1,7,8,15,31,32,63,64,65,127,128,255,511,512,960,1008,1016,1023,1024,1025,1088,16320,16384,16385):
        raw=bytes((i*73+amount)&255 for i in range(amount))
        item=boundary.literal(raw,'boundary-'+str(amount)); view=boundary.slice(item,0,amount)
        boundary.compare(item,view); length=boundary.length(view); boundary.word(length,0,amount)
        if amount in (0,1024,1025,16385): boundary.publish(view,'payload-'+str(amount)+'.bin')
        boundary.drop(item,view,length)
    joined=boundary.concat(imported,imported); digest=boundary.sha256(joined)
    expected=boundary.literal(hashlib.sha256(sample*2).digest()); boundary.compare(digest,expected)
    boundary.publish(joined,'joined.bin'); boundary.drop(imported,joined,digest,expected)
    mixed=Plan()
    for index in range(2048):
        amount=(1,8,24,64,128,511,512,1024)[index%8]
        item=mixed.literal(bytes((i*37+index%16)&255 for i in range(amount)),'small-'+str(index))
        length=mixed.length(item); mixed.word(length,0,amount); mixed.drop(item,length)
    return [('boundaries',boundary,sample,('old','new')),('small-records',mixed,sample,('new','old'))]

def expected_journal(plan,sample):
    handles={}; parts=[]; publications={}; eligible=0
    for index,(record,_) in enumerate(plan.nodes):
        op,identifier,argc,payload_size=struct.unpack_from('<4Q',record)
        args=struct.unpack_from('<'+'Q'*argc,record,32); payload=record[32+argc*8:]
        require(len(payload)==payload_size,'plan payload differs'); result=b''
        if op==1:
            require(payload==b'sample' and not args,'finite import'); result=sample
        elif op==2:
            require(not args,'finite literal'); result=payload
        elif op==3:
            item,offset,count=args; value=handles[item]
            count=len(value)-offset if count==U64 else count
            require(offset<=len(value) and count<=len(value)-offset,'finite slice'); result=value[offset:offset+count]
        elif op==4:
            require(args and not payload,'finite concat'); result=b''.join(handles[item] for item in args)
        elif op==6:
            require((handles[args[0]]!=handles[args[1]])==bool(args[2]),'finite compare expectation')
        elif op==7:
            item,offset,width,value,mask=args
            require(int.from_bytes(handles[item][offset:offset+width],'little')&mask==value,'finite word expectation')
        elif op==10: result=struct.pack('<Q',len(handles[args[0]]))
        elif op==11:
            for item in args: del handles[item]
        elif op==12:
            name=payload.decode('ascii'); require(name not in publications,'unique publication'); publications[name]=handles[args[0]]
        elif op==13: result=hashlib.sha256(handles[args[0]]).digest()
        else: raise ValueError('operation outside finite oracle: '+str(op))
        if identifier:
            require(identifier not in handles,'oracle handle identity'); handles[identifier]=result
        body=record[32:]; eligible+=int(payload_size==0 and 1<=len(body)<=32)
        parts.extend((struct.pack('<8s7Q',b'HIAQJL01',index,op,identifier,argc,payload_size,len(result),0),body,result))
    require(not handles,'finite plan retained live handles')
    return b''.join(parts),publications,eligible

def component(args):
    durable_begin(args.durable,False)
    root=Path(args.source).resolve(strict=True); candidate=Path(args.candidate).resolve(strict=True); output=Path(args.output).resolve(strict=True)
    require(pin(read(candidate))==CANDIDATE,'complete candidate HIA differs')
    require(pin(read(root/'examples/hia_bootstrap/cold_master_archive.hepta'))==ORIGINAL,'complete original archive HIA differs')
    require(pin(read(root/'examples/hia_bootstrap/cold_qualification_driver.hepta'))==UNCHANGED_DRIVER,'unchanged original driver HIA differs')
    request=json.loads(read(Path(args.owner_request)))
    require(request['qualification_seconds']==180 and request['cleanup_seconds']==3,'component owner budgets differ')
    deadline=request['deadline_ns']; sys.path.insert(0,str(root))
    from tools.generate_hia_cold_qualification_plan import Plan
    from tools.hia_native_seed_test_support import NativeSeeds,PINS
    report=dict(schema='hepta.audit.native-archive-lz-branches-component.v1',passed=False,source_head=HEAD,source_tree=TREE,
                retained_harness_prior_artifact_loss=PRIOR_ARTIFACT_LOSS,
                retained_harness_prior_wide_component_evidence='e38545051bbcf79ced6cb8ca5d41c3c66dcfe59e',
                candidate_commit=CANDIDATE_COMMIT,candidate=CANDIDATE,original=ORIGINAL,owner_deadline_ns=deadline,
                candidate_generation_head=CANDIDATE_GENERATION_HEAD,original_policy_git=CANDIDATE_ORIGINAL_POLICY_GIT,
                unchanged_driver=UNCHANGED_DRIVER,archive_only_comparison=True,
                body_seconds=180,cleanup_seconds=3,native_compiler_calls=[],native_controls=[],pairs=[],
                whole_cold_qualified=False,runtime_pair_qualified=False,native_execution_result_caching=False,
                timing_scope='one finite pair per plan, opposite orders; no whole-cold/statistical speedup claim')
    log=(output/'events.jsonl').open('x',buffering=1); begin=time.monotonic_ns()
    products,inputs,calls=[output/name for name in ('products','inputs','calls')]
    for folder in (products,inputs,calls): folder.mkdir(mode=0o700)
    published={}
    def save():
        report['elapsed_ns']=time.monotonic_ns()-begin
        (output/'COMPONENT-RESULT.json').write_bytes(wire(report))
        persist('component-result-checkpoint',wire(report))
    def publish(name,raw,executable=False):
        require(name not in published,'duplicate component product'); path=products/name
        published[name]=write(path,raw,0o500 if executable else 0o400); report['products']=dict(published); return path
    def remaining(maximum):
        left=(deadline-time.monotonic_ns())/1e9
        require(left>0,'original component deadline reached before next call'); return min(maximum,left)

    class CapturedSeeds(NativeSeeds):
        def invoke(self,tool,raw,*argv):
            tool=Path(tool).absolute(); require(tool.parent in (self.output,products),'compiler must be this run private product')
            executable=read(tool); index=len(report['native_compiler_calls']); folder=calls/('compile-%03d'%index)
            persist('compiler-executable:'+str(tool),executable,0o500)
            folder.mkdir(mode=0o700); write(folder/'input.bin',raw); fd=sealed('component-compiler',executable,True)
            row=dict(index=index,tool=str(tool),tool_pin=pin(executable),argv=list(argv),input=pin(raw),timeout_seconds=30)
            report['native_compiler_calls'].append(row); started=time.monotonic_ns()
            try:
                child=subprocess.run(['/proc/self/fd/'+str(fd),*argv],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(fd,),timeout=remaining(30),env=dict(PATH='',LANG='C',LC_ALL='C',TZ='UTC'))
                row.update(returncode=child.returncode,elapsed_ns=time.monotonic_ns()-started,stdout=write(folder/'stdout.bin',child.stdout),stderr=write(folder/'stderr.bin',child.stderr))
                check_fd(fd,executable,True); require(read(tool)==executable,'compiler product changed')
                require(child.returncode==0 and child.stdout and not child.stderr,'actual native compile failed')
                log.write(wire(dict(kind='compiler',**row)).decode()); return child.stdout
            except subprocess.TimeoutExpired as exc:
                row.update(timed_out=True,elapsed_ns=time.monotonic_ns()-started,stdout=write(folder/'stdout.bin',exc.stdout or b''),stderr=write(folder/'stderr.bin',exc.stderr or b'')); raise
            finally: os.close(fd); save()

    def call_native(name,image,stdin,fds):
        persist('native-executable:'+name,image,0o500)
        folder=calls/name; folder.mkdir(mode=0o700); write(folder/'request.bin',stdin)
        held=[]; started=time.monotonic_ns(); row=dict(name=name,image=pin(image),request=pin(stdin),timeout_seconds=183)
        report['native_controls'].append(row)
        try:
            held.append((sealed(name+'-image',image,True),image,True)); held.append((sealed(name+'-request',stdin),stdin,False))
            child=subprocess.run(['/proc/self/fd/'+str(held[0][0])],stdin=held[1][0],stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=tuple(fds)+tuple(x[0] for x in held),timeout=remaining(183),env=dict(PATH='',LANG='C',LC_ALL='C',TZ='UTC'))
            row.update(returncode=child.returncode,elapsed_ns=time.monotonic_ns()-started,stdout=write(folder/'stdout.bin',child.stdout),stderr=write(folder/'stderr.bin',child.stderr))
            for fd,raw,executable in held: check_fd(fd,raw,executable)
            log.write(wire(dict(kind='component',**row)).decode()); return child,row
        except subprocess.TimeoutExpired as exc:
            row.update(timed_out=True,elapsed_ns=time.monotonic_ns()-started,stdout=write(folder/'stdout.bin',exc.stdout or b''),stderr=write(folder/'stderr.bin',exc.stderr or b'')); raise
        finally:
            for fd,_,_ in reversed(held): os.close(fd)
            save()

    def run_driver(group,tag,image,plan,sample):
        folder=output/(group+'-'+tag); folder.mkdir(mode=0o700)
        phase=folder/'phase'; phase.mkdir(mode=0o700); fds=[]; held=[]
        try:
            directory=os.open(phase,os.O_RDONLY|os.O_DIRECTORY); fds.append(directory); imports=[]
            for alias,raw in (('fast',fast_root),('cold',cold_root),('sample',sample)):
                fd=sealed(alias,raw,alias!='sample'); held.append((fd,raw,alias!='sample')); fds.append(fd); imports.append((alias,fd,raw))
            plan_raw=plan.pack(); plan_fd=sealed('component-plan',plan_raw); fds.append(plan_fd); held.append((plan_fd,plan_raw,False))
            journal_fd=os.open(phase/'evidence.hiaqj',os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600); fds.append(journal_fd)
            raw=struct.pack('<11Q',int.from_bytes(b'HIAQDR01','little'),os.getpid(),deadline,directory,imports[0][1],imports[1][1],plan_fd,journal_fd,len(imports),len(plan_raw),len(plan.nodes))
            raw+=hashlib.sha256(plan_raw).digest()+bytes(8)
            for alias,fd,value in imports:
                raw+=struct.pack('<4Q',fd,len(value),len(alias),0)+hashlib.sha256(value).digest()+alias.encode().ljust(128,b'\0')
            child,row=call_native(group+'-'+tag+'-driver',image,raw,fds)
            for fd,value,executable in held: check_fd(fd,value,executable)
            actual=read(phase/'evidence.hiaqj')
            for item in phase.iterdir():
                persist('driver-phase:'+group+'-'+tag+'/'+item.name,read(item),stat.S_IMODE(item.stat().st_mode))
            require(child.returncode==0 and not child.stderr and len(child.stdout)==64,'native driver did not complete')
            require(child.stdout[:8]==b'HIAQOK01' and struct.unpack_from('<3Q',child.stdout,8)==(len(plan.nodes),len(plan_raw),len(actual)) and child.stdout[32:]==hashlib.sha256(actual).digest(),'native driver actual receipt differs')
            write(folder/'plan.bin',plan_raw); write(folder/'receipt.bin',child.stdout)
            return folder,actual,child.stdout,row
        finally:
            for fd in reversed(fds): os.close(fd)

    def run_archive(name,phase,plan_raw,nodes,receipt,image,expected_exit):
        folder=output/(name+'-archive'); folder.mkdir(mode=0o700); fds=[]; held=[]
        try:
            directory=os.open(phase,os.O_RDONLY|os.O_DIRECTORY); fds.append(directory)
            journal=os.open(phase/'evidence.hiaqj',os.O_RDONLY|os.O_NOFOLLOW); fds.append(journal)
            receipt_fd=sealed('actual-driver-receipt',receipt); fds.append(receipt_fd); held.append((receipt_fd,receipt,False))
            plan_fd=sealed('archive-plan',plan_raw); fds.append(plan_fd); held.append((plan_fd,plan_raw,False))
            archive_fd=os.open(folder/'evidence.hiaqar',os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600); fds.append(archive_fd)
            raw=struct.pack('<10Q',int.from_bytes(b'HIAQARQ1','little'),os.getpid(),deadline,directory,journal,receipt_fd,plan_fd,len(plan_raw),nodes,archive_fd)
            raw+=hashlib.sha256(plan_raw).digest()+bytes(16)
            child,row=call_native(name+'-archiver',image,raw,fds)
            for fd,value,executable in held: check_fd(fd,value,executable)
            archive_raw=read(folder/'evidence.hiaqar'); row['archive']=pin(archive_raw)
            persist('archive:'+name,archive_raw,stat.S_IMODE((folder/'evidence.hiaqar').stat().st_mode))
            require(child.returncode==expected_exit and not child.stderr,'native archive result differs')
            if expected_exit:
                require(child.stdout==b'' and archive_raw==b'','rejected archive published success/archive bytes'); return row
            require(len(child.stdout)==128 and child.stdout[:8]==b'HIAQAS01','native archive success receipt missing')
            count,size,actual_nodes=struct.unpack_from('<3Q',child.stdout,8)
            require(size==len(archive_raw) and actual_nodes==nodes and child.stdout[32:64]==hashlib.sha256(plan_raw).digest() and child.stdout[64:96]==receipt[32:] and child.stdout[96:]==hashlib.sha256(archive_raw).digest(),'native archive complete receipt mismatch')
            require(archive_raw[:64]==b'HIAQAR01'+struct.pack('<3Q',count,nodes,len(plan_raw))+hashlib.sha256(plan_raw).digest(),'native archive header mismatch')
            at=64; members={}
            for _ in range(count):
                require(len(archive_raw)-at>=176,'native archive partial member')
                n,size=struct.unpack_from('<2Q',archive_raw,at)
                require(1<=n<=127 and size<=len(archive_raw)-at-176,'native archive member extent')
                name_raw=archive_raw[at+48:at+176]; require(name_raw[n:]==bytes(128-n),'native archive name padding')
                member=name_raw[:n].decode('ascii'); require(member not in members,'native archive duplicate member')
                payload=archive_raw[at+176:at+176+size]
                require(hashlib.sha256(payload).digest()==archive_raw[at+16:at+48] and read(phase/member)==payload,'native archive actual member differs')
                members[member]=pin(payload); at+=176+size
            require(at==len(archive_raw) and sorted(members)==sorted(p.name for p in phase.iterdir()),'native archive inventory incomplete')
            require(stat.S_IMODE(phase.stat().st_mode)==0o500 and all(stat.S_IMODE(p.stat().st_mode)==0o400 for p in phase.iterdir()) and stat.S_IMODE((folder/'evidence.hiaqar').stat().st_mode)==0o400,'native archive final modes differ')
            row['members']=members; return row
        finally:
            for fd in reversed(fds): os.close(fd)

    try:
        bootstrap=root/'native/bootstrap/linux-x86_64/bin'; seeds=CapturedSeeds(root,bootstrap,output/'construction')
        report['independent_native_seed_roots']=dict(PINS)
        fast_root=read(bootstrap/'hia-independent-subprocess'); cold_root=read(bootstrap/'hia-cold-process-owner')
        require(hashlib.sha256(fast_root).hexdigest()=='85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b' and hashlib.sha256(cold_root).hexdigest()=='73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3','actual aa912 process roots differ')
        report['process_roots']=dict(fast=pin(fast_root),cold=pin(cold_root)); source_rows={}
        def source(name):
            raw=read(root/'examples/hia_bootstrap'/(name+'.hepta')); source_rows[name]=pin(raw); return raw
        def native_packer(name,profile):
            flat=seeds.compile(source(name),profile)
            raw=seeds.invoke(seeds.output/'hia-seed-filter-pack',b'HIAFLT01'+struct.pack('<Q',len(flat))+flat)
            return publish(name,raw,True)
        driver_packer=native_packer('cold_qualification_driver_packer','v1')
        archive_packer=native_packer('cold_master_archive_packer','v1')
        fallback=seeds.compile(source('cold_sha256_stream'),'word')
        fast=seeds.compile(source('cold_sha256_nonalias_rolling'),'cold-endian-shift')
        sha_packer=native_packer('cold_sha256_alias_packer','word')
        sha=seeds.invoke(sha_packer,b'HIASHA01'+struct.pack('<2Q',len(fallback),len(fast))+fallback+fast); publish('sha.flat',sha)
        driver_source=source('cold_qualification_driver')
        write(inputs/'unchanged-driver.hepta',driver_source,0o400)
        driver_flat=seeds.compile(driver_source,'cold-bulk-word'); publish('unchanged-driver.flat',driver_flat)
        driver=seeds.invoke(driver_packer,b'HIAQDP01'+struct.pack('<2Q',len(driver_flat),len(sha))+driver_flat+sha)
        require(driver==read(bootstrap/'hia-cold-qualification-driver'),'rebuilt original differs from actual aa912 bootstrap')
        publish('unchanged-driver',driver,True)
        archives={}
        for tag,raw in (('old',source('cold_master_archive')),('new',read(candidate))):
            write(inputs/(tag+'-archive.hepta'),raw,0o400)
            flat=seeds.compile(raw,'cold-bulk-word'); publish(tag+'-archive.flat',flat)
            image=seeds.invoke(archive_packer,b'HIAQAP01'+struct.pack('<2Q',len(flat),len(sha))+flat+sha)
            publish(tag+'-archiver',image,True); archives[tag]=image
        report['generated_source_inputs']=source_rows; decode,decoder_pin=load_decoder(root); report['independent_codec_decoder']=decoder_pin
        print('ACTUAL_NATIVE_CONSTRUCTION_COMPLETE',len(report['native_compiler_calls']),flush=True)
        for group,plan,sample,order in plans(Plan):
            expected,publications,eligible=expected_journal(plan,sample)
            pair=dict(name=group,nodes=len(plan.nodes),order=list(order),retained_coalescing_eligible_records=eligible,expected_logical_journal=pin(expected),lanes={})
            write(inputs/(group+'.plan'),plan.pack(),0o400); write(inputs/(group+'.expected-journal'),expected,0o400); report['pairs'].append(pair)
            for tag in order:
                folder,physical,receipt,row=run_driver(group,tag,driver,plan,sample)
                logical,counts=decode_journal(physical,decode); require(logical==expected,'complete logical journal differs from finite independent oracle')
                phase=folder/'phase'
                require(sorted(p.name for p in phase.iterdir())==sorted(['evidence.hiaqj',*publications]),'driver publication inventory differs')
                for name,value in publications.items(): require(read(phase/name)==value,'actual native publication differs')
                pair['lanes'][tag]=dict(driver=row,physical_journal=pin(physical),logical_journal=pin(logical),**counts)
                pair['lanes'][tag]['archive']=run_archive(group+'-'+tag,phase,plan.pack(),len(plan.nodes),receipt,archives[tag],0)
                if group=='boundaries':
                    corrupted=output/(group+'-'+tag+'-changed-journal'); corrupted.mkdir(mode=0o700)
                    for item in phase.iterdir():
                        value=read(item)
                        if item.name=='evidence.hiaqj':
                            changed=bytearray(value); changed[-1]^=1; value=bytes(changed)
                        write(corrupted/item.name,value)
                    pair['lanes'][tag]['changed_journal_refusal']=run_archive(group+'-'+tag+'-changed',corrupted,plan.pack(),len(plan.nodes),receipt,archives[tag],74)
            require(read(output/(group+'-old')/'phase'/'evidence.hiaqj')==read(output/(group+'-new')/'phase'/'evidence.hiaqj'),'matched archive inputs differ in complete physical journal')
            require(read(output/(group+'-old')/'receipt.bin')==read(output/(group+'-new')/'receipt.bin'),'matched archive inputs differ in complete driver receipt')
            require(read(output/(group+'-old-archive')/'evidence.hiaqar')==read(output/(group+'-new-archive')/'evidence.hiaqar'),'complete native archive bytes differ')
            require(read(calls/(group+'-old-archiver')/'stdout.bin')==read(calls/(group+'-new-archiver')/'stdout.bin'),'complete native archive receipts differ')
            require(pair['lanes']['old']['archive']['members']==pair['lanes']['new']['archive']['members'],'native archive complete member maps differ')
            for field in ('physical_journal','logical_journal','physical_chunks','backrefs','raw_chunks'):
                require(pair['lanes']['old'][field]==pair['lanes']['new'][field],'matched driver journal field differs: '+field)
            pair['complete_physical_inputs_and_archive_outputs_equal']=True
            pair['single_pair_driver_ratio']=pair['lanes']['old']['driver']['elapsed_ns']/pair['lanes']['new']['driver']['elapsed_ns']
            pair['single_pair_archive_ratio']=pair['lanes']['old']['archive']['elapsed_ns']/pair['lanes']['new']['archive']['elapsed_ns']
            save(); print('ACTUAL_NATIVE_PAIR_COMPLETE',group,len(plan.nodes),eligible,flush=True)
        report['loaded_source_modules']={}
        for name,module in list(sys.modules.items()):
            location=getattr(module,'__file__',None)
            if name=='tools' or name.startswith('tools.'):
                if name=='tools' and location is None:
                    paths=[str(Path(p).resolve()) for p in module.__path__]
                    require(paths==[str(root/'tools')],'namespace tools search path differs')
                    report['loaded_source_modules'][name]=dict(namespace_only=True,paths=paths)
                    continue
                require(location is not None and Path(location).resolve().is_relative_to(root),'loaded dependency outside actual source')
                report['loaded_source_modules'][name]=dict(path=str(Path(location).resolve().relative_to(root)),**pin(read(location)))
        report['passed']=True
    except BaseException:
        report['error']=traceback.format_exc(); raise
    finally: save(); log.close()
    return 0

def observe(args):
    durable_begin(args.durable,True)
    root=Path(args.source).resolve(strict=True); candidate=Path(args.candidate).resolve(strict=True); output=Path(args.output).absolute()
    require(not output.exists() and not output.is_relative_to(root),'new independent output required')
    require(shutil.disk_usage(output.parent).free>=256<<20,'component space preflight')
    output.mkdir(mode=0o700)
    report=dict(schema='hepta.audit.native-archive-lz-branches-owner.v1',passed=False,source=str(root),source_head=HEAD,source_tree=TREE,
                retained_harness_prior_artifact_loss=PRIOR_ARTIFACT_LOSS,
                retained_harness_prior_wide_component_evidence='e38545051bbcf79ced6cb8ca5d41c3c66dcfe59e',
                candidate_commit=CANDIDATE_COMMIT,candidate=pin(read(candidate)),observer=pin(read(__file__)),
                candidate_generation_head=CANDIDATE_GENERATION_HEAD,archive_only_comparison=True,
                whole_cold_qualified=False,runtime_pair_qualified=False,body_seconds=180,cleanup_seconds=3)
    before=None; started=time.monotonic_ns()
    try:
        require(report['candidate']==CANDIDATE,'candidate differs before ownership')
        before=snapshot(root); write(output/'before.SOURCE.json.gz',gzip.compress(wire(before),mtime=0))
        report['before']={key:before[key] for key in ('head','tree','files','bytes')}; report['before']['map']=pin(wire(before))
        sys.path.insert(0,str(root))
        from tools import hia_selfhost_process_owner as owner
        inner=output/'component'; inner.mkdir(mode=0o700)
        command=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--inner','--source',str(root),'--candidate',str(candidate),'--output',str(inner),'--owner-request',str(output/'owner.json.request.json'),'--durable',str(DURABLE)]
        receipt=owner.run_owned(command,cwd=str(output),env=dict(ENV),stdout_path=output/'component.stdout',stderr_path=output/'component.stderr',receipt_path=output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
        report['owner']=receipt
        for name in ('owner.json','owner.json.request.json','owner.json.stdout.log','owner.json.stderr.log','component.stdout','component.stderr'):
            persist_small(output/name,name)
        persist_small(inner/'COMPONENT-RESULT.json','COMPONENT-RESULT.json')
        require(receipt.get('status')=='OWNED_PROCESS_COMPLETED' and receipt.get('returncode')==0 and receipt.get('supervisor_returncode')==0 and receipt.get('cleanup',{}).get('complete') is True and receipt.get('cleanup',{}).get('observed_echild') is True,'component owner did not return complete success')
        component_result=read(inner/'COMPONENT-RESULT.json'); report['component_result']=pin(component_result)
        require(json.loads(component_result)['passed'] is True,'finite native component failed')
        require(pin(read(candidate))==report['candidate'] and pin(read(__file__))==report['observer'],'candidate/observer changed')
        report['passed']=True
    except BaseException: report['error']=traceback.format_exc()
    finally:
        try:
            after=snapshot(root); write(output/'after.SOURCE.json.gz',gzip.compress(wire(after),mtime=0))
            report['after']={key:after[key] for key in ('head','tree','files','bytes')}; report['after']['map']=pin(wire(after))
            report['source_bytes_modes_and_physical_unchanged']=before==after
            if before!=after: report['passed']=False
        except BaseException:
            report['source_after_error']=traceback.format_exc(); report['passed']=False
        report['elapsed_ns']=time.monotonic_ns()-started; write(output/'RESULT.json',wire(report))
        persist_small(output/'RESULT.json','RESULT.json')
        custody=durable_check()
        target=DURABLE/'CUSTODY.json'
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,'wb') as stream:
            stream.write(wire(custody)); stream.flush(); os.fsync(stream.fileno())
        print(json.dumps(dict(passed=report['passed'],result=str(output/'RESULT.json'),result_pin=pin(wire(report)))),flush=True)
    return 0 if report['passed'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True); parser.add_argument('--candidate',required=True)
    parser.add_argument('--output',required=True); parser.add_argument('--durable',required=True)
    parser.add_argument('--owner-request'); parser.add_argument('--inner',action='store_true')
    selected=parser.parse_args()
    raise SystemExit(component(selected) if selected.inner else observe(selected))
