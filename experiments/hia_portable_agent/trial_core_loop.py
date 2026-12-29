"""Cross-check actual v2 business programs, native HIA outputs and arithmetic mutants."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import choose_loop as choose
from choose_loop import wire
import core_loop as core_api
from core_loop import loop,need,pin


def business(plan,w):
    typ="u"+str(w)
    names=["field"+str(i) for i in range((len(plan)+1)//2)]
    params=",".join(name+":"+typ for name in names)
    lines=["hia-asm.v2 hepta.hia.program.v8 loop_input","exports(combine)",
           f"fn combine({params}) -> ({typ}) effects() entry(start)","block start(*)"]
    prev=names[0]
    for j,(op,name) in enumerate(zip(plan[1::2],names[1:],strict=True),1):
        kind="add" if op=="+" else "sub"
        dest="total"+str(j)
        lines.append(f"  {dest}:{typ} = int.{kind}.wrap({prev},{name})")
        prev=dest
    lines.extend(["  ret("+prev+")","end",""])
    raw="\n".join(lines).encode("ascii")
    core=loop.assemble_program(raw)
    canonical=loop.render_assembly(core).encode()
    need(loop.assemble_program(canonical).canonical_bytes==core.canonical_bytes,"Core round trip")
    return raw,core


def concrete(plan,width,mode,strategy,text,witness):
    # Replay an SMT witness with ordinary integers on the decoded operations.
    # The tail is also the invariant's projection of live partial sums.
    n=(len(plan)+1)//2
    need(len(witness)==2*n and all(type(x) is int and 0<=x<2**64 for x in witness),
         "witness domain")
    body,merge,tail,_=loop.decode(text,width,mode,strategy,n)
    mask=(1<<width)-1
    current={loop.BANK[i]:x&mask for i,x in enumerate(witness[:n])}
    row=[x&mask for x in witness[n:]]
    def fold():
        value=current[0]
        for op,r in tail:
            value+=current[r] if op==1 else -current[r]
        return value&mask
    v=fold()
    want=(v^row[0]) if mode=="chain" else (v+row[0])
    for op,x in zip(plan[1::2],row[1:],strict=True):
        want+=x if op=="+" else -x
    for op,r,off in body:
        x=row[off//8]
        if op==139:
            current[r]=x
        elif op==51:
            current[r]^=x
        else:
            current[r]=(current[r]+(x if op==3 else -x))&mask
    if merge:
        op,r=merge
        current[0]=(current[0]+(current[r] if op==1 else -current[r]))&mask
    return want&mask,fold()


def counterexample(plan,w,mode,strategy,text):
    n=(len(plan)+1)//2
    *_,footer=loop.decode(text,w,mode,strategy,n)
    # Serial final memory operation, split-chain merge or split-stream tail.
    offset=footer-3 if strategy=="serial" else footer-2 if mode=="chain" else len(text)-3
    need(text[offset] in ((3,43) if strategy=="serial" else (1,41)),"ADD/SUB form")
    bad=text[:offset]+bytes([text[offset]^0x28])+text[offset+1:]
    try:
        loop.transition(plan,w,mode,strategy,bad)
    except ValueError as error:
        prefix="counterexample loop_step "
        need(str(error).startswith(prefix),"expected SAT for changed operation")
        witness=json.loads(str(error)[len(prefix):])
    else:
        raise ValueError("mutated operation passed the proof")
    want,got=concrete(plan,w,mode,strategy,bad,witness)
    need(want!=got,"SAT replay")
    # The counterexample is also reachable from the true initial state.
    # N-1 zero rows leave it unchanged. The last row has one final operand.
    simple=[0]*(2*n)
    simple[0]=0x12345678 if mode=="chain" else 0
    simple[-1]=1
    expected,valid=concrete(plan,w,mode,strategy,text,simple)
    same,invalid=concrete(plan,w,mode,strategy,bad,simple)
    need(expected==valid==same and expected!=invalid,"reachable last-row divergence")
    return bad,dict(offset=offset,original=text[offset],changed=bad[offset],witness=witness,
                    expected=want,mutant=got,last_row_expected=expected,last_row_mutant=invalid)


def rebuild(compiler,cwd):
    tools=[]
    for path,src,dest in ((HERE/"fold_loop.hepta",loop.AUTHOR,loop.PRODUCER),
                          (HERE.parent/"hia_multi_leaf/native/link.hepta",loop.LINK_SRC,loop.LINKER)):
        raw=loop.fixed(path,src,131072)
        program=loop.invoke(compiler,raw,cwd)
        need(pin(program)==dest,"tool identity")
        tools.append(program)
    return tools


def run(compiler,cwd,report,policy):
    rows=report["records"]
    records=wire(rows)
    need(pin(records)==loop.CORPUS,"published ordered product identities")
    emit,link=rebuild(compiler,cwd)
    positive=[]
    rejected=Counter()
    controls=[]
    sources=[]
    chosen=[]
    def reject(category,expected,call,*args):
        try:
            call(*args)
        except ValueError as exc:
            need(str(exc)==expected,category+" wrong refusal: "+str(exc))
            rejected[category]+=1
        else:
            raise ValueError(category+" not rejected")
    for i,w,plan in loop.base.TRIPLES:
        raw,core=business(plan,w)
        sources.append([plan,w,pin(raw),core.sha256])
        other=plan[0]+("+" if plan[1]=="-" else "-")+plan[2:]
        reject("width","typed ABI mismatch",core_api.request,core,96-w,plan,"stream","split")
        reject("sign","ordered fold does not match Core",core_api.request,core,w,other,"stream","serial")
        for mode in loop.base.MODES:
            decision=choose.recommend(core,w,plan,mode,policy,rows)
            for strategy in loop.STRATEGIES:
                key=(core,w,plan,mode,strategy)
                packet=core_api.request(*key)
                obj=loop.invoke(emit,packet,cwd)
                lib=loop.invoke(link,obj,cwd)
                checked=core_api.bind(*key,records,obj,lib)
                j=checked["record_index"]
                need(j==len(positive) and checked["step_unsat"]==report["step_digests"][j],
                     "complete ordered step proof")
                positive.append(pin(wire(checked)))
                if decision["strategy"]==strategy:
                    fields=("plan","width","mode","strategy","core_sha256","packet","object_sha256",
                            "image_sha256","text_sha256","text_bytes")
                    need(all(decision[x]==checked[x] for x in fields),"selector and binder disagree")
                    chosen.append(j)
                text=lib[4096:4096+checked["text_bytes"]]
                bad,control=counterexample(plan,w,mode,strategy,text)
                controls.append(control)
                reject("header_object","whole-file identity",core_api.bind,*key,records,b"\x00"+obj[1:],lib)
                reject("header_image","whole-file identity",core_api.bind,*key,records,obj,b"\x00"+lib[1:])
                damaged=lib[:4096]+bad+lib[4096+len(bad):]
                reject("arithmetic","whole-file identity",core_api.bind,*key,records,obj,damaged)
                reject("mode","whole-file identity",core_api.bind,core,w,plan,
                       "chain" if mode=="stream" else "stream",strategy,records,obj,lib)
                reject("strategy","whole-file identity",core_api.bind,core,w,plan,mode,
                       "serial" if strategy=="split" else "split",records,obj,lib)
                reject("index","unrecognized loop product index",core_api.bind,*key,records+b" ",obj,lib)
    need(len(set(positive))==len(controls)==496 and len(set(chosen))==248
         and len(sources)==124 and sum(rejected.values())==3224,"matrix size")
    return dict(schema="hepta.hia.x86-loop-core-trial.v1",driver=pin(Path(__file__).read_bytes()),
                checker=pin((HERE/"core_loop.py").read_bytes()),compiler=loop.COMPILER,
                producers=[pin(emit),pin(link)],core_sources=len(sources),
                core_sources_sha256=pin(wire(sources)),ordered_records_sha256=pin(records),
                supplied_checks=len(positive),supplied_checks_sha256=pin(wire(positive)),
                policy_sha256=pin(wire(policy)+b"\n"),policy_bindings=len(chosen),
                policy_indices_sha256=pin(wire(chosen)),refusals=rejected,
                arithmetic_sat=len(controls),concrete_replays=len(controls),reachable_cases=len(controls),
                controls_sha256=pin(wire(controls)),examples=controls[:4],
                executed_only="identity-pinned compiler, HIA emitter and HIA linker",
                executed_payloads=False,executed_mutants=False)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("preflight",type=Path)
    cli.add_argument("policy",type=Path)
    args=cli.parse_args()
    report,_=choose.read(args.preflight)
    policy,_=choose.read(args.policy)
    compiler=loop.fixed(args.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-loop-proof-") as d:
        result=run(compiler,Path(d),report.get("checked",report),policy)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__=="__main__":
    main()
