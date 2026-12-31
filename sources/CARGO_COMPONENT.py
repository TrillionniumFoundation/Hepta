#!/usr/bin/env python3
"""Observe one fixed Runtime886 build with the new private Rust/Cargo paths.

This independent component starts no Core, native Worker, SSH fixture, MCP
request or service recovery. It does not qualify a future Runtime publication.
Its actual build keeps the reviewed fetch, offline all-features command,
complete dependency/prefix closure and original-binary/ordinary-copy relation.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import stat
import sys
import time
import traceback

BUNDLE = Path(__file__).resolve().parent
SCHEMA = "hepta.audit.fixed-runtime-private-cargo.v1"
OWNER_SCHEMA = "hepta.audit.private-cargo-build-owner.v1"
SECONDS, CLEANUP, WHOLE = 2700, 3, 2760
HELPERS_SHA = "a789e2f98420d1a8a6534498c7c12a1d5e58c530732058ccee59ef28c13410b3"
GIT_TRANSPORT_SHA = "b9d59b38d8232bdb114ecebfa0332a3822575249cf829c43658becf2d0e02e16"
OWNER_SHA = "96f895e8c418869750c81a6dc6dc441360f4900494a89274b9b9d558cbce6a24"
RUNTIME = {"head":"886526016ce68076ec09d2175a6a995387b8bfef",
           "tree":"fa67feb69d0542beee5e6453d88a5aa79ed854c4",
           "parent":"624c50a1c71eab71d8ed434dbfd32f50579d9092"}
LOCK = {"bytes":90199,"sha256":"d3cda2ac15280c6c5dc864dee1a2eb8481ccbca790d71c54d7ed698c12e79050"}
DEPENDENCIES = {"jsonschema":"4.26.0","z3-solver":"4.15.4.0",
                "setuptools":"78.1.1","wheel":"0.46.3"}
SCOPE = {"selected_core":None,"future_runtime":None,"final_runtime_tuple":None,
         "normal_source19_replayed":False,"default_release_build_qualified":False,
         "installed_native_worker_qualified":False,"ssh_qualified":False,
         "mcp_qualified":False,"ordinary_service_recovery_qualified":False}
FIELDS = ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid",
          "st_size","st_mtime_ns","st_ctime_ns")

def require(value, message):
    if not value:
        raise ValueError(message)

def initial(path, digest):
    before = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1 and before.st_uid in (0, os.geteuid())
            and not stat.S_IMODE(before.st_mode) & 0o7022,
            "ordinary component implementation required")
    raw = path.read_bytes()
    after = path.lstat()
    require(tuple(getattr(before,k) for k in FIELDS) == tuple(getattr(after,k) for k in FIELDS)
            and len(raw) == before.st_size and hashlib.sha256(raw).hexdigest() == digest,
            "complete component implementation changed")
    return raw

def module(path, raw, name):
    require(name not in sys.modules, "unique component module name required")
    value = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path))
    sys.modules[name] = value
    try:
        exec(compile(raw,str(path),"exec",dont_inherit=True),value.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return value

w = module(BUNDLE/"CARGO_BUILD_HELPERS.py",
           initial(BUNDLE/"CARGO_BUILD_HELPERS.py",HELPERS_SHA),"_private_cargo_helpers")
d = w.d
g = module(BUNDLE/"TRANSPORT_GIT.py",
           initial(BUNDLE/"TRANSPORT_GIT.py",GIT_TRANSPORT_SHA),"_private_cargo_git_transport")

def exact_component_relations(held):
    result = {}
    for label, record_name, original_name, derived_name, count in (
        ("helper","CARGO_HELPERS_EXACT.json","SSH_WRAPPER.py","CARGO_BUILD_HELPERS.py",2),
        ("owner","CARGO_OWNER_EXACT.json","ORIGINAL_OWNER.py","CARGO_OWNER.py",3),
    ):
        evidence = d.document(held.read(BUNDLE.parent/record_name))
        before = held.read(BUNDLE/original_name)
        after = held.read(BUNDLE/derived_name)
        require(len(evidence["edits"]) == count
                and len(before) == evidence["basis"]["bytes"]
                and d.digest(before) == evidence["basis"]["sha256"]
                and len(after) == evidence["candidate"]["bytes"]
                and d.digest(after) == evidence["candidate"]["sha256"],
                "complete original/derived implementation pins differ")
        forward = before.decode("utf-8")
        for edit in evidence["edits"]:
            require(forward.count(edit["before"]) == 1,"unique original exact span required")
            forward = forward.replace(edit["before"],edit["after"])
        reverse = after.decode("utf-8")
        for edit in reversed(evidence["edits"]):
            require(reverse.count(edit["after"]) == 1,"unique derived exact span required")
            reverse = reverse.replace(edit["after"],edit["before"])
        require(forward.encode() == after and reverse.encode() == before,
                "whole implementation forward/inverse differs")
        result[label] = {"original":d.pin(before,BUNDLE/original_name),
                         "derived":d.pin(after,BUNDLE/derived_name),"exact_spans":count,
                         "forward_equal":True,"inverse_equal":True}
    return result

def build_tools(held):
    tools, aliases = {}, {}
    for name in ("git","cc","gcc","c++","g++","as","ld","ar","ranlib","nm","objcopy","objdump","readelf","pkg-config"):
        path = Path("/usr/bin")/name
        target = path.resolve(strict=True)
        raw = held.read(target,512<<20)
        require(target.stat().st_mode & 0o111, "actual build tool is not executable")
        tools[name] = d.pin(raw,target)
        aliases[str(path)] = {"native9":d.native9(path.lstat()),"target":str(target),
                             "link":os.readlink(path) if path.is_symlink() else None}
    return tools, aliases

def sources_close(data, held):
    d.check_snapshot(Path(data["runtime_root"]),held,
                     d.document(held.pinned(data["runtime_identity"]["snapshot"])))
    d.check_snapshot(Path(data["transport_root"]),held,
                     d.document(held.pinned(data["transport_identity"]["snapshot"])))

def command(input_path, output, request):
    return [str(Path(sys.executable).resolve(strict=True)),"-I","-B",
            str(BUNDLE/"CARGO_COMPONENT.py"),"--child","--input",str(input_path),
            "--output",str(output),"--owner-request",str(request)]

def terminal(output, report, held, deadline, success):
    report["finished_ns"] = time.monotonic_ns()
    if deadline is None or report["finished_ns"] >= deadline:
        report["closure"].append({"deadline":"absent or exceeded"})
    if report["closure"]:
        report["status"] = "FAIL"
    d.new_file(output/"CAPTURED_INPUTS.json",d.wire(held.records))
    if deadline is None or time.monotonic_ns() >= deadline:
        report["status"] = "FAIL"
        report["closure"].append({"publication":"deadline exceeded"})
    ref = d.new_file(output/"REPORT.json",d.wire(report))
    print(d.wire({"schema":SCHEMA,"status":report["status"],"report":ref}).decode(),end="",flush=True)
    return 0 if report["status"] == success and time.monotonic_ns() < deadline else 1

def child(args):
    held = d.Held()
    output, created, deadline = args.output, False, None
    data = state = rust = result = None
    report = {"schema":SCHEMA,"status":"FAIL","error":None,"closure":[],
              "actual_pid":os.getpid(),"actual_parent_pid":os.getppid(),**SCOPE}
    try:
        os.umask(0o077)
        output = d.new_directory(output); created = True
        raw = held.read(d.canonical(args.input))
        data = d.document(raw); input_ref = d.pin(raw,args.input)
        d.exact(data,{"schema","runtime_root","transport_root","runtime_identity","transport_identity",
                      "python_report","rust_report","rust_toolchain","cargo_workspace","environment",
                      "tools","aliases","outer_pid","implementation","git_preparation_report"},"complete build input required")
        require(data["schema"] == SCHEMA and data["runtime_identity"]["head"] == RUNTIME["head"]
                and data["runtime_identity"]["tree"] == RUNTIME["tree"]
                and data["runtime_identity"]["parents"] == [RUNTIME["parent"]]
                and held.pinned(data["implementation"]) == held.read(BUNDLE/"CARGO_COMPONENT.py"),
                "actual component/source identity differs")
        owner_raw = held.read(BUNDLE/"CARGO_OWNER.py")
        require(d.digest(owner_raw) == OWNER_SHA, "complete 2700 owner differs")
        request_raw = held.read(d.canonical(args.owner_request))
        request = d.document(request_raw)
        d.exact(request,{"schema","command","cwd","env","stdout_path","stderr_path","receipt_path",
                         "parent_pid","started_ns","deadline_ns","qualification_seconds",
                         "cleanup_seconds","implementation_sha256"},"whole owner request required")
        require(request["schema"] == OWNER_SCHEMA
                and request["command"] == command(args.input,output,args.owner_request)
                and request["cwd"] == data["runtime_root"]
                and d.same(request["env"],data["environment"])
                and request["parent_pid"] == data["outer_pid"]
                and request["qualification_seconds"] == SECONDS and request["cleanup_seconds"] == CLEANUP
                and request["implementation_sha256"] == OWNER_SHA
                and request["receipt_path"] == str(args.owner_request).removesuffix(".request.json")
                and request["stdout_path"] == str(args.owner_request.parent/"stdout.bin")
                and request["stderr_path"] == str(args.owner_request.parent/"stderr.bin")
                and type(request["started_ns"]) is int
                and 0 < request["started_ns"] <= time.monotonic_ns()
                and request["deadline_ns"] == request["started_ns"]+SECONDS*1_000_000_000
                and os.getppid() > 0 and os.getppid() != request["parent_pid"],
                "actual original owner/child relation differs")
        deadline = request["deadline_ns"]
        require(sys.flags.isolated == 1 and sys.dont_write_bytecode
                and all(os.environ.get(k) == v for k,v in data["environment"].items()),
                "actual isolated build environment differs")
        report.update(input=input_ref,owner_request=d.pin(request_raw,args.owner_request),
                      started_ns=time.monotonic_ns(),deadline_ns=deadline,
                      runtime_identity=data["runtime_identity"])
        sources_close(data,held)
        held.pinned(data["git_preparation_report"])
        report["git_preparation"] = g.admit(Path(data["git_preparation_report"]["path"]),
            Path(data["runtime_root"]),RUNTIME,data["runtime_identity"],held)
        report["implementation_relations"] = exact_component_relations(held)
        for row in data["tools"].values(): held.pinned(row,512<<20)
        d.tools_recheck(held,data["aliases"])
        w.preload_standard_extensions()
        state = d.python_admission(data["python_report"],{"dependency_versions":DEPENDENCIES},held)
        report["build_entry_invoked"] = True
        build = d.new_directory(output/"build")
        result,rust,dependencies = w.build_runtime(data,held,build,deadline)
        report["build"] = d.pin(held.read(build/"BUILD.json"),build/"BUILD.json")
        report["cargo_custody"] = d.pin(held.read(build/"CARGO_WORKSPACE_CUSTODY.json"),
                                       build/"CARGO_WORKSPACE_CUSTODY.json")
        report["runtime_source"] = result["source"]
        report["binary_transport"] = result["binary_transport"]
        report["dependency_inputs"] = result["dependency_inputs"]
        report["status"] = "PASS_FIXED886_PRIVATE_CARGO_BUILD"
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc())
    finally:
        if data is not None:
            try: sources_close(data,held)
            except BaseException as error: report["closure"].append({"sources":repr(error)})
            try: d.tools_recheck(held,data["aliases"])
            except BaseException as error: report["closure"].append({"tools":repr(error)})
        if rust is not None:
            try: w.rust_recheck(rust,held,deadline)
            except BaseException as error: report["closure"].append({"Rust":repr(error)})
        if result is not None:
            try: w.binary_recheck(result["binary_transport"],held)
            except BaseException as error: report["closure"].append({"binary":repr(error)})
        if state is not None:
            try: d.python_recheck(state,held)
            except BaseException as error: report["closure"].append({"Python":repr(error)})
        try: held.close()
        except BaseException as error: report["closure"].append({"held":repr(error)})
    if created:
        return terminal(output,report,held,deadline,"PASS_FIXED886_PRIVATE_CARGO_BUILD")
    return 1

def outer(args):
    began = time.monotonic_ns(); deadline = began+WHOLE*1_000_000_000
    held = d.Held()
    output, created = args.output, False
    data = state = rust = identity = transport_identity = None
    owner_paths = aliases = {}
    report = {"schema":SCHEMA,"status":"FAIL","error":None,"closure":[],
              "started_ns":began,"deadline_ns":deadline,"whole_seconds":WHOLE,
              "owner_seconds":SECONDS,"cleanup_seconds":CLEANUP,**SCOPE}
    try:
        os.umask(0o077)
        runner = d.canonical(os.environ["RUNNER_TEMP"])
        runtime = d.canonical(args.runtime_root)
        transport = d.canonical(args.transport_root)
        tmp = d.canonical(args.tmpdir)
        require(BUNDLE == transport/"sources" and output.parent == runner
                and tmp.is_relative_to(runner)
                and not any(a.is_relative_to(b) or b.is_relative_to(a)
                            for a,b in ((runtime,transport),(output,runtime),(output,transport))),
                "complete independent source/evidence paths required")
        output = d.new_directory(output); created = True
        env = d.clean_environment(tmp); env["RUNNER_TEMP"] = str(runner)
        admission = d.new_directory(output/"admission")
        transport_identity = d.selected_checkout(transport,{"head":args.transport_head},
            d.new_directory(admission/"transport"),env,held)
        identity = d.selected_checkout(runtime,RUNTIME,d.new_directory(admission/"runtime"),env,held)
        git_report_path = d.canonical(args.git_preparation_report)
        git_report_ref = d.pin(held.read(git_report_path),git_report_path)
        report["git_preparation"] = g.admit(git_report_path,runtime,RUNTIME,identity,held)
        rows = d.document(held.pinned(identity["source_rows"]))
        report["actual_runtime_source"] = {"identity":identity,"files":len(rows),
            "bytes":sum(row["bytes"] for row in rows.values()),
            "count_origin":"complete actual Git tree and every physical file; not a historical source19 denominator"}
        report["transport_identity"] = transport_identity
        report["implementation_relations"] = exact_component_relations(held)
        lock = held.read(runtime/"Cargo.lock")
        require(len(lock) == LOCK["bytes"] and d.digest(lock) == LOCK["sha256"],
                "complete fixed Runtime Cargo.lock changed")
        report["cargo_lock"] = d.pin(lock,runtime/"Cargo.lock")
        for name, expected in (("CARGO_BUILD_HELPERS.py",HELPERS_SHA),("CARGO_OWNER.py",OWNER_SHA)):
            require(d.digest(held.read(BUNDLE/name)) == expected, "complete component source differs")
        implementation = d.pin(held.read(BUNDLE/"CARGO_COMPONENT.py"),BUNDLE/"CARGO_COMPONENT.py")
        owner = module(BUNDLE/"CARGO_OWNER.py",held.read(BUNDLE/"CARGO_OWNER.py"),"_private_cargo_owner")
        require(owner.SCHEMA == OWNER_SCHEMA and owner.QUALIFICATION_SECONDS == SECONDS
                and owner.CLEANUP_SECONDS == CLEANUP, "independent 2700/+3 owner differs")
        python_path = d.canonical(args.python_report)
        python_ref = d.pin(held.read(python_path),python_path)
        rust_path = d.canonical(args.rust_report)
        rust_ref = d.pin(held.read(rust_path),rust_path)
        rust_toolchain = d.canonical(args.rust_toolchain)
        w.preload_standard_extensions()
        state = d.python_admission(python_ref,{"dependency_versions":DEPENDENCIES},held)
        tools,aliases = build_tools(held)
        cargo_workspace = d.canonical(output.with_name(output.name+".cargo-private"),fresh=True)
        data = {"schema":SCHEMA,"runtime_root":str(runtime),"transport_root":str(transport),
            "runtime_identity":identity,"transport_identity":transport_identity,
            "git_preparation_report":git_report_ref,
            "python_report":python_ref,"rust_report":rust_ref,"rust_toolchain":str(rust_toolchain),
            "cargo_workspace":str(cargo_workspace),"environment":env,
            "tools":tools,"aliases":aliases,"outer_pid":os.getpid(),"implementation":implementation}
        input_ref = d.new_file(output/"ACTUAL_INPUT.json",d.wire(data))
        report["input"] = input_ref
        child_output = output/"child"
        owner_output = d.new_directory(output/"owner")
        owner_paths = {k:str(owner_output/f) for k,f in (
            ("stdout_path","stdout.bin"),("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
        request_path = Path(owner_paths["receipt_path"]+".request.json")
        argv = command(Path(input_ref["path"]),child_output,request_path)
        report["command"] = argv
        d.check_time(deadline,SECONDS+CLEANUP+2)
        returned = owner.run_owned(argv,cwd=runtime,env=env,**owner_paths,
                                   qualification_seconds=SECONDS,cleanup_seconds=CLEANUP)
        report["returned"] = d.new_file(owner_output/"RETURNED.json",d.wire(returned))
        paths,originals = d.owner_originals(owner_output,"owner.json","stdout.bin","stderr.bin",held)
        report["owner_files"] = originals
        observed = None
        if (child_output/"REPORT.json").is_file():
            raw = held.read(child_output/"REPORT.json")
            observed = d.document(raw)
            report["child_report"] = d.pin(raw,child_output/"REPORT.json")
            report["observed_child_status"] = observed.get("status")
            report["observed_child_error"] = observed.get("error")
        request,receipt = d.validate_completed_owner(returned,
            held.pinned(originals["request"]),held.pinned(originals["receipt_path"]),
            schema=OWNER_SCHEMA,seconds=SECONDS,command=argv,cwd=runtime,environment=env,
            paths=paths,implementation=OWNER_SHA,parent_pid=os.getpid())
        require(type(observed) is dict and observed["schema"] == SCHEMA
                and observed["status"] == "PASS_FIXED886_PRIVATE_CARGO_BUILD"
                and observed["error"] is None and observed["closure"] == []
                and observed["actual_pid"] == receipt["qualification_pid"]
                and observed["actual_parent_pid"] == receipt["supervisor_pid"]
                and observed["deadline_ns"] == request["deadline_ns"]
                and request["started_ns"] < observed["finished_ns"] < request["deadline_ns"]
                and d.same(observed["input"],input_ref)
                and d.same(observed["owner_request"],originals["request"])
                and all(d.same(observed[k],v) for k,v in SCOPE.items()),
                "actual complete build child/owner relation differs")
        require(held.pinned(originals["stderr_path"]) == b""
                and held.pinned(originals["stdout_path"]) == d.wire({
                    "schema":SCHEMA,"status":observed["status"],"report":report["child_report"]}),
                "complete original child streams differ")
        require(request["deadline_ns"]+CLEANUP*1_000_000_000 < deadline,
                "original owner did not fit its independent outer boundary")
        build_raw = held.pinned(observed["build"])
        build = d.document(build_raw)
        require(observed["build"]["path"] == str(child_output/"build"/"BUILD.json")
                and build["kind"] == "new_actual_all_features_debug_build"
                and d.same(build["source"],identity)
                and build["command"] == [str(rust_toolchain/"bin/cargo"),
                    "build","--locked","--all-features","--bin","hepta-runtime"]
                and build["environment"]["CARGO_NET_OFFLINE"] == "true"
                and build["environment"]["CARGO_HOME"] == str(cargo_workspace/"cargo-home")
                and build["environment"]["CARGO_TARGET_DIR"] == str(cargo_workspace/"cargo-target")
                and build["shared_runtime_deadline_ns"] == request["deadline_ns"]
                and build["historical_default_or_release_build_qualified"] is False,
                "actual unchanged build invocation differs")
        require(len(build["commands"]) == 4
                and [Path(row["argv"][0]).name for row in build["commands"]]
                    == ["cargo","rustc","cargo","cargo"]
                and build["commands"][2]["argv"] == [str(rust_toolchain/"bin/cargo"),"fetch","--locked",
                    "--manifest-path",str(runtime/"Cargo.toml")]
                and [row["environment"]["CARGO_NET_OFFLINE"] for row in build["commands"]]
                    == ["false","false","false","true"]
                and all(type(v) is str for row in build["commands"] for v in row["environment"].values()),
                "original version/fetch/build order or actual environment snapshot differs")
        for label,row in zip(("cargo-version","rustc-version","cargo-fetch","cargo-build"),build["commands"]):
            raw = held.read(child_output/"build"/label/"REPORT.json")
            require(d.same(d.document(raw),row) and row["returncode"] == 0
                    and row["timed_out"] is False and request["started_ns"] < row["started_ns"]
                    < row["finished_ns"] < request["deadline_ns"],
                    "complete actual build command outcome differs")
            for stream in row["streams"].values(): held.pinned(stream,512<<20)
        custody = d.document(held.pinned(observed["cargo_custody"]))
        require(observed["cargo_custody"]["path"] == str(child_output/"build"/"CARGO_WORKSPACE_CUSTODY.json")
                and custody["path"] == str(cargo_workspace) and custody["closure"] == []
                and custody["outside_evidence"] is True and custody["retained_until_runner_teardown"] is True
                and d.same(custody["binary_transport"],build["binary_transport"]),
                "complete original Cargo workspace custody differs")
        rust = w.rust_admission(data,held,deadline)
        dependencies = d.document(held.pinned(build["dependency_inputs"]))
        require(d.same(custody["dependencies"],dependencies),
                "complete Cargo dependency custody differs")
        require("registry" in dependencies and dependencies["registry"]["files"],
                "complete actual dependency domain missing")
        for name, reference in dependencies.items():
            require(name in ("registry","git")
                    and d.same(d.tree_snapshot(cargo_workspace/"cargo-home"/name,held,maximum=512<<20),reference),
                    "complete retained dependency input changed")
        w.binary_recheck(build["binary_transport"],held)
        report["build"] = observed["build"]
        report["binary_transport"] = build["binary_transport"]
        report["dependency_inputs"] = build["dependency_inputs"]
        report["cargo_workspace"] = str(cargo_workspace)
        report["cargo_cache_in_evidence_archive"] = False
        report["status"] = "PASS_FIXED886_PRIVATE_CARGO_COMPATIBILITY"
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc())
    finally:
        if created:
            evidence = output/"owner"
            if evidence.is_dir():
                for key,path in (("request",evidence/"owner.json.request.json"),
                    ("receipt_path",evidence/"owner.json"),("stdout_path",evidence/"stdout.bin"),
                    ("stderr_path",evidence/"stderr.bin"),("owner_stdout",evidence/"owner.json.stdout.log"),
                    ("owner_stderr",evidence/"owner.json.stderr.log")):
                    if path.is_file():
                        try: report.setdefault("owner_files_retained",{})[key] = d.pin(held.read(path,64<<20),path)
                        except BaseException as error: report["closure"].append({"owner_original":repr(error)})
        if identity is not None:
            try: d.check_snapshot(Path(args.runtime_root),held,d.document(held.pinned(identity["snapshot"])))
            except BaseException as error: report["closure"].append({"Runtime_source":repr(error)})
        if transport_identity is not None:
            try: d.check_snapshot(Path(args.transport_root),held,d.document(held.pinned(transport_identity["snapshot"])))
            except BaseException as error: report["closure"].append({"transport_source":repr(error)})
        if rust is not None:
            try: w.rust_recheck(rust,held,deadline)
            except BaseException as error: report["closure"].append({"Rust":repr(error)})
        if aliases:
            try: d.tools_recheck(held,aliases)
            except BaseException as error: report["closure"].append({"tools":repr(error)})
        if state is not None:
            try: d.python_recheck(state,held)
            except BaseException as error: report["closure"].append({"Python":repr(error)})
        try: held.close()
        except BaseException as error: report["closure"].append({"held":repr(error)})
    if created:
        return terminal(output,report,held,deadline,"PASS_FIXED886_PRIVATE_CARGO_COMPATIBILITY")
    return 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child",action="store_true")
    for name in ("input","owner-request","runtime-root","transport-root","tmpdir",
                 "python-report","rust-report","rust-toolchain","git-preparation-report"):
        parser.add_argument("--"+name,type=Path)
    parser.add_argument("--transport-head")
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    if args.child:
        require(args.input is not None and args.owner_request is not None,"explicit child input/request required")
        return child(args)
    require(all(getattr(args,name) is not None for name in (
        "runtime_root","transport_root","transport_head","tmpdir","python_report","rust_report","rust_toolchain",
        "git_preparation_report")),
        "explicit fixed-source and actual private tool inputs required")
    require(d.hex_value(args.transport_head,40),"full actual audit transport commit required")
    return outer(args)

if __name__ == "__main__":
    raise SystemExit(main())
