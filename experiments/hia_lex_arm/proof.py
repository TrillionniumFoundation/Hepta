"""Compositional split and row-store arithmetic. The formal model is deliberately local."""
from argparse import ArgumentParser
from pathlib import Path
import json
import tempfile
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from setup_lex import CORE,LIMIT,program,snapshot,digest,require

S,NAME,DIGIT,STRING,ESCAPE,BAD=range(6)
word=lambda n:z.BitVecVal(n,64)
u8=lambda n:z.BitVecVal(n,8)
bit=lambda b:z.If(b,word(1),word(0))
MAX=LIMIT//12


def prove(key,pre,*claims,logic="QF_BV"):
    solver=z.SolverFor(logic)
    solver.set(timeout=60000)
    solver.add(pre)
    require(solver.check()==z.sat,"empty premise: "+key)
    solver.add(z.Not(z.And(*claims)))
    query=solver.to_smt2()
    outcome=solver.check()
    if outcome!=z.unsat:
        detail=solver.model() if outcome==z.sat else solver.reason_unknown()
        raise ValueError(f"{key}: {outcome} {detail}")
    return dict(case=key,logic=logic,claims=len(claims),premise="sat",disagreement="unsat",query_sha256=digest(query.encode()))


def among(ch,values):
    return z.Or(*(ch==i for i in values))


