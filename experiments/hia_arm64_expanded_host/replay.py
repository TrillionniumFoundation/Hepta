# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the same 738 fixed requests as hia_cross_native; never run objects."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from census import argv,digest
from verify import check,pinned

ARM="7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3"
X86="0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"


def replay(root,binary,x86=None):
    pinned(binary,ARM)
    if x86:
        pinned(x86,X86)
    exp=root/"experiments"
    upstream=exp/"hia_cross_native"
    test=upstream/"verify.py"
    pinned(test,"94a228437e17957876cc38b8b67df35725bdfa4156597723b9c763184bdbc75e")
    ref=json.loads(pinned(upstream/"results.json","fa2203bd3073b23a7974147b9d7d113790e14c00662b58a93939902ebf9227d0"))
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    helpers=runpy.run_path(str(test))
    targets,request,formats=(helpers[k] for k in ("TRIPLES","request","object_format"))
    counts=Counter()
    ledger=sha256()
    actual=sha256()
    def invoke(raw,fail=False):
        status=2 if fail else 0
        def run(cmd):
            r=subprocess.run(cmd,input=raw,capture_output=True,timeout=40,
                             env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            check(r.returncode==status and not r.stderr and bool(r.stdout)!=fail,
                  (raw[:80],r.returncode,r.stderr[:100]))
            return r.stdout
        data=run(argv(binary))
        counts["refused" if fail else "accepted"]+=1
        normalized=data
        if raw in (b"targets",b"targets\n"):
            check(json.loads(data)["host"]==targets[1],"host")
            normalized=data.replace(b'"host":"aarch64-unknown-linux-gnu"',b'"host":"x86_64-unknown-linux-gnu"',1)
        if x86:
            check(run([x86])==normalized,("direct x86-64 mismatch",raw[:80]))
        for audit,body in ((ledger,normalized),(actual,data)):
            audit.update(sha256(raw).digest()+bytes([status])+sha256(body).digest())
        return data
    catalog=json.loads(invoke(b"targets"))
    check(json.loads(invoke(b"targets\n"))==catalog,"LF")
    guide=json.loads(invoke(b"help"))
    demo=guide["example"].encode()
    for command in ["demo","find buffer.","near int.add.warp","help\n"]+[
            "spec "+opcode for opcode in guide["opcodes"]]:
        invoke(command.encode())
    check(invoke(b"demo")==demo,"demo")
    def cases(profile,file="fixtures.py"):
        return runpy.run_path(str(exp/("hia_portable_"+profile)/file))["corpus"]
    corpus={"flow":list(cases("flow","cases.py")())+[demo],
            "buffer":list(cases("buffer")(root)),
            "mutable":list(cases("mutable")())}
    for samples in corpus.values():
        raw=samples[0]
        old=assemble_program(raw).as_dict()["functions"][0]["name"].encode()
        samples.append(raw.replace(old,b"F"))
    corpus["rollback"]=corpus["mutable"]
    for mode,samples in corpus.items():
        for data in samples:
            doc=assemble_program(data).as_dict()
            v1=render_assembly(doc).encode()
            check(assemble_program(v1).as_dict()==doc,"Core")
            counts[mode+"_cases"]+=1
            for i in range(len(targets)):
                a,b=(invoke(request(mode,i,s)) for s in (data,v1))
                check(a==b,"spelling")
                counts[formats(a,i)]+=2
                counts[mode+"_emissions"]+=2
    plan=(exp/"hia_register_x64/saturate.reg").read_bytes()
    header=b"HIAREG01 2 flow_saturate\n"
    for i,name in enumerate(helpers["BACKENDS"]["reg"]):
        got=invoke(request("reg",i,plan),not name)
        if not name:
            continue
        counts[formats(got,i,leaf=True)]+=1
        counts["reg_emissions"]+=1
        if i<=1:
            receipt=invoke(request("check",i,header+got))
            check(receipt[:8]==b"HIAOKR01" and receipt[64:]==got,"receipt")
            counts["receipts"]+=1
            invoke(request("check",1-i,header+got),True)
            invoke(request("check",i,b"HIAREG01 1 other\n"+got),True)
    for data in (b"",b"targets ",b"help!",b"spec nonexistent",b"find ",b"unknown",
                 b"flow\n"+demo,b"flow unknown\n"+demo,b"flow "+targets[0].encode()+b"\n",
                 request("flow",0,b"incomplete"),request("flow",0,corpus["buffer"][0]),
                 request("buffer",0,demo),request("rollback",1,demo),
                 request("mutable",5,corpus["buffer"][0]),
                 request("rollback",5,corpus["buffer"][0]),request("check",5,header+got)):
        invoke(data,True)
    check(dict(counts)==ref["counts"],counts)
    check(ledger.hexdigest()==ref["request_ledger"],ledger.hexdigest())
    return dict(sha256=ARM,bytes=binary.stat().st_size,counts=counts,
                raw_ledger=actual.hexdigest(),normalized_ledger=ledger.hexdigest(),
                normalized_only="host in two targets responses",executes_objects=False,
                historical_reference=X86,live_x86_64=bool(x86),device_run=False)


if __name__=="__main__":
    paths=[Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
    if len(paths)==3:
        # The previous HIA tool may produce a non-executable, read-only file.
        with tempfile.TemporaryDirectory() as tmp:
            ref=Path(tmp)/"cross-x64"
            ref.write_bytes(pinned(paths[2],X86))
            ref.chmod(0o500)
            report=replay(*paths[:2],ref)
    else:
        report=replay(*paths)
    print(json.dumps(report,sort_keys=True,indent=2))
