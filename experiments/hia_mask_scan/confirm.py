"""Fixed choices on a second, disjoint set of Git blobs. Per-call timings in nanoseconds."""
from pathlib import Path
import sys
import os
import json
import runpy
import subprocess
import random
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import setup, CONTEXT, GROUPS, ALL


def fresh_parts(root):
    from verify import Data, check
    from hashlib import sha1
    tree = subprocess.check_output(['git','-C',root,'ls-tree','-rz','13127fddfeb53bae9c595f2df8f5b1cc92237fd9'])
    names = {}
    for line in tree.split(b'\0'):
        if not line:
            continue
        meta, path = line.split(b'\t',1)
        mode, kind, sha = meta.split()
        if mode in (b'100644',b'100755') and path.endswith((b'.py',b'.md',b'.json')):
            names.setdefault(sha,path.decode())
    used = set()
    sizes = [0]*6
    parts = [[] for _ in range(3)]
    taken = [0]*3
    for sha,path in sorted(names.items()):
        i = int(sha,16) % 6
        group = i//2
        if taken[group] >= (4<<20 if group!=2 else 1<<20):
            continue
        raw = (root/path).read_bytes()
        check(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest().encode()==sha, path)
        if not 1 <= len(raw) <= 1048576:
            continue
        if sizes[i] < (4<<20 if i<4 else 1<<20):
            used.add(sha)
            sizes[i] += len(raw)
            continue
        check(sha not in used, 'overlap')
        parts[group].append(raw)
        taken[group] += len(raw)
    check(min(taken)>0, 'empty set')
    samples = []
    for group,docs in enumerate(parts):
        count = len(docs)
        if group == 1:
            docs = [b''.join(docs)]
        if group == 2:
            raw = b''.join(docs)[:2**20]
            docs, i = [], 0
            while i < len(raw):
                n = (1,7,8,15,16,23,31,32,47,63,64,95,127)[len(docs)%13]
                docs.append(raw[i:i+n])
                i += n
        data = Data(docs)
        data.details.update(files=count)
        samples.append(data)
    return samples


def main(src, base, tuned, vec, root, intrinsic):
    table, tests = setup(src,base,tuned,vec)
    from verify import check,digest
    raw = json.loads((HERE/'initial.json').read_bytes())
    for name, h in raw['hashes'].items():
        check(any((p/name).exists() and digest((p/name).read_bytes()) == h for p in (vec,tuned,base)), name)
    extra = runpy.run_path(str(intrinsic/'verify.py'))['extra']
    status = extra({k:table[1][k][0] for k in ALL})
    check(len(os.sched_getaffinity(0)) == 1, 'single CPU required')
    selected = raw['picks']
    for key in CONTEXT:
        for family,names in GROUPS.items():
            check(selected[key][family]==min(names,key=raw['tune'][key]['median_ns'].get), 'selection')
    # One lookup with the same dispatch operation on all three sides.
    policies = {f:{key:(selected[key][f],True,selected[key][f]) for key in CONTEXT} for f in GROUPS}
    result = {}
    rng = random.Random(1309411)
    for task, data in zip(CONTEXT, fresh_parts(root)):
        arms = {f:(policy,task) for f,policy in policies.items()}
        arms.update(gcc_scalar_source='cpp',rust_scalar_source='rust')
        times = {k:[] for k in arms}
        for item in arms.values():
            data.run(table,item)
        for _ in range(8):
            order = list(arms)
            rng.shuffle(order)
            starts = list(range(len(order)))
            rng.shuffle(starts)
            for i in starts:
                for name in order[i:]+order[:i]:
                    times[name].append(data.run(table,arms[name]))
        med = {k:median(v) for k,v in times.items()}
        ratio = {k:round(med['hia']/v,6) for k,v in med.items() if k!='hia'}
        wins = {k:sum(a<b for a,b in zip(times['hia'],v)) for k,v in times.items() if k!='hia'}
        result[task] = dict(ns=times, data=data.details, median_ns=med, hia_ratio=ratio, hia_wins=wins)
    print(json.dumps(dict(results=result, initial_sha256=digest((HERE/'initial.json').read_bytes()),
                          alignments=status, correctness=tests, selected=selected,
                          cpu=list(os.sched_getaffinity(0))), indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
