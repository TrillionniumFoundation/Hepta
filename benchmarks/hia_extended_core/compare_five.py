"""Finite reference interpreter comparison for six explicitly selected ELF objects."""
from collections import Counter
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(raw):
    return sha256(raw).hexdigest()


def vectors(name):
    if name=="task_case":
        return [[k] for k in range(256)]
    if name=="chain_task":
        return [[k,m] for k in (0,1,2,3,4,8,13,31) for m in (0,1,2,3,255)]
    if name=="chain_stored_loan":
        return [[k] for k in range(32)]
    if name=="replace":
        return [[k] for k in (0,1,2,7,15,16,255,4096)]
    if name=="choose":
        return [[b,k] for b in (False,True) for k in (0,1,3,7,31,64,257)]
    if name in ("stored","c_bool_to_int"):
        return [[b] for b in (False,True)]
    if name=="c_view_index_unsigned":
        return [[a,b,c] for a in (0,1,2) for b in (0,1,4,2**64-1) for c in (0,1,5)]
    if name=="c_view_index_signed":
        return [[a,b,c] for a in (0,2,5) for b in (-2**63,-2,-1,0,1,4) for c in (2,5)]
    if name=="c_checksum_byte":
        return [[a,b,c] for a in (0,1,2**32-1) for b in (0,1,127,255) for c in (0,1,0xedb88320)]
    if name=="legacy_checksum_chunk":
        rng = random.Random(20261225)
        return [[n,rng.getrandbits(64),rng.getrandbits(32),rng.getrandbits(32)]
                for n in (*range(10),2**64-1) for _ in range(4)]
    raise ValueError(name)


def oracle(program, name, args):
    from hepta.hia_program_runtime import _Machine, HIAProgramTrap
    from hepta.hia_opcodes import scalar_value_valid
    machine = _Machine(program, 1000000, 1<<20, None, 64)
    function = machine.functions[name]
    require(all(scalar_value_valid(x,p["type"]) for x,p in zip(args,function["params"],strict=True)),
            "oracle domain")
    try:
        values = machine.invoke(function,args)
        result = ("returned", int(values[0]))
    except HIAProgramTrap as error:
        result = ("trapped",str(error).split(":")[0])
    state = machine.resources()
    if result[0]=="returned":
        require(state["live_owners"]==0 and state["live_local_loans"]==0,"resource ledger")
    return (result,machine.steps,state)


def trap(fn, args):
    pid = os.fork()
    if pid==0:
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        signal.signal(signal.SIGILL,signal.SIG_DFL)
        fn(*args)
        os._exit(44)
    _,status = os.waitpid(pid,0)
    require(os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL,"expected UD2")


def run(root, directory, out):
    sys.path.insert(0,str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core_elf import _ELF
    from tools.hia_agent_block_projection import verify_projection
    ctypes = {"u8":c.c_uint8,"u32":c.c_uint32,"u64":c.c_uint64,"i64":c.c_int64,
              "i32":c.c_int32,"usize":c.c_size_t,"bool":c.c_bool}
    rows = []
    files = ["examples/hia_program/"+n+".hepta" for n in
             ("generic_owned_enum","stored_loan_record","partial_record","cooperative_task")]
    files += ["examples/hia_recursive_chain/composite_v2.hepta","tests/fixtures/hia_payload_bound/legacy_core.core.hepta"]
    for name in files:
        path = root/name
        source = verify_program(path.read_bytes())
        legacy = name.startswith("tests/")
        checked = verify_program((directory/"projected.core").read_bytes()) if legacy else source
        info = verify_projection(source,checked) if legacy else None
        obj = directory/(("projected" if legacy else path.stem)+".o")
        data = obj.read_bytes()
        elf = _ELF(data,1)
        raw = elf.section(".text")["data"]
        symbols = elf.symbols(".symtab")
        require({s["name"] for s in symbols if s["info"]==18 and s["shndx"]}==checked.scalar_entrypoints,
                "public symbols")
        with TemporaryDirectory() as d:
            shared = Path(d)/"checked.so"
            subprocess.run(["cc","-shared","-Wl,--no-undefined,-z,noexecstack,-z,relro,-z,now,-Bsymbolic",
                            obj,"-o",shared],check=True,timeout=20)
            image = shared.read_bytes()
            library = c.CDLL(str(shared),mode=os.RTLD_LOCAL|os.RTLD_NOW)
            functions = {f["name"]:f for f in checked.as_dict()["functions"]}
            counts = {}
            trace = []
            for key in sorted(checked.scalar_entrypoints):
                totals = Counter()
                f = getattr(library,key)
                f.argtypes = [ctypes[p["type"]] for p in functions[key]["params"]]
                f.restype = ctypes[functions[key]["returns"][0]]
                for args in vectors(key):
                    vm,steps,state = oracle(source,key,args)
                    if legacy:
                        require((vm,steps,state)==oracle(checked,key,args),"projected trace delta")
                    if vm[0]=="returned":
                        require(int(f(*args))==vm[1],"native value "+key+str(args))
                    else:
                        trap(f,args)
                    totals[vm[0]]+=1
                    trace.append([key,args,vm,steps,state])
                counts[key] = dict(totals)
                print(key,counts[key],flush=True)
            require(shared.read_bytes()==image and obj.read_bytes()==data,"image drift")
        rows.append({"path":name,"source":digest(path.read_bytes()),"core":source.sha256,"input":checked.sha256,
                     "object":digest(data),"text":digest(raw),"counts":counts,"projection":info,
                     "vector_trace_sha256":digest(json.dumps(trace,sort_keys=True).encode())})
    result = {"rows":rows,"driver":digest(Path(__file__).read_bytes()),"whole_machine_proof":False,
              "normal":sum(t.get("returned",0) for r in rows for t in r["counts"].values()),
              "trap":sum(t.get("trapped",0) for r in rows for t in r["counts"].values())}
    print(result["normal"],result["trap"])
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
