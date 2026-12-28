"""Give the unchanged worker_config_json routines a bounded byte-count CLI entry."""
from pathlib import Path
from hashlib import sha256
import re
import sys

ORIGINAL="951d2661cf1b62e79ca88d945807a7ef6d397167b250ef8ed22f2aac178c2c44"
AUTHOR="71ff9e10ba2ef924a7923a5cf3e200407b951880540f7032e44f161c649c839e"
MODES=("decode","runtime","pins","descriptor","roots","controller","measure","native")
LIMIT=1048576


def check(flag,reason):
    if not flag:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def entry(mode):
    index=MODES.index(mode)+1
    head="""
def command(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 4096 or length(o) < 1024:
        return 4294967294
"""
    if index in (2,3,4,6,8):
        # Measure the actual UTF-8 payload before sizing the preflight
        # key tables. Both calls occur inside one HIA process.
        head+="""
    put(w,0,7)
    scan = inspect(s,o,w)
    if widen(scan) != 0:
        return 4294967295
    put(w,16,get(o,8))
    put(w,24,get(o,16))
"""
    if index==1:
        head+="    put(w,8,18446744073709551615)\n"
    head+=f"""
    put(w,0,{index})
    result = inspect(s,o,w)
    if widen(result) != 0:
        return 4294967295
"""
    if index==1:
        head+="""
    if get(w,24) != 1:
        return 4294967294
"""
    return head+"""
    if get(w,32) > length(o):
        return 4294967294
    return get(w,32)
"""


def programs(root):
    sys.path.insert(0,str(root))
    from tools import generate_hia_worker_config_json as owner
    src=(root/"examples/hia_bootstrap/worker_config_json.hepta").read_bytes()
    check(sha(src)==ORIGINAL and sha(Path(owner.__file__).read_bytes())==AUTHOR,"worker and author")
    code=owner.source_program()
    def render(source,module):
        return owner.render_assembly(owner.document(source,module)).encode()
    check(render(code,"worker_config_json")==src,"original assembly")
    results={}
    for mode in MODES:
        body=render(entry(mode)+code,"selfhost_exec")
        # Ignore exactly one extra entry. Undo the single consistent
        # function index shift, then compare every original assembly byte.
        saved=body[body.index(b"fn f1("):]
        restored=re.sub(rb"\bf([0-9]+)\b",lambda m:b"f"+str(int(m[1])-1).encode(),saved)
        check(restored==src[src.index(b"fn f0("):],"unchanged numbered functions "+mode)
        results[mode]=body
    check(len(set(results.values()))==len(MODES),"one entry per mode")
    return results


if __name__=="__main__":
    for name,data in programs(Path(sys.argv[1]).resolve()).items():
        print(name,len(data),sha(data))
