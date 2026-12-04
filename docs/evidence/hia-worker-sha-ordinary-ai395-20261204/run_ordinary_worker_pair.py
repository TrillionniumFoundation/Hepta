"""Explicit component A/B through original HIA packers and full Worker startup.

The current installation is immutable input.  Two private entries receive the
same request and fresh equal-layout state roots.  Both retain all 168 role
checks and ordinary bootstrap.  This is not a new release/cold qualification.
"""
from pathlib import Path
import fcntl
import hashlib
import importlib.abc
import importlib.util
import json
import os
import resource
import stat
import struct
import subprocess
import sys
import time
import traceback
import types

F=Path('/home/qq/HeptaRuntimeTasks/hia-worker-alias-final-b0dd-20261203-b1359-v1')
SOURCE=F/'page-source-v1'
INSTALL=F/'worker-install-v2/private/native-installation'
AB=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-inline-native-ab-20261204-b1359-v1')
PREFLIGHT=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-ab-inputs-20261204-b1359-v3')
PREFLIGHT_SOURCE=PREFLIGHT.with_name(PREFLIGHT.name+'-reader.py')
OUT=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-native-pair-20261204-b1359-v1')
PREFLIGHT_SHA='bc0aca5b9196a7ef3c26e9429b313caae3fc5cedec71e7c65ccd156cf873c985'
COMPONENT_SHA='bad00093a7e5d2833df5b53d7059a816d0a014c46492613195c787fb51c10d50'
OWNER_SHA='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
B3_SHA='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
COLD_SHA='b1e0d003141edb82648afa7a72f5ceb55e802c6a5f13fa3e757d3a14b16a7ea9'
INDEX_SHA='36ed25a5ba031b38bf97f5aeb953c0b4106b02dc5af722669d4b2346d564a660'
CANDIDATE='d01dbd7f25d0f25fc8b2594c7138f4ef4bf6b248'
CATALOG='bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26'
QUALIFICATION_SECONDS=120
NATIVE_HELPERS=('hia_selfhost_limits','hia_selfhost_contract','hia_selfhost_cases','hia_selfhost_child','qualify_hia_selfhost')

def require(ok,why):
    if not ok:
        raise ValueError(why)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def wire(value):
    return canonical(value)+b'\n'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def physical(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def capture(path,sha=None,cap=16<<20):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()
                and before.st_size<=cap,'regular owned captured input: '+str(path))
        chunks=[]
        while True:
            raw=os.read(fd,1<<20)
            if not raw:
                break
            chunks.append(raw)
        raw=b''.join(chunks)
        require(len(raw)==before.st_size and (sha is None or digest(raw)==sha),'complete input: '+str(path))
        require(physical(before)==physical(os.fstat(fd))==physical(path.lstat()),'captured path changed')
        return raw,{'path':str(path),'bytes':len(raw),'sha256':digest(raw),'physical':physical(before)}
    finally:
        os.close(fd)

def create(path,raw,mode=0o400):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno());os.fchmod(stream.fileno(),mode)

def module(name,path,expected):
    require(name not in sys.modules,'foreign preloaded module: '+name)
    raw,pin=capture(path,expected)
    value=types.ModuleType(name);value.__file__=str(path);value.__package__=name.rpartition('.')[0]
    sys.modules[name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__)
    require(capture(path,expected)[1]==pin,'source changed around captured compilation')
    return value,pin

def check_pins(pins):
    for pin in pins:
        require(capture(pin['path'],pin['sha256'])[1]==pin,'terminal captured source/image drift')

def original_reader():
    reader,pin=module('ordinary_input_readback',PREFLIGHT_SOURCE,PREFLIGHT_SHA)
    return reader,reader.load_reader(),pin

