from __future__ import annotations
from copy import deepcopy
from packet import wire

def p(name,t):return {"name":name,"type":t}
def ins(op,args=(),out=(),attrs=None):return {"op":op,"args":list(args),"out":[p(*x) for x in out],"attrs":{} if attrs is None else attrs}
def const(n,t,v):return ins("const",out=[(n,t)],attrs={"value":v})
def b(name,params,ops,term):return {"id":name,"params":[p(*x) for x in params],"ops":ops,"term":term}
def r(v):return {"op":"ret","values":[v]}
def j(target,*args):return {"op":"jump","target":target,"args":list(args)}
def edge(target,args):return {"target":target,"args":list(args)}
def br(cond,t,ta,f,fa):return {"op":"branch","cond":cond,"then":edge(t,ta),"else":edge(f,fa)}
def ext(prefix=""):return [(prefix+"s","readbuf"),(prefix+"o","mutbuf"),(prefix+"w","mutbuf")]
def doc(blocks):return {"schema":"hepta.hia.program.v9","module":"private_owned_local_candidate","functions":[{"name":"f0","params":[p(*x) for x in ext()],"returns":["u32"],"effects":["alloc","read","write","trap"],"entry":"entry","blocks":blocks}]}
def straight():
    return doc([b("entry",ext(),[const("len","usize",8),ins("buffer.new",["len"],[("own","buffer")]),ins("borrow.mut",["own"],[("v","mutbuf")]),const("off","usize",0),const("byte","u8",90),ins("buffer.store",["v","off","byte"]),ins("buffer.load",["v","off"],[("got","u8")]),ins("loan.end",["v"]),ins("owner.move",["own"],[("move","buffer")]),ins("owner.drop",["move"]),const("status","u32",0)],r("status"))])
def diamond():
    # Source-owned capability roots are renamed across every edge; second arm
    # passes its live view/owner into the reversed local block parameter order.
    entry=b("entry",ext(),[const("len","usize",8),ins("buffer.try_new",["len"],[("own","buffer"),("ok","bool")]),ins("borrow.mut",["own"],[("v","mutbuf")])],br("ok","left",["s","o","w","own","v"],"right",["s","o","w","v","own"]))
    left=b("left",ext("l")+[("lown","buffer"),("lview","mutbuf")],[],j("join","ls","lo","lw","lview","lown"))
    right=b("right",ext("r")+[("rview","mutbuf"),("rown","buffer")],[] ,j("join","rs","ro","rw","rview","rown"))
    join=b("join",ext("j")+[("jview","mutbuf"),("jown","buffer")],[ins("loan.end",["jview"]),ins("owner.move",["jown"],[("moved","buffer")]),ins("owner.drop",["moved"]),const("status","u32",0)],r("status"))
    return doc([entry,left,right,join])

def cases():
    out=[("new-move-drop-local-mut",straight(),True,"in-scope accepted"),
         ("try-new-CFG-both-arms-reversed-local-order",diamond(),True,"in-scope accepted")]
    def mutate(name,base,edit,expected=False,scope="original Core rejection"):
        d=deepcopy(base());edit(d["functions"][0]["blocks"]);out.append((name,d,expected,scope))
    mutate("drop-owner-while-loan-live",straight,lambda bs:bs[0]["ops"].insert(5,ins("owner.drop",["own"])))
    mutate("move-owner-while-loan-live",straight,lambda bs:bs[0]["ops"].insert(5,ins("owner.move",["own"],[("bad","buffer")])))
    mutate("use-consumed-loan",straight,lambda bs:bs[0]["ops"].insert(8,ins("buffer.load",["v","off"],[("bad","u8")])))
    mutate("use-consumed-owner",straight,lambda bs:bs[0]["ops"].insert(10,ins("owner.drop",["own"])))
    mutate("live-owner-return",straight,lambda bs:bs[0]["ops"].pop(9))
    mutate("read-view-write-denied",straight,lambda bs:bs[0]["ops"].__setitem__(2,ins("borrow.read",["own"],[("v","readbuf")])))
    mutate("external-caller-loan-end",straight,lambda bs:bs[0]["ops"].insert(0,ins("loan.end",["s"])))
    mutate("CFG-nonlocal-old-view-use",diamond,lambda bs:bs[3]["ops"].__setitem__(0,ins("loan.end",["v"])))
    def leaked_edge(bs):
        bs[1]["params"].pop();bs[0]["term"]["then"]["args"].pop();bs[1]["term"]["args"][3]="lown"
    mutate("CFG-drop-live-local-loan",diamond,leaked_edge)
    def dup_edge(bs):
        bs[1]["params"].append(p("dup","buffer"));bs[0]["term"]["then"]["args"].append("own")
    mutate("CFG-duplicate-owner",diamond,dup_edge)
    def swap_mut_formals(bs):
        bs[0]["term"]["then"]["args"][1:3]=["w","o"]
    mutate("CFG-old-v5-external-formal-order",diamond,swap_mut_formals,scope="explicit stricter v5 scope")
    def nested(bs):
        bs[0]["ops"].insert(5,ins("borrow.read",["v"],[("nested","readbuf")]))
        bs[0]["ops"].insert(6,ins("loan.end",["nested"]))
    mutate("nested-local-derived-loan-outside-narrow-scope",straight,nested,scope="explicit narrower scope")
    def two(bs):
        bs[0]["ops"].insert(2,ins("buffer.new",["len"],[("other","buffer")]))
        bs[0]["ops"].insert(3,ins("owner.drop",["other"]))
    mutate("simultaneous-second-owner-outside-narrow-scope",straight,two,scope="explicit narrower scope")
    return out

