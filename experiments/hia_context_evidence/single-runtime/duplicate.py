"""One read-only page, 16 concurrent callers, an admission probe, MCP process loss and a terminal probe."""
from pathlib import Path
import argparse,base64,hashlib,json,os,subprocess,sys,time,traceback
HEAD='9628db1b819d5b7c1d2ea5fdb2836c347795802a'
RUNTIME='4334fd2a23041b5e565cfdca1a8bd82b140b857b'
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
    assert width==16 and offset==61 and section["sha256"]==hashlib.sha256(content).hexdigest()
    size=512+offset
    params={"name":"hia_read","arguments":dict(catalog_sha256=session.catalog_sha256,
            artifact=section,max_bytes=size)}
    validator[0].validate(params["arguments"])
    pending={}
    deadline=time.monotonic()+165
    def send(stage):
        t.counter+=1
        frame={"id":t.counter,"jsonrpc":"2.0","method":"tools/call","params":params}
        record(dict(event="before_send" if stage=="burst" else "after_accept_send",request=frame))
        t._write_message(frame,deadline)
        pending[t.counter]=(stage,frame)
    start=time.monotonic_ns()
    for _ in range(width):
        send("burst")
    sent=time.monotonic_ns()
    record(dict(event="burst_written",width=width))
    counts={}
    initial=[]
    order=[]
    probe=None
    handle=None
    anchor=None
    while pending:
        reply=t._read_message(deadline)
        if "id" not in reply and reply.get("method","").startswith("notifications/"):
            continue
        ident=reply.get("id")
        assert type(ident) is int and ident in pending
        stage,request=pending.pop(ident)
        t.protocol_records.append(dict(request=request,response=reply))
        assert "error" not in reply
        answer=t._domain_result(reply["result"])
        record(dict(event="received",id=ident,stage=stage,reply=answer))
        validator[1].validate(answer)
        status=answer["status"]
        if stage=="burst":
            counts[status]=counts.get(status,0)+1
            order.append(ident)
        else:
            assert stage=="after_accept" and probe is None
            probe=status
        if status=="accepted":
            observed=t._pending_operation_identity(answer)
            assert observed and observed[1]=="loopback" and Path(observed[2]).name==observed[2]
            if handle is None:
                assert stage=="burst"
                handle=observed
                anchor=ident
                send("after_accept")
                record(dict(event="after_accept_written",id=t.counter))
            assert handle==observed
        elif status=="completed":
            page(answer["result"],content,size,section)
            initial.append(answer)
        else:
            raise ValueError("unexpected read status")
    # An all-completed sample cannot establish the accepted-phase observation.
    assert len(order)==width and handle is not None and probe in ("accepted","completed")
    return (handle,anchor,params,size,initial),dict(width=width,initial=counts,
            send_ns=sent-start,order=[n-min(order) for n in order],after_accept=probe,
            initial_terminal_reports=len(initial),original_owners=1)


def observe(t,held,content,section,record,validator,private):
    handle,anchor,params,size,initial=held
    deadline=time.monotonic()+165
    start=time.monotonic_ns()
    def observe_once(stage):
        answer=t._domain_result(t.rpc("tools/call",params,deadline=deadline))
        record(dict(event="resume_original",id=anchor,stage=stage,reply=answer))
        validator[1].validate(answer)
        return answer
    extra=0
    while time.monotonic()<deadline:
        response=observe_once("resume")
        extra+=1
        if response["status"]=="completed":
            break
        assert response["status"]=="accepted" and t._pending_operation_identity(response)==handle
        time.sleep(0.05)
    else:
        raise TimeoutError("original still pending")
    completed_ns=time.monotonic_ns()-start
    page(response["result"],content,size,section)
    confirmed=observe_once("after_completed")
    assert confirmed==response and all(r==response for r in initial)
    job=private/"owner-state/jobs"/handle[2]
    report=read(job/"stdout.log")
    assert read(job/"exit.json")["exit_code"]==0
    assert report["schema"]=="hia-agent-worker-report-v1" and report["complete"] is True
    assert report["request_sha256"]==handle[-1] and report["tool"]=="hia_read"
    assert report["response"]==response and handle[0]==response["contract_version"]
    return dict(additional_observations=extra+1,total_ns=time.monotonic_ns()-start,
                observed_completion_ns=completed_ns,all_slices_equal=True,recovered=1,
                exact_owner_reports=1,after_completed=confirmed["status"])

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
        with (local/"journal.jsonl").open("xb") as journal:
            def event(item):helper.record(journal,item)
            def fresh():
                return MCPStdio([str(runtime),"mcp","--path",str(local),"--runtime-config",str(path)],
                                cwd=t,env=ssh.env,timeout=180)
            state=dict(round=0,bursts=[])
            report["phases"].append(state)
            with fresh() as tr:
                ref.check_published_hia_schemas(catalog,tr.list_tools())
                c=ToolClient(tr.call,catalog_path=cat,journal=event)
                session=Session(c)
                assert session.manifest["installation"]==pins
                refid=session.discovery["manifest"]
                content=session.read(refid)
                assert len(content)>4096
                state["manifest_bytes"]=len(content)
                state["manifest_sha256"]=refid["sha256"]
                ids=set(helper.job_ids(tr,journal))
                state["previous_jobs"]=len(ids)
                held,item=burst(tr,refid,content,session,16,61,event,validator)
                # Only this test's MCP child. Never touch the sshd, job owners or installed services.
                assert tr.process.poll() is None
                tr.process.kill()
                assert tr.process.wait(timeout=8)==-9
            state["exit"]=tr.process.poll()
            assert state["exit"]==-9
            state["bursts"].append(item)
            keep={held[0][2]}
            assert len(keep)==1 and not keep.intersection(ids)
            helper.write_json(local/"protocol-0.json",tr.protocol_records,compact=True)
            ck();ssh.check_selection()
            state=dict(round=1,bursts=[])
            report["phases"].append(state)
            with fresh() as tr:
                ref.check_published_hia_schemas(catalog,tr.list_tools())
                before=set(helper.job_ids(tr,journal))
                assert before==ids|keep
                state["previous_jobs"]=len(before)
                item=observe(tr,held,content,refid,event,validator,private)
                state["bursts"].append(item)
                after=set(helper.job_ids(tr,journal))
                assert before==after
                for ident in sorted(after):
                    q=dict(host="loopback",job_id=ident)
                    value=helper.generic_call(tr,"process_status",q,journal)
                    assert value["job_id"]==ident and value["terminal_publication_confirmed"] and value["state"]=="succeeded" and value["exit_code"]==0
                state["total_terminal_jobs"]=len(after)
                state["new_owners"]=len(after-before)
                helper.write_json(local/"protocol-1.json",tr.protocol_records,compact=True)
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
