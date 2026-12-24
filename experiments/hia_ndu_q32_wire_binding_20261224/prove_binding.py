"""Source-bound structural/output preflight, arithmetic lemmas, actual mutants."""
from pathlib import Path
import argparse,ast,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import z3
import generate
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE,buffer_observation
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
CORE="37b63d39d337bbba80cd0c9df0cddc17d4fa5d4ede3f3df62f5e0834efda3988"
ERR_ARENA=4294967001
PUB={"wire_shape":["readbuf","readbuf"],"header_project":["readbuf","readbuf","mutbuf"],
     "candidate_project":["readbuf","readbuf","mutbuf","u64"],"finish_candidates":["readbuf","readbuf"]}
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def targets(t):return [] if t["op"]=="ret" else [t["target"]] if t["op"]=="jump" else [t["then"]["target"],t["else"]["target"]]
def contract(raw):
    p=assemble_program(raw)
    require(p.sha256==CORE and raw==render_assembly(generate.document()).encode(),"exact reviewed source/Core drift")
    fs={f["name"]:f for f in p.as_dict()["functions"]}
    def write(op):return op["op"].startswith("buffer.store") or op["op"] in ("buffer.copy_range","buffer.fill_range","buffer.fill","buffer.copy","buffer.move_within","buffer.swap")
    writers={n for n,f in fs.items() if any(write(op) for b in f["blocks"] for op in b["ops"])}
    while True:
        grown=writers|{n for n,f in fs.items() if any(op["op"]=="call" and op["attrs"]["function"] in writers for b in f["blocks"] for op in b["ops"])}
        if grown==writers:break
        writers=grown
    require(writers=={"header_project","candidate_project","store_digest","store_id"},"unexpected structural/semantic preflight writer")
    reports={}
    for n,first,success in (("header_project","b26","b26"),("candidate_project","b42","b45")):
        f=fs[n];graph={b["id"]:targets(b["term"]) for b in f["blocks"]}
        writes={b["id"] for b in f["blocks"] if any(write(op) or op["op"]=="call" and op["attrs"]["function"] in writers for op in b["ops"])}
        refused={b["id"] for b in f["blocks"] if b["term"]["op"]=="ret" and b["id"]!=success}
        def reach(start,excluded=()):
            seen=set();todo=[start]
            while todo:
                k=todo.pop()
                if k in seen or k in excluded:continue
                seen.add(k);todo.extend(graph[k])
            return seen
        require(first in writes and not(reach(f["entry"],(first,))&writes),"write bypasses complete preflight")
        require(all(not(reach(v)&refused) for v in writes) and all(not(reach(v)&writes) for v in refused),"write/refusal graph")
        reports[n]={"first_write_dominator":first,"refusals":sorted(refused),"transitive_write_blocks":sorted(writes)}
    require("wire_shape" not in writers and "finish_candidates" not in writers and "path_domain" not in writers,"read-only gates")
    return {"core_sha256":p.sha256,"source_sha256":sha(raw),"public_preflight":reports,"complete_structure_and_semantic_preflight_read_only":True,
       "full_emitted_code_proof":False,"arena_content_requires_same_immutable_native_decoder_owner":True}
def lemmas():
    n,i,base,end,n_events,j,acc,digit,limit,tail=z3.Ints("n i base end n_events j acc digit limit tail")
    d=[n>=1,n<=8192,base==64+56*n,end>=base,end<=1048576]
    q=[n_events>=1,n_events<=512]
    jobs=[
      ("arena_record_extent",d+[i>=0,i<n],z3.Or(64+56*i<64,64+56*i+56>base)),
      ("bounded_arena_metadata",[n>=1,n<=8192],64+56*n>1048576),
      ("candidate_output_maximum",q,z3.Or(248+80*n_events>41208,248+80*n_events<328)),
      ("event_record_extent",q+[j>=0,j<n_events],z3.Or(248+80*j<248,248+80*j+80>248+80*n_events)),
      ("id_padding_extent",[i>=0,i<128],z3.Or(8+i<8,8+i>=136)),
      ("decoded_digest_byte_extent",[i>=0,i<32],z3.Or(2*i<0,2*i+1>=64)),
      ("u64_decimal_preflight",[acc>=0,acc<=1844674407370955161,digit>=0,digit<=9,
          z3.Implies(acc==1844674407370955161,digit<=5)],acc*10+digit>2**64-1),
      ("positive_i64_decimal_preflight",[acc>=0,acc<=922337203685477580,digit>=0,digit<=9,
          z3.Implies(acc==922337203685477580,digit<=7)],acc*10+digit>2**63-1),
      ("negative_i64_magnitude_preflight",[acc>=0,acc<=922337203685477580,digit>=0,digit<=9,
          z3.Implies(acc==922337203685477580,digit<=8)],acc*10+digit>2**63),
      ("word64_signed_q32_bound",[i>=0,i<2**64],z3.Or(i<=4294967296000000,i>=2**64-4294967296000000)!=
       z3.And(z3.If(i<2**63,i,i-2**64)>=-4294967296000000,z3.If(i<2**63,i,i-2**64)<=4294967296000000))]
    reports=[]
    for name,assumptions,bad in jobs:
        s=z3.SolverFor("QF_LIA");s.set(timeout=5000);s.add(*assumptions,bad)
        raw=s.to_smt2();start=time.monotonic_ns();status=s.check();require(status==z3.unsat,(name,str(status)))
        reports.append({"name":name,"solver":str(status),"query_sha256":sha(raw.encode()),"smt2":raw,"wall_ns":time.monotonic_ns()-start})
    return reports
