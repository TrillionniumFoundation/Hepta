"""Fixed static counterexamples. No mutant is eligible for emission or execution."""
from pathlib import Path
from struct import pack_into
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge import need,sha,q,pretty
import bridge as b
import oracle


def put(raw,position,v):
    alt=bytearray(raw)
    pack_into("<Q",alt,position,v)
    need(alt!=raw,"active negative")
    return bytes(alt)


def tiny(arcs):
    from hepta.hia_agent_assembly import assemble_program
    names=["f"+str(i) for i in range(len(arcs))]
    src=["hia-asm.v2 hepta.hia.program.v9 scc_test"]
    for i,targets in enumerate(arcs):
        src.extend([f"fn {names[i]}(x:u64) -> (u64) effects(read,trap) entry(entry)","block entry(*)"])
        arg="x"
        for offset,t in enumerate(targets):
            src.append(f"  r{offset}:u64 = call {names[t]}({arg})")
            arg=f"r{offset}"
        if i==2:
            src.append(f"  val:u64 = int.div.checked({arg},x)")
            arg="val"
        src.extend([f"  ret({arg})","end"])
    return assemble_program(("\n".join(src)+"\n").encode())


def cases(ctrl):
    from hepta.hia_program import verify_program
    from model import wire
    import compose
    sample=tiny([[1],[2],[1,3],[]])
    raw=sample.canonical_bytes
    doc=sample.as_dict()
    h=b.facts(doc)
    code,w,pages,steps=b.split(ctrl,h,raw,(4096,4096))
    need(code==0,"valid recursive group")
    checked=oracle.audit(doc,w)
    need(checked["recursive_groups"]==[["f1","f2"]] and checked["blocked"]==1 and q(w,0)!=2,
         "group kept together")
    need([q(w,1096+128*(q(w,1080+128*i)-1)) for i in range(4)]==[8,8,8,0],"loop closure")
    passed=[verify_program(p) for p in pages]
    receipt=b.receipt(doc,passed)
    need(b.accept(ctrl,h,w,receipt)[0]==0,"positive acceptance")
    # Both isolated pages pass the core checker at a forbidden cut.
    forced=[verify_program(wire(x)) for x in compose.project(doc,(2,2))]
    deny,forced_steps=b.accept(ctrl,h,w,b.receipt(doc,forced))
    need(deny==25 and q(w,49152+40*2+24)==1,"split SCC refused")
    failed={}
    def refuse(label,metadata,data,want,caps=(4096,4096)):
        status,state,blobs,cost=b.split(ctrl,metadata,data,caps)
        need(status==want and not blobs,"refusal "+label+" got "+str(status))
        failed[label]=dict(code=status,metadata=sha(metadata),src=sha(data),steps=cost)
        return state
    cycle=tiny([[1],[0]])
    state=refuse("only_cut_divides_cycle",b.facts(cycle.as_dict()),cycle.canonical_bytes,14)
    impossible=oracle.audit(cycle.as_dict(),state)
    disconnected=tiny([[1],[],[2]])
    refuse("unreachable_definition",b.facts(disconnected.as_dict()),disconnected.canonical_bytes,13)
    refuse("short_table",h[:500],raw,1)
    refuse("edge_count",put(h,8,5),raw,2)
    refuse("extent_delimiter",put(h,16,0),raw,3)
    refuse("overlapping_definition",put(h,128+192,14),raw,4)
    refuse("overflowing_parameter_span",put(h,232,2**64-1),raw,5)
    refuse("definition_exceeds_cap",put(h,144,262145),raw,6)
    refuse("duplicate_name_rank",put(h,128+192+64,0),raw,7)
    refuse("undeclared_intrinsic",put(h,184,4),raw,8)
    refuse("unknown_formal_type",put(h,168,0),raw,9)
    refuse("unresolved_target",put(h,65536,4),raw,10)
    refuse("argument_type",put(h,65544,q(h,65544)^(1<<8)),raw,11)
    refuse("result_type",put(h,65544,q(h,65544)^(1<<4)),raw,11)
    refuse("arity",put(h,65544,q(h,65544)^1),raw,11)
    refuse("missing_callee_effect",put(h,176,8),raw,12)
    refuse("no_cut_fits",put(put(h,144,262144),336,262144),raw,14)
    refuse("one_short_page",h,raw,15,(q(w,56),q(w,64)-1))
    accepts={}
    for label,buf,expected in (
       ("short_receipt",receipt[:7],20),
       ("missing_owner",put(receipt,0,0),21),
       ("missing_import",put(receipt,0,q(w,0)),22),
       ("surplus_import",put(receipt,0,q(receipt,0)+1),23),
       ("appended_bytes",receipt+b"x",24),
       ("owner_collision",put(receipt,16,1),25),
       ("wrong_role",put(receipt,24,1),25),
       ("formal_type",put(receipt,32,q(receipt,32)^16),26),
       ("declared_effect",put(receipt,40,8),27),
       ("last_identity_byte",receipt[:-1]+bytes([receipt[-1]^1]),28)):
        actual,cost=b.accept(ctrl,h,w,buf)
        need(actual==expected,label+" got "+str(actual))
        accepts[label]=dict(code=actual,steps=cost,page_table=sha(buf))
    return dict(small=dict(source=sample.sha256,steps=steps,projection=checked,pages=[v.sha256 for v in passed],
                           forced_pages=[v.sha256 for v in forced],forced_status=deny,forced_steps=forced_steps,
                           closure=[8,8,8,0]),unsplittable=impossible,split=failed,accept=accepts)


def main():
    args,c,*_=b.setup()
    ctrl,identity=b.kernel()
    result=cases(ctrl)
    c.parent.checkout(c.h)
    return dict(program=identity,controls=result,mutants_invoked=False,emission=False)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
