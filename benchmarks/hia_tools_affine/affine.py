"""Derive native machine choices from one pure byte workload, then prove the bytes supplied.

Only the fixed sources and explicit assignments below participate. All generated
HIA objects are checked before loading. No remote execution service is created.
"""
import _ctypes
from contextlib import ExitStack, contextmanager
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import (
    validate_safe_core_artifact, LEAF_IMMEDIATE_POLICY, LEAF_AFFINE_POLICY, SafeCoreRejected,
)
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
from hepta.hia_scalar_leaf import emit_scalar_leaf, PLAN_SCHEMA_V2, PROFILE_V2

TOOL = "1d647455427fadff4fa0a55347833c7e6d977fc49253da5c27d8cfd494359e79"
BASE = """hia-asm.v1 hepta.hia.program.v8 cold_affine_baseline
exports(affine)
fn affine(x:u8) -> (u8) effects() entry(entry)
block entry(x:u8)
  one:u8 = const() {"value":1}
  twice:u8 = int.add.wrap(x,x)
  triple:u8 = int.add.wrap(twice,x)
  answer:u8 = int.add.wrap(triple,one)
  ret(answer)
end
"""
ONE = '  one:u8 = const() {"value":1}\n'
MUL = BASE.replace("baseline", "multiply").replace(
    "  twice:u8 = int.add.wrap(x,x)",'  three:u8 = const() {"value":3}').replace(
    "int.add.wrap(twice,x)", "int.mul.wrap(x,three)")
NEGATIVE = BASE.replace('":1}', '":2}')


def late_constant(source):
    return source.replace(ONE, "").replace("  answer:", ONE+"  answer:")


