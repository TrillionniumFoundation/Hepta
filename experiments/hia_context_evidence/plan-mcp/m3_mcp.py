#!/usr/bin/env python3
"""Independent, additional MCP experiment. Fixed M3 Direct, no invocation or adoption."""
import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
import traceback

HEPTA="0ef53ce37e3faf910b85c13d7d74c731cc16f481"
RUNTIME="69204b81f1cbf0a3cb40ec60a556a1cf44401a2c"
POLICY="cf80fde53a8b7fcee670951ba98957b81315da8684bafa720c7eebd545c1b0f9"
OBSERVER="a566e9518355203162cbd388ecf438ae16b4d3269081b76c414adc7b10965d53"
OBSERVER_PATH="experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py"
PAIR_PATH="config/hia-capacity-v97-m3-source-pair.json"
PROFILE="module-built-classic-v9-capacity-v97-generational-object-development-v1"
ENVIRONMENT="private-local-ssh-v1"
HERE=Path(__file__).resolve()


class Held(Exception):
    pass


def require(ok,reason):
    if not ok:
        raise Held(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def read_pin(path,pin):
    require(path.is_absolute() and path.resolve(strict=True)==path and path.is_file(),"ordinary-file")
    raw=path.read_bytes()
    require(sha(raw)==pin,"pin-mismatch")
    return raw


def load_pinned(path,pin,name):
    raw=read_pin(path,pin)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def exact_git(root,revision):
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],
              text=True,timeout=30,stderr=subprocess.PIPE).strip()
    require(root==root.resolve(strict=True) and git("rev-parse","HEAD")==revision,
            "source-revision")
    require(not git("status","--porcelain=v1") and not git("ls-files","-v").startswith("S ")
            and not re.search(r"^[a-zS] ",git("ls-files","-v"),re.M),"dirty-or-partial-source")


def baseline(path,pin,manifest_pin):
    doc=json.loads(read_pin(path,pin))
    require(doc["schema"]=="hia.agent.m3.object-observation.v1" and doc["admin"]["route"]=="m3"
        and doc["admin"]["worker_profile"]==PROFILE and doc["admin"]["source"]["head"]==HEPTA
        and doc["admin"]["manifest_sha256"]==manifest_pin and doc["mcp"] is False
        and doc["generated_object_invocations"]==0 and doc["adopted"] is False
        and doc["native_refinement_proved"] is False and doc["performance_measured"] is False
        and doc["controls"]["verify_machine_plan"]==doc["controls"]["emit_machine_plan"]==
              doc["controls"]["shared"]=="E_HIA_SELFHOST_PROFILE"
        and doc["controls"]["public_selector"]=="E_HIA_SCHEMA"
        and doc["controls"]["unissued_backend"]=="E_HIA_PROFILE"
        and doc["behavior"]["checked"]==doc["behavior"]["required"]==256,"wrong-direct-reference")
    for name in ("original","revised"):
        item=doc["builds"][name]
        require(type(item["object_bytes"]) is int and 0<item["object_bytes"]<=1<<20
            and re.fullmatch("[0-9a-f]{64}",item["object_sha256"]) and item["encoding_check"]=="proved"
            and item["actual_object_rederived"] is True and item["generated_object_invocations"]==0,
            "wrong-object-reference")
    return doc


