"""Exact developer differential; original public VM and original reference worker stay intact."""
import argparse,hashlib,itertools,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from candidate import source_and_method

ARITH=("int.add.checked","int.add.wrap","int.sub.checked","int.sub.wrap","int.mul.checked","int.mul.wrap")
COMPARE=("compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge")
OTHER=("int.div.checked","int.rem.checked","int.shl.checked","int.shr.checked","int.cast","int.neg.checked","bit.and","bit.or","bit.xor","bit.not","bool.not","bool.and","bool.or","select")
def digest(x):return hashlib.sha256(x).hexdigest()
def run(root, output, family, candidate):
    sys.path.insert(0,str(root))
    from hepta import hia_program_runtime as runtime
    orig=runtime._Machine.operation
    source,method=source_and_method(runtime)
    if candidate: runtime._Machine.operation=method
    if family=="helper":
        proof=check_helpers(runtime,orig,method)
    else:
        from tools.hia_selfhost_references import produce
        proof=produce(family)
    record={"candidate_selected":candidate,"candidate_method_sha256":digest(source.encode()),
          "frozen_runtime_sha256":digest(Path(runtime.__file__).read_bytes()),"actual_report":proof}
    output.write_bytes(json.dumps(record,sort_keys=True,separators=(",",":")).encode())
def check_helpers(runtime,orig,new):
    count=0
    def observed(method,op,values,typ,attrs=None):
        args=["v"+str(i) for i in range(len(values))]
        env=dict(zip(args,values))
        ins={"op":op,"attrs":{} if attrs is None else attrs,"args":args,"out":[{"type":typ,"name":"result"}]}
        try:method(None,ins,env,0)
        except BaseException as e:return ("error",type(e).__name__,getattr(e,"code",None),str(e),"result" in env)
        return ("ok",env["result"])
    def row(op,values,typ,attrs=None):
        nonlocal count
        a=observed(orig,op,values,typ,attrs);b=observed(new,op,values,typ,attrs)
        assert a==b,(op,values,typ,a,b);count+=1
    allvalues={False,True,-1,0,1}
    for typ,width in runtime.WIDTHS.items():
        lo,hi=runtime.integer_range(typ)
        values=sorted({lo-1,lo,lo+1,-1,0,1,hi-1,hi,hi+1})
        allvalues.update(values)
        for x,y in itertools.product(values,repeat=2):
            for op in ARITH+OTHER[:4]+OTHER[6:9]:row(op,(x,y),typ)
        for x in values:
            for op in ("int.neg.checked","bit.not"):row(op,(x,),typ)
            for mode in ("wrap","checked","invalid",None):row("int.cast",(x,),typ,{"mode":mode})
    for x,y in itertools.product(sorted(allvalues),repeat=2):
        for op in COMPARE+("compare.unknown",):row(op,(x,y),"bool")
    for x,y in itertools.product((False,True,0,1,-1),repeat=2):
        for op in COMPARE+("compare.unknown",):row(op,(x,y),"bool")
        for op in ("bool.and","bool.or"):row(op,(x,y),"bool")
    for op in ARITH+COMPARE:
        for v in ((),(1,),(1,2,3)):
            row(op,v,"u64" if op in ARITH else "bool")
    class Custom:
        def __init__(self,log,fail):self.log=log;self.fail=fail
        def call(self,kind):
            self.log.append(kind)
            if self.fail==kind:raise RuntimeError(kind)
            return True
        def __eq__(self,o):return self.call("eq")
        def __ne__(self,o):return self.call("ne")
        def __lt__(self,o):return self.call("lt")
        def __le__(self,o):return self.call("le")
        def __gt__(self,o):return self.call("gt")
        def __ge__(self,o):return self.call("ge")
    for op in COMPARE+("compare.unknown",):
        for fail in (None,"eq","ne","lt","le","gt","ge"):
            out=[]
            for method in (orig,new):
                log=[];answer=observed(method,op,(Custom(log,fail),1),"bool");out.append((answer,log))
            assert out[0]==out[1],out;count+=1
    class CustomOp(str):
        log=None
        def split(self,*a):self.log.append("split");return super().split(*a)
        def endswith(self,*a):self.log.append("endswith");return super().endswith(*a)
        def startswith(self,*a):self.log.append("startswith");return super().startswith(*a)
    for op in ARITH+COMPARE+("compare.unknown",):
        out=[]
        for method in (orig,new):
            value=CustomOp(op);value.log=[]
            answer=observed(method,value,(1,2),"u64" if op in ARITH else "bool");out.append((answer,value.log))
        assert out[0]==out[1],out;count+=1
    return {"schema":"explicit-reference-vm-scalar-helpers.v1","rows":count,
            "old_new_complete_results_exact":True,"custom_effect_order_exact":True}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--family",required=True)
    p.add_argument("--candidate",action="store_true")
    a=p.parse_args();run(a.root.resolve(),a.out,a.family,a.candidate)
