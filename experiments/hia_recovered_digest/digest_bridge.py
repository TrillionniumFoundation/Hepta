"""Apply the pinned HIA batch services to actual, verified controller digest requests."""
from pathlib import Path
from hashlib import sha256
from struct import pack, unpack_from
from unittest.mock import patch
import json
import sys
import time

HERE = Path(__file__).resolve().parent
FILES = {
    "author.py": "d0f645dafe5dc703812e0160bec2591e08bd342c72356ad03aea751d375f90a1",
    "record.json": "0a3d3e8050f70566bc147ed3ee43a5b8e17f6a7c68ad1142d3c5a17a56ea2b07",
    "service.hepta": "39bd9a6b17643bc01876684582e07ba8ff080ec56ae658de751f674a0b92e8c7",
    "window.py": "9ee261c9044a98230fe8a2fa945af88f8a90bc5ddaee04e34366bec62b56b334"
}
BUILDS = {
    "digest": {
        "image": "3cf8a30a3d743091b641dbbc229920f5730534c20d8f0e1e8898035a4282a07c",
        "equal_static": False,
        "core": "98086b709e3472f12a6a893132739d52f6ef450db5035c23bd6bd0b83db25c32",
        "object": "9aaec643ec319e72650dc3760aa87521deb89a81056252b5a19e6472d40a182e",
        "size": 75600
    },
    "slices": {
        "image": "ea34da8cdc561bb958c578ad44fb8621d4d4ab1b6d71dd98312901c8f619943b",
        "equal_static": False,
        "core": "f808ed8d61de546c0ba4dc322b5e41e67f1094474656052a14f22c423618e829",
        "object": "e79c674475a593e581adb1f6b45257df99b540708e50530e63f51e3a7491565c",
        "size": 71504
    }
}
PAGE = 1048576
PROFILE = (("respond",PAGE),)


def sha(data):
    return sha256(data).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def prepare(checkout):
    need(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, "isolated run")
    for name,h in FILES.items():
        need(sha((HERE/name).read_bytes())==h, name)
    sys.path.insert(0,str(HERE))
    import author,window
    need(Path(author.__file__).resolve()==HERE/"author.py" and
         Path(window.__file__).resolve()==HERE/"window.py","batch origins")
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    lib=(checkout/"examples/hia_bootstrap/sha256.hepta").read_bytes()
    meta=json.loads((HERE/"record.json").read_bytes())
    need(sha(lib)==meta["library"],"pinned library")
    prefix=b"hia-asm.v2 hepta.hia.program.v9 digest_batches\n"+lib.split(b"\n",1)[1]+(HERE/"service.hepta").read_bytes()
    ready={}
    for mode,builder in (("digest",author),("slices",window)):
        src=builder.build()
        need(sha(src)==meta[mode]["batch"],"batch source")
        core=assemble_program(prefix+src)
        need(core.sha256==verify_program(core.canonical_bytes).sha256==meta[mode]["core"]==BUILDS[mode]["core"],"Core")
        obj=emit_program_machine(core,foreign_buffer_exports=PROFILE)
        need(obj.sha256==meta[mode]["object"]==BUILDS[mode]["object"] and
             obj.machine_plan_sha256 is None and obj.foreign_buffer_exports==PROFILE and
             obj.exports==("f2","respond"),"object")
        ready[mode]=core
    return ready,meta


def invoke(mode,core,source,prior,*,error=None):
    from hepta import hia_program_native as backend
    from hepta.hia_native_byte_runner import invoke_byte_program
    build=backend.build_program_machine
    expected=BUILDS[mode]
    calls=[]

    def pinned_build(*a,**kw):
        receipt=build(*a,**kw)
        need(not calls and receipt["core_sha256"]==core.sha256 and
             receipt["object_sha256"]==expected["object"] and
             receipt["artifact_sha256"]==expected["image"] and
             receipt["machine_plan_sha256"] is None and receipt["exports"]==["f2","respond"],"build binding")
        calls.append(receipt["artifact_sha256"])
        return receipt

    need(len(source)<=4*PAGE,"payload cap")
    initial=b"\xa5"*len(prior)
    args=tuple(source[i*PAGE:(i+1)*PAGE] for i in range(4))+(prior,initial)
    start=time.monotonic_ns()
    with patch.object(backend,"build_program_machine",pinned_build):
        obs=invoke_byte_program(core,"respond",args,maximum_bytes=PAGE,timeout_ms=20000,memory_bytes=256<<20)
    elapsed=time.monotonic_ns()-start
    need(obs["status"]=="returned" and obs["termination_confirmed"] and
         obs["runner_source_unchanged"] and obs["core_sha256"]==core.sha256 and
         calls==[obs["artifact_sha256"]] and obs["abi_status"]==0 and
         obs["returncode"]==0 and obs["arguments"][:-1]==list(args[:-1]),"native status "+obs["status"])
    code=obs["core_status"]
    result=obs["arguments"][-1]
    if error is not None:
        need(code==error and result==initial,"atomic refusal")
    else:
        need(code in (0,1),"batch return "+str(code))
    return result,dict(mode=mode,source=sha(source),prior=sha(prior),result=sha(result),
                       status=code,runner=obs["runner_sha256"],input_bytes=sum(map(len,args)),
                       all_arguments_bytes=2*sum(map(len,args)),elapsed_ns=elapsed,
                       build_ns=int(obs["build_ns"]),invocation_ns=int(obs["invocation_ns"]))


