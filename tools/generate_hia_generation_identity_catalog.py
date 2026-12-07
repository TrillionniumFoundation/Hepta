"""Author the seven fixed generation identities from an actual sidecar file.

The generic component catalog requires a source directory and stays unchanged.
This identity-only domain preserves the existing empty directory convention,
all seven roles and their order. Only sidecar id 5's size and digest can change.
Source generation does not establish native construction or qualification.
"""
from copy import deepcopy
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_multiversion_image_packer import emitters

CATALOG = 'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json'
SOURCE = 'examples/hia_bootstrap/generation_component_identity_catalog.hepta'
CATALOG_BEFORE = 'tests/fixtures/hia_generation_identity_catalog_before_v1.json'
SOURCE_BEFORE = 'tests/fixtures/hia_generation_identity_catalog_before_v1.hepta.txt'
CATALOG_PIN = {'bytes': 3370, 'sha256': '1b3e771b90eb4489dd968eb2fd06b6b105ca7afbbd5c98dc21b57d25c796a78a'}
SOURCE_PIN = {'bytes': 57096, 'sha256': 'fd4fdef4a088fbf0bf94bd8fc32b07bbbd7871cde9d74869814355a7ff17b727'}
GENERIC_PATH = 'tools/generate_hia_native_fixed_component_catalog.py'
GENERIC_PIN = {'bytes': 2885, 'sha256': 'ce88a302ac807a62791370a85aae1e50b68b488c1a1a047627df81cf8868a3a3'}
Q = int.from_bytes(b'HIANCAQ1', 'little')
R = int.from_bytes(b'HIANLCA1', 'little')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def need(ok, reason):
    if not ok:
        raise ValueError('generation identity catalog: ' + reason)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def parse(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, 'duplicate JSON key')
            value[key] = item
        return value
    def constant(value):
        raise ValueError('non-finite JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def capture(path, expected=None, maximum=64 << 20):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size <= maximum,
             'ordinary complete input file')
        raw = b''.join(os.pread(fd, min(1 << 20, before.st_size - offset), offset)
                       for offset in range(0, before.st_size, 1 << 20))
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                  'st_size', 'st_mtime_ns', 'st_ctime_ns')
        stamp = lambda item: tuple(getattr(item, key) for key in fields)
        need(len(raw) == before.st_size and stamp(before) == stamp(os.fstat(fd)) == stamp(path.lstat()),
             'input changed during complete capture')
        need(expected is None or pin(raw) == expected, 'retained complete input pin differs')
        return raw, stamp(before)
    finally:
        os.close(fd)


def validate(value, baseline):
    need(type(value) is dict and set(value) == {'schema', 'components'}, 'complete catalog shape')
    rows = value['components']
    need(type(rows) is list and len(rows) == 7 and all(type(row) is dict for row in rows),
         'all seven ordered component records')
    row = rows[4]
    need(type(row.get('bytes')) is int and 64 <= row['bytes'] <= 67108864,
         'exact integer sidecar extent')
    need(type(row.get('sha256')) is str and re.fullmatch(r'[0-9a-f]{64}', row['sha256']) is not None,
         'complete lowercase sidecar digest')
    restored = deepcopy(value)
    restored['components'][4]['bytes'] = baseline['components'][4]['bytes']
    restored['components'][4]['sha256'] = baseline['components'][4]['sha256']
    need(canonical(restored) == canonical(baseline), 'only id 5 size and digest may change')
    return rows


def _identity_record(row):
    # validate() has already compared every field to the fixed seven-role domain.
    need(row['source_directory'] == '', 'identity domain source directory must remain empty')
    path = row['artifact'].encode('ascii')
    exports = row['exports']
    body = path + b''.join(struct.pack('<Q', len(name)) + name.encode('ascii') for name in exports)
    return (struct.pack('<8Q', R, row['id'], row['bytes'], len(path), 0, len(exports), len(body), 0)
            + bytes.fromhex(row['sha256']) + bytes(32) + body)


def _source_program(rows):
    assert rows and len({r['id']for r in rows})==len(rows)
    head=f'''def catalog(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=128 or word(s,0)!={Q} or length(w)<64:
        return 4294967293
    i=16
    while i<128:
        if word(s,i)!=0:
            return 4294967293
        i=i+8
'''
    functions=[]
    for index,row in enumerate(rows):
        raw=_identity_record(row);calls,body=emitters('record_'+str(index),raw);functions.append(body)
        head+=f'''    if word(s,8)=={row['id']}:
        if length(o)<{len(raw)}:
            return 4294967294
'''
        for fn in calls:head+='        '+fn+'(o,0)\n'
        head+=f'        return {len(raw)}\n'
    head+='    return 4294967293\n'
    return head+'\n'+'\n'.join(functions)+r'''
def word(s:readbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(s,at+i)<<(i*8))
        i=i+1
    return value

def write(w:mutbuf,at:u64,value:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(w,at+i,(value>>(i*8))&255)
        i=i+1
    return 0
'''


