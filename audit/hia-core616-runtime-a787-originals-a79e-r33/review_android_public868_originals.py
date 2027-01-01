from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import stat
import struct
import zipfile

ROOT = Path('/tmp/hia-root-current-blockers-a79e-r33')
ACTUAL = Path('/tmp/hia-android-public-scalar-readonly-a79e-r1/actual')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data):
    return {'bytes': len(data), 'sha256': sha(data)}


def elf(data):
    assert data[:7] == b'\x7fELF\x02\x01\x01'
    kind, machine = struct.unpack_from('<HH', data, 16)
    assert kind in (1, 2) and machine == 183
    shoff = struct.unpack_from('<Q', data, 40)[0]
    entsize, count, names_index = struct.unpack_from('<HHH', data, 58)
    assert entsize == 64 and shoff + count * entsize <= len(data)
    rows = [struct.unpack_from('<IIQQQQIIQQ', data, shoff + i * entsize) for i in range(count)]
    names_row = rows[names_index]
    names = data[names_row[4]:names_row[4] + names_row[5]]
    string = lambda text, pos: text[pos:text.index(b'\0', pos)].decode('ascii')
    sections = {}
    symbols = {}
    for index, row in enumerate(rows):
        name = string(names, row[0])
        if row[1] != 8:
            assert row[4] + row[5] <= len(data)
        sections[name] = {'row': row, 'index': index, 'bytes': data[row[4]:row[4]+row[5]]}
        if row[1] == 2:
            assert row[9] == 24
            strings_row = rows[row[6]]
            strings = data[strings_row[4]:strings_row[4]+strings_row[5]]
            for offset in range(row[4], row[4]+row[5], 24):
                s = struct.unpack_from('<IBBHQQ', data, offset)
                name = string(strings, s[0])
                if name:
                    symbols[name] = {'section': s[3], 'value': s[4], 'size': s[5]}
    phoff = struct.unpack_from('<Q', data, 32)[0]
    phentsize, phnum = struct.unpack_from('<HH', data, 54)
    segments = []
    if phnum:
        assert phentsize == 56 and phoff + phnum * phentsize <= len(data)
        segments = [struct.unpack_from('<IIQQQQQQ', data, phoff+i*phentsize) for i in range(phnum)]
    return {'kind': kind, 'rows': rows, 'sections': sections, 'symbols': symbols, 'segments': segments}


def symbol_bytes(data, parsed, name):
    s = parsed['symbols'][name]
    row = parsed['rows'][s['section']]
    offset = row[4] + s['value'] - row[3]
    assert 0 <= s['value'] - row[3] and s['value'] - row[3] + s['size'] <= row[5]
    return data[offset:offset+s['size']]


def evaluate(program, arguments):
    assert program['schema'] == 'hepta.hia.program.v8' and len(program['functions']) == 1
    f = program['functions'][0]
    assert f['effects'] == [] and len(f['blocks']) == 1 and len(f['params']) == len(arguments)
    b = f['blocks'][0]
    assert b['id'] == f['entry'] and b['params'] == f['params']
    values = {}
    for p, a in zip(f['params'], arguments):
        assert p['type'] in ('u8', 'u32', 'u64')
        assert isinstance(a, int) and 0 <= a < 1 << int(p['type'][1:])
        values[p['name']] = a
    for op in b['ops']:
        assert len(op['out']) == 1
        out = op['out'][0]
        assert out['type'] in ('u8', 'u32', 'u64') and out['name'] not in values
        mask = (1 << int(out['type'][1:])) - 1
        args = [values[n] for n in op['args']]
        if op['op'] == 'const':
            assert not args and set(op['attrs']) == {'value'}
            v = op['attrs']['value']
            assert type(v) is int and 0 <= v <= mask
        else:
            assert op['attrs'] == {} and len(args) == 2
            a, c = args
            if op['op'] == 'int.add.wrap':
                v = (a + c) & mask
            elif op['op'] == 'int.sub.wrap':
                v = (a - c) & mask
            elif op['op'] == 'int.mul.wrap':
                v = (a * c) & mask
            else:
                raise AssertionError(op['op'])
        values[out['name']] = v
    assert b['term']['op'] == 'ret' and len(b['term']['values']) == 1
    return values[b['term']['values'][0]]


