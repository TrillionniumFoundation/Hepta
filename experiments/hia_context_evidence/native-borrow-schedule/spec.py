"""Canonical request, mathematical oracle, QF_BV specification and solver replay."""
from itertools import product
from collections import Counter
from hashlib import sha256
from pathlib import Path
import cvc5
import z3 as z
from profile_v5 import digest,require,bundle
from project import PARAMETERS

MAX = (1<<64)-1
LIMIT = 1<<20
READ,WRITE = 31,255


def descriptor(owner,size,flags):
    require(0<=owner<1<<32 and 0<=size<1<<24 and 0<=flags<256,"descriptor field")
    return owner<<32 | flags<<24 | size


def expected(owner,capacity,a_start,a_descriptor,b_start,b_descriptor):
    if owner<=0 or owner>=1<<32:
        return 0
    scopes=[]
    for start,word in ((a_start,a_descriptor),(b_start,b_descriptor)):
        n,flags,ident = word%(1<<24),(word>>24)%256,word>>32
        if ident!=owner or flags not in (READ,WRITE) or n>LIMIT or start+n>capacity:
            return 0
        scopes.append((start,start+n,flags==WRITE))
    (x,y,w),(s,t,v) = scopes
    return 2 if (w or v) and max(x,s)<min(y,t) else 1


def corpus():
    def sample(x,n,y,m,*,cap=8,owner=1,id_a=1,id_b=1,fa=WRITE,fb=READ):
        return (owner,cap,x,descriptor(id_a,n,fa),y,descriptor(id_b,m,fb))
    for x,n,y,m,fa,fb in product(range(5),range(5),range(5),range(5),(READ,WRITE),(READ,WRITE)):
        yield "small",sample(x,n,y,m,cap=3,fa=fa,fb=fb)
    for bits in range(256):
        yield "permission_a",sample(1,3,0,2,fa=bits)
        yield "permission_b",sample(0,4,1,2,fb=bits)
    for owner,ident in ((0,0),(MAX,1),(2**32+1,1),(1,2),(1,0),(2**32-1,2**32-1)):
        yield "identity",sample(0,2,2,2,owner=owner,id_a=ident,id_b=ident)
    for n,cap in product((0,1,2,4096,LIMIT-1,LIMIT,LIMIT+1,2**24-1),(0,1,LIMIT,MAX-1,MAX)):
        for offset in sorted({0,cap,MAX,max(0,cap-n),max(0,cap-n+1) if n else cap}):
            yield "high",sample(offset,n,0,0,cap=cap)
            yield "high",sample(0,1,offset,n,cap=cap)
    yield "distinct_owners",sample(1,3,0,2,id_a=2)
    yield "distinct_owners",sample(1,3,0,2,id_b=2)


def examples(program):
    from hepta.hia_program_runtime import execute_program
    counts,groups,h=Counter(),Counter(),sha256()
    for name,words in corpus():
        result=expected(*words)
        r=execute_program(program,"borrow_pair",words,max_steps=64,max_heap_bytes=0)
        require(r["status"]=="returned" and r["values"]==[result] and r["steps"]==63 and
                r["program_sha256"]==program.sha256 and not any(r["resources"].values()),"Core VM")
        counts[str(result)] += 1
        groups[name] += 1
        h.update(bundle([name,words,result]))
    return dict(cases=sum(counts.values()),outcomes=dict(counts),groups=dict(groups),transcript_sha256=h.hexdigest())


def extract(word,high,low):
    return z.Extract(high,low,word)


def wide(word):
    return z.ZeroExt(65-word.size(),word)


