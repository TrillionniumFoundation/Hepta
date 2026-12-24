"""Exact typed response preflight and native size/decimal/ASCII lemmas."""
from pathlib import Path
import argparse,ast,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import z3
import generate
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
CORE="5989e01f897eccaa925e5ca0355e8babeefd65c24c6d7da0dfc7a0091223b9bb"
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def contract(raw):
    p=assemble_program(raw);require(p.sha256==CORE and raw==render_assembly(generate.document()).encode(),"exact reviewed response Core/source drift")
    nodes=ast.parse(generate.source()).body;fs={n.name:n for n in nodes}
    direct=[]
    for n in nodes:
        def walk(node,guards=()):
            if isinstance(node,ast.If):
                for item in node.body:walk(item,guards+(ast.unparse(node.test),))
                for item in node.orelse:walk(item,guards+("NOT "+ast.unparse(node.test),))
            else:
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ("store","store_word"):
                    require("mode == 1" in guards,("unguarded actual store",n.name));direct.append(n.name)
                for child in ast.iter_child_nodes(node):walk(child,guards)
        for child in n.body:walk(child)
    require(set(direct)=={"lit","put"},"unexpected direct write helper")
    writers=set(direct)
    while True:
        grown=writers|{n.name for n in nodes if any(isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id in writers for c in ast.walk(n))}
        if grown==writers:break
        writers=grown
    require("response_ok" not in writers and "row_ok" not in writers,"preflight writes")
    for name in writers-{"native_response"}:
        n=fs[name]
        require(any(a.arg=="mode" for a in n.args.args),("writer missing read-only pass mode",name))
        require(not any(isinstance(c,ast.Name) and isinstance(c.ctx,ast.Store) and c.id=="mode" for c in ast.walk(n)),("writer mutates mode",name))
        for call in ast.walk(n):
            if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name) or call.func.id not in writers:continue
            target=fs[call.func.id];m=next(i for i,a in enumerate(target.args.args) if a.arg=="mode")
            require(isinstance(call.args[m],ast.Name) and call.args[m].id=="mode",("writer loses dry-run mode",name,call.func.id))
    entry=fs["native_response"]
    require(ast.unparse(entry.body[0].test)=="response_ok(s, rin, rout) == 0" and
      ast.unparse(entry.body[1].value)=="emit_response(s, rout, o, 0)" and
      ast.unparse(entry.body[2].test)=="size > 1048576 or size > length(o)" and
      ast.unparse(entry.body[3].value)=="emit_response(s, rout, o, 1)","complete preflight/dry-run/write ordering")
    literals=generate.LITERALS
    require(all(all(ord(c)<128 for c in v) for v in literals.values()),"non-ASCII fixed JSON literal")
    # Conservative independent output bound from the original one-organ fields:
    # 4096 header bytes, 2048 each per-row metadata and all ID/reason lists,
    # 21 bytes per signed i64 JSON lexeme including comma.
    fixed=sum(len(v) for v in literals.values())+7*66+20+130+64
    perrow=sum(len(literals[n]) for n in ("PATH_ID","PROJECTION","COST","RISK","SUPPORT","VALUES","VERIFY","CLOSE_OBJ",
          "REJECT_ID","REASONS","R0","R1","R2","REJECT_END"))+4*131+3*66+19+10+8
    require(fixed<4096 and perrow<2048,"reviewed ASCII field bounds")
    return {"core_sha256":p.sha256,"source_sha256":sha(raw),"direct_writers":sorted(set(direct)),"transitive_writers":sorted(writers),
      "every_store_dominated_by_write_mode":True,"dry_run_mode_0_preserved_through_all_writer_calls":True,
      "full_preflight_and_exact_output_extent_before_mode_1":True,"conservative_header_bound":4096,"conservative_per_candidate_bound":2048,
      "full_emitted_code_proof":False}
