"""Fixed public-proof capture from an actually borrowed artifact directory FD.

The Q1 image-relative installation domain remains unchanged. Q2 owns a native
duplicate of the supplied directory, reads one compiled catalog basename,
checks the sealed image again, and preserves every original retirement fact.
The self-contained proof needs no source directory; R2 offset 72 is reserved.
"""
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_background_rank_proof_resource as retained

ROOT = Path(__file__).resolve().parents[1]
C = dict(retained.C)
C.update(Q=int.from_bytes(b'HIABPRQ2', 'little'),
         R=int.from_bytes(b'HIABPRR2', 'little'),
         TAG=int.from_bytes(b'HIABPRW2', 'little'),
         CATQ=int.from_bytes(b'HIABPCQ2', 'little'),
         CATR=int.from_bytes(b'HIABPCA2', 'little'),
         NODETAG=int.from_bytes(b'HIABPRN2', 'little'))


def source_program():
    source = retained.source_program()
    for key in ('Q', 'R', 'TAG', 'CATQ', 'CATR', 'NODETAG'):
        source, count = re.subn(r'\b' + str(retained.C[key]) + r'\b', str(C[key]), source)
        assert count, key
    source = retained.replace_function(source, 'begin', r'''
def begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=128 or word(s,0)!=Q or word(s,8)>4 or length(o)<OUT or length(w)!=WORK:
        return BAD
    op=word(s,8)
    if op==0 and word(s,16)>2147483647:
        return BAD
    i=16
    while i<128:
        allowed=0
        if op==0 and i==16:
            allowed=1
        if op==3 and i>=24 and i<=40:
            allowed=1
        if allowed==0 and word(s,i)!=0:
            return BAD
        i=i+8
    clear(o,128,384)
    put(o,OP,op)
    put(o,KNOWN,1)
    return system(o,1,39,0,0,0,0,0,0,0)
''')
    pattern = r'^def loading\([^\n]*\n.*?(?=^def |\Z)'
    loading = re.search(pattern, source, re.M | re.S).group(0)
    assert 'pn==0 or sn==0' in loading
    loading = loading.replace('pn==0 or sn==0', 'pn==0 or sn!=0')
    old = 'if byte(w,65536+128)==47 or byte(w,65536+128+pn)==47:'
    assert old in loading
    loading = loading.replace(old, 'if byte(w,65536+128)==47:')
    start = loading.index('        if get(w,304)>1:')
    end = loading.index('    if phase==21:', start)
    loading = loading[:start] + '''        return system(o,11,72,0,word(s,16),1030,3,0,0,0)
    if phase==11:
        if failed(r) or r<3 or r>2147483647:
            return fail(o,w,1,r)
        put(w,88,r)
        return system(o,12,5,4,r,3264,0,0,0,0)
    if phase==12:
        if failed(r) or (get(w,3264+24)&61440)!=16384:
            return fail(o,w,1,r)
        return capture(o,w)
''' + loading[end:]
    source = retained.replace_function(source, 'loading', loading)
    assert 'put(o,72,get(o,568))' in source
    source = source.replace('put(o,72,get(o,568))', 'put(o,72,0)')
    for key, value in sorted(C.items(), key=lambda row: -len(row[0])):
        source = re.sub(r'\b' + key + r'\b', str(value), source)
    return source


def main():
    name = 'background_rank_proof_depot'
    tree = document(source_program(), name)
    assert len(tree['functions']) <= 128
    assert all(len(f['blocks']) < 256 for f in tree['functions'])
    assert sum(len(f['blocks']) for f in tree['functions']) <= 1536
    assert sum(len(b['ops']) for f in tree['functions'] for b in f['blocks']) <= 8192
    path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
    path.write_text(render_assembly(tree))
    print(path.name, path.stat().st_size, len(tree['functions']),
          sum(len(f['blocks']) for f in tree['functions']),
          sum(len(b['ops']) for f in tree['functions'] for b in f['blocks']), flush=True)


if __name__ == '__main__':
    main()
