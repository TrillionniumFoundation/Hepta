"""Original writers and complete current-main regression gates on a fixed source tree."""
from __future__ import annotations
import argparse, base64, hashlib, importlib.metadata, json, os, stat, struct
from pathlib import Path
import subprocess, sys, time, traceback, zipfile

FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
START=time.monotonic_ns()
def require(ok,message):
    if not ok: raise ValueError(message)
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def create(path,raw):
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def identity(path):
    return {key:getattr(path.lstat(),key) for key in FIELDS}
def read_pin(path):
    old=identity(path)
    require(stat.S_ISREG(old["st_mode"]),"regular file required: "+str(path))
    sha=hashlib.sha256();blob=hashlib.sha1(b"blob "+str(old["st_size"]).encode()+b"\0")
    size=0;fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        require({k:getattr(os.fstat(fd),k) for k in FIELDS}==old,"opened file differs")
        while True:
            raw=os.read(fd,1<<20)
            if not raw:break
            size+=len(raw);require(size<=old["st_size"],"file grew")
            sha.update(raw);blob.update(raw)
        require(size==old["st_size"] and identity(path)==old
                and {k:getattr(os.fstat(fd),k) for k in FIELDS}==old,"file changed during capture")
    finally:os.close(fd)
    return {"bytes":size,"sha256":sha.hexdigest(),"git_blob":blob.hexdigest(),"physical":old}
def snapshot(root):
    result={}
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();files.sort()
        for name in list(dirs):
            path=Path(parent)/name
            if path.is_symlink():
                dirs.remove(name);files.append(name)
        for name in sorted(files):
            path=Path(parent)/name;rel=str(path.relative_to(root))
            if path.is_symlink():
                result[rel]={"link":os.readlink(path),"physical":identity(path)}
            else:result[rel]=read_pin(path)
    return result
def source_snapshot(root,expected):
    found=[]
    for parent,dirs,files in os.walk(root,followlinks=False):
        if Path(parent)==root:dirs[:]=[d for d in dirs if d!=".git"]
        for d in dirs:require(not (Path(parent)/d).is_symlink(),"source directory alias")
        found.extend(str((Path(parent)/f).relative_to(root)) for f in files)
    require(sorted(found)==sorted(expected),"complete source path set differs")
    result={}
    for name in sorted(expected):
        row=read_pin(root/name)
        mode="100755" if stat.S_IMODE(row["physical"]["st_mode"])==0o755 else "100644"
        require(stat.S_IMODE(row["physical"]["st_mode"]) in (0o644,0o755)
                and row["physical"]["st_nlink"]==1 and mode==expected[name]["mode"],"source custody differs: "+name)
        result[name]={**row,"mode":mode}
    return result
def maps():
    result=set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        part=line.split(None,5)
        if len(part)==6 and part[5].startswith("/"):
            require(not part[5].endswith(" (deleted)"),"deleted mapping")
            result.add(str(Path(part[5]).resolve(strict=True)))
    return sorted(result)