def authored(text):
    nodes=ast.parse(text).body;names={n.name:n.name for n in nodes}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        functions.append({"name":n.name,"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"ndu_q32_wire_binding","functions":functions})
def make_case(name,args,code):
    obs=[]
    for n,(t,x) in enumerate(zip(PUB[name],args,strict=True)):
        if t in ("readbuf","mutbuf"):obs.append(buffer_observation(n,t,x))
    return {"function":name,"arguments":[{"bytes_hex":x.hex()} if type(x) is bytes else x for x in args],
       "expected":{"status":"returned","values":[code],"buffers":obs}}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);ap.add_argument("cases",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=(HERE/"q32_wire_binding.hepta").read_bytes()
    checked=contract(raw);queries=lemmas();all_cases=json.loads(a.cases.read_bytes())
    selected=[c for c in all_cases if len(c["arguments"][0]["bytes_hex"])<12000 and
       (c["function"]=="wire_shape" or c["expected"]["values"][0]>=4294967000 or c["function"]=="candidate_project")];require(bool(selected),"actual controls")
    manifest=tuple((n,1<<20) for n in sorted(PUB));sigs={n:{"params":ts,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n,ts in PUB.items()}
    def compile_image(program,name):
        img=emit_program_machine(program,foreign_buffer_exports=manifest);lib=a.output/(name+".so")
        compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld")
        return lib.read_bytes()
    def run(data,cases):
        obs=[]
        for pos in range(0,len(cases),16):
            r=run_native_batch(data,sigs,cases[pos:pos+16],timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
            require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],("actual native",r["status"]))
            obs.extend(r["report"]["observations"])
        return obs
    seed=next(c for c in all_cases if c["function"]=="header_project" and c["expected"]["values"]==[240])
    wire=bytes.fromhex(seed["arguments"][0]["bytes_hex"]);arena=bytes.fromhex(seed["arguments"][1]["bytes_hex"])
    def edit(off,data):return arena[:off]+data+arena[off+len(data):]
    corrupted=[]
    for x in (edit(0,b"\0"*8),edit(8,(8193).to_bytes(8,"little")),edit(24,(len(arena)+1).to_bytes(8,"little")),
              edit(72,b"\0"*8),edit(64,(7).to_bytes(8,"little")),edit(80,b"\0"*8)):
        corrupted.append(make_case("wire_shape",[wire,x],ERR_ARENA))
        corrupted.append(make_case("header_project",[wire,x,b"\xa5"*240],ERR_ARENA))
        corrupted.append(make_case("candidate_project",[wire,x,b"\xa5"*41208,0],ERR_ARENA))
    corrupted.append(make_case("header_project",[wire+b" ",arena,b"\xa5"*240],ERR_ARENA))
    exact=compile_image(assemble_program(raw),"exact");obs=run(exact,corrupted)
    require(all(not r["mismatch"] for r in obs),"forged arena negative control")
    source=generate.source();neg={}
    pairs=(("allow_negative_zero","if byte(s, at) == 48:\n            return 0","if byte(s, at) == 255:\n            return 0"),
           ("wrong_duplicate_event_gate","if same_string(a, ev_digest, member(a, old, 20)) == 1:","if same_string(a, ev_digest, member(a, old, 20)) == 0:"),
           ("wrong_hex_lowercase","if c >= 97 and c <= 102:","if c >= 65 and c <= 70:"),
           ("wrong_decimal_limit","if acc > limit or (acc == limit and digit > tail):","if acc >= limit or (acc == limit and digit > tail):"))
    for name,old,new in pairs:
        require(source.count(old)==1,("mutation missing",name));doc=authored(source.replace(old,new));mutated=render_assembly(doc).encode();p=assemble_program(mutated)
        try:contract(mutated)
        except ValueError:pass
        else:raise RuntimeError("changed semantic source admitted")
        actual=run(compile_image(p,name),selected)
        bad=[i for i,row in enumerate(actual) if row["mismatch"]]
        require(bool(bad),("wrong native semantics not detected",name));neg[name]={"mutated_core_sha256":p.sha256,"actual_mismatch_indices":bad}
    (a.output/"binding-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-wire-binding-lemmas.v1","solver_version":z3.get_version_string(),
      "queries":len(queries),"source_contract":checked,"actual_forged_arena_no_write_controls":len(corrupted),"actual_native_mutants":neg,
      "authority":"DENY_ALL","scope":"bounded byte/int arithmetic and exact typed source CFG; same-owner decoder arena origin is external; no full emitted-code proof"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
