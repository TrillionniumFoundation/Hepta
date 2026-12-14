"""Read retained records only. No repository imports, compiler, ADB or native execution."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent / 'retained'
INPUT = json.loads((ROOT / 'REVIEW_INPUTS.json').read_bytes())
PACKET = json.loads((ROOT / 'ORIGINAL_RECORDS.json').read_bytes())
RECORDS = {}
for name, item in PACKET['members'].items():
    raw = base64.b64decode(item['base64'], validate=True)
    assert len(raw) == item['bytes'] and sha256(raw).hexdigest() == item['sha256']
    RECORDS[name] = raw
assert len(RECORDS) == 80
PREFIX = 'android-rx-observation-v2/'
report_raw = RECORDS[PREFIX + 'summary.json']
s = json.loads(report_raw)
old_raw = RECORDS['android-rx-observation-v1/summary.json']
old = json.loads(old_raw)
assert sha256(old_raw).hexdigest() == '93438aa2ecce24a215889fe290d5d4b3f6979afdbd220906181fca87ff8f4311'
assert old['status'] == 'FAIL' and old['native_requests'] == old['native_invocations'] == 0
assert not old['device_directory_created'] and not old['device_directory_creation_unknown']
assert RECORDS['android-rx-observation-v1/compile-assembly.stderr'] == b'fatal error: error in backend: IO failure on output stream: Disk quota exceeded\n'
probe = json.loads(RECORDS['BUILD_TEMP_PROBE.json'])
assert probe['rows'][0]['status'] == 'WRITE_PASS' and probe['rows'][1]['errno'] == 122
assert all(row['owned_probe_removed'] for row in probe['rows'])
assert s['status'] == 'PASS' and s['schema'] == 'hepta.hia.android-arm64-scalar-native-qualification.v2'
assert s['native_requests'] == s['native_invocations'] == 1
assert s['whole_timeout_seconds'] == 240 and s['cleanup_reserved_within_whole_seconds'] == 45
assert s['command_cleanup_timeout_seconds'] == 3 and s['wall_seconds'] < 240
assert s['device_execution_terminal_observed'] and s['device_cleanup_confirmed']
assert s['source_before'] == s['source_after'] and len(s['source_before']['files']) == 3253
assert s['source_before']['git_tree'] == INPUT['tree']
assert s['tools_before'] == s['tools_after'] and s['artifacts_before'] == s['artifacts_after']
assert s['observer_source_before'] == s['observer_source_after']
assert s['device_before'] == s['device_after'] and s['fixture_sha256'] == INPUT['fixture_hashes']
assert s['retained_subjects_before'] == s['retained_subjects_after']
assert s['retained_subjects_before']['producer_source']['commit'] == '7e9761f656f1ebb271f60927faa6514afbc70fcd'
assert s['retained_subjects_before']['objects_checked'] == 22
for name, text in INPUT['source_changes'].items():
    assert sha256(text.encode()).hexdigest() == s['source_before']['files'][name]
for item in INPUT['static_review']['files']:
    assert item['sha256'] == s['source_before']['files'][item['path']]
assert INPUT['static_review']['original_bodies'] == {
    'abi_validator_exact': True, 'c_observer_main_except_two_observations_exact': True}
for item in (INPUT['terminal'], INPUT['failed_terminal']):
    assert item['output_complete'] and item['terminal_publication_confirmed'] and not item['timed_out']
assert INPUT['terminal']['exit_code'] == 0 and INPUT['terminal']['state'] == 'succeeded'
assert INPUT['failed_terminal']['exit_code'] == 1 and INPUT['failed_terminal']['state'] == 'failed'
for row in s['commands']:
    assert row['status'] == 'COMPLETED' and row['returncode'] == 0
    for stream in ('stdout', 'stderr'):
        raw = RECORDS[PREFIX + row['label'] + '.' + stream]
        assert len(raw) == row[stream + '_retained_bytes']
        assert sha256(raw).hexdigest() == row[stream + '_retained_sha256']
        if row['identity_output_omitted']:
            assert raw == b'[device identity bytes deliberately omitted]\n'
        else:
            assert len(raw) == row[stream + '_original_prefix_bytes']
            assert sha256(raw).hexdigest() == row[stream + '_original_prefix_sha256']
native = [r for r in s['commands'] if r['label'] == 'native']
assert len(native) == 1 and native[0]['declared_timeout_seconds'] == 20
assert s['commands'][-2]['label'] == 'device-remove-own-file'
assert s['commands'][-1]['label'] == 'device-remove-own-directory'
assert RECORDS[PREFIX + 'native.stderr'] == b''

# Parse actual ELF independently of the qualifier and producer modules.
def symbol(image, name, length, executable):
    head = struct.unpack_from('<16sHHIQQQIHHHHHH', image)
    assert head[0][:7] == b'\x7fELF\x02\x01\x01' and head[1] == (2 if executable else 1)
    assert head[2] == 183 and head[3] == 1 and head[8] == 64 and head[11] == 64
    assert 0 < head[12] < 4096 and head[6] + head[12] * 64 <= len(image)
    sections = [struct.unpack_from('<IIQQQQIIQQ', image, head[6] + 64*i) for i in range(head[12])]
    if not executable:
        assert all(row[5] == 0 for row in sections if row[1] in (4,9))
    matches = []
    for section in sections:
        if section[1] != 2: continue
        assert section[9] == 24 and section[5] % 24 == 0 and section[4] + section[5] <= len(image)
        strings = sections[section[6]]
        assert strings[1] == 3 and strings[4] + strings[5] <= len(image)
        table = image[strings[4]:strings[4]+strings[5]]
        for pos in range(section[4], section[4]+section[5], 24):
            at, info, visibility, sh, address, extent = struct.unpack_from('<IBBHQQ', image, pos)
            assert at < len(table) and table.find(b'\0', at) >= at
            if table[at:table.find(b'\0', at)] != name.encode(): continue
            assert info == 0x12 and visibility == 0 and 0 < sh < len(sections) and extent == length
            text = sections[sh]
            assert text[1] == 1 and text[2] & 6 == 6 and text[2] & 1 == 0
            displacement = address - text[3] if executable else address
            assert 0 <= displacement and displacement + length <= text[5]
            offset = text[4] + displacement
            assert offset + length <= len(image)
            matches.append({'address':address,'file_offset':offset,'length':length,'bytes':image[offset:offset+length]})
    assert len(matches) == 1
    match = matches[0]
    if executable:
        assert head[9] == 56 and 1 <= head[10] <= 32 and head[5] + head[10]*56 <= len(image)
        programs = [struct.unpack_from('<IIQQQQQQ', image, head[5]+i*56) for i in range(head[10])]
        assert not any(p[0] in (2,3) for p in programs)
        assert [p[1] for p in programs if p[0] == 0x6474e551] == [6]
        loads = [p for p in programs if p[0] == 1]
        assert all(p[1] in (4,5,6) and p[5] <= p[6] and p[2]+p[5] <= len(image)
                   and p[7] >= 16384 and p[7] & (p[7]-1) == 0 and p[2]%p[7] == p[3]%p[7] for p in loads)
        assert sum(p[1] == 5 and p[3] <= match['address'] and match['address']+length <= p[3]+p[5]
                   and p[2]+match['address']-p[3] == match['file_offset'] for p in loads) == 1
    return match

elf = RECORDS[PREFIX + 'observer.elf']
elf_hash = sha256(elf).hexdigest()
assert elf_hash == s['artifacts_before']['observer.elf'] == s['device_artifact_before'] == s['device_artifact_after']
programs = INPUT['programs']
texts, linked = [], []
for entry in programs:
    obj = RECORDS[PREFIX + entry['name'] + '.o']
    assert sha256(obj).hexdigest() == entry['object_sha256']
    object_symbol = symbol(obj, entry['name'], entry['text_bytes'], False)
    actual = symbol(elf, entry['name'], entry['text_bytes'], True)
    assert object_symbol['bytes'] == actual['bytes']
    assert sha256(actual['bytes']).hexdigest() == entry['text_sha256']
    texts.append(actual.pop('bytes')); linked.append(actual)
assert linked == s['linked_functions']

# Independent closed-form integer oracles, rather than importing the generator.
expected = []
for width in (8,32,64):
    mask = 2**width-1
    inputs = range(256) if width == 8 else sorted({0,1,2,3,127,128,255,256,
      mask//3,mask//3+1,mask//2,mask//2+1,mask-2,mask-1,mask})
    for stage in range(3):
        target = len(expected)
        cases = []
        for x in inputs:
            value = (x-1,3*x-3,3*x-4)[stage] & mask
            cases.append(([x]+[0]*5,value))
        expected.append(cases)
mask = 2**64-1
rows = [[0]*6,[1,2,3,4,5,6],[mask]*6] + [[mask if i==j else 0 for i in range(6)] for j in range(6)]
expected.append([(row,sum(value*17**(5-i) for i,value in enumerate(row)) & mask) for row in rows])
expected.append([([0]*6,0xfedcba9876543210)])
flat = [(target, arguments, value) for target, cases in enumerate(expected) for arguments, value in cases]
assert len(flat) == 868 and [len(c) for c in expected] == [p['cases'] for p in programs]
fixture = RECORDS[PREFIX + 'fixture.inc'].decode('ascii')
case_prefix = 'static const struct test_case cases[] = {'
case_line = [line for line in fixture.splitlines() if line.startswith(case_prefix)]
assert len(case_line) == 1
body = case_line[0][len(case_prefix):-2]
pieces = re.findall(r'\{([0-9]+),\{((?:UINT64_C\([0-9]+\),?){6})\},UINT64_C\(([0-9]+)\)\}',body)
assert len(pieces) == 868
reconstructed = ','.join('{'+a+',{'+b+'},UINT64_C('+c+')}' for a,b,c in pieces)
assert reconstructed == body
observed_fixture = [(int(target),[int(x) for x in re.findall(r'UINT64_C\(([0-9]+)\)',arguments)],int(value)) for target,arguments,value in pieces]
assert observed_fixture == flat
for index, text in enumerate(texts):
    prefix = 'static const unsigned char text_'+str(index)+'[] = {'
    rows = [line for line in fixture.splitlines() if line.startswith(prefix)]
    assert len(rows) == 1 and bytes(int(x) for x in rows[0][len(prefix):-2].split(',')) == text

raw = RECORDS[PREFIX + 'native.stdout']
lines = raw.decode('ascii').splitlines()
assert len(lines) == 912
maps = []
for phase, records in (('before',lines[:11]),('after',lines[-11:])):
    for index, (line, info) in enumerate(zip(records, linked)):
        values = line.split(' ')
        assert values[:3] == ['map',str(index),phase] and len(values) == 9 and values[-1] == 'r-xp'
        assert all(re.fullmatch('[0-9a-f]{16}',v) for v in values[3:8])
        address,length,start,end,offset = (int(v,16) for v in values[3:8])
        assert address == info['address'] and length == info['length']
        assert start <= address < address+length <= end
        assert offset+address-start == info['file_offset']
        maps.append({'target':index,'phase':phase,'address':address,'length':length,
                     'start':start,'end':end,'file_offset':offset,'permissions':'r-xp'})
assert maps == s['observation']['mapping_records']
assert all({k:v for k,v in a.items() if k!='phase'} == {k:v for k,v in b.items() if k!='phase'} for a,b in zip(maps[:11],maps[11:]))
middle = lines[11:-11]
assert middle[:11] == ['text '+str(i)+' before '+text.hex() for i,text in enumerate(texts)]
assert middle[-11:] == ['text '+str(i)+' after '+text.hex() for i,text in enumerate(texts)]
for index, (line, (_,_,expected_value)) in enumerate(zip(middle[11:-11],flat)):
    row = line.split(' ')
    assert len(row) == 19 and row[:2] == ['case',str(index)]
    assert all(re.fullmatch('[0-9a-f]{16}',v) for v in row[2:])
    values = [int(v,16) for v in row[2:]]
    assert values[0] == values[1] == expected_value
    assert values[2] == values[3] and values[2]%16 == 0
    assert values[4:15] == [0x13579bdf24680000 | reg for reg in range(19,30)]
    assert values[15] == values[16]

review = {'schema':'hepta.audit.android-rx-retained-root-review.v1','status':'PASS',
 'consumer_commit':INPUT['source'],'consumer_tree':INPUT['tree'],'consumer_files':3253,
 'producer_commit':'7e9761f656f1ebb271f60927faa6514afbc70fcd','producer_objects_reemitted':False,
 'original_execution_job':INPUT['terminal']['job_id'],'original_failure_job':INPUT['failed_terminal']['job_id'],
 'original_summary_sha256':sha256(report_raw).hexdigest(),'original_summary_bytes':len(report_raw),
 'original_stdout_sha256':sha256(raw).hexdigest(),'original_stdout_bytes':len(raw),'original_stdout_lines':912,
 'observer_elf_sha256':elf_hash,'original_wall_seconds':s['wall_seconds'],
 'records_verified':80,'programs':11,'calls':868,'complete_live_text_snapshots':22,'actual_rx_mapping_observations':22,
 'checks':{'all_original_archive_bytes':True,'complete_source_before_after':True,'same_retained_11_object_bytes':True,
  'whole_elf_symbols_and_rx_file_relations':True,'independent_modular_arithmetic_and_compiled_fixture':True,
  'all_full_x0_results_and_integer_abi':True,'all_22_before_after_actual_private_rx_ranges':True,
  'all_mapping_offsets_equal_actual_linked_elf':True,'complete_loaded_text_before_after':True,
  'original_command_terminal_and_budget':True,'same_device_and_executable':True,'owned_device_cleanup':True,
  'first_tmp_quota_failure_preserved':True},
 'limitations':{'new_native_execution_by_reviewer':False,'continuous_permissions_proved':False,
  'backing_inode_independently_attested':False,'whole_isa_or_loader_refinement_proved':False,
  'whole_abi_formally_proved':False,'native_android_compiler_or_installed_worker':False,
  'bionic_jni_app_qualified':False,'gpu_npu_qualified':False,'benchmark':False,'whole_release_qualified':False},
 'original_limits':{'whole_seconds':240,'cleanup_reserved_seconds':45,'native_command_seconds':20,'command_reap_seconds':3},
 'mapping_records':maps}
(ROOT/'ROOT_ANDROID_RX_REVIEW.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in review.items() if k!='mapping_records'},sort_keys=True))
