"""Actual old/single-loop combined helper equivalence and candidate recurrence."""
import argparse,hashlib,json,re,struct,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose_candidate import module,dependency,sha,require,write,SOURCE_PIN
LIMIT=1<<20
PRIOR_ARCHIVE="722b14b58b76046455ceb5f5575cd36a7832b3d039ed74e1eacbb8bb05d4ff10"
PRIOR_OVERCAP="3fc9541e3c24e976cbdb4cde57bf3306d4138779e827ad6e368fe65b25741438"
U_IMAGE="2f70e3cdf942e71d095fea881ce8666001d9849a3c87b875d678ab67aa46afa0"
P_IMAGE="4886925cee71bc5c8f83f618a60741288611f15d5b8c7c6f8db6257bf709cd39"
B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
def jwrite(p,x):write(p,(json.dumps(x,indent=2,sort_keys=True)+"\n").encode())
def complete(o):return o.get("status")=="OWNED_PROCESS_COMPLETED" and o.get("returncode")==0 and o.get("cleanup",{}).get("complete") is True and o["cleanup"].get("observed_echild") is True
def capture(a):
    from tools.qualify_hia_hcl2_experimental import capture
    r=capture(a.compiler,a.cold)
    require(sha(r[0])==B3 and sha((a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes())==SOURCE_PIN,"original admitted B3 and source")
    g=json.loads((a.generated/"generation.json").read_bytes())
    require(g["default_author_unchanged"] is True and g["only_changed_functions"]==["f112","f113"] and
            sha((a.generated/"selfhost_lookup_composed_f112_f113.hepta").read_bytes())==g["combined_source_sha256"],"combined source identity")
    for name,h in g["fixture_sha256"].items():require(sha((a.generated/name).read_bytes())==h,"exact combined fixture")
    for kind,d in (("unroll",a.unroll),("prefilter",a.prefilter)):
        for role in ("source","author","qualifier","proof","correctness"):dependency(d,kind,role)
    require(g["combined_source_sha256"]=="cd48ceba8140dcb92c4988803926d5ee8dbac6eb3ffdc5709e4b1c1d5e326bff" and
            g["compacted_shape"]=={"functions":126,"blocks":1532,"operations":8134,"max_block_arity":14} and
            len(g["compaction"]["f112"]["removed_blocks"])==9 and len(g["compaction"]["f113"]["removed_blocks"])==1 and
            g["prior_compact_f112_body_exact"] and len(g["original_and_optional_unchanged_AST_tests"])==2 and
            all(t["status"]=="PASS" and t["tests"]==2 for t in g["original_and_optional_unchanged_AST_tests"]),
            "exact truthful source-compatible candidate capacity and original tests")
    require(sha((a.generated/"optional_source_program.txt").read_bytes())==g["optional_source_program_sha256"],"actual explicit optional author text")
    proof=json.loads(a.proof.read_bytes());require(proof["status"]=="PASS" and len(proof["lemmas"])==8 and all(x["solver_result"]=="unsat" for x in proof["lemmas"]),"exact independent 8 lemma proof")
    require(sha((a.compact/"selfhost_lookup_composed_f112_f113.hepta").read_bytes())=="47051c9ea78a5b08f8d6d85fc5e425eb745da794d9869bdd20c2cb6902e021bd","exact earlier compact source control")
    require(sha((a.prior/"actual_individual_images.zip").read_bytes())==PRIOR_ARCHIVE and
            sha((a.prior/"selfhost_lookup_composed_f112_f113.hepta").read_bytes())==PRIOR_OVERCAP,"exact #1802 durable artifacts")
    return r,g
def child(a):
    from tools.qualify_hia_selfhost import compile_stage
    from tools.qualify_hia_hcl2_experimental import preserved
    from hepta.hia_agent_assembly import assemble_program
    r,g=capture(a);out=a.output/"candidate";out.mkdir(mode=0o700)
    u=module(a.unroll,"unroll","qualifier");p=module(a.prefilter,"prefilter","qualifier")
    with zipfile.ZipFile(a.prior/"actual_individual_images.zip","r") as z:
        require(set(z.namelist())=={"prefilter.image.bin","unroll.image.bin"},"exact prior image archive inventory")
        individual={"f112":z.read("unroll.image.bin"),"f113":z.read("prefilter.image.bin")}
    require(sha(individual["f112"])==U_IMAGE and sha(individual["f113"])==P_IMAGE,"exact two individually recurrent native images")
    suites=[]
    for key,mod in (("f112",u),("f113",p)):
        sources=[(a.generated/(prefix+"_"+key+"_fixture.hepta")).read_bytes() for prefix in ("old","combined")]
        compiled=[];receipts=[]
        for prefix,src in zip(("old","combined"),sources):
            image,receipt=compile_stage(out,prefix+"-"+key,a.compiler,src)
            compiled.append(image.read_bytes());receipts.append(receipt)
        verified=[assemble_program(src) for src in sources];rows=[]
        if key=="f112":
            for source,beg,other,size,record_size,base,cap in mod.case_rows():
                initial=bytes([0xa5])*cap;work=bytearray([0x6b])*LIMIT
                struct.pack_into("<I",work,456,beg);work[464]=size
                if base+4<=len(work):struct.pack_into("<I",work,base,other)
                pos=(base+8)&((1<<64)-1)
                if pos<len(work):work[pos]=record_size
                struct.pack_into("<Q",work,512,base);work=bytes(work)
                exact=mod.expected(source,size,base,cap,initial,work)
                actual=[mod.vm(v,source,initial,work) for v in verified]+[mod.native(v,source,initial,work) for v in compiled]
                require(all(x==exact for x in actual),("composed f112 actual fixture mismatch",beg,other,size,base,cap,[mod.identity(x) for x in actual],mod.identity(exact)))
                row={"source_sha256":sha(source),"source_bytes":len(source),"begin":beg,"other":other,"size":size,
                    "record_size":record_size,"base_u64":str(base),"capacity":cap,**mod.identity(exact)}
                if exact[0][0]=="returned":row["value"]=int.from_bytes(exact[1][:8],"little")
                rows.append(row)
        else:
            for name,source,work,cap in mod.case_rows():
                initial=bytes([0xa5])*cap;exact=mod.expected(source,work,cap,initial)
                actual=[mod.vm(v,source,initial,work) for v in verified]+[mod.native(v,source,initial,work) for v in compiled]
                require(all(x==exact for x in actual),("composed f113 actual fixture mismatch",name,sha(source),sha(work),cap,[mod.identity(x) for x in actual],mod.identity(exact)))
                base,stride,count=struct.unpack_from("<QQQ",source)
                row={"case":name,"source_sha256":sha(source),"source_bytes":len(source),"workspace_input_sha256":sha(work),
                    "base_u64":str(base),"stride_u64":str(stride),"count_u64":str(count),"capacity":cap,**mod.identity(exact)}
                if exact[0][0]=="returned":row["value"]=int.from_bytes(exact[1][:8],"little")
                rows.append(row)
        suites.append({"helper":key,"fixture_count":len(rows),"old_new_vm_native_calls":len(rows)*4,"trap_rows":sum(x["outcome"][0]=="trapped" for x in rows),
                       "old_fixture_image_sha256":sha(compiled[0]),"combined_fixture_image_sha256":sha(compiled[1]),
                       "all_output_workspace_status_exact":True,"rows":rows})
    require([(x["fixture_count"],x["trap_rows"]) for x in suites]==[(607,143),(413,45)],"exact full prior fixture populations")
    # Actual prior-admitted B3 and two fresh successors generate identical
    # candidate bytes; all raw output/workspace/status retained and compared.
    combined=(a.generated/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    initial=bytes([0xa5])*LIMIT;w=bytes(LIMIT);rec=[];image=r[0];baseline=None
    for name in ("C1","C2","C3"):
        actual=p.native(image,combined,initial,w)
        status,raw_out,raw_work=actual
        require(status[0]=="returned" and 0<status[1]<=LIMIT and status[1] not in (4294967294,4294967295),"candidate recurrence actual native success")
        exact_image=raw_out[:status[1]]
        if baseline is None:baseline=actual
        else:require(actual==baseline,"candidate source fixed-point recurrence exact full output/workspace/status")
        write(out/(name+".image.bin"),exact_image)
        rec.append({"generation":name,"input_compiler_sha256":sha(image),"candidate_source_sha256":sha(combined),
                    "produced_image_sha256":sha(exact_image),"produced_bytes":len(exact_image),"output_sha256":sha(raw_out),
                    "workspace_sha256":sha(raw_work),"outcome":list(status)})
        image=exact_image
    require(len({x["produced_image_sha256"] for x in rec})==1 and rec[0]["input_compiler_sha256"]==B3 and rec[1]["input_compiler_sha256"]==rec[0]["produced_image_sha256"] and rec[2]["input_compiler_sha256"]==rec[1]["produced_image_sha256"],"actual recurrence custody")
    candidate=(out/"C1.image.bin").read_bytes()
    for role,im in individual.items():
        cross=p.native(im,combined,bytes([0xa5])*LIMIT,bytes(LIMIT))
        require(cross==baseline,("individual original proof image compiles compact same source exactly",role))
    original=(a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    resource=(a.root/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
    sample=(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    header,body=sample.split(b"\n",1);long_names=header+b"\n"+re.sub(rb"\bv[0-9]+\b",lambda m:b"identifier_long_scoped_"+m.group(),body)
    full=[{"case":"combined-selfsource","source_sha256":sha(combined),"capacity":LIMIT,"all_output_workspace_bytes_equal":True,"all_four_compilers_exact":True,**p.identity(baseline)}]
    individual_u=dependency(a.unroll,"unroll","source").read_bytes()
    individual_p=dependency(a.prefilter,"prefilter","source").read_bytes()
    overcap=(a.prior/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    previous_compact=(a.compact/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    for label,source,cap in (("f112-selfsource",individual_u,LIMIT),("f113-selfsource",individual_p,LIMIT),("overcap-composed-source",overcap,LIMIT),("prior-compact-selfsource",previous_compact,LIMIT),("long-identifiers",long_names,LIMIT),("original-selfhost",original,LIMIT),("exact-resource",resource,LIMIT),("bytesum",sample,LIMIT),
            ("resource-short",resource,79199),("malformed",b"hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n",LIMIT),
            ("leading-zero-malformed",sample.replace(b'"value":0}',b'"value":00}',1),LIMIT),
            ("overflow-malformed",sample.replace(b'"value":0}',b'"value":18446744073709551616}',1),LIMIT)):
        initial=bytes([0xa5])*cap;w=bytes(LIMIT)
        old=p.native(r[0],source,initial,w);new=p.native(candidate,source,initial,w)
        controls={role:p.native(im,source,initial,w) for role,im in individual.items()}
        require(old==new and all(v==old for v in controls.values()),("complete original, individual and compact combined mismatch",label,p.identity(old),p.identity(new),{k:p.identity(v) for k,v in controls.items()}))
        if label in ("f112-selfsource","f113-selfsource"):
            pin=U_IMAGE if label=="f112-selfsource" else P_IMAGE
            require(old[0][0]=="returned" and sha(old[1][:old[0][1]])==pin,"exact prior individual self-source output on all compilers")
        if label=="prior-compact-selfsource":require(old[0][0]=="returned" and sha(old[1][:old[0][1]])=="01cb3f908d121ae68768be048d03b2d4c95aa8296d18e713fc65af38edd00915","exact prior compact self-source compiler output")
        if label=="overcap-composed-source":
            require(old[0]==("returned",4294967295) and struct.unpack_from("<I",old[2],40)[0]==18 and struct.unpack_from("<I",old[2],80)[0]==1535 and old[2][48]==0 and old[1]==initial,"original cap refusal retained on all compilers")
        if label=="original-selfhost":require(old[0]==("returned",len(r[0])) and old[1][:len(r[0])]==r[0],"original exact B3 fixed point unchanged")
        if label=="exact-resource":require(old[0]==("returned",79200) and sha(old[1][:79200])=="0c8b3ee420d492f277c1a13f462a0355d1f5b76fd21b43350cc8c0e5c3f1bf03","original exact resource unchanged")
        if label=="long-identifiers":require(old[0][0]=="returned" and old[0][1] not in (0,4294967295),"valid long names")
        if label in ("leading-zero-malformed","overflow-malformed"):
            err=53 if label=="leading-zero-malformed" else 52
            require(old[0]==("returned",4294967295) and struct.unpack_from("<I",old[2],40)[0]==err and old[1]==initial,"actual exact first error/no output")
        full.append({"case":label,"source_sha256":sha(source),"capacity":cap,"all_output_workspace_bytes_equal":True,"all_four_compilers_exact":True,**p.identity(old)})
    preserved(r,a.compiler,a.cold)
    jwrite(out/"correctness.json",{"status":"FINITE_EXPLICIT_CORRECTNESS_PASS","schema":"hepta.audit.lookup-single-loop-composed-correctness.v1","authority":"DENY_ALL",
        "original_compiler_sha256":B3,"original_cold_report_sha256":sha(r[1]),"combined_source_sha256":sha(combined),"candidate_image_sha256":sha(candidate),"single_loop_proof_sha256":sha(a.proof.read_bytes()),"optional_generation_sha256":sha((a.generated/"generation.json").read_bytes()),
        "candidate_fixed_point_recurrence":rec,"candidate_recurrence_all_raw_output_workspace_status_exact":True,"individual_images_compile_compact_source_exact":True,"all_four_compilers_full_input_output_workspace_status_exact":True,
        "helper_suites":suites,"fixture_count":sum(x["fixture_count"] for x in suites),"vm_native_calls":sum(x["old_new_vm_native_calls"] for x in suites),
        "trapped_cases":sum(x["trap_rows"] for x in suites),"full_compiler_cases":full,"all_full_output_workspace_bytes_equal":True,
        "new_matching_cold_qualified":False,"default_route_changed":False,"runtime_authority":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","unroll","prefilter","prior","compact","proof","generated","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","compiler","cold","unroll","prefilter","prior","compact","proof","generated","output"):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    capture(a);a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","unroll","prefilter","prior","compact","proof","generated","output"):cmd.extend(["--"+k,str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",
        receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    require(complete(owner),"combined finite correctness/recurrence owner failed")
    capture(a);r=(a.output/"candidate"/"correctness.json").read_bytes()
    require(json.loads(r)["status"]=="FINITE_EXPLICIT_CORRECTNESS_PASS","combined child result")
    jwrite(a.output/"qualification.json",{"status":"FINITE_EXPLICIT_CORRECTNESS_PASS","authority":"DENY_ALL","correctness_sha256":sha(r),"owner":owner})
if __name__=="__main__":main()
