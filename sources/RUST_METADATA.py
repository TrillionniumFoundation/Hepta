#!/usr/bin/env python3
"""Execute only the exact Rust tool-prefix transport under original 180/+3."""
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

BUNDLE=Path(__file__).resolve().parent
DRIVER_SHA="4ec0a8b6b33a677158d0d921ea17036488d716839bad057c09b9bfc8b50e31aa"
OWNER_SHA="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
RUST_SHA="6d8487692d4c298243dcc8f68f6c3bb3425f8dad8bd2dfdc05c528957db08275"

def require(ok,message):
    if not ok: raise ValueError(message)

def initial(path,expected):
    before=path.lstat()
    require(path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
            and before.st_nlink==1 and not stat.S_IMODE(before.st_mode)&0o7022,
            "ordinary metadata source required")
    raw=path.read_bytes()
    after=path.lstat()
    keys=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
    require(tuple(getattr(before,k) for k in keys)==tuple(getattr(after,k) for k in keys)
            and hashlib.sha256(raw).hexdigest()==expected,"metadata implementation changed")
    return raw

def module(path,raw,name):
    require(name not in sys.modules,"unique metadata module required")
    value=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path))
    sys.modules[name]=value
    exec(compile(raw,str(path),"exec",dont_inherit=True),value.__dict__)
    return value

def transport_record_controls(d, held, reference):
    """Exercise the actual ordinary record reader; change no input file."""
    baseline = d.document(d.wire(held.records[reference["path"]]))
    raw = d.transported_record(held, reference)
    require(raw == held.pinned(d.raw_pin(reference)),
            "actual four-field positive transport record differs")
    results = [{"name": "actual-four-field-record", "status": "PASS"}]
    def clone():
        return d.document(d.wire(reference))
    wrong_identity = clone()
    wrong_identity["native9"]["st_mtime_ns"] += 1
    wrong_length = clone()
    wrong_length["bytes"] += 1
    wrong_sha = clone()
    wrong_sha["sha256"] = ("0" if reference["sha256"][0] != "0" else "1") + reference["sha256"][1:]
    extra = clone()
    extra["unknown"] = True
    missing = {key: value for key, value in clone().items() if key != "native9"}
    for name, candidate in (
        ("physical-identity-mismatch", wrong_identity),
        ("complete-byte-count-mismatch", wrong_length),
        ("complete-digest-mismatch", wrong_sha),
        ("unknown-record-field", extra),
        ("missing-native9", missing),
    ):
        try:
            d.transported_record(held, candidate)
        except ValueError as error:
            results.append({"name": name, "status": "REJECTED_AS_REQUIRED",
                            "input": candidate, "error": repr(error)})
        else:
            raise ValueError("invalid actual transport record accepted: " + name)
    require(d.same(held.records[reference["path"]], baseline)
            and d.transported_record(held, reference) == raw,
            "record controls changed or rebased the original physical input")
    return results

