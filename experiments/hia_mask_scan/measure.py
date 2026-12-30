"""Fresh matched vector measurements, using file-disjoint tuning and holdout sets."""
from ctypes import CDLL, c_void_p, c_uint64
import io
from contextlib import redirect_stdout
from pathlib import Path
import json
import os
import sys
import random
import subprocess
from statistics import median

HERE = Path(__file__).resolve().parent
WIDTHS = [1,2,4]
GROUPS = {'hia': ['v1','v2','v4'], 'cpp': ['cpp','cpp1','cpp2','cpp4'],
          'rust': ['rust','rust1','rust2','rust4','rust_auto1','rust_auto2','rust_auto4']}
ALL = [key for names in GROUPS.values() for key in names]
CONTEXT = ['files','stream','snippets']


def setup(src, base, tuned, vec):
    sys.path.insert(0, str(src))
    import verify
    from verify import check, digest
    required = {'avx512f','avx512bw','popcnt'}
    flags = [set(r.split()) for r in Path('/proc/cpuinfo').read_text().splitlines() if r.startswith('flags')]
    check(flags and all(required <= r for r in flags), 'feature')
    check((base/'batch.so').read_bytes() == (tuned/'batch.so').read_bytes(), 'driver')
    batch, funcs = verify.libraries(base)
    products = json.loads((HERE/'products.json').read_bytes())['samples']
    for row in products:
        obj = vec/f"v{row['words']}.o"
        check(digest(obj.read_bytes()) == row['sha256'], 'input')
    for name in ALL:
        if name in funcs:
            continue
        folder = vec if name.startswith('v') else tuned
        f = CDLL(str(folder/(name+'.so'))).both
        f.restype = c_uint64
        f.argtypes = [c_void_p, c_uint64]
        funcs[name] = (f, None)
    # Reuse the baseline case generator and per-document comparison unchanged.
    table = batch, {name:funcs[name] for name in ALL}
    report = io.StringIO()
    original = verify.libraries, verify.ALL, verify.NEW
    try:
        verify.libraries = lambda _: table
        verify.ALL = ALL
        verify.NEW = [k for k in ALL if k not in ('rust','cpp')]
        with redirect_stdout(report):
            verify.main(base)
    finally:
        verify.libraries, verify.ALL, verify.NEW = original
    tests = json.loads(report.getvalue())
    check(tests['tests'] == json.loads((src/'checked.json').read_bytes())['tests'], 'changed corpus')
    return table, dict(implementations=ALL, documents=tests['cases_per_impl'], status_cases=3*len(ALL))


def fresh(root):
    from verify import check, digest, Data
    tree = subprocess.check_output(['git','-C',root,'ls-tree','-rz','13127fddfeb53bae9c595f2df8f5b1cc92237fd9'])
    names = {}
    for line in tree.split(b'\0'):
        if not line:
            continue
        meta, path = line.split(b'\t',1)
        mode, kind, sha = meta.split()
        if mode in (b'100644', b'100755') and path.endswith((b'.py',b'.json',b'.md')):
            names.setdefault(sha, path.decode())
    parts = [[] for _ in range(6)]
    sizes = [0]*6
    for key,path in sorted(names.items()):
        slot = int(key,16) % 6
        if sizes[slot] >= (4 << 20 if slot<4 else 1<<20):
            continue
        data = (root/path).read_bytes()
        from hashlib import sha1
        check(sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest().encode()==key, path)
        if not 1 <= len(data) <= 1048576:
            continue
        parts[slot].append(data)
        sizes[slot] += len(data)
    out = []
    for idx,docs in enumerate(parts):
        check(len(docs)>0, 'no docs')
        sources = len(docs)
        if idx//2 == 1:
            docs = [b''.join(docs)]
        elif idx//2 == 2:
            raw = b''.join(docs)[:2**20]
            docs, i = [], 0
            while i < len(raw):
                length = (1,7,8,15,16,23,31,32,47,63,64,95,127)[len(docs)%13]
                docs.append(raw[i:i+length])
                i += length
        data = Data(docs)
        data.details.update(files=sources)
        out.append(data)
    return out


def sample(data, table, seed, repeats):
    rng = random.Random(seed)
    result = {name:[] for name in table[1]}
    for name in result:
        data.run(table,name)
    for _ in range(repeats):
        order = list(result)
        rng.shuffle(order)
        starts = list(range(len(order)))
        rng.shuffle(starts)
        for i in starts:
            for name in order[i:]+order[:i]:
                result[name].append(data.run(table,name))
    return dict(data=data.details, ns=result, median_ns={k:median(v) for k,v in result.items()})


def main(src, base, tuned, vec, root):
    table, correctness = setup(src,base,tuned,vec)
    from verify import check, digest
    check(len(os.sched_getaffinity(0))==1,'single CPU required')
    corpus = fresh(root)
    tune, picks, evaluation = {}, {}, {}
    for i,key in enumerate(CONTEXT):
        rec = sample(corpus[2*i],table,13085+i,1)
        picks[key] = {family:min(names,key=rec['median_ns'].get) for family,names in GROUPS.items()}
        tune[key] = rec
    for i,key in enumerate(CONTEXT):
        evaluation[key] = sample(corpus[2*i+1],table,473333+i,2)
    print(json.dumps(dict(checks=correctness, picks=picks, tune=tune, test=evaluation,
        target=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines()
                     if x.startswith('model name')), cpu=list(os.sched_getaffinity(0)),
        hashes={p.name:digest(p.read_bytes()) for folder in (base,tuned,vec)
        for p in sorted(folder.glob('*.so')) if p.stem in ALL+['batch']}),indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