def render(value, baseline):
    rows = validate(value, baseline)
    return render_assembly(document(_source_program(rows), 'generation_component_identity_catalog')).encode()


def retained_inputs(root=ROOT):
    result = {}
    for relative, expected in ((CATALOG_BEFORE, CATALOG_PIN), (SOURCE_BEFORE, SOURCE_PIN),
                               (GENERIC_PATH, GENERIC_PIN)):
        need(type(expected) is dict, 'retained author pin is not frozen')
        result[relative] = capture(root / relative, expected)
    baseline = parse(result[CATALOG_BEFORE][0])
    need(canonical(baseline) == result[CATALOG_BEFORE][0], 'retained canonical catalog bytes')
    need(render(baseline, baseline) == result[SOURCE_BEFORE][0], 'complete retained source reproduction')
    return baseline, result


def rebound(baseline, sidecar):
    need(type(sidecar) is dict and set(sidecar) == {'bytes', 'sha256'}, 'exact sidecar pin')
    value = deepcopy(baseline)
    value['components'][4].update(sidecar)
    validate(value, baseline)
    return value, canonical(value), render(value, baseline)


def publish(path, raw):
    temporary = path.with_name(path.name + '.identity-author.tmp')
    with temporary.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.chmod(0o644)
    os.replace(temporary, path)
    need(capture(path)[0] == raw, 'published source readback differs')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--sidecar', type=Path)
    parser.add_argument('--sidecar-sha256')
    args = parser.parse_args(argv)
    root = args.root.resolve(strict=True)
    need((args.sidecar is None) == (args.sidecar_sha256 is None), 'sidecar path and expected hash pair')
    need(not args.write or args.sidecar is not None, 'write requires the actual new sidecar file')
    baseline, retained = retained_inputs(root)
    current_raw, current_stamp = capture(root / CATALOG)
    source_raw, source_stamp = capture(root / SOURCE)
    current = parse(current_raw)
    need(current_raw == canonical(current), 'current catalog canonical bytes')
    need(source_raw == render(current, baseline), 'current catalog and authored source differ')
    target = current
    actual_sidecar = None
    sidecar_capture = None
    if args.sidecar is not None:
        sidecar_raw, sidecar_stamp = capture(args.sidecar)
        actual_sidecar = pin(sidecar_raw)
        need(actual_sidecar['sha256'] == args.sidecar_sha256, 'actual sidecar expected digest differs')
        target, target_raw, target_source = rebound(baseline, actual_sidecar)
        sidecar_capture = (sidecar_raw, sidecar_stamp)
        if not args.write:
            need(target_raw == current_raw and target_source == source_raw, 'current source differs from actual sidecar')
    else:
        target_raw, target_source = current_raw, source_raw
    for relative, original in retained.items():
        need(capture(root / relative) == original, 'retained author input changed')
    need(capture(root / CATALOG) == (current_raw, current_stamp)
         and capture(root / SOURCE) == (source_raw, source_stamp), 'current source changed during generation')
    if sidecar_capture is not None:
        need(capture(args.sidecar) == sidecar_capture, 'actual sidecar changed during generation')
    if args.write:
        publish(root / CATALOG, target_raw)
        publish(root / SOURCE, target_source)
    need(capture(root / CATALOG)[0] == target_raw and capture(root / SOURCE)[0] == target_source,
         'complete catalog/source terminal readback')
    for relative, original in retained.items():
        need(capture(root / relative) == original, 'retained author input changed before termination')
    if sidecar_capture is not None:
        need(capture(args.sidecar) == sidecar_capture, 'actual sidecar changed before termination')
    print(json.dumps({'scope': 'SOURCE_AUTHORING_ONLY', 'qualification_claimed': False,
        'whole_release_qualified': False, 'native_construction_performed': False,
        'actual_sidecar_read': actual_sidecar is not None, 'sidecar': actual_sidecar,
        'catalog': pin(target_raw), 'source': pin(target_source),
        'only_component_id_5_size_and_digest_rebound': True, 'retained_source_fully_reproduced': True,
        'original_generic_author_unchanged': True, 'written': args.write}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
