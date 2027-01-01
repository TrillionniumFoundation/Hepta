"""One original-budget native backend-support result group.

The submitted byte stream is handled by the selected HIA image. Only the frozen
qualification records, not submitted payloads, are decoded by this child.
"""
from pathlib import Path
from dataclasses import asdict, replace
from contextlib import ExitStack
from unittest.mock import patch
import base64,ctypes,gzip,io,json,os,resource,secrets,struct,sys,time,traceback
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_core_backend_support_result import native_child_context,digest
from tools.hia_core_backend_support_cases import protocol_plan,SHAPE_INCOMPATIBLE
from tools.hia_core_backend_support_cases import exception_record,position,expected_exception
context=native_child_context()
BASE,ARTIFACTS,SOURCE=context['base'],context['artifacts'],context['source']
os.umask(0o077)
for kind,limit in ((resource.RLIMIT_CORE,0),(resource.RLIMIT_CPU,10),
    (resource.RLIMIT_AS,256<<20),(resource.RLIMIT_STACK,8<<20),
    (resource.RLIMIT_FSIZE,16<<20),(resource.RLIMIT_NOFILE,32)):
    resource.setrlimit(kind,(limit,limit))
libc=ctypes.CDLL(None,use_errno=True)
libc.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong]
libc.prctl.restype=ctypes.c_int
assert libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0
from hepta import hia_core_backend_support_result as result
from tools import hia_core_backend_support_cases as cases
group=sys.argv[1]
out=BASE/'groups'/group
assert out.is_dir()
plan=json.loads((BASE/'plan.json').read_bytes())
assert plan['protocol_plan']==protocol_plan()
manifest=ARTIFACTS/'build/manifest.json'
manifest_raw=manifest.read_bytes();manifest_value=json.loads(manifest_raw);manifest_sha=digest(manifest_raw)
selected=result.BackendSupportResultSelection(str(manifest),manifest_sha)
native=selected.image
assert type(native) is result.NativeBackendSupportResult
assert result.source_path()==SOURCE/'examples/hia_bootstrap/core_backend_support_result.hepta'
native_calls=input_unchanged_checks=rows=0
native_attempts=0
allowed_entries=[(native._entry,native._image_address)]
nonces=set();observation_labels=[];native_entry_labels=[]
active_call_label=None
after_call=None
started=time.monotonic()
record={'status':'STARTED','group':group,'manifest_sha256':manifest_sha,
    'source_sha256':manifest_value['source_sha256'],'image_sha256':manifest_value['image_sha256'],
    'plan_sha256':digest((BASE/'plan.json').read_bytes()),
    'runner_sha256':digest(Path(__file__).read_bytes()),'real_source_resource':str(result.source_path()),
    'limits':{'cpu_seconds':10,'address_bytes':256<<20,'stack_bytes':8<<20,
              'file_bytes':16<<20,'descriptors':32,'core_dumpable':False}}

def image_identity(image):
    observed=result._loaded_image_observation(image)
    actual=ctypes.string_at(image._image_address,image._image_size)
    assert actual==(ARTIFACTS/'build'/manifest_value['image_path']).read_bytes()
    assert observed['identity']=={
        'manifest_sha256':image.admitted_manifest_sha256,
        'source_sha256':manifest_value['source_sha256'],'image_sha256':manifest_value['image_sha256']}
    return {**observed,'pointer_bits':ctypes.sizeof(ctypes.c_void_p)*8,
            'size_t_bits':ctypes.sizeof(ctypes.c_size_t)*8,'byteorder':sys.byteorder,
            'entry_address_equals_mapping':ctypes.cast(image._entry,ctypes.c_void_p).value==image._image_address}

actual_ffi=result._invoke_native_entry
def observed_ffi(entry,*arguments):
    global native_calls,input_unchanged_checks,native_attempts
    assert type(active_call_label) is str
    assert any(entry is owned and ctypes.cast(entry,ctypes.c_void_p).value==address
               for owned,address in allowed_entries)
    original=ctypes.string_at(arguments[0],arguments[1])
    native_attempts+=1
    returned=actual_ffi(entry,*arguments)
    native_calls+=1;native_entry_labels.append(active_call_label)
    assert ctypes.string_at(arguments[0],arguments[1])==original
    input_unchanged_checks+=1
    if after_call is not None:after_call()
    return returned

