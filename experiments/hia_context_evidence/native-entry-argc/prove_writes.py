"""Derive the entire successful entry rewrite from the actual HIA Core store sequence."""
from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import (CAP,CHECKOUT,CORE,HERE,bundle,checkout,digest,read,require,setup)
from emit import program


def check(root):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver")
    functions = {f["name"]:f for f in program(root).as_dict()["functions"]}
    # Preconditions checked by install before commit. The old body displacement
    # is positive and its target is in the original RX interval.
    base,end,limit,disp = z.BitVecs("image_offset old_rx_end bound old_rel32",64)
    inputs = {offset:z.BitVec("plan_word_"+str(offset),64) for offset in (40,56,72,88,104)}
    domain = (z.UGE(base,16+1077),z.ULE(base,16+8245),z.UGE(limit,1),z.ULE(limit,255),
              z.ULE(end,4016),z.ULE(disp,0xffffffff),z.UGE(243+disp,256),z.ULT(243+disp,end))
    def u(value):
        return z.BitVecVal(value,64)
    def concrete(value):
        term = z.simplify(value)
        require(z.is_bv_value(term),"expected a fixed displacement")
        return term.as_long()
    def byte_slice(value,n):
        return [z.Extract(8*i+7,8*i,value) for i in range(n)]
    copies,stores,loads,visited = [],[],[],[]
    output = {}
    def evaluate(name,label,params):
        require((name,label) in (("install","commit"),("launch_code","entry"),("word","entry"),
                                 ("put_word","entry")) and len(visited)<64,"exact successful rewrite subset")
        visited.append([name,label])
        block, = [b for b in functions[name]["blocks"] if b["id"]==label]
        env = {p["name"]:v for p,v in zip(block["params"],params,strict=True)}
        for ins in block["ops"]:
            op,attrs = ins["op"],ins["attrs"]
            a = [env[k] for k in ins["args"]]
            result = None
            if op=="const":
                result = u(attrs["value"])
            elif op=="int.cast":
                require(attrs=={"mode":"wrap"} and ins["out"][0]["type"]=="usize","identity cast to 64-bit usize")
                result, = a
            elif op=="int.add.wrap":
                result = a[0]+a[1]
            elif op=="int.mul.wrap":
                result = a[0]*a[1]
            elif op=="buffer.copy_range":
                dst,src,at,origin,width = a
                require((dst,src)==("output","previous") and not stores,"whole buffer copies before patches")
                copies.append((at,origin,width))
            elif op=="buffer.load.u64.le":
                require(a[0]=="plan","only immutable plan reads")
                offset = concrete(a[1])
                loads.append(offset)
                result = inputs[offset]
            elif op=="buffer.store.u64.le":
                dst,pos,value = a
                require(dst=="output" and len(copies)==2,"patch only the destination")
                offset = concrete(pos-base)
                stores.append(offset)
                # Later stores overwrite the suffix bytes of earlier overlapping stores.
                for j,term in enumerate(byte_slice(value,8)):
                    output[offset+j] = term
            elif op=="call":
                target = attrs["function"]
                result = evaluate(target,functions[target]["entry"],a)
            else:
                raise ValueError("unmodeled Core opcode")
            if result is None:
                require(not ins["out"],"no return value")
            else:
                field, = ins["out"]
                require(field["type"] in ("u64","usize") or (field["type"]=="u32" and concrete(result)==0),
                        "64-bit arithmetic or zero success")
                env[field["name"]] = result
        term = block["term"]
        require(term["op"]=="ret" and len(term["values"])<=1,"straight-line helpers")
        if term["values"]:
            return env[term["values"][0]]
    success = evaluate("install","commit",["previous","plan","output",limit,base,end,disp])
    require(concrete(success)==0 and loads==[40,56,72,88,104] and len(copies)==2
            and all(x+8<=112 for x in loads) and set(output)==set(range(96,112))|set(range(232,336)),
            "exact input and output footprint")
    expected = []
    def literal(raw):
        expected.extend(z.BitVecVal(x,8) for x in bytes.fromhex(raw))
    literal("31 ed 48 8b 3c 24 48 81 ff")
    expected.extend(byte_slice(limit,4))
    literal("77 47 48 83 e4 f0")
    for op,value in zip(("48 be","48 ba","48 b9","49 b8","49 b9"),inputs.values(),strict=True):
        literal(op)
        expected.extend(byte_slice(value,8))
    literal("e8")
    # The wrapper moves from 243 + old_rel32 to 243 + old_rel32 + 80.
    expected.extend(byte_slice(243+disp+80-306,4))
    literal("48 89 c7 b8 3c 00 00 00 0f 05 0f 0b bf 7d 00 00 00 eb f0")
    literal("00 "*11)
    require(len(expected)==104,"complete startup interval")
    queries = []
    def ask(name,bad,want="unsat"):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(*domain,bad)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        result = str(solver.check())
        require(result==want,name+" "+result)
        queries.append(dict(name=name,result=result,query_sha256=digest(query)))
    def claim(name,*facts):
        ask(name,z.Not(z.And(*facts)))
    ask("lowest_target",z.And(base==1093,limit==1,end==257,disp==13),"sat")
    ask("highest_target",z.And(base==8261,limit==255,end==4016,disp==3772),"sat")
    claim("preserve_prefix_and_move_text",
          *(actual==expected_value for row,spec in zip(copies,((0,0,base+232),(base+336,base+256,3760)),strict=True)
            for actual,expected_value in zip(row,spec,strict=True)),
          z.ULE(end+80,4096),z.ULE(base+4096,CAP),z.UGE(base+4096,base))
    claim("all_reads_writes_bounded",
          *(z.And(z.UGE(pos+width,pos),z.ULE(pos+width,CAP)) for dst,src,width in copies for pos in (dst,src)),
          *(z.And(z.UGE(base+pos,base),z.ULE(base+pos+8,base+4096)) for pos in stores))
    claim("rx_sizes",*(output[pos+i]==v for pos in (96,104) for i,v in enumerate(byte_slice(end+80,8))))
    claim("exact_stub_and_padding",*(output[232+i]==v for i,v in enumerate(expected)))
    rel = z.SignExt(32,z.Concat(*(output[i] for i in range(305,301,-1))))
    claim("rel32_lands_on_same_wrapper",306+rel==243+disp+80,z.UGE(306+rel,336),z.ULT(306+rel,end+80))
    ask("negative_stale_displacement",306+rel!=306+disp,"sat")
    ask("negative_truncated_constant",z.And(inputs[40]==u(-1),output[260]!=0),"sat")
    checkout(root)
    return dict(schema="hia.external.argc.writes.v1",checkout=CHECKOUT,core_sha256=CORE,
                solver=_solver_identity(z),queries=queries,store_offsets=stores,plan_loads=loads,
                copied_regions=len(copies),patched_bytes=len(output),visited=visited,
                checker_sha256=digest(read(Path(__file__))),whole_controller_proved=False,target_invoked=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    sys.stdout.buffer.write(bundle(check(setup(cli.parse_args()))))
