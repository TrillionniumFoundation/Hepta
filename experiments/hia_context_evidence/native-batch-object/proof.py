"""Local Core obligations and finite checks for the batch extension. No object execution."""
from argparse import ArgumentParser
import itertools
import operator
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import CHECKOUT,SOURCE,CORE,checkout
from batch import AUTO,bundle,digest,read,require


def check_core(program):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    blocks = {f["name"]:{b["id"]:b for b in f["blocks"]} for f in program.as_dict()["functions"]}
    checks = []
    def ask(label,conditions,expected):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*conditions)
        raw = (solver.sexpr()+"\n(check-sat)\n").encode()
        result = str(solver.check())
        require(result==expected,label+": "+result)
        checks.append(dict(name=label,result=result,query_sha256=digest(raw)))
    def claim(label,domain,*properties):
        ask(label+".domain",[domain],"sat")
        ask(label+".violation",[domain,z.Not(z.And(*properties))],"unsat")
    def u(k):
        return z.BitVecVal(k,64)
    def syms(text):
        return z.BitVecs(text,64)
    def span(x,low,high):
        return z.And(z.UGE(x,low),z.ULE(x,high))
    ops = {"int.add.wrap":operator.add,"int.mul.wrap":operator.mul,"int.sub.wrap":operator.sub,
           "bit.and":operator.and_,"compare.eq":operator.eq,"compare.ne":operator.ne,
           "compare.le":z.ULE,"compare.lt":z.ULT,"compare.gt":z.UGT,"compare.ge":z.UGE,
           "bool.and":z.And,"bool.or":z.Or,"select":z.If}

    def block(fn,label,args,callbacks=None):
        b = blocks[fn][label]
        env = {p["name"]:v for p,v in zip(b["params"],args,strict=True)}
        for ins in b["ops"]:
            op = ins["op"]
            values = [env[n] for n in ins["args"]]
            if op=="const":
                value = u(ins["attrs"]["value"])
            elif op=="call":
                name = ins["attrs"]["function"]
                if name=="align_word":
                    value = pure(name,values)
                else:
                    value = callbacks[name](*values)
            else:
                value = ops[op](*values)
            dest, = ins["out"]
            env[dest["name"]] = value
        return b["term"],env

    def pure(fn,args):
        term,env = block(fn,"entry",args)
        require(term["op"]=="ret","pure control")
        name, = term["values"]
        return env[name]

    # Extend arithmetic before adding so a wrapped sum can never pass as a valid range.
    cursor,size,off,decl = syms("cursor size claimed_offset declared_size")
    add = z.ZeroExt(1,cursor)+z.ZeroExt(1,size)
    accepted = pure("range_valid",(cursor,size,off,decl))
    expected = z.And(span(size,1,644),z.ULE(add,2576),z.Or(off==AUTO,off==cursor),
                     z.Or(decl==AUTO,decl==size))
    claim("exact_contiguous_ranges",True,accepted==z.If(expected,u(1),u(0)))
    claim("explicit_overlap_rejected",z.And(span(cursor,1,1932),z.ULT(off,cursor),span(size,1,644)),
          accepted==0)
    n,i,index,field = syms("count member row_byte field")
    record = pure("record_frame",(i,))
    at = pure("meta_offset",(i,field))
    domain = z.And(span(n,1,4),z.ULT(i,n),z.ULT(index,4296),z.ULE(field,40),z.URem(field,8)==0)
    claim("frame_and_metadata",domain,record-24==16+4320*i,z.ULT(record+index,16+4320*n),
          z.ULE(record+4296,17296),at==4800+64*i+field,z.ULE(at+8,5056))
    # Inspect the arithmetic in the actual block, modeling metadata reads as value parameters.
    chars,kind,mine,cmp,pos,rank = syms("chars kind mine cmp pos rank")
    def meta(buf,j,delta):
        require(buf=="work" and z.eq(j,i) and delta.as_long() in (16,24),"metadata field")
        return chars if delta.as_long()==16 else kind
    term,env = block("rank_one","add",("input","work",n,u(0),mine,i,pos,rank,cmp),{"meta":meta})
    require(term["op"]=="jump" and term["target"]=="advance","rank edge")
    newpos,newrank = [env[a] for a in term["args"][-2:]]
    lexical = cmp==1
    precedes = z.Or(z.And(kind==0,mine==1),z.And(mine==kind,lexical))
    claim("one_rank_update",z.And(span(chars,1,128),span(kind,0,1),span(mine,0,1),
                                  span(cmp,1,2),span(pos,1,388),span(rank,0,2)),
          newpos==z.If(lexical,pos+chars+1,pos),newrank==z.If(precedes,rank+1,rank),
          z.ULE(newpos,517),z.ULE(newrank,3))
    # All strict orders and nonempty export subsets for one to four distinct names.
    # This is a finite algebra check of the update rule, not a trace proof of the loops.
    order_cases = 0
    for k in range(1,5):
        for order in itertools.permutations(range(k)):
            for mask in range(1,1<<k):
                binding = [(mask>>j)&1 for j in range(k)]
                by_name = sorted(range(k),key=order.__getitem__)
                by_symbol = sorted(range(k),key=lambda j:(binding[j],order[j]))
                for j in range(k):
                    # Coefficients of each possible name width (length + NUL).
                    earlier = {r for r in range(k) if order[r]<order[j]}
                    lower = sum(binding[r]<binding[j] or
                                (binding[r]==binding[j] and r in earlier) for r in range(k))
                    require(earlier==set(by_name[:by_name.index(j)]) and lower==by_symbol.index(j),
                            "rank mapping")
                order_cases += 1
    require(order_cases==409,"ordering extent")
    # Read final offsets, table sizes and first global index from the entry's successor edge.
    text,strings,exports = syms("text string_bytes exports")
    def fetch(src,position):
        require(src=="source" and position.as_long()==8,"count read")
        return n
    def peek(work,position):
        require(work=="work","metadata read")
        return {5056:text,5064:strings,5072:exports}[position.as_long()]
    term,env = block("assemble_batch","entry",("source","work","out"),{"fetch":fetch,"peek":peek})
    require(term["op"]=="branch" and term["then"]["target"]=="build" and term["else"]["target"]=="invalid",
            "assembly gate")
    fields = [env[k] for k in term["then"]["args"]]
    require(fields[:3]==["source","work","out"],"assembly buffers")
    sym = z.UDiv(64+text+7,8)*8
    symsize = (n+2)*24
    st = sym+symsize
    labels = st+strings
    table = z.UDiv(labels+60+7,8)*8
    total = table+448
    values = [n,text,sym,symsize,n+2-exports,st,strings,labels,labels+60,table,total]
    bounds = z.And(span(n,1,4),span(text,n,n*644),span(strings,1+2*n,1+129*n),span(exports,1,n))
    claim("final_layout",bounds,env[term["cond"]],z.ULE(total,3816),z.ULE(total+8,3824),
          z.ULE(5120+text,7696),z.ULT(total,4800),z.URem(total,8)==0,
          *[x==y for x,y in zip(fields[3:],values,strict=True)])
    ask("negative_size_one_byte_short",[bounds,z.UGT(total,3815)],"sat")
    ask("negative_unchecked_overlap",[span(cursor,1,1932),off==cursor-1,decl==1,size==1,
                                      accepted==0],"sat")
    return dict(checks=checks,ordered_binding_cases=order_cases,solver=_solver_identity(z),
                whole_loop_proved=False,generated_target_invoked=False)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",type=Path,required=True)
    parser.add_argument("--solver-dir",type=Path)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            k.startswith(("HIA_","HEPTA_")) for k in os.environ),"require -I -B without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path.extend(str(p.resolve(strict=True)) for p in (root,args.solver_dir) if p)
    checkout(root)
    from hepta.hia_agent_assembly import assemble_program
    program = assemble_program(read(HERE/"batch_loop.hepta",SOURCE))
    require(program.sha256==CORE,"controller changed")
    report = check_core(program)
    report.update(schema="hia.external.batch-loop.local.v1",checkout=CHECKOUT,source_sha256=SOURCE,
                  core_sha256=CORE,checker_sha256=digest(read(Path(__file__))))
    checkout(root)
    sys.stdout.buffer.write(bundle(report))