def request(words):
    owner,cap,x,desc,y,other = words
    def view(start,packed):
        # Treat validity bits individually. The top two rights bits must agree
        # with the requested access mode. No masking or integer wrap in bounds.
        size=z.ZeroExt(40,extract(packed,23,0))
        mutable=extract(packed,29,29)==1
        end=wide(start)+wide(size)
        authorized=z.And(*[extract(packed,k,k)==1 for k in range(24,29)],
                          *[(extract(packed,k,k)==1)==mutable for k in (30,31)])
        valid=z.And(z.ZeroExt(32,extract(packed,63,32))==owner,authorized,
                    z.ULE(size,LIMIT),z.ULE(end,wide(cap)))
        return size,mutable,(wide(start),end),valid
    n,w,(s,t),va=view(x,desc)
    m,v,(u,h),vb=view(y,other)
    valid=z.And(owner!=0,va,vb)
    overlap=z.ULT(z.If(z.UGT(s,u),s,u),z.If(z.ULT(t,h),t,h))
    unsafe=z.And(z.Or(w,v),overlap)
    outcome=z.If(valid,z.If(unsafe,z.BitVecVal(2,64),z.BitVecVal(1,64)),z.BitVecVal(0,64))
    return outcome,valid,unsafe,n,m,w,v


def dual(label,violation,want="unsat"):
    # Freeze the same single-assertion QF_BV file for two independent parsers.
    original=z.Solver(ctx=violation.ctx)
    original.add(violation)
    script="(set-logic QF_BV)\n"+original.sexpr()+"\n(check-sat)\n"
    fresh=z.Solver(ctx=z.Context())
    fresh.set(timeout=15000)
    fresh.from_string(script)
    require(len(fresh.assertions())==1 and str(fresh.check())==want,label+" Z3")
    s=cvc5.Solver()
    s.setOption("tlimit-per","15000")
    parser=cvc5.InputParser(s)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,label+".smt2")
    names = []
    while True:
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        name=cmd.getCommandName()
        require(name in ("set-logic","declare-fun","assert","check-sat"),"SMT vocabulary")
        answer=cmd.invoke(s,parser.getSymbolManager()).strip()
        require(answer==(want if name=="check-sat" else ""),label+" cvc5 "+answer)
        names.append(name)
    require(names==["set-logic",*(["declare-fun"]*(len(names)-3)),"assert","check-sat"]
            and len(s.getAssertions())==1,"complete solver replay")
    return dict(name=label,z3=want,cvc5=want,query_sha256=digest(script.encode()),smt2=script)


def obligations(program,ops,meta):
    from project import core,machine
    xs = [z.BitVec(k,64) for k in PARAMETERS]
    src=core(program,xs)
    actual,trace=machine(meta,ops,xs)
    goal,valid,unsafe,n,m,w,v=request(xs)
    swapped=xs[:2]+xs[4:]+xs[2:4]
    rows=[]
    def check(label,term,want="unsat"):
        rows.append(dual(label,term,want))
    check("canonical_core_matches_descriptor_contract",src!=goal)
    check("linked_rax_matches_contract",actual!=goal)
    check("linked_rax_matches_core",actual!=src)
    check("swap_symmetry",goal!=request(swapped)[0])
    for state in range(3):
        check("witness_result_"+str(state),actual==state,"sat")
    check("reject_reserved_permissions",z.And(extract(xs[3],31,24)==63,actual!=0))
    check("reject_mismatched_allocation",z.And(extract(xs[3],63,32)!=extract(xs[5],63,32),actual!=0))
    check("reject_address_wrap",z.And(z.ULT(xs[2]+n,xs[2]),actual!=0))
    check("empty_view_is_not_a_collision",z.And(valid,n==0,actual!=1))
    check("negative_touch_is_conflict",z.And(valid,w,n!=0,m!=0,xs[2]+n==xs[4],actual==1),"sat")
    check("negative_different_starts_never_alias",z.And(valid,w,xs[2]!=xs[4],actual==2),"sat")
    check("negative_readers_require_exclusion",z.And(valid,z.Not(w),z.Not(v),xs[2]==xs[4],
                                                       n!=0,m!=0,actual==1),"sat")
    return trace,rows