class CapturedSource(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    def __init__(self,inventory):
        self.inventory=inventory;self.paths={};self.executed={}
    def find_spec(self,fullname,path=None,target=None):
        if fullname!='hepta' and not fullname.startswith(('hepta.','tools.')):
            return None
        relative=fullname.replace('.','/')
        package=relative+'/__init__.py'
        relative=package if package in self.inventory else relative+'.py'
        require(relative in self.inventory,'untracked authored dependency: '+fullname)
        self.paths[fullname]=relative
        return importlib.util.spec_from_loader(fullname,self,is_package=relative.endswith('/__init__.py'))
    def create_module(self,spec):
        return None
    def exec_module(self,value):
        relative=self.paths[value.__name__];expected=self.inventory[relative]
        raw,pin=capture(SOURCE/relative,expected['sha256'])
        require(pin['physical']==expected['physical'] and pin['bytes']==expected['bytes'],'source inventory before import')
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected['git_blob'],
                'complete Git blob before any authored code execution')
        value.__file__=str(SOURCE/relative)
        if relative.endswith('/__init__.py'):
            value.__path__=[str((SOURCE/relative).parent)]
        self.executed[relative]=pin
        exec(compile(raw,value.__file__,'exec'),value.__dict__)
        require(capture(SOURCE/relative,expected['sha256'])[1]==pin,'source terminal around import')

def native_modules(inventory):
    require(not any(n=='tools' or n=='hepta' or n.startswith(('tools.','hepta.')) for n in sys.modules),
            'unexpected prior product/authoring imports')
    package=types.ModuleType('tools');package.__path__=[str(SOURCE/'tools')]
    sys.modules['tools']=package
    pins=[]
    for name in ('hia_selfhost_limits','hia_selfhost_contract','hia_selfhost_cases','qualify_hia_selfhost'):
        path=OUT/'baseline/tools'/(name+'.py')
        value,pin=module('tools.'+name,path,inventory['tools/'+name+'.py']['sha256'])
        pins.append(pin)
    child=OUT/'baseline/tools/hia_selfhost_child.py'
    pins.append(capture(child,inventory['tools/hia_selfhost_child.py']['sha256'])[1])
    require(not list((OUT/'baseline').rglob('__pycache__')) and not list((OUT/'baseline').rglob('*.pyc')),
            'fresh native child package contains cached executable code')
    finder=CapturedSource(inventory);sys.meta_path.insert(0,finder)
    from tools import build_hia_worker_flow as flow
    from tools import build_hia_installed_worker_entry as entry
    from tools import generate_hia_worker_flow_packer as author
    from tools import generate_hia_native_filter as filter_author
    from tools import build_hia_source_build as pack_check
    return sys.modules['tools.qualify_hia_selfhost'],flow,entry,author,filter_author,pack_check,finder,pins

def compile_product(native,label,compiler,raw,report,pins):
    image,receipt=native.compile_stage(OUT/'build',label,compiler,raw)
    code,pin=capture(image,receipt['produced_sha256'])
    require(receipt['artifact_sha256']==B3_SHA and receipt['input_sha256']==digest(raw)
            and receipt['limits']['cpu_seconds']==10 and receipt['limits']['address_bytes']==256<<20
            and receipt['forbidden_compiler_modules_loaded']==[],'original native compiler/limits')
    report['compiles'][label]=receipt;pins.append(pin)
    return image,code

def sealed_input(raw):
    fd=os.memfd_create('ordinary-worker-sha-ab-input',os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
    try:
        require(os.write(fd,raw)==len(raw),'complete sealed input write')
        fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),15)
        require(fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))==15,'input four seals')
        before=physical(os.fstat(fd))
        os.lseek(fd,0,os.SEEK_SET);require(os.read(fd,len(raw)+1)==raw,'complete stdin readback')
        os.lseek(fd,0,os.SEEK_SET)
        return fd,before
    except BaseException:
        os.close(fd);raise

