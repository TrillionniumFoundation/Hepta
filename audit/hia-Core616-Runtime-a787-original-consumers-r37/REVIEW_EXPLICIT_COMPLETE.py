"""Read-only review of one retained CI artifact. No product code is imported or executed."""
import base64, collections, hashlib, json, pathlib, struct, time, zipfile
ROOT=pathlib.Path("/tmp/hia-root-r37")
ARCHIVE=ROOT/"HIA_a787_Core616_18415658517_Original.zip"
EXPECTED_ARCHIVE="f66f2e38c3cb56dc0db6b8afa842f84778617d46fe86a7ba61f7191525426a4d"
PAIR={"hepta":{"commit":"616daa53ec42f0e155ece0bd0d0af9f102ffdbbc","tree":"dbfe82ff7ffb87d2704f807741636a75695217ee"},"runtime":{"commit":"a787e29f70a38a722ed809cbedf1e46af55a7b19","tree":"226cf2f64af2652535531467ac5c1859a69bdcd4"}}
PINS={}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,m):
    if not v:raise ValueError(m)
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def signature(tool,args):return tool,wire(args)
def read(z,n):
    b=z.read(n);PINS[n]={"bytes":len(b),"sha256":sha(b)};return b
def doc(z,n):return json.loads(read(z,n))
def unwrap(row):
    require("error" not in row,"JSON RPC error")
    r=row["result"]
    if "structuredContent" in r:return r["structuredContent"]
    texts=[c["text"] for c in r.get("content",[]) if c.get("type")=="text"]
    if texts:
        require(len(texts)==1,"single original text response")
        return json.loads(texts[0])
    return r
def terminal(s,jid):
    require(s["job_id"]==jid and s["state"]=="succeeded" and s["exit_code"]==0,"same successful worker terminal")
    require(s["output_complete"] and s["output_durable"] and s["terminal_publication_confirmed"],"complete durable original terminal")
    require(not s["timed_out"] and not s["cancelled"] and not s["automatic_retry"],"original worker did not retry or time out")
    for stream in ("stdout","stderr"):
        require(s["log_synced"][stream] and not s["log_truncated"][stream] and s["log_errors"][stream] is None,"complete original stream state")
def finite_core(program):
    require(program["schema"]=="hepta.hia.program.v8" and program["exports"]==["probe_zero","probe_five","probe_eight"],"exact reviewed Core fixture")
    functions={f["name"]:f for f in program["functions"]}
    require(len(functions)==4 and set(functions)=={"sum_to","probe_zero","probe_five","probe_eight"},"finite four function fixture")
    for f in functions.values():
        require(f["effects"]==[] and f["returns"]==["u32"],"explicit pure unsigned fixture")
    ticks=[0]
    def run(name,args,depth=0):
        require(depth<3,"finite call nesting")
        f=functions[name];require(len(args)==len(f["params"]),"explicit function signature")
        base=dict(zip([p["name"] for p in f["params"]],args));blocks={b["id"]:b for b in f["blocks"]};block=f["entry"];values=args
        while True:
            ticks[0]+=1;require(ticks[0]<1000,"bounded fixture evaluator")
            b=blocks[block];require(len(values)==len(b["params"]),"explicit block signature")
            env=dict(base);env.update(zip([p["name"] for p in b["params"]],values))
            for o in b["ops"]:
                vals=[env[v] for v in o["args"]];op=o["op"]
                require(len(o["out"])==1,"scalar operation")
                if op=="const":
                    value=o["attrs"]["value"];require(type(value) is int and 0<=value<2**32,"u32 constant")
                elif op=="int.add.wrap":
                    require(len(vals)==2 and o["attrs"]=={},"explicit wrap operands");value=(vals[0]+vals[1])%(2**32)
                elif op=="compare.lt":
                    require(len(vals)==2 and o["attrs"]=={},"explicit unsigned comparison");value=vals[0]<vals[1]
                elif op=="call":value=run(o["attrs"]["function"],vals,depth+1)
                else:raise ValueError("unreviewed Core operation "+op)
                out=o["out"][0];require(out["type"]==("bool" if type(value) is bool else "u32"),"declared result type")
                env[out["name"]]=value
            t=b["term"]
            if t["op"]=="ret":
                require(len(t["values"])==1,"scalar return");return env[t["values"][0]]
            if t["op"]=="jump":n=t
            elif t["op"]=="branch":
                require(type(env[t["cond"]]) is bool,"explicit Boolean branch");n=t["then"] if env[t["cond"]] else t["else"]
            else:raise ValueError("unreviewed terminator")
            block=n["target"];values=[env[x] for x in n["args"]]
    return {name:run(name,[]) for name in program["exports"]}
