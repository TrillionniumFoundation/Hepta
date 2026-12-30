"""Linux x86-64 ABI comparison for one fixed 61-object ledger only."""
from argparse import ArgumentParser
from collections import Counter
import ctypes as ct
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCES = {
    "hia_program_runtime": "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0",
    "hia_agent_buffers": "e71239529e0900c2efed0cbeecfacb308690de2b46bdcef4f7b122d3bf5695b3",
    "hia_program_composite": "937e76e8c77622120cb0851a1535198e04e28eb91dbb9d53a0650dc073d50a8c",
    "hia_agent_assembly": "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
    "hia_program": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
}
LEFT,RIGHT = bytes(range(64)),bytes(range(192,256))
U64 = (1 << 64)-1


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()


def linked(work,index,r,binary):
    src = work/"image.o"
    dst = work/f"program-{index}.so"
    src.write_bytes(binary)
    require(digest(src.read_bytes()) == r["sha256"], "staged object")
    cmd = ["/usr/bin/ld","-shared","-z","noexecstack","-z","now","-z","relro",
           "--no-undefined","--fatal-warnings","--build-id=none","-o",dst.name,src.name]
    if r["imports"]:
        cmd.append("-lc")
    sub = subprocess.run(cmd,cwd=work,capture_output=True,timeout=20,
                         env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(work)})
    require(not sub.returncode and not sub.stdout and not sub.stderr,(r["path"],sub.stderr[:200]))
    dst.chmod(0o500)
    image = dst.read_bytes()
    require(image[:7] == b"\x7fELF\x02\x01\x01" and image[16:20] == b"\x03\0\x3e\0",
            "linked image")
    return dst,digest(image)


def invoke(lib,img_hash,name,args,data,after,ref):
    """One isolated child per call. MAP_SHARED retains observations across a trap."""
    region = None
    words = tuple(int(a)&U64 for a in args)
    if data is not None:
        region = mmap.mmap(-1,128+len(data),flags=mmap.MAP_SHARED,
                           prot=mmap.PROT_READ | mmap.PROT_WRITE)
        region[:] = LEFT+data+RIGHT
        address = ct.addressof(ct.c_char.from_buffer(region))+len(LEFT)
        words = (address,len(data),*words)
    rd,wr = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(rd)
            resource.setrlimit(resource.RLIMIT_CORE,(0,0))
            resource.setrlimit(resource.RLIMIT_CPU,(2,2))
            resource.setrlimit(resource.RLIMIT_AS,(384 << 20,384 << 20))
            resource.setrlimit(resource.RLIMIT_STACK,(8 << 20,8 << 20))
            signal.alarm(5)
            require(digest(lib.read_bytes()) == img_hash,"linked bytes changed")
            loaded = ct.CDLL(str(lib),mode=os.RTLD_LOCAL|os.RTLD_NOW)
            fn = loaded[name]
            fn.argtypes = [ct.c_uint64]*len(words)
            fn.restype = ct.c_uint64
            os.write(wr,b"C")
            value = fn(*words)
            os.write(wr,value.to_bytes(8,"little"))
            os._exit(0)
        except BaseException:
            os._exit(121)
    os.close(wr)
    _, status = os.waitpid(pid,0)
    code = os.waitstatus_to_exitcode(status)
    payload = os.read(rd,16)
    os.close(rd)
    if region is not None:
        require(region[:64] == LEFT and region[-64:] == RIGHT,("canary",name,args))
        require(region[64:-64] == after,("payload",name,args))
        region.close()
    if "trap" in ref:
        require(code == -signal.SIGILL and payload == b"C",("expected trap",ref,code,payload))
        return "SIGILL"
    require(code == 0 and len(payload)==9 and payload[:1]==b"C",("expected return",code,payload))
    value = int.from_bytes(payload[1:],"little")
    require(value == (int(ref["result"])&U64),("value mismatch",value,ref))
    return value


