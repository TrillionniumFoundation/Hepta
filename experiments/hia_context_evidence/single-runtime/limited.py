"""Concurrent read-only callers through a single Rust MCP server and an orderly restart."""
from pathlib import Path
import argparse,base64,hashlib,json,os,subprocess,sys,time,traceback
HEAD='9628db1b819d5b7c1d2ea5fdb2836c347795802a'
RUNTIME='8e7c3fc43bfe36c10a6e00a2216d83a548a6f4f4'
PROFILE='module-built-classic-v9-capacity-v97-generational-object-development-v1'
def read(path):
    return json.loads(path.read_bytes())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def git(root,*args):
    return subprocess.check_output(['git','--no-replace-objects','-C',root,*args],text=True).strip()
def configuration(args,private,local,ssh,pins):
    # Same process-owner permissions and resource limits as the two pinned fixtures.
    # allow_execute belongs to the operator's Worker job. The selected producer is
    # object-only, and the client's HIA allowlist contains no native execution tool.
    inputs=local/"inputs"
    inputs.mkdir(mode=0o700)
    return {"state_dir":str(private/"controller-state"),"controller_workspace_roots":[str(local)],
        "hosts":{"loopback":{"execution_mode":"operator","ssh_target":ssh.target,"platform":"linux",
            "remote_state_dir":str(private/"owner-state"),"allow_execute":True,"allow_write":True,
            "allow_job_network":True,"allow_detached_fallback":False,
            "allowed_read_path_prefixes":[str(args.hepta),str(local),str(private),str(args.manifest.parent),
                str(Path(sys.executable).parent),"/usr/bin"],"allowed_write_path_prefixes":[str(private),str(local)],
            "ssh_config_file":str(ssh.ssh_config_file)}},
        "hia_worker":{"host":"loopback","python_executable":sys.executable,
            "working_directory":str(args.hepta),"state_root":str(private/"worker-state"),
            "artifact_roots":[str(inputs)],**pins,"timeout_seconds":120,"memory_max_bytes":1073741824,
            "selfhost_module_profile":PROFILE,"selfhost_compiler_manifest":str(args.manifest),
            "selfhost_compiler_sha256":args.expected_manifest_sha256}}



def burst(t,section,content,session,width,offset,record,validator):
    pending={}
    deadline=time.monotonic()+165
    digest=hashlib.sha256(content).hexdigest()
    assert section["sha256"]==digest
    start=time.monotonic_ns()
    for i in range(width):
        size=512+offset+i*101
        call={"catalog_sha256":session.catalog_sha256,"artifact":section,"max_bytes":size}
        validator[0].validate(call)
        t.counter+=1
        frame={"id":t.counter,"jsonrpc":"2.0","method":"tools/call",
               "params":{"name":"hia_read","arguments":call}}
        record(dict(event="before_send",request=frame))
        t._write_message(frame,deadline)
        pending[t.counter]=(frame,size)
    sent=time.monotonic_ns()
    counts={}
    held={}
    order=[]
    while pending:
        reply=t._read_message(deadline)
        if "id" not in reply and reply.get("method","").startswith("notifications/"):
            continue
        ident=reply.get("id")
        assert ident in pending and "error" not in reply
        request,size=pending.pop(ident)
        t.protocol_records.append(dict(request=request,response=reply))
        answer=t._domain_result(reply["result"])
        record(dict(event="received",id=ident,reply=answer))
        validator[1].validate(answer)
        status=answer["status"]
        counts[status]=counts.get(status,0)+1
        order.append(ident)
        if status!="completed":
            handle=t._pending_operation_identity(answer)
            if status=="accepted" and handle:
                held[ident]=(handle,request,size)
                continue
            raise ValueError("nonterminal observation: "+status+" "+str(answer.get("error",{}).get("code")))
        page(answer["result"],content,size,section)
    # Additional observations must keep the same operation handle, with no fresh key.
    extra=0
    for ident,(handle,req,size) in held.items():
        while time.monotonic()<deadline:
            response=t._domain_result(t.rpc("tools/call",req["params"],deadline=deadline))
            extra+=1
            record(dict(event="observe_original",id=ident,reply=response))
            validator[1].validate(response)
            if response["status"]=="completed":
                page(response["result"],content,size,section)
                break
            assert t._pending_operation_identity(response)==handle and response["status"]=="accepted"
            time.sleep(0.05)
        else:
            raise TimeoutError("original still pending")
    return dict(width=width,initial=counts,additional_observations=extra,
                send_ns=sent-start,total_ns=time.monotonic_ns()-start,
                order=[n-min(order) for n in order],all_slices_equal=True)

def page(p,data,size,section):
    assert p["artifact"]==section and p["encoding"] in ("base64","utf8")
    raw=(base64.b64decode(p["content"],validate=True) if p["encoding"]=="base64" else p["content"].encode())
    assert raw==data[:size] and (p["next_cursor"] is None)==(len(data)<=size)