def additional_cases():
    out=[]
    # Real positive read-only view, consume, and a second sequential allocation.
    d=doc([b("entry",ext(),[const("len","usize",8),ins("buffer.new",["len"],[("a","buffer")]),
        ins("borrow.read",["a"],[("v","readbuf")]),const("off","usize",0),
        ins("buffer.load",["v","off"],[("got","u8")]),ins("loan.end",["v"]),
        ins("owner.drop",["a"]),ins("buffer.try_new",["len"],[("b","buffer"),("ok","bool")]),
        ins("owner.drop",["b"]),const("status","u32",0)],r("status"))])
    out.append(("read-only-and-sequential-owner-reuse",d,True,"in-scope accepted"))
    d=doc([b("entry",ext(),[const("len","usize",8),ins("buffer.try_new",["len"],[("a","buffer"),("ok","bool")])],
        br("ok","left",["s","o","w","a"],"right",["s","o","w","a"])),
        b("left",ext("l")+[("la","buffer")],[ins("owner.move",["la"],[("lm","buffer")])],j("join","ls","lo","lw","lm")),
        b("right",ext("r")+[("ra","buffer")],[],j("join","rs","ro","rw","ra")),
        b("join",ext("j")+[("ja","buffer")],[ins("borrow.read",["ja"],[("jv","readbuf")]),ins("loan.end",["jv"]),
            ins("owner.drop",["ja"]),const("status","u32",0)],r("status"))])
    out.append(("CFG-owner-move-on-one-arm-normalizes-join",d,True,"in-scope accepted"))
    def both_branches_check():
        x=deepcopy(d);x["functions"][0]["blocks"][2]["ops"]=[ins("owner.drop",["ra"])]
        return x
    out.append(("CFG-other-arm-consumed-owner-still-transferred",both_branches_check(),False,"original Core rejection"))
    return out

def generated_sequences():
    """Complete finite 8^3 straight-line scripts over one tracked owner/loan.
    A syntactically declared but consumed old SSA remains encodable. Normal
    cleanup is appended only for the last still-marked owner/loan. Invalid
    references are deliberately retained; the original verifier decides.
    """
    from itertools import product
    actions=("read","mut","end","move","drop","new","load","store")
    for i,seq in enumerate(product(actions,repeat=3)):
        ops=[const("len","usize",8),const("off","usize",0),const("byte","u8",90),
            ins("buffer.new",["len"],[("o0","buffer")]),ins("borrow.mut",["o0"],[("v0","mutbuf")])]
        own="o0";loan="v0";own_live=True;loan_live=True
        for k,action in enumerate(seq,1):
            n=str(k)
            if action in ("read","mut"):
                op="borrow.read" if action=="read" else "borrow.mut"; typ="readbuf" if action=="read" else "mutbuf"
                ops.append(ins(op,[own],[("v"+n,typ)]));loan="v"+n;loan_live=True
            elif action=="end":
                ops.append(ins("loan.end",[loan]));loan_live=False
            elif action=="move":
                ops.append(ins("owner.move",[own],[("o"+n,"buffer")]));own="o"+n;own_live=True
            elif action=="drop":
                ops.append(ins("owner.drop",[own]));own_live=False
            elif action=="new":
                ops.append(ins("buffer.new",["len"],[("o"+n,"buffer")]));own="o"+n;own_live=True
            elif action=="load":
                ops.append(ins("buffer.load",[loan,"off"],[("read"+n,"u8")]))
            elif action=="store":
                ops.append(ins("buffer.store",[loan,"off","byte"]))
        if loan_live:ops.append(ins("loan.end",[loan]))
        if own_live:ops.append(ins("owner.drop",[own]))
        ops.append(const("status","u32",0))
        yield "sequence-"+str(i).zfill(3)+"-"+"-".join(seq),doc([b("entry",ext(),ops,r("status"))])
