"""Actual original-B3 compiled terminal planner: native discovery and exact readback."""
import argparse,hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from terminal_frame import frame,reference,sha,need,TYPE,OUT_MAGIC,INVALID,NO_SPACE,U,put
from materializer_frame import build,extended,oracle,serialize_native,IN_MAGIC,RESULT_MAGIC
from terminal_fixtures import subjects,mutated
B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
ORIGINAL_COLD="90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5"
OVER_SOURCE="3fc9541e3c24e976cbdb4cde57bf3306d4138779e827ad6e368fe65b25741438"
COMPACT_SOURCE="47051c9ea78a5b08f8d6d85fc5e425eb745da794d9869bdd20c2cb6902e021bd"
COMPACT_GENERATION="eab6707f5bc2f530ffb763dba73f09fb42283f84daf521a45f2e430537546139"
NATIVE_OBSERVER_HELPER="005c6ee7ff6bb86c58d670499c46d24abce89ebf529d2d2f9752682a0b83d6d4"
LIMIT=1<<20
def write(p,b):
    with Path(p).open("xb") as f:f.write(b)
def jwrite(p,x):write(p,(json.dumps(x,indent=2,sort_keys=True)+"\n").encode())
def complete(o):return o.get("status")=="OWNED_PROCESS_COMPLETED" and o.get("returncode")==0 and o.get("cleanup",{}).get("complete") is True and o["cleanup"].get("observed_echild") is True
def observer(path):
    need(sha(path.read_bytes())==NATIVE_OBSERVER_HELPER,"exact prior actual native observer helper")
    spec=importlib.util.spec_from_file_location("terminal_native_observer",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.native
def preflight(a):
    from tools.qualify_hia_hcl2_experimental import capture
    from hepta.hia_opcodes import OPCODES
    s=capture(a.compiler,a.cold)
    need(sha(s[0])==B3 and sha(s[1])==ORIGINAL_COLD,"original actual admitted historical B3")
    g=json.loads((a.generated/"generation.json").read_bytes());src=(a.generated/"terminal_merge_materializer.hepta").read_bytes()
    need(sha(src)==g["source_sha256"] and g["opcode_ids"]=={k:i+1 for i,k in enumerate(sorted(OPCODES))},"actual exact planner source/opcode frame")
    old=(a.overcap/"selfhost_lookup_composed_f112_f113.hepta").read_bytes();new=(a.compact/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    need(sha(old)==OVER_SOURCE and sha(new)==COMPACT_SOURCE and sha((a.compact/"generation.json").read_bytes())==COMPACT_GENERATION,"exact source/control artifacts")
    need(sha(a.native_helper.read_bytes())==NATIVE_OBSERVER_HELPER,"actual native observer helper identity")
    return s,g,src,old,new
def vm(program,source,out,work):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    m=_Machine(program,1_000_000,16*LIMIT,None,256)
    roots=[_Owner(-1,bytearray(source)),_Owner(-2,bytearray(out)),_Owner(-3,bytearray(work))]
    args=[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)]
    f=next(x for x in program.as_dict()["functions"] if x["name"]=="f0")
    try:
        result=m.invoke(f,args);need(len(result)==1,"planner return");status=("returned",result[0])
        need(not m.owners and not m.chains and m.loans_started==m.loans_ended,"planner resource equivalence")
    except HIAProgramTrap as exc:status=("trapped",exc.code)
    need(bytes(roots[0].data)==source,"planner immutable input")
    return status,bytes(roots[1].data),bytes(roots[2].data)
def vm_subject(program,fname,seed):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    m=_Machine(program,100000,16*LIMIT,None,256)
    f=next(x for x in program.as_dict()["functions"] if x["name"]==fname);args=[];roots=[]
    for p in f["params"]:
        t=p["type"]
        if t=="bool":args.append(bool(seed&1))
        elif t in ("u64","u32","usize"):args.append((0,1,4,255)[(seed//2)%4])
        elif t in ("readbuf","mutbuf"):
            o=_Owner(-1-len(roots),bytearray(b"\xa5"*4));roots.append(o);args.append(_View(o,t=="mutbuf"))
        else:raise ValueError(("unsupported synthetic subject type",t))
    try:result=m.invoke(f,args);status=("returned",result)
    except HIAProgramTrap as exc:status=("trapped",exc.code)
    return status,tuple(bytes(o.data) for o in roots)
def child(a):
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.qualify_hia_selfhost import compile_stage
    from tools.qualify_hia_hcl2_experimental import preserved
    s,g,src,old,new=preflight(a);native=observer(a.native_helper)
    out=a.output/"candidate";out.mkdir(mode=0o700)
    image_path,receipt=compile_stage(out,"native-terminal-merge-materializer",a.compiler,src)
    image=image_path.read_bytes();program=assemble_program(src);opcodes=g["opcode_ids"];const=opcodes["const"];opcode_count=len(opcodes)
    rows=[];semantic=[]
    def run_case(name,raw,cap,workspace):
        initial=bytes([0xa5])*cap;w=bytes([0x6b])*workspace
        code,expected,mapping=oracle(raw,cap,workspace,opcode_count,const)
        expected_out=initial if expected is None else expected+initial[len(expected):]
        expected_w=w
        if expected is not None:
            n=struct.unpack_from("<Q",raw,16)[0]
            expected_w=mapping+w[8*n:]
        exact=(("returned",code),expected_out,expected_w)
        result_vm=vm(program,raw,initial,w);result_native=native(image,raw,initial,w)
        need(result_vm==result_native==exact,("actual native/VM/reference mismatch",name,code,result_vm[0],result_native[0]))
        row={"case":name,"frame_sha256":sha(raw),"frame_bytes":len(raw),"output_capacity":cap,"workspace_capacity":workspace,
             "status_u32":code,"full_output_sha256":sha(expected_out),"full_workspace_sha256":sha(expected_w),
             "immutable_source":True,"actual_VM_native_reference_exact":True,"output_unchanged":expected_out==initial,"workspace_unchanged":expected_w==w}
        if expected is not None:
            n,e=struct.unpack_from("<QQ",expected,16);row.update(blocks=n,edges=e,removed=U(raw,16)-n,materialized_result_sha256=sha(expected))
        rows.append(row);return expected
    actual_doc=assemble_program(old).as_dict()
    actual_frame,base_frame,binding,bodies=build(actual_doc,["f112","f113"],opcodes)
    actual_result=run_case("exact-1802-overcap-composition",actual_frame,LIMIT,LIMIT)
    reached=serialize_native(actual_doc,["f112","f113"],actual_frame,actual_result,opcodes)
    compact=render_assembly(reached).encode()
    need(compact==new,"actual native-discovered map reconstructs exact #1814 compact HIA source")
    assemble_program(compact)
    need(U(actual_frame,16)-U(actual_result,16)==12,"native materialized 12 fewer blocks")
    write(out/"actual-input.frame.bin",actual_frame);write(out/"actual-output.materialized.bin",actual_result)
    jwrite(out/"actual-frame-binding.json",binding)
    write(out/"native-materialized-compact.hepta",compact)
    for name,body in subjects():
        original=assemble_program(body);doc=original.as_dict()
        selected=[f["name"] for f in doc["functions"]];raw,base,bind,bb=build(doc,selected,opcodes)
        n,e=struct.unpack_from("<QQ",raw,16);cap=len(raw)+16
        result=run_case(name,raw,cap,640)
        need(result is not None,"verified diverse subject admitted")
        new_doc=serialize_native(doc,selected,raw,result,opcodes)
        transformed=assemble_program(render_assembly(new_doc))
        # Every selected actual synthetic graph also receives before/after
        # independent VM invocations, including effectful/trapping controls.
        subrows=[]
        for f in doc["functions"]:
            for seed in range(8):
                old_ob=vm_subject(original,f["name"],seed);new_ob=vm_subject(transformed,f["name"],seed)
                need(old_ob==new_ob,("diverse original/merged Core semantics",name,f["name"],seed))
                subrows.append({"function":f["name"],"seed":seed,"status":list(old_ob[0]),"root_sha256":[sha(b) for b in old_ob[1]]})
        semantic.append({"subject":name,"source_sha256":sha(body.encode()),"frame_sha256":sha(raw),"native_removed":n-U(result,16),
                         "compacted_source_sha256":sha(render_assembly(new_doc).encode()),"before_after_VM_cases":subrows})
    # Mutate the actual verified graph frame, not a host candidate label table.
    for name,broken in mutated(base_frame):
        # All prior invalid frame controls preserved using explicit original body table.
        raw=struct.pack("<Q",IN_MAGIC)+broken[8:]+actual_frame[len(base_frame):] if len(broken)>=8 else broken
        if name=="bad-magic":raw=broken+actual_frame[len(base_frame):]
        # Original trailing/truncated frame changes can shift payload; ensure exact malformed status.
        if name=="short-header":raw=actual_frame[:24]
        expected=run_case(name,raw,LIMIT,640)
        need(expected is None and rows[-1]["status_u32"]==INVALID and rows[-1]["output_unchanged"] and rows[-1]["workspace_unchanged"],"malformed frame must refuse transactionally")
    start=len(base_frame)
    for name,at,v in (("zero-body",start,0),("oversize-body",start,1<<63),("body-trailing-by-length",start,U(actual_frame,start)-1),("body-table-last-overflow",start+(len(bodies)-1)*8,1<<64-1)):
        x=bytearray(actual_frame);put(x,at,v);run_case(name,bytes(x),LIMIT,640);need(rows[-1]["status_u32"]==INVALID and rows[-1]["output_unchanged"] and rows[-1]["workspace_unchanged"],"body refusal before writes")
    for name,raw in (("body-truncated",actual_frame[:-1]),("body-extra",actual_frame+b"x"),("length-table-short",actual_frame[:start+7])):
        run_case(name,raw,LIMIT,640);need(rows[-1]["status_u32"]==INVALID and rows[-1]["output_unchanged"] and rows[-1]["workspace_unchanged"],"body extent refusal before writes")
    for cap,ws,name in ((0,640,"zero-output"),(len(actual_result)-1,640,"short-output"),(LIMIT,0,"zero-workspace"),(LIMIT,511,"short-workspace")):
        run_case(name,actual_frame,cap,ws);need(rows[-1]["status_u32"]==NO_SPACE and rows[-1]["output_unchanged"] and rows[-1]["workspace_unchanged"],"capacity refusal before writes")
    preserved(s,a.compiler,a.cold)
    jwrite(out/"qualification.json",{"status":"FINITE_NATIVE_TERMINAL_MERGE_MATERIALIZER_PASS","authority":"DENY_ALL","original_compile_image_sha256":B3,
        "planner_source_sha256":sha(src),"actual_native_image_sha256":sha(image),"actual_native_compilation_receipt":receipt,
        "actual_frame_sha256":sha(actual_frame),"actual_materialized_frame_sha256":sha(actual_result),"actual_removed":U(actual_frame,16)-U(actual_result,16),
        "actual_materialized_compact_source_sha256":sha(compact),"actual_prior_compact_source_byte_equal":compact==new,
        "cases":rows,"fixture_count":len(rows),"actual_planner_VM_native_calls":len(rows)*2,"malformed_refusals":sum(x["status_u32"]==INVALID for x in rows),
        "capacity_refusals":sum(x["status_u32"]==NO_SPACE for x in rows),"diverse_before_after_semantic_subjects":semantic,
        "diverse_before_after_VM_calls":sum(len(x["before_after_VM_cases"])*2 for x in semantic),
        "current_source_author_residual":"Python still assembles/verifies canonical Core and frames exact typed block/body digests and edge vectors; native materializer independently discovers equivalence, removes records, copies exact opaque canonical body bytes, compacts both edge ordinals and preserves vectors. Host serializes native dense output after independent Core/body SHA/readback, verifies exact #1814. Native does not own JSON/SHA, full parsing/SSA or arbitrary input source correspondence.",
        "default_route_changed":False,"matching_cold_qualified":False,"runtime_authority":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","generated","overcap","compact","native_helper","output"):p.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","compiler","cold","generated","overcap","compact","native_helper","output"):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    preflight(a);a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","generated","overcap","compact","native_helper","output"):cmd.extend(["--"+k.replace("_","-"),str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    need(complete(owner),"actual native terminal planner owner failed")
    preflight(a);r=(a.output/"candidate"/"qualification.json").read_bytes()
    need(json.loads(r)["status"]=="FINITE_NATIVE_TERMINAL_MERGE_MATERIALIZER_PASS","actual planner result")
    jwrite(a.output/"qualification.json",{"status":"FINITE_NATIVE_TERMINAL_MERGE_MATERIALIZER_PASS","authority":"DENY_ALL","qualification_sha256":sha(r),"owner":owner})
if __name__=="__main__":main()