def tree_oid(rows):
    root={}
    for name,row in rows.items():
        node=root;parts=name.split("/")
        for part in parts[:-1]:node=node.setdefault(part,{})
        node[parts[-1]]=(row["mode"],row["git_blob"])
    def build(node):
        values=[]
        for name,value in node.items():
            if isinstance(value,dict):
                values.append((name+"/",b"40000 "+name.encode()+b"\0"+bytes.fromhex(build(value))))
            else:
                values.append((name,value[0].encode()+b" "+name.encode()+b"\0"+bytes.fromhex(value[1])))
        raw=b"".join(data for _,data in sorted(values))
        return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    return build(root)
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);a=p.parse_args()
    data=json.loads(a.input.read_bytes());source=Path(data["source"]);out=Path(data["output"])
    out.mkdir(mode=0o700,exist_ok=False)
    tmp=out/"tmp";tmp.mkdir(mode=0o700)
    report={"schema":"hepta.audit.main4fd-catalog367-component.v1","status":"FAIL","base":data["base"],
            "base_tree":data["base_tree"],"ordered_parents":data["parents"],"scope":data["scope"],
            "budgets":{"writers":180,"source116":180,"generation251":180,"cleanup":3,"whole":570},
            "closure":[],"owners":{}}
    expected={row["path"]:row for row in data["expected_rows"]}
    before=after=frozen=None;git_before=tools_before=inputs_before=None
    keep={}
    try:
        require(data["schema"]=="hepta.audit.main4fd-catalog367-input.v1" and data["ready"] is True,
                "complete explicit main merge input required")
        require(len(expected)==7303 and sum(r["bytes"] for r in expected.values())==296131622,
                "complete pre-writer source domain differs")
        require(Path(data["python"]).resolve()==Path(sys.executable).resolve(),"selected interpreter differs")
        require(tuple(sys.version_info[:3])==tuple(data["python_version"])==(3,14,10),
                "explicit cloud Python3.14.10 required")
        require(Path(sys.prefix)==Path(sys.base_prefix)==Path(data["python_prefix"]),
                "independent complete private Python prefix required")
        require(os.environ["HOME"]==data["home"],"actual HOME changed")
        import jsonschema,z3,ssl,sqlite3,unittest
        require(importlib.metadata.version("jsonschema")=="4.26.0"
                and importlib.metadata.version("z3-solver")=="4.15.4.0"
                and importlib.metadata.version("setuptools")=="78.1.1"
                and importlib.metadata.version("wheel")=="0.46.3",
                "fixed dependencies differ")
        report["python"]={"executable":sys.executable,"version":sys.version,"prefix":sys.prefix,
                          "base_prefix":sys.base_prefix,"packages":{name:importlib.metadata.version(name)
                          for name in ("jsonschema","z3-solver","setuptools","wheel")}}
        inputs_before=snapshot(a.input.parent)
        before=source_snapshot(source,expected)
        require(all(all(before[name][field]==row[field] for field in ("bytes","sha256","git_blob","mode"))
                    for name,row in expected.items()),"complete pre-writer source bytes differ")
        require(tree_oid(before)==data["base_tree"],"pre-writer full source tree differs")
        git_command=[data["git"],"-C",str(source),"cat-file","commit",data["base"]]
        git_raw=subprocess.run(git_command,stdin=subprocess.DEVNULL,capture_output=True,check=False,timeout=20)
        create(out/"SOURCE_COMMIT.raw",git_raw.stdout);create(out/"SOURCE_COMMIT.stderr",git_raw.stderr)
        require(git_raw.returncode==0 and git_raw.stderr==b""
                and pin(git_raw.stdout)==data["raw_commit_pin"],"actual source commit bytes differ")
        header=git_raw.stdout.split(b"\n\n",1)[0].splitlines()
        require([line[7:].decode() for line in header if line.startswith(b"parent ")]==data["parents"]
                and header[0]==("tree "+data["base_tree"]).encode(),"ordered source parents/tree differ")
        require((source/".git/HEAD").read_text().strip()==data["base"],"actual detached source HEAD differs")
        sys.path.insert(0,str(source))
        from tools import hia_selfhost_process_owner as owner
        require(pin(Path(owner.__file__).read_bytes())==data["owner"],"original180 owner differs")
        git_before=snapshot(source/".git")
        require(not (source/".git/objects/info/alternates").exists(),"shared object alternate forbidden")
        transport=json.loads((a.input.parent/"PYTHON_TRANSPORT_REPORT.json").read_bytes())
        copied=json.loads((a.input.parent/"PYTHON_PRIVATE_FILES.json").read_bytes())
        require(transport["status"]=="PASS_PRIVATE_PYTHON_RELOCATION"
                and transport["destination"]==sys.prefix and not transport["closure"],
                "actual private transport did not pass")
        tools_before={str(Path(sys.prefix)):snapshot(Path(sys.prefix))}
        private=tools_before[str(Path(sys.prefix))]
        require(set(private)==set(copied),"complete transported private prefix domain differs")
        for name,row in copied.items():
            actual=private[name]
            require(actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"]
                    and actual["physical"]==row["native9"],"complete transported tool changed: "+name)
        external=set(maps())|{str(Path(data["git"]).resolve(strict=True))}
        tools_before["external"]={name:read_pin(Path(name)) for name in sorted(external)
                                  if not Path(name).is_relative_to(Path(sys.prefix))}
        report["initial_parent_mappings"]=maps()
        create(out/"SOURCE_BEFORE.json",wire(before));create(out/"GIT_BEFORE.json",wire(git_before))
        create(out/"TOOLS_BEFORE.json",wire(tools_before))
        keep={name:(source/name).read_bytes() for name in data["allowed_changes"]}
        env={"HOME":data["home"],"PATH":str(Path(sys.prefix)/"bin")+":/usr/bin:/bin",
             "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","PYTHONPATH":str(source),
             "PYTHONDONTWRITEBYTECODE":"1","TMPDIR":str(tmp),"GIT_OPTIONAL_LOCKS":"0"}
        for stage in ("writers","source116","generation251"):
            require(time.monotonic_ns()-START<387_000_000_000,
                    "whole570 has less than the original180 plus cleanup3 remaining")
            if frozen is not None:
                require(source_snapshot(source,expected)==frozen,"source changed before original gate")
            folder=out/stage;folder.mkdir(mode=0o700)
            command=[sys.executable,"-I","-B",str(a.input.parent/"CHILD.py"),"--stage",stage,
                     "--source",str(source),"--output",str(folder),"--input",str(a.input)]
            returned=owner.run_owned(command,cwd=source,env=env,stdout_path=folder/"OWNER.stdout",
                stderr_path=folder/"OWNER.stderr",receipt_path=folder/"OWNER.json",
                qualification_seconds=180,cleanup_seconds=3)
            create(folder/"RETURNED.json",wire(returned));report["owners"][stage]=returned
            require(returned.get("status")=="OWNED_PROCESS_COMPLETED" and returned.get("returncode")==0
                    and returned.get("supervisor_returncode")==0 and returned.get("timed_out") is False
                    and returned.get("exit_observed_before_deadline") is True
                    and returned.get("cleanup",{}).get("complete") is True
                    and returned.get("cleanup",{}).get("observed_echild") is True,
                    "original "+stage+" owner failed")
            child=json.loads((folder/"REPORT.json").read_bytes())
            require(child["status"]=="PASS","original "+stage+" child failed")
            report[stage]=child
            if stage=="writers":
                frozen=source_snapshot(source,expected)
                for name in expected:
                    if name not in keep:
                        require(frozen[name]==before[name],"writer changed unrelated source: "+name)
                create(out/"SOURCE_FROZEN.json",wire(frozen))
                report["writer_changes"]=[name for name in expected
                    if (before[name]["sha256"],before[name]["mode"])!=(frozen[name]["sha256"],frozen[name]["mode"])]
                require(set(report["writer_changes"])<=set(data["allowed_changes"]),
                        "writer changed bytes outside the explicit seven-output domain")
            else:
                require(source_snapshot(source,expected)==frozen,"source changed during original gate")
        after=source_snapshot(source,expected);require(after==frozen,"source changed during original controls")
        report["status"]="PASS"
    except BaseException as error:
        report["error"]={"type":type(error).__name__,"message":str(error)}
        create(out/"ERROR.txt",traceback.format_exc().encode())
    finally:
        if before is not None:
            try:
                after=source_snapshot(source,expected)
                if frozen is not None:
                    require(after==frozen,"frozen source closure differs")
                create(out/"SOURCE_AFTER.json",wire(after))
            except BaseException as error:
                report["closure"].append("source: "+repr(error))
        if git_before is not None:
            try:
                now=snapshot(source/".git");create(out/"GIT_AFTER.json",wire(now))
                require(now==git_before,"Git source identity changed")
            except BaseException as error:
                report["closure"].append("Git: "+repr(error))
        if tools_before is not None:
            try:
                now={str(Path(sys.prefix)):snapshot(Path(sys.prefix)),
                     "external":{name:read_pin(Path(name)) for name in tools_before["external"]}}
                create(out/"TOOLS_AFTER.json",wire(now))
                require(now==tools_before,"complete tool closure differs")
                known=set(tools_before["external"])
                known.update(str(Path(sys.prefix)/name) for name in tools_before[str(Path(sys.prefix))])
                require(set(maps())<=known,"new unbound parent mapping")
                report["parent_mappings"]=maps()
            except BaseException as error:
                report["closure"].append("tools: "+repr(error))
        if inputs_before is not None:
            try:
                require(snapshot(a.input.parent)==inputs_before,"complete input closure differs")
            except BaseException as error:
                report["closure"].append("inputs: "+repr(error))
        if before is not None and after is not None:
            try:
                logical=[{"path":name,"mode":row["mode"],"bytes":row["bytes"],
                          "sha256":row["sha256"],"git_blob":row["git_blob"]}
                         for name,row in sorted(after.items())]
                create(out/"FINAL_SOURCE_ROWS.json",wire(logical))
                changed=[name for name in after
                         if (before[name]["sha256"],before[name]["mode"])!=(after[name]["sha256"],after[name]["mode"])]
                delta=[]
                with zipfile.ZipFile(out/"PUBLICATION_PAYLOAD.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
                    for name in changed:
                        require(name in keep,"unexpected source change outside allowed domain: "+name)
                        old=keep[name];new=(source/name).read_bytes()
                        require(pin(new)["sha256"]==after[name]["sha256"],"changed bytes drifted after closure")
                        archive.writestr("before/"+name,old);archive.writestr("after/"+name,new)
                        delta.append({"path":name,"mode":after[name]["mode"],"before":pin(old),"after":pin(new)})
                create(out/"PUBLICATION_FILES.json",wire(delta))
                report["source_result"]={"tree":tree_oid(after),"files":len(logical),
                    "bytes":sum(row["bytes"] for row in logical),
                    "rows":pin((out/"FINAL_SOURCE_ROWS.json").read_bytes()),
                    "delta":pin((out/"PUBLICATION_FILES.json").read_bytes()),
                    "payload":pin((out/"PUBLICATION_PAYLOAD.zip").read_bytes()),
                    "changed":changed,"ordinary_commit":None}
            except BaseException as error:
                report["closure"].append("publication: "+repr(error))
                create(out/"PUBLICATION_ERROR.txt",traceback.format_exc().encode())
        report["elapsed_ns"]=time.monotonic_ns()-START
        if report["elapsed_ns"]>=570_000_000_000:
            report["closure"].append("whole570 exceeded before archive")
        if report["closure"]:
            report["status"]="FAIL"
        report["status_scope"]="original stages and custody before final archive publication"
        create(out/"REPORT.json",wire(report))
        members=[]
        for path in sorted(out.rglob("*")):
            if path.is_file() and not path.is_relative_to(tmp):
                members.append({"path":str(path.relative_to(out)),**pin(path.read_bytes())})
        create(out/"MEMBERS.json",wire(members))
        with zipfile.ZipFile(out/"ORIGINALS.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
            for row in members:
                archive.write(out/row["path"],row["path"])
            archive.write(out/"MEMBERS.json","MEMBERS.json")
        raw=(out/"ORIGINALS.zip").read_bytes()
        final_elapsed=time.monotonic_ns()-START
        final_closure=list(report["closure"])
        if final_elapsed>=570_000_000_000:
            final_closure.append("whole570 exceeded including complete archive readback")
        final={"report":pin((out/"REPORT.json").read_bytes()),"archive":pin(raw),
               "path":str(out/"ORIGINALS.zip"),
               "status":"PASS" if report["status"]=="PASS" and not final_closure else "FAIL",
               "whole_ns":final_elapsed,"closure":final_closure,"source_result":report.get("source_result"),
               "error":report.get("error")}
        create(out/"FINAL.json",wire(final))
        final_read=(out/"FINAL.json").read_bytes()
        require(json.loads(final_read)==final,"final complete readback differs")
        completed=time.monotonic_ns()-START
        if completed>=570_000_000_000 and final["status"]=="PASS":
            final["status"]="FAIL";final["whole_ns"]=completed
            final["closure"].append("whole570 exceeded during final record readback")
            with (out/"FINAL.json").open("wb") as stream:
                stream.write(wire(final));stream.flush();os.fsync(stream.fileno())
        print(json.dumps(final,sort_keys=True),flush=True)
    return 0 if final["status"]=="PASS" else 1
if __name__=="__main__":
    raise SystemExit(main())
