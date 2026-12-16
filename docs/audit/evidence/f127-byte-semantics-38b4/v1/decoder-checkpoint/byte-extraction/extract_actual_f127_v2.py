"""Read fixed existing ELF data and disassemble the leaf; never execute it."""
from pathlib import Path
import hashlib
import json
import os
import struct
import subprocess

ROOT = Path('/tmp/hia-f127-byte-semantics-001')
ORIGINAL = Path('/tmp/hia-private-header-core128-001/native-audit-v1/attempt001')
NAME = '.hia_budget_core_slots_v1.m0015compiler_core_helpersf0004f127p020701r01e0e'
PINS = {
    '03-object0/output.bin': 'c03bf66abc81dbeaa45799dab67819be80570b82',
    '04-object1/output.bin': '610aeeba371780617eab00a1c581cdc9c4253071',
    '06-inspect/linked-image.elf': '1b3af582ff3ebbfb83db968aae596f0cf7d540e1',
}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def physical(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def object_tables(raw):
    h = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    assert h[0][:7] == b'\x7fELF\x02\x01\x01' and h[1:4] == (1, 62, 1)
    assert h[11] == 64 and 0 < h[12] <= 32
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, h[6] + n * 64) for n in range(h[12])]
    symbols = {}
    for n, s in enumerate(sections):
        if s[1] != 2:
            continue
        assert s[9] == 24
        strings = sections[s[6]]
        names = raw[strings[4]:strings[4] + strings[5]]
        values = []
        for offset in range(s[4], s[4] + s[5], 24):
            a = struct.unpack_from('<IBBHQQ', raw, offset)
            end = names.index(0, a[0])
            values.append({'name': names[a[0]:end].decode('ascii'), 'info': a[1],
                           'other': a[2], 'section': a[3], 'value': a[4], 'size': a[5]})
        symbols[n] = values
    relocations = []
    for s in sections:
        if s[1] != 4:
            continue
        assert s[9] == 24 and s[6] in symbols
        for offset in range(s[4], s[4] + s[5], 24):
            where, info, addend = struct.unpack_from('<QQq', raw, offset)
            relocations.append({'offset': where, 'section': s[7], 'type': info & 0xffffffff,
                                'symbol': symbols[s[6]][info >> 32]['name'], 'addend': addend})
    return sections, symbols, relocations

def main():
    out = ROOT / 'original-data-v2'
    out.mkdir(exist_ok=False)
    before, raw = {}, {}
    for name, expected in PINS.items():
        path = ORIGINAL / name
        stamp = physical(path)
        value = path.read_bytes()
        assert physical(path) == stamp and pin(value)['git_blob'] == expected
        before[name] = {'path': str(path), **pin(value), 'physical': stamp}
        raw[name] = value
    sections, symbols, own_relocations = object_tables(raw['04-object1/output.bin'])
    selected = [s for values in symbols.values() for s in values if s['name'] == NAME]
    assert len(selected) == 1
    selected = selected[0]
    assert selected['size'] == 227 and selected['value'] == 261144 and selected['section'] == 1
    section = sections[selected['section']]
    start = section[4] + selected['value']
    leaf = raw['04-object1/output.bin'][start:start + selected['size']]
    linked_offset = 457712 + selected['value']
    assert linked_offset == 718856
    assert raw['06-inspect/linked-image.elf'][linked_offset:linked_offset + len(leaf)] == leaf
    assert pin(leaf)['git_blob'] == 'a1c23c521c0db4dfc2c2275d04a728d528c7c845'
    assert not [r for r in own_relocations if r['section'] == selected['section']
                and selected['value'] <= r['offset'] < selected['value'] + selected['size']]
    _, _, caller_relocations = object_tables(raw['03-object0/output.bin'])
    incoming = [r for r in caller_relocations if r['symbol'] == NAME]
    (out / 'f127.bin').write_bytes(leaf)
    (out / 'f127.hex').write_text(leaf.hex() + '\n')
    command = ['/usr/bin/objdump', '-D', '-w', '-b', 'binary', '-m', 'i386:x86-64',
               '--adjust-vma=0', str(out / 'f127.bin')]
    observed = subprocess.run(command, capture_output=True, timeout=5, check=False,
                              env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
    (out / 'objdump.stdout').write_bytes(observed.stdout)
    (out / 'objdump.stderr').write_bytes(observed.stderr)
    assert observed.returncode == 0
    after = {name: {'path': str(ORIGINAL / name), **pin((ORIGINAL / name).read_bytes()),
                    'physical': physical(ORIGINAL / name)} for name in PINS}
    assert after == before
    result = {'schema': 'hepta.audit.f127-fixed-object-byte-relation.v1', 'status': 'PASS',
              'sources_before': before, 'sources_after': after, 'symbol': selected,
              'section_file_offset': section[4], 'object_function_file_offset': start,
              'linked_text_base': 457712, 'linked_function_file_offset': linked_offset,
              'code': pin(leaf), 'code_hex': leaf.hex(), 'own_relocations': [],
              'incoming_external_relocations': incoming,
              'disassembler': {'command': command, 'returncode': observed.returncode,
                               'stdout': pin(observed.stdout), 'stderr': pin(observed.stderr)},
              'project_imported': False, 'target_executed': False,
              'machine_semantics_proved_by_this_reader': False}
    (out / 'READBACK.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'symbol': selected, 'code': result['code'],
                      'incoming_external_relocations': len(incoming), 'target_executed': False}))

if __name__ == '__main__':
    main()
