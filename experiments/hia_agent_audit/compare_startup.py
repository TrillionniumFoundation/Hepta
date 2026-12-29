"""Compare the plain a2f28ea inputs in the ordinary and full HIA startup profiles."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ORDINARY = "6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b"
FULL = "98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905"
PLAN = "2e76404c989e94e0e2aa33d44cd8c531b899eea0008b7c775a642da2aa41ca75"
DIFF = [(244,48,0),(245,0,2),(303,16,128),(343,16,128),(368,16,128),(373,16,128),
        (381,32,0),(382,0,1),(387,16,0),(388,0,1),(415,16,128),(432,16,128)]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, name):
    if not ok:
        raise ValueError(name)


def call(path, data):
    result = subprocess.run([path], input=data, capture_output=True, env={"PATH":""}, timeout=240)
    require(not result.stderr, str(path))
    return result.returncode, result.stdout


def measure(root, ordinary, full, plan):
    require(digest(ordinary.read_bytes())==ORDINARY and digest(full.read_bytes())==FULL, "images")
    matrix = plan.read_bytes()
    require(digest(matrix)==PLAN, "plan")
    rows = []
    for line in matrix.decode("ascii").splitlines():
        path, source, syntax, code, route, seq, prefix, suffix, expected = line.split()
        if route != "plain":
            continue
        require((code,seq,prefix,suffix)==("0","0","-","-"), path)
        data = (root/path).read_bytes()
        require(digest(data)==source, path)
        rc, reference = call(ordinary, data)
        require(rc==0 and digest(reference)==expected, path)
        rc, output = call(full, data)
        if rc==2 and not output:
            mode = "refused"
        else:
            require(rc==0 and len(output)==len(reference), (path,rc,len(reference),len(output)))
            if output==reference:
                mode = "same"
            else:
                changed = [(i,x,y) for i,(x,y) in enumerate(zip(reference,output)) if x!=y]
                require(changed==DIFF, (path,len(changed),changed[:16]))
                mode = "startup"
        rows.append([path,mode,len(output),digest(output)])
        if len(rows)%50==0:
            print(len(rows),file=sys.stderr,flush=True)
    require(len(rows)==len({x[0] for x in rows})==582, "coverage")
    require(digest(ordinary.read_bytes())==ORDINARY and digest(full.read_bytes())==FULL, "images")
    return rows


if __name__=="__main__":
    print(json.dumps(measure(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),separators=(",",":")))
