"""Check the actual HIA Core prefix through admission to the header comparison. No post-admission claim."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inputs import CAP,bundle,digest,read,require
from build_start import CORE,CHECKOUT,program,setup,checkout


def check(root):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver")
    p = program(root)
    functions = {f["name"]:f for f in p.as_dict()["functions"]}
    names = ("app","lib","plan","out")
    lengths = {name:z.BitVec(name+"_length",64) for name in names}
    words,accesses,visits = {},[],[]
    def number(n):
        return z.BitVecVal(n,64)
    def word(buf,pos):
        key = buf,pos
        if key not in words:
            require(type(pos) is int and 0<=pos<256 and all(b!=buf or abs(pos-off)>=8 for b,off in words),
                    "only disjoint fixed words")
            words[key] = z.BitVec(f"{buf}_le64_at_{pos}",64)
        return words[key]
    arithmetic = {"int.add.wrap":lambda a,b:a+b,"int.sub.wrap":lambda a,b:a-b,
                  "int.mul.wrap":lambda a,b:a*b,"compare.ge":z.UGE,"compare.le":z.ULE,"compare.lt":z.ULT,
                  "compare.gt":z.UGT,"compare.eq":lambda a,b:a==b,"select":z.If,"bool.and":z.And,"bool.or":z.Or}
    def evaluate(fn,block,args,condition):
        require(len(visits)<128 and fn in ("start","signature","field","word","match_header"),"prefix budget")
        visits.append([fn,block])
        if (fn,block)==("match_header","check"):
            # Stop before the first allocation. Positive width models only reachability of this edge.
            return number(1)
        if (fn,block)==("start","bind"):
            # A marker for the above edge, never evidence for the actual post-comparison result.
            return number(0)
        b, = [k for k in functions[fn]["blocks"] if k["id"]==block]
        env = {param["name"]:value for param,value in zip(b["params"],args,strict=True)}
        for ins in b["ops"]:
            op = ins["op"]
            dst, = ins["out"]
            a = [env[k] for k in ins["args"]]
            attrs = ins["attrs"]
            if op=="const":
                value = attrs["value"]
                result = z.BoolVal(value) if type(value) is bool else number(value)
            elif op=="int.cast":
                require(attrs=={"mode":"wrap"} and dst["type"] in ("usize","u64"),"64 bit identity cast")
                result, = a
            elif op=="buffer.len":
                result = lengths[a[0]]
            elif op=="buffer.load.u64.le":
                index = z.simplify(a[1])
                require(z.is_bv_value(index),"constant word address")
                at = index.as_long()
                result = word(a[0],at)
                accesses.append((a[0],at,condition))
            elif op=="call":
                target = attrs["function"]
                result = evaluate(target,functions[target]["entry"],a,condition)
            else:
                result = arithmetic[op](*a)
            env[dst["name"]] = result
        term = b["term"]
        if term["op"]=="ret":
            ret, = term["values"]
            return env[ret]
        require(term["op"]=="branch","closed control vocabulary")
        cond = z.simplify(env[term["cond"]])
        def edge(key,guard):
            target = term[key]
            return evaluate(fn,target["target"],[env[k] for k in target["args"]],z.And(condition,guard))
        if z.is_true(cond):
            return edge("then",cond)
        if z.is_false(cond):
            return edge("else",z.Not(cond))
        return z.If(cond,edge("then",cond),edge("else",z.Not(cond)))
    answer = evaluate("start",functions["start"]["entry"],names,z.BoolVal(True))
    require(visits.count(["signature","loop"])==6 and visits.count(["match_header","check"])==1
            and visits.count(["start","bind"])==1 and len(accesses)==26,"exact guard inventory")
    actual_fields = set(words)
    a,b,plan,dest = lengths.values()
    valid_lengths = z.And(z.UGE(a,256),z.ULE(a,3500),z.UGE(b,64),z.ULE(b,4096),plan==112,dest==CAP)
    n,source_len = word("plan",8),word("app",40)
    choices = []
    for count in range(1,7):
        fields = [n==count,word("app",91)==count]
        for i in range(6):
            tag = 1 if i<count else 0
            fields += [word("plan",16+16*i)==tag,word("app",107+8*i)==tag]
            if not tag:
                fields.append(word("plan",24+16*i)==0)
        choices.append(z.And(*fields))
    header = z.And(word("plan",0)==int.from_bytes(b"HSTART01","little"),word("app",16)==3,
                   word("app",24)==1,word("app",32)==1,word("app",99)==1,z.Or(*choices))
    require(set(words)==actual_fields,"same words in independent specification")
    # Compare without modular addition: source_len <= packet_len - 235 under valid_lengths.
    room = z.And(z.ULE(source_len,a-235),z.UGE(source_len,100+12*n))
    expected = z.If(valid_lengths,z.If(header,z.If(room,number(0),number(12)),number(11)),number(10))
    proof = []
    def ask(label,term,want="unsat"):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(term)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        result = str(solver.check())
        require(result==want,"guard obligation "+label+": "+result)
        proof.append(dict(name=label,result=result,query_sha256=digest(query)))
    ask("all_lengths_fields_and_first_error",answer!=expected)
    ask("word_read_outside_buffer",z.Or(*(z.And(pred,z.ULT(lengths[buf],pos+8)) for buf,pos,pred in accesses)))
    ask("missing_declaration_can_reach_compare",z.And(answer==0,plan==0))
    ask("wrong_type_can_reach_compare",z.And(answer==0,z.Or(word("app",99)!=1,
        *(z.And(z.UGT(n,i),z.Or(word("plan",16+16*i)!=1,word("app",107+8*i)!=1)) for i in range(6)))))
    ask("wrapped_source_extent_can_reach_compare",z.And(answer==0,z.UGT(source_len,a)))
    ask("header_read_range",z.And(answer==0,z.Or(z.ULT(a-source_len,235),z.UGT(100+n*12,256),
                                                  z.UGT(a-source_len+100+12*n,a))))
    for i in range(1,7):
        ask("possible_arity_"+str(i),z.And(answer==0,n==i),"sat")
    for code in (10,11,12):
        ask("possible_refusal_"+str(code),answer==code,"sat")
    checkout(root)
    return dict(schema="hia.external.link-start.guard.v1",core_sha256=CORE,checkout=CHECKOUT,solver=_solver_identity(z),
                stop_before="match_header.check",visits=visits,accesses=[[b,i] for b,i,_ in accesses],
                queries=proof,whole_controller_proved=False,generated_target_invoked=False,
                checker_sha256=digest(read(Path(__file__))))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    sys.stdout.buffer.write(bundle(check(setup(cli.parse_args()))))
