"""Exact HIA owned decoder/caps, allocation/loan CFG and source-bound lemmas."""
from pathlib import Path
import argparse,hashlib,json,sys,time,importlib.util
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import z3
import generate
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE,buffer_observation
from hepta.hia_json_decode_native import arena_sizes
CORE="ef55cd3ea0f8fbc68eeb54d0ab7cdcd7e1eeac8059f94cae95b944276917d19b"
CAPS={"owned_wire_128k":(131072,8192,16,720960),"owned_wire_1m":(1048576,524289,128,38797432)}
MANIFEST=tuple((n,1<<20) for n in sorted(CAPS))
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def contract(raw):
    p=assemble_program(raw);require(p.sha256==CORE and raw==generate.make_source(),"exact reviewed native owner Core/source drift")
    fs={f["name"]:f for f in p.as_dict()["functions"]}
    decoder=assemble_program((ROOT/"examples/hia_bootstrap/json_decode.hepta").read_bytes()).as_dict()
    require(all(fs[n["name"]]==n for n in decoder["functions"]),"exact existing decoder bodies differ")
    old=assemble_program((HERE.parent/"hia_ndu_q32_wire_binding_20261224/q32_wire_binding.hepta").read_bytes()).as_dict()
    require({n["name"] for n in old["functions"] if fs[n["name"]]!=n}=={"arena_ok"},"more than reviewed private used extent/caps changed")
    b={n["id"]:n for n in fs["owned_bind"]["blocks"]}
    require(b["allocate_arena"]["ops"][0]["op"]=="buffer.try_new" and b["allocate_work"]["ops"][0]["op"]=="buffer.try_new","actual optional owned allocation")
    require(b["allocate_arena"]["term"]["else"]["target"]=="drop_failed_arena" and b["allocate_work"]["term"]["else"]["target"]=="drop_failed_work","allocator failure path")
    require([x["op"] for x in b["drop_failed_arena"]["ops"]].count("owner.drop")==1 and [x["op"] for x in b["drop_failed_work"]["ops"]].count("owner.drop")==2,"failed owner cleanup")
    ops=b["decode"]["ops"]
    seq=[x["op"] for x in ops]
    require(seq==["borrow.mut","borrow.mut","const","const","buffer.store.u64.le","buffer.store.u64.le","call","loan.end","loan.end","borrow.read","call","loan.end","owner.drop","owner.drop"],"exact successful native decode/borrow/drop sequence")
    require(ops[6]["attrs"]=={"function":"f0"} and ops[10]["attrs"]=={"function":"decoded_project"},"native same-owner decoder binding")
    require(ops[6]["args"]==["d_source","d_mut","d_scratch"] and ops[9]["args"]==["d_arena"] and ops[10]["args"]==["d_source","d_read","d_out","d_role","d_ord","d_code"],"same immutable raw and internally decoded readonly arena")
    require(b["sizes"]["term"]["then"]["target"]=="bad_budget" and b["sizes"]["term"]["else"]["target"]=="allocate_arena","allocation budget before first allocation")
    project={x["id"]:x for x in fs["decoded_project"]["blocks"]}
    require(project["start"]["term"]["then"]["target"]=="decoder_refusal" and project["used"]["term"]["else"]["target"]=="invalid","decoder code and exact used extent preflight")
    require([x["op"] for x in project["used"]["ops"]]==["const","buffer.load.u64.le","int.cast","compare.eq","buffer.len","int.cast","compare.le","bool.and"],"used extent compare exact")
    # No public raw entrypoint accepts a foreign arena loan.
    for n in CAPS:
        require([q["type"] for q in fs[n]["params"]]==["readbuf","mutbuf","u64","u64","u64"],"foreign arena input appeared")
    return {"core_sha256":p.sha256,"exact_existing_decoder_functions":len(decoder["functions"]),
        "previous_binder_changed_functions":["arena_ok"],"allocations":2,"all_failure_and_success_owners_dropped":True,
        "mut_loans_ended_before_internal_read":True,"decoder_return_bound_to_private_used_extent":True,
        "foreign_arena_input":False,"full_emitted_code_proof":False}
