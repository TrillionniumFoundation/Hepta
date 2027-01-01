"""One bounded native Core call-result diagnostic group.

Submitted JSON is never parsed or classified by host policy in this child.
Frozen control JSON is separate. Full tuples are retained per invocation;
other Core refusals remain explicitly unprojected.
"""
from pathlib import Path
from dataclasses import asdict, replace
from contextlib import ExitStack
from unittest.mock import patch
import base64
import ctypes
import gzip
import io
import json
import os
import resource
import secrets
import struct
import sys
import time
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_core_call_result import native_child_context, digest
from tools.hia_core_call_result_native_cases import tuple_bytes, protocol_plan, protocol_mutations, call_protocol_mutations, diagnostic_tuple

context = native_child_context()
BASE, ARTIFACTS, SOURCE = context["base"], context["artifacts"], context["source"]
os.umask(0o077)
for kind, limit in (
    (resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
    (resource.RLIMIT_AS, 256 << 20), (resource.RLIMIT_STACK, 8 << 20),
    (resource.RLIMIT_FSIZE, 16 << 20), (resource.RLIMIT_NOFILE, 32),
):
    resource.setrlimit(kind, (limit, limit))
libc = ctypes.CDLL(None, use_errno=True)
libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
libc.prctl.restype = ctypes.c_int
assert libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0
sys.path.insert(0, str(SOURCE))
from hepta import hia_core_call_result as result
import hepta.hia_program

group = sys.argv[1]
out = BASE / "groups" / group
assert out.is_dir()
(out / "tuples").mkdir(mode=0o700)
plan = json.loads((BASE / "plan.json").read_bytes())
assert plan["protocol_plan"] == protocol_plan()
manifest = ARTIFACTS / "build/manifest.json"
manifest_raw = manifest.read_bytes()
manifest_value = json.loads(manifest_raw)
manifest_sha = digest(manifest_raw)
selected = result.CoreCallResultSelection(str(manifest), manifest_sha)
native = selected.image
assert type(native) is result.NativeCoreCallResult
assert result.source_path() == SOURCE / "examples/hia_bootstrap/core_call_result.hepta"
native_calls = 0
native_attempts = 0
allowed_entries = [(native._entry,native._image_address)]
after_call = None
input_unchanged_checks = 0
nonces = set()
rows = 0
observation_labels = []
native_entry_labels = []
active_call_label = None
started = time.monotonic()
record = {
    "status": "STARTED", "group": group, "manifest_sha256": manifest_sha,
    "source_sha256": manifest_value["source_sha256"], "image_sha256": manifest_value["image_sha256"],
    "plan_sha256": digest((BASE / "plan.json").read_bytes()),
    "runner_sha256": digest(Path(__file__).read_bytes()),
    "real_source_resource": str(result.source_path()),
    "limits": {"cpu_seconds": 10, "address_bytes": 256 << 20, "stack_bytes": 8 << 20,
               "file_bytes": 16 << 20, "descriptors": 32, "core_dumpable": False},
}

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
        'hepta.hia_program._decode','hepta.hia_program._primitive_structure',
        'hepta.hia_program._reference_primitive_structure','hepta.hia_program._function_shape',
        'hepta.hia_program._reference_function_shape','hepta.hia_program._verify_function',
        'hepta.hia_program.verify_program','hepta.hia_program._BlockCheck.value'):
        stack.enter_context(patch(name,side_effect=AssertionError('host input policy/parser called')))
    return stack


