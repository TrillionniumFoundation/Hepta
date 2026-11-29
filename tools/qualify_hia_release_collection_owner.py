"""Exercise collection owner bindings and finalizer receipts as native B3 code.

This fixture exports existing HIA functions without altering their bodies.
Python supplies descriptors/state and independently inspects native results.
No whole-release qualification is inferred from these component gates.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
import ctypes as C
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct
import subprocess
import traceback

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_release_owner as owner

ROOT=Path(__file__).resolve().parents[1]
ENV={"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"}
BAD=(1<<32)-1

OWNER_ENTRY=r'''
def witness(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 320 or length(w) != 4194304 or length(o) < 128:
        return 4294967295
    constants(w)
    if uint(s,0) == 1:
        return business(s,o,w,4002,0)
    if final_frame(s,w) == 0:
        return 4294967295
    n = 192+uint(s,104)
    if n > length(o):
        return 4294967295
    i = 0
    while i < n:
        store(o,i,byte(w,6144+i))
        i = i+1
    return n
'''

RECEIPT_ENTRY=r'''
def witness(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 16 or length(w) != 262144 or length(s)-16 > 65536:
        return 0
    initialize(w)
    word_store(w,21120,word_load(s,8))
    i = 0
    while i < length(s)-16:
        store(w,32768+i,byte(s,16+i))
        i = i+1
    return parse_receipt(w,length(s)-16,word_load(s,0))

def initialize(w:mutbuf) -> u64:
    return 0

def parse_receipt(w:mutbuf,size:u64,kind:u64) -> u64:
    return 0
'''


def isolated_owner():
    program=owner.policy_source()
    tree=ast.parse(program)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    needed=set()
    pending=[OWNER_ENTRY]
    while pending:
        source=pending.pop()
        for n in ast.walk(ast.parse(source)):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
                name=n.func.id
                if name in functions and name not in needed:
                    needed.add(name)
                    pending.append(ast.get_source_segment(program,functions[name]))
    selected="\n\n".join(ast.get_source_segment(program,n) for n in tree.body
                          if isinstance(n,ast.FunctionDef) and n.name in needed)
    return document(OWNER_ENTRY+"\n"+selected,"collection_owner_binding_witness")


def receipt_witness(raw):
    original=assemble_program(raw.decode()).as_dict()
    functions=deepcopy(original["functions"])
    for fn in functions:
        if fn["name"]=="f0":
            fn["name"]="f39"
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"]=="call" and op["attrs"]["function"]=="f0":
                    op["attrs"]["function"]="f39"
    entry=document(RECEIPT_ENTRY,"collection_receipt_witness")["functions"][0]
    for block in entry["blocks"]:
        for op in block["ops"]:
            if op["op"]=="call":
                op["attrs"]["function"]={"f1":"f37","f2":"f17"}[op["attrs"]["function"]]
    original["functions"]=[entry,*functions]
    original["module"]="collection_receipt_witness"
    original["schema"]="hepta.hia.program.v9"
    verify_program(original)
    return original


class Native:
    def __init__(self,raw):
        self.memory=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
        self.memory.write(raw)
        fn=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)
        self.call=fn(C.addressof(C.c_char.from_buffer(self.memory)))

    def invoke(self,raw,work,capacity):
        source=C.create_string_buffer(raw,len(raw))
        output=C.create_string_buffer(capacity)
        workspace=(C.c_ubyte*len(work)).from_buffer(work)
        code=self.call(source,len(raw),output,capacity,workspace,len(work))
        return code,output.raw[:min(code,capacity)]


def word(buf,at,value):
    struct.pack_into("<Q",buf,at,value)


def get(buf,at):
    return struct.unpack_from("<Q",buf,at)[0]


def compile_native(compiler,output,label,program):
    raw=render_assembly(program).encode()
    (output/(label+".hepta")).write_bytes(raw)
    run=subprocess.run([str(compiler),"compile"],input=raw,capture_output=True,env=ENV,timeout=120)
    (output/(label+".stderr")).write_bytes(run.stderr)
    if run.returncode or not run.stdout or run.stderr:
        raise ValueError((label,"native compilation",run.returncode,run.stderr[-1000:]))
    (output/(label+".flat")).write_bytes(run.stdout)
    return Native(run.stdout),{"source_bytes":len(raw),"source_sha256":sha256(raw).hexdigest(),
                              "image_bytes":len(run.stdout),"image_sha256":sha256(run.stdout).hexdigest()}


def owner_cases(native,runner):
    runner_raw=runner.read_bytes()
    runner_pin=sha256(runner_raw).digest()
    names=("hia-release-set-finalize","hia-directory-release-set","hia-release-set","hia-subprocess-set")
    sizes=(319024,186713,270112,len(runner_raw))
    output_name=b"store.hiapack"
    rows=[]
    def fixture(mode=0):
        source=bytearray(320)
        for at,value in {0:mode,16:1234567,32:11,40:12,88:13,96:14,104:len(output_name)}.items():
            word(source,at,value)
        source[128:160]=bytes.fromhex("aa"*32)
        source[288:288+len(output_name)]=output_name
        work=bytearray(4194304)
        word(work,1599904,4)
        for i,(name,size) in enumerate(zip(names,sizes,strict=True)):
            row=1600000+i*160;encoded=name.encode()
            word(work,row,101+i);word(work,row+8,size);word(work,row+16,len(encoded))
            work[row+32:row+32+len(encoded)]=encoded
        word(work,104,1)
        for at,value in {294912:900,294920:1000,294928:550000,294936:12,
                         216:200,232:201,256:1234,1530096:104,1530104:len(runner_raw)}.items():
            word(work,at,value)
        work[550000:550012]=b"hia-artifact"
        work[4096:4128]=runner_pin
        return source,work
    def gate(label,mutate=None,expected=True):
        source,work=fixture()
        if mutate is not None:mutate(source,work)
        code,data=native.invoke(bytes(source),work,1024)
        if expected:
            assert code==192+len(output_name),(label,code)
            assert data[:8]==b"HIAFIN01"
            assert get(data,56)==104 and get(data,64)==102 and get(data,72)==200
            assert get(data,80)==103 and get(data,88)==900
            assert data[128:128+len(output_name)]==output_name
            assert data[128+len(output_name):]==runner_pin.hex().encode()
        else:assert code==BAD,(label,code)
        rows.append({"case":label,"accepted":expected,"code":code})
    gate("new-runner-fd-and-actual-sha")
    gate("old-bootstrap-sha-not-reused",lambda s,w:s.__setitem__(slice(128,160),bytes(32)))
    gate("old-bootstrap-fd-not-reused",lambda s,w:word(w,232,9999))
    for i,name in enumerate(names):
        gate("missing-"+name,lambda s,w,i=i:w.__setitem__(1600000+i*160+32,ord("x")),False)
    gate("runner-fd-changed-after-hash",lambda s,w:word(w,1600000+3*160,105),False)
    gate("runner-extent-changed-after-hash",lambda s,w:word(w,1600000+3*160+8,len(runner_raw)+1),False)
    gate("runner-fd-invalid",lambda s,w:word(w,1600000+3*160,2),False)
    gate("runner-short-image",lambda s,w:word(w,1600000+3*160+8,175),False)
    gate("runner-image-over-original-limit",lambda s,w:word(w,1600000+3*160+8,(64<<20)+1),False)
    gate("published-product-count-over-domain",lambda s,w:word(w,1599904,513),False)
    source,work=fixture(1)
    code,data=native.invoke(bytes(source),work,128)
    assert get(work,40)==104 and get(work,48)==len(runner_raw)
    assert get(work,56)==0 and get(work,64)==0 and get(work,72)==4007
    assert get(work,1530096)==104 and get(work,1530104)==len(runner_raw)
    assert get(work,0)==250,(code,get(work,0))
    rows.append({"case":"native-business-hashes-same-retained-runner-fd","code":code,
                 "fd":get(work,40),"bytes":get(work,48),"resume_phase":get(work,72)})
    return rows


def receipt_cases(native,runner):
    digest=sha256(runner.read_bytes()).hexdigest()
    base={"schema":"hepta.hia.release-set-install.v1","sha256":digest,
          "bytes":1234567,"files":4,"published":True,"volumes":2}
    rows=[]
    def gate(label,value,*,kind=3,volumes=3,expected=False):
        raw=value if isinstance(value,bytes) else json.dumps(value,separators=(",",":")).encode()
        work=bytearray(262144)
        word(work,48,1234567);word(work,56,4)
        work[2448:2512]=digest.encode()
        code,_=native.invoke(struct.pack("<2Q",kind,volumes)+raw,work,128)
        assert code==int(expected),(label,code,raw)
        assert get(work,21120)==(value["volumes"] if expected and kind==3 else volumes),(label,get(work,21120))
        rows.append({"case":label,"accepted":expected,"code":code,"retained_volumes":get(work,21120)})
    gate("complete-install",base,expected=True)
    attest={**base,"published":False,"source_attested":True}
    gate("complete-source-attest",attest,kind=4,volumes=2,expected=True)
    gate("artifact-sha-bytes-receipt",{"sha256":digest,"bytes":1234567},kind=5,expected=True)
    for key in base:
        gate("missing-"+key,{k:v for k,v in base.items() if k!=key})
    for value in (0,5,-1,1.5,True,"2"):
        gate("invalid-volumes-"+repr(value),{**base,"volumes":value})
    for key,value in [("schema","hepta.hia.release-install.v1"),("sha256","00"*32),
                      ("bytes",1234568),("files",3),("published",False),
                      ("source_attested",True),("unknown",0)]:
        gate("wrong-"+key,{**base,key:value})
    encoded=json.dumps(base,separators=(",",":")).encode()
    for key,raw in [("volumes",b'2'),("bytes",b'1234567'),("schema",b'"hepta.hia.release-set-install.v1"')]:
        gate("duplicate-"+key,encoded[:-1]+b', "'+key.encode()+b'":'+raw+b"}")
    gate("noncanonical-volume-number",encoded.replace(b'"volumes":2',b'"volumes":02'))
    gate("trailing-receipt-data",encoded+b"x")
    gate("attest-volume-mismatch",attest,kind=4,volumes=1)
    gate("attest-published-true",{**attest,"published":True},kind=4,volumes=2)
    gate("attest-missing-attestation",{k:v for k,v in attest.items() if k!="source_attested"},kind=4,volumes=2)
    gate("attest-false-attestation",{**attest,"source_attested":False},kind=4,volumes=2)
    gate("artifact-cannot-carry-install-fields",base,kind=5)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--runner-image",type=Path,required=True)
    parser.add_argument("--finalizer-source",type=Path,default=ROOT/"examples/hia_bootstrap/release_collection_finalize.hepta")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    compiler=args.compiler.resolve(strict=True);runner=args.runner_image.resolve(strict=True)
    output=args.output.absolute();output.mkdir(mode=0o700,parents=False,exist_ok=False)
    report={"schema":"hepta.hia.collection-owner-binding-qualification.v1","passed":False,
            "whole_release_qualified":False,"compiler_sha256":sha256(compiler.read_bytes()).hexdigest(),
            "runner_sha256":sha256(runner.read_bytes()).hexdigest()}
    try:
        first,pin=compile_native(compiler,output,"owner-binding",isolated_owner())
        report["owner_witness"]=pin;report["owner_controls"]=owner_cases(first,runner)
        second,pin=compile_native(compiler,output,"finalizer-receipts",
                                  receipt_witness(args.finalizer_source.read_bytes()))
        report["receipt_witness"]=pin;report["receipt_controls"]=receipt_cases(second,runner)
        report["passed"]=True
    except BaseException as exc:
        report["error"]=repr(exc);report["traceback"]=traceback.format_exc()
        raise
    finally:
        raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
        (output/"qualification.json").write_bytes(raw)
        print("COLLECTION_OWNER_BINDINGS",report["passed"],len(report.get("owner_controls",[])),
              len(report.get("receipt_controls",[])),sha256(raw).hexdigest(),flush=True)


if __name__=="__main__":
    main()
