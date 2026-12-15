#!/usr/bin/env python3
"""Observe getpid/getppid in the retained installed namespace, without HIA execution."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
SELF=".github/scripts/observe_hia_namespace_parent_facts.py"
WORKFLOW=".github/workflows/hia-namespace-parent-facts-38b4.yml"
PREFLIGHT=".github/scripts/check_hia_installed_namespace_environment.py"
PREFLIGHT_SHA="649031c09deed8a5cdbd4f6d0b204664e551130df7315b0bf62433dd98025aaa"
FROZEN={
    PREFLIGHT:(20236,PREFLIGHT_SHA),
    ".github/scripts/qualify_hia_installed_native_inputs.py":
        (24809,"920622c94f62fdb3efaa97f8817f2bc809e0eb92601761d92bab36a6aab78747"),
    "tools/hia_installed_native_inputs.py":
        (46058,"375423c86654bbb0dca405469769bd6e1c038201b93f17c4764361478a813c2e"),
    "tools/hia_selfhost_process_owner.py":
        (17601,"36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"),
    "tools/hia_reference_fixture_process_owner.py":
        (7382,"65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"),
}
BRANCH="audit/hia-installed-parent-namespace-facts-38b4-v1"
PROBE_PIN={"bytes":252,"sha256":"d8c2e6a21440e529dffca1caea243ff72e2bd8ae26b8c527130198dc65d5dd92",
           "git_blob":"f2780cbf213686330b7ae13e60c26f0c5c5c11b4"}
BWRAP_PIN={"bytes":72160,"sha256":"bf6cf3d4456665f5d80c14eb79a76e0ce87b39a0883e614a161658b4ec33492c",
           "git_blob":"dd875dcef14a7edf329c547b813847bf8638233e"}
PYTHON_PIN={"bytes":5941800,"sha256":"badbe6a9bedb0a7c3ac0effa50119a7b55c20437fb921c67f871052f5d6467b9",
            "git_blob":"aa2ee4f4cb1e4aada1093c40175b0867e9c64845"}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")

def require(value,message):
    if not value:raise ValueError(message)

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def capture(path):
    path=Path(path)
    before=path.stat(follow_symlinks=False)
    stamp=lambda row:[str(getattr(row,name)) for name in FIELDS]
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=67108864,
            "one bounded regular observation required")
    with path.open("rb") as stream:
        require(stamp(os.fstat(stream.fileno()))==stamp(before),"opened observation differs")
        raw=stream.read(67108865)
        require(len(raw)==before.st_size and stamp(os.fstat(stream.fileno()))==stamp(before),
                "complete observation changed")
    require(stamp(path.stat(follow_symlinks=False))==stamp(before),"observation identity changed")
    return raw,{"path":str(path),"pin":pin(raw),"physical":stamp(before)}

def create(path,raw,mode=0o400):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    path.chmod(mode)

def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def sources(expected_self):
    expected=dict(FROZEN)
    expected[SELF]=(None,expected_self)
    expected[WORKFLOW]=(None,None)
    rows,errors={},[]
    for name,(size,digest) in expected.items():
        try:
            raw,row=capture(ROOT/name);rows[name]=row
            require((size is None or len(raw)==size) and (digest is None or pin(raw)["sha256"]==digest),
                    "complete frozen source differs: "+name)
            require(stat.S_IMODE(int(row["physical"][2]))==0o644,"source mode differs")
        except BaseException:errors.append({"path":name,"error":traceback.format_exc()})
    try:
        actual=set()
        for parent,dirs,files in os.walk(ROOT,followlinks=False):
            if Path(parent)==ROOT and ".git" in dirs:dirs.remove(".git")
            for name in dirs:require(not (Path(parent)/name).is_symlink(),"symlink source directory")
            actual.update((Path(parent)/name).relative_to(ROOT).as_posix() for name in files)
        require(actual==set(expected),"complete seven-file runner inventory differs")
    except BaseException:errors.append({"path":"complete_file_inventory","error":traceback.format_exc()})
    return {"passed":not errors,"files":rows,"errors":errors}

def preflight_module(expected_self):
    require(sources(expected_self)["passed"],"frozen namespace source admission failed")
    spec=importlib.util.spec_from_file_location("retained_parent_facts_environment",ROOT/PREFLIGHT)
    require(spec is not None and spec.loader is not None,"preflight loader unavailable")
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    require(result.ROOT==ROOT,"retained source root differs")
    return result

def environment(module):
    value=module.environment_snapshot()
    module.admit_environment(value)
    require(value["values"]["bwrap"]["pin"]==BWRAP_PIN
            and value["values"]["python"]["pin"]==PYTHON_PIN,
            "namespace tool or Python differs from the original installed v3")
    return value

def probe_image():
    code=(b"\x48\x83\xec\x18\x48\xb8"+b"HIAPID01"+b"\x48\x89\x04\x24"
          b"\xb8\x27\0\0\0\x0f\x05\x48\x89\x44\x24\x08"
          b"\xb8\x6e\0\0\0\x0f\x05\x48\x89\x44\x24\x10"
          b"\xb8\x01\0\0\0\xbf\x01\0\0\0\x48\x89\xe6\xba\x18\0\0\0\x0f\x05"
          b"\x83\xf8\x18\x40\x0f\x95\xc7\xb8\x3c\0\0\0\x0f\x05")
    length=176+len(code)
    header=(b"\x7fELF\x02\x01\x01"+b"\0"*9
            +struct.pack("<HHIQQQIHHHHHH",2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0))
    load=struct.pack("<IIQQQQQQ",1,5,0,0x400000,0x400000,length,length,4096)
    stack=struct.pack("<IIQQQQQQ",0x6474e551,6,0,0,0,0,0,16)
    raw=header+load+stack+code
    require(pin(raw)==PROBE_PIN,"fixed getpid/getppid probe bytes differ")
    return raw

def child(output,expected_self):
    before=sources(expected_self)
    module=None
    report={"schema":"hepta.audit.installed-namespace-parent-facts-child.v1","passed":False,
            "hia_product_executions":0,"source_before":before}
    original_error=None
    image_path=None;image_before=None
    try:
        module=preflight_module(expected_self)
        report["environment_before"]=environment(module)
        observer=module.load_observer(PREFLIGHT_SHA)
        root=output/"installed"
        result_dir=output/"output"
        root.mkdir(mode=0o700);result_dir.mkdir(mode=0o700)
        image_path=root/"namespace-parent-facts"
        create(image_path,probe_image(),0o500)
        image_before=capture(image_path)
        report["probe_image"]=image_before[1]
        origins=[str(ROOT),str(output),observer.ORIGINAL]
        raw=observer.m.isolated_run(root,result_dir,["/installed/namespace-parent-facts"],
                                   origins,"parent-facts")
        require(len(raw)==24 and raw[:8]==b"HIAPID01","complete original syscall record absent")
        pid,ppid=struct.unpack("<QQ",raw[8:])
        require(0<pid<=2147483647 and 0<=ppid<=2147483647,"invalid observed process identifiers")
        report["facts"]={"pid":pid,"ppid":ppid,"wire":pin(raw),
                         "syscalls":["getpid","getppid"],"expected_ppid_not_forced":True}
        report["original_inner_command_and_isolation"]=json.loads(capture(result_dir/"parent-facts.result.json")[0])
        report["passed"]=True
    except BaseException as error:
        original_error=error;report["error"]=traceback.format_exc()
        raise
    finally:
        errors=[]
        report["source_after"]=sources(expected_self)
        if module is not None:
            try:report["environment_after"]=environment(module)
            except BaseException:errors.append({"item":"environment_after","error":traceback.format_exc()})
        if image_path is not None:
            try:
                image_after=capture(image_path)
                report["probe_image_after"]=image_after[1]
                require(image_before is not None and image_after==image_before,"fixed probe image changed")
            except BaseException:errors.append({"item":"probe_after","error":traceback.format_exc()})
        report["after_errors"]=errors
        report["inputs_preserved"]=(before["passed"] and report["source_after"]==before
            and report.get("environment_before",{}).get("passed") is True
            and report.get("environment_after",{}).get("passed") is True
            and report.get("environment_before")==report.get("environment_after") and not errors)
        report["passed"]=bool(report["passed"] and report["inputs_preserved"])
        create(output/"CHILD_RESULT.json",encoded(report))
        if not report["inputs_preserved"] and original_error is None:
            raise ValueError("parent-facts source or environment changed")

def observe(output,expected_self):
    require(not output.exists(),"new independent facts output required")
    output.mkdir(mode=0o700)
    before=sources(expected_self)
    report={"schema":"hepta.audit.installed-namespace-parent-facts.v1","passed":False,
        "source_before":before,"commands":[],"qualification_seconds":180,"cleanup_seconds":3,
        "hia_product_executions":0,"original_product_run":49507872047,
        "original_product_failure_preserved":True,"original_materialization_state":"UNKNOWN",
        "whole_installed_rebuild_qualified":False,"current1913_qualification_granted":False,
        "runner":{key:os.environ.get(key) for key in
                  ("GITHUB_SHA","GITHUB_REF","GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT","ImageOS","ImageVersion")}}
    original_error=None;module=None
    try:
        require(os.environ.get("GITHUB_ACTIONS")=="true"
                and os.environ.get("GITHUB_EVENT_NAME")=="push"
                and os.environ.get("GITHUB_REF")=="refs/heads/"+BRANCH
                and os.environ.get("GITHUB_RUN_ATTEMPT")=="1",
                "one first push on the fixed independent facts branch required")
        require(os.environ.get("ImageOS")=="ubuntu22" and os.environ.get("ImageVersion")=="20261207.385.1",
                "the original installed v3 runner image is required")
        require(before["passed"],"complete seven-file source admission failed")
        module=preflight_module(expected_self)
        report["environment_before"]=environment(module)
        observer=module.load_observer(PREFLIGHT_SHA)
        owner,retained_guard,relation=observer.prepare_outer_owner(output)
        report["retained_owner_relation"]=relation
        def guard():
            retained_guard()
            require(sources(expected_self)==before,"complete parent-facts runner changed")
        child_output=output/"child";child_output.mkdir(mode=0o700)
        observer.run_observed(
            [sys.executable,"-I","-S","-B",str(ROOT/SELF),"--child",
             "--source-sha256",expected_self,"--output",str(child_output)],
            label="parent-facts",timeout=180,owner=owner,source_guard=guard,
            log_dir=output,report=report,cwd=ROOT)
        raw=capture(child_output/"CHILD_RESULT.json")[0]
        value=json.loads(raw)
        require(value["passed"] is True and value["hia_product_executions"]==0,
                "actual native syscall facts are incomplete")
        report["child"]=pin(raw)
        report["facts"]=value["facts"]
        report["passed"]=True
    except BaseException as error:
        original_error=error;report["error"]=traceback.format_exc()
        raise
    finally:
        report["source_after"]=sources(expected_self)
        errors=[]
        if module is not None:
            try:report["environment_after"]=environment(module)
            except BaseException:errors.append({"item":"environment_after","error":traceback.format_exc()})
        report["after_errors"]=errors
        report["inputs_preserved"]=(before["passed"] and report["source_after"]==before
            and report.get("environment_before",{}).get("passed") is True
            and report.get("environment_after",{}).get("passed") is True
            and report.get("environment_before")==report.get("environment_after") and not errors)
        report["passed"]=bool(report["passed"] and report["inputs_preserved"])
        create(output/"RESULT.json",encoded(report))
        if not report["inputs_preserved"] and original_error is None:
            raise ValueError("complete parent-facts inputs changed")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child",action="store_true")
    parser.add_argument("--source-sha256",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    require(len(args.source_sha256)==64 and all(c in "0123456789abcdef" for c in args.source_sha256),
            "independent exact observer commitment required")
    os.umask(0o077)
    if args.child:child(args.output.absolute(),args.source_sha256)
    else:observe(args.output.absolute(),args.source_sha256)

if __name__=="__main__":
    main()
