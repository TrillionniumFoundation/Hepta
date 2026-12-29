"""Compare machine products under two explicit process startups, preserving the input route."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare_startup import PLAN, DIFF, digest, require, call

DUAL = "986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f"
PROFILES = "19662964f7f68fb0759f032157b243f2306e82506f81aad32be3fc0aaf22630a"


def prefix(field):
    return b"" if field=="-" else base64.b64decode(field,validate=True)


def check(root, tool, plan, previous):
    require(digest(tool.read_bytes())==DUAL, "compiler")
    matrix = plan.read_bytes()
    require(digest(matrix)==PLAN,"plan")
    raw = previous.read_bytes()
    require(digest(raw)==PROFILES,"profiles")
    earlier = {path:(kind,n,sha) for path,kind,n,sha in json.loads(raw)}
    output = []
    denied = []
    for line in matrix.decode("ascii").splitlines():
        name, pin, syntax, code, route, index, left, right, expected = line.split()
        src = (root/name).read_bytes()
        require(digest(src)==pin,name)
        if code=="2" and index=="0":
            require(call(tool,src)==(2,b""),name+" raw refusal")
            denied.append(name)
        rc, image = call(tool,prefix(left)+src+prefix(right))
        require(rc==0 and bool(image),(name,index,rc,len(image)))
        tag = digest(image)
        if tag == expected:
            status = "same"
        else:
            compact = bytearray(image)
            for i,a,b in DIFF:
                require(i<len(compact) and compact[i]==b,(name,i))
                compact[i] = a
            require(digest(compact)==expected,(name,"unexplained change"))
            status = "startup"
        baseline = "routed"
        if route=="plain":
            baseline,n,sha = earlier.pop(name)
            if baseline!="refused":
                require((status,len(image),tag)==(baseline,n,sha),(name,baseline,status))
        output.append([name,int(index),baseline,status,len(image),tag])
        if len(output)%100==0:print(len(output),file=sys.stderr,flush=True)
    require(digest(tool.read_bytes())==DUAL and len(output)==640 and len(set(denied))==len(denied)==49 and not earlier,"coverage")
    return output


if __name__=="__main__":
    print(json.dumps(check(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),separators=(",",":")))