def run(args):
    began=time.monotonic_ns()
    deadline=began+570_000_000_000
    d=module(BUNDLE/"DRIVER.py",initial(BUNDLE/"DRIVER.py",DRIVER_SHA),"_rust_metadata_reader")
    held=d.Held()
    output,created,python_state,input_tree=args.output,False,None,None
    original,copied,helper=None,None,None
    report={"schema":"hepta.audit.rust-prefix-actual-component.v1","status":"FAIL",
        "error":None,"closure":[],"project_executions":0,"rust_builds":0,
        "actual_native_qualification":False,"final_runtime_tuple":None,
        "started_ns":began,"deadline_ns":deadline,"whole_seconds":570}
    try:
        os.umask(0o077)
        output=d.new_directory(output)
        created=True
        input_tree=d.tree_snapshot(BUNDLE,held)
        owner_raw=held.read(BUNDLE/"ORIGINAL_OWNER.py")
        require(d.digest(owner_raw)==OWNER_SHA,"original 180 owner differs")
        owner=module(BUNDLE/"ORIGINAL_OWNER.py",owner_raw,"_rust_metadata_original_owner")
        require(owner.QUALIFICATION_SECONDS==180 and owner.CLEANUP_SECONDS==3,"original owner bounds differ")
        rust_raw=held.read(BUNDLE/"TRANSPORT_RUST.py")
        require(d.digest(rust_raw)==RUST_SHA,"complete new Rust transport differs")
        helper=module(BUNDLE/"TRANSPORT_RUST.py",rust_raw,"_rust_metadata_transport")
        plan={"dependency_versions":{"jsonschema":"4.26.0","z3-solver":"4.15.4.0",
            "setuptools":"78.1.1","wheel":"0.46.3"}}
        py_ref=d.pin(held.read(args.python_report),args.python_report)
        python_state=d.python_admission(py_ref,plan,held)
        report["transport_record_controls"]=transport_record_controls(
            d,held,d.document(held.pinned(py_ref))["executable"])
        source=d.canonical(args.source)
        destination=d.canonical(args.destination,fresh=True)
        require(not source.is_relative_to(output) and not output.is_relative_to(source)
                and not destination.is_relative_to(output) and not output.is_relative_to(destination),
                "actual tool prefix and evidence roots must be independent")
        evidence=d.new_directory(output/"owner")
        child_output=output/"transport"
        env=d.clean_environment(d.canonical(args.tmpdir))
        paths={"stdout_path":str(evidence/"stdout.bin"),"stderr_path":str(evidence/"stderr.bin"),
               "receipt_path":str(evidence/"owner.json")}
        command=[str(Path(sys.executable).resolve(strict=True)),"-I","-B",
            str(BUNDLE/"TRANSPORT_RUST.py"),"--source",str(source),
            "--destination",str(destination),"--output",str(child_output)]
        d.check_time(deadline,185)
        returned=owner.run_owned(command,cwd=BUNDLE,env=env,**paths,
                                qualification_seconds=180,cleanup_seconds=3)
        report["returned"]=d.new_file(evidence/"RETURNED.json",d.wire(returned))
        actual_paths,originals=d.owner_originals(evidence,"owner.json","stdout.bin","stderr.bin",held)
        report["owner_files"]=originals
        child_path=child_output/"REPORT.json"
        if child_path.is_file():
            observed_raw=held.read(child_path)
            observed=d.document(observed_raw)
            report["observed_child_report"]=d.pin(observed_raw,child_path)
            report["observed_child_status"]=observed.get("status")
            report["observed_child_error"]=observed.get("error")
        request,receipt=d.validate_completed_owner(returned,
            held.pinned(originals["request"]),held.pinned(originals["receipt_path"]),
            schema=owner.SCHEMA,seconds=180,command=command,cwd=BUNDLE,environment=env,
            paths=actual_paths,implementation=OWNER_SHA,parent_pid=os.getpid())
        require(held.pinned(originals["stdout_path"])==held.pinned(originals["stderr_path"])==b"",
                "complete Rust transport process streams differ")
        child_raw=held.read(child_output/"REPORT.json")
        actual=d.document(child_raw)
        report["actual_transport"]=d.pin(child_raw,child_output/"REPORT.json")
        require(actual["schema"]==helper.SCHEMA and actual["status"]=="PASS_PRIVATE_RUST_PREFIX_TRANSPORT"
                and actual["error"] is None and actual["closure"]==[] and actual["project_executions"]==0
                and actual["metadata_seconds"]==180 and actual["source"]==str(source)
                and actual["destination"]==str(destination)
                and request["started_ns"]<actual["started_ns"]<actual["finished_ns"]<request["deadline_ns"]
                and actual["finished_ns"]<actual["deadline_ns"],
                "actual complete child metadata/owner relation differs")
        original=d.document(held.pinned(d.raw_pin(actual["source_before"])))
        source_after=d.document(held.pinned(d.raw_pin(actual["source_after"])))
        require(d.same(original,source_after) and d.same(helper.inventory(source,deadline),original),
                "complete original Rust prefix changed")
        copied=d.document(held.pinned(d.raw_pin(actual["copied"])))
        before=d.document(held.pinned(d.raw_pin(actual["private_before"])))
        after=d.document(held.pinned(d.raw_pin(actual["private_after"])))
        require(helper.verify_relation(copied,original,deadline) and d.same(before,after)
                and d.same(helper.verify_copy(copied,deadline),before),
                "actual complete private Rust mapping differs")
        report["complete_original_entry_count"]=len(original["entries"])
        report["complete_private_file_count"]=len(copied["files"])
        report["source_aliases"]={p:r for p,r in original["entries"].items() if r["kind"]=="symlink"}
        report["source_multilinks"]={p:r for p,r in original["entries"].items()
            if r["kind"]=="file" and r["native9"]["st_nlink"]!=1}
        probes={
            "cargo-version":([str(destination/"bin/cargo"),"--version"],actual["cargo_version"]),
            "rustc-version":([str(destination/"bin/rustc"),"--version","--verbose"],actual["rustc_version"]),
            "sysroot":([str(destination/"bin/rustc"),"--print","sysroot"],str(destination)+"\n"),
            "target-libdir":([str(destination/"bin/rustc"),"--print","target-libdir"],actual["target_libdir"]+"\n")}
        require(actual["cargo_version"].startswith("cargo 1.95.0 ")
                and "\nrelease: 1.95.0\n" in "\n"+actual["rustc_version"]
                and actual["sysroot"]==str(destination)
                and d.canonical(actual["target_libdir"]).is_relative_to(destination),
                "actual Rust version and relocated library location differ")
        report["probes"]={}
        for name,(argv,stdout) in probes.items():
            raw=held.read(child_output/(name+".json"))
            value=d.document(raw)
            require(value["argv"]==argv and value["cwd"]==str(child_output)
                    and d.same(value["env"],{k:env[k] for k in ("PATH","HOME","TMPDIR","LC_ALL","LANG","TZ")})
                    and value["timeout_seconds"]==20 and value["returncode"]==0
                    and value["timed_out"] is False
                    and actual["started_ns"]<=value["started_ns"]<value["finished_ns"]<request["deadline_ns"]
                    and value["finished_ns"]-value["started_ns"]<=20_000_000_000,
                    "actual Rust version probe failed")
            for stream in ("stdout","stderr"):
                ref=value["streams"][stream]
                require(ref["path"]==str(child_output/(name+"."+stream))
                        and held.pinned(d.raw_pin(ref))==(stdout.encode() if stream=="stdout" else b"")
                        and held.records[ref["path"]]["native9"]==ref["native9"],
                        "complete actual version probe stream differs")
            report["probes"][name]=d.pin(raw,child_output/(name+".json"))
        report["transport_tree"]=d.new_file(output/"TRANSPORT_FILES.json",
                                            d.wire(d.tree_snapshot(child_output,held)))
        report["status"]="PASS_ACTUAL_RUST_PREFIX_TRANSPORT"
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc())
    finally:
        if created:
            evidence=output/"owner"
            if evidence.is_dir():
                for key,path in (("request",evidence/"owner.json.request.json"),
                    ("receipt",evidence/"owner.json"),("stdout",evidence/"stdout.bin"),
                    ("stderr",evidence/"stderr.bin"),("owner_stdout",evidence/"owner.json.stdout.log"),
                    ("owner_stderr",evidence/"owner.json.stderr.log")):
                    if path.is_file():
                        try: report.setdefault("owner_files_retained",{})[key]=d.pin(held.read(path),path)
                        except BaseException as error: report["closure"].append({key:repr(error)})
        if input_tree is not None:
            try:
                require(d.same(d.tree_snapshot(BUNDLE,held),input_tree),"complete metadata sources changed")
            except BaseException as error: report["closure"].append({"input_source":repr(error)})
        if original is not None:
            try:
                require(d.same(helper.inventory(Path(original["root"]),deadline),original),
                        "complete original prefix changed at outer closure")
            except BaseException as error: report["closure"].append({"original_Rust_prefix":repr(error)})
        if copied is not None:
            try:
                require(helper.verify_relation(copied,original,deadline),"complete alias relation changed")
                helper.verify_copy(copied,deadline)
            except BaseException as error: report["closure"].append({"private_Rust_prefix":repr(error)})
        if python_state is not None:
            try: d.python_recheck(python_state,held)
            except BaseException as error: report["closure"].append({"private_Python":repr(error)})
        try: held.close()
        except BaseException as error: report["closure"].append({"all_inputs":repr(error)})
        report["finished_ns"]=time.monotonic_ns()
        if report["finished_ns"]>=deadline: report["closure"].append({"whole570":"exceeded"})
        if report["closure"]: report["status"]="FAIL"
        if created:
            d.new_file(output/"CAPTURED_INPUTS.json",d.wire(held.records))
            ref=d.new_file(output/"REPORT.json",d.wire(report))
            print(d.wire({"schema":report["schema"],"status":report["status"],"report":ref}).decode(),end="",flush=True)
    return 0 if report["status"]=="PASS_ACTUAL_RUST_PREFIX_TRANSPORT" and time.monotonic_ns()<deadline else 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("source","destination","output","python-report","tmpdir"):
        parser.add_argument("--"+name,type=Path,required=True)
    return run(parser.parse_args())

if __name__=="__main__":
    raise SystemExit(main())
