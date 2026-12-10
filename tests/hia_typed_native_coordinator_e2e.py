"""Finite functional native-code path; no host IR resolver or emitter."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,fcntl,json,os,stat,struct,subprocess,sys,time

def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def read(path,limit=16<<20):
    path=Path(path);assert path.is_absolute() and path.resolve(strict=True)==path
    before=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        first=os.fstat(fd);assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_size<=limit
        def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        assert identity(first)==identity(before);pieces=[];left=first.st_size+1
        while left:
            b=os.read(fd,min(65536,left))
            if not b:break
            pieces.append(b);left-=len(b)
        raw=b''.join(pieces);assert len(raw)==first.st_size and identity(os.fstat(fd))==identity(first)
    finally:os.close(fd)
    assert identity(path.lstat())==identity(first)
    return raw
def write(path,raw,mode=0o600):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,mode)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert read(path)==raw
    return pin(raw)
def document(path,value):return write(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def admitted_receipt(receipt,compiler_sha):
    assert receipt['status']=='returned' and receipt['source_unchanged'] is True
    assert receipt['forbidden_compiler_modules_loaded']==[] and receipt['image_sha256']==compiler_sha
    assert receipt['wall_elapsed_ns']<20_000_000_000 and receipt['produced_bytes']<=1048576
    assert receipt['limits']=={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}

def build_support(baseline,output):
    from tools.qualify_hia_selfhost import compile_stage
    from hepta.hia_core_json_frontend_native import SOURCE as FRONTEND_SOURCE,SCHEMA as FRONTEND_SCHEMA
    from hepta.hia_elf_shared_linker_native import SOURCE as LINKER_SOURCE,SCHEMA as LINKER_SCHEMA
    source=Path(baseline['source']);compiler=Path(baseline['products']['compiler']['path'])
    compiler_before=read(compiler);assert pin(compiler_before)=={k:baseline['products']['compiler'][k] for k in ('bytes','sha256')}
    output.mkdir(mode=0o700);rows={}
    for role,owner_source,schema in [('frontend',FRONTEND_SOURCE,FRONTEND_SCHEMA),('shared-linker',LINKER_SOURCE,LINKER_SCHEMA)]:
        expected=baseline['native_support_sources'][role];assert owner_source==source/expected['path']
        raw=read(owner_source);assert pin(raw)=={k:expected[k] for k in ('bytes','sha256')}
        image,receipt=compile_stage(output,role,compiler,raw)
        admitted_receipt(receipt,baseline['products']['compiler']['sha256'])
        assert receipt['input_sha256']==expected['sha256'] and read(owner_source)==raw
        manifest={'schema':schema,'source_sha256':expected['sha256'],'image_path':image.name,
                  'image_sha256':sha256(read(image)).hexdigest(),'compiler_sha256':sha256(compiler_before).hexdigest()}
        manifest_path=output/(role+'-manifest.json');manifest_pin=document(manifest_path,manifest)
        rows[role]={'source':str(owner_source),'source_pin':pin(raw),'image':str(image),'image_pin':pin(read(image)),
                    'manifest':str(manifest_path),'manifest_pin':manifest_pin,'native_compile_receipt':receipt}
    assert read(compiler)==compiler_before
    document(output/'SUPPORT-RESULT.json',{'passed':True,'scope':'DEVELOPMENT_SUPPORT_IMAGES_FROM_EXISTING_COMPILER','roles':rows,
        'original_compile_seconds':20,'fresh_cold':False,'host_emitter_used':False})

def observed_link(selection,raw,evidence):
    """Execute one source-bound coordinator; host sees only raw byte streams.

    The seven internal native stages are bound by the admitted adapter and
    image inventory. This observer does not manufacture per-stage receipts or
    capture the internal materialized nominal stdin.
    """
    from tests.hia_typed_native_coordinator_owner import run_owned
    selection.check()
    try:
        stdout,stderr,owned=run_owned(selection.executable,raw,evidence,timeout=35)
        assert owned['executable']==pin(selection.executable)
        assert owned['input']==pin(raw) and owned['stdout']==dict(pin(stdout),physical=owned['stdout']['physical'])
        assert owned['stderr']==dict(pin(stderr),physical=owned['stderr']['physical'])
        assert owned['native_nominal_seconds']==30 and owned['outer_call_seconds']==35
        assert owned['executable_seals']==owned['input_seals']==15
        assert owned['fd_limit'] is None and owned['stop_actual_nominal'] is False
        assert owned['argv_extra']==[] and owned['environment']=={'PATH':'','LANG':'C'}
        assert read(evidence/'input.json')==raw and read(evidence/'stdout')==stdout and read(evidence/'stderr')==stderr
        receipt={'schema':'hepta.audit.native-coordinator-functional-byte-call.v1',
            'manifest_sha256':selection.manifest_sha256,'executable':pin(selection.executable),
            'source_bound_placement':selection.inspection,'workspace_schema':selection.value['workspace_schema'],
            'nominal_profile':selection.value['nominal_profile'],'process':owned,
            'source_bound_stage_contract':['framing','types','functions','materializer','nominal','exports','primitive'],
            'per_internal_stage_reports_emitted':False,'internal_nominal_stdin_retained':False,
            'coordinator_raw_input_and_streams_retained':True,
            'host_workspace_JSON_decoder':False,'host_type_or_function_resolver':False,
            'host_nominal_or_primitive_fallback':False,'source_selection_checks_before_and_after':True,
            'fresh_cold_qualified':False,'production_activated':False}
        return stdout,stderr,receipt
    finally:
        selection.check()


def link_compile(baseline,output,support):
    from hepta.hia_typed_native_coordinator import NativeTypedCoordinatorSelection
    from hepta.hia_core_json_frontend_native import installed_frontend
    from hepta.hia_elf_shared_linker_native import selected_shared_linker,SELECTOR as LINKER_SELECTOR
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    from hepta.hia_program_native import _inspect_object
    from tools.compile_hia_core_json import compile_core
    selected=baseline['coordinator']
    manifest_raw=read(Path(selected['path']))
    assert pin(manifest_raw)=={k:selected[k] for k in ('bytes','sha256')}
    selection=NativeTypedCoordinatorSelection(selected['path'],selected['sha256'])
    assert selection.value['compiler_sha256']==baseline['products']['compiler']['sha256']
    assert selection.value['workspace_schema']=='hepta.hia.core-workspace.v6' and selection.value['nominal_profile']==4
    assert pin(selection.executable)==baseline['prior_actual_coordinator_executable']
    assert selection.value['new_source_cold_qualified'] is False and selection.value['production_activated'] is False
    assert not any(k.startswith(('HEPTA_HIA_','HIA_SAFE_CORE_ARTIFACT_')) for k in os.environ)
    raw=read(Path(baseline['input']['path']));assert pin(raw)=={k:baseline['input'][k] for k in ('bytes','sha256')}
    output.mkdir(mode=0o700)
    refusals=[]
    assert len(baseline['refused_inputs'])==2
    for selected in baseline['refused_inputs']:
        refused=read(Path(selected['path']))
        assert pin(refused)=={k:selected[k] for k in ('bytes','sha256')}
        assert not (output/'compile').exists() and not (output/'record-example.so').exists()
        evidence=output/('refusal-'+selected['case'])
        stdout,stderr,capture=observed_link(selection,refused,evidence)
        assert (capture['process']['returncode'],stdout)==(2,b'')
        assert pin(stderr)==selected['prior_actual_HIATERR1_stderr'] and len(stderr)>=32
        magic,stage,status,length=struct.unpack_from('<8s3Q',stderr)
        assert magic==b'HIATERR1' and stage==5 and status in (2,3) and length==len(stderr)-32
        diagnostic=stderr[32:];assert pin(diagnostic)==selected['raw_diagnostic']
        expected=selected['diagnostic']
        assert json.loads(diagnostic)=={'ok':False,'status':'error','diagnostics':[
            {'code':'E_DRIVER','phase':'driver','message':expected['code']+': '+expected['message']}]}
        write(evidence/'nominal-diagnostic.stdout',diagnostic,0o400)
        capture_pin=document(evidence/'BYTE-CALL-RECEIPT.json',capture)
        value={'passed':True,'case':selected['case'],'input':pin(refused),'stage':'nominal',
               'actual_refusal':expected['code']+': '+expected['message'],'expected_diagnostic':expected,
               'HIATERR1':{'stage':stage,'status_u64':status,'diagnostic_bytes':length},
               'raw_diagnostic':pin(diagnostic),'byte_call_receipt':capture_pin,
               'program_compile_started':False,'object_or_library_created':False,
               'exact_native_input_and_streams_retained':True,'internal_nominal_stdin_retained':False}
        assert not (output/'compile').exists() and not (output/'record-example.so').exists()
        assert read(Path(selected['path']))==refused
        refusals.append(value)
    refusal_pin=document(output/'CHAIN-REFUSAL-RESULT.json',{'passed':True,'cases':refusals,
        'native_refused_programs':2,'all_refused_before_program_compile':True})
    core,stderr,link_receipt=observed_link(selection,raw,output/'positive-coordinator')
    assert (link_receipt['process']['returncode'],stderr)==(0,b'')
    assert pin(core)==baseline['prior_actual_primitive_core']
    assert link_receipt['nominal_profile']==4 and link_receipt['workspace_schema']=='hepta.hia.core-workspace.v6'
    assert all(link_receipt[key] is False for key in ('host_workspace_JSON_decoder','host_type_or_function_resolver',
        'host_nominal_or_primitive_fallback','fresh_cold_qualified','production_activated'))
    write(output/'primitive-core.json',core);document(output/'TYPED-LINK-RECEIPT.json',link_receipt)
    support_report=json.loads(read(support/'SUPPORT-RESULT.json'));assert support_report['passed']
    frontend_manifest=Path(support_report['roles']['frontend']['manifest'])
    frontend=installed_frontend(str(frontend_manifest))
    assert frontend.admitted_source_sha256==baseline['native_support_sources']['frontend']['sha256']
    compiler=Path(baseline['products']['compiler']['path'])
    obj=compile_core(core,frontend_manifest,compiler,output/'compile',output_profile='elf')
    compilation=json.loads(read(output/'compile/frontend.receipt.json'));admitted_receipt(compilation['native_compile_receipt'],baseline['products']['compiler']['sha256'])
    assert compilation['output_profile']=='elf' and compilation['Python_payload_decoder_or_Core_verifier_used'] is False
    object_bytes=read(obj);inspection=_inspect_object(object_bytes,('main',))
    assert set(inspection['defined'])=={'main'}
    assert inspection['undefined']==['calloc','free']
    os.environ[LINKER_SELECTOR]=support_report['roles']['shared-linker']['manifest']
    linker=selected_shared_linker(package_default=False);assert linker is not None
    assert linker.admitted_source_sha256==baseline['native_support_sources']['shared-linker']['sha256']
    before=linker.identity();linked=linker.link(object_bytes);after=linker.identity();assert before==after
    unadmitted=output/'linked-unadmitted.bin'
    unadmitted_pin=write(unadmitted,linked,0o400)
    elf=inspect_owned_shared_elf(linked,('main',))
    document(output/'LINKED-ELF-INSPECTION.json',elf)
    assert elf['dynamic_exports']==['main'] and elf['unresolved_imports']==['calloc','free']
    library=output/'record-example.so';library_pin=write(library,linked,0o500)
    assert read(obj)==object_bytes and read(Path(baseline['input']['path']))==raw
    assert read(Path(baseline['coordinator']['path']))==manifest_raw
    selection.check()
    report={'schema':'hepta.audit.coordinator-workspace-native-compilation.v1','passed':True,'input':pin(raw),'primitive_core':pin(core),
            'chain_refusal_result':refusal_pin,'typed_link_receipt':pin(read(output/'TYPED-LINK-RECEIPT.json')),'frontend_receipt':compilation,'object':{'path':str(obj),**pin(object_bytes)},
            'object_inspection':inspection,'native_linker_identity_before':before,'native_linker_identity_after':after,
            'shared_library':{'path':str(library),**library_pin},'shared_elf_inspection':elf,
            'unadmitted_evidence':{'path':str(unadmitted),**unadmitted_pin},
            'external_allocator_imports':['calloc','free'],
            'external_allocator_and_dynamic_loader_in_trusted_runtime':True,
            'freestanding_allocation':False,
            'single_native_coordinator_to_Core':True,'native_type_identity_before_erasure':True,'native_json_frontend':True,'native_machine_code_emission':True,'native_shared_linker':True,
            'host_manifest_and_byte_orchestration':True,'host_ELF_inspection':True,'host_IR_resolver_or_emitter':False,'system_C_compiler_or_linker':False,
            'single_executable_pipeline':False,'fresh_cold_qualified':False,'production_activated':False,'whole_language_selfhost_qualified':False}
    document(output/'PIPELINE-RESULT.json',report)

def call_library(baseline,output):
    before=read(output/'pipeline/PIPELINE-RESULT.json');report=json.loads(before);assert report['passed']
    raw=read(Path(report['shared_library']['path']));assert pin(raw)=={k:report['shared_library'][k] for k in ('bytes','sha256')}
    assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[16:18],'little')==3 and int.from_bytes(raw[18:20],'little')==62
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    own_elf=inspect_owned_shared_elf(raw,('main',))
    assert own_elf==report['shared_elf_inspection']
    assert own_elf['dynamic_exports']==['main'] and own_elf['unresolved_imports']==['calloc','free']
    fd=os.memfd_create('chain-workspace-functional-example',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        view=memoryview(raw)
        while view:
            count=os.write(fd,view);assert count>0;view=view[count:]
        os.fchmod(fd,0o500)
        from hepta.hia_program_selfhost import F_ADD_SEALS, F_GET_SEALS, REQUIRED_SEALS
        seals=REQUIRED_SEALS
        fcntl.fcntl(fd,F_ADD_SEALS,seals);assert fcntl.fcntl(fd,F_GET_SEALS)&seals==seals
        library=ctypes.CDLL('/proc/self/fd/'+str(fd))
        function=library.main;function.argtypes=[ctypes.c_uint64];function.restype=ctypes.c_uint64
        actual=int(function(ctypes.c_uint64(42)));assert actual==42
        for private in ('push', 'write', 'read', 'pop', 'empty', 'f1', 'f2', 'f3', 'f4', 'f5'):
            assert private not in own_elf['dynamic_exports'],'non-entry ELF export escaped: '+private
        assert os.pread(fd,len(raw)+1,0)==raw and read(Path(report['shared_library']['path']))==raw
        assert read(output/'pipeline/PIPELINE-RESULT.json')==before
        print(json.dumps({'schema':'hepta.audit.chain-workspace-actual-machine-call.v1','passed':True,'argument':42,'expected':42,'actual':actual,
              'entry':'main','entry_signature':'original scalar u64(u64)','source_case':'three_module_nested_chain_roundtrip','native_shared_library':pin(raw),
              'actual_ctypes_machine_code_call':True,'host_expected_value_is_not_an_interpreter_result':True,'private_library_exports_absent':['push', 'write', 'read', 'pop', 'empty', 'f1', 'f2', 'f3', 'f4', 'f5'],
              'private_export_scope':'THIS_ELF_DEFINED_DYNAMIC_SYMBOLS',
              'shared_elf_inspection_at_call':own_elf,
              'sealed_memfd':True,'standalone_process_executable':False,'performance_measurement':False}),flush=True)
    finally:os.close(fd)

def bounded_call(baseline,output,baseline_path):
    began=time.monotonic()
    completed=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--baseline',str(baseline_path),'--mode','call'],
                             cwd=Path(baseline['source']),env=dict(os.environ),capture_output=True,timeout=20,start_new_session=True)
    write(output/'actual-call.stdout',completed.stdout);write(output/'actual-call.stderr',completed.stderr)
    assert completed.returncode==0 and not completed.stderr
    value=json.loads(completed.stdout);assert value['passed'] and value['actual']==value['expected']==value['argument']==42
    document(output/'EXECUTION-RESULT.json',{'passed':True,'returncode':completed.returncode,'execution_timeout_seconds':20,
             'elapsed_seconds':time.monotonic()-began,'actual_call':value,'stdout':pin(completed.stdout),'stderr':pin(completed.stderr),
             'scope':'ONE_FUNCTIONAL_PROGRAM; NO_PERFORMANCE_OR_NEW_ABI_QUALIFICATION'})

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--mode',choices=('build','pipeline','execute','call'),required=True);a=p.parse_args()
    assert sys.flags.isolated and not sys.flags.optimize and sys.dont_write_bytecode
    baseline=json.loads(read(a.baseline));source=Path(baseline['source']);output=Path(baseline['output'])
    assert list(sys.version_info[:3]) == baseline['python_version']
    assert source.resolve(strict=True)==source and Path(sys.executable)==Path(baseline['python'])
    sys.path.insert(0,str(source))
    if a.mode=='build':build_support(baseline,output/'support')
    elif a.mode=='pipeline':link_compile(baseline,output/'pipeline',output/'support')
    elif a.mode=='execute':bounded_call(baseline,output,a.baseline)
    else:call_library(baseline,output)
    return 0

if __name__=='__main__':raise SystemExit(main())