packet = json.loads((ROOT / 'android-public868-complete-custody.json').read_bytes())
archive = ACTUAL / 'HIA_b931_db57_Android_Public868_Originals.zip'
raw = archive.read_bytes()
assert len(raw) == 3933750 and sha(raw) == 'fd120ff9088b2cf5dbd12e429679f3cdf7aec1064239a41e6ab53bc4a47d07d7'
z = zipfile.ZipFile(archive)
manifest = json.loads((ACTUAL / 'ARCHIVE_MANIFEST.json').read_bytes())
assert len(manifest) == len(z.infolist()) == 78 and z.testzip() is None
assert {m['path'] for m in manifest} == set(z.namelist())
expanded = 0
for m in manifest:
    assert not PurePosixPath(m['path']).is_absolute() and '..' not in PurePosixPath(m['path']).parts
    b = z.read(m['path'])
    assert pin(b) == {k:m[k] for k in ['bytes','sha256']}
    info = z.getinfo(m['path'])
    assert f'{info.CRC:08x}' == m['zip_crc32']
    mode = info.external_attr >> 16
    assert stat.S_ISREG(mode) and stat.S_IMODE(mode) == m['zip_mode']
    assert stat.S_IMODE(m['native9']['st_mode']) == m['source_mode'] and m['native9']['st_size'] == len(b)
    expanded += len(b)
assert expanded == 23525513
summary = json.loads(z.read('qualification/summary.json'))
assert summary['status'] == 'PASS' and summary['native_invocations'] == 1
assert summary['whole_timeout_seconds'] == 240 and summary['cleanup_reserved_within_whole_seconds'] == 45
assert summary['command_cleanup_timeout_seconds'] == 3
assert summary['device_cleanup_confirmed'] is True and summary['cleanup_status'] == 'CONFIRMED'
assert len(summary['commands']) == 22 and all(c['returncode'] == 0 for c in summary['commands'])
for stem in ('SOURCE','GIT','PYTHON','RETAINED'):
    assert z.read(stem+'_BEFORE.json') == z.read(stem+'_AFTER.json')
for k in ('artifacts','observer_source','retained_subjects','tools','source'):
    assert summary[k+'_before'] == summary[k+'_after']
assert summary['device_artifact_before'] == summary['device_artifact_after']
release = json.loads(Path('/tmp/hia-root-recovered-a79e-r31/release-selected-originals/qualification__source-before.json').read_bytes())
source_pins = {f['path']:f['sha256'] for f in release['sources']['hepta']['files']}
assert source_pins == summary['source_before']['files'] and len(source_pins) == 7452
assert summary['source_before']['git_tree'] == 'a12e52ce85da0ad483b8fc8b68351335323bb7b7'
refs = json.loads((ACTUAL / 'CASE_REFERENCE_ORIGINALS.json').read_bytes())
assert len(refs) == 22
reference = {}
for r in refs:
    b = r['content'].encode()
    assert pin(b) == {k:r[k] for k in ['bytes','sha256']}
    reference[r['path']] = json.loads(b)
    assert summary['fixture_sha256'][PurePosixPath(r['path']).name] == r['sha256']
assert len(summary['fixture_sha256']) == len(reference) == 22
fixture = z.read('qualification/fixture.inc').decode()
targets = re.findall(r'\{\(const unsigned char \*\)\(uintptr_t\)&(\w+), text_(\d+),(\d+),call_(\d+)\}', fixture)
assert len(targets) == 11
arrays = {int(i):bytes(int(x) for x in numbers.split(',')) for i,numbers in re.findall(r'^static const unsigned char text_(\d+)\[\] = \{([0-9,]+)\};$', fixture, re.M)}
c_cases = [(int(i), [int(x) for x in re.findall(r'UINT64_C\((\d+)\)', a)], int(e))
           for i,a,e in re.findall(r'\{(\d+),\{((?:UINT64_C\(\d+\),?){6})\},UINT64_C\((\d+)\)\}', fixture)]
