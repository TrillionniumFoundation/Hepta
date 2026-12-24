"""Exact reviewed typed Core CFG, bounded extent and digest comparison lemmas."""
from pathlib import Path
import argparse, hashlib, json, sys, time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import z3
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE
BODIES={"q32_step":"097b41cba0b42cbdf1f83042469fc725a3e718c589c603d24db401a2700cc7dd",
"in_bounds":"dd1f967027fb4c35100b12b15f6293a5d30f2269046226671dc0b88c2af09695",
"word":"010c9985a134a92b3e61781d65311597c6e3cb62def8339790f62db1224fff07",
"event_offset":"b81685923e8b8e5964c042ddfc53369af4f74bee32d2a62d594d9393e748c0ad",
"digest_nonzero":"bb376ceefafbd195899bbe6b1dc541b2eb90bb0b098a32195316cf272ec60eaa",
"digest_equal":"de59c5b5fb4997b298edd19ee44af108ec604b9510a4e48ed1f65adf7d613609",
"q32_receipt_frame":"3b973fde5338017b6f4456885dd7c46ff1e83775e799da0f94ef275f095a9a4c"}
DOMAIN=b"hepta.ndu.recursive-utility.scalar.q32.v1"
def require(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def targets(t):return [] if t["op"]=="ret" else [t["target"]] if t["op"]=="jump" else [t["then"]["target"],t["else"]["target"]]
def contract(raw):
    p=assemble_program(raw);fs={f["name"]:f for f in p.as_dict()["functions"]}
    require(set(fs)==set(BODIES) and all(sha(json.dumps(f,sort_keys=True,separators=(",",":")).encode())==BODIES[name] for name,f in fs.items()),"reviewed exact semantic body changed")
    frame=fs["q32_receipt_frame"];b={row["id"]:row for row in frame["blocks"]}
    writes={"buffer.copy_range","buffer.fill_range","buffer.store","buffer.store.u64.be","buffer.store.u64.le"}
    stores={name for name,row in b.items() if any(op["op"] in writes for op in row["ops"])}
    require(stores=={"write_header","write_event","write_value","finish"},"unexpected write location")
    require(all("write" not in f["effects"] and not any(op["op"] in writes for row in f["blocks"] for op in row["ops"]) for name,f in fs.items() if name!="q32_receipt_frame"),"hidden helper write")
    graph={k:targets(row["term"]) for k,row in b.items()}
    def reachable(start,excluded=()):
        yes=set();todo=[start]
        while todo:
            k=todo.pop()
            if k in yes or k in excluded:continue
            yes.add(k);todo.extend(graph[k])
        return yes
    refused={name for name in b if name.startswith("bad_")}
    require(not (reachable(frame["entry"],("write_header",))&stores),"store bypasses completed preflight")
    require(all(not (reachable(k)&refused) for k in stores) and all(not (reachable(k)&stores) for k in refused),"store/refusal graph violates atomic preflight")
    require(b["projection_count"]["term"]["then"]["target"]=="write_header" and b["projection_count"]["term"]["else"]["target"]=="bad_projection","projection count gate")
    require(b["duplicate_one"]["term"]["then"]["target"]=="bad_duplicate" and b["duplicate_loop"]["term"]["then"]["target"]=="event_discount","duplicate before discount")
    require(b["recurrence"]["term"]["then"]["target"]=="bad_projection" and b["recurrence"]["term"]["else"]["target"]=="value_check","projection preflight")
    require(b["value_check"]["term"]["else"]["target"]=="bad_value","supplied complete value check")
    const={}
    for op in b["write_header"]["ops"]:
        if op["op"]=="const":const[op["out"][0]["name"]]=op["attrs"]["value"]
    actual=b"".join(int(const["w_dv"+str(i)]).to_bytes(8,"big") for i in range(5))+bytes([const["w_last"]])
    require(actual==DOMAIN,"literal original domain separator")
    return {"core_sha256":p.sha256,"reviewed_function_sha256":BODIES,"store_blocks":sorted(stores),
      "all_writes_after_complete_preflight":True,"all_refusals_no_write":True,"separate_exact_previous_q32_step":True,
      "original_domain_separator_hex":actual.hex(),"full_emitted_code_proof":False}
def lemmas():
    n,i,j=z3.Ints("n i j");d=[n>=1,n<=512];event=192+88*i;base=192+88*n;last=base+8*(n+1);insize=204+96*n
    jobs=[
      ("exact_input_frame_size",d,z3.Or(last+4!=insize,insize<300,insize+41>65536)),
      ("event_extent_no_value_overlap",d+[i>=0,i<n],z3.Or(event<192,event+88>base)),
      ("distinct_event_words_and_previous_digest_extent",d+[i>=0,i<n,j>=0,j<i],z3.Or(192+88*j+8<192,192+88*j+40>event,event+40>base)),
      ("context_digest_extent",[i>=0,i<5],z3.Or(32*i<0,32*i+32>160)),
      ("native_values_extent",d+[i>=0,i<=n],z3.Or(base+8*i<base,base+8*i+8>last)),
      ("translated_header_events_values_extent",d+[i>=0,i<insize],z3.Or(i+41<41,i+41>=insize+41)),
      ("final_projection_exact_end",d,z3.Or(last+41+4!=insize+41,last<base)),
      ("complete_record_no_overlap",d+[i>=0,i<n,j>=0,j<n,i<j],192+88*i+88>192+88*j)]
    results=[]
    def check(name,domain,bad,logic):
        s=z3.SolverFor(logic);s.set(timeout=5000);s.add(*domain,bad)
        query=s.to_smt2();start=time.monotonic_ns();status=s.check()
        require(status==z3.unsat,(name,str(status)))
        results.append({"name":name,"solver":str(status),"query_sha256":sha(query.encode()),"smt2":query,"wall_ns":time.monotonic_ns()-start})
    for name,domain,bad in jobs:check(name,domain,bad,"QF_LIA")
    a=[z3.BitVec("digest_a_"+str(i),64) for i in range(4)]
    b=[z3.BitVec("digest_b_"+str(i),64) for i in range(4)]
    check("full_32_byte_digest_equality",[],z3.And(*[x==y for x,y in zip(a,b)])!=(z3.Concat(*a)==z3.Concat(*b)),"QF_BV")
    check("full_32_byte_digest_nonzero",[],((a[0]|a[1]|a[2]|a[3])!=0)!=(z3.Concat(*a)!=0),"QF_BV")
    return results
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("output",type=Path);a.add_argument("cases",type=Path);a=a.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=Path(__file__).with_name("q32_receipt_frame.hepta").read_bytes()
    checked=contract(raw);queries=lemmas();cases=json.loads(a.cases.read_bytes())
    manifest=(("q32_receipt_frame",65536),);sigs={"q32_receipt_frame":{"params":["readbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":65536}}
    negatives={}
    for name,old,new in (("wrong_domain_last_byte",b"w_last:u8 = const 49",b"w_last:u8 = const 48"),
                          ("wrong_event_endianness",b"buffer.store.u64.be(e_dst,e_dstpos,e_seq)",b"buffer.store.u64.le(e_dst,e_dstpos,e_seq)"),
                          ("digest_prefix_only",b"ret(q_all)",b"ret(q_eq0)"),
                          ("wrong_complete_value_binding",b"compare.eq(y_actual,y_val)",b"compare.ne(y_actual,y_val)")):
        require(raw.count(old)==1,("missing mutant source",name))
        mutated=raw.replace(old,new);p=assemble_program(mutated)
        try:contract(mutated)
        except ValueError:pass
        else:raise RuntimeError("changed semantic source admitted")
        image=emit_program_machine(p,foreign_buffer_exports=manifest);lib=a.output/(name+".so")
        compile_program_machine(image,program=p,output=lib,kind="shared",linker="ld")
        actual=run_native_batch(lib.read_bytes(),sigs,cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
        require(actual["status"]=="returned" and actual["termination_confirmed"],("mutant failed execution",name))
        bad=[i for i,row in enumerate(actual["report"]["observations"]) if row["mismatch"]]
        require(bool(bad),("wrong native semantics unobserved",name))
        negatives[name]={"mutated_core_sha256":p.sha256,"actual_mismatch_indices":bad}
    (a.output/"frame-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-frame-lemmas.v1","solver_version":z3.get_version_string(),"queries":len(queries),
      "source_contract":checked,"actual_native_mutants":negatives,"authority":"DENY_ALL",
      "scope":"integer offset/extent and digest comparison lemmas plus exact reviewed typed Core CFG. No whole emitted machine-code proof."}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