def run_worker(case,entry_bytes,config,reader,request,deadline,report,pins):
    directory=OUT/('ordinary-'+case);directory.mkdir(mode=0o700)
    executable=directory/'hia-agent-worker';create(executable,entry_bytes,0o500)
    pins.append(capture(executable,digest(entry_bytes))[1])
    sections,_=reader.sections(entry_bytes)
    require(sections==reader.sections(entry_bytes)[0] and sections[4]==config['launcher'],'full private entry binding')
    prefix=reader.words(sections[7]);stateflag,=reader.words(sections[8])
    before_n,=struct.unpack_from('<Q',sections[6]);tail=sections[6][8:]
    profile,=reader.words(sections[0])
    state=directory/'fresh-state'
    require(not state.exists(),'fresh ordinary Worker state')
    argv=[str(executable),*prefix,stateflag,str(state),*reader.words(tail[:before_n]),profile,*reader.words(tail[before_n:])]
    environment={'LC_ALL':'C.UTF-8','HIA_TRANSPORT_ARGUMENTS_SHA256':digest(canonical({'section':'manifest','max_bytes':8192}))}
    command={'argv':argv,'cwd':str(INSTALL),'env':environment,'request_sha256':digest(request),
             'fresh_state':str(state),'all_original_bootstrap_enabled':True,'all_authority_roles':168}
    create(directory/'COMMAND.json',wire(command));create(directory/'request.json',request)
    fd,input_before=sealed_input(request)
    stdout=directory/'worker.stdout';stderr=directory/'worker.stderr'
    started=time.monotonic_ns();usage_before=resource.getrusage(resource.RUSAGE_CHILDREN)
    timeout=max(0,(deadline-started)/1e9)
    require(timeout>0,'original shared owner deadline already elapsed')
    process=None;timed_out=False;returncode=None
    try:
        with stdout.open('xb') as so,stderr.open('xb') as se:
            process=subprocess.Popen(argv,cwd=INSTALL,env=environment,stdin=fd,stdout=so,stderr=se,close_fds=True)
            try:
                returncode=process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out=True
                raise
            finally:
                so.flush();se.flush();os.fsync(so.fileno());os.fsync(se.fileno())
    finally:
        elapsed=time.monotonic_ns()-started;usage_after=resource.getrusage(resource.RUSAGE_CHILDREN)
        os.lseek(fd,0,os.SEEK_SET)
        input_after=physical(os.fstat(fd));input_full=os.read(fd,len(request)+1)
        input_seals=fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034));os.close(fd)
        stdout.chmod(0o400);stderr.chmod(0o400)
        stdout_raw,stdout_pin=capture(stdout);stderr_raw,stderr_pin=capture(stderr)
        observation={'case':case,'command':command,'pid':None if process is None else process.pid,
            'returncode':returncode,'timed_out':timed_out,'monotonic_started_ns':started,'elapsed_ns':elapsed,
            'owner_deadline_ns':deadline,'user_cpu_seconds':usage_after.ru_utime-usage_before.ru_utime,
            'system_cpu_seconds':usage_after.ru_stime-usage_before.ru_stime,
            'stdout':stdout_pin,'stderr':stderr_pin,'input_physical_before':input_before,
            'input_physical_after':input_after,'input_seals':input_seals,
            'input_full_bytes_unchanged':input_full==request,'complete_initial_call':False}
        report['calls'].append(observation)
        create(directory/'PROCESS.json',wire(observation))
    require(returncode==0 and not timed_out and not stderr_raw,'ordinary Worker did not complete cleanly')
    require(input_before==input_after and input_seals==15 and input_full==request,'sealed stdin changed')
    response=json.loads(stdout_raw)
    require(response.get('complete') is True and response.get('response',{}).get('status')=='completed',
            'actual ordinary describe lacks completed business response')
    observation['complete_initial_call']=True;observation['response']=response
    return response,stdout_raw