def object_text(b):
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",b)
    require(h[0][:8]==bytes.fromhex("7f454c4602010100") and h[1:4]==(1,62,1),"ELF64 x86-64 object")
    require(h[11]==64 and h[12]==7,"exact object section layout")
    ss=[struct.unpack_from("<IIQQQQIIQQ",b,h[6]+i*64) for i in range(h[12])]
    s=ss[h[13]];names=b[s[4]:s[4]+s[5]];sections={}
    for s in ss:sections[names[s[0]:].split(b"\0")[0].decode()]=s
    text=sections[".text"];raw=b[text[4]:text[4]+text[5]]
    require(text[1]==1 and text[2]==6 and len(raw)==897,"original executable .text")
    require(sections[".rela.text"][5]==0,"no omitted text relocations")
    sym=sections[".symtab"];st=ss[sym[6]];strings=b[st[4]:st[4]+st[5]];exports={}
    for i in range(sym[5]//sym[9]):
        x=struct.unpack_from("<IBBHQQ",b,sym[4]+i*sym[9])
        name=strings[x[0]:].split(b"\0")[0].decode()
        if name:
            require(x[1]==18 and x[3]==1 and x[5]==41,"defined scalar function symbol")
            exports[name]=x[4]
    require(exports=={"probe_zero":774,"probe_five":815,"probe_eight":856},"three original exported entries")
    return raw,exports
start=time.monotonic()
require(ARCHIVE.stat().st_size==108978932 and sha(ARCHIVE.read_bytes())==EXPECTED_ARCHIVE,"entire original archive identity")
results=[]
with zipfile.ZipFile(ARCHIVE) as z:
    names=z.namelist();require(len(names)==len(set(names))==7606,"complete original member namespace")
    stage=doc(z,"hia-consumer-stage/slice-outcomes.json");require(stage["status"]=="PASS","actual original stage result")
    before=doc(z,"hia-consumer-stage/source-before.json");after=doc(z,"hia-consumer-stage/source-after.json")
    for obs in (before,after):
        require(obs["status"]=="PASS" and obs["fresh_complete_Git_blob_and_mode_check"],"original full Git source admission")
        for key,expected in PAIR.items():
            require(all(obs["sources"][key][k]==v for k,v in expected.items()),"exact Core Runtime pair")
    require(before["sources"]==after["sources"] and before["implementations"]==after["implementations"],"same source bookends")
    cold_raw=read(z,"hia-consumer-cold.json");cold=json.loads(cold_raw)
    require(cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11 and all(v is True for v in cold["checks"].values()),"original cold11")
    require(cold["returncode"]==0 and cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3,"original cold budgets")
    owner=doc(z,"hia-consumer-cold.cold/process-owner.json")
    require(set(cold["process_owner"])==set(owner)|{"receipt_sha256","supervisor_returncode"} and all(cold["process_owner"][k]==v for k,v in owner.items()) and cold["process_owner"]["receipt_sha256"]==sha(read(z,"hia-consumer-cold.cold/process-owner.json")) and cold["process_owner"]["supervisor_returncode"]==0 and owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and not owner["timed_out"] and owner["exit_observed_before_deadline"],"original cold process relation")
    clean=owner["cleanup"];require(clean["complete"] and clean["leader_reaped"] and clean["observed_echild"] and not clean["remaining_direct_children"] and not clean["errors"] and not clean["deadline_exceeded"],"original cold owner closure")
    require(sha(read(z,"hia-consumer-cold.cold/process-owner.json.request.json"))==owner["request_sha256"],"original cold request bytes")
    nested_raw=read(z,"hia-consumer-cold.cold/qualification.json");nested=json.loads(nested_raw)
    require(sha(nested_raw)==cold["nested_report_sha256"] and len(nested["checks"])==5157 and all(v is True for v in nested["checks"].values()),"original complete5157 nested checks")
    previous=None
    for base in ("hia-complete-pipeline-mcp","hia-complete-pipeline-object-consumer"):
        raw=read(z,base+"/report.json");r=json.loads(raw)
        require(r["schema"]=="hepta.runtime.complete-pipeline-source-mcp.v1" and r["status"]=="PASS" and not r["cleanup_errors"],"actual retained MCP report")
        require(r["sources"]==r["sources_after"]==PAIR and all(v is True for v in r["checks"].values()),"MCP exact pair and checks")
        require(len(r["transport_sessions"])==2,"original first and restarted Rust sessions")
        tools=r["tools_list"];tools=tools["tools"] if isinstance(tools,dict) else tools
        require(len(tools)==127,"actual tools list")
        protocol=[];index=collections.defaultdict(list)
        for si,s in enumerate(r["transport_sessions"]):
            require(s["stderr"]=="","retained Rust stderr")
            for x in s["protocol"]:
                q,p=x["request"],x["response"];require(q["id"]==p["id"] and q["jsonrpc"]==p["jsonrpc"]=="2.0","original RPC correlation")
                if q["method"]=="tools/call":
                    b=unwrap(p);item=(si,q["id"],q["params"]["name"],q["params"].get("arguments",{}),b)
                    protocol.append(item);index[signature(item[2],item[3])].append(item)
        for call in r["calls"]:
            require(any(x[4]==call["response"] for x in index[signature(call["tool"],call["arguments"])]),"completed public call must occur in actual Rust protocol")
        workers=[]
        for tool,w in r["original_workers"].items():
            jid=w["owner"]["id"];terminal(w["status"],jid);require(w["owner"]["launch_state"]=="launched" and w["owner"]["launch_error"] is None,"actual original worker owner")
            capture=doc(z,base+"/worker-"+tool+"/"+jid+".json")
            require(capture==w["capture"] and capture["job_id"]==jid and capture["status"]=="COMPLETE","same complete capture")
            streams={}
            for stream in ("stdout","stderr"):
                b=read(z,base+"/worker-"+tool+"/"+jid+"."+stream);streams[stream]=b;ref=capture["streams"][stream];obs=ref["observation"]
                require(ref["retained_bytes"]==len(b) and ref["sha256"]==sha(b) and obs["eof"] and obs["next_offset"]==obs["size"]==len(b),"full original stream bytes")
                require(w["status"]["log_bytes"][stream]["seen"]==w["status"]["log_bytes"][stream]["stored"]==len(b),"terminal full stream count")
            require(streams["stderr"]==b"" and json.loads(streams["stdout"])==w["worker"],"original complete Worker report")
            call=next(c for c in r["scene"]["original_calls"] if c["tool"]==tool)
            worker=w["worker"];require(worker["complete"] and worker["tool"]==tool and worker["response"]==call["response"],"business role binds actual Worker response")
            for key,v in r["installation"].items():require(worker[key]==v,"same worker installation")
            actual=index[signature(tool,call["arguments"])]
            accepted=[x[4] for x in actual if x[4].get("status")=="accepted"]
            require(accepted and all(x["operation"]["job_id"]==jid and x["operation"]["request_sha256"]==worker["request_sha256"] for x in accepted),"accepted operation binds original owner and request")
            require(any(x[4]==call["response"] for x in actual),"accepted request has actual completed response")
            reads=[x for x in protocol if x[2]=="process_read" and x[3].get("job_id")==jid]
            require(len(reads)==1,"one original full worker stream read")
            for stream in ("stdout","stderr"):
                b=reads[0][4][stream];require(bytes.fromhex(b["bytes_hex"])==streams[stream] and b["offset"]==0 and b["next_offset"]==b["size"]==len(streams[stream]) and b["eof"],"public read equals retained worker bytes")
            statuses=[x[4] for x in protocol if x[2]=="process_status" and x[3].get("job_id")==jid]
            require(statuses,"actual public status observed")
            for status in statuses:terminal(status,jid)
            workers.append({"tool":tool,"owner_id":jid,"request_sha256":worker["request_sha256"],"raw_stdout_sha256":sha(streams["stdout"]),"accepted_polls":len(accepted),"actual_public_terminal_observations":len(statuses)})
        require(len(workers)==3 and len({x["owner_id"] for x in workers})==3,"three distinct business owners")
        readbacks={};retained=0;page_count=0
        for row in r["scene"]["readback"]:
            b=read(z,base+"/"+row["path"]);a=row["artifact"];key=wire(a)
            require(len(b)==row["bytes"] and sha(b)==row["sha256"]==a["sha256"],"complete readback artifact bytes")
            readbacks[key]=(row,b)
            if "retained_origin" in row:
                o=row["retained_origin"];require(previous is not None and o["method"]=="retained_actual_MCP_readback","retained source provenance")
                old=previous[wire(o["original_artifact"])];require(old[1]==b and o["original_path"].endswith("/"+old[0]["path"]),"exact original source readback reused")
                require(o["prepared_context_sha256"]==r["prepared_context"]["sha256"],"prepared original context")
                retained+=1;continue
            pages={}
            for call in r["calls"]:
                if call["tool"]!="hia_read" or call["arguments"].get("artifact")!=a or call["response"].get("status")!="completed":continue
                value=call["response"]["result"];require(value["artifact"]==a,"same paginated artifact")
                cursor=call["arguments"].get("cursor");entry=(value["encoding"],value["content"],value["next_cursor"])
                require(cursor not in pages or pages[cursor]==entry,"same cursor unchanged")
                pages[cursor]=entry
            cursor=None;parts=[];seen=set()
            while True:
                require(cursor in pages and cursor not in seen,"complete finite cursor chain")
                seen.add(cursor);encoding,content,next_cursor=pages[cursor]
                require(encoding in ("utf8","base64"),"explicit retained encoding")
                parts.append(content.encode() if encoding=="utf8" else base64.b64decode(content,validate=True));page_count+=1
                if next_cursor is None:break
                cursor=next_cursor
            require(b"".join(parts)==b,"actual paginated MCP bytes equal whole original")
        def artifact(a):return readbacks[wire(a)][1]
        s=r["scene"];calls={c["tool"]:c for c in s["original_calls"]}
        imported=calls["hia_candidate"];verified=calls["hia_verify"];emitted=calls["hia_emit"]
        candidate=imported["response"]["result"]["candidate"];context=imported["arguments"]["context"]
        core=artifact(candidate);require(core==artifact(imported["arguments"]["change"]["source"]),"import exact canonical Core")
        require(verified["arguments"]["candidate"]==emitted["arguments"]["candidate"]==candidate and verified["arguments"]["context"]==emitted["arguments"]["context"]==context,"same candidate and context")
        require(verified["arguments"]["claims"]==["core_admission"] and verified["arguments"]["subject"]=={"kind":"core"},"exact admission claim scope")
        verification=verified["response"]["result"]["verification_receipt"]
        require(emitted["arguments"]["verification_receipts"]==[verification],"same Core verification receipt supplied to emitter")
        v=json.loads(artifact(verification));require(v["candidate"]==candidate and v["candidate_core_sha256"]==sha(core) and v["context"]==context,"receipt exact Core")
        require(len(v["checks"])==1 and v["checks"][0]["claim"]=="core_admission" and v["checks"][0]["status"]=="proved","original admission result")
        evidence=json.loads(artifact(v["checks"][0]["evidence_artifact"]));require(evidence["core_sha256"]==evidence["input_sha256"]==sha(core) and int(evidence["canonical_bytes"])==len(core),"exact original checker evidence")
        result=emitted["response"]["result"];obj=artifact(result["native_artifact"]);build=json.loads(artifact(result["build_receipt"]))
        require(build["candidate"]==candidate and build["core_sha256"]==sha(core) and build["verification_receipts"]==[verification],"build linked to exact Core receipt")
        require(build["native_artifact"]==result["native_artifact"] and build["output_kind"]=="object" and build["codegen_backend"]=="hia-native-complete-pipeline-source","same object product")
        require(all(build[k] is False for k in ("external_assembler_used","linker_used","llvm_codegen_used","machine_refinement_proved","native_execution_observed","target_executed")),"preserve producer scope")
        binding=json.loads(artifact(build["complete_pipeline_binding"]));require(binding==s["candidate_binding"] and binding["canonical_core_sha256"]==sha(core),"original candidate binding")
        obs=binding["observations"];require(artifact(obs["cold-report.json"])==cold_raw,"same actual cold record")
        operator=json.loads(artifact(obs["operator-build.json"]));compiler=artifact(obs["hia-workspace-compile"]);source_binding=json.loads(artifact(obs["source-binding.json"]))
        require(source_binding==s["source_binding"] and source_binding["cold_report_sha256"]==sha(cold_raw) and source_binding["executable_sha256"]==sha(compiler),"source to actual compiler")
        source_bytes=artifact(obs["source-manifest.json"]);source_manifest=json.loads(source_bytes)
        require(source_manifest==cold["source_manifest"]==source_binding["source_manifest"] and len(source_manifest)==2914,"same complete2914 source binding")
        require(sha(source_bytes)==source_binding["source_manifest_sha256"]==r["cold_source_binding"]["source_manifest_sha256"],"exact source manifest bytes")
        for name,digest in source_manifest.items():require(sha(read(z,"hia-consumer-cold.cold/source/"+name))==digest,"actual retained export source "+name)
        inner=json.loads(artifact(build["producer_receipt_artifact"]));require(inner==s["inner_receipt"] and inner==build["producer_receipt"],"unchanged inner producer receipt")
        require(inner["operator_manifest"]==operator and inner["manifest_sha256"]==sha(artifact(obs["operator-build.json"])) and inner["executable_sha256"]==sha(compiler),"exact installed native compiler")
        capture=inner["capture"];workspace=artifact(obs["workspace.json"])
        workspace_doc=json.loads(workspace);core_doc=json.loads(core);module_core=dict(core_doc);exports=module_core.pop("exports",None)
        if exports is None:
            require(module_core["module"]=="discovery_identity" and binding["entry"]=="identity","explicit identity fixture export");exports=["identity"]
        require(workspace_doc=={"schema":"hepta.hia.core-workspace.v1","entry":module_core["module"],"modules":[{"core":module_core,"imports":[],"exports":exports}]},"exact explicit Core and module interface supplied to native compiler")
        require(capture["returncode"]==0 and capture["leader_reaped"] and capture["stdin_bytes"]==capture["stdin_written_bytes"]==len(workspace) and capture["stdin_sha256"]==sha(workspace),"original native compilation input")
        require(capture["stdout_complete"] and capture["stdout_bytes"]==len(obj) and capture["stdout_sha256"]==sha(obj)==inner["output_sha256"],"original native compilation output")
        native_cases=[]
        if base.endswith("object-consumer"):
            consumer=r["external_object_consumer"];prefix=base+"/object-consumer/"
            require(consumer==s["external_object_consumer"]==doc(z,prefix+"report.json") and consumer["status"]=="PASS","actual separate consumer report")
            require(read(z,prefix+"delivered-core.o")==obj and read(z,prefix+"delivered-workspace.receipt.json")==artifact(build["producer_receipt_artifact"]),"actual delivered object and original receipt")
            reference=doc(z,prefix+"reference.json");require(reference==consumer["reference"] and reference["core_sha256"]==sha(core),"actual independent reference binding")
            expected=finite_core(json.loads(core));require(expected=={"probe_zero":37,"probe_five":47,"probe_eight":65},"independent exact finite Core evaluation")
            text,exports=object_text(obj);linker=read(z,prefix+"linker/hia-elf-link");require(sha(linker)==consumer["linker_sha256"],"actual retained native HIA linker")
            require(sha(read(z,prefix+"linker/build.json"))==consumer["linker_build_sha256"],"same linker build")
            require(consumer["cases_passed"]==3 and len(consumer["cases"])==3,"three actual native cases")
            for case in consumer["cases"]:
                entry=case["entry"];value=expected[entry];final=read(z,prefix+entry+".elf")
                binding=doc(z,prefix+entry+".binding.json");execution=doc(z,prefix+entry+".execute.json");link=doc(z,prefix+entry+".link.json")
                require(binding==case["binding"] and execution==case["execution"],"original consumer records")
                h=struct.unpack_from("<16sHHIQQQIHHHHHH",final);require(h[1:]==(2,62,1,4194536,64,0,0,64,56,3,0,0,0),"static final ELF header")
                segments=[struct.unpack_from("<IIQQQQQQ",final,64+i*56) for i in range(3)]
                require(segments==[(1,5,0,4194304,4194304,1153,1153,4096),(1,6,4096,4198400,4198400,0,0,4096),(1685382481,6,0,0,0,0,0,16)],"exact static non-WX loader layout")
                startup=bytes.fromhex("31ed4883e4f0e8")+struct.pack("<i",256+exports[entry]-243)+bytes.fromhex("4889c7b83c0000000f050f0b00")
                header=struct.pack("<16sHHIQQQIHHHHHH",bytes.fromhex("7f454c46020101000000000000000000"),2,62,1,4194536,64,0,0,64,56,3,0,0,0)
                program_headers=b"".join(struct.pack("<IIQQQQQQ",*s) for s in segments)
                assembled=header+program_headers+startup+text+bytes(4096-1153)
                require(final==assembled and len(final)==4096,"whole final file and original text exact")
                require(binding["object_sha256"]==sha(obj) and binding["final_sha256"]==sha(final) and binding["text_sha256"]==sha(text) and binding["entry_text_offset"]==exports[entry],"actual object entry to final binding")
                link_input=read(z,prefix+entry+".link-input");lc=link["capture"]
                require(link_input==b"HIALNK01"+struct.pack("<QQQ",1,len(entry),0)+entry.encode()+struct.pack("<Q",len(obj))+obj,"exact native HIA linker frame contains the selected symbol and entire original object")
                require(link["linker_sha256"]==sha(linker) and lc["stdin_bytes"]==lc["stdin_written_bytes"]==len(link_input) and lc["stdin_sha256"]==sha(link_input) and lc["stdout_bytes"]==len(final) and lc["stdout_sha256"]==sha(final) and lc["stdout_complete"] and lc["returncode"]==0,"actual original link input/output")
                require(execution["status"]=="PASS" and execution["expected_exit"]==execution["returncode"]==value and execution["final_sha256"]==sha(final),"actual result matches independently evaluated Core")
                require(execution["execution"]=="held-parent-sealed-memfd-exec" and execution["descriptor_seals"]==15 and execution["exact_sealed_bytes_before_and_after"] and execution["leader_reaped"] and execution["owned_process_group_cleanup_returned"] and execution["wall_limit_seconds"]==5 and execution["wall_seconds"]<5,"original execution custody and unchanged budget")
                for stream in ("stdout","stderr"):
                    b=read(z,prefix+entry+".execute."+stream);require(b==b"" and execution[stream]["bytes"]==execution[stream]["observed_total_bytes"]==0 and execution[stream]["prefix_complete"] and execution[stream]["sha256"]==sha(b),"actual empty completed output")
                native_cases.append({"entry":entry,"Core_value":value,"actual_exit":execution["returncode"],"final_sha256":sha(final),"entry_text_offset":exports[entry],"whole_file_bytes":len(final)})
        results.append({"base":base,"report_sha256":sha(raw),"public_calls":len(r["calls"]),"protocol_pairs":[len(s["protocol"]) for s in r["transport_sessions"]],"tools":len(tools),"workers":workers,"readback_artifacts":len(readbacks),"actual_read_pages":page_count,"retained_original_readbacks":retained,"bound_source_files":len(source_manifest),"native_cases":native_cases,"scope":r["scope"]})
        previous=readbacks
review={"schema":"hia.audit.explicit-complete-pipeline.original-root-review.v1","status":"PASS_ORIGINALS_RELATION_REVIEW","run_id":53173316601,"job_id":164661012729,"artifact_id":18415658517,"source_pair":PAIR,"archive":{"bytes":108978932,"sha256":EXPECTED_ARCHIVE,"members":7606},"cold":{"checks":11,"nested_checks":5157,"source_files":2914,"original_budget_seconds":180,"cleanup_seconds":3,"actual_wall_elapsed_ns":cold["wall_elapsed_ns"],"original_owner_cleanup_confirmed":True},"reports":results,"read_member_pins":PINS,"review_seconds":time.monotonic()-start,"scope":{"new_product_executions":0,"machine_refinement_theorem_proved":False,"whole_language_soundness_proved":False,"inner_compiler_missing_stderr_synthesized":False,"core_admission_is_an_acceptance_predicate":True,"finite_independent_Core_fixture_checked":True,"whole_final_ELF_bytes_checked":True,"original_actual_three_calls_bound":True,"native_compiler_input_contains_exact_Core":True,"native_linker_input_contains_exact_object_and_entry":True,"whole_ELF_header_and_segments_independently_constructed":True}}
out=ROOT/"EXPLICIT_COMPLETE_ROOT_REVIEW_V2.json";raw=(json.dumps(review,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb") as f:f.write(raw)
print(json.dumps({"status":review["status"],"path":str(out),"bytes":len(raw),"sha256":sha(raw),"source_files":2914,"native_cases":results[-1]["native_cases"],"product_executions":0}))
