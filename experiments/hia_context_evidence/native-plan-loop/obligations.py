"""Local induction and framing obligations read from the checked HIA Core.
No emission, emulation or host invocation."""
from argparse import ArgumentParser
import operator
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import SOURCE,CORE,CHECKOUT,require,digest,bundle,checkout


def prove(program):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    fns = {f["name"]:f for f in program.as_dict()["functions"]}
    blocks = {key:{b["id"]:b for b in f["blocks"]} for key,f in fns.items()}
    def u(n):
        return z.BitVecVal(n,64)
    def sym(name):
        return z.BitVec(name,64)
    def logical(*items):
        return z.And(*items)
    operations = {"int.add.wrap":operator.add,"int.sub.wrap":operator.sub,"int.mul.wrap":operator.mul,
                  "bit.and":operator.and_,"bit.or":operator.or_,"compare.eq":operator.eq,
                  "compare.ne":operator.ne,"compare.gt":z.UGT,"compare.ge":z.UGE,
                  "compare.lt":z.ULT,"compare.le":z.ULE,"bool.and":z.And,"bool.or":z.Or}
    cursor,word,payload = map(sym,("cursor","record","payload"))
    lengths = {name:sym(name+"_extent") for name in ("source","work","out")}
    produced,committed = sym("producer_status"),sym("commit_status")
    next_byte = z.BitVec("source_byte",8)
    checks = []

    def ask(name,assertions,expected):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*assertions)
        raw = (solver.sexpr()+"\n(check-sat)\n").encode()
        actual = str(solver.check())
        require(actual==expected,"failed obligation "+name+" "+actual)
        checks.append({"name":name,"result":actual,"query_sha256":digest(raw)})
    def obligation(name,domain,properties):
        ask(name+".domain",[domain],"sat")
        ask(name+".violation",[domain,z.Not(logical(*properties))],"unsat")

    def walk(function,start,inputs):
        # Stop on the first subsequent loop header. This exposes the exact
        # induction step and exit, without assuming an unrolling depth.
        outcomes = []
        def block(label,args,guard,events,depth):
            require(depth<=8,"unreviewed edge")
            b = blocks[function][label]
            env = {p["name"]:v for p,v in zip(b["params"],args,strict=True)}
            events = list(events)
            for op in b["ops"]:
                kind = op["op"]
                values = [env[a] for a in op["args"]]
                result = None
                if kind=="const":
                    result = z.BitVecVal(op["attrs"]["value"],32 if op["out"][0]["type"]=="u32" else 64)
                elif kind in operations:
                    result = operations[kind](*values)
                elif kind=="int.cast":
                    require(op["attrs"]=={"mode":"wrap"},"checked cast")
                    result = values[0] if op["out"][0]["type"]=="usize" else z.Extract(31,0,values[0])
                elif kind=="int.shr.checked":
                    require(z.is_bv_value(values[1]) and values[1].as_long()<64,"variable shift")
                    result = z.LShR(*values)
                elif kind=="buffer.len":
                    result = lengths[values[0]]
                elif kind in ("buffer.load","buffer.load.u64.le"):
                    events.append((kind,*values))
                    result = next_byte if kind=="buffer.load" else cursor
                elif kind in ("buffer.store","buffer.store.u64.le"):
                    events.append((kind,*values))
                elif kind=="call":
                    callee = op["attrs"]["function"]
                    if callee in ("peek","poke"):
                        (path,exit_kind,outputs,trace), = walk(callee,"entry",values)
                        require(exit_kind=="ret" and z.is_true(path),"unconditional word helper")
                        result, = outputs
                        events.extend(trace)
                    else:
                        # The caller is verified against these stated callee contracts.
                        require(function=="plan_loop" and callee in ("wipe","produce","commit"),"unreviewed call")
                        events.append((callee,*values))
                        result = {"wipe":u(0),"produce":produced,"commit":committed}[callee]
                else:
                    raise ValueError("unreviewed instruction "+kind)
                if result is not None:
                    target, = op["out"]
                    env[target["name"]] = result
                else:
                    require(not op["out"],"missing symbolic result")
            term = b["term"]
            if term["op"]=="ret":
                outcomes.append((guard,"ret",tuple(env[n] for n in term["values"]),events))
                return
            if term["op"]=="branch":
                cond = env[term["cond"]]
                edges = [(cond,term["then"]),(z.Not(cond),term["else"])]
            else:
                require(term["op"]=="jump","unexpected edge")
                edges = [(z.BoolVal(True),term)]
            for condition,edge in edges:
                target = edge["target"]
                params = tuple(env[n] for n in edge["args"])
                path = z.And(guard,condition)
                if target=="loop":
                    outcomes.append((path,target,params,events))
                else:
                    block(target,params,path,events,depth+1)
        block(start,inputs,z.BoolVal(True),[],0)
        return outcomes

    def event(trace,pattern):
        require(len(trace)==len(pattern),"event count")
        properties = []
        for item,expected in zip(trace,pattern,strict=True):
            for v,w in zip(item,expected,strict=True):
                if type(w) is str:
                    require(type(v) is str and v==w,"different call or buffer")
                else:
                    properties.append(v==w)
        return logical(True,*properties)

    def checkpaths(name,domain,paths,conditions):
        require(len(paths)==len(conditions),"unexpected paths")
        props = [z.Or(*(p[0] for p in paths))]
        for (guard,exit_kind,values,trace),(wanted,exit_name,outputs,events,extra) in zip(paths,conditions,strict=True):
            require(exit_kind==exit_name,"unexpected exit")
            props.append(guard==wanted)
            props.append(z.Implies(guard,logical(event([values],[outputs]),event(trace,events),*extra)))
        obligation(name,domain,props)

    # Each verified record is appended with two stores. The second may
    # overwrite high record bits but must begin after the entire prefix.
    n = z.ZeroExt(56,z.Extract(39,32,word))
    k = z.ZeroExt(40,z.Extract(63,40,word))
    skipped = word==(1<<48)
    valid = logical(z.UGE(n,1),z.ULE(n,4),z.Or(k==0,k==1,k==4,k==8),
                    z.ULE(n+k,u(644)-cursor))
    domain = z.ULE(cursor,644)
    reads = [("buffer.load.u64.le","work",0)]
    writes = [("buffer.store.u64.le","work",4096+cursor,word),
              ("buffer.store.u64.le","work",4096+cursor+n,payload),
              ("buffer.store.u64.le","work",0,cursor+n+k)]
    paths = walk("append_bytes","entry",("work",word,payload))
    checkpaths("append_records",domain,paths,[
        (skipped,"ret",(0,),[],[]),
        (valid,"ret",(0,),reads+writes,[z.ULE(cursor+n+8+4096,4800),z.ULE(cursor+n+k,644),
                                      z.UGT(cursor+n+k,cursor)]),
        (z.Not(z.Or(skipped,valid)),"ret",(12,),reads,[])])
    # Check little-endian concatenation at each possible committed byte using
    # byte extracts, independently of the packed prefix-length representation.
    for prefix in range(1,5):
        for suffix in (0,1,4,8):
            def octet(value,index):
                return z.Extract(8*index+7,8*index,value)
            sequential = [octet(word,i) for i in range(8)]+[z.BitVecVal(0,8)]*prefix
            sequential[prefix:prefix+8] = [octet(payload,i) for i in range(8)]
            expected = z.Concat(z.Extract(8*suffix-1,0,payload),z.Extract(8*prefix-1,0,word)) if suffix else z.Extract(8*prefix-1,0,word)
            observed = z.Concat(*reversed(sequential[:prefix+suffix])) if prefix+suffix>1 else sequential[0]
            obligation(f"little_endian_{prefix}_{suffix}",logical(domain,valid,n==prefix,k==suffix),
                       [observed==expected,z.ULE(cursor+prefix+suffix,644)])

    # The loop rank is length-index. It is positive at every load/store,
    # strictly decreases on the backedge, and reaches zero only at publication.
    success = logical(z.UGE(cursor,1),z.ULE(cursor,644))
    checkpaths("commit_entry",True,walk("commit","entry",("work","out")),[
        (success,"loop",("work","out",cursor,0),reads,[]),
        (z.Not(success),"ret",(12,),reads,[])])
    index = sym("index")
    live = logical(success,z.ULT(index,cursor))
    transfer = [("buffer.load","work",4096+index),("buffer.store","out",8+index,next_byte)]
    bounds = [z.ULT(4096+index,4800),z.UGE(8+index,8),z.ULT(8+index,656)]
    checkpaths("commit_step",live,walk("commit","loop",("work","out",cursor,index)),[
        (z.ULT(index+1,cursor),"loop",("work","out",cursor,index+1),transfer,
         bounds+[z.ULT(cursor-(index+1),cursor-index),z.UGT(cursor-(index+1),0)]),
        (index+1==cursor,"ret",(0,),transfer+[("buffer.store.u64.le","out",0,cursor)],bounds)])
    checkpaths("wipe_entry",True,walk("wipe","entry",("work",)),[
        (True,"loop",("work",0),[],[])])
    store = [("buffer.store.u64.le","work",index,0)]
    aligned = logical(z.ULT(index,4800),(index&7)==0)
    checkpaths("wipe_step",aligned,walk("wipe","loop",("work",index)),[
        (z.ULT(index+8,4800),"loop",("work",index+8),store,
         [z.ULT(4800-(index+8),4800-index),((index+8)&7)==0]),
        (index+8==4800,"ret",(0,),store,[])])

    shape = logical(lengths["source"]==4160,lengths["work"]==4800,lengths["out"]==656)
    begin = [("wipe","work"),("produce","source","work")]
    finish = [("wipe","work")]
    checkpaths("public_entry",logical(z.ULE(produced,12),z.Or(committed==0,committed==12)),
               walk("plan_loop","entry",("source","work","out")),[
        (logical(shape,produced==0),"ret",(z.Extract(31,0,committed),),
         begin+[("commit","work","out")]+finish,[]),
        (logical(shape,produced!=0),"ret",(z.Extract(31,0,produced),),begin+finish,[]),
        (z.Not(shape),"ret",(1,),[],[])])
    # Owner-table lemma. An older writer admitted at p cannot interfere with any later write.
    last,pos,future,old,dst,first = map(sym,("last","position","future","old","dest","first"))
    def safe(at):
        return z.Or(old!=dst,old==16,z.ULT(last,at),logical(last==at,old==first))
    obligation("superseded_owner",logical(safe(pos),old==dst,old!=16,z.ULT(pos,future)),[z.ULT(last,future)])
    # These are explicit layout lemmas, not extracted safety of all indexing paths.
    a,c,i,d = map(sym,("arity","count","value","register"))
    obligation("offset_ranges",logical(z.UGE(a,1),z.ULE(a,6),z.ULE(c,64),
               z.UGT(i,a),z.ULE(i,a+c),z.ULE(d,16),z.UGE(pos,1),z.ULE(pos,c)),[
                z.ULE((i-a)*64+32,4160),z.ULE(pos*64+64,4160),z.ULE(i*48+48,3456),
                z.UGE(3456+d*8,3456),z.ULE(3456+d*8+8,4096)])
    ask("negative_reusing_live_owner",[old==dst,old!=16,old==first,z.UGT(last,pos),z.Not(safe(pos))],"sat")
    ask("negative_publish_one_byte_early",[live,index+2==cursor,index+1!=cursor],"sat")
    return {"checks":checks,"solver":_solver_identity(z),"timeout_per_query_ms":15000,
            "whole_controller_proved":False,"generated_target_invoked":False,"machine_code_executed":False}


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",type=Path)
    args = cli.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            k.startswith(("HIA_","HEPTA_")) for k in os.environ),"use -I -B without selectors")
    os.environ.update({"LC_ALL":"C","PATH":"/usr/bin:/bin","GIT_NO_LAZY_FETCH":"1","GIT_NO_REPLACE_OBJECTS":"1",
                       "GIT_OPTIONAL_LOCKS":"0"})
    root = args.checkout.resolve(strict=True)
    sys.path[:0] = [str(p.resolve(strict=True)) for p in (root,args.solver_dir) if p]
    checkout(root)
    from hepta.hia_agent_assembly import assemble_program
    path = HERE/"plan_loop.hepta"
    source = path.read_bytes()
    program = assemble_program(source)
    require(digest(source)==SOURCE and program.sha256==CORE,"controller differs")
    report = prove(program)
    report.update(schema="hia.external.plan-loop.local-obligations.v1",checkout=CHECKOUT,core_sha256=CORE,
                  source_sha256=SOURCE,checker_sha256=digest(Path(__file__).read_bytes()))
    require(path.read_bytes()==source,"source changed")
    checkout(root)
    sys.stdout.buffer.write(bundle(report))


if __name__=="__main__":
    main()
