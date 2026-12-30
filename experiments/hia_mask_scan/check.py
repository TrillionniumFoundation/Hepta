"""Compile the HIA specialist, bind the source and check every supported object."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess

HERE = Path(__file__).resolve().parent
PIN = '2b3798807f781773e14f3c25ee966539de1ae05ffe500ce8846af721220b5c1d'
SEED = '8930a1e604d9833e3b89a96c3ef670921cfa15920b49d406ae609351e6a5eaf1'
SOURCE = '5b1353189fc46771947129958c209e2eea3f4154fa26d3062279ebc12e336a58'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def request(base, n, byte):
    v2 = base.replace(b'723401728380766730', str(byte*0x0101010101010101).encode())
    v2 = v2.replace(b'newline:u8 = const 10', b'newline:u8 = const '+str(byte).encode())
    return b'HIAVEC01'+bytes((n,byte))+v2


def native(path, data, code=0):
    r = subprocess.run([path], input=data, capture_output=True, env={}, timeout=30)
    need(not r.stderr and r.returncode == code and bool(r.stdout) == (code == 0), (path,r.returncode))
    return r.stdout


def extract(obj):
    need(obj[:7] == b'\x7fELF\2\1\1' and struct.unpack_from('<HH', obj, 16) == (1,62), 'ELF')
    table, = struct.unpack_from('<Q', obj, 40)
    width, count, names = struct.unpack_from('<HHH', obj, 58)
    need(width == 64 and len(obj) == table+count*64, 'sections')
    rows = [struct.unpack_from('<IIQQQQIIQQ', obj, table+i*64) for i in range(count)]
    sections = {}
    for row in rows[1:]:
        n = row[0]+rows[names][4]
        key = obj[n:obj.index(b'\0', n)]
        need(key not in sections and row[4]+row[5] <= table, key)
        sections[key] = (row, obj[row[4]:row[4]+row[5]])
    need(sections[b'.text'][0][1:3] == (1,6) and sections[b'.note.GNU-stack'][0][2] == 0, 'flags')
    need(not any(row[1] in (4,9) for row in rows), 'relocations')
    text = sections[b'.text'][1]
    symbols = sections[b'.symtab'][1]
    names = sections[b'.strtab'][1]
    exports = []
    for i in range(0,len(symbols),24):
        offset, info, other, section, value, size = struct.unpack_from('<IBBHQQ', symbols, i)
        if info == 18:
            exports.append((names[offset:names.index(b'\0',offset)], other, section, value, size))
    need(exports == [(b'both', 0, 1, 0, len(text))], exports)
    return text


def run(a):
    os.umask(0o077)
    a.out.mkdir()
    base = runpy.run_path(str(a.scan/'propose.py'))['candidate'](1).encode('ascii')
    need(digest(base) == '00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4','template')
    need(digest(a.seed.read_bytes()) == SEED, 'seed')
    src = (HERE/'mask.hepta').read_bytes()
    need(digest(src) == SOURCE, 'source')
    image = native(a.seed, src)
    need(digest(image) == PIN, 'executable')
    emit = a.out/'mask'
    emit.write_bytes(image)
    emit.chmod(0o500)
    original = request(base, 1, 10)
    bad = [b'', original[:10], original[1:], original+b' ', original[:-1],
           original.replace(b'\x01\n', b'\x03\n',1), original[:9]+b'\0'+original[10:],
           original.replace(b'newline:u8 = const 10', b'newline:u8 = const 010'),
           original.replace(b'723401728380766730', b'19170145802090318346'),
           original.replace(b'723401728380766730', b'18446744073709551616'),
           original.replace(b'compare.ne',b'compare.eq'), original.replace(b'int.add.wrap',b'int.sub.wrap'),
           original.replace(b'const 65536',b'const 65535'),original.replace(b'ret(answer)',b'ret(total)')]
    need(len(set(bad)) == len(bad), 'negative corpus')
    for raw in bad:
        need(raw != original, 'identity')
        native(emit, raw, 2)
    rows = []
    sample = []
    for n in (1,2,4):
        for byte in range(256):
            data = request(base, n, byte)
            obj = native(emit, data)
            text = extract(obj)
            ref = a.out/'reference.o'
            subprocess.run(['as','--64','--defsym',f'WORDS={n}','--defsym',f'NEEDLE={byte}',
                            HERE/'oracle.S','-o',ref], check=True, timeout=10)
            need(extract(ref.read_bytes()) == text, (n,byte))
            rows.append([n,byte,digest(data),digest(obj),digest(text)])
            if byte == 10:
                (a.out/f'v{n}.o').write_bytes(obj)
                sample.append(dict(words=n,sha256=digest(obj),text_sha256=digest(text),
                                   text_bytes=len(text),elf_bytes=len(obj)))
        print('verified',n, file=__import__('sys').stderr, flush=True)
    ref.unlink()
    return dict(source=SOURCE, emitter=PIN, seed=SEED, commands=len(rows),
                byte_values=256, rejected=len(bad), samples=sample,
                ledger=digest(json.dumps(rows, separators=(',',':')).encode()))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for key in ('seed','scan','out'):
        p.add_argument('--'+key, type=Path, required=True)
    print(json.dumps(run(p.parse_args()), sort_keys=True, indent=2))
