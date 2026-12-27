"""Interpret four actual read-only Core functions as symbolic 33-byte windows."""
from pathlib import Path
import sys,runpy,argparse,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import driver as d
from driver import need,pretty,sha


def symbolic(z,fn,data):
    def const(n):
        return z.BitVecVal(n,64)
    def byte(at):
        need(0<=at<33,"in bounds")
        return z.Extract(at*8+7,at*8,data)
    blocks={block["id"]:block for block in fn["blocks"]}
    def visit(label,values,fuel):
        need(fuel>0,"not all branches finished")
        b=blocks[label]
        env={v["name"]:arg for v,arg in zip(b["params"],values,strict=True)}
        for op in b["ops"]:
            tag=op["op"]
            a=[env[k] for k in op["args"]]
            out,=op["out"]
            if tag=="const":
                val=const(op["attrs"]["value"])
            elif tag=="int.cast":
                need(op["attrs"]=={"mode":"wrap"} and out["type"] in ("usize","u64"),"cast")
                val=z.ZeroExt(64-a[0].size(),a[0])
            elif tag in ("buffer.load","buffer.load.u64.le"):
                need(a[0]=="input","only the modeled buffer")
                idx=z.simplify(a[1])
                need(z.is_bv_value(idx),"closed offset")
                index=idx.as_long()
                val=byte(index) if tag=="buffer.load" else z.Concat(*[byte(index+i) for i in range(7,-1,-1)])
            else:
                if tag=="int.shr.checked":
                    need(z.is_bv_value(a[1]) and a[1].as_long()<64,"no shift trap")
                val={"compare.lt":z.ULT,"compare.eq":lambda x,y:x==y,"compare.ne":lambda x,y:x!=y,
                     "bit.xor":lambda x,y:x^y,"bit.and":lambda x,y:x&y,"int.add.wrap":lambda x,y:x+y,
                     "int.sub.wrap":lambda x,y:x-y,"int.shr.checked":z.LShR,
                     "bool.and":z.And,"select":z.If}[tag](*a)
            env[out["name"]]=val
        def follow(edge):
            return visit(edge["target"],[env[k] for k in edge["args"]],fuel-1)
        term=b["term"]
        if term["op"]=="ret":
            item,=term["values"]
            return env[item]
        if term["op"]=="jump":
            return follow(term)
        need(term["op"]=="branch","recognized CFG")
        condition=z.simplify(env[term["cond"]])
        if z.is_true(condition):
            return follow(term["then"])
        if z.is_false(condition):
            return follow(term["else"])
        return z.If(condition,follow(term["then"]),follow(term["else"]))
    return visit(fn["entry"],["input",const(0)],128)


def reference(z,name,data,catalog):
    """Independent byte-by-byte specification. Low octet holds source byte zero."""
    def byte(at):
        return z.Extract(at*8+7,at*8,data)
    result=z.BitVecVal(0,64)
    if name=="identifier":
        for i in range(31,-1,-1):
            result=z.If(byte(i+1)==34,z.BitVecVal(i,64),result)
        return z.If(byte(0)==34,result,z.BitVecVal(0,64))
    table,shift=catalog[name]
    for token,code in sorted(table.items()):
        raw=('"'+token+'"').encode("ascii")
        match=z.And(*[byte(i)==ch for i,ch in enumerate(raw)])
        result=z.If(match,z.BitVecVal((len(raw)<<shift)|code,64),result)
    return result

def main():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--solver-dir",type=Path,action="append",default=[])
    p.add_argument("--export",type=str)
    opts,rest=p.parse_known_args()
    sys.argv[1:]=rest
    args,c,prior,_,_,_=d.setup()
    reader,identity=d.compile_reader()
    import material,bridge
    need(sha((material.HERE/"SHA256SUMS").read_bytes())==d.FIX,"solver adapter identity")
    solve=runpy.run_path(str(material.HERE/"prove.py"))["solve"]
    from hepta.hia_program import verify_program
    from hepta.hia_opcodes import opcode_spec
    sys.path.extend(str(k.resolve(strict=True)) for k in opts.solver_dir)
    import z3,cvc5
    opcodes={}
    for op in set(prior["general"]["opcode_counts"])|set(prior["control"]["opcode_counts"]):
        spec=opcode_spec(op,"hepta.hia.program.v9")
        mode={():0,("value",):1,("function",):2,("mode",):3}[spec.attributes]
        opcodes[op]=bridge.mask(spec.effects)|(mode<<8)
    catalog={"typename":({t:i+1 for i,t in enumerate((*bridge.TYPES,"buffer"))},8),
             "effectname":({t:1<<i for i,t in enumerate(bridge.EFFECTS)},8),"opcode":(opcodes,16)}
    changes={"identifier":(2459565876494606882,2459565876494606883),
             "typename":((8<<8)+7,(8<<8)+6),
             "effectname":((7<<8)+4,(7<<8)+2),
             "opcode":((13<<16)+10,(13<<16)+8)}
    reports={}
    exported=None
    for name,(old,new) in changes.items():
        window=z3.BitVec("source_window",264)
        expected=reference(z3,name,window,catalog)
        for mutant in (False,True):
            doc=reader.as_dict()
            fn,=[f for f in doc["functions"] if f["name"]==name]
            if mutant:
                op,=[op for b in fn["blocks"] for op in b["ops"] if op["op"]=="const" and op["attrs"]["value"]==old]
                op["attrs"]["value"]=new
            typed=verify_program(doc)
            need((typed.sha256==d.PIN)==(not mutant),"typed model")
            found=symbolic(z3,fn,window)
            result=solve(z3,cvc5,expected!=found,"sat" if mutant else "unsat")
            code=result.pop("smt2").encode()
            key=name+("_changed" if mutant else "")
            reports[key]=dict(result,controller=typed.sha256,smt_bytes=len(code),smt_sha256=sha(code))
            if opts.export==key:
                exported=code
    c.parent.checkout(c.h)
    if opts.export:
        need(exported is not None,"unknown local lemma")
        return exported
    return dict(queries=reports,reader=identity,opcodes=len(opcodes),symbolic_bytes=33,
                z3=z3.get_version_string(),cvc5=cvc5.__version__,full_parser_proved=False,
                generated_object_executed=False)

if __name__=="__main__":
    outcome=main()
    sys.stdout.buffer.write(outcome if type(outcome) is bytes else pretty(outcome))
