"""Run only the six pinned, independently checked WSP images, each in its own child."""
from pathlib import Path
from hashlib import sha256
import json
import resource
import struct
import sys
import tempfile
import subprocess as sp

here=Path(__file__).resolve().parent
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
proof=(here/"proof.json").read_bytes()
assert sha256(proof).hexdigest()=="f59ecc5f2361e7a1b4f3047d48f35d34dce5537a03234d310f2b0e28556fe794"
items=json.loads(proof)["gates"]
pins={item["name"]:item["outputs"] for item in items}
allowed=("stack","placed")


def child():
    import ctypes
    name,mode=sys.argv[2:]
    assert mode in allowed and name in pins
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
    raw=Path("fixed.so").read_bytes()
    assert sha256(raw).hexdigest()==pins[name][mode]["elf"]
    lib=ctypes.CDLL(str(Path("fixed.so").resolve()))
    f=getattr(lib,name)
    n={"wsp_quality_gate":6,"wsp_clock_select":4,"wsp_local_fosd_select":5}[name]
    f.argtypes=[ctypes.c_uint64]*n
    f.restype=ctypes.c_uint64
    records=json.load(sys.stdin)
    values=[]
    for case in records:
        a=case["arguments"]
        assert len(a)==n and all(type(v) is int and 0<=v<2**64 for v in a)
        result=f(*a)
        assert [result]==case["expected"]["values"] and case["function"]==name
        values.append(result)
    assert Path("fixed.so").read_bytes()==raw
    print(json.dumps(values,separators=(",",":")))


def verify():
    sys.path.insert(0,str(here))
    import gates
    data=[]
    for path,rows in gates.cases():
        for mode in allowed:
            fn,plan,obj,linked,dis,meta=gates.assemble(path,mode)
            name=fn["name"]
            expected=pins[name][mode]
            assert gates.sha(linked)==expected["elf"] and gates.sha(obj)==expected["object"]
            assert gates.sha(plan)==expected["sidecar"] and meta["mapping"]["core_sha256"]==expected["core"]
            with tempfile.TemporaryDirectory() as d:
                (Path(d)/"fixed.so").write_bytes(linked)
                values=json.loads(sp.check_output([sys.executable,"-I","-S","-B",str(here/"native.py"),
                        "child",name,mode],cwd=d,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                        input=json.dumps(rows).encode(),timeout=10))
            assert values==[r["expected"]["values"][0] for r in rows]
            data.append(dict(name=name,mode=mode,calls=len(rows),image=expected["elf"],
                          output_le64=gates.sha(b"".join(struct.pack("<Q",v) for v in values))))
    assert sum(r["calls"] for r in data)==1768
    print(json.dumps(data,indent=2,sort_keys=True))

if sys.argv[1]=="child":
    child()
else:
    verify()