def lemmas():
    size,nodes,depth=z3.Ints("size nodes depth");slots,target=z3.Ints("slots target");results=[]
    for name,(wirecap,nodecap,depthcap,totalcap) in CAPS.items():
        bound=z3.If((size+1)/2+1>nodes,nodes,(size+1)/2+1)
        keybound=z3.If(size/4+1>nodes,nodes,size/4+1)
        arena0=64+bound*56+size;amin=128+(depth+1)*32;arena=z3.If(arena0<amin,amin,arena0)
        wmin=128+(depth+1)*48
        slotmax=16384 if name=="owned_wire_128k" else 1048576
        maxarena=589888 if name=="owned_wire_128k" else 30408824
        maxwork=131072 if name=="owned_wire_128k" else 8388608
        d=[size>=0,size<=wirecap,nodes==nodecap,depth==depthcap]
        powers=z3.Or(*[slots==(1<<i) for i in range(1,21)])
        work=z3.If(slots*8<wmin,wmin,slots*8)
        jobs=[
          ("arena_capacity",d,z3.Or(arena<64,arena>maxarena)),
          ("key_target_bound",d,z3.Or(keybound<1,2*keybound>slotmax)),
          ("power_of_two_growth_bounded",d+[target==2*keybound,powers,slots<target],2*slots>slotmax),
          ("scratch_capacity",d+[slots>=2,slots<=slotmax],z3.Or(work<128,work>maxwork)),
          ("total_private_budget_no_wrap",d+[slots>=2,slots<=slotmax],z3.Or(arena+work>totalcap,arena+work<0,arena+work>=2**64))]
        for label,domain,bad in jobs:
            s=z3.SolverFor("QF_LIA");s.set(timeout=5000);s.add(*domain,bad)
            query=s.to_smt2();t=time.monotonic_ns();st=s.check();require(st==z3.unsat,(name,label,str(st)))
            results.append({"name":name+"_"+label,"solver":str(st),"query_sha256":sha(query.encode()),"smt2":query,"wall_ns":time.monotonic_ns()-t})
    return results
def make_case(profile,wire,initial,role,ordinal,budget,code,expected):
    return {"function":profile,"arguments":[{"bytes_hex":wire.hex()},{"bytes_hex":initial.hex()},role,ordinal,budget],
       "expected":{"status":"returned","values":[code],"buffers":[buffer_observation(0,"readbuf",wire),buffer_observation(1,"mutbuf",expected)]}}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);ap.add_argument("cases",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=(HERE/"q32_owned_wire.hepta").read_bytes();checked=contract(raw);queries=lemmas()
    negatives={}
    for n,old in (("missing_success_drop",b"  _ = owner.drop(d_work)\n"),("read_while_mut_loan_live",b"  _ = loan.end(d_mut)\n")):
        require(raw.count(old)==1,("negative source drift",n))
        try:assemble_program(raw.replace(old,b""))
        except ValueError as e:negatives[n]={"actual_typed_verifier_refused":str(e)}
        else:raise RuntimeError("resource-invalid typed source admitted")
    allcases=json.loads(a.cases.read_bytes())
    seed=next(c for c in allcases if c["function"]=="owned_wire_128k" and c["arguments"][2]==1 and c["expected"]["values"]==[240])
    wire=bytes.fromhex(seed["arguments"][0]["bytes_hex"]);size,work=arena_sizes(len(wire),8192,16)
    # Same exact observed header, but explicit exact allocation budget.
    exactbudget=json.loads(json.dumps(seed));exactbudget["arguments"][4]=size+work
    large=next(c for c in allcases if c["function"]=="owned_wire_1m" and len(c["arguments"][0]["bytes_hex"])==2097152 and c["arguments"][2]==1 and c["expected"]["values"]==[240])
    cases=[seed,exactbudget,large]
    sigs={n:{"params":["readbuf","mutbuf","u64","u64","u64"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n in CAPS}
    def run(p,name):
        o=emit_program_machine(p,foreign_buffer_exports=MANIFEST);lib=a.output/(name+".so")
        compile_program_machine(o,program=p,output=lib,kind="shared",linker="ld")
        r=run_native_batch(lib.read_bytes(),sigs,cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=MANIFEST)
        require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],("actual mutated owner",name,r["status"]))
        return [i for i,row in enumerate(r["report"]["observations"]) if row["mismatch"]]
    require(run(assemble_program(raw),"exact")==[],"native exact budget/source")
    for n,old,new in (("wrong_decoder_used",b"compare.eq(u_val,u_header)",b"compare.ne(u_val,u_header)"),
         ("wrong_exact_budget",b"compare.gt(z_total,z_budget)",b"compare.ge(z_total,z_budget)"),
         ("wrong_full_cap",b"c_full_wire:u64 = const 1048576",b"c_full_wire:u64 = const 131072")):
        require(raw.count(old)==1,("mutation drift",n));p=assemble_program(raw.replace(old,new))
        try:contract(raw.replace(old,new))
        except ValueError:pass
        else:raise RuntimeError("changed source admitted")
        bad=run(p,n);require(bool(bad),("wrong native owner semantics not detected",n))
        negatives[n]={"actual_native_mismatch_indices":bad,"mutated_core_sha256":p.sha256}
    (a.output/"owned-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-owned-wire-lemmas.v1","solver_version":z3.get_version_string(),
      "queries":len(queries),"source_contract":checked,"negative_controls":negatives,"authority":"DENY_ALL",
      "scope":"bounded private allocation sizes and exact verified Core ownership/control-flow; actual machine differential, not a full machine-code refinement proof"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
