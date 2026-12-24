"""Bounded exact source CFG and rank-to-frame extent lemmas with real mutants."""
from pathlib import Path
import argparse,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import z3
import generate
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE
CORE="339ee4057ae7ba6356d964e132c21fd065591b553406a2331828e0efa4786fcf"
PUB={"policy_frame":["mutbuf"],"profile_frame":["readbuf","mutbuf"],"bound_frame":["readbuf","mutbuf"],
     "contribution_frame":["readbuf","mutbuf"],"eval_frame":["readbuf","readbuf","readbuf","mutbuf"],"evaluation_v2_frame":["readbuf","mutbuf"]}
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def targets(t):return [] if t["op"]=="ret" else [t["target"]] if t["op"]=="jump" else [t["then"]["target"],t["else"]["target"]]
def contract(raw):
    p=assemble_program(raw);require(p.sha256==CORE and raw==generate.generate().encode(),"exact reviewed generated Core/source drift")
    fs={f["name"]:f for f in p.as_dict()["functions"]}
    ops={name:[op for row in f["blocks"] for op in row["ops"]] for name,f in fs.items()}
    def direct_write(op):return op["op"].startswith("buffer.store") or op["op"] in ("buffer.copy_range","buffer.fill_range","buffer.copy","buffer.fill","buffer.move_within","buffer.swap")
    writers={name for name,v in ops.items() if any(direct_write(op) for op in v)}
    while True:
        grown=writers|{name for name,v in ops.items() if any(op["op"]=="call" and op["attrs"]["function"] in writers for op in v)}
        if grown==writers:break
        writers=grown
    def writes(op):return direct_write(op) or op["op"]=="call" and op["attrs"]["function"] in writers
    reports={}
    for name in PUB:
        f=fs[name];b={row["id"]:row for row in f["blocks"]}
        stores={k for k,row in b.items() if any(writes(op) for op in row["ops"])}
        graph={k:targets(row["term"]) for k,row in b.items()}
        def reachable(start,excepted=()):
            done=set();todo=[start]
            while todo:
                k=todo.pop()
                if k in done or k in excepted:continue
                done.add(k);todo.extend(graph[k])
            return done
        first="write_header" if name=="eval_frame" else "write"
        require(first in stores and not(reachable(f["entry"],(first,))&stores),(name,"transitive write bypasses complete preflight"))
        require(all("bad" not in reachable(k) for k in stores) and not(reachable("bad")&stores),(name,"write/refusal graph"))
        reports[name]={"transitive_write_blocks":sorted(stores),"all_writes_dominated_by":first,"no_write_refusal":True}
    e={b["id"]:b for b in fs["eval_frame"]["blocks"]}
    require(e["check_one"]["term"]["else"]["target"]=="bad" and e["frontier_one"]["term"]["else"]["target"]=="bad" and
        e["finish_check"]["term"]["else"]["target"]=="bad" and e["final_extent"]["term"]["then"]["target"]=="write_header",
        "rank metadata/mask/frontier/header preflight flow")
    for n in ("valid_row","valid_id","id_less","check_eval_row","rank_row","digest_nonzero","eval_meta_match"):
        require(n not in writers,"unexpected helper write")
    return {"core_sha256":p.sha256,"checked_generated_source_sha256":sha(raw),"public_preflight":reports,
      "rank_metadata_mask_frontier_header_rechecked_before_write":True,"all_reused_rank_and_numeric_guard_helpers_readonly":True,
      "full_machine_code_proof":False}