def replay(index,row,source,lib,inputs):
    meta,work = inputs.plan(row,source)
    exports = []
    for name,kinds,result,cases in work:
        observations = sha256()
        counts = Counter()
        examples = {}
        for number,(args,data,after,ref) in enumerate(cases):
            try:
                actual = invoke(*lib,name,args,data,after,ref)
            except Exception as exc:
                raise ValueError((index,row["path"],name,number,args)) from exc
            tag = ref.get("trap","returned")
            counts[tag] += 1
            event = dict(arguments=args,reference=ref,native=actual)
            if data is not None:
                event.update(length=len(data),before=digest(data),after=digest(after))
            observations.update(encode(event)+b"\n")
            examples.setdefault(tag,event)
            if data != after:
                examples.setdefault("changed",event)
            if name == "legacy_checksum_chunk" and args[0] in (8,9):
                examples.setdefault("length_"+str(args[0]),event)
        exports.append(dict(name=name,params=kinds,result=result,calls=len(cases),
                            outcomes=counts,observations_sha256=observations.hexdigest(),
                            witnesses=examples))
    return dict(path=row["path"],object_sha256=row["sha256"],linked_sha256=lib[1],
                source_sha256=row["source_sha256"],target_core=row["core_sha256"],
                profile=row["profile"],exports=exports,**meta)


def main(root,receipt,objects):
    require(platform.system()=="Linux" and platform.machine()=="x86_64" and
            sys.byteorder=="little" and ct.sizeof(ct.c_void_p)==8,"Linux x86-64 required")
    require(not any(k.startswith("HEPTA_") or k.startswith("LD_") for k in os.environ),
            "use a clean environment without HEPTA_* or LD_* overrides")
    for stem,expected in SOURCES.items():
        require(digest((root/"hepta"/(stem+".py")).read_bytes()) == expected,stem)
    sys.path[:0] = [str(HERE),str(root)]
    import inputs
    # Validate the complete closed inventory before any linking or target calls.
    corpus = inputs.manifest(root,receipt,objects)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        libs = [linked(work,i,r,binary) for i,(r,_,binary) in enumerate(corpus)]
        programs = [replay(i,r,source,libs[i],inputs) for i,(r,source,_) in enumerate(corpus)]
        require(all(digest(file.read_bytes())==pin for file,pin in libs),"linked postcheck")
    require(inputs.manifest(root,receipt,objects)==corpus,"inputs changed")
    exports = [entry for p in programs for entry in p["exports"]]
    outcomes = sum((Counter(e["outcomes"]) for e in exports),Counter())
    borrowed = [e for e in exports if e["name"] in ("read_byte","update_byte")]
    require(len(exports) == 93 and len(borrowed)==2 and all(e["calls"]>0 for e in exports),
            "coverage")
    require(outcomes==Counter(returned=798,bounds=49,user=7,overflow=1), "VM outcomes")
    require({e["name"]:e["calls"] for e in borrowed} == {"read_byte":35,"update_byte":70},
            "borrow coverage")
    require([e["name"] for e in exports if "returned" not in e["outcomes"]] == ["chain_empty_head"],
            "missing normal invocation")
    return dict(schema="hepta.hia.additional-calls.v1",receipt_sha256=inputs.PIN,
                distinct_objects=len({p["object_sha256"] for p in programs}),
                distinct_names=len({e["name"] for e in exports}),
                linker=subprocess.check_output(["/usr/bin/ld","--version"],text=True).splitlines()[0],
                programs=programs,objects=len(programs),exports=len(exports),calls=sum(outcomes.values()),
                outcomes=outcomes,borrowed_calls=sum(e["calls"] for e in borrowed),
                upgraded_cores=sum(p["upgraded"] for p in programs),
                repeated_vm_cases=sum(e["calls"] for p in programs if p["upgraded"] for e in p["exports"]),
                returns_observed=sum("returned" in e["outcomes"] for e in exports),
                native_trap_cause_identified=False,production_qualified=False,formal_proof=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("receipt",type=Path)
    parser.add_argument("objects",type=Path)
    args = parser.parse_args()
    result = main(args.root.resolve(),args.receipt.resolve(),args.objects.resolve())
    print(json.dumps(result,sort_keys=True,indent=2))
