"""Actual linked ELF/SMT/native binary64 experiment; never grants execution authority."""
from __future__ import annotations
import argparse
import ctypes as C
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.hia_binary64_leaf_20261224.emit import emit_object,emit_text,EXPORT,PROFILE
from experiments.hia_binary64_leaf_20261224.verify import prove_text,Rejected
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from hepta.hia_agent_assembly import assemble_program,HIAAssemblyRejected

MASK=(1<<52)-1
SIGN=1<<63
INF=0x7ff<<52

def require(ok,reason):
    if not ok:raise RuntimeError(reason)

def oracle(a,b):
    """Exact independent integer oracle in units of 2^-1074; no host float ops."""
    def magnitude(x):
        exponent=(x>>52)&0x7ff
        if exponent==0x7ff:return None
        frac=x&MASK
        n=frac if exponent==0 else ((1<<52)|frac)<<(exponent-1)
        return -n if x&SIGN else n
    x,y=magnitude(a),magnitude(b)
    if x is None or y is None:return 1,0
    value=x+y
    if value==0:return 0,SIGN if a==b==SIGN else 0
    sign=SIGN if value<0 else 0
    n=abs(value)
    if n<1<<52:return 0,sign|n
    shift=max(0,n.bit_length()-53)
    q,r=divmod(n,1<<shift)
    if shift:
        half=1<<(shift-1)
        if r>half or r==half and q&1:q+=1
    if q==1<<53:q>>=1;shift+=1
    exp=shift+1
    if exp>=0x7ff:return 0,sign|INF
    return 0,sign|(exp<<52)|(q&MASK)


def literal_oracle_controls():
    # Independently specified IEEE edge results, not computed from the
    # integer oracle or a platform floating-point implementation.
    cases=[
        (0,SIGN,(0,0)),(SIGN,SIGN,(0,SIGN)),
        (0x3ff0000000000000,0xbff0000000000000,(0,0)),
        (1,1,(0,2)),(MASK,1,(0,1<<52)),
        (0x3ff0000000000000,0x3ca0000000000000,(0,0x3ff0000000000000)),
        (0x3ff0000000000001,0x3ca0000000000000,(0,0x3ff0000000000002)),
        (0x7fefffffffffffff,0x7c90000000000000,(0,INF)),
        (0x7fefffffffffffff,0x7c80000000000000,(0,0x7fefffffffffffff)),
        (0xffefffffffffffff,0xffefffffffffffff,(0,SIGN|INF)),
        (INF,0,(1,0)),(0,INF|1,(1,0)),(SIGN|INF|(1<<51),SIGN,(1,0)),
    ]
    for a,b,expected in cases:
        require(oracle(a,b)==expected,("literal oracle boundary",hex(a),hex(b),expected,oracle(a,b)))
    return cases


def vectors():
    important=[0,SIGN,1,SIGN|1,2,SIGN|2,MASK,SIGN|MASK,1<<52,SIGN|(1<<52),
               (1<<52)|1,SIGN|(1<<52)|1,0x3ff0000000000000,0xbff0000000000000,
               0x3ff0000000000001,0x3fefffffffffffff,0x3ca0000000000000,0xbca0000000000000,
               0x3c90000000000000,0x3cb0000000000000,0x7fefffffffffffff,0xffefffffffffffff,
               0x7feffffffffffffe,0xffeffffffffffffe,INF,SIGN|INF,
               INF|1,SIGN|INF|1,INF|(1<<51),SIGN|INF|(1<<51),INF|MASK,SIGN|INF|MASK]
    pairs=[(a,b) for a in important for b in important]
    rng=random.Random(20261224)
    pairs.extend((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048))
    # Force cancellation, sign/neighbor boundaries, and nonuniform exponents.
    for _ in range(512):
        exp=rng.randrange(0,0x7ff); bits=(rng.getrandbits(1)<<63)|(exp<<52)|rng.getrandbits(52)
        pairs.append((bits,bits^SIGN))
        pairs.append((bits,(bits^SIGN)^1))
    return pairs


def sealed_image(data):
    fd=os.memfd_create("hia-binary64-leaf",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        require(os.write(fd,data)==len(data),"short sealed image write")
        # Linux UAPI equivalents used by the existing HIA sealed-image
        # owner for CPython builds which omit the constant names. Readback
        # of actual kernel seals and all bytes is mandatory.
        seals=(getattr(fcntl,"F_SEAL_WRITE",0x0008)|getattr(fcntl,"F_SEAL_GROW",0x0004)|
               getattr(fcntl,"F_SEAL_SHRINK",0x0002)|getattr(fcntl,"F_SEAL_SEAL",0x0001))
        fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),seals)
        require(fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))&seals==seals and os.pread(fd,len(data),0)==data,
                "sealed ELF identity differs")
        return fd
    except BaseException:
        os.close(fd);raise


