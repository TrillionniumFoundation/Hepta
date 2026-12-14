"""Disposable stdlib-only observer for the keyword-module initialization ABI.

Only audited, content-pinned images and bounded qualification fixtures are
accepted by this private harness. It is not an interpreter, compiler or service.
"""
from __future__ import annotations
import ctypes
from hashlib import sha256
import json
import mmap
from pathlib import Path
import resource
import sys
import time
from collections import namedtuple

LIMIT=1<<20
TABLE_START,TABLE_END=1016592,1021888
INVALID=0xffffffff

V1="keyword-modules-v1"
GENERAL="keyword-modules-v2-general-v9"
_Layout=namedtuple("_Layout","name table_start table_end table_bytes")

def selected_profile(profile=V1):
    if type(profile) is not str or profile not in (V1,GENERAL):
        raise ValueError("unknown closed keyword observer profile")
    return (_Layout(V1,1016592,1021888,5296) if profile==V1 else
            _Layout(GENERAL,1035032,1040712,5680))


def profile_identity(selected):
    count=98 if selected.name==V1 else 106
    return {"profile":selected.name,"table_start":selected.table_start,
            "table_end":selected.table_end,"table_bytes":selected.table_bytes,
            "record_count":count,"token_min":300,"token_max":299+count}

def admit_request_profile(request):
    if type(request) is not dict:
        raise ValueError("unknown observer request")
    original={"schema","images","cases","output"}
    explicit=original|{"profile","profile_identity"}
    if set(request) not in (original,explicit):
        raise ValueError("unknown observer request fields")
    profile=request.get("profile",V1)
    selected=selected_profile(profile)
    if set(request)==explicit:
        if request["profile_identity"]!=profile_identity(selected):
            raise ValueError("observer profile identity differs")
        if (type(request["images"]) is not dict
                or any(type(v) is not dict or set(v)!={"path","sha256","keyword_profile"}
                       or v["keyword_profile"]!=profile for v in request["images"].values())):
            raise ValueError("observer image belongs to another explicit profile")
    elif (type(request["images"]) is not dict
            or any(type(v) is not dict or set(v)!={"path","sha256"} for v in request["images"].values())):
        raise ValueError("legacy observer image cannot carry an unbound profile")
    return selected


def digest(raw):
    return sha256(raw).hexdigest()


def load_image(identity):
    raw=Path(identity["path"]).read_bytes()
    if digest(raw)!=identity["sha256"] or not 0<len(raw)<=LIMIT:
        raise ValueError("native image custody or bounded length differs")
    mapped=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    mapped.write(raw)
    address=ctypes.addressof(ctypes.c_char.from_buffer(mapped))
    libc=ctypes.CDLL(None,use_errno=True)
    libc.mprotect.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int]
    libc.mprotect.restype=ctypes.c_int
    if libc.mprotect(address,len(raw),mmap.PROT_READ|mmap.PROT_EXEC):
        raise OSError(ctypes.get_errno(),"mprotect")
    entry=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))(address)
    return mapped,entry,raw


def buffers(source,capacity,fill,workspace_size):
    if not len(source)<=LIMIT+1 or not 0<=capacity<=LIMIT+1 or not 0<=fill<=255 or workspace_size not in (LIMIT-1,LIMIT,LIMIT+64):
        raise ValueError("fixture exceeds unchanged public buffer bounds")
    s=ctypes.create_string_buffer(source,max(1,len(source)))
    o=ctypes.create_string_buffer(bytes([0xa5])*capacity,max(1,capacity))
    w=ctypes.create_string_buffer(bytes([fill])*workspace_size,workspace_size)
    ranges=[(ctypes.addressof(s),len(source)),(ctypes.addressof(o),capacity),(ctypes.addressof(w),workspace_size)]
    disjoint=all(a+n<=b or b+m<=a or n==0 or m==0
                 for i,(a,n) in enumerate(ranges) for b,m in ranges[i+1:])
    if not disjoint:
        raise ValueError("observer did not allocate three disjoint buffers")
    return s,o,w


