"""Structural guards and local writer transitions on the pinned decoded HIA text."""
from argparse import ArgumentParser
from base64 import b64decode
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from setup_lex import CORE,body,digest,require
from decode import decode


def resolve(rows,labels):
    names={addr:key for key,addr in labels.items()}
    out=[]
    for i,s in enumerate(rows):
        op=s.split()[0]
        if op in ("b","bl","cbz","adr") or op.startswith("b."):
            ins,disp=s.split("#")
            target=4*i+int(disp)
            require(target in names,"unexpected branch")
            s=ins+names[target]
        out.append(s)
    return out


def guards(rows,labels):
    code=resolve(rows,labels)
    for j,(base,size,end,next_label) in enumerate((("x0","x1","x4","input_ok"),("x2","x3","x5","output_ok"))):
        require(code[6*j:6*j+6]==[f"cmp {size}, #256, lsl #12","b.hi extent",f"cbz {size}, {next_label}",
                    f"cbz {base}, null",f"adds {end}, {base}, {size}","b.hs overflow"],"borrowed range guard")
    require(code[12:18]==["cbz x1, admitted","cbz x3, admitted","cmp x4, x2","b.ls admitted",
                          "cmp x5, x0","b.hi alias"],"mutable alias guard")
    require(code[18:26]==["stp x0, x1, [sp, #-48]!","stp x2, x3, [sp, #16]","str x30, [sp, #32]",
                  "bl counter","mov x4, x0","ldr x30, [sp, #32]","ldp x2, x3, [sp, #16]",
                  "ldp x0, x1, [sp], #48"],"call preservation")
    require(code[26:40]==["cmp x4, x1","b.hi invalid","mov x10, #12","mul x10, x4, x10",
           "cmp x3, x10","b.lo short","cbz x4, done","add x3, x2, x10","mov x5, #0","adr x9, classes"]+
           ["nop"]*4,"capacity routing")
    require(code[53:60]==["stp w7, w6, [x2]","str w5, [x2, #8]","add x2, x2, #12",
           "cmp x2, x3","b.lo next","mov x0, x4","ret"],"row advance")
    for key,value in (("invalid",0xffffffff),("short",0xfffffffe),("extent",1<<32),("null",2<<32),
                      ("overflow",3<<32),("alias",4<<32)):
        start=labels[key]//4
        shift=16 if value<1<<32 else 32
        require(code[start:start+3]==[f"mov x0, #{value&65535}",f"movk x0, #{value>>shift}, lsl #{shift}",
                                      "ret"],"wrong reject return")
    require(code[-1]=="brk #0","wrong trap")


def transition(rows,labels,table,edge,x,end):
    # One bounded scanner step. Stop on reaching the next state, emission,
    # or trap. The immutable source byte may only be read with cursor < n.
    regs={1:1 if end else 4,5:1,6:0,7:{"next":0,"name":1,"digit":2,"string":3}[edge]}
    targets={labels[s]//4:s for s in ("next","name","digit","string","emit","trap")}
    pc=labels[edge]//4
    reads=0
    a=b=None
    for tick in range(20):
        if tick and pc in targets:
            return targets[pc],regs[5],regs[6],regs[7],reads
        op,args=rows[pc].split(" ",1)
        fields=args.split(", ")
        def val(s):
            return int(s[1:]) if s.startswith("#") else regs[int(s[1:])]
        nxt=pc+1
        if op=="ldrb":
            if args=="w8, [x0, x5]":
                require(regs[5]<regs[1] and not reads,"unchecked or repeated byte read")
                reads+=1
                regs[8]=x
            else:
                require(args in ("w7, [x9, x8]","w8, [x9, x8]"),"table address")
                regs[int(fields[0][1:])]=table[regs[8]]
        elif op=="cmp":
            a,b=map(val,fields)
        elif op.startswith("b") or op=="cbz":
            taken=(val(fields[0])==0) if op=="cbz" else {
                "b":True,"b.eq":a==b,"b.ne":a!=b,"b.hs":a>=b}[op]
            if taken:
                nxt=pc+val(fields[-1])//4
        else:
            dst=int(fields[0][1:])
            require(dst in (5,6,7,8),"unexpected register")
            left=val(fields[1])
            val0={"add":lambda:left+val(fields[2]),"sub":lambda:left-val(fields[2]),
                  "mov":lambda:left}[op]()
            regs[dst]=val0 & ((1<<64)-1)
        pc=nxt
    raise ValueError("unrecognized scanner loop")


def scanner(rows,labels,table):
    guards(rows,labels)
    n=0
    for x,cls in enumerate(table):
        require(transition(rows,labels,table,"next",x,False)==
                ({0:"next",1:"name",2:"digit",4:"string"}.get(cls,"emit"),2,1,3 if cls==4 else cls,1),
                "wrong starter")
        for key,kind,more in (("name",1,cls in (1,2,3)),("digit",2,48<=x<=57)):
            expected=(key if more else "emit",1+more,0,kind,1)
            require(transition(rows,labels,table,key,x,False)==expected,"wrong continuation")
        require(transition(rows,labels,table,"string",x,False)==
                ("emit" if x==34 else "string",2+(x==92),0,3,1),"wrong string step")
        n+=4
    for state,expected in (("next","trap"),("string","trap"),("digit","emit"),("name","emit")):
        result=transition(rows,labels,table,state,0,True)
        require(result[0]==expected and result[4]==0,"wrong end guard")
        n+=1
    return n


def audit(raw):
    ref=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==ref["objects_sha256"],"wrong lexical manifest")
    record=json.loads(raw)["objects"]["hia_lex"]
    code=body(b64decode(record["elf"],validate=True),"hia_lex")
    labels=record["plan"]["labels"]
    table=code[labels["classes"]:labels["counter"]]
    require(len(table)==256 and digest(table)==ref["hia"]["classes_sha256"],"different predicates")
    require(digest(code[labels["counter"]:])==ref["hia"]["counter_sha256"],"different count")
    rows=list(decode(code[:labels["trap"]+4]))
    count=scanner(rows,labels,table)
    negatives=[]
    for i,change in ((17,"b.ls #344"),(31,"b.hi #240"),(54,"str w5, [x2, #12]"),
                     (65,"cmp x8, #2"),(73,"cmp x8, #9"),(84,"cmp x8, #91")):
        mutated=rows.copy()
        mutated[i]=change
        try:
            scanner(mutated,labels,table)
        except ValueError:
            negatives.append([i,rows[i],change])
        else:
            raise ValueError("mutation admitted")
    return dict(core=CORE,transitions=count,negative=negatives,text=digest(code),instructions=len(rows))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--objects",required=True,type=Path)
    print(json.dumps(audit(p.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