def main(args):
    assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
    os.umask(0o077)
    r=args.private_local_root.resolve(strict=True)
    h=args.hepta=r/"Hepta"
    active=args.runtime_root.resolve(strict=True)
    t=active/"hepta-runtime"
    args.manifest=r/"M3/installation-files/module-generation-manifest.json"
    args.expected_manifest_sha256=digest(args.manifest)
    runtime=active/("target-release/release/hepta-runtime" if args.build=="release" else "target/debug/hepta-runtime")
    assert digest(runtime)==args.binary_sha256
    def ck():
        for repo,pin in [(h,HEAD),(t,RUNTIME)]:
            assert git(repo,"rev-parse","HEAD")==pin and not git(repo,"status","--porcelain")
        assert digest(runtime)==args.binary_sha256 and digest(args.manifest)==args.expected_manifest_sha256
    ck()
    orig=r/"transport-m3-0/report.json"
    assert digest(orig)==args.original_report_sha256
    prior=read(orig)
    assert prior["status"]=="PASS" and prior["scope"]["selected_profile"]==PROFILE
    assert prior["sources"]["hepta"]["commit"]==HEAD
    assert prior["sources"]["runtime"]["commit"]=='dab7c2f4d615133fbb17995a52e2c8f86f85060f'
    assert read(t/"config/hia-capacity-v97-m3-source-pair.json")["hepta_source_sha"]==HEAD
    assert read(active/"source-pair.log")["default_worker_observed"]
    assert prior["generation_selection"]["manifest_sha256"]==args.expected_manifest_sha256
    pins=prior["installation"]
    sys.path.insert(0,str(h))
    from experiments.hia_compiler_modules_v9_worker import run_mcp_qualification as ref
    from tools.hia_agent_native_qualification import Session,ToolClient
    from tools.hia_agent_native_transport import MCPStdio
    from jsonschema import Draft202012Validator
    assert ref.GENERATION_PROFILE==PROFILE
    helper,fixture=ref.load_fixture(t,RUNTIME)
    args.environment_profile=ref.PRIVATE_LOCAL_ENVIRONMENT
    args.allow_disposable_sshd=False
    assert ref.environment_workspace(args,os.environ,helper)==r
    private=r/("single-"+str(args.trial))
    private.mkdir(mode=0o700)
    local=private/"observation"
    local.mkdir(mode=0o700)
    manifest=None
    env=helper.clean_environment()
    env["PYTHONDONTWRITEBYTECODE"]="1"
    ssh=helper.private_local_ssh_fixture(t,RUNTIME,private,local,env)
    report=dict(status="HOLD",head=HEAD,runtime=RUNTIME,binary_sha256=args.binary_sha256,
           installation_sha256=args.expected_manifest_sha256,original_report_sha256=args.original_report_sha256,
           fixture_sha256=fixture,executed_target=False,phases=[],errors=[])
    try:
        ssh.start()
        conf=configuration(args,private,local,ssh,ref.operator_worker_pins(pins,None))
        path=private/"runtime-config.json"
        helper.write_json(path,conf)
        cat=h/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog=ref.checked_wire_catalog(cat.read_bytes(),(t/"src/mcp/hia_tool_catalog.json").read_bytes(),pins["catalog_sha256"])
        read_tool=next(q for q in catalog["tools"] if q["name"]=="hia_read")
        validator=tuple(Draft202012Validator(read_tool[k]) for k in ("inputSchema","outputSchema"))
        previous=set()
        with (local/"journal.jsonl").open("xb") as journal:
            def event(item):helper.record(journal,item)
            for k,widths in enumerate([[1,4,8],[4,8,16]]):
                ck();ssh.check_selection()
                state=dict(round=k,bursts=[])
                report["phases"].append(state)
                with MCPStdio([str(runtime),"mcp","--path",str(local),"--runtime-config",str(path)],
                              cwd=t,env=ssh.env,timeout=180) as tr:
                    ref.check_published_hia_schemas(catalog,tr.list_tools())
                    ids=set(helper.job_ids(tr,journal))
                    assert ids==previous
                    state["previous_jobs"]=len(ids)
                    try:
                        c=ToolClient(tr.call,catalog_path=cat,journal=event)
                        session=Session(c)
                        assert session.manifest["installation"]==pins
                        refid=session.discovery["manifest"]
                        content=session.read(refid)
                        if manifest is None:
                            manifest=content
                        assert manifest==content
                        state["manifest_bytes"]=len(content)
                        state["manifest_sha256"]=refid["sha256"]
                        assert len(content)>4096
                        state["setup_calls"]=len(c.records)
                        for j,width in enumerate(widths):
                            item=burst(tr,refid,content,session,width,127*k+11*j,event,validator)
                            state["bursts"].append(item)
                            print(k,width,item["initial"],item["additional_observations"],flush=True)
                        assert session.read(refid)==manifest
                    finally:
                        current=set(helper.job_ids(tr,journal))
                        assert previous<=current
                        for ident in sorted(current):
                            q=dict(host="loopback",job_id=ident)
                            value=helper.generic_call(tr,"process_status",q,journal)
                            if not value.get("terminal_publication_confirmed"):
                                value=helper.generic_call(tr,"process_wait",dict(q,timeout_seconds=30000),journal)
                            assert value["job_id"]==ident and value["terminal_publication_confirmed"] and value["state"]=="succeeded" and value["exit_code"]==0
                        state["total_terminal_jobs"]=len(current)
                        previous=current
                        helper.write_json(local/("protocol-"+str(k)+".json"),tr.protocol_records,compact=True)
                state["exit"]=tr.process.poll()
                assert state["exit"]==0
        ck();ssh.check_selection()
    except BaseException as e:
        report["errors"].append(type(e).__name__)
        with (local/"failure.log").open("x") as f:
            traceback.print_exception(e,file=f)
    finally:
        errors=ssh.close()
        report["cleanup_ok"]=not errors
        if not report["errors"] and not errors:
            report["status"]="PASS"
        helper.write_json(private/"summary.json",report)
    print(report["status"],report["errors"],digest(private/"summary.json"),flush=True)
    return int(report["status"]!="PASS")

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--allow-private-local-sshd",action="store_true",required=True)
    parser.add_argument("--runtime-root",type=Path,required=True)
    parser.add_argument("--private-local-root",type=Path,required=True)
    parser.add_argument("--trial",type=int,required=True)
    parser.add_argument("--build",choices=["dev","release"],required=True)
    parser.add_argument("--binary-sha256",required=True)
    parser.add_argument("--original-report-sha256",required=True)
    sys.exit(main(parser.parse_args()))
