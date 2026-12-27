"""Local event-trace proofs for the real Core ELF writer, not the target ISA."""
from argparse import ArgumentParser
import operator
import os
from pathlib import Path
import struct
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import CORE,SOURCE,CHECKOUT,checkout
from corpus import RESERVED,require,digest,bundle


def prove(program):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    blocks = {f["name"]:{b["id"]:b for b in f["blocks"]} for f in program.as_dict()["functions"]}
    operations = {"int.add.wrap":operator.add,"bit.and":operator.and_,
         "compare.eq":operator.eq,"compare.ne":operator.ne,"compare.ge":z.UGE,"compare.gt":z.UGT,
         "compare.lt":z.ULT,"compare.le":z.ULE,"bool.and":z.And,"bool.or":z.Or,"select":z.If}
    def u(n):
        return z.BitVecVal(n,64)
    def sym(name):
        return z.BitVec(name,64)
    def span(x,low,high):
        return z.And(z.UGE(x,low),z.ULE(x,high))
    n,m,i = map(sym,("text_length","name_length","index"))
    readbyte = z.BitVec("byte",8)
    readword = sym("copy_word")
    inputs = {4160:m,**{4168+8*k:sym("q"+str(k)) for k in range(4)}}
    q = [inputs[4168+8*k] for k in range(4)]
    extents = {s:sym(s+"_len") for s in ("source","work","out")}
    produced,packaged,lexical,blocked = map(sym,("producer","packager","lexical","blocked"))
    summaries = {"wipe":u(0),"produce":produced,"elf_object":packaged,"elf_name":lexical,
                 "reserved_name":blocked,"clear_object":u(0),"copy_body":u(0),
                 "copy_name":u(0),"publish_object":u(0)}
    checks = []
    def ask(name,assertions,want):
        s = z.Solver()
        s.set(timeout=15000)
        s.add(*assertions)
        raw = (s.sexpr()+"\n(check-sat)\n").encode()
        result = str(s.check())
        require(result==want,name+": "+result)
        checks.append(dict(name=name,result=result,query_sha256=digest(raw)))
    def claim(name,domain,props):
        ask(name+".domain",[domain],"sat")
        ask(name+".violation",[domain,z.Not(z.And(*props))],"unsat")

    def walk(fn,start,args,caller=None):
        paths = []
        def step(label,params,guard,events,depth):
            require(depth<=7,"unexpected edge")
            block = blocks[fn][label]
            env = {p["name"]:a for p,a in zip(block["params"],params,strict=True)}
            events = list(events)
            for op in block["ops"]:
                kind = op["op"]
                vals = [env[v] for v in op["args"]]
                value = None
                if kind=="const":
                    width = {"u8":8,"u32":32,"u64":64,"usize":64}[op["out"][0]["type"]]
                    value = z.BitVecVal(op["attrs"]["value"],width)
                elif kind in operations:
                    value = operations[kind](*vals)
                elif kind=="int.cast":
                    require(op["attrs"]=={"mode":"wrap"},"cast")
                    width = {"usize":64,"u32":32}[op["out"][0]["type"]]
                    value = z.Extract(width-1,0,vals[0])
                elif kind=="buffer.len":
                    value = extents[vals[0]]
                elif kind in ("buffer.load","buffer.load.u64.le"):
                    events.append((kind,*vals))
                    if kind=="buffer.load":
                        value = readbyte
                    elif vals[0]=="source":
                        value = inputs[z.simplify(vals[1]).as_long()]
                    else:
                        require(caller in ("elf_object","publish_object"),"word read site")
                        value = n if caller=="elf_object" else readword
                elif kind in ("buffer.store","buffer.store.u64.le"):
                    events.append((kind,*vals))
                elif kind=="call":
                    target = op["attrs"]["function"]
                    if target in summaries:
                        events.append((target,*vals))
                        value = summaries[target]
                    else:
                        (path,exit_kind,results,nested), = walk(target,"entry",vals,fn)
                        require(z.is_true(path) and exit_kind=="ret","straight-line callee")
                        value, = results
                        events.extend(nested)
                else:
                    raise ValueError(kind)
                if value is None:
                    require(not op["out"],"result required")
                else:
                    slot, = op["out"]
                    env[slot["name"]] = value
            term = block["term"]
            if term["op"]=="ret":
                paths.append((guard,"ret",tuple(env[k] for k in term["values"]),events))
                return
            if term["op"]=="branch":
                cond = env[term["cond"]]
                edges = [(cond,term["then"]),(z.Not(cond),term["else"])]
            else:
                require(term["op"]=="jump","terminator")
                edges = [(True,term)]
            for condition,edge in edges:
                dst = edge["target"]
                values = tuple(env[k] for k in edge["args"])
                path = z.And(guard,condition)
                if dst=="loop":
                    paths.append((path,dst,values,events))
                else:
                    step(dst,values,path,events,depth+1)
        step(start,args,z.BoolVal(True),[],0)
        return paths

    def same(actual,wanted):
        props = [True]
        for row,spec in zip(actual,wanted,strict=True):
            for a,b in zip(row,spec,strict=True):
                if type(b) is str:
                    require(type(a) is str and a==b,"event or buffer identity")
                else:
                    props.append(a==b)
        return z.And(*props)

    def trace(fn,start,args,domain,wanted):
        actual = walk(fn,start,args)
        props = [z.Or(*(x[0] for x in actual))]
        for (path,dest,result,events),(when,target,values,spec,extra) in zip(actual,wanted,strict=True):
            require(dest==target,"trace endpoint")
            props.extend((path==when,z.Implies(path,z.And(same([result],[values]),same(events,spec),*extra))))
        claim(fn+"."+start,domain,props)

    S,W,O = "source","work","out"
    R,T = "buffer.load.u64.le","buffer.store.u64.le"
    B,D = "buffer.load","buffer.store"
    on = z.BoolVal(True)
    # Top-level control. produce is still a stated contract; output is not one of its arguments.
    shape = z.And(extents[S]==4296,extents[W]==4800,extents[O]==1432)
    begin,end = [("wipe",W),("produce",S,W)],[("wipe",W)]
    trace("object_loop","entry",(S,W,O),z.And(z.ULE(produced,12),z.ULE(packaged,14)),[
        (z.And(shape,produced==0),"ret",(z.Extract(31,0,packaged),),begin+[("elf_object",S,W,O)]+end,[]),
        (z.And(shape,produced!=0),"ret",(z.Extract(31,0,produced),),begin+end,[]),
        (z.Not(shape),"ret",(1,),[],[])])
    # Symbol checks use byte comparisons and do not treat NUL as a terminator.
    chars = span(m,1,128)
    trace("elf_name","entry",(S,m),on,[(chars,"loop",(S,m,0),[],[]),
                                      (z.Not(chars),"ret",(13,),[],[])])
    alpha = z.Or(span(readbyte,65,90),span(readbyte,97,122),readbyte==95)
    valid = z.If(z.ULT(i,m),z.Or(alpha,z.And(i!=0,span(readbyte,48,57))),readbyte==0)
    fetch = [(B,S,4168+i)]
    trace("elf_name","loop",(S,m,i),z.And(chars,z.ULT(i,128)),[
        (z.And(valid,i!=127),"loop",(S,m,i+1),fetch,[z.ULT(128-i-1,128-i),z.ULT(i+1,128)]),
        (z.And(valid,i==127),"ret",(blocked,),fetch+[("reserved_name",S,m)],[]),
        (z.Not(valid),"ret",(13,),fetch,[])])
    octets = [z.Extract(8*(j%8)+7,8*(j%8),q[j//8]) for j in range(32)]
    padded = z.And(chars,*[(b!=0)==z.ULT(j,m) for j,b in enumerate(octets)])
    def prefix(name):
        return z.And(*(octets[k]==b for k,b in enumerate(name.encode())))
    reserved = z.Or(prefix("__hia_"),*[z.And(m==len(name),prefix(name)) for name in sorted(RESERVED)])
    trace("reserved_name","entry",(S,m),padded,[
        (True,"ret",(z.If(reserved,u(14),u(0)),),[(R,S,4168+j*8) for j in range(4)],[])])
    # ELF layout and static field stores. Independently derive offsets by rounded division.
    def align(k):
        return z.UDiv(k+7,8)*8
    symtab = align(64+n)
    strings = symtab+72
    labels = strings+m+2
    note = labels+60
    table = align(note)
    size = table+448
    textok = span(n,1,644)
    good = z.And(textok,chars)
    def qword(fmt,*args):
        return int.from_bytes(struct.pack("<"+fmt,*args),"little")
    layout = [("clear_object",W),
        (T,W,0,qword("4s4B",b"\x7fELF",2,1,1,0)),(T,W,16,qword("HHI",1,62,1)),(T,W,40,table),
        (T,W,48,qword("IHH",0,64,0)),(T,W,56,qword("4H",0,64,7,5)),
        ("copy_body",W,n),(T,W,symtab+24,qword("IBBH",0,3,0,1)),
        (T,W,symtab+48,qword("IBBH",1,18,0,1)),(T,W,symtab+64,n),("copy_name",S,W,strings,m)]
    names = b"\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    for p in range(0,len(names),8):
        layout.append((T,W,labels+p,int.from_bytes(names[p:p+8],"little")))
    entries = [(b".text",1,6,64,n,0,0,16,0),(b".rela.text",4,0,symtab,0,3,1,8,24),
               (b".symtab",2,0,symtab,72,4,2,8,24),(b".strtab",3,0,strings,m+2,0,0,1,0),
               (b".shstrtab",3,0,labels,60,0,0,1,0),(b".note.GNU-stack",1,0,note,0,0,0,1,0)]
    for k,(section,kind,flags,offset,length,link,info,a,stride) in enumerate(entries,1):
        tag = qword("II",names.index(b"\0"+section+b"\0")+1,kind)
        for delta,value in ((0,tag),(8,flags),(24,offset),(32,length),(40,qword("II",link,info)),(48,a),(56,stride)):
            layout.append((T,W,table+64*k+delta,value))
    layout.append(("publish_object",W,O,size))
    reads = [(R,W,0),(R,S,4160)]
    inspect = reads+[("elf_name",S,m)]
    success = z.And(textok,lexical==0)
    domain = z.And(z.Or(lexical==0,lexical==13,lexical==14),z.Implies(lexical==0,chars))
    trace("elf_object","entry",(S,W,O),domain,[
        (success,"ret",(0,),inspect+layout,[span(size,8,1424),size%8==0]),
        (False,"ret",(12,),inspect,[]),
        (z.And(textok,lexical!=0),"ret",(lexical,),inspect,[]),
        (z.Not(textok),"ret",(12,),reads,[])])
    claim("storage_ranges",good,[z.UGE(symtab,n+64),z.ULT(symtab,n+72),
          z.UGE(table,note),z.ULT(table,note+8),z.ULE(labels+64,table+64),span(size,8,1424),
          z.ULE(4096+n,4800),z.ULE(4168+m,4296),z.ULE(size+8,1432),
          *[z.ULE(entry[2]+8,size) for entry in layout if entry[0]==T]])
    # Initial state and single-step induction for each loop. Every returning path includes its last store.
    def loop(fn,args,carried,limit,stride,events,props,end=(),extra=()):
        inv = z.And(good,z.ULT(i,limit),z.URem(i,stride)==0)
        new = i+stride
        trace(fn,"entry",args,good,[(True,"loop",(*carried,0),[],[z.UGT(limit,0),z.URem(limit,stride)==0])])
        trace(fn,"loop",(*carried,i),inv,[
            (z.ULT(new,limit),"loop",(*carried,new),events,[*props,z.ULT(limit-new,limit-i),
                                                       z.URem(new,stride)==0]),
            (new==limit,"ret",(0,),events+list(end),[*props,*extra])])
    loop("clear_object",(W,),(W,),u(1424),8,[(T,W,i,0)],[z.ULE(i+8,1424)])
    loop("copy_body",(W,n),(W,n),n,1,[(B,W,4096+i),(D,W,64+i,readbyte)],
         [z.ULT(4096+i,4800),z.ULT(64+i,symtab)])
    loop("copy_name",(S,W,strings,m),(S,W,strings+1,m),m,1,[(B,S,4168+i),(D,W,strings+1+i,readbyte)],
         [z.ULT(4168+i,4296),z.ULT(strings+1+i,labels-1)])
    loop("publish_object",(W,O,size),(W,O,size),size,8,[(R,W,i),(T,O,i+8,readword)],
         [z.ULE(i+8,1424),z.ULE(i+16,1432)],end=[(T,O,0,size)])
    ask("negative_size_limit",[good,z.UGT(size,1423)],"sat")
    ask("negative_unaligned_table",[good,note!=table],"sat")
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
    path = HERE/"object_loop.hepta"
    source = path.read_bytes()
    program = assemble_program(source)
    require(digest(source)==SOURCE and program.sha256==CORE,"controller differs")
    report = prove(program)
    report.update(schema="hia.external.object-loop.local-obligations.v1",checkout=CHECKOUT,core_sha256=CORE,
                  source_sha256=SOURCE,checker_sha256=digest(Path(__file__).read_bytes()))
    require(path.read_bytes()==source,"source changed")
    checkout(root)
    sys.stdout.buffer.write(bundle(report))


if __name__=="__main__":
    main()