assert len(c_cases) == 868
native_lines = z.read('qualification/native.stdout').decode().splitlines()
native_cases = [line.split() for line in native_lines if line.startswith('case ')]
assert len(native_cases) == 868
texts = {}
mappings = {}
for line in native_lines:
    w = line.split()
    if w[0] == 'text':
        assert len(w) == 4 and (int(w[1]), w[2]) not in texts
        texts[int(w[1]), w[2]] = bytes.fromhex(w[3])
    elif w[0] == 'mapping':
        assert len(w) == 8 and (int(w[1]), w[2]) not in mappings
        mappings[int(w[1]), w[2]] = (list(int(q,16) for q in w[3:7]), w[7])
    else:
        assert w[0] == 'case'
assert len(texts) == len(mappings) == 22
executable = z.read('qualification/observer.elf')
ex = elf(executable)
assert ex['kind'] == 2
programs = []
case_index = 0
for i,(name,array_index,size,call_index) in enumerate(targets):
    assert int(array_index) == int(call_index) == i
    program = reference['fixtures/'+name+'.core.json']
    function = program['functions'][0]
    assert function['name'] == name
    cases = reference['fixtures/'+name+'.cases.json']
    object_data = z.read('qualification/'+name+'.o')
    obj = elf(object_data)
    assert obj['kind'] == 1
    object_text = obj['sections']['.text']['bytes']
    assert object_text == symbol_bytes(object_data,obj,name) == symbol_bytes(executable,ex,name)
    assert object_text == arrays[i] == texts[i,'before'] == texts[i,'after']
    assert len(object_text) == int(size)
    for phase in ('before','after'):
        (address,length,start,end),permission = mappings[i,phase]
        assert permission == 'r-xp' and address == ex['symbols'][name]['value']
        assert length == len(object_text) and start <= address < address+length <= end
        assert any(s[0] == 1 and s[1] == 5 and s[3] <= address and address+length <= s[3]+s[6] for s in ex['segments'])
    assert mappings[i,'before'] == mappings[i,'after']
    for case in cases:
        args = case['arguments']
        expected = evaluate(program,args)
        assert expected == case['expected']
        assert c_cases[case_index] == (i,args+[0]*(6-len(args)),expected)
        w = native_cases[case_index]
        assert w[:2] == ['case', str(case_index)] and len(w) == 19
        values = [int(x,16) for x in w[2:]]
        assert values[0] == values[1] == expected
        assert values[2] == values[3] and values[2] % 16 == 0
        assert values[4:15] == [0x13579bdf24680000 | register for register in range(19,30)]
        assert values[15] == values[16]
        case_index += 1
    programs.append({'name':name,'cases':len(cases),'object':pin(object_data),'function_text':pin(object_text)})
assert case_index == 868
assert json.loads((ACTUAL/'REQUEST_STDIN.original').read_bytes()) == json.loads(z.read('INPUT.json'))
assert z.read('INPUT.json') == (json.dumps(json.loads((ACTUAL/'REQUEST_STDIN.original').read_bytes()),sort_keys=True,indent=2)+'\n').encode()
review = {
    'schema':'hia.android.public868.originals.root-review.v1','status':'PASS_ORIGINALS_REVIEW',
    'core':'b9319740f37d115735655490a5f3a89a5132cd19','runtime':'db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f',
    'original_job':packet['original_job'],'archive':{**pin(raw),'members':78,'expanded_bytes':expanded},
    'source_hash_bindings':len(source_pins),'reference_files':22,'programs':programs,'individual_cases_recomputed':868,
    'native_invocations':1,'original_commands':22,'original_owner_seconds':240,'cleanup_reserve_seconds':45,
    'cleanup_grace_seconds':3,'original_wall_seconds':summary['wall_seconds'],
    'native_integer_observations':['x0','SP before/after and alignment16','x19-x29','x18 before/after'],
    'full_object_text_to_linked_ELF_and_loaded_before_after_equal':True,
    'all_function_ranges_RX_private_nonwritable':True,'own_device_cleanup_confirmed':True,
    'source_git_python_retained_before_after_byte_equal':True,
    'request_originals_both_retained_all_Python_integer_values_equal':True,
    'native_reruns_by_this_review':0,'whole_ABI_formally_proved':False,'Android_Runtime_release_qualified':False,
    'new_616_combination_qualified_by_this_old_pair_result':False,
}
out=ROOT/'android-public868-originals-root-review.json'
out.write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':review['status'],'path':str(out),**pin(out.read_bytes()),'cases':868,'programs':11,'members':78}))
