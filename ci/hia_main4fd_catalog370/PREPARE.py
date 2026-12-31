"""Create a separate ordinary checkout and bind this runner's complete inputs."""
from __future__ import annotations
import argparse, ast, base64, hashlib, json, os, stat, subprocess, sys, time, traceback, zlib
from pathlib import Path

BEGAN=time.monotonic()
def require(value,message):
    if not value: raise ValueError(message)
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def create(path,raw,mode=0o600):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--donor",type=Path,required=True)
    p.add_argument("--root",type=Path,required=True)
    a=p.parse_args();bundle=a.bundle.resolve(strict=True);donor=a.donor.resolve(strict=True)
    root=a.root.resolve(strict=True);out=root/"preparation";out.mkdir(mode=0o700)
    source=root/"source";inputs=root/"run-inputs";inputs.mkdir(mode=0o700)
    report={"schema":"hepta.audit.main4fd-catalog370-cloud-preparation.v1","status":"FAIL",
            "project_executions":0,"metadata_seconds":180,"commands":[],"closure":[]}
    held={};donor_before=None;git_reference=None
    run_path=bundle/"RUN.py"
    scope={"__name__":"metadata_helpers","__file__":str(run_path)}
    exec(compile(run_path.read_bytes(),str(run_path),"exec"),scope)
    read_pin=scope["read_pin"];snapshot=scope["snapshot"];source_snapshot=scope["source_snapshot"]
    tree_oid=scope["tree_oid"]
    def read(path):
        path=Path(path)
        before=read_pin(path);raw=path.read_bytes()
        require(read_pin(path)==before and pin(raw)=={k:before[k] for k in ("bytes","sha256","git_blob")},
                "complete metadata input changed: "+str(path))
        held[str(path)]=before
        return raw
    def command(argv,label):
        remaining=180-(time.monotonic()-BEGAN)
        require(remaining>1,"metadata180 deadline reached")
        start=time.monotonic_ns()
        result=subprocess.run(argv,cwd=root,env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"},
                              stdin=subprocess.DEVNULL,capture_output=True,check=False,timeout=min(60,remaining))
        create(out/(label+".stdout"),result.stdout);create(out/(label+".stderr"),result.stderr)
        row={"argv":argv,"returncode":result.returncode,"elapsed_ns":time.monotonic_ns()-start,
             "stdout":pin(result.stdout),"stderr":pin(result.stderr)}
        report["commands"].append(row)
        require(result.returncode==0,"metadata command failed: "+label)
        return result.stdout
    try:
        require(tuple(sys.version_info[:3])==(3,14,10),"actual cloud private Python3.14.10 required")
        require(Path(sys.prefix)==Path(sys.base_prefix)==root/"python","actual independent private prefix differs")
        manifest=json.loads(read(bundle/"MANIFEST.json"))
        require(manifest["schema"]=="hepta.audit.main4fd-catalog370-carrier-manifest.v1",
                "closed carrier manifest schema differs")
        files=manifest["files"]
        require({path.name for path in bundle.iterdir()}==set(files)|{"MANIFEST.json"},
                "complete carrier input file set differs")
        for name,expected in files.items():
            path=bundle/name
            require(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,
                    "carrier input custody differs")
            raw=read(path);require(pin(raw)==expected,"complete carrier file differs: "+name)
            if name.endswith(".py"):
                ast.parse(raw,filename=name)
            create(inputs/name,raw)
        create(inputs/"MANIFEST.json",read(bundle/"MANIFEST.json"))
        data=json.loads((inputs/"INPUT.template.json").read_bytes())
        require(data["schema"]=="hepta.audit.main4fd-catalog370-input.v1" and data["ready"] is False,
                "unbound explicit input template required")
        encoded=(inputs/"EXPECTED_ROWS.deflate.b64").read_text()
        compressed=base64.b64decode(encoded.strip(),validate=True)
        require(len(compressed)==data["rows_transport"]["compressed"]["bytes"]
                and hashlib.sha256(compressed).hexdigest()==data["rows_transport"]["compressed"]["sha256"],
                "complete compressed source rows differ")
        decoder=zlib.decompressobj(-15)
        raw=decoder.decompress(compressed,data["rows_transport"]["raw"]["bytes"]+1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                and pin(raw)==data["rows_transport"]["raw"],"bounded complete source rows differ")
        expected_rows=json.loads(raw);expected={row["path"]:row for row in expected_rows}
        require(len(expected_rows)==len(expected)==7303
                and sum(row["bytes"] for row in expected_rows)==296134602,
                "complete expected source domain differs")
        create(out/"EXPECTED_ROWS.json",raw)
        raw_commit=base64.b64decode(data.pop("raw_commit_base64"),validate=True)
        require(pin(raw_commit)==data["raw_commit_pin"]
                and hashlib.sha1(b"commit "+str(len(raw_commit)).encode()+b"\0"+raw_commit).hexdigest()==data["base"],
                "source raw commit identity differs")
        create(inputs/"SOURCE_COMMIT.raw",raw_commit)
        transport_path=root/"python-metadata/REPORT.json";transport_raw=read(transport_path)
        transport=json.loads(transport_raw)
        require(transport["status"]=="PASS_PRIVATE_PYTHON_RELOCATION"
                and transport["destination"]==str(root/"python") and not transport["closure"],
                "complete private Python transport failed")
        private_path=Path(transport["copied_files"]["path"]);private_raw=read(private_path)
        require(private_path==root/"python-metadata/PRIVATE_FILES.json"
                and len(private_raw)==transport["copied_files"]["bytes"]
                and hashlib.sha256(private_raw).hexdigest()==transport["copied_files"]["sha256"],
                "actual complete transported prefix metadata differs")
        create(inputs/"PYTHON_TRANSPORT_REPORT.json",transport_raw)
        create(inputs/"PYTHON_PRIVATE_FILES.json",private_raw)
        git=Path("/usr/bin/git").resolve(strict=True);git_reference=read_pin(git)
        require(git_reference["physical"]["st_nlink"]==1
                and not git_reference["physical"]["st_mode"]&0o022,"actual Git executable custody differs")
        donor_before=snapshot(donor/".git")
        require(not (donor/".git/objects/info/alternates").exists(),"donor uses shared alternates")
        require(command([str(git),"-C",str(donor),"rev-parse","HEAD"],"donor-head").decode().strip()==data["base"],
                "source donor HEAD differs")
        actual_commit=command([str(git),"-C",str(donor),"cat-file","commit",data["base"]],"donor-commit")
        require(actual_commit==raw_commit,"actual donor raw commit differs")
        old_umask=os.umask(0o022)
        try:
            command([str(git),"clone","--no-local","--no-hardlinks","--no-checkout",
                     str(donor),str(source)],"clone")
            command([str(git),"-C",str(source),"checkout","--detach",data["base"]],"checkout")
        finally:
            os.umask(old_umask)
        require(not (source/".git/objects/info/alternates").exists(),"new source has shared alternates")
        require(command([str(git),"-C",str(source),"status","--porcelain=v1","-z"],"status")==b"",
                "ordinary source checkout is dirty")
        command([str(git),"-C",str(source),"fsck","--full","--strict"],"fsck")
        actual=source_snapshot(source,expected)
        require(all(all(actual[name][key]==row[key] for key in ("bytes","sha256","git_blob","mode"))
                    for name,row in expected.items()),"complete actual source differs")
        require(tree_oid(actual)==data["base_tree"],"actual complete source tree differs")
        create(out/"SOURCE.json",wire(actual));create(out/"GIT.json",wire(snapshot(source/".git")))
        data.update(ready=True,source=str(source),output=str(root/"evidence"),python=sys.executable,
                    python_prefix=sys.prefix,home=os.environ["HOME"],git=str(git),expected_rows=expected_rows)
        data["metadata_preparation"]={"source_rows":pin(raw),"transport":pin(transport_raw),
                                      "private_files":pin(private_raw),"git":git_reference,
                                      "carrier_head":os.environ.get("GITHUB_SHA")}
        create(inputs/"INPUT.json",wire(data))
        report.update(status="PASS_METADATA_PREPARATION",input={"path":str(inputs/"INPUT.json"),
                      **pin((inputs/"INPUT.json").read_bytes())},source=data["base"],
                      tree=data["base_tree"],files=len(actual),bytes=sum(row["bytes"] for row in actual.values()),
                      python=sys.executable,git=git_reference)
    except BaseException as error:
        report["error"]={"type":type(error).__name__,"message":str(error)}
        create(out/"ERROR.txt",traceback.format_exc().encode())
    finally:
        if donor_before is not None:
            try:
                require(snapshot(donor/".git")==donor_before,"source donor Git changed")
            except BaseException as error:
                report["closure"].append("donor: "+repr(error))
        if git_reference is not None:
            try:
                require(read_pin(Path("/usr/bin/git").resolve(strict=True))==git_reference,"actual Git tool changed")
            except BaseException as error:
                report["closure"].append("Git tool: "+repr(error))
        for name,before in held.items():
            try:
                require(read_pin(Path(name))==before,"metadata input changed")
            except BaseException as error:
                report["closure"].append(name+": "+repr(error))
        report["elapsed_ns"]=int((time.monotonic()-BEGAN)*1e9)
        if report["elapsed_ns"]>=180_000_000_000:
            report["closure"].append("metadata180 exceeded")
        if report["closure"]:
            report["status"]="FAIL"
        create(out/"REPORT.json",wire(report))
        print(json.dumps({"status":report["status"],"report":pin((out/"REPORT.json").read_bytes()),
                          "input":report.get("input"),"error":report.get("error"),
                          "closure":report["closure"],"project_executions":0},sort_keys=True),flush=True)
    return 0 if report["status"]=="PASS_METADATA_PREPARATION" else 1
if __name__=="__main__":
    raise SystemExit(main())
