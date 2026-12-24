"""Pointwise/inductive arithmetic lemmas and exact typed Core CFG scope.

Not an emitted-code or unbounded application proof. The independent original
Rust/Direct/VM qualification provides finite actual observations.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import z3
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE
Q=1<<32;L=1_000_000*Q;S=(1<<63)-1
BODIES={"rank_row":"30948b3dcf8f9a664db98d19e05c02307236d8ad40cc2b71ecb18bfea2b288e1",
        "q32_rank":"8ba37bf33ff73689df5c96d29e1af6d6a1a8e1053075ba39d0171b96631a3e4a",
        "q32_abstain_path":"8fae16bf5658ad8da3903d61ef91133338b08e168592f2bea53f04d2919a7272"}
def require(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def target(t):
    return ([] if t["op"]=="ret" else [t["target"]] if t["op"]=="jump" else [t["then"]["target"],t["else"]["target"]])
def contract(raw):
    p=assemble_program(raw)
    fs={f["name"]:f for f in p.as_dict()["functions"]}
    require(set(fs)==set(BODIES),"unexpected function")
    require(all(sha(json.dumps(f,sort_keys=True,separators=(",",":")).encode())==BODIES[name] for name,f in fs.items()),"reviewed exact semantic body changed")
    rank=fs["q32_rank"];b={block["id"]:block for block in rank["blocks"]}
    stores={name for name,row in b.items() if any(op["op"].startswith("buffer.store") for op in row["ops"])}
    require(stores=={"write_one","finish"},"unexpected store")
    for name in ("rank_row","q32_abstain_path"):
        require("write" not in fs[name]["effects"] and all(not op["op"].startswith("buffer.store") for row in fs[name]["blocks"] for op in row["ops"]),"hidden writes")
    graph={k:target(row["term"]) for k,row in b.items()}
    def reachable(start,excluded=()):
        seen=set();todo=[start]
        while todo:
            k=todo.pop()
            if k in seen or k in excluded:continue
            seen.add(k);todo.extend(graph[k])
        return seen
    refusal={"bad_header","bad_extent","failed"}
    require(not (reachable(rank["entry"],("write_loop",))&stores),"write bypasses completed validation")
    require(all(not(reachable(k)&refusal) for k in stores),"write may reach refusal")
    require(all(not(reachable(k)&stores) for k in refusal),"refusal may reach store")
    require(b["validate"]["term"]["then"]=={"target":"write_loop","args":["v_src","v_dst","v_n","v_abstain","v_cap","v_budget","v_max","v_count","v_zero","v_zero","v_none"]},"validation owner handoff")
    require(b["validate"]["ops"][0]["op"]=="compare.eq" and b["validate"]["ops"][0]["args"]==["v_idx","v_n"],"validation completion")
    def call(block):
        op=b[block]["ops"][0]
        require(op["op"]=="call" and op["attrs"]=={"function":"rank_row"},"same row helper")
        return op["args"]
    require(call("validate_one")==["c_src","c_idx","c_cap","c_budget","c_abstain"] and call("write_one")==["o_src","o_idx","o_cap","o_budget","o_abstain"],"row input drift")
    require(b["validate_one"]["term"]["else"]["target"]=="failed","invalid row does not refuse")
    return {"core_sha256":p.sha256,"reviewed_function_sha256":BODIES,"store_blocks":sorted(stores),
      "actual_refusals_unreachable_after_write":True,"same_immutable_row_source_on_both_passes":True,
      "separate_readonly_abstain_history_guard":True,"full_emitted_code_proof":False}
def lemmas():
    v,r,c,u,cap,budget,x,m,i,n,count,fcount=z3.Ints("verified risk cost uncertainty cap budget value max i n count front_count")
    d=[v>=0,v<=1,r>=0,r<=Q,c>=0,c<=S,u>=0,u<=Q,cap>=0,cap<=Q,budget>=0,budget<=S,x>=-L,x<=L]
    hard=v==0;rb=r>cap;cb=c>budget
    bits=z3.If(hard,1,0)+z3.If(rb,2,0)+z3.If(cb,4,0);feasible=bits==0
    pick=z3.And(feasible,x>m);newmax=z3.If(pick,x,m);newcount=count+z3.If(feasible,1,0)
    winner=z3.And(feasible,x==m);newfront=fcount+z3.If(winner,1,0)
    y=z3.Int("prior_witness_or_abstain")
    jobs=[
      ("mask_exact_constraints",d,z3.Or(bits<0,bits>7,feasible!=z3.And(v==1,r<=cap,c<=budget),
       bits%2!=z3.If(hard,1,0),(bits/2)%2!=z3.If(rb,1,0),(bits/4)%2!=z3.If(cb,1,0))),
      ("zero_effect_numeric_abstain_is_feasible",d+[v==1,r==0,c==0,u==0,x==0],z3.Not(feasible)),
      ("max_step_upper_bound_and_witness",d+[m>=0,m<=L,y==m],z3.Or(newmax<m,newmax>L,z3.And(feasible,newmax<x),
        z3.And(newmax!=y,newmax!=x))),
      ("max_step_never_uses_rejected",d+[m>=0,m<=L,z3.Not(feasible)],newmax!=m),
      ("count_step_bounded",d+[n>=1,n<=128,i>=0,i<n,count>=0,count<=i],z3.Or(newcount<0,newcount>i+1)),
      ("frontier_exact_equality_not_uncertainty",d+[m>=0,m<=L],winner!=z3.And(v==1,r<=cap,c<=budget,x==m)),
      ("frontier_step_bounded",d+[n>=1,n<=128,i>=0,i<n,fcount>=0,fcount<=i,m>=0,m<=L],z3.Or(newfront<0,newfront>i+1)),
      ("input_row_and_output_row_extent",[n>=1,n<=128,i>=0,i<n],z3.Or(32+40*i<32,32+40*i+40>32+40*n,32+16*i<32,32+16*i+16>32+16*n)),
      ("maximum_abi_extent",[n>=1,n<=128],z3.Or(32+40*n>16384,32+16*n>16384)),
      ("history_guard_extent",[n>=1,n<=512,i>=0,i<n],z3.Or(16+16*i<16,16+16*i+8>16+16*n,16+16*n>16384))]
    results=[]
    for name,domain,bad in jobs:
        s=z3.SolverFor("QF_LIA");s.set(timeout=5000);s.add(*domain,bad)
        query=s.to_smt2();t=time.monotonic_ns();result=s.check()
        require(result==z3.unsat,(name,str(result)))
        results.append({"name":name,"solver":str(result),"query_sha256":sha(query.encode()),"smt2":query,"wall_ns":time.monotonic_ns()-t})
    return results
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("output",type=Path);a.add_argument("actual_cases",type=Path);a=a.parse_args()
    a.output.mkdir(exist_ok=False,parents=True)
    raw=Path(__file__).with_name("q32_rank.hepta").read_bytes();checked=contract(raw);queries=lemmas()
    cases=json.loads(a.actual_cases.read_bytes());negative={}
    manifest=(("q32_abstain_path",16384),("q32_rank",16384));sigs={name:{"params":params,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":16384} for name,params in (("q32_rank",["readbuf","mutbuf"]),("q32_abstain_path",["readbuf"]))}
    for name,old,new in (("exclusive_risk_boundary",b"compare.gt(m_risk,m_cap)",b"compare.ge(m_risk,m_cap)"),("wrong_frontier_equality",b"compare.eq(o_val,o_max)",b"compare.ne(o_val,o_max)"),("reversed_zero_effect",b"compare.ne(e_inst,e_zero)",b"compare.eq(e_inst,e_zero)")):
        require(raw.count(old)==1,"ambiguous mutant");mutant=raw.replace(old,new)
        p=assemble_program(mutant)
        try:contract(mutant)
        except ValueError:pass
        else:raise RuntimeError("changed semantic body admitted")
        o=emit_program_machine(p,foreign_buffer_exports=manifest);lib=a.output/(name+".so")
        compile_program_machine(o,program=p,output=lib,kind="shared",linker="ld")
        actual=run_native_batch(lib.read_bytes(),sigs,cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
        require(actual["status"]=="returned" and actual["termination_confirmed"],"mutant did not complete")
        mismatches=[i for i,row in enumerate(actual["report"]["observations"]) if row["mismatch"]]
        require(bool(mismatches),"incorrect mutant not detected by actual differential")
        negative[name]={"mutated_core_sha256":p.sha256,"actual_mismatch_indices":mismatches}
    (a.output/"rank-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-rank-lemmas.v1","solver_version":z3.get_version_string(),"queries":len(queries),"contract":checked,"actual_native_mutant_controls":negative,"authority":"DENY_ALL","scope":"algebraic pointwise/inductive lemmas and exact typed Core identity/control-flow preflight; not a whole program machine proof"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
