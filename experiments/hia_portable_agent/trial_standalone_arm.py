"""Rebuild and verify every standalone ELF before allowing the fixed QEMU observations."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import standalone_arm_loop as cli
from standalone_arm_loop import arm,loop,advisor
from check_loop import base,pin,fixed,need
from choose_loop import wire
from trial_core_loop import business
from typed_linux import sealed,QEMU


def exercise(qemu,programs,table,work,full):
    need(pin(qemu)==QEMU and len(table)==1572864 and pin(table)==cli.TABLE,"fixed observation inputs")
    rows=cli.ledger()
    need(len(programs)==len(rows) and
         all(pin(image)==row[1] for image,row in zip(programs,rows,strict=True)),
         "all reviewed executables required")
    counts=Counter()
    answers=[]
    seen=set()
    with sealed(qemu) as (qfd,tool):
        for (idx,digest,answer),image in zip(rows,programs,strict=True):
            p,w,m,*_=arm.records()[idx]
            context=w,m,(len(p)+1)//2
            with sealed(image) as (fd,path):
                def run(data,code,expected):
                    task=subprocess.run([tool,path],input=data,pass_fds=(qfd,fd),cwd=work,
                                        capture_output=True,timeout=20,env={"PATH":"","LC_ALL":"C"})
                    need(task.returncode==code and task.stdout==expected and not task.stderr,
                         f"QEMU index={idx} bytes={len(data)} status={task.returncode} "
                         f"reply={task.stdout[:16].hex()} stderr={task.stderr[:160]!r}")
                    counts[len(data)]+=1
                    return task.stdout
                result=run(table,0,pack("<Q",int(answer)))
                answers.append([idx,digest,result.hex()])
                run(b"",2,b"")
                if full or context not in seen:
                    for bad in (b"\0",table[:-8],table[:-1],table+b"\0",table+bytes(48)):
                        run(bad,2,b"")
                seen.add(context)
    need(len(seen)==20 and len(answers)==248 and
         sum(counts.values())==(1736 if full else 596),"QEMU coverage")
    return dict(emulator=QEMU,valid_table_calls=len(answers),rows_read=len(answers)*base.N,
                invalid_table_calls=sum(counts.values())-len(answers),full_io=full,
                calls_by_input_bytes={str(k):v for k,v in counts.items()},
                ordered_results_sha256=pin(wire(answers)),physical_device=False)


def run(compiler,work,qemu=None,full=False):
    program=cli.build_program(compiler,work)
    _,companion=arm.build_programs(compiler,work)
    table=base.data()
    images=[]
    proofs=[]
    manifest=[]
    invalid=Counter()
    native=Counter()
    contexts=set()
    def malformed(data,label):
        loop.invoke(program,data,work,invalid=True)
        native[label]+=1
    def reject(label,reason,call,*args):
        try:
            call(*args)
        except ValueError as error:
            need(str(error)==reason,"unexpected refusal "+label+" "+str(error))
            invalid[label]+=1
        else:
            raise ValueError("accepted "+label)
    for i,w,p in base.TRIPLES:
        _,core=business(p,w)
        checksums=base.expected(p,w,table)
        for m,mode in enumerate(base.MODES):
            profile=core,w,p,mode
            result,obj,image=cli.build(program,companion,*profile,work)
            checked=result["object_binding"]
            idx=checked["index"]
            text=obj[64:64+checked["text_bytes"]]
            need(image[512:512+len(text)]==text and pin(text)==checked["text_sha256"],
                 "actual function bytes")
            proofs.append(pin(wire(result)))
            images.append(image)
            manifest.append([idx,pin(image),str(checksums[m])])
            def flip(offset):
                return image[:offset]+bytes([image[offset]^1])+image[offset+1:]
            for label,offset in (("entry",24),("code_flags",68),("rw_flags",124),("stack_flags",180),
                                 ("read_syscall",256+24),("call_target",256+84),("body",512),
                                 ("padding",2048),("private_data",65536)):
                reject(label,"standalone ELF, entry and payload",cli.check_image,flip(offset),text,idx)
            for label,bad in (("mutable",bytearray(image)),("truncate",image[:-1]),("trailing",image+b"\0")):
                reject(label,"standalone immutable extent",cli.check_image,bad,text,idx)
            reject("wrong_selection","strategy outside frozen policy",cli.bind,*profile,
                   "serial" if checked["strategy"]=="split" else "split",obj,image)
            request=advisor.query(*profile)
            for bit in (0,1):
                malformed(request[:2]+bytes([bit])+request[3:],"preset")
            shape=w,mode,request[3]
            if shape not in contexts:
                contexts.add(shape)
                for j in range(18):
                    malformed(request[:j]+bytes([request[j]^128])+request[j+1:],"field")
                for bad in (b"",request[:-1],request+b"\0"):
                    malformed(bad,"length")
    need(len(images)==len(set(proofs))==248 and len(contexts)==20 and
         sum(native.values())==916 and sum(invalid.values())==3224 and
         pin(wire(manifest))==cli.LEDGER and pin(table.tobytes())==cli.TABLE,"complete standalone matrix")
    observed=exercise(qemu,images,table.tobytes(),work,full) if qemu is not None else None
    return dict(schema="hepta.hia.aarch64-standalone-trial.v1",driver=pin(Path(__file__).read_bytes()),
                verifier=pin((HERE/"standalone_arm_loop.py").read_bytes()),
                compiler=loop.COMPILER,source=cli.SOURCE,core=cli.CORE,canonical=cli.NORMALIZED,
                producer=pin(program),producer_bytes=len(program),companion=pin(companion),
                caller=cli.CALLER,static_program_bytes=cli.SIZE,images=len(images),inputs=cli.TABLE,
                manifest=cli.LEDGER,ordered_bindings_sha256=pin(wire(proofs)),reference=cli.V8,
                native_refusals=native,authority_refusals=invalid,qemu=observed,
                performance_measured=False,host_linker_used=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler",type=Path)
    parser.add_argument("--qemu",type=Path)
    parser.add_argument("--full-io",action="store_true",help="all six invalid lengths for every ELF")
    opts=parser.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 host")
    need(not opts.full_io or opts.qemu is not None,"--full-io requires --qemu")
    compiler=fixed(opts.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    emulator=fixed(opts.qemu.resolve(strict=True),QEMU,128<<20) if opts.qemu else None
    with TemporaryDirectory(prefix="hia-static-arm-") as root:
        result=run(compiler,Path(root),emulator,opts.full_io)
    sys.stdout.buffer.write(wire(result)+b"\n")