def invoke(entry,source,capacity=LIMIT,fill=0,initializer=None,edits=(),include_table_hex=False,workspace_size=LIMIT,profile=V1):
    selected=selected_profile(profile)
    s,o,w=buffers(source,capacity,fill,workspace_size)
    before_w=w.raw
    initialized=None
    if initializer is not None:
        initialized=initializer(s,len(source),o,capacity,w,workspace_size)
    table_before=bytes(memoryview(w).cast("B")[selected.table_start:selected.table_end])
    for offset,value in edits:
        if not selected.table_start<=offset<selected.table_end or not 0<=value<=255:
            raise ValueError("initialization-contract fixture edit outside table")
        w[offset]=bytes([value])
    observed_table=bytes(memoryview(w).cast("B")[selected.table_start:selected.table_end])
    started=time.monotonic_ns()
    result=entry(s,len(source),o,capacity,w,workspace_size)
    elapsed=time.monotonic_ns()-started
    after=w.raw
    return {
        "result_u64":result,"core_u32":result&0xffffffff,"abi_high32":result>>32,
        "initializer_result":initialized,"source_unchanged":s.raw[:len(source)]==source,
        "output_unchanged":o.raw[:capacity]==bytes([0xa5])*capacity,
        "produced_sha256":digest(o.raw[:result]) if 0<result<=capacity else None,
        "workspace_header":{str(i):int.from_bytes(after[i:i+8],"little")
                            for i in (0,8,16,24,32,40,48,56,64,80,112,120,224,248)},
        "table_before_sha256":digest(table_before),
        "table_before_entry_sha256":digest(observed_table),
        "table_after_sha256":digest(after[selected.table_start:selected.table_end]),
        "table_hex":after[selected.table_start:selected.table_end].hex() if include_table_hex else None,
        "table_preserved_by_entry":observed_table==after[selected.table_start:selected.table_end],
        "workspace_outside_table_unchanged":before_w[:selected.table_start]==after[:selected.table_start]
              and before_w[selected.table_end:]==after[selected.table_end:],
        "three_buffers_allocated_disjoint":True,"native_elapsed_ns":elapsed,
        "source_bytes":len(source),"output_capacity_bytes":capacity,"workspace_bytes":workspace_size,"workspace_after_required_span_unchanged":before_w[LIMIT:]==after[LIMIT:],
    }


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
    resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
    request=json.loads(Path(sys.argv[1]).read_text())
    if request.get("schema")!="hepta.hia.keyword-module-observer-request.v1":
        raise ValueError("unknown observer request")
    selected=admit_request_profile(request)
    profile=selected.name
    if not 0<len(request["cases"])<=8192:
        raise ValueError("case inventory outside bounded observer scope")
    loaded={key:load_image(value) for key,value in request["images"].items()}
    rows=[]
    for case in request["cases"]:
        image=case["image"]
        source=bytes.fromhex(case["source_hex"])
        init=loaded[case["initializer"]][1] if case.get("initializer") else None
        observation=invoke(loaded[image][1],source,capacity=case.get("capacity",LIMIT),
                           fill=case.get("workspace_fill",0),initializer=init,
                           edits=case.get("table_edits",()),include_table_hex=case.get("include_table_hex",False),workspace_size=case.get("workspace_size",LIMIT),profile=profile)
        rows.append({"id":case["id"],"image":image,"input_sha256":digest(source),**observation})
    if any(Path(request["images"][k]["path"]).read_bytes()!=v[2] for k,v in loaded.items()):
        raise ValueError("native image custody changed")
    selected_profile(profile)
    forbidden=[name for name in sys.modules if name=="hepta" or name.startswith("hepta.") or name.startswith("tools.")]
    if forbidden:
        raise ValueError("compiler or language module loaded into native observer")
    result={"schema":"hepta.hia.keyword-module-observer.v1","status":"OBSERVED",
            "profile":profile,"profile_identity":profile_identity(selected),
            "table_start":selected.table_start,"table_end":selected.table_end,
            "image_sha256":{k:digest(v[2]) for k,v in loaded.items()},"cases":rows,
            "forbidden_language_modules_loaded":forbidden,
            "limits":{"source_output_policy_limit_bytes":LIMIT,"workspace_required_bytes":LIMIT,
                      "largest_observed_workspace_bytes":max(row["workspace_bytes"] for row in rows),
                      "cpu_seconds":10,"stack_bytes":8<<20},
            "all_three_buffer_allocations_disjoint":all(row["three_buffers_allocated_disjoint"] for row in rows)}
    Path(request["output"]).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":result["status"],"cases":len(rows),"output":request["output"],
                      "output_sha256":digest(Path(request["output"]).read_bytes())},sort_keys=True))


if __name__=="__main__":
    main()