log = (out / "observations.jsonl").open("x")
def observe(value):
    global rows
    assert type(value["label"]) is str
    log.write(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
    log.flush()
    observation_labels.append(value["label"])
    rows += 1

def verify_binding(diag, raw):
    bind = diag.binding
    assert (bind.input_bytes, bind.input_sha256, bind.flags,
            bind.source_sha256, bind.image_sha256, bind.execution) == (
        len(raw), digest(raw), 0, manifest_value["source_sha256"], manifest_value["image_sha256"], "native")
    assert bind.challenge not in nonces
    nonces.add(bind.challenge)

def retained_tuple(actual, expected):
    raw = tuple_bytes(actual)
    expected_raw = tuple_bytes(expected)
    assert raw == expected_raw and actual == expected
    assert len(raw) < 16 << 20
    relative = "tuples/" + str(rows).zfill(6) + ".json"
    with (out / relative).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return {"actual_tuple_path": relative, "actual_tuple_bytes": len(raw), "actual_tuple_sha256": digest(raw),
            "expected_tuple_bytes": len(expected_raw), "expected_tuple_sha256": digest(expected_raw)}

def check_fixture_row(row):
    raw = base64.b64decode(row["input_base64"], validate=True)
    assert len(raw) == row["input_bytes"] and digest(raw) == row["input_sha256"]
    expected = tuple_bytes(row["expected"])
    assert len(expected) == row["expected_bytes"] and digest(expected) == row["expected_sha256"]
    return raw

def diagnostic_row(label, mode, raw, diag, expected):
    actual=diagnostic_tuple(diag)
    verify_binding(diag,raw)
    return {'label':label,'mode':mode,'input_bytes':len(raw),'input_sha256':digest(raw),
        **retained_tuple(actual,expected),'status_u32':diag.status,'reason':diag.reason,
        'disposition':diag.disposition,'message_parameters':diag.message_parameters,
        'binding':{**asdict(diag.binding),'challenge':diag.binding.challenge.hex()}}


def run_fixture(row):
    global active_call_label
    raw = check_fixture_row(row)
    for mode, owner in (("direct", native), ("selection", selected)):
        active_call_label = row["label"] + "/" + mode
        with no_host():
            diag = owner.diagnose(raw)
            captured = diagnostic_row(row["label"], mode, raw, diag, row["expected"])
        observe(captured)

def fixture_rows(group_name):
    item = next(row for row in plan["diagnostic_groups"] if row["group"] == group_name)
    raw = (BASE / item["path"]).read_bytes()
    assert len(raw) == item["bytes"] and digest(raw) == item["sha256"]
    with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as stream:
        for line in stream:
            yield json.loads(line)

def raw_invocation(label, raw, *, state_delta=0, arena_delta=0, minimal=False):
    global active_call_label
    active_call_label=label
    state_size,arena_size=result.scratch_sizes(len(raw))
    if minimal:state_size,arena_size=128+result.TRAILER_BYTES,128
    state_size+=state_delta;arena_size+=arena_delta
    source=ctypes.create_string_buffer(raw,max(1,len(raw)))
    state=ctypes.create_string_buffer(state_size);arena=ctypes.create_string_buffer(arena_size)
    binding=result.InvocationBinding(len(raw),digest(raw),0,secrets.token_bytes(16),
        manifest_value['source_sha256'],manifest_value['image_sha256'],'native')
    if state_size>=result.TRAILER_BYTES:
        state[state_size-result.TRAILER_BYTES:state_size-result.TRAILER_BYTES+16]=binding.challenge
    before=image_identity(native)
    try:
        with no_host():
            returned=result._invoke_native_entry(native._entry,source,len(raw),state,state_size,arena,arena_size)
    finally:
        assert image_identity(native)==before
    return returned,state.raw,arena.raw,binding


def refusal(label, callback, error_type=result.ResultProtocolError):
    try:
        callback()
    except error_type as error:
        assert type(error) is error_type
        observe({"label": label, "expected_rejection": type(error).__name__, "message": str(error)})
    else:
        raise AssertionError("expected rejection missing: " + label)

def changed_word(packet, index, value, offset=0):
    changed = bytearray(packet)
    struct.pack_into("<Q", changed, len(packet)-result.TRAILER_BYTES + offset + index * 8, value)
    return bytes(changed)

def decode_observation(observation, packet=None, arena=None):
    returned, old_packet, old_arena, binding = observation
    return result.decode_result(old_packet if packet is None else packet,
                                old_arena if arena is None else arena, returned, binding)

try:
    record['loaded_before']=image_identity(native)
    result._invoke_native_entry=observed_ffi
    if group!='protocol-and-custody':
        item=next(row for row in plan['diagnostic_groups'] if row['group']==group)
        count=0
        for row in fixture_rows(group):
            run_fixture(row)
            count+=1
        assert count==item['cases'] and rows==native_calls==2*count
        record['fixture_cases']=count
        record['fixture_sha256']=item['sha256']
    else:
        observations={}
        for name,fixture_group,label in plan['protocol_plan']['baselines']:
            fixture=next(row for row in fixture_rows(fixture_group) if row['label']==label)
            raw=check_fixture_row(fixture)
            called=raw_invocation('native-packet-'+name,raw)
            observations[name]=called
            returned,state,arena,binding=called
            with no_host():
                diag=result.decode_result(state,arena,returned,binding)
                captured=diagnostic_row('native-packet-'+name,'native-raw',raw,diag,fixture['expected'])
            for suffix,data in (('state.bin',state),('arena.bin',arena)):
                path=out/(name+'.'+suffix)
                with path.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
            captured.update(fixture_group=fixture_group,fixture_label=label,
                frame_hex=state[-result.TRAILER_BYTES:-result.CONTEXT_BYTES].hex(),
                state_path=name+'.state.bin',state_bytes=len(state),state_sha256=digest(state),
                arena_path=name+'.arena.bin',arena_bytes=len(arena),arena_sha256=digest(arena))
            observe(captured)
        returned,state,arena,binding=observations['instruction']
        for label,s,a,r in protocol_mutations(state,arena,returned):
            with no_host():
                refusal('original-mutation-'+label,lambda:result.decode_result(s,a,r,binding))
        for label,s,a,r,b in call_protocol_mutations(observations):
            with no_host():
                refusal('call-mutation-'+label,lambda:result.decode_result(s,a,r,b))
        for label,name,word,value in (
            ('accepted-with-reason','accepted',6,1),
            ('unprojected-with-reason','unprojected',6,1),
            ('terminator-with-operation','terminator',18,0),
            ('terminator-with-related','terminator',20,1)):
            r,s,a,b=observations[name]
            corrupt=changed_word(s,word,value)
            with no_host():
                refusal(label,lambda:result.decode_result(corrupt,a,r,b))
        other_tag=bytes([binding.challenge[0]^1])+binding.challenge[1:]
        for name,other in (('tag',replace(binding,challenge=other_tag)),
                           ('flags',replace(binding,flags=1)),
                           ('length',replace(binding,input_bytes=binding.input_bytes+1))):
            with no_host():
                refusal('binding-'+name,lambda:result.decode_result(state,arena,returned,other))
        valid_raw=check_fixture_row(next(row for row in fixture_rows('fixed-1') if row['label']=='accepted-identity'))
        for label,kwargs in (('short-state',{'state_delta':-1}),('short-arena',{'arena_delta':-1})):
            r,s,a,b=raw_invocation(label,valid_raw,**kwargs)
            assert r==result.ABI
            with no_host():refusal(label,lambda:result.decode_result(s,a,r,b))

        too_large=b'x'*(result.MAX_BYTES+1)
        count=native_calls
        for mode,owner in (('direct',native),('selection',selected)):
            with no_host():
                refusal('public-over-byte-'+mode,lambda:owner.diagnose(too_large),ValueError)
        assert native_calls==count
        r,s,a,b=raw_invocation('raw-ABI-HIA-BYTE_LIMIT',too_large,minimal=True)
        words=struct.unpack('<32Q',s[-result.TRAILER_BYTES:-result.CONTEXT_BYTES])
        nonce=struct.unpack('<QQ',b.challenge)
        assert r==0xfffffffe and words[:2]==nonce and words[9:11]==nonce
        assert words[2:9]==(result.MAGIC,1,result.SCOPE_ID,r,0,len(too_large),2)
        assert not any(words[11:])
        assert b.challenge not in nonces;nonces.add(b.challenge)
        observe({'label':'raw-ABI-HIA-BYTE_LIMIT','input_bytes':len(too_large),
            'input_sha256':digest(too_large),'status_u32':r,'disposition':'UNPROJECTED_CORE_REFUSAL',
            'reason':None,'not_public_owner_profile':True,'frame_hex':s[-result.TRAILER_BYTES:-result.CONTEXT_BYTES].hex(),
            'binding':{**asdict(b),'challenge':b.challenge.hex()}})
        del too_large
        refusal('wrong-manifest-hash',
                lambda:result.CoreCallResultSelection(str(manifest),'0'*64),ValueError)
        for drift in ('source','image','manifest'):
            folder=ARTIFACTS/('custody-'+drift);folder.mkdir(mode=0o700)
            paths={'source':folder/'source.hepta','image':folder/'image.bin','manifest':folder/'manifest.json'}
            paths['source'].write_bytes((SOURCE/'examples/hia_bootstrap/core_call_result.hepta').read_bytes())
            paths['image'].write_bytes((ARTIFACTS/'build'/manifest_value['image_path']).read_bytes())
            paths['manifest'].write_text(json.dumps({**manifest_value,'image_path':'image.bin'}))
            wanted=digest(paths['manifest'].read_bytes())
            with patch.object(result,'source_path',return_value=paths['source']):
                local=result.CoreCallResultSelection(str(paths['manifest']),wanted)
                image_identity(local.image)
                allowed_entries.append((local.image._entry,local.image._image_address))
                after_call=lambda path=paths[drift]:path.write_bytes(path.read_bytes()+b' ')
                active_call_label='real-during-call-drift-'+drift
                try:
                    with no_host():refusal(active_call_label,lambda:local.diagnose(valid_raw),ValueError)
                finally:after_call=None
            observe({'label':'custody-'+drift+'-mapped-original-bytes','mapping':image_identity(local.image)})
        old_entry=native._entry
        old_restype,old_argtypes=old_entry.restype,old_entry.argtypes
        ffi_type=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
        for control in ('entry-object','entry-address','restype','argtypes'):
            before_calls=native_attempts
            try:
                if control=='entry-object':native._entry=lambda *args:0
                elif control=='entry-address':native._entry=ffi_type(native._image_address+1)
                elif control=='restype':old_entry.restype=ctypes.c_uint32
                else:old_entry.argtypes=(ctypes.c_void_p,)
                with no_host():refusal('ffi-'+control,lambda:native.diagnose(valid_raw),ValueError)
                assert native_attempts==before_calls
            finally:
                native._entry=old_entry;old_entry.restype=old_restype;old_entry.argtypes=old_argtypes
        assert observation_labels==plan['protocol_plan']['observation_labels']
        assert native_entry_labels==plan['protocol_plan']['native_entry_labels']
        assert rows==plan['protocol_observations'] and native_calls==plan['protocol_native_calls']

    selected.check()
    record['loaded_after']=image_identity(native)
    assert record['loaded_before']==record['loaded_after']
    assert input_unchanged_checks==native_calls==native_attempts
    record.update(status='NATIVE_DIAGNOSTIC_GROUP_PASS',observations=rows,
        native_entry_calls=native_calls,native_entry_attempts=native_attempts,
        private_input_unchanged_checks=input_unchanged_checks,distinct_result_tags=len(nonces),
        native_entry_labels=native_entry_labels,wall_seconds=time.monotonic()-started,
        ru_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

except BaseException as error:
    record.update(status="FAILED", error_type=type(error).__name__, error=str(error),
                  observations=rows, native_entry_calls=native_calls,native_entry_attempts=native_attempts,
                  native_entry_labels=native_entry_labels, wall_seconds=time.monotonic() - started)
    traceback.print_exc()
    raise
finally:
    result._invoke_native_entry=actual_ffi
    log.flush()
    os.fsync(log.fileno())
    log.close()
    raw = (out / "observations.jsonl").read_bytes()
    record.update(observation_bytes=len(raw), observation_sha256=digest(raw))
    with (out / "result.json").open("x") as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps(record), flush=True)