def batches(ready,meta,kind,payload,ordinal,rounds):
    case=meta["records"][kind]
    contract,=[v for v in case["service"] if v["code"]==2]
    need(ordinal==contract["ordinal"] and len(payload)==case["framed"] and
         sha(payload)==contract["payloads"][0] and contract["sizes"]==[len(payload),0],"bound payload")
    count=case["items"]
    offsets=[0]
    for j in range(count):
        pos=offsets[-1]
        tag,n=unpack_from("<QQ",payload,pos)
        need(tag==j and n<=len(payload)-pos-16,"fixed order")
        offsets.append(pos+16+n)
    need(offsets[-1]==len(payload) and len(payload)-16*count==case["body"],"framed size")
    need(rounds in (1,4),"repeat count")
    stats=[]
    controls=[]
    final=None
    for cycle in range(rounds):
        log=bytes(16+40*count)
        slices=b""
        for i in range(0,count,32):
            stop=min(count,i+32)
            size=40*(stop-i)
            off,end=offsets[i],offsets[stop]
            segment=payload[off:end]
            need(0<len(segment)<=PAGE,"bounded segment")
            need(log[:16]==pack("<QQ",off,i) and log[16:16+40*i]==slices,"cursor continuity")
            header=pack("<5Q",off,i,off,len(payload),count)+bytes(16+size-40)
            inputs={"digest":(payload,log),"slices":(segment,header)}
            order=["digest","slices"]
            if (cycle+i//32)&1:
                order.reverse()
            outputs={}
            for mode in order:
                material,previous=inputs[mode]
                result,row=invoke(mode,ready[mode],material,previous)
                cursor=pack("<QQ",end,stop)
                need(row["status"]==int(stop<count) and result[:16]==cursor,"next cursor")
                stats.append(dict(cycle=cycle,first=i,stop=stop,order=order.index(mode),**row))
                outputs[mode]=result
            log=outputs["digest"]
            batch=outputs["slices"][16:]
            need(len(batch)==size and log[16+40*stop:]==bytes(40*(count-stop)),"publication tail")
            slices+=batch
            need(log[16:16+40*stop]==slices,"same output")
            # Independent stdlib comparison only. No bytes from it enter the response.
            for j in range(i,stop):
                start=40*(j-i)
                raw=payload[offsets[j]+16:offsets[j+1]]
                need(batch[start:start+8]==pack("<Q",j) and
                     batch[start+8:start+40]==sha256(raw).digest(),"item mismatch")
            if cycle==0 and i==0:
                invalid=bytearray(header)
                invalid[8]=1
                for label,mode,material,prior,error in [
                    ("truncated","slices",segment[:-1],header,91),
                    ("non_boundary","slices",segment,bytes(invalid),85),
                    ("nonempty_future","slices",segment,header[:-1]+b"\1",89),
                    ("invalid_count","digest",payload,inputs["digest"][1][:-1],84),
                    ("ordinal","digest",b"\1"+payload[1:],inputs["digest"][1],87),
                ]:
                    _,neg=invoke(mode,ready[mode],material,prior,error=error)
                    controls.append(dict(case=label,**neg))
        need(sha(slices)==contract["reply"] and len(slices)==contract["reply_size"],"digest reply")
        need(final is None or final==slices,"cycle repeat")
        final=slices
    return final,dict(items=count,body=case["body"],payload=sha(payload),reply=sha(final),
                      batches=(count+31)//32,rounds=rounds,rows=stats,negative=controls,builds=BUILDS)
