"""Bounded Core lemmas. No target code, object generation or subprocess invocation of targets."""
from argparse import ArgumentParser
import operator
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import bundle,digest,read,require
from run import CHECKOUT,CORE,SOURCE,checkout,setup


def prove(program):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    defs = {f["name"]:f for f in program.as_dict()["functions"]}
    operations = {"int.add.wrap":operator.add,"int.sub.wrap":operator.sub,"int.mul.wrap":operator.mul,
        "bit.and":operator.and_,"bit.or":operator.or_,"compare.eq":operator.eq,"compare.ne":operator.ne,
        "compare.lt":z.ULT,"compare.gt":z.UGT,"compare.le":z.ULE,"compare.ge":z.UGE,
        "bool.and":z.And,"bool.or":z.Or,"select":z.If}
    checks,executed = [],set()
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
    def u(k):
        return z.BitVecVal(k,64)
    def span(x,lo,hi):
        return z.And(z.UGE(x,lo),z.ULE(x,hi))
    def oneof(x,seq):
        return z.Or(*(x==v for v in seq))

    def run(name,*arguments):
        # Each pre-store LE read is independently arbitrary, even for overlapping reads.
        # Prove guards, buffer identities, all offsets and each full word stored separately.
        loads,stores = [],[]
        def visit(f,args,cond,block=None,path=()):
            fn = defs[f]
            executed.add(f)
            loc = f,block or fn["entry"]
            require(loc not in path,"acyclic Core only")
            path = path+(loc,)
            b, = (q for q in fn["blocks"] if q["id"]==loc[1])
            env = {v["name"]:a for v,a in zip(b["params"],args,strict=True)}
            def values(keys):
                return [env[k] for k in keys]
            for op in b["ops"]:
                kind,attr,operands = op["op"],op["attrs"],values(op["args"])
                if kind=="const":
                    value = u(attr["value"])
                elif kind=="call":
                    value = visit(attr["function"],operands,cond,path=path)
                elif kind=="int.shr.checked":
                    x,shift = operands
                    require(z.is_bv_value(shift) and shift.as_long()<64,"fixed in-range shift")
                    value = z.LShR(x,shift)
                elif kind=="int.cast":
                    value, = operands
                    require(attr=={"mode":"wrap"} and value.size()<=64,"cast")
                    value = z.ZeroExt(64-value.size(),value)
                elif kind in ("buffer.load.u64.le","buffer.load"):
                    require(not stores,"pre-store reads only")
                    buf,addr = operands
                    value = z.BitVec(name+"_read_"+str(len(loads)),8 if kind=="buffer.load" else 64)
                    loads.append((cond,buf,addr,value))
                elif kind=="buffer.store.u64.le":
                    require(not op["out"] and operands[0]=="work","work stores only")
                    stores.append((cond,*operands[1:]))
                    continue
                else:
                    require(not attr,"arithmetic attribute")
                    value = operations[kind](*operands)
                field, = op["out"]
                typ = field["type"]
                require(z.is_bool(value) if typ=="bool" else value.size()=={"usize":64,"u64":64,"u8":8}[typ],"width")
                env[field["name"]] = value
            term = b["term"]
            if term["op"]=="ret":
                result, = values(term["values"])
                return result
            require(term["op"]=="branch","acyclic return/branch")
            test = env[term["cond"]]
            def edge(label,when):
                target = term[label]
                return visit(f,values(target["args"]),z.And(cond,when),target["target"],path)
            return z.If(test,edge("then",test),edge("else",z.Not(test)))
        return visit(name,arguments,z.BoolVal(True)),loads,stores

    def pure(name,*args):
        value,loads,stores = run(name,*args)
        require(not loads and not stores,"pure Core")
        return value

    # Layout predicates compared against each allowed ELF table shape.
    t,r,y,g,s = z.BitVecs("text rela_bytes symtab_bytes firstglobal strings",64)
    n = pure("function_count",y)
    allowed = pure("layout_bounds",t,r,n,g,s)
    layouts = [z.And(y==24*(k+2),span(g,2,k+1),span(t,1,644*k),
                      span(s,2*k+1,129*k+1),oneof(r,range(0,24*k,24))) for k in range(1,5)]
    claim("layout",True,allowed==z.If(z.Or(*layouts),u(1),u(0)))
    rela = pure("align_word",64+t)
    sym = rela+r
    end = sym+y+s+60
    table = pure("align_word",end)
    total = table+448
    admissible = z.And(allowed==1,span(total,656,3816))
    claim("section_bounds",admissible,span(n,1,4),span(t,1,2576),span(rela,64+t,71+t),
          z.UGE(sym,rela),z.UGE(end,sym+y),span(table,end,end+7),z.ULE(table+448,3840),
          z.ULE(64+t+16,sym+y),z.ULE(8+t,2584))

    width,head,suffix = z.BitVecs("width head suffix",64)
    wrapper = pure("wrapper_valid",width,head,suffix)
    image = z.Concat(suffix,head)
    plain = int.from_bytes(bytes.fromhex("4883ec08e8000000004883c408c3"),"little")
    bias = int.from_bytes(bytes.fromhex("4883ec08e8000000004883c4084881c0"),"little")
    match = z.Or(z.And(width==14,z.Extract(111,0,image)==plain),z.And(width==21,image==bias))
    claim("wrapper_prefix",True,wrapper==z.If(match,u(1),u(0)),z.Implies(wrapper==1,z.Extract(71,40,image)==0))

    # Check all 2^32 opcode windows against an independent byte/bit description.
    pos = z.BitVec("instruction",64)
    length,windows,stores = run("leaf_width","source",pos)
    require(len(windows)==4 and not stores and all(b=="source" for _,b,_,_ in windows),"decoder trace")
    a,b,c,d = (v for _,_,_,v in windows)
    def volatile(reg):
        return oneof(reg,(0,1,2,6,7,8,9,10,11))
    def literal(byte,high):
        return oneof(byte,range(184,188) if high else (184,185,186,190,191))
    mul = z.And(b==15,c==175)
    mr = z.If(mul,d,c)
    rm = z.Concat(z.Extract(0,0,a),z.Extract(2,0,mr))
    reg = z.Concat(z.Extract(2,2,a),z.Extract(5,3,mr))
    direct = z.And(oneof(a,(72,73,76,77)),z.Extract(7,6,mr)==3,volatile(rm))
    accepted = [(literal(a,False),5),(z.And(a==65,literal(b,True)),6),
                (z.And(a==72,literal(b,False)),10),(z.And(a==73,literal(b,True)),10),
                (z.And(direct,volatile(reg),oneof(b,(1,41,137))),3),
                (z.And(direct,volatile(reg),mul),4),(z.And(direct,oneof(reg,(0,5)),b==131),4),
                (z.And(direct,oneof(reg,(0,5)),b==129),7)]
    oracle = u(0)
    for enabled,size in reversed(accepted):
        oracle = z.If(enabled,u(size),oracle)
    claim("leaf_opcode_and_width",span(pos,64,2639),length==oracle,
          *(z.And(guard,addr==pos+i) for i,(guard,_,addr,_) in enumerate(windows)))

    # Execute the actual apply_record Core including both branches, loads, nested calls and stores.
    start = z.BitVec("caller_start",64)
    status,loads,writes = run("apply_record","source","work",rela,r,sym,g,start,width)
    require([v[1] for v in loads]==["work","source","source","source","source","work"]
            and len(writes)==2,"resolution access kinds")
    cursor,slot,info,addend,target,prior = (v for _,_,_,v in loads)
    idx = z.ZeroExt(32,z.Extract(63,32,info))
    slot_ok = z.And(slot==start+5,z.Extract(31,0,info)==4,addend==u(-4),
                    z.UGE(idx,2),z.ULT(idx,g))
    live = z.ULT(cursor,r)
    found = z.And(live,slot_ok)
    ok = z.And(found,z.UGE(target,start+width))
    base = z.And(admissible,oneof(width,(14,21)),z.ULT(start,t),z.ULE(start+width,t),
                 oneof(cursor,(0,24,48,72)),z.ULE(cursor,r))
    result = z.If(found,z.If(ok,u(0),u(8)),u(7))
    addresses = (u(3848),rela+cursor,rela+cursor+8,rela+cursor+16,sym+idx*24+8,64+start+5)
    guards = (z.BoolVal(True),live,live,live,found,ok)
    accesses = []
    for expected,at,(guard,buf,addr,word) in zip(guards,addresses,loads,strict=True):
        require(word.size()==64,"LE word")
        accesses += [guard==expected,z.Implies(guard,z.And(addr==at,z.ULE(addr,(4096 if buf=="work" else total)-8)))]
    patch,advance = writes
    claim("resolve_status_and_access",base,status==result,*accesses,advance[0]==ok,patch[0]==ok)
    claim("record_refusal_no_write",z.And(base,z.Not(ok)),z.Not(patch[0]),z.Not(advance[0]),status!=0)
    place,word = patch[1:]
    delta = z.SignExt(32,z.Extract(31,0,word))
    load = z.BitVec("loaded_text_base",64)
    # target < t is supplied by the preceding symbol check, not inferred from the relocation.
    scope = z.And(base,ok,z.ULT(target,t),z.ULE(load,(1<<64)-2577))
    claim("patch_target_store_and_cursor",scope,status==0,place==64+slot,z.ULE(place+8,64+t),
          z.Extract(63,32,word)==z.Extract(63,32,prior),delta==target-slot-4,
          load+slot+4+delta==load+target,advance[1]==3848,advance[2]==cursor+24,
          z.ULE(advance[2],r),z.ULT(place+7,advance[1]))
    # At most two intervening functions between a forward caller and its target.
    first,second = z.BitVecs("first_span second_span",64)
    tight = z.And(scope,z.ULE(first,644),z.ULE(second,644),target==start+width+first+second)
    claim("four_member_distance",tight,span(delta,5,1300))
    ask("attained_lower",[tight,delta==5],"sat")
    ask("attained_upper",[tight,delta==1300],"sat")
    ask("negative_drop_addend",[tight,load+slot+4+(target-slot)!=load+target],"sat")
    ask("negative_truncate_byte",[tight,delta==1300,slot+4+(delta&255)!=target],"sat")
    ask("negative_overwrite_cleanup",[tight,prior==u(0x08c4834800000000),
                                      (word&0xffffffff)!=word],"sat")
    return dict(schema="hia.external.link-loop.local.v1",source_sha256=SOURCE,core_sha256=CORE,
                checkout=CHECKOUT,checker_sha256=digest(read(Path(__file__))),solver=_solver_identity(z),
                local_functions=sorted(executed),checks=checks,whole_loop_smt_proved=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    cli.set_defaults(emulator_dir=None)
    root = setup(cli.parse_args())
    from hepta.hia_agent_assembly import assemble_program
    program = assemble_program(read(HERE/"link_loop.hepta",SOURCE))
    require(program.sha256==CORE,"controller changed")
    result = prove(program)
    checkout(root)
    sys.stdout.buffer.write(bundle(result))