def owned(expected_self):
    self_raw,self_pin=capture(Path(__file__).resolve(),expected_self)
    owner_request,owner_request_pin=capture(OUT/'owner.json.request.json')
    bound=json.loads(owner_request)
    require(bound['qualification_seconds']==120 and bound['cleanup_seconds']==3
            and bound['deadline_ns']-bound['started_ns']==120_000_000_000,'original shared absolute owner budget')
    require(bound['started_ns']<=time.monotonic_ns()<bound['deadline_ns'],'same monotonic deadline')
    pre,reader,pre_pin=original_reader()
    report={'schema':'hepta.worker-sha-ordinary-native-pair.v1','passed':False,
        'baseline_commit':pre.HEAD,'candidate_commit':CANDIDATE,'whole_candidate_cold_qualified':False,
        'whole_installation_qualified':False,'actual_rust_mcp_qualified':False,
        'existing_installation_modified':False,'same_complete_request':True,
        'ordinary_bootstrap_retained':True,'qualification_seconds':120,'cleanup_seconds':3,
        'compiles':{},'packer_calls':{},'calls':[],'owner_request':owner_request_pin,'observer':self_pin}
    pins=[self_pin,pre_pin,owner_request_pin];source_before=None;install_before=None;finder=None
    try:
        preflight_raw,preflight_pin=capture(PREFLIGHT/'REPORT.json');preflight=json.loads(preflight_raw)
        require(preflight['passed'] is True and preflight['native_products_executed']==0,'completed full input readback')
        source_raw,source_pin=capture(PREFLIGHT/'SOURCE-INVENTORY.json',preflight['source_inventory']['sha256'])
        install_raw,install_pin=capture(PREFLIGHT/'INSTALL-INVENTORY.json',preflight['installed_inventory']['sha256'])
        source_before=pre.source_inventory(reader);install_before=pre.installation_inventory(reader)
        require(source_before==json.loads(source_raw) and install_before==json.loads(install_raw),
                'complete source/install remains exactly original physical input')
        pins.extend((preflight_pin,source_pin,install_pin))
        native,flow,entry,author,filters,pack_check,finder,native_pins=native_modules(source_before['files'])
        pins.extend(native_pins)
        cold,cold_pin=capture(F/'page-native-v1/inputs/original-native-cold.json',COLD_SHA)
        index_raw,index_pin=capture(F/'page-native-v1/inputs/original-native-cold.generations.json',INDEX_SHA)
        index=json.loads(index_raw);pins.extend((cold_pin,index_pin))
        require(index['source_head']==pre.HEAD and index['native_report']['sha256']==digest(cold)
                and index['location_index_only'] is True and len(index['generations'])==3,'original generation location binding')
        generations=[]
        for item in index['generations']:
            code,pin=capture(item['produced_image'],B3_SHA)
            require(len(code)==item['produced_bytes']==641344 and item['produced_sha256']==B3_SHA,'whole original generation')
            generations.append(code);pins.append(pin)
        require(generations[0]==generations[1]==generations[2],'same original fixed-point compiler bytes')
        compiler=Path(index['generations'][-1]['produced_image'])
        component_raw,component_pin=capture(AB/'COMPONENT.json',COMPONENT_SHA);component=json.loads(component_raw)
        require(component['passed'] is True and component['actual_role_count']==168
                and component['actual_role_bytes']==79066033,'actual original/candidate authority component')
        pins.append(component_pin);authorities={}
        for label,wanted_source in (('capsule-original','5f5abb810941f941e69ec09a6cdec22626f8e05212384d2b963ba8889401f24f'),
                                    ('capsule-inline','1a0a35e0875c55a489de5a75a16cffd8f74c4407430c4d7b24a22528db2c90d1')):
            receipt=component['compiles'][label]
            raw,source_authority_pin=capture(AB/(label+'.hepta'),wanted_source)
            image,image_pin=capture(receipt['produced_image'],receipt['produced_sha256'])
            require(receipt['input_sha256']==digest(raw) and receipt['artifact_sha256']==B3_SHA
                    and len(image)==receipt['produced_bytes'] and receipt['source_unchanged'] is True,
                    'exact already executed native authority source/image')
            pins.extend((source_authority_pin,image_pin));authorities[label]=image
        def src(relative):
            expected=source_before['files'][relative]
            raw,pin=capture(SOURCE/relative,expected['sha256'])
            require(pin['physical']==expected['physical'],'source from full physical inventory')
            pins.append(pin);return raw
        source_names=(author.FLOW,author.PORTS,author.PEERS,author.LAUNCHER,author.LAUNCHER_PACKER)
        sources={name:src(name) for name in source_names}
        policy_name,packer_name=author.PROGRAMS[author.FULL_LAUNCHER_KIND]
        require(packer_name==author.LAUNCHER_PACKER,'ordinary original launcher packer')
        binding=flow._adapter_binding(sources,author.FULL_LAUNCHER_KIND,packer_name)
        (OUT/'build').mkdir(mode=0o700)
        _,policy=compile_product(native,'launcher-policy',compiler,src(policy_name),report,pins)
        packer,packer_bytes=compile_product(native,'launcher-packer',compiler,src(packer_name),report,pins)
        _,entry_policy=compile_product(native,'entry-policy',compiler,src(entry.SOURCE),report,pins)
        entry_packer,entry_packer_bytes=compile_product(native,'entry-packer',compiler,src(entry.PACKER),report,pins)
        entry_binding=filters.read_adapter_binding(src(entry.PACKER),src(entry.ADAPTER),calls=3)
        installed_entry,_=capture(INSTALL/'hia-agent-worker','4d94c7fd924ef0113a49264660cf84c4d4885713f742ac4cc531f730f46bfa62')
        old_sections,_=reader.sections(installed_entry)
        profile_name,=reader.words(old_sections[0]);release_name,=reader.words(old_sections[2])
        capsule_name,capsule_pin=reader.words(old_sections[3]);identities=json.loads(old_sections[5])
        require(identities['catalog_sha256']==CATALOG,'exact common native catalog')
        before_n,=struct.unpack_from('<Q',old_sections[6]);tail=reader.words(old_sections[6][8:8+before_n])
        roots=[tail[i+1] for i,x in enumerate(tail[:-1]) if x=='--artifact-root']
        require(roots,'all original artifact roots present')
        launchers={};entries={}
        for case,label in (('A','capsule-original'),('B','capsule-inline')):
            authority=authorities[label];frame=struct.pack('<3Q',author.MAGIC,len(policy),len(authority))+policy+authority
            receipt,output=native.invoke(OUT/'build','native-launcher-'+case,packer,frame,capacity=1<<20)
            launcher=pack_check._check_pack_output(receipt,output,artifact=packer_bytes,source=frame,capacity=1<<20)
            filters.verify_adapter(launcher,policy+authority,binding,entries=(0,len(policy)))
            require(flow.launcher_authority(launcher)==authority,'full independently recovered launcher authority')
            report['packer_calls']['launcher-'+case]=receipt;launchers[case]=launcher
            if case=='A':
                require(launcher==old_sections[4] and digest(launcher)=='4f9f242d77348761c847d57bdc6f2e59f31b08653e4311305b888c0e455ea6d6',
                        'original HIA packer reconstructed exact installed full launcher')
            configuration=entry.configuration(INSTALL/profile_name,INSTALL/release_name,INSTALL/capsule_name,
                capsule_pin,launcher,identities,roots)
            code=entry_policy+configuration+struct.pack('<Q',len(configuration))
            frame=struct.pack('<2Q',entry.MAGIC,len(code))+code
            receipt,output=native.invoke(OUT/'build','native-entry-'+case,entry_packer,frame,capacity=entry.ENTRY_LIMIT)
            executable=pack_check._check_pack_output(receipt,output,artifact=entry_packer_bytes,source=frame,capacity=entry.ENTRY_LIMIT)
            filters.verify_adapter(executable,code,entry_binding,entries=(0,0,0))
            report['packer_calls']['entry-'+case]=receipt
            entries[case]=executable
            create(OUT/'build'/('launcher-'+case+'.elf'),launcher,0o500)
            create(OUT/'build'/('entry-'+case+'.configuration'),configuration)
            create(OUT/'build'/('entry-'+case+'.elf'),executable,0o500)
            report.setdefault('constructed',{})[case]={'launcher_bytes':len(launcher),'launcher_sha256':digest(launcher),
                'authority_sha256':digest(authority),'entry_bytes':len(executable),'entry_sha256':digest(executable),
                'configuration_sha256':digest(configuration)}
        profile={'schema':'hepta.worker-sha-ordinary-component-profile.v1','parent':pre.HEAD,'candidate':CANDIDATE,
            'same_original_installed_helper_manifest':identities['native_helpers_sha256'],
            'capsule_sha256':capsule_pin,'fresh_private_state_each_case':True,'product_release_qualified':False}
        request={'schema':'hia-agent-worker-request-v1','tool':'hia_describe',
            'arguments':{'section':'manifest','max_bytes':8192},'profile_sha256':digest(canonical(profile)),
            'catalog_sha256':CATALOG}
        request['request_sha256']=digest(canonical(request));request_raw=wire(request)
        create(OUT/'COMMON-PROFILE.json',wire(profile));create(OUT/'COMMON-REQUEST.json',request_raw)
        before_a=pre.installation_inventory(reader)
        require(before_a==install_before,'full installed bytes immediately before ordinary calls')
        response_a,raw_a=run_worker('A',entries['A'],{'launcher':launchers['A']},reader,request_raw,bound['deadline_ns'],report,pins)
        response_b,raw_b=run_worker('B',entries['B'],{'launcher':launchers['B']},reader,request_raw,bound['deadline_ns'],report,pins)
        require(response_a==response_b and raw_a==raw_b,'full original/candidate ordinary business response differs')
        require(pre.source_inventory(reader)==source_before and pre.installation_inventory(reader)==install_before,
                'complete source/install terminal byte/mode/inode/directory custody')
        check_pins([*pins,*finder.executed.values()])
        require(not list((OUT/'baseline').rglob('__pycache__')) and not list((OUT/'baseline').rglob('*.pyc')),
                'native child package cached bytecode appeared')
        report.update(passed=True,full_response_bytes_identical=True,
            complete_original_source_installation_before_after_equal=True,
            all_original_authority_roles=168,all_original_authority_role_bytes=79066033,
            actual_worker_elapsed_ns=[x['elapsed_ns'] for x in report['calls']],
            authored_imports=finder.executed,retained_input_pins=pins)
    except BaseException:
        report['error']=traceback.format_exc()
        if finder is not None:
            report['authored_imports']=finder.executed
        try:
            if source_before is not None:
                require(pre.source_inventory(reader)==source_before,'source physical integrity after failure')
            if install_before is not None:
                require(pre.installation_inventory(reader)==install_before,'installation physical integrity after failure')
            report['original_inputs_unchanged_after_failure']=True
        except BaseException:
            report['input_custody_error']=traceback.format_exc()
    create(OUT/'COMPONENT.json',wire(report))
    print(json.dumps({'passed':report['passed'],'calls':len(report['calls']),'error':report.get('error'),
                      'actual_worker_elapsed_ns':report.get('actual_worker_elapsed_ns')}))
    return 0 if report['passed'] else 1

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--owned':
        return owned(sys.argv[2])
    require(not sys.argv[1:],'unexpected ordinary component arguments')
    os.umask(0o077);OUT.mkdir(mode=0o700)
    started=time.monotonic_ns();self_raw,self_pin=capture(Path(__file__).resolve())
    pre,reader,pre_pin=original_reader()
    preflight_raw,_=capture(PREFLIGHT/'REPORT.json');preflight=json.loads(preflight_raw)
    require(preflight['passed'] is True and preflight['native_products_executed']==0,'full physical preflight required')
    source_raw,_=capture(PREFLIGHT/'SOURCE-INVENTORY.json',preflight['source_inventory']['sha256'])
    source=json.loads(source_raw)
    for name in (*NATIVE_HELPERS,'hia_selfhost_process_owner'):
        relative='tools/'+name+'.py';pin=source['files'][relative]
        raw,physical_pin=capture(SOURCE/relative,pin['sha256'])
        require(physical_pin['physical']==pin['physical'],'complete original private native helper')
        create(OUT/'baseline'/relative,raw)
    owner,owner_pin=module('ordinary_original_process_owner',OUT/'baseline/tools/hia_selfhost_process_owner.py',OWNER_SHA)
    preparation=time.monotonic_ns()-started
    owner_result=owner.run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--owned',self_pin['sha256']],
        cwd=OUT,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8',
        'PYTHONDONTWRITEBYTECODE':'1','GIT_OPTIONAL_LOCKS':'0','MALLOC_ARENA_MAX':'2','TMPDIR':str(OUT)},
        stdout_path=OUT/'component.stdout',stderr_path=OUT/'component.stderr',receipt_path=OUT/'owner.json',
        qualification_seconds=120,cleanup_seconds=3)
    report={'schema':'hepta.worker-sha-ordinary-native-pair-owner.v1','passed':False,
        'whole_candidate_cold_qualified':False,'whole_installation_qualified':False,'actual_rust_mcp_qualified':False,
        'preparation_elapsed_ns':preparation,'elapsed_ns':time.monotonic_ns()-started,'owner':owner_result,
        'observer':self_pin,'input_reader':pre_pin,'original_owner_source':owner_pin}
    if (OUT/'COMPONENT.json').is_file():
        raw,pin=capture(OUT/'COMPONENT.json');component=json.loads(raw)
        report['component']=pin;report['component_error']=component.get('error')
        report['passed']=(component['passed'] is True and owner_result['status']=='OWNED_PROCESS_COMPLETED'
            and owner_result['returncode']==0 and owner_result['cleanup']['observed_echild'] is True)
        report['actual_worker_elapsed_ns']=component.get('actual_worker_elapsed_ns')
    require(capture(Path(__file__).resolve(),self_pin['sha256'])[1]==self_pin,'observer source changed')
    create(OUT/'REPORT.json',wire(report));print(wire(report).decode(),end='')
    return 0 if report['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