def controls(text):
    def patch(old,new):
        require(text.count(old)==1 and len(old)==len(new),"ambiguous mutation")
        return text.replace(old,new,1)
    cases={
        "bad-operand":patch(bytes.fromhex("66480f6ece"),bytes.fromhex("66480f6ecf")),
        "wrong-mxcsr-rounding":patch(bytes.fromhex("c7442404801f0000"),bytes.fromhex("c7442404803f0000")),
        "no-restore":patch(bytes.fromhex("0fae1424"),bytes.fromhex("0fae1c24")),
        "bad-stack-size":patch(bytes.fromhex("4883ec10"),bytes.fromhex("4883ec08")),
        "wrong-exponent-guard":patch(bytes.fromhex("4889f848c1e83425ff0700003dff070000"),bytes.fromhex("4889f848c1e83425ff0700003dfe070000")),
        "unknown-opcode":patch(bytes.fromhex("f20f58c1"),bytes.fromhex("f20f59c1")),
        "truncated":text[:-1],
        "trailing-byte":text+b"\x90",
    }
    out={}
    for name,body in cases.items():
        start=time.monotonic_ns()
        try:prove_text(body)
        except Rejected as e:out[name]={"refused":True,"reason":str(e),"wall_ns":time.monotonic_ns()-start}
        else:raise RuntimeError("invalid mutant admitted: "+name)
    return out


