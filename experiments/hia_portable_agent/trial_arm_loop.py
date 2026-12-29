"""Closed Linux AArch64 call probe for all 496 explicit loops and 248 frozen choices."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arm_loop as arm
from arm_loop import base,loop,core_loop,advisor
from check_loop import need,pin,fixed
from choose_loop import wire
from typed_linux import QEMU,sealed
from trial_core_loop import business

REFERENCE="3515f3a97ee1839354186c3515b329974a444602b629f1e041b736296862ad8f"
IMAGE="9353c370ac4aff4b06c731fecd6401faf1ce380ebab9747ae24cee4dbb7575d3"
ANSWERS="3cd78c8772046cf2caf9bcd5959301a4ae36fb03931641dd52f972f6281e7d1d"
TABLE="82beeb71bb2558609b1367307e9cb0e9d4c8241ffc7669832fd1295d28317401"
CALLER="af7ce850f5729b55085bfbeaa4f29f2a7451c34cf8a85fc9f6a12e799f88fcd3"


def launcher():
    # X19 advances from 0x400400 by 128 bytes per closed leaf. X20 is
    # the read-only table, X21 the result cursor, X22 the loop count and
    # X23 the SP snapshot. X0 starts at UINT64_MAX on every call.
    words=[0xd2a00813,0x91100273,0xd2a00a14,0xd2a00e15,0xd2803e16,0x910003f7]
    top=len(words)
    for j,count in enumerate((0,32767,32769,-1,32768)):
        load=0x92800002 if count<0 else 0xd2800002|(count<<5)
        words.extend((0x92800000,0xaa1403e1,load,0xd63f0260,0x910003e9,0xeb17013f))
        # BLR X19 then compare SP with the saved value after each call.
        words.extend((0x54000001|((60-len(words))<<5),0xf90002a0|(j<<10)))
    words.extend((0x91020273,0x9100a2b5,0xf10006d6))
    words.append(0x54000001|(((top-len(words))&0x7ffff)<<5))
    # write(1,0x700000,19840) and exit(0), exit(9) on any discrepancy.
    words.extend((0xd2800020,0xd2a00e01,0xd289b002,0xd2800808,0xd4000001,0xd289b018,
                  0xeb18001f,0x54000061,0xd2800000,0x14000002,
                  0xd2800120,0xd2800ba8,0xd4000001,0xd4200000))
    code=pack("<64I",*words)
    need(pin(code)==CALLER,"fixed AAPCS64 caller")
    return code


def probe(texts,table):
    need(len(texts)==496 and len(table)==0x180000 and pin(table)==TABLE,"fixed table and slots")
    def segment(kind,flags,off,addr,n,align=65536):
        return pack("<IIQQQQQQ",kind,flags,off,addr,addr,n,n,align)
    header=pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",2,183,1,0x400140,
                64,0,0,64,56,4,0,0,0)
    header+=segment(1,5,0,0x400000,1024+128*496)
    header+=segment(1,4,65536,0x500000,len(table))
    header+=segment(1,6,0x190000,0x700000,40*496)
    header+=segment(0x6474e551,6,0,0,0,16)
    image=bytearray(0x190000+40*496)
    image[:len(header)]=header
    caller=launcher()
    image[320:320+len(caller)]=caller
    for i,text in enumerate(texts):
        pos=1024+128*i
        need(0<len(text)<=128 and len(text)%4==0 and pin(text)==arm.records()[i][5],
             "checked A64 function slot")
        image[pos:pos+len(text)]=text
    image[65536:65536+len(table)]=table
    result=bytes(image)
    need(pin(result)==IMAGE,"complete static ARM probe identity")
    return result


def execute(qemu,image,answers,work):
    need(type(image) is bytes and pin(image)==IMAGE and pin(answers)==ANSWERS and
         type(qemu) is bytes and pin(qemu)==QEMU,"only the fixed probe and emulator")
    with sealed(qemu) as (qfd,tool), sealed(image) as (fd,path):
        p=subprocess.run([tool,path],pass_fds=(qfd,fd),cwd=work,stdin=subprocess.DEVNULL,
                         capture_output=True,timeout=30,env={"PATH":"","LC_ALL":"C"})
    need(p.returncode==0 and not p.stderr and p.stdout==answers,
         f"QEMU status={p.returncode} returned={len(p.stdout)} stderr={p.stderr[:120]!r}")
    return dict(emulator=QEMU,returned_bytes=len(p.stdout),result_sha256=pin(p.stdout),
                aapcs64_calls=2480,valid_calls=496,invalid_count_returns=1984,
                sp_comparisons=2480,physical_arm=False)


def run(compiler,work,qemu=None):
    evidence=json.loads(fixed(HERE/"arm-loop-v8.json",REFERENCE,65536))
    need(evidence["object_index_sha256"]==arm.INDEX and evidence["table_sha256"]==TABLE and
         evidence["caller_sha256"]==CALLER and evidence["probe_sha256"]==IMAGE and
         evidence["result_sha256"]==ANSWERS,"independent V8 locks")
    explicit,frozen=arm.build_programs(compiler,work)
    inputs=base.data()
    expected=bytearray()
    texts=[]
    selected=[]
    records=[]
    proofs=[]
    controls=[]
    contexts=set()
    negative=Counter()
    invalid=Counter()

    def malformed(tool,raw,reason):
        loop.invoke(tool,raw,work,invalid=True)
        negative[reason]+=1

    def refuse(label,reason,fn,*args,**kwargs):
        try:
            fn(*args,**kwargs)
        except ValueError as e:
            need(str(e)==reason,label+" unexpected refusal "+str(e))
            invalid[label]+=1
        else:
            raise ValueError("accepted "+label)

    for i,width,plan in base.TRIPLES:
        _,core=business(plan,width)
        checksums=base.expected(plan,width,inputs)
        for m,mode in enumerate(base.MODES):
            args=(core,width,plan,mode)
            request=advisor.query(*args)
            selected_proof,chosen=arm.build(frozen,*args,work)
            selected.append(selected_proof["index"])
            malformed(explicit,request,"missing_strategy")
            for strategy in loop.STRATEGIES:
                choice=core_loop.request(*args,strategy)
                malformed(frozen,choice,"preset_strategy")
                proof,obj=arm.build(explicit,*args,work,strategy=strategy)
                s=loop.STRATEGIES.index(strategy)
                need(proof["index"]==len(records),"ordered records")
                n=proof["text_bytes"]
                text=obj[64:64+n]
                texts.append(text)
                records.append([plan,width,m,s,pin(obj),pin(text),n])
                proofs.append(proof["step_unsat"])
                expected.extend(pack("<5Q",0,0,0,0,checksums[m]))
                closed=(*args,strategy)
                if strategy==selected_proof["strategy"]:
                    need(obj==chosen and proof["step_unsat"]==selected_proof["step_unsat"],
                         "frozen object identity")
                else:
                    refuse("unselected","strategy outside frozen policy",arm.bind,*closed,obj,frozen=True)
                for label,off in (("metadata",1),("text",64)):
                    damaged=obj[:off]+bytes([obj[off]^1])+obj[off+1:]
                    refuse(label,"A64 whole object",arm.bind,*closed,damaged)
                refuse("strategy","A64 whole object",arm.bind,*args,loop.STRATEGIES[1-s],obj)
                refuse("mode","A64 whole object",arm.bind,core,width,plan,base.MODES[1-m],strategy,obj)
                at=proof["branch_word"]*4
                bad=text[:at]+bytes([text[at]^32])+text[at+1:]
                refuse("branch","A64 one exact backward B.NE",arm.decode,
                       bad,width,(len(plan)+1)//2,mode,strategy)
                # Flip ADD <-> SUB in the final signed operation. No mutant is executed.
                pos=n-(8 if mode=="stream" and strategy=="split" else 20)+3
                mutated=text[:pos]+bytes([text[pos]^64])+text[pos+1:]
                try:
                    arm.transition(plan,width,mode,strategy,mutated)
                except ValueError as e:
                    tag="counterexample a64_loop_step "
                    need(str(e).startswith(tag),"expected arithmetic SAT")
                    controls.append([pos,json.loads(str(e)[len(tag):])])
                else:
                    raise ValueError("accepted arithmetic mutation")
            key=width,mode,request[3]
            if key not in contexts:
                contexts.add(key)
                for tool,good in ((explicit,choice),(frozen,request)):
                    for j in range(18):
                        malformed(tool,good[:j]+bytes([good[j]^128])+good[j+1:],"invalid_field")
                    for bad in (b"",good[:-1],good+b"\0"):
                        malformed(tool,bad,"length")

    need(len(records)==len(proofs)==len(controls)==496 and arm.bounds.cache_info().currsize==10 and
         len(contexts)==20 and len(selected)==248 and sum(negative.values())==1584 and
         sum(invalid.values())==2728,"coverage")
    need(pin(wire(records))==arm.INDEX and pin(wire(selected))==evidence["policy_indices_sha256"] and
         pin(expected)==ANSWERS,"complete native and reference agreement")
    image=probe(texts,inputs.tobytes())
    observed=None if qemu is None else execute(qemu,image,bytes(expected),work)
    return dict(schema="hepta.hia.arm-loop-native.v1",driver=pin(Path(__file__).read_bytes()),
                binder=pin((HERE/"arm_loop.py").read_bytes()),compiler=loop.COMPILER,inputs=arm.SOURCES,
                policy_sha256=advisor.POLICY,training_target="x86_64-linux-gnu",
                rows_per_call=base.N,records_sha256=arm.INDEX,selected_indices=pin(wire(selected)),
                profiles=124,objects=len(records),frozen_matches=len(selected),solver=arm.z.get_version_string(),
                step_unsat=len(proofs),step_queries_sha256=pin(wire(proofs)),
                address_queries=[arm.bounds(w,n) for w in (32,64) for n in range(2,7)],
                arithmetic_sat=len(controls),witnesses_sha256=pin(wire(controls)),
                native_refusals=negative,authority_refusals=invalid,
                table=TABLE,caller=CALLER,probe=IMAGE,probe_bytes=len(image),answers=ANSWERS,
                qemu=observed,measured_performance=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--qemu",type=Path)
    cfg=cli.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","native Linux x86-64")
    compiler=fixed(cfg.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    emulator=fixed(cfg.qemu.resolve(strict=True),QEMU,128<<20) if cfg.qemu else None
    with TemporaryDirectory(prefix="hia-arm-loops-") as wd:
        result=run(compiler,Path(wd),emulator)
    sys.stdout.buffer.write(wire(result)+b"\n")