REG = ["rdx", "r8", "r9", "rdx", "r8"]
CASES = {
    "standard": (BASE, None),
    "lea": (BASE, dict(factor=3,bias=1)),
    "multiply": (MUL, None),
    "add_register": (late_constant(BASE), (REG, ["register", "register", "materialize64", "register"])),
    "add_imm8": (late_constant(BASE), (REG, ["register", "register", "embedded_only", "rhs_simm8"])),
    "mul_imm8": (late_constant(MUL), (REG, ["materialize64", "register", "embedded_only", "rhs_simm8"])),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def run(*cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, timeout=60, capture_output=True)
    require(p.returncode == 0, (str(cmd[0]),p.stderr[:600]))
    return p.stdout


def native(exe):
    require(digest(exe.read_bytes()) == TOOL, "tool")
    requests = []
    def add(method, args, idx=None):
        d = dict(jsonrpc="2.0",method=method,params=args)
        if idx is not None:
            d["id"]=idx
        requests.append(json.dumps(d, separators=(",",":"), sort_keys=True).encode()+b"\n")

    def tool(name, args, idx):
        add("tools/call",dict(name=name,arguments=args),idx)

    add("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                          clientInfo=dict(name="affine",version="1")),0)
    add("notifications/initialized",{})
    add("tools/list",{},1)
    for key,(src,plan) in CASES.items():
        tool("hia_compare_u8",dict(baseline=BASE,candidate=src),"cmp_"+key)
        if key=="lea":
            tool("hia_affine_u8",dict(source=src,**plan),key)
        elif plan:
            tool("hia_plan_u8",dict(source=src,registers=plan[0],forms=plan[1]),key)
        else:
            tool("hia_assemble",dict(source=src,target="elf"),key)
    tool("hia_compare_u8",dict(baseline=BASE,candidate=NEGATIVE),"negative")
    packet=b"".join(requests)
    with TemporaryDirectory() as tmp:
        p=subprocess.run([exe,"mcp"],input=packet,capture_output=True,timeout=60,cwd=tmp,
                         env={"LANG":"C","PATH":""})
    require(p.returncode==0 and not p.stderr and digest(exe.read_bytes())==TOOL,"native")
    out={}
    for line in p.stdout.splitlines():
        item=json.loads(line)
        require(item["id"] not in out and item["jsonrpc"]=="2.0","response id")
        out[item["id"]]=item["result"]
    require(len(out)==len(requests)-1 and out[0]["protocolVersion"]=="2025-11-25","handshake")
    discovery=[t["name"] for t in out[1]["tools"]]
    require(discovery==["hia_guide","hia_check_assembly","hia_assemble","hia_compare_u8","hia_plan_u8","hia_affine_u8"],
            "discovery")

    def content(k):
        require(out[k]["isError"] is False, k)
        return out[k]["content"][0]["text"]

    bad=json.loads(content("negative"))
    require(bad["status"]=="refuted" and bad["checked"]==1 and
            bad["counterexample"]=={"input":0,"baseline":1,"candidate":2},"counterexample")
    objects={}
    for key in CASES:
        cmp=json.loads(content("cmp_"+key))
        require(cmp["status"]=="equivalent" and cmp["checked"]==256 and not cmp["machine_proof"],key)
        objects[key]=bytes.fromhex(content(key))
    return objects,dict(request=digest(packet),reply=digest(p.stdout),discovery=discovery,
                        compared=len(objects),counterexample=bad["counterexample"])


def check_candidate(source, plan, obj):
    program=assemble_program(source)
    if isinstance(plan,dict):
        require(plan==dict(factor=3,bias=1),"explicit plan")
        independent=write_elf_object(bytes.fromhex("8d447f010fb6c0c3"),
            [{"name":"affine","offset":0,"size":8,"global":True}], [])
        require(independent==obj,"affine layout")
    elif plan:
        ops=program.as_dict()["functions"][0]["blocks"][0]["ops"]
        names=["x"]+[op["out"][0]["name"] for op in ops]
        machine=dict(schema=PLAN_SCHEMA_V2,profile=PROFILE_V2,core_sha256=program.sha256,
                     value_registers=dict(zip(names,plan[0],strict=True)),
                     constant_forms={},operation_forms={})
        for op,name,form in zip(ops,names[1:],plan[1],strict=True):
            field="constant_forms" if op["op"]=="const" else "operation_forms"
            machine[field][name]=form
        independent=emit_scalar_leaf(program,machine_plan=machine)
        require(independent.object_bytes==obj,"independent emitter")
    return program


def link(path, raw):
    obj=path.with_suffix(".o")
    obj.write_bytes(raw)
    run("ld","-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",
        "-z","relro","-z","now","--build-id=none","--hash-style=both",obj,"-o",path)
    textpath=path.with_suffix(".code")
    run("objcopy","--only-section=.text","-O","binary",path,textpath)
    text=textpath.read_bytes()
    require(text and len(text)<4096 and obj.read_bytes()==raw,"text")
    return path.read_bytes(), text


def validate(key, path, raw, so, program, leaf):
    profile=dict(artifact_layout=LEAF_LAYOUT,scalar_instruction_profile=LEAF_IMMEDIATE_POLICY) if leaf else dict(
        artifact_layout=SELFHOST_SCALAR_LAYOUT)
    if key=="lea":
        profile["scalar_instruction_profile"]=LEAF_AFFINE_POLICY
    folder=path.parent/(key+".queries")
    result=validate_safe_core_artifact(program.as_dict(),raw,so,query_directory=folder,**profile)
    rows=result["obligations"]
    require(result["ok"] and result["complete"] and not result["checker"]["producer_reemission_used"],key)
    require([t["result"] for t in rows]==["sat"]+["unsat"]*4,"obligations")
    if leaf:
        require(result["claims"]["no_explicit_stack_or_caller_memory_access"] and
                result["claims"]["no_calls_imports_or_relocations"] and
                result["claims"]["entire_function_is_straight_line"],"leaf")
    else:
        require(result["claims"]["full_rax_result_normalized_for_arbitrary_argument_high_bits"],"RAX")
    require(result["subject"]["object_sha256"]==digest(raw) and
            result["subject"]["final_image_sha256"]==digest(so),"object and final")
    for r in rows:
        require(digest((folder/r["query_file"]).read_bytes())==r["query_sha256"],"query")
    # A different admitted Core must not establish this image. No failing
    # proof candidate is loaded. This is a specification-consistency control.
    try:
        validate_safe_core_artifact(assemble_program(NEGATIVE).as_dict(),raw,so,**profile)
    except SafeCoreRejected as exc:
        require(exc.validation["status"]=="refuted" and exc.counterexample and
                exc.counterexample["obligation"]=="core_to_final_image_return_abort_and_caller_bytes",
                "negative must reach semantic solver")
    else:
        raise ValueError("unrefuted negative control")
    return result,dict(profile=result["profile"],core=program.sha256,
                       results=[r["result"] for r in rows],
                       queries=[r["query_sha256"] for r in rows],negative="sat",
                       layout=profile["artifact_layout"],
                       stack=result["model_counts"]["maximum_observed_stack_bytes"],
                       producer_reemission=False)


@contextmanager
def loaded(path, raw, shared, proof, record, export="affine"):
    original, _, descriptor = _pin_native_artifact(path)
    require(original == shared, "sealed file")
    lib, func = None, None
    try:
        lib = c.CDLL("/proc/self/fd/"+str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        func = getattr(lib, export)
        func.argtypes, func.restype = [c.c_uint64], c.c_uint64

        def observe():
            v = bind_loaded_safe_core_artifact(raw, shared, export, descriptor, func,
                                                artifact_layout=proof["subject"]["artifact_layout"])
            require(v["exact_sealed_file_bytes_observed"] and v["exact_live_executable_bytes_observed"] and
                    v["image_binding"] == proof["image_binding"], "binding")
            return v["loaded_executable_sha256"], v["loaded_mapping"]

        before = observe() if proof else None
        if proof:
            record["rx"] = before[0]
        yield func
        if proof:
            require(before == observe(), "binding changed")
            record["rechecked_after_calls"] = True
        require(path.read_bytes() == shared, "file changed")
    finally:
        func = None
        try:
            if lib is not None:
                if export in vars(lib):
                    delattr(lib,export)
                _ctypes.dlclose(lib._handle)
        finally:
            os.close(descriptor)


def inputs(func):
    values = []
    for high in [0, 0x100, 0x5555555555555500, 0x8000000000000000, 0xffffffffffffff00]:
        for x in range(256):
            got=func(high | x)
            require(got == ((3*x+1) & 255), ("ABI",x,high,got))
            values.append(got)
    return dict(calls=len(values),observed=digest(bytes(values)))


FLAGS = ["-O3","-march=x86-64","-mtune=generic","-fPIC"]
TOOLCHAINS = {
    "gcc": ["g++", *FLAGS, "-c", "affine.cpp"],
    "clang": ["clang++", *FLAGS, "-c", "affine.cpp"],
    "rust": ["rustc","--crate-type=lib","--emit=obj","-C","panic=abort","-C","opt-level=3",
             "-C","target-cpu=x86-64","-C","relocation-model=pic","affine.rs"],
    "timer": ["cc", *FLAGS, "-shared","timer.c"],
}


def external(key, d):
    spec=TOOLCHAINS[key]
    path=d/spec[-1]
    source=(HERE/path.name).read_bytes()
    path.write_bytes(source)
    output=key + (".so" if key=="timer" else ".obj")
    run(*spec,"-o",output,cwd=d)
    require(path.read_bytes()==source,key)
    return (d/output).read_bytes(),dict(source=digest(source),flags=spec,
                                     version=run(spec[0],"--version").decode().splitlines()[0])


def expected(n, independent):
    values = [11,19,33,77,94,145,202,255]
    def iterate(x,n):
        a,b=3,1
        while n:
            if n%2:
                x=(a*x+b)&255
            a,b=a*a%256,b*(1+a)%256
            n//=2
        return x
    if independent:
        values=[iterate(x,n) for x in values]
    else:
        values[0]=iterate(values[0],8*n)
    return int.from_bytes(bytes(values),"little")


def timed(lib, functions, blocks, n):
    measure=lib.timed
    measure.argtypes=[c.c_void_p,c.c_uint64,c.c_int,c.POINTER(c.c_uint64)]
    measure.restype=c.c_uint64
    rng=random.Random(431827)
    def call(key, mode, iterations):
        checksum=c.c_uint64()
        ns=measure(functions[key],iterations,mode,c.byref(checksum))
        require(ns>0 and checksum.value==expected(iterations,mode),"benchmark checksum")
        return ns
    order=list(functions)
    for key in order:
        for mode in (0,1):
            call(key,mode,8191)
    rows=[]
    for i in range(blocks):
        modes=[0,1]
        rng.shuffle(modes)
        for mode in modes:
            rng.shuffle(order)
            elapsed={key:call(key,mode,n) for key in order}
            rows.append(dict(block=i,mode=mode,order=order.copy(),ns=elapsed))
    return dict(loops=n,calls=8*n,blocks=blocks,seed=431827,rows=rows)


def execute(exe, blocks=31, n=262147):
    objs, wire=native(exe)
    root=run("git","rev-parse","HEAD").decode().strip()
    record=dict(schema="hepta.audit.affine-native.v2",exe=TOOL,commit=root,wire=wire,
                symbols={},linker=run("ld","--version").decode().splitlines()[0])
    with TemporaryDirectory() as temp, ExitStack() as pool:
        d=Path(temp)
        checks={}
        for k in list(CASES)+["gcc","clang","rust"]:
            path=d/(k+".so")
            if k in CASES:
                src,plan=CASES[k]
                raw=objs[k]
                program=check_candidate(src,plan,raw)
                meta=dict(source=digest(src.encode()),plan=plan,emitter_match=bool(plan))
            else:
                raw,meta=external(k,d)
            shared,text=link(path,raw)
            validation=None
            if k in CASES:
                validation,meta["proof"]=validate(k,path,raw,shared,program,plan is not None)
            meta.update(object_bytes=len(raw),object_sha=digest(raw),artifact_bytes=len(shared),
                        artifact_sha=digest(shared),text_bytes=len(text),text_sha=digest(text))
            checks[k]=(path,raw,shared,validation,meta)
            record["symbols"][k]=meta
            print(k,len(raw),len(shared),len(text),text.hex() if len(text)<=48 else digest(text))
        # This point is reached only if all native proposals have passed.
        functions={k:pool.enter_context(loaded(*args)) for k,args in checks.items()}
        for k,f in functions.items():
            record["symbols"][k]["abi"]=inputs(f)
        binary,meta=external("timer",d)
        meta["library"]=digest(binary)
        record["harness"]=meta
        timer=c.CDLL(str(d/"timer.so"),mode=os.RTLD_LOCAL|os.RTLD_NOW)
        start=os.sched_getaffinity(0)
        try:
            selected=min(start)
            os.sched_setaffinity(0,{selected})
            require(os.sched_getaffinity(0)=={selected},"affinity")
            record["cpu_index"]=selected
            record["timing"]=timed(timer,functions,blocks,n)
        finally:
            os.sched_setaffinity(0,start)
            _ctypes.dlclose(timer._handle)
        require((d/"timer.so").read_bytes()==binary,"timer identity")
        functions.clear()
    require(digest(exe.read_bytes())==TOOL,"drift")
    return record


if __name__=="__main__":
    os.umask(0o077)
    output=Path(sys.argv[2])
    report=execute(Path(sys.argv[1]).resolve())
    with output.open("x") as f:
        json.dump(report,f,sort_keys=True,indent=2)
        f.write("\n")
    print(digest(output.read_bytes()))