def installation(args,ref,helper,private,local,previous):
    import jsonschema
    from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
    from hepta import hia_module_compiler_v9_generation_producer as gen
    from tools.hia_selfhost_process_owner import run_owned
    ref.require_frozen_capacity_v97_core_reference()
    policy.require_frozen_capacity_v97_artifacts()
    selection=gen.ModuleV9GenerationSelection(args.manifest,args.expected_manifest_sha256)
    generation=selection.identity()
    cmd=[sys.executable,"-B","-E","-s","-m","hepta.hia_agent_worker",
        "--selfhost-module-profile",PROFILE,"--selfhost-compiler-manifest",str(args.manifest),
        "--selfhost-compiler-sha256",args.expected_manifest_sha256,"--installation-manifest"]
    env={"PATH":os.defpath,"TMPDIR":str(private),"PYTHONDONTWRITEBYTECODE":"1"}
    stdout,stderr=local/"installation.stdout.json",local/"installation.stderr.raw"
    run=run_owned(cmd,cwd=args.hepta,env=env,stdout_path=stdout,stderr_path=stderr,
        receipt_path=local/"installation-owner.json",qualification_seconds=45)
    cleanup=run["cleanup"]
    require(type(run["returncode"]) is int and run["returncode"]==0 and run["timed_out"] is False
            and run["exit_observed_before_deadline"] is True and cleanup["complete"] is True
            and cleanup["observed_echild"] is True and cleanup["leader_reaped"] is True
            and not cleanup["remaining_direct_children"] and not cleanup["errors"]
            and stderr.read_bytes()==b"","installation-owner")
    pins=json.loads(stdout.read_bytes())
    require(pins==previous["admin"]["installation"],"worker-identity-drift")
    ref.operator_worker_pins(pins,None)
    ref.checked_wire_catalog((args.hepta/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes(),
        (args.runtime_source/"src/mcp/hia_tool_catalog.json").read_bytes(),pins["catalog_sha256"])
    cases={}
    ref.generation_selection_refusals(selection,args.manifest,args.expected_manifest_sha256,
        hepta=args.hepta,output=local,environment=env,run_owned=run_owned,records=cases)
    helper.write_json(local/"selection-guards.json",cases)
    require(len(cases)==9 and selection.identity()==generation,"m3-selection-controls")
    return policy,selection,generation,pins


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


def compare(previous,report,guards,objects):
    for field in ("programs","behavior","metric","refused_by_client","stale_patch"):
        require(previous[field]==report[field],"worker-mcp-task-drift-"+field)
    for field in ("plan_sha256","verify_machine_plan","emit_machine_plan","shared","unissued_backend"):
        require(previous["controls"][field]==guards[field],"worker-mcp-guard-drift-"+field)
    require(previous["builds"]==objects,"worker-mcp-object-drift")
    require(all(previous[ctx]["id"]!=report[ctx]["id"] for ctx in ("baseline_context","frozen_context")),
            "prior-context-reused")


def task(s,m,ref,policy,selection,generation,pins,previous):
    require(s.manifest["installation"]==pins,"installed-worker")
    p=ref.selected_profile(s,policy,selection.sha256,generation=generation)
    caps=s.manifest["selected_capabilities"]
    require(caps["execution"]["selected_profile_permits_target_execution"] is False
        and caps["backend"]["machine_plan_schemas"]==[] and p["backend"]["machine_plans"] is False
        and p["backend"]["codegen_kinds"]==["canonical"] and p["producer"]==caps["compiler"]["producer"]
        and p["producer"]["module_installation"]["linked_image_sha256"]==m.IMAGE,"m3-authority")
    sample=s.read_json(s.manifest["resources"]["examples"])
    templates=s.read_json(s.manifest["resources"]["verification_examples"])
    require(templates["example_references_issued"] is False and templates["execution_authority_granted"] is False
        and templates["examples"]["emitted_native"]["arguments"]["claims"]==["encoding_check"],
        "unissued-templates")
    unissued=m.refuse(s,"hia_describe",{"section":"backend",
        "backend_profile":"hia.unissued-module-backend.v1"},"E_HIA_PROFILE")
    report,pairs=m.core_work(s,sample,templates)
    require(report["programs"]==previous["programs"],"wrong-workload")
    guards=dict(unissued_backend=unissued,**m.plan_guard(s,*pairs[1]))
    objects={name:m.deliver(s,report["programs"][name],candidate,proof,p["producer"])
            for name,(candidate,proof) in zip(("original","revised"),pairs,strict=True)}
    compare(previous,report,guards,objects)
    return dict(controls=guards,builds=objects,**report)


def public_refusal(s,transport,helper,journal,check_sources):
    successful=[c for c in s.client.records if c["tool"]=="hia_emit" and c["response"]["status"]=="completed"]
    require(len(successful)==2,"completed-emissions")
    args=deepcopy(successful[-1]["arguments"])
    args["request_key"]=s.key("admin-field-refusal")
    args["selfhost_module_profile"]=PROFILE
    params={"name":"hia_emit","arguments":args}
    before=helper.job_ids(transport,journal)
    check_sources()
    start=len(transport.protocol_records)
    try:
        result=transport.rpc("tools/call",params)
    except Exception:
        protocol=transport.protocol_records[start:]
        require(protocol and protocol[-1]["request"]["params"]==params
                and protocol[-1]["request"]["id"]==protocol[-1]["response"].get("id")
                and type(protocol[-1]["response"].get("error")) is dict,"no-definitive-rpc-error")
        kind="jsonrpc_error"
    else:
        require(result.get("isError") is True,"admin-field-admitted")
        kind="mcp_tool_error"
    check_sources()
    after=helper.job_ids(transport,journal)
    require(before==after,"admin-field-created-a-job")
    return dict(explicit_error=kind,worker_jobs_created=0)


def terminal(status,ident):
    require(status.get("job_id")==ident and status.get("state")=="succeeded"
        and type(status.get("exit_code")) is int and status["exit_code"]==0
        and status.get("terminal_publication_confirmed") is True,"unconfirmed-owned-job")


def retain(client,transport,helper,config,pins,local,journal):
    # Include the two refused plan attempts, both original emits and both
    # encoding checks. Observe every other typed call as well, after the work.
    jobs=set()
    bound=[]
    for i,call in enumerate(client.records,1):
        item=helper.retain_selected_worker_report(transport,config,call,pins,local,journal,
                        directory_name="owner-%03d"%i)
        job=item["owner"]["id"]
        terminal(item["status"],job)
        jobs.add(job)
        bound.append(dict(sequence=i,tool=call["tool"],status=call["response"]["status"],
            request_sha256=item["worker"]["request_sha256"],report_sha256=sha(helper.encoded(item["worker"])),
            error_code=call["response"].get("error",{}).get("code")))
    require(set(helper.job_ids(transport,journal))==jobs,"owner-inventory")
    return jobs,bound


def parse():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("runtime","runtime-source","hepta","manifest","output","private-local-root","policy","worker-summary"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("runtime","manifest","worker-summary"):
        parser.add_argument("--expected-"+name+"-sha256",required=True)
    parser.add_argument("--environment-profile",required=True,choices=[ENVIRONMENT])
    parser.add_argument("--allow-private-local-sshd",action="store_true",required=True)
    parser.set_defaults(allow_disposable_sshd=False,existing_dev_root=None,existing_dev_ssh_target=None)
    return parser.parse_args()


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.platform=="linux" and os.uname().machine=="x86_64","python-I-B-linux-x86-64")
    os.umask(0o077)
    require(not any(k.startswith(("HEPTA_HIA_","HIA_TRANSPORT_")) for k in os.environ),
            "inherited-selector")
    hepta,runtime=args.hepta,args.runtime_source
    exact_git(hepta,HEPTA)
    exact_git(runtime,RUNTIME)
    require(args.runtime.resolve(strict=True)==args.runtime and args.runtime.is_file()
            and os.access(args.runtime,os.X_OK),"runtime-path")
    require(args.manifest.resolve(strict=True)==args.manifest and args.manifest.is_file()
            and args.manifest.stat().st_size<=65536,"manifest-path")
    read_pin(args.manifest,args.expected_manifest_sha256)
    m=load_pinned(args.policy,POLICY,"pinned_m3_agent_policy")
    previous=baseline(args.worker_summary,args.expected_worker_summary_sha256,args.expected_manifest_sha256)
    ref=load_pinned(hepta/OBSERVER_PATH,OBSERVER,"selected_m3_observer")
    require(ref.GENERATION_PROFILE==PROFILE and ref.PRIVATE_LOCAL_ENVIRONMENT==ENVIRONMENT,
            "observer-profile")
    helper,fixture=ref.load_fixture(runtime,RUNTIME)
    workspace=ref.environment_workspace(args,os.environ,helper)
    output=args.output
    private=output.with_name(output.name+".private")
    require(output==output.resolve() and workspace in output.parents and not output.exists()
        and not private.exists() and not private.is_symlink() and all(path not in output.parents
           for path in (hepta,runtime,args.manifest.parent,args.worker_summary.parent)),"fresh-private-output")
    require(helper.digest(args.runtime)==args.expected_runtime_sha256,"runtime-pin")
    pair=json.loads((runtime/PAIR_PATH).read_bytes())
    require(pair["hepta_source_sha"]==HEPTA and pair["catalog_sha256"]==m.CATALOG
        and pair["production_activated"] is False,"source-pair")
    output.mkdir(mode=0o700)
    private.mkdir(mode=0o700)
    local=private/"observation"
    local.mkdir(mode=0o700)
    started=time.monotonic_ns()
    report=dict(schema="hia.agent.m3.runtime-mcp.v1",status="HOLD",environment=ENVIRONMENT,
        selected_profile=PROFILE,hepta=HEPTA,runtime=RUNTIME,
        runtime_binary_sha256=args.expected_runtime_sha256,
        direct_summary_sha256=args.expected_worker_summary_sha256,
        manifest_sha256=args.expected_manifest_sha256,fixture_sha256=fixture,
        observer_sha256=OBSERVER,policy_sha256=POLICY,client_sha256=helper.digest(HERE),
        scope=dict(additional_experiment=True,object_only=True,original_qualification_replaced=False,
            independent_refinement_proved=False,production_activated=False,target_execution_enabled=False,
            generated_object_invocations=0,performance_measured=False,adopted=False))
    journal=(local/"calls.jsonl").open("xb")
    transport=ssh=client=None
    ready=False
    failures=[]
    bound_jobs=set()
    def error(stage,exc):
        failures.append(dict(stage=stage,type=type(exc).__name__))
        with (local/"failure.log").open("a") as f:
            f.write(stage+"\n")
            traceback.print_exception(exc,file=f)
    def source_identities():
        return [helper.source_identity(hepta,HEPTA),helper.source_identity(runtime,RUNTIME)]
    def inventories():
        return [helper.source_import_inventory(hepta),helper.source_import_inventory(runtime)]
    def check_sources():
        require(inventories()==report["imports"] and ref.experiment_import_inventory(hepta)==report["experiments"],
                "source-imports-changed")
        ssh.check_selection()
    def checked_call(tool,arguments):
        require(tool in m.ALLOWED,"disallowed-capability")
        check_sources()
        print(len(client.records)+1,tool,flush=True,file=sys.stderr)
        response=transport.call(tool,arguments)
        check_sources()
        print(response.get("status"),response.get("error",{}).get("code",""),flush=True,file=sys.stderr)
        return response
    try:
        report["sources"]=source_identities()
        report["imports"]=helper.prepare_source_imports([hepta,runtime],private/"qualification-import-cache")
        report["experiments"]=ref.experiment_import_inventory(hepta)
        sys.path.insert(0,str(hepta))
        policy,selection,generation,pins=installation(args,ref,helper,private,local,previous)
        report.update(installation=pins,operator_negative_controls=9)
        from tools.hia_agent_native_qualification import Session,ToolClient
        from tools.hia_agent_native_transport import MCPStdio
        catalog_path=hepta/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog=ref.checked_wire_catalog(catalog_path.read_bytes(),
            (runtime/"src/mcp/hia_tool_catalog.json").read_bytes(),pins["catalog_sha256"])
        env=helper.clean_environment()
        env["PYTHONDONTWRITEBYTECODE"]="1"
        ssh=helper.private_local_ssh_fixture(runtime,RUNTIME,private,local,env)
        ssh.start()
        report["private_fixture_sha256"]=ssh.source_sha256
        config=configuration(args,private,local,ssh,ref.operator_worker_pins(pins,None))
        config_file=private/"runtime-config.json"
        helper.write_json(config_file,config)
        check_sources()
        require(helper.digest(args.runtime)==args.expected_runtime_sha256,"changed-runtime-binary")
        transport=MCPStdio([str(args.runtime),"mcp","--path",str(local),"--runtime-config",str(config_file)],
                           cwd=runtime,env=ssh.env,timeout=180)
        actual=transport.list_tools()
        ref.check_published_hia_schemas(catalog,actual)
        report["verified_tool_schemas"]=len(catalog["tools"])
        require(not helper.job_ids(transport,journal),"nonempty-initial-controller")
        client=ToolClient(checked_call,catalog_path=catalog_path,journal=lambda event:helper.record(journal,event))
        session=Session(client,prefix="m3-mcp/"+secrets.token_hex(16))
        report["task"]=task(session,m,ref,policy,selection,generation,pins,previous)
        report["admin_field"]=public_refusal(session,transport,helper,journal,check_sources)
        bound_jobs,report["bindings"]=retain(client,transport,helper,config,pins,local,journal)
        report["typed_calls"]=len(client.records)
        report["owned_jobs"]=len(bound_jobs)
        check_sources()
        selection.check()
        require(selection.identity()==generation and source_identities()==report["sources"]
               and helper.digest(args.runtime)==args.expected_runtime_sha256,"postflight-identity")
        exact_git(hepta,HEPTA)
        exact_git(runtime,RUNTIME)
        require(helper.digest(HERE)==report["client_sha256"] and helper.digest(args.policy)==POLICY
            and helper.digest(args.worker_summary)==args.expected_worker_summary_sha256,"client-drift")
        ready=True
    except BaseException as exc:
        error("qualification",exc)
    finally:
        if transport is not None:
            try:
                ids=helper.job_ids(transport,journal)
                statuses=[]
                for ident in ids:
                    request=dict(host="loopback",job_id=ident)
                    status=helper.generic_call(transport,"process_status",request,journal)
                    require(status.get("job_id")==ident,"foreign-job")
                    if status.get("terminal_publication_confirmed") is not True:
                        ready=False
                        helper.generic_call(transport,"process_cancel",request,journal)
                        status=helper.generic_call(transport,"process_wait",dict(request,timeout_seconds=30),journal)
                    statuses.append(status)
                    require(status.get("job_id")==ident and status.get("terminal_publication_confirmed") is True,
                            "unconfirmed-cleanup")
                helper.write_json(local/"terminal-statuses.json",statuses)
                if ready:
                    require(set(ids)==bound_jobs and len(ids)==len(bound_jobs),"job-drift")
                    for status,ident in zip(statuses,ids,strict=True):
                        terminal(status,ident)
                    report["confirmed_terminal_jobs"]=len(statuses)
            except BaseException as exc:
                error("owner-reconciliation",exc)
            try:
                helper.write_json(local/"protocol.json",transport.protocol_records,compact=True)
                (local/"controller.stderr").write_text(transport.stderr())
            except BaseException as exc:
                error("local-archive",exc)
            try:
                transport.close()
                require(transport.process.poll()==0,"controller-exit")
                report["controller_exit_code"]=0
            except BaseException as exc:
                error("mcp-close",exc)
        if ssh is not None:
            try:
                require(not ssh.close(),"fixture-cleanup")
                cleanup=json.loads((local/"private-local-ssh-cleanup.json").read_bytes())
                require(not cleanup["errors"] and set(cleanup["removed_private_credentials"])==
                        {"host_key","client_key","authorized_keys"} and
                        cleanup["existing_ssh_configuration_restored_or_modified"] is False,"credential-cleanup")
                report["private_credentials_disposed"]=True
            except BaseException as exc:
                error("ssh-close",exc)
        journal.close()
    report["elapsed_ns"]=str(time.monotonic_ns()-started)
    report["failures"]=failures
    if ready and not failures:
        report["status"]="PASS"
    raw=helper.encoded(report)
    require(not any(str(path).encode() in raw for path in (hepta,runtime,args.manifest,private,workspace)),
            "report-path")
    helper.write_json(output/"summary.json",report)
    print(json.dumps(dict(status=report["status"],calls=report.get("typed_calls"),
          confirmed=report.get("confirmed_terminal_jobs"),failures=failures)))
    return 0 if report["status"]=="PASS" else 1


if __name__=="__main__":
    try:
        rc=run(parse())
    except Exception as exc:
        print(json.dumps(dict(status="HOLD",failure=str(exc) if isinstance(exc,Held) else type(exc).__name__)),
              file=sys.stderr)
        rc=1
    raise SystemExit(rc)