def lemmas():
    n,i,m,k,idlen=z3.Ints("n i mask frontier idlen");bound=[n>=1,n<=128];idbound=[idlen>=1,idlen<=128]
    row=72+208*i;rin=32+40*i;rout=32+16*i
    cf=4+116+32+1 # independent original one-organ candidate constant fields
    fixed=23+32+32+1+8+1+4*3+1
    cand=cf+idlen;reject=8+idlen+z3.If(m%2==1,1,0)+z3.If((m/2)%2==1,1,0)+z3.If((m/4)%2==1,1,0)
    jobs=[
      ("row_extent",bound+[i>=0,i<n],z3.Or(row<72,row+208>72+208*n)),
      ("rank_input_extent",bound+[i>=0,i<n],z3.Or(rin<32,rin+40>32+40*n)),
      ("rank_output_extent",bound+[i>=0,i<n],z3.Or(rout<32,rout+16>32+16*n)),
      ("padded_id_and_row_support_disjoint",idbound,z3.Or(8+idlen>136,176+32!=208)),
      ("exact_candidate_largest_record",idbound,z3.Or(cand<154,cand>281)),
      ("rejected_record_count_bounded",idbound+[m>=1,m<=7],z3.Or(reject<10,reject>139)),
      ("selected_id_extent",idbound,z3.Or(4+idlen<5,4+idlen>132)),
      ("complete_frame_maximum_bound",bound,z3.Or(fixed+2*n*281+132>131072,72+208*n>131072)),
      ("rank_count_u32",bound+[i>=0,i<=n],z3.Or(i<0,i>=1<<32)),
      ("one_primary_record_plus_frontier_bound",idbound+[m>=0,m<=7,k>=0,k<=1,z3.Implies(m!=0,k==0)],
       z3.Or(z3.If(m==0,cand,reject)+k*cand>562,z3.If(m==0,cand,reject)+k*cand<0))]
    report=[]
    for name,domain,bad in jobs:
        s=z3.SolverFor("QF_LIA");s.set(timeout=5000);s.add(*domain,bad)
        raw=s.to_smt2();t=time.monotonic_ns();v=s.check();require(v==z3.unsat,(name,str(v)))
        report.append({"name":name,"solver":str(v),"query_sha256":sha(raw.encode()),"smt2":raw,"wall_ns":time.monotonic_ns()-t})
    return report
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);ap.add_argument("cases",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=(HERE/"q32_evaluation_digest.hepta").read_bytes();checked=contract(raw);queries=lemmas()
    all_cases=json.loads(a.cases.read_bytes());counts={};cases=[]
    for c in all_cases:
        n=c["function"];counts[n]=counts.get(n,0)+1
        if n=="eval_frame" or counts[n]<=3 or c["expected"]["values"]!=[0]:cases.append(c)
    manifest=tuple((n,131072) for n in sorted(PUB));sigs={n:{"params":ts,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":131072} for n,ts in PUB.items()}
    neg={}
    for name,old,new in (("wrong_contribution_posture",b"int.sub.wrap(b2_one,b2_ver)",b"int.add.wrap(b2_one,b2_ver)"),
        ("wrong_frontier_custody",b"compare.eq(b7_g_flag,b7_g_expected)",b"compare.ne(b7_g_flag,b7_g_expected)"),
        ("wrong_advisory_custody",b"compare.eq(b8_k_s,b8_k_sel)",b"compare.ne(b8_k_s,b8_k_sel)"),
        ("wrong_resource_reason_tag",b"b5_f_tag:u64 = const 2",b"b5_f_tag:u64 = const 1")):
        require(raw.count(old)==1,("mutation ambiguity",name));mutated=raw.replace(old,new);p=assemble_program(mutated)
        try:contract(mutated)
        except ValueError:pass
        else:raise RuntimeError("mutated reviewed source admitted")
        o=emit_program_machine(p,foreign_buffer_exports=manifest);lib=a.output/(name+".so")
        compile_program_machine(o,program=p,output=lib,kind="shared",linker="ld")
        r=run_native_batch(lib.read_bytes(),sigs,cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
        require(r["status"]=="returned" and r["termination_confirmed"],("mutant owner incomplete",name))
        mismatches=[i for i,row in enumerate(r["report"]["observations"]) if row["mismatch"]]
        require(bool(mismatches),("wrong emitted semantics not detected",name))
        neg[name]={"mutated_core_sha256":p.sha256,"actual_mismatch_indices":mismatches}
    (a.output/"evaluation-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-evaluation-lemmas.v1","solver_version":z3.get_version_string(),
       "queries":len(queries),"source_contract":checked,"actual_native_mutants":neg,"authority":"DENY_ALL",
       "scope":"bounded extent/count lemmas and exact typed Core transitive-write control flow; no whole emitted-code proof"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
