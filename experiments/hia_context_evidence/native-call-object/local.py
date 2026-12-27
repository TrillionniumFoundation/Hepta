"""Local Core checks for the HCALL001 wrapper encoding, binding, and relocation."""
from argparse import ArgumentParser
import operator
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import CHECKOUT,SOURCE,CORE,setup,checkout
from binding import bundle,digest,read,require


def prove(program):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver identity")
    defs = {f["name"]:f for f in program.as_dict()["functions"]}
    operations = {"int.add.wrap":operator.add,"int.sub.wrap":operator.sub,"int.mul.wrap":operator.mul,
                  "bit.and":operator.and_,"bit.or":operator.or_,"compare.eq":operator.eq,"compare.lt":z.ULT,
                  "compare.gt":z.UGT,"compare.le":z.ULE,"compare.ge":z.UGE,
                  "bool.and":z.And,"bool.or":z.Or,"select":z.If}
    checks = []
    def ask(name,conditions,want):
        s = z.Solver()
        s.set(timeout=15000)
        s.add(*conditions)
        raw = (s.sexpr()+"\n(check-sat)\n").encode()
        result = str(s.check())
        require(result==want,name+" "+result)
        checks.append(dict(name=name,query_sha256=digest(raw),result=result))
    def claim(name,scope,*terms):
        ask(name+".domain",[scope],"sat")
        ask(name+".violation",[scope,z.Not(z.And(*terms))],"unsat")
    def span(value,a,b):
        return z.And(z.UGE(value,a),z.ULE(value,b))
    def u(k):
        return z.BitVecVal(k,64)
    def evaluate(name,args):
        fn = defs[name]
        b, = fn["blocks"]
        require(fn["entry"]==b["id"] and b["term"]["op"]=="ret","straight-line block")
        env = {v["name"]:a for v,a in zip(b["params"],args,strict=True)}
        stores = []
        for op in b["ops"]:
            kind = op["op"]
            operands = [env[k] for k in op["args"]]
            if kind=="const":
                value = u(op["attrs"]["value"])
            elif kind=="call":
                require(op["attrs"]=={"function":"poke"} and operands[0]=="work","only word stores")
                stores.append(tuple(operands[1:]))
                value = u(0)
            else:
                value = operations[kind](*operands)
            field, = op["out"]
            require(field["type"] in ("bool","u64"),"width")
            env[field["name"]] = value
        result, = b["term"]["values"]
        return env[result],stores
    a,p,d,r,m = z.BitVecs("arity post delta reserved width",64)
    shape,stores = evaluate("call_shape",(a,p,d,r,m))
    require(not stores,"pure shape")
    low = z.Extract(31,0,d)
    signed = z.SignExt(32,low)
    ok = z.And(span(a,1,6),span(m,1,128),r==0,z.Or(z.And(p==0,d==0),z.And(p==1,d==signed)))
    claim("call_shape",True,shape==z.If(ok,u(1),u(0)))
    i,j,b,k = z.BitVecs("caller callee binding target_arity",64)
    target,stores = evaluate("call_target",(i,j,b,a,k))
    require(not stores,"pure target")
    claim("resolved_edge",True,target==z.If(b!=0,u(22),z.If(a!=k,u(23),z.If(z.UGE(i,j),u(24),u(0)))))
    result,stores = evaluate("encode_call",("work",p,d))
    head,mid,tail,cursor = stores
    image = z.Concat(tail[1],mid[1],head[1])
    prefix = bytes.fromhex("4883ec08e8000000004883c408")
    simple = int.from_bytes(prefix+b"\xc3","little")
    advanced = z.Concat(z.BitVecVal(195,8),low,z.BitVecVal(int.from_bytes(prefix+b"\x48\x81\xc0","little"),128))
    claim("wrapper_bytes",ok,result==0,head[0]==4096,mid[0]==4104,tail[0]==4112,cursor[0]==0,
          cursor[1]==z.If(p==0,u(14),u(21)),z.Implies(p==0,z.Extract(111,0,image)==simple),
          z.Implies(p==1,z.Extract(167,0,image)==advanced),z.Extract(71,40,image)==0)
    base,ordinal,start,rank = z.BitVecs("table ordinal start rank",64)
    result,stores = evaluate("relocation",("work",base,ordinal,start,rank))
    loc,info,addend = stores
    rpos = base+ordinal*24
    bounds = z.And(span(base,64,2640),span(ordinal,0,2),span(start,0,2576-14),span(rank,0,3))
    claim("rela_fields",bounds,result==0,loc[0]==rpos,info[0]==rpos+8,addend[0]==rpos+16,
          loc[1]==start+5,z.Extract(31,0,info[1])==4,z.ZeroExt(32,z.Extract(63,32,info[1]))==rank+2,
          addend[1]==u(-4),z.ULE(rpos+24,3816))
    symbol,load = z.BitVecs("callee_offset loaded_text_base",64)
    place = load+loc[1]
    offset = load+symbol+addend[1]-place
    rel32 = z.SignExt(32,z.Extract(31,0,offset))
    allowed = z.And(bounds,span(symbol,start+14,2575),z.ULE(load,(1<<64)-2577))
    claim("direct_call_lands_at_symbol",allowed,rel32==offset,place+4+rel32==load+symbol)
    n,c,t,s = z.BitVecs("members calls text_bytes strtab_bytes",64)
    # Independent capacity lemma for the unchanged four-member profile.
    admitted = z.And(span(n,1,4),z.ULT(c,n),span(t,n,644*(n-c)+21*c),span(s,2*n+1,129*n+1))
    rela = z.UDiv(64+t+7,8)*8
    sym = rela+24*c
    note = sym+24*(n+2)+s+60
    total = z.UDiv(note+7,8)*8+448
    claim("relocation_space",admitted,z.ULE(total,3816),z.ULE(total+8,3824),
          z.ULE(5120+t,7696),z.UGE(rela,64+t),z.UGE(sym,rela))
    # One length plus sixteen full words: canonical name bytes compare exactly.
    x,y = z.BitVecs("wanted actual",136*8)
    chunks = [z.Extract(k+63,k,x)==z.Extract(k+63,k,y) for k in range(0,136*8,64)]
    claim("padded_name_words",True,z.And(*chunks)==(x==y))
    ask("negative_invalid_positive_imm",[a==1,m==1,r==0,p==1,d==2147483648,shape==0,d!=signed],"sat")
    ask("negative_wrong_addend",[allowed,place+4+(load+symbol-place)!=load+symbol],"sat")
    return dict(schema="hia.external.call-loop.local.v1",checks=checks,source_sha256=SOURCE,core_sha256=CORE,
                solver=_solver_identity(z),whole_loop_smt_proved=False,checker_sha256=digest(read(Path(__file__))),
                checkout=CHECKOUT)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    cli.set_defaults(emulator_dir=None)
    root = setup(cli.parse_args())
    from hepta.hia_agent_assembly import assemble_program
    program = assemble_program(read(HERE/"call_loop.hepta",SOURCE))
    require(program.sha256==CORE,"controller changed")
    result = prove(program)
    checkout(root)
    sys.stdout.buffer.write(bundle(result))