def core_boundary():
    results={}
    for typ in ("u64","f32","f64","vec4f32"):
        source=f"hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n"
        try:
            program=assemble_program(source)
        except (HIAAssemblyRejected,ValueError) as error:
            require(typ!="u64" and "E_HIA_TYPE" in str(error),"ordinary Core type rejection drift")
            results[typ]={"accepted":False,"reason":str(error)}
        else:
            require(typ=="u64","unexpected ordinary typed FP support")
            results[typ]={"accepted":True,"core_sha256":program.sha256}
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    a=parser.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    require(platform.system()=="Linux" and platform.machine()=="x86_64" and C.sizeof(C.c_void_p)==8,
            "experimental native qualification requires Linux x86-64 LP64")
    report={"schema":PROFILE+".qualification","authority":"DENY_ALL","ordinary_typed_core_accepted":False,
            "whole_fp_isa_or_program_safety_proved":False,"target":"x86_64-unknown-linux-gnu",
            "status":"failed","source":{"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
            "experiment_sha256":{p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.iterdir()) if p.suffix in (".py",".c")}}}
    fd=None
    begin=time.monotonic_ns()
    try:
        report["core_boundary"]=core_boundary()
        text=emit_text();obj=emit_object()
        (out/"leaf.o").write_bytes(obj)
        cmd=["ld","-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
             "--build-id=none","--hash-style=both",str(out/"leaf.o"),"-o",str(out/"leaf.so")]
        subprocess.run(cmd,check=True,timeout=20,capture_output=True)
        image=(out/"leaf.so").read_bytes()
        binding=bind_scalar_leaf_artifact(obj,image,EXPORT)
        require(binding["text"]==text,"complete supplied object/final text differs")
        report["binding"]=binding["binding"]
        query_records=[]
        report["proof"]=prove_text(binding["text"],query_records=query_records)
        proof_queries=[*report["proof"]["paths"],report["proof"]["return_partition"]]
        require(len(proof_queries)==len(query_records),"incomplete SMT query custody")
        for row,query in zip(proof_queries,query_records):
            require(row["query_sha256"]==sha256(query["smt2"].encode()).hexdigest(),"SMT query custody mismatch")
        (out/"proof-queries.json").write_text(json.dumps(query_records,indent=2,sort_keys=True)+"\n")
        report["proof_queries_file_sha256"]=sha256((out/"proof-queries.json").read_bytes()).hexdigest()
        report["negative_controls"]=controls(binding["text"])
        mutated=bytearray(image)
        mutated[binding["binding"]["linked_text_file_offset"]]^=1
        try:bind_scalar_leaf_artifact(obj,bytes(mutated),EXPORT)
        except ValueError as error:report["wrong_linked_image"]={"refused":True,"reason":str(error)}
        else:raise RuntimeError("wrong linked image admitted")
        observer_src=Path(__file__).with_name("observer.c")
        observer=(out/"observer.so")
        subprocess.run(["cc","-shared","-fPIC","-O2","-msse2","-fno-fast-math",str(observer_src),"-o",str(observer)],
                       check=True,timeout=20,capture_output=True)
        observer_lib=C.CDLL(str(observer))
        observer_lib.supported_mxcsr_mask.argtypes=[]
        observer_lib.supported_mxcsr_mask.restype=C.c_uint32
        mask=observer_lib.supported_mxcsr_mask()
        proposed=[0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfc0|0x3f,0,0x6000]
        extension=mask & ~0xffff
        if extension:
            proposed.append(0x1f80|extension)
        modes=[x for x in proposed if x&~mask==0]
        require(len(modes)>=6 and 0 in modes,"expected actual MXCSR rounding/flag/mask canaries")
        fd=sealed_image(image)
        lib=C.CDLL("/proc/self/fd/"+str(fd))
        function=getattr(lib,EXPORT)
        leaf_address=C.cast(function,C.c_void_p)
        int64=C.c_uint64;int32=C.c_uint32
        observe=observer_lib.observe_leaf
        observe.argtypes=[C.c_void_p,int64,int64,int32,C.POINTER(int64),C.POINTER(int64),C.POINTER(int32),C.POINTER(int32)]
        observe.restype=C.c_int
        known=literal_oracle_controls()
        pairs=vectors()+[(x,y) for x,y,_ in known]
        report["literal_oracle_controls"]=[{"left":hex(x),"right":hex(y),"expected_status":st,"expected_bits":hex(bits)}
                                           for x,y,(st,bits) in known]
        actual=[]
        categories={"finite":0,"nonfinite_refusal":0,"finite_overflow_to_inf":0,"signed_negative_zero":0,"subnormal_result":0}
        started=time.monotonic_ns()
        for index,(left,right) in enumerate(pairs):
            expected=oracle(left,right)
            for mode in modes:
                stat,bits,before,after=int64(),int64(),int32(),int32()
                rc=observe(leaf_address,left,right,mode,C.byref(stat),C.byref(bits),C.byref(before),C.byref(after))
                require(rc==0 and (stat.value,bits.value)==expected and before.value==after.value==mode,
                        ("native oracle or caller MXCSR mismatch",index,hex(left),hex(right),hex(mode),expected,stat.value,bits.value,before.value,after.value,rc))
                actual.append((index,left,right,mode,stat.value,bits.value,before.value,after.value))
                if stat.value:categories["nonfinite_refusal"]+=1
                else:
                    categories["finite"]+=1
                    result=bits.value
                    if result&~SIGN==INF:categories["finite_overflow_to_inf"]+=1
                    if result==SIGN:categories["signed_negative_zero"]+=1
                    if 0<result&~SIGN<1<<52:categories["subnormal_result"]+=1
        raw=json.dumps(actual,separators=(",",":")).encode()
        (out/"actual-observations.json").write_bytes(raw+b"\n")
        report["native"]={"executed_calls":len(actual),"input_pairs_including_repeated_literal_controls":len(pairs),"unique_input_pairs":len(set(pairs)),
            "mxcsr_mask":hex(mask),"mode_canaries":[hex(x) for x in modes],
            "unsupported_host_modes":[hex(x) for x in proposed if x not in modes],
            "category_counts":categories,"bitwise_integer_oracle_all_equal":True,"mxcsr_all_modes_exact_restoration":True,
            "observations_sha256":sha256(raw+b"\n").hexdigest(),"native_wall_ns":time.monotonic_ns()-started,
            "sealed_linked_image_sha256":sha256(image).hexdigest(),"observer_sha256":sha256(observer.read_bytes()).hexdigest(),
            "observer_scope":"test-only independently compiled C SSE2 MXCSR observation, not emitted leaf or proof"}
        report["status"]="completed"
    except BaseException as error:
        report["failure"]=str(error);raise
    finally:
        if fd is not None:os.close(fd)
        report["wall_ns"]=time.monotonic_ns()-begin
        (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"status":report["status"],"proof_paths":report["proof"]["paths"],"native":report["native"],
                      "controls":list(report["negative_controls"])},sort_keys=True,indent=2))

if __name__=="__main__":main()