def no_host():
    stack=ExitStack()
    for name in ('json.loads','json.load','json.JSONDecoder.decode',
                 'hepta.hia_json_decode_native.materialize',
                 'hepta.hia_program.verify_program',
                 'hepta.hia_program_native._Emitter.render',
                 'hepta.hia_core_lowering_native.LoweringSession._primitive'):
        stack.enter_context(patch(name,side_effect=AssertionError('host submitted JSON policy/parser called')))
    stack.enter_context(patch.object(cases,'RETAINED',side_effect=AssertionError('host retained prefix called')))
    return stack

log=(out/'observations.jsonl').open('x')
def observe(value):
    global rows
    assert type(value['label']) is str
    log.write(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n');log.flush()
    observation_labels.append(value['label']);rows+=1

def fixture_rows(group_name):
    item=next(row for row in plan['diagnostic_groups'] if row['group']==group_name)
    raw=(BASE/item['path']).read_bytes()
    assert len(raw)==item['bytes'] and digest(raw)==item['sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(raw),mode='rb') as stream:
        for line in stream:yield json.loads(line)

def input_bytes(row):
    raw=base64.b64decode(row['input_base64'],validate=True)
    assert len(raw)==row['input_bytes'] and digest(raw)==row['input_sha256']
    return raw

def diagnostic_row(label,mode,raw,diag,fixture):
    binding=diag.binding
    assert (binding.input_bytes,binding.input_sha256,binding.source_sha256,
            binding.image_sha256,binding.observation)==(
        len(raw),digest(raw),manifest_value['source_sha256'],manifest_value['image_sha256'],'native-image')
    assert binding.challenge not in nonces;nonces.add(binding.challenge)
    actual=exception_record(diag.exception())
    assert diag.status==fixture['expected_status'] and actual==expected_exception(fixture)
    actual_position=position(diag)
    if fixture['equivalence_domain']:assert actual_position==fixture['expected_position']
    return {'label':label,'mode':mode,'input_bytes':len(raw),'input_sha256':digest(raw),
            'status_u32':diag.status,'exception':actual,'position':actual_position,
            'binding':{**asdict(binding),'challenge':binding.challenge.hex()}}

def raw_invocation(label,raw,*,state_delta=0,arena_delta=0,state_size=None,arena_size=None,minimal=False):
    global active_call_label
    active_call_label=label
    if minimal:expected_state,expected_arena=128,128
    else:expected_state,expected_arena=result.scratch_sizes(len(raw))
    state_size=expected_state+state_delta if state_size is None else state_size
    arena_size=expected_arena+arena_delta if arena_size is None else arena_size
    source=ctypes.create_string_buffer(raw,max(1,len(raw)))
    state=ctypes.create_string_buffer(state_size);arena=ctypes.create_string_buffer(arena_size)
    ctypes.memset(state,0xa5,state_size);ctypes.memset(arena,0xa5,arena_size)
    binding=result.Binding(len(raw),digest(raw),secrets.token_bytes(16),
        manifest_value['source_sha256'],manifest_value['image_sha256'],'native-image',expected_arena)
    if state_size>=128:state[state_size-24:state_size-8]=binding.challenge
    state_before=state.raw;arena_before=arena.raw
    before=image_identity(native)
    with no_host():
        returned=result._invoke_native_entry(native._entry,source,len(raw),state,state_size,arena,arena_size)
    assert image_identity(native)==before
    packet=state.raw[-128:] if state_size>=128 else state.raw
    return returned,packet,binding,state_before,arena_before,state.raw,arena.raw

def refusal(label,callback,error_type=result.ResultProtocolError):
    try:callback()
    except error_type as error:
        assert type(error) is error_type
        observe({'label':label,'expected_rejection':type(error).__name__,'message':str(error)})
    else:raise AssertionError('expected refusal missing: '+label)

def changed_word(packet,index,value):
    other=bytearray(packet);struct.pack_into('<Q',other,index*8,value);return bytes(other)

try:
    record['loaded_before']=image_identity(native)
    result._invoke_native_entry=observed_ffi
    if group!='protocol-and-custody':
        item=next(row for row in plan['diagnostic_groups'] if row['group']==group)
        count=0
        for fixture in fixture_rows(group):
            raw=input_bytes(fixture)
            if len(raw)>result.MAX_BYTES:
                called=raw_invocation(fixture['label']+'/raw-ABI',raw,minimal=True)
                returned,packet,binding=called[:3]
                with no_host():
                    diag=result.decode_result(packet,returned,binding)
                    observation=diagnostic_row(fixture['label'],'raw-ABI',raw,diag,fixture)
                observe(observation)
            else:
                for mode,owner in (('direct',native),('selection',selected)):
                    active_call_label=fixture['label']+'/'+mode
                    with no_host():
                        diag=owner.diagnose(raw)
                        observation=diagnostic_row(fixture['label'],mode,raw,diag,fixture)
                    observe(observation)
            count+=1
        assert count==item['cases'] and rows==native_calls==item['native_calls']
        record['fixture_cases']=count;record['fixture_sha256']=item['sha256']
    else:
        observations={}
        for name,fixture_group,label in plan['protocol_plan']['baselines']:
            fixture=next(row for row in fixture_rows(fixture_group) if row['label']==label)
            raw=input_bytes(fixture)
            called=raw_invocation('native-packet-'+name,raw)
            returned,packet,binding=called[:3];observations[name]=called
            with no_host():
                diag=result.decode_result(packet,returned,binding)
                observation=diagnostic_row('native-packet-'+name,'native-raw',raw,diag,fixture)
            observation.update(fixture_group=fixture_group,fixture_label=label,packet_hex=packet.hex())
            observe(observation)
        returned,packet,binding=observations['base'][:3]
        words=struct.unpack('<16Q',packet)
        changes={0:0,1:2,2:result.ABI,3:binding.input_bytes+1,4:0,7:1,10:0,11:0,
                 12:2,13:words[13]^1,14:words[14]^1,15:1}
        for index,value in changes.items():
            with no_host():refusal('packet-word-'+str(index),
                lambda:result.decode_result(changed_word(packet,index,value),returned,binding))
        for index,other in enumerate((b'',packet[:-1],packet+b'\0',bytearray(packet))):
            with no_host():refusal('packet-shape-'+str(index),
                lambda:result.decode_result(other,returned,binding))
        for index,other in enumerate((1,True)):
            with no_host():refusal('returned-'+str(index),
                lambda:result.decode_result(packet,other,binding))
        for index,other in enumerate((
            replace(binding,input_bytes=binding.input_bytes+1),replace(binding,input_sha256=''),
            replace(binding,challenge=bytes([binding.challenge[0]^1])+binding.challenge[1:]),
            replace(binding,source_sha256='bad'),replace(binding,image_sha256='bad'),
            replace(binding,observation='core-vm'),replace(binding,observation='other'),
            replace(binding,arena_bytes=128))):
            with no_host():refusal('binding-'+str(index),
                lambda:result.decode_result(packet,returned,other))
        for where,changes in SHAPE_INCOMPATIBLE.items():
            ret,p,bind=observations['shape-'+str(where)][:3]
            for index,value in changes.items():
                value=result.NONE if value is None else value
                with no_host():refusal('shape-'+str(where)+'-word-'+str(index),
                    lambda:result.decode_result(changed_word(p,index,value),ret,bind))
        for where,index in ((2,8),(8,4)):
            ret,p,bind=observations['shape-'+str(where)][:3]
            corrupt=changed_word(changed_word(p,index,0),9,result.NONE)
            with no_host():refusal('shape-missing-node-'+str(where),
                lambda:result.decode_result(corrupt,ret,bind))
        valid=input_bytes(next(row for row in fixture_rows('vocabulary') if row['label']=='base'))
        for label,kwargs in (
            ('state-minus-one',{'state_delta':-1}),('arena-minus-one',{'arena_delta':-1}),
            ('state-127',{'state_size':127}),('arena-127',{'arena_size':127})):
            called=raw_invocation('short-native-'+label,valid,**kwargs)
            ret,p,bind,before_state,before_arena,state,arena=called
            assert ret==result.ABI and state==before_state and arena==before_arena
            observe({'label':'short-native-'+label,'status_u32':ret,
                     'state_unchanged':True,'arena_unchanged':True,'state_bytes':len(state),'arena_bytes':len(arena)})
            with no_host():refusal('short-frame-'+label,lambda:result.decode_result(p,ret,bind))
        too_large=input_bytes(next(row for row in fixture_rows('byte-limits') if row['label']=='over-byte-limit'))
        before=native_calls
        for mode,owner in (('direct',native),('selection',selected)):
            with no_host():refusal('public-over-byte-'+mode,lambda:owner.diagnose(too_large),ValueError)
        assert native_calls==before
        del too_large
        refusal('wrong-manifest-hash',
            lambda:result.BackendSupportResultSelection(str(manifest),'0'*64),ValueError)
        for drift in ('source','image','manifest'):
            folder=ARTIFACTS/('custody-'+drift);folder.mkdir(mode=0o700)
            paths={key:folder/name for key,name in
                (('source','source.hepta'),('image','image.bin'),('manifest','manifest.json'))}
            paths['source'].write_bytes(result.source_path().read_bytes())
            paths['image'].write_bytes((ARTIFACTS/'build'/manifest_value['image_path']).read_bytes())
            paths['manifest'].write_text(json.dumps({**manifest_value,'image_path':'image.bin'}))
            wanted=digest(paths['manifest'].read_bytes())
            with patch.object(result,'source_path',return_value=paths['source']):
                local=result.BackendSupportResultSelection(str(paths['manifest']),wanted)
                allowed_entries.append((local.image._entry,local.image._image_address))
                image_identity(local.image)
                after_call=lambda path=paths[drift]:path.write_bytes(path.read_bytes()+b' ')
                active_call_label='real-during-call-drift-'+drift
                try:
                    with no_host():refusal(active_call_label,lambda:local.diagnose(valid),ValueError)
                finally:after_call=None
            observe({'label':'custody-'+drift+'-mapped-original-bytes','mapping':image_identity(local.image)})
        assert observation_labels==plan['protocol_plan']['observation_labels']
        assert native_entry_labels==plan['protocol_plan']['native_entry_labels']
        assert rows==plan['protocol_observations'] and native_calls==plan['protocol_native_calls']
    selected.check()
    record['loaded_after']=image_identity(native)
    assert record['loaded_before']==record['loaded_after']
    assert input_unchanged_checks==native_calls
    assert native_attempts==native_calls
    record.update(status='NATIVE_DIAGNOSTIC_GROUP_PASS',observations=rows,native_entry_calls=native_calls,
        native_entry_attempts=native_attempts,
        private_input_unchanged_checks=input_unchanged_checks,distinct_result_tags=len(nonces),
        native_entry_labels=native_entry_labels,wall_seconds=time.monotonic()-started,
        ru_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
except BaseException as error:
    record.update(status='FAILED',error_type=type(error).__name__,error=str(error),
        native_entry_attempts=native_attempts,
        observations=rows,native_entry_calls=native_calls,native_entry_labels=native_entry_labels,
        wall_seconds=time.monotonic()-started)
    traceback.print_exc();raise
finally:
    result._invoke_native_entry=actual_ffi
    log.flush();os.fsync(log.fileno());log.close()
    raw=(out/'observations.jsonl').read_bytes()
    record.update(observation_bytes=len(raw),observation_sha256=digest(raw))
    with (out/'result.json').open('x') as stream:
        json.dump(record,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print(json.dumps(record),flush=True)