def lemmas():
    n,i,total,start,horizon,d,rem,p,orig,x=z3.Ints("n i total start horizon digit remainder power original x")
    row=248+296*i;base=248+296*n;rb=[n>=1,n<=128,total>=2*n,total<=8320]
    jobs=[
      ("row_extent",rb+[i>=0,i<n],z3.Or(row<248,row+296>base)),
      ("value_vector_extent",rb+[start>=0,horizon>=1,horizon<=512,start+horizon+1<=total,i>=0,i<=horizon],
       z3.Or(base+8*(start+i)<base,base+8*(start+i)+8>base+8*total)),
      ("rank_input_output_extents",rb+[i>=0,i<n],z3.Or(32+40*i+40>32+40*n,32+16*i+16>32+16*n)),
      ("complete_response_bound",rb,4096+2048*n+21*total>=1048576),
      ("max_original_raw_events_from_two_digests",[total>=0,x>=128*total,x<=1048576],total>8192),
      ("legal_stable_ASCII_needs_no_escape",[z3.Or(z3.And(x>=48,x<=57),z3.And(x>=65,x<=90),z3.And(x>=97,x<=122),x==46,x==95,x==45,x==58)],z3.Or(x<32,x==34,x==92,x>127)),
      ("hex_nibble_lowercase_ascii",[x>=0,x<=15],z3.Not(z3.Or(z3.And(z3.If(x<10,x+48,x+87)>=48,z3.If(x<10,x+48,x+87)<=57),z3.And(z3.If(x<10,x+48,x+87)>=97,z3.If(x<10,x+48,x+87)<=102)))),
      ("repeated_subtraction_digit_bound",[p>0,orig>=0,orig<10*p,rem>=0,d>=0,orig==d*p+rem],d>=10),
      ("next_decimal_place_bound",[p>=1,orig>=0,orig<10*p,d>=0,rem>=0,rem<p,orig==d*p+rem],z3.Or(d>9,rem>=p)),
      ("signed_word_magnitude",[x>=(1<<63),x<(1<<64)],z3.Or((1<<64)-x<1,(1<<64)-x>(1<<63)))]
    out=[]
    for name,domain,bad in jobs:
        s=z3.SolverFor("QF_NIA" if "subtraction" in name or "decimal" in name else "QF_LIA");s.set(timeout=5000);s.add(*domain,bad)
        text=s.to_smt2();t=time.monotonic_ns();status=s.check();require(status==z3.unsat,(name,str(status)))
        out.append({"name":name,"solver":str(status),"query_sha256":sha(text.encode()),"smt2":text,"wall_ns":time.monotonic_ns()-t})
    return out
def authored(source):
    nodes=ast.parse(source).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        functions.append({"name":n.name,"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"ndu_q32_native_response","functions":functions})
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);ap.add_argument("cases",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=(HERE/"q32_native_response.hepta").read_bytes();checked=contract(raw);queries=lemmas()
    cases=json.loads(a.cases.read_bytes());cases=[x for x in cases if len(x["arguments"][0]["bytes_hex"])<24000]
    sigs={"native_response":{"params":["readbuf","readbuf","readbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20}}
    manifest=(("native_response",1<<20),);source=generate.source();neg={}
    for n,old,new in (("uppercase_hex","return choose(c < 10, c + 48, c + 87)","return choose(c < 10, c + 48, c + 55)"),
         ("wrong_signed_decimal","at = put(o, at, 45, mode)","at = put(o, at, 43, mode)"),
         ("wrong_original_path_order","while load_word(s, row_offset(i) + 136) != ordinal:","while i < ordinal:"),
         ("wrong_rank_mask_gate","if load_word(rout, rank_out_offset(i)) != mask:","if load_word(rout, rank_out_offset(i)) == mask:"),
         ("wrong_exact_extent","if size > 1048576 or size > length(o):","if size > 1048576 or size >= length(o):")):
        require(source.count(old)==1,("mutation source drift",n))
        p=assemble_program(render_assembly(authored(source.replace(old,new))).encode())
        try:contract(render_assembly(p.as_dict()).encode())
        except ValueError:pass
        else:raise RuntimeError("changed source not rejected")
        image=emit_program_machine(p,foreign_buffer_exports=manifest);lib=a.output/(n+".so")
        compile_program_machine(image,program=p,output=lib,kind="shared",linker="ld")
        bad=[]
        for off in range(0,len(cases),8):
            r=run_native_batch(lib.read_bytes(),sigs,cases[off:off+8],timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
            require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],("mutated owner",n,r["status"]))
            bad.extend(off+i for i,x in enumerate(r["report"]["observations"]) if x["mismatch"])
        require(bool(bad),("wrong native semantics not detected",n))
        neg[n]={"actual_native_mismatch_indices":bad,"mutated_core_sha256":p.sha256}
    (a.output/"response-queries.json").write_text(json.dumps(queries,indent=2,sort_keys=True)+"\n")
    report={"schema":"hepta.hia.experimental.ndu-q32-native-response-lemmas.v1","solver_version":z3.get_version_string(),
     "queries":len(queries),"source_contract":checked,"actual_native_mutants":neg,"authority":"DENY_ALL",
     "scope":"bounded extent/ASCII/decimal lemmas and exact source dry-run/write-mode guard, no whole emitted-machine refinement or authority"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
