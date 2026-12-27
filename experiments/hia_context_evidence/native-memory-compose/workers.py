"""Lift four linked public x86-64 workers to exact byte actions and returns."""
from itertools import combinations
import z3 as z
from profile_v5 import digest,require
from elf_bytes import compare,code,disassembly
from pair_model import Actor,wide

KEYS=("update_byte.base","update_byte.explicit","word_access.explicit","lookup.base")
LABELS="ABCD"


def u64(x):
    return z.BitVecVal(x,64)


def reference(which,addr,rcx,hit,memory):
    """The worker's source-level result at its read snapshot."""
    read=z.Select(memory,addr)
    if which in (0,1):
        new=read+z.Extract(7,0,rcx)
        return z.If(hit,z.ZeroExt(56,new),u64(0)),new
    if which==2:
        word=z.Concat(*(z.Select(memory,addr+i) for i in reversed(range(8))))
        return z.If(word==rcx,u64(1),u64(0)),None
    require(which==3,"one conditional byte lookup")
    return z.If(hit,z.ZeroExt(56,read),u64(256)),None


def lift(env,prior,reports):
    workers,summary=[],[]
    for index,(key,label) in enumerate(zip(KEYS,LABELS,strict=True)):
        item,=[v for v in prior["records"] if v["name"]+"."+v["variant"]==key]
        frozen,=[v for v in reports["actors"] if v["key"]==key]
        name=item["name"]
        obj,final=bytes.fromhex(item["obj_hex"]),bytes.fromhex(item["final_hex"])
        body,meta=compare(name,obj,final)
        listing=disassembly(final,meta,body)
        require(digest(body)==frozen["text_sha256"] and digest(final)==frozen["linked_sha256"]
                and digest(obj)==frozen["object_sha256"] and listing==item["listing"]
                and meta==item["meta"] and item["official"]["status"]=="smt_validated"
                and item["identity"]["core_sha256"]==frozen["core_sha256"]
                and item["identity"]["wrapper_extent"]==frozen["extent"],"pinned worker")
        ops=code(meta,body,listing)
        a=Actor(env,label,name,meta,ops)
        workers.append(a)
        lines={pc:(h,op) for pc,h,op in listing}
        actions=[dict(pc=pc,kind=kind,width=size,encoding=lines[pc][0],instruction=lines[pc][1])
                 for pc,kind,size in a.events]
        require(frozen["operations"]==actions and frozen["extent"]==a.extent,"re-derived access sites")
        summary.append(dict(key=key,label=label,text_sha256=digest(body),text_bytes=len(body),actions=actions,
                            structural_paths=len(a.rows),core_sha256=frozen["core_sha256"],
                            addr=a.address.sexpr(),max_bytes=a.extent,width=a.width))

        guards=[r["path"] for r in a.rows]
        unique=z.And(z.Or(*guards),*[z.Not(z.And(x,y)) for x,y in combinations(guards,2)])
        env.prove(label+"_complete_guards",env.yes,z.And(unique,a.admitted==a.entered,
                  a.normal==z.And(a.entered,z.Not(a.trap)),a.read==a.did_read,a.write==a.did_write))
        env.prove(label+"_actual_span",a.did_read,z.And(wide(a.address)==wide(a.ptr)+wide(a.i),
                  z.ULE(a.held[0],a.touch[0]),z.ULE(a.touch[1],a.held[1]),z.ULT(a.touch[1],1<<64)))
        # This equivalence is for an arbitrary initial array. It will be
        # instantiated again at each possible read time in a shared trace.
        result,stored=reference(index,a.address,a.delta,a.read,env.M)
        expected=env.M if stored is None else z.If(a.write,z.Store(env.M,a.address,stored),env.M)
        returns=[z.Implies(r["path"],z.And(r["rax"]==result,r["memory"]==expected))
                 for r in a.rows if not r["abort"]]
        env.prove(label+"_all_returns_and_memory",a.normal,z.And(*returns))
        env.prove(label+"_abi",z.And(a.normal,a.stack_ok),z.And(*[
            z.Implies(r["path"],z.And(*r["abi"])) for r in a.rows if not r["abort"]]))
        env.witness(label+"_access",a.normal,a.stack_ok,a.did_read)
    return workers,summary