def predicates(ch):
    first=among(ch,b"_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    digit=z.ULT(ch-48,10)
    return {"space":among(ch,b" \n\r\t"),"name_first":first,"digit":digit,
            "name_continue":z.Or(first,digit,ch==46),"punct":among(ch,b"(){}[],:=>*-"),
            "escape":among(ch,b'"\\/bfnrt')}


def grounded(p):
    from hepta.hia_program_runtime import _Machine
    from lex_hia import classes
    machine=_Machine(p,1000000,0,None,64)
    count=0
    for x in range(256):
        for key,expr in predicates(u8(x)).items():
            value,=machine.invoke(machine.functions["ascii_"+key],[x])
            require(z.is_true(z.simplify(expr))==value,"different lexical predicate")
            count+=1
    table=classes(p)
    data=json.loads((HERE/"results/verified.json").read_bytes())
    require(p.sha256==CORE and digest(table)==data["hia"]["classes_sha256"],"different writer")
    return count


def step(state,x,begin,cursor):
    # The longest-prefix scanner can close a pending name or number
    # before this byte and also emit a punctuation token on this byte.
    q=predicates(x)
    name=z.And(state==NAME,q["name_continue"])
    digit=z.And(state==DIGIT,q["digit"])
    ends=z.Or(z.And(state==NAME,z.Not(name)),z.And(state==DIGIT,z.Not(digit)))
    start=z.Or(state==S,ends)
    close=z.And(state==STRING,x==34)
    quoted=z.And(state==STRING,x!=34,x!=92,z.UGE(x,32),z.ULE(x,126))
    escaped=z.And(state==ESCAPE,q["escape"])
    status=z.If(z.Or(name,z.And(start,q["name_first"])),u8(NAME),
           z.If(z.Or(digit,z.And(start,q["digit"])),u8(DIGIT),
           z.If(z.Or(quoted,escaped,z.And(start,x==34)),u8(STRING),
           z.If(z.And(state==STRING,x==92),u8(ESCAPE),
           z.If(z.Or(close,z.And(start,z.Or(q["space"],q["punct"]))),u8(S),u8(BAD))))))
    new_begin=z.If(start,cursor,begin)
    previous=z.If(ends,state,u8(0))
    current=z.If(close,u8(3),z.If(z.And(start,q["punct"]),x+128,u8(0)))
    return dict(state=status,begin=new_begin,previous=previous,current=current,
                span0=(begin,cursor),span1=(new_begin,cursor+1),boundary=start)


def concatenation():
    state,x=z.BitVecs("state byte",8)
    base,begin,i=z.BitVecs("base begin cursor",64)
    valid=z.And(z.ULE(state,ESCAPE),z.ULE(begin,i),z.ULT(i,LIMIT),z.ULE(base,LIMIT-1-i))
    here=step(state,x,begin,i)
    global_=step(state,x,base+begin,base+i)
    start=step(u8(S),x,i,i)
    fresh=step(u8(S),x,word(0),word(0))
    lf=step(state,u8(10),begin,i)
    at_end=z.Or(state==NAME,state==DIGIT)
    checks=[prove("LF closes all live tokens",valid,
        (lf["state"]!=BAD)==z.ULE(state,DIGIT),
        z.Implies(lf["state"]!=BAD,z.And(lf["state"]==S,lf["current"]==0,
                   lf["previous"]==z.If(at_end,state,u8(0))))),
      prove("translation of the cursor and pending start",valid,
        here["state"]==global_["state"],base+here["begin"]==global_["begin"],
        here["previous"]==global_["previous"],here["current"]==global_["current"],
        *(base+a==b for k in ("span0","span1") for a,b in zip(here[k],global_[k],strict=True))),
      prove("EOF finalization plus fresh lookahead at a true token boundary",
        z.And(valid,here["boundary"]),z.ULE(state,DIGIT),here["previous"]==z.If(at_end,state,u8(0)),
        here["state"]==start["state"],here["current"]==start["current"],
        here["begin"]==start["begin"],start["previous"]==0,
        start["state"]==fresh["state"],start["current"]==fresh["current"],
        start["begin"]==i+fresh["begin"]),
      prove("row count plus one possible pending token increases by at most one per byte",
        z.And(valid,here["state"]!=BAD),
        z.ULE(bit(here["previous"]!=0)+bit(here["current"]!=0)+bit(here["state"]!=S),
              bit(state!=S)+1))]
    return checks


def capacity():
    # Prove the tight mathematical bounds first. Every address *offset*
    # calculation here is then exact even in the runner's 32-bit domain.
    n,base,width,total,count,row,a,b=z.Ints("n off width total count row begin end")
    pre=z.And(n>=0,n<=LIMIT,base>=0,base<=n,width>0,width<=n-base,total>=0,total<=base,
              count>=0,count<=width,z.Or(width<=MAX,count<=MAX))
    cap=z.If(width<=MAX,12*width,LIMIT)
    q=z.BitVec("num_rows",64)
    return [
      prove("retry span stays in the original workspace",pre,total+count<=base+width,
            cap<=LIMIT,12*count<=cap,12*total+cap<=12*n,
            12*n<2**32,base+width>base,base+width<=n,logic="QF_LIA"),
      prove("12 byte store and 32 bit rebase",z.And(pre,row>=0,row<count,a>=0,a<b,b<=width),
            12*row+12<=cap,12*row+11<12*count,base+a<base+b,
            base+b<=n,base+b<2**32,base+a>=0,logic="QF_LIA"),
      prove("packed result and 12 byte stride are exact",z.ULE(q,LIMIT),
            z.UGT(word(0xffffffff),q),z.UGT(word(0xfffffffe),word(MAX)),
            z.ZeroExt(32,z.Extract(31,0,12*q))==12*q,
            z.ULE(12*q,LIMIT)==z.ULE(q,MAX)),
    ]


def ranges():
    p,n,q,c=z.BitVecs("read_ptr read_size write_ptr write_size",64)
    def check(a,b,addcarry):
        overflow=z.ULT(a+b,a) if addcarry else z.UGT(a,~b)
        return z.If(z.UGT(b,LIMIT),u8(1),z.If(b==0,u8(0),z.If(a==0,u8(2),z.If(overflow,u8(3),u8(0)))))
    def abi(direct):
        left=check(p,n,direct)
        right=check(q,c,direct)
        if direct:
            alias=z.And(n!=0,c!=0,z.UGT(p+n,q),z.UGT(q+c,p))
        else:
            alias=z.And(n!=0,c!=0,z.Or(z.And(z.ULE(p,q),z.ULT(q-p,n)),z.And(z.ULT(q,p),z.ULT(p-q,c))))
        return z.If(left!=0,left,z.If(right!=0,right,z.If(alias,u8(4),u8(0))))
    return [prove("address and exclusive output overlap routing",True,abi(True)==abi(False))]


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--hepta",type=Path,default=HERE.parents[1])
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        snapshot(Path(tmp))
        p,_=program(args.hepta)
        print(json.dumps(dict(core=CORE,vm_predicates=grounded(p),solver=z.get_version_string(),
              checks=concatenation()+capacity()+ranges()),indent=2,sort_keys=True))
