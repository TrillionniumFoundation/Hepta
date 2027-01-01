#!/usr/bin/env python3
"""Prepare one new task-owned Git checkout for the unchanged 64-MiB reader.

This is a separate metadata transport: original 180/+3 owner, outer 240.
Only oversized ordinary pack representations may be repacked. All tracked
source bytes/native identities, HEAD/tree/parents/refs and every actual Git
object's complete bytes must remain equal. It does not execute project code.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback

BUNDLE=Path(__file__).resolve().parent
SCHEMA="hepta.audit.bounded-checkout-git-transport.v1"
SCHEMA_V2="hepta.audit.bounded-checkout-git-transport.v2"
DRIVER_SHA="9a4cb1bdeb9980760483d88872e584001c112f9b914e199dc8446d0c11f3a651"
OWNER_SHA="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
OWNER_SCHEMA="hepta.hia.selfhost-process-owner.v1"
SECONDS,CLEANUP,WHOLE=180,3,240
LIMIT=64<<20
TRANSPORT_PACK_LIMIT=512<<20
OBJECT_TOTAL_LIMIT=4<<30
SCOPE={"metadata_only":True,"project_executions":0,"cargo_commands":0,
       "source19_qualification_inherited":False,"final_runtime_tuple":None}
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid",
        "st_size","st_mtime_ns","st_ctime_ns")

def require(ok,message):
    if not ok: raise ValueError(message)

def initial(path,digest):
    before=path.lstat()
    require(path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
            and before.st_nlink==1 and before.st_uid in (0,os.geteuid())
            and not stat.S_IMODE(before.st_mode)&0o7022,"ordinary implementation required")
    raw=path.read_bytes()
    require(tuple(getattr(before,k) for k in FIELDS)==tuple(getattr(path.lstat(),k) for k in FIELDS)
            and len(raw)==before.st_size and hashlib.sha256(raw).hexdigest()==digest,
            "complete implementation differs")
    return raw

def load_module(path,raw,name):
    require(name not in sys.modules,"fresh private metadata module required")
    value=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path))
    sys.modules[name]=value
    try: exec(compile(raw,str(path),"exec",dont_inherit=True),value.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return value

d=load_module(BUNDLE/"DRIVER.py",initial(BUNDLE/"DRIVER.py",DRIVER_SHA),"_git_transport_driver")


def driver_plan_schema(schema):
    if schema==SCHEMA:return d.SCHEMA
    require(schema==SCHEMA_V2,"explicit supported Git transport schema required")
    return d.PLAN_SCHEMA_V3

def checked_expected(expected,schema):
    driver_plan_schema(schema)
    parent_field="parent" if schema==SCHEMA else "parents"
    d.exact(expected,{"head","tree",parent_field},"closed selected Git identity required")
    require(all(d.hex_value(expected[name],40) for name in ("head","tree")),
            "explicit complete head and tree required")
    if schema==SCHEMA:
        require(d.hex_value(expected["parent"],40) and expected["head"]!=expected["parent"],
                "explicit sole parent required")
        return [expected["parent"]]
    parents=expected["parents"]
    require(type(parents) is list and bool(parents)
            and all(d.hex_value(parent,40) for parent in parents)
            and len(set(parents))==len(parents) and expected["head"] not in parents,
            "explicit nonempty unique ordered parents required")
    return list(parents)

def expected_from_args(args):
    driver_plan_schema(args.schema)
    expected={"head":args.expected_head,"tree":args.expected_tree}
    if args.schema==SCHEMA:
        require(args.expected_parent is not None and args.expected_parents_json is None,
                "v1 requires only the explicit sole-parent argument")
        expected["parent"]=args.expected_parent
    else:
        require(args.expected_parent is None and args.expected_parents_json is not None,
                "v2 requires only the explicit ordered-parents JSON argument")
        expected["parents"]=d.document(args.expected_parents_json.encode("utf-8"))
    checked_expected(expected,args.schema)
    return expected

def checkout_expected(expected,schema,source):
    checked_expected(expected,schema)
    result=dict(expected)
    if schema==SCHEMA_V2:result["parents"]=list(expected["parents"])
    result.update(files=len(source["files"]),bytes=sum(row["bytes"] for row in source["files"].values()))
    d.checked_core_identity(result,driver_plan_schema(schema))
    return result

def stream_file(path,maximum):
    path=d.canonical(path)
    before=d.native9(path.lstat())
    require(stat.S_ISREG(before["st_mode"]) and before["st_nlink"]==1
            and before["st_uid"] in (0,os.geteuid())
            and not stat.S_IMODE(before["st_mode"])&0o7022,
            "ordinary physical input required: "+str(path)+" "+repr(before))
    require(0<=before["st_size"]<=maximum,
            "explicit transport file bound exceeded: "+str(path)+" "+repr(before))
    digest=hashlib.sha256();total=0
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        require(d.native9(os.fstat(fd))==before,"opened transport identity differs")
        while True:
            raw=os.read(fd,1<<20)
            if not raw:break
            total+=len(raw)
            require(total<=maximum,"transport file grew")
            digest.update(raw)
        require(d.native9(os.fstat(fd))==before,"transport FD changed")
    finally:os.close(fd)
    require(d.native9(path.lstat())==before and total==before["st_size"],"complete transport input changed")
    return {"path":str(path),"bytes":total,"sha256":digest.hexdigest(),"native9":before}

def git_snapshot(root,*,allow_oversized_pack):
    root=d.canonical(root)
    require(root.name==".git" and root.is_dir() and not root.is_symlink(),"ordinary private Git directory required")
    files,dirs,total={},{},0
    for current,names,leaves in os.walk(root,followlinks=False):
        here=Path(current);before=d.native9(here.lstat())
        require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] in (0,os.geteuid())
                and not stat.S_IMODE(before["st_mode"])&0o7022,"ordinary Git directory required")
        dirs[here.relative_to(root).as_posix()]=before
        names.sort();leaves.sort()
        for name in names:
            path=here/name
            require(not path.is_symlink() and path.is_dir(),"Git directory alias refused")
        for name in leaves:
            path=here/name;relative=path.relative_to(root).as_posix()
            require(relative not in ("commondir","gitdir","objects/info/alternates",
                    "objects/info/http-alternates") and not relative.startswith("refs/replace/")
                    and not relative.endswith((".promisor",".keep")),
                    "external, replacement, promisor or kept Git authority refused: "+relative)
            packed=re.fullmatch(r"objects/pack/pack-[0-9a-f]{40}\.pack",relative) is not None
            maximum=TRANSPORT_PACK_LIMIT if allow_oversized_pack and packed else LIMIT
            row=stream_file(path,maximum)
            total+=row["bytes"]
            require(total<=d.TOTAL_LIMIT and len(files)<d.FILES_LIMIT,"complete Git domain bound exceeded")
            files[relative]=row
        require(d.native9(here.lstat())==before,"Git membership changed during complete read")
    return {"root":str(root),"files":files,"directories":dirs,"total_bytes":total}

def immutable_git(before,after):
    old={k:v for k,v in before["files"].items() if not k.startswith("objects/")}
    new={k:v for k,v in after["files"].items() if not k.startswith("objects/")}
    require(d.same(old,new),"Git files outside the explicit object representation changed")
    old_dirs={k:v for k,v in before["directories"].items() if k!="." and k!="objects" and not k.startswith("objects/")}
    new_dirs={k:v for k,v in after["directories"].items() if k!="." and k!="objects" and not k.startswith("objects/")}
    require(d.same(old_dirs,new_dirs),"Git directories outside object representation changed")
    keys=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid")
    require(all(before["directories"]["."][k]==after["directories"]["."][k] for k in keys),
            "Git root physical identity changed")

def run_git(root,arguments,label,output,scratch,env,deadline,held,*,limit=30,large=False):
    d.check_time(deadline,5)
    maximum=min(float(limit),(deadline-time.monotonic_ns())/1e9-5)
    require(maximum>0,"metadata command has no remaining original budget")
    executable=Path("/usr/bin/git").resolve(strict=True)
    held.read(executable)
    argv=[str(executable),"--no-replace-objects","-c","gc.auto=0",
          "-c","maintenance.auto=false","-c","core.fsmonitor=false",
          "-C",str(root),*arguments]
    folder=d.new_directory(output/label)
    stdout=(scratch/(label+".stdout")) if large else folder/"stdout.bin"
    stderr=folder/"stderr.bin"
    started=time.monotonic_ns();code=None;timed_out=False;error=None
    with stdout.open("xb") as out,stderr.open("xb") as err:
        try:
            completed=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                                     cwd=root,env=env,timeout=maximum,check=False,close_fds=True)
            code=completed.returncode
        except subprocess.TimeoutExpired as failure:
            timed_out=True;error=repr(failure)
        finally:
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
    stdout_ref=stream_file(stdout,OBJECT_TOTAL_LIMIT if large else LIMIT)
    stderr_ref=stream_file(stderr,LIMIT)
    result={"argv":argv,"cwd":str(root),"environment":dict(env),"started_ns":started,
            "finished_ns":time.monotonic_ns(),"maximum_seconds":maximum,
            "returncode":code,"timed_out":timed_out,"error":error,
            "stdout":stdout_ref,"stderr":stderr_ref,"large_stdout_outside_evidence":large}
    d.new_file(folder/"REPORT.json",d.wire(result))
    require(code==0 and not timed_out and result["finished_ns"]<deadline,
            "actual bounded Git command failed: "+label)
    require(held.read(stderr)==b"","Git metadata command emitted an error: "+label)
    return stdout_ref,result

def object_catalog(path,held):
    raw=held.read(path);objects={};stream_bytes=0;last=""
    for line in raw.splitlines(keepends=True):
        match=re.fullmatch(rb"([0-9a-f]{40}) (blob|tree|commit|tag) ([0-9]+)\n",line)
        require(match is not None,"canonical complete object inventory required")
        oid=match.group(1).decode("ascii");kind=match.group(2).decode("ascii");size=int(match.group(3))
        require(oid>last and len(objects)<d.FILES_LIMIT and size<=TRANSPORT_PACK_LIMIT,
                "ordered bounded object inventory required")
        objects[oid]={"type":kind,"bytes":size};last=oid
        stream_bytes+=len(line)+size+1
        require(stream_bytes<=OBJECT_TOTAL_LIMIT,"complete object content stream exceeds transport bound")
    require(objects,"nonempty actual object inventory required")
    return {"objects":objects,"expected_stream_bytes":stream_bytes}

def require_catalog(contents,catalog):
    require(contents["stream_bytes"]==catalog["expected_stream_bytes"]
            and d.same({k:{"type":v["type"],"bytes":v["bytes"]} for k,v in contents["objects"].items()},
                       catalog["objects"]),"complete object inventory/content relation differs")

def strict_git_relation(snapshot,physical):
    projection={"root":snapshot["root"],"directories":snapshot["directories"],
                "total_bytes":snapshot["total_bytes"],
                "files":{k:{field:v[field] for field in ("path","bytes","sha256","native9")}
                         for k,v in snapshot["files"].items()}}
    require(d.same(projection,physical),"strict current physical Git snapshot differs from complete transport")

def object_stream(path,expected):
    require(d.same(stream_file(path,OBJECT_TOTAL_LIMIT),expected),"full raw object stream changed")
    objects={};overall=hashlib.sha256();total=0;last=""
    with path.open("rb") as stream:
        while True:
            line=stream.readline(256)
            if not line:break
            require(len(line)<256 and line.endswith(b"\n"),"bounded Git object header required")
            match=re.fullmatch(rb"([0-9a-f]{40}) (blob|tree|commit|tag) ([0-9]+)\n",line)
            require(match is not None,"complete canonical Git object header required")
            oid=match.group(1).decode("ascii");kind=match.group(2).decode("ascii");size=int(match.group(3))
            require(oid>last and len(objects)<d.FILES_LIMIT and size<=TRANSPORT_PACK_LIMIT,
                    "unique ordered bounded Git object required")
            last=oid;logical=hashlib.sha256();git_hash=hashlib.sha1()
            git_hash.update(kind.encode()+b" "+str(size).encode()+b"\0")
            overall.update(line);total+=len(line);remaining=size
            while remaining:
                raw=stream.read(min(1<<20,remaining))
                require(raw,"truncated complete Git object")
                remaining-=len(raw);logical.update(raw);git_hash.update(raw);overall.update(raw);total+=len(raw)
                require(total<=OBJECT_TOTAL_LIMIT,"all object contents bound exceeded")
            ending=stream.read(1)
            require(ending==b"\n" and git_hash.hexdigest()==oid,"original Git object bytes or framing differs")
            overall.update(ending);total+=1
            objects[oid]={"type":kind,"bytes":size,"sha256":logical.hexdigest()}
    require(total==expected["bytes"] and overall.hexdigest()==expected["sha256"]
            and d.same(stream_file(path,OBJECT_TOTAL_LIMIT),expected),"full object stream readback differs")
    return {"objects":objects,"stream_bytes":total,"stream_sha256":overall.hexdigest(),
            "count":len(objects),"object_bytes":sum(x["bytes"] for x in objects.values())}

def identity_before(root,expected,source,output,scratch,env,deadline,held,*,schema=SCHEMA):
    expected_parents=checked_expected(expected,schema)
    require(held.read(root/".git"/"HEAD")== (expected["head"]+"\n").encode(),"detached exact HEAD required")
    commit_ref,_=run_git(root,["cat-file","commit","HEAD"],"raw-commit",output,scratch,env,deadline,held)
    commit=held.read(Path(commit_ref["path"]))
    require(hashlib.sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==expected["head"],
            "raw commit does not bind selected head")
    header=commit.split(b"\n\n",1)[0].splitlines()
    tree=header[0][5:].decode("ascii") if header and header[0].startswith(b"tree ") else ""
    parents=[x[7:].decode("ascii") for x in header if x.startswith(b"parent ")]
    require(tree==expected["tree"] and parents==expected_parents,"selected tree or complete ordered parents differ")
    listing_ref,_=run_git(root,["ls-tree","-r","-z","--full-tree","HEAD"],"tree",output,scratch,env,deadline,held)
    listing=held.read(Path(listing_ref["path"]));rows={}
    for record in listing.split(b"\0"):
        if not record:continue
        metadata,name=record.split(b"\t",1);mode,kind,blob=metadata.decode("ascii").split(" ")
        relative=d.relative(name.decode("ascii"))
        require(relative not in rows and mode in ("100644","100755") and kind=="blob",
                "complete ordinary tracked source required")
        observed=source["files"].get(relative)
        require(observed is not None and observed["blob"]==blob
                and observed["native9"]["st_uid"]==os.geteuid()
                and stat.S_IMODE(observed["native9"]["st_mode"])==(int(mode,8)&0o777),
                "complete tracked source bytes/mode differ: "+relative)
        rows[relative]={"mode":mode,"blob":blob,"bytes":observed["bytes"],"sha256":observed["sha256"]}
    require(set(rows)==set(source["files"]),"source has extra or missing files")
    refs_ref,_=run_git(root,["for-each-ref","--format=%(refname) %(objectname)"],"refs",output,scratch,env,deadline,held)
    return {"head":expected["head"],"tree":tree,"parents":parents,"raw_commit":commit_ref,
            "listing":listing_ref,"refs":refs_ref,"source_rows":d.new_file(output/"SOURCE_ROWS.json",d.wire(rows))}

def child_command(input_path,output,request,*,schema=SCHEMA):
    driver_plan_schema(schema)
    argv=[str(Path(sys.executable).resolve(strict=True)),"-I","-B",str(BUNDLE/"TRANSPORT_GIT.py"),
          "--child","--input",str(input_path),"--output",str(output),"--owner-request",str(request)]
    if schema==SCHEMA_V2:argv.extend(("--schema",schema))
    return argv

def terminal(output,report,held,deadline,status):
    report["finished_ns"]=time.monotonic_ns()
    if deadline is None or report["finished_ns"]>=deadline:report["closure"].append({"deadline":"absent or exceeded"})
    if report["closure"]:report["status"]="FAIL"
    d.new_file(output/"CAPTURED_INPUTS.json",d.wire(held.records))
    if deadline is None or time.monotonic_ns()>=deadline:
        report["status"]="FAIL";report["closure"].append({"publication":"deadline exceeded"})
    reference=d.new_file(output/"REPORT.json",d.wire(report))
    print(d.wire({"schema":report["schema"],"status":report["status"],"report":reference}).decode(),end="",flush=True)
    return 0 if report["status"]==status and time.monotonic_ns()<deadline else 1

def child(args):
    held=d.Held();created=False;deadline=None
    source_before=git_before=git_after=after_identity=data=None
    report={"schema":args.schema,"status":"FAIL","error":None,"closure":[],
            "actual_pid":os.getpid(),"actual_parent_pid":os.getppid(),**SCOPE}
    try:
        os.umask(0o077);output=d.new_directory(args.output);created=True
        raw=held.read(d.canonical(args.input));data=d.document(raw)
        d.exact(data,{"schema","root","expected","environment","scratch","outer_pid",
                      "implementation","git_executable","python"},"complete Git transport input required")
        require(data["schema"]==args.schema and held.pinned(data["implementation"])==held.read(BUNDLE/"TRANSPORT_GIT.py"),
                "actual metadata implementation or explicit schema differs")
        checked_expected(data["expected"],args.schema)
        root=d.canonical(data["root"]);scratch=d.new_directory(Path(data["scratch"]))
        require(not root.is_relative_to(output) and not output.is_relative_to(root)
                and not scratch.is_relative_to(root) and not root.is_relative_to(scratch)
                and not scratch.is_relative_to(output) and not output.is_relative_to(scratch),
                "independent new checkout, metadata and scratch domains required")
        require(d.digest(held.read(BUNDLE/"ORIGINAL_OWNER.py"))==OWNER_SHA,"original 180 owner differs")
        request_raw=held.read(d.canonical(args.owner_request));request=d.document(request_raw)
        d.exact(request,{"schema","command","cwd","env","stdout_path","stderr_path","receipt_path",
            "parent_pid","started_ns","deadline_ns","qualification_seconds","cleanup_seconds",
            "implementation_sha256"},"complete original owner request required")
        require(request["schema"]==OWNER_SCHEMA and request["command"]==child_command(args.input,output,args.owner_request,schema=args.schema)
                and request["cwd"]==str(root) and d.same(request["env"],data["environment"])
                and request["parent_pid"]==data["outer_pid"] and request["implementation_sha256"]==OWNER_SHA
                and request["qualification_seconds"]==SECONDS and request["cleanup_seconds"]==CLEANUP
                and request["deadline_ns"]==request["started_ns"]+SECONDS*1_000_000_000
                and 0<request["started_ns"]<=time.monotonic_ns()
                and request["receipt_path"]==str(args.owner_request).removesuffix(".request.json")
                and request["stdout_path"]==str(args.owner_request.parent/"stdout.bin")
                and request["stderr_path"]==str(args.owner_request.parent/"stderr.bin")
                and os.getppid()>0 and os.getppid()!=request["parent_pid"],"actual owner request differs")
        deadline=request["deadline_ns"]
        require(sys.flags.isolated==1 and sys.dont_write_bytecode
                and all(os.environ.get(k)==v for k,v in data["environment"].items()),"actual metadata environment differs")
        require(held.pinned(data["python"],512<<20)==held.read(Path(sys.executable).resolve(strict=True),512<<20),
                "actual private Python differs")
        require(held.pinned(data["git_executable"])==held.read(Path("/usr/bin/git").resolve(strict=True)),
                "actual Git executable differs")
        report.update(input=d.pin(raw,args.input),owner_request=d.pin(request_raw,args.owner_request),
                      root=str(root),expected=data["expected"],deadline_ns=deadline,
                      started_ns=time.monotonic_ns(),scratch=str(scratch))
        source_before=d.tree_snapshot(root,held,skip_git=True)
        report["source_before"]=d.new_file(output/"SOURCE_BEFORE.json",d.wire(source_before))
        git_before=git_snapshot(root/".git",allow_oversized_pack=True)
        report["git_before"]=d.new_file(output/"GIT_BEFORE.json",d.wire(git_before))
        large={k:v for k,v in git_before["files"].items() if v["bytes"]>LIMIT}
        require(all(re.fullmatch(r"objects/pack/pack-[0-9a-f]{40}\.pack",k) for k in large),
                "only oversized pack representations may be repaired")
        report["oversized_packs"]=large
        before=d.new_directory(output/"before")
        identity=identity_before(root,data["expected"],source_before,before,scratch,data["environment"],deadline,held,schema=args.schema)
        report["logical_identity_before"]=identity
        inventory_ref,_=run_git(root,["cat-file","--batch-all-objects","--batch-check"],"object-inventory",
                                output,scratch,data["environment"],deadline,held)
        catalog=object_catalog(Path(inventory_ref["path"]),held)
        report["object_inventory"]=inventory_ref
        available=os.statvfs(scratch)
        free_bytes=available.f_bavail*available.f_frsize
        pack_bytes=sum(row["bytes"] for name,row in git_before["files"].items() if name.endswith(".pack"))
        required_bytes=2*catalog["expected_stream_bytes"]+pack_bytes+(256<<20)
        report["scratch_capacity"]={"available_bytes":free_bytes,"required_bytes":required_bytes,
                                   "observed_only":True,"quota_not_inferred":True}
        require(free_bytes>=required_bytes,"explicit object-stream/repack scratch capacity unavailable")
        objects_before_ref,_=run_git(root,["cat-file","--batch-all-objects","--batch"],"objects-before",
                                    output,scratch,data["environment"],deadline,held,large=True)
        objects_before=object_stream(Path(objects_before_ref["path"]),objects_before_ref)
        require_catalog(objects_before,catalog)
        report["objects_before"]=d.new_file(output/"OBJECTS_BEFORE.json",d.wire(objects_before))
        report["raw_objects_before"]=objects_before_ref
        require(d.same(git_snapshot(root/".git",allow_oversized_pack=True),git_before),
                "original Git physical inputs changed before explicit repack")
        report["repack_performed"]=bool(large)
        if large:
            d.check_time(deadline,45)
            _,operation=run_git(root,["repack","-a","-d","-n","--keep-unreachable",
                "--max-pack-size=32m","--no-write-bitmap-index"],"repack",output,scratch,
                data["environment"],deadline,held,limit=90)
            report["repack_command"]=operation
        git_after=git_snapshot(root/".git",allow_oversized_pack=False)
        report["git_after"]=d.new_file(output/"GIT_AFTER.json",d.wire(git_after))
        immutable_git(git_before,git_after)
        objects_after_ref,_=run_git(root,["cat-file","--batch-all-objects","--batch"],"objects-after",
                                   output,scratch,data["environment"],deadline,held,large=True)
        objects_after=object_stream(Path(objects_after_ref["path"]),objects_after_ref)
        require_catalog(objects_after,catalog)
        report["objects_after"]=d.new_file(output/"OBJECTS_AFTER.json",d.wire(objects_after))
        report["raw_objects_after"]=objects_after_ref
        require(d.same(objects_before,objects_after),"complete actual Git object contents changed")
        refs_ref,_=run_git(root,["for-each-ref","--format=%(refname) %(objectname)"],"refs-after",
                          output,scratch,data["environment"],deadline,held)
        require(held.pinned(d.raw_pin(refs_ref))==held.pinned(d.raw_pin(identity["refs"])),
                "complete actual ref content changed")
        source_after=d.tree_snapshot(root,held,skip_git=True)
        require(d.same(source_before,source_after),"complete tracked source bytes/native identities changed")
        report["source_after"]=d.new_file(output/"SOURCE_AFTER.json",d.wire(source_after))
        after_identity=d.selected_checkout(root,checkout_expected(data["expected"],args.schema,source_after),
            d.new_directory(output/"strict-after"),data["environment"],held,
            plan_schema=driver_plan_schema(args.schema))
        report["strict_identity_after"]=after_identity
        strict_git_relation(d.document(held.pinned(after_identity["snapshot"]))["git"],git_after)
        require(held.pinned(after_identity["raw_commit"])==held.pinned(d.raw_pin(identity["raw_commit"]))
                and held.pinned(after_identity["source_rows"])==held.pinned(identity["source_rows"]),
                "strict current head/tree/parents/tracked rows differ")
        report.update(object_count=objects_before["count"],object_bytes=objects_before["object_bytes"],
                      physical_representation_only=True,all_original_guard_limits_preserved=True,
                      raw_object_streams_retained_outside_evidence=True,
                      status="PASS_BOUNDED_GIT_PHYSICAL_PREPARATION")
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc())
    finally:
        if source_before is not None:
            try: require(d.same(d.tree_snapshot(Path(data["root"]),held,skip_git=True),source_before),
                         "source changed in final metadata observation")
            except BaseException as error:report["closure"].append({"tracked_source":repr(error)})
        if git_after is not None:
            try:require(d.same(git_snapshot(Path(data["root"])/".git",allow_oversized_pack=False),git_after),
                        "complete Git representation changed after object verification")
            except BaseException as error:report["closure"].append({"physical_Git_after":repr(error)})
        if after_identity is not None:
            try:d.check_snapshot(Path(data["root"]),held,d.document(held.pinned(after_identity["snapshot"])))
            except BaseException as error:report["closure"].append({"strict_Git_after":repr(error)})
        try:held.close()
        except BaseException as error:report["closure"].append({"held":repr(error)})
    if created:return terminal(output,report,held,deadline,"PASS_BOUNDED_GIT_PHYSICAL_PREPARATION")
    print(d.wire(report).decode(),end="",flush=True)
    return 1

def admit(path,root,expected,identity,held,*,schema=SCHEMA):
    checked_expected(expected,schema)
    path=d.canonical(path);raw=held.read(path);report=d.document(raw)
    require(report["schema"]==schema and report["status"]=="PASS_BOUNDED_GIT_TRANSPORT"
            and report["error"] is None and report["closure"]==[]
            and report["root"]==str(root) and d.same(report["expected"],expected)
            and all(d.same(report[k],v) for k,v in SCOPE.items())
            and report["whole_seconds"]==WHOLE and report["owner_seconds"]==SECONDS
            and report["cleanup_seconds"]==CLEANUP
            and report["started_ns"]<report["finished_ns"]<report["started_ns"]+WHOLE*1_000_000_000,
            "complete successful Git metadata transport required")
    input_raw=held.pinned(report["input"]);data=d.document(input_raw)
    d.exact(data,{"schema","root","expected","environment","scratch","outer_pid",
                 "implementation","git_executable","python"},"complete Git transport input required")
    require(data["schema"]==schema and data["root"]==str(root) and d.same(data["expected"],expected)
            and data["outer_pid"]==report["actual_pid"]
            and held.pinned(data["implementation"])==held.read(BUNDLE/"TRANSPORT_GIT.py"),
            "actual original metadata input or implementation differs")
    files=report["owner_files"];returned=d.document(held.pinned(report["returned"]))
    request_raw=held.pinned(files["request"]);receipt_raw=held.pinned(files["receipt_path"])
    require(report["command"]==child_command(Path(report["input"]["path"]),
            Path(report["child_report"]["path"]).parent,Path(files["request"]["path"]),schema=schema),
            "exact versioned original metadata child command differs")
    paths={k:files[k]["path"] for k in ("stdout_path","stderr_path","receipt_path")}
    request,receipt=d.validate_completed_owner(returned,request_raw,receipt_raw,
        schema=OWNER_SCHEMA,seconds=SECONDS,command=report["command"],cwd=root,
        environment=data["environment"],paths=paths,implementation=OWNER_SHA,parent_pid=data["outer_pid"])
    require(report["started_ns"]<request["started_ns"]
            and request["deadline_ns"]+CLEANUP*1_000_000_000<report["started_ns"]+WHOLE*1_000_000_000,
            "original metadata owner exceeds independent outer transport")
    child_raw=held.pinned(report["child_report"]);child_report=d.document(child_raw)
    require(child_report["schema"]==schema and child_report["status"]=="PASS_BOUNDED_GIT_PHYSICAL_PREPARATION"
            and child_report["error"] is None and child_report["closure"]==[]
            and child_report["actual_pid"]==receipt["qualification_pid"]
            and child_report["actual_parent_pid"]==receipt["supervisor_pid"]
            and child_report["deadline_ns"]==request["deadline_ns"]
            and request["started_ns"]<child_report["finished_ns"]<request["deadline_ns"]
            and d.same(child_report["input"],report["input"])
            and d.same(child_report["owner_request"],files["request"]),
            "historical metadata child/owner relation differs")
    require(held.pinned(files["stderr_path"])==b""
            and held.pinned(files["stdout_path"])==d.wire({"schema":schema,
                "status":child_report["status"],"report":report["child_report"]}),
            "complete metadata child streams differ")
    for ref in files.values():held.pinned(ref)
    original=d.document(held.pinned(child_report["source_before"]))
    source_after=d.document(held.pinned(child_report["source_after"]))
    before_git=d.document(held.pinned(child_report["git_before"]))
    after_git=d.document(held.pinned(child_report["git_after"]))
    immutable_git(before_git,after_git)
    require(d.same(original,source_after),"full source before/after differs")
    require(held.pinned(child_report["objects_before"])==held.pinned(child_report["objects_after"]),
            "full original/after object-content records differ")
    actual_snapshot=d.document(held.pinned(identity["snapshot"]))
    historical=d.document(held.pinned(child_report["strict_identity_after"]["snapshot"]))
    strict_git_relation(actual_snapshot["git"],after_git)
    require(d.same(actual_snapshot,historical) and d.same(actual_snapshot["source"],original),
            "current original strict checkout differs from completed preparation")
    for key in ("head","tree","parents"):
        require(d.same(identity[key],child_report["strict_identity_after"][key]),"complete actual checkout identity differs")
    return {"report":d.pin(raw,path),"child_report":report["child_report"],
            "repack_performed":child_report["repack_performed"],
            "oversized_packs":child_report["oversized_packs"],
            "object_count":child_report["object_count"],"all_full_objects_equal":True,
            "scope":"metadata transport only; no qualification inherited"}

def outer(args):
    began=time.monotonic_ns();deadline=began+WHOLE*1_000_000_000
    held=d.Held();created=False;after_identity=None
    report={"schema":args.schema,"status":"FAIL","error":None,"closure":[],
            "started_ns":began,"actual_pid":os.getpid(),"whole_seconds":WHOLE,
            "owner_seconds":SECONDS,"cleanup_seconds":CLEANUP,**SCOPE}
    try:
        os.umask(0o077)
        root=d.canonical(args.root);workspace=d.canonical(args.workspace)
        require(root.parent==workspace and root.name in ("ordinary-runtime","ordinary-core","transport-core"),
                "explicit new CI checkout under the task workspace required")
        output=d.new_directory(args.output);created=True
        scratch=d.canonical(args.scratch,fresh=True);tmp=d.canonical(args.tmpdir)
        require(not output.is_relative_to(root) and not root.is_relative_to(output)
                and scratch.parent==output.parent and scratch!=output
                and not scratch.is_relative_to(root) and not root.is_relative_to(scratch),
                "new separate metadata/scratch domains required")
        expected=expected_from_args(args)
        env=d.clean_environment(tmp)
        env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0")
        owner_raw=held.read(BUNDLE/"ORIGINAL_OWNER.py")
        require(d.digest(owner_raw)==OWNER_SHA,"original owner bytes differ")
        owner=load_module(BUNDLE/"ORIGINAL_OWNER.py",owner_raw,"_bounded_git_original_owner")
        require(owner.SCHEMA==OWNER_SCHEMA and owner.QUALIFICATION_SECONDS==SECONDS
                and owner.CLEANUP_SECONDS==CLEANUP,"original 180/+3 owner differs")
        git=Path("/usr/bin/git").resolve(strict=True);python=Path(sys.executable).resolve(strict=True)
        data={"schema":args.schema,"root":str(root),"expected":expected,"environment":env,
              "scratch":str(scratch),"outer_pid":os.getpid(),
              "implementation":d.pin(held.read(BUNDLE/"TRANSPORT_GIT.py"),BUNDLE/"TRANSPORT_GIT.py"),
              "git_executable":d.pin(held.read(git),git),"python":d.pin(held.read(python,512<<20),python)}
        input_ref=d.new_file(output/"ACTUAL_INPUT.json",d.wire(data))
        child_output=output/"child";owner_output=d.new_directory(output/"owner")
        paths={k:str(owner_output/f) for k,f in (("stdout_path","stdout.bin"),
                 ("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
        request=Path(paths["receipt_path"]+".request.json");argv=child_command(Path(input_ref["path"]),child_output,request,schema=args.schema)
        report.update(root=str(root),expected=expected,input=input_ref,command=argv)
        d.check_time(deadline,SECONDS+CLEANUP+2)
        returned=owner.run_owned(argv,cwd=root,env=env,**paths,qualification_seconds=SECONDS,cleanup_seconds=CLEANUP)
        report["returned"]=d.new_file(owner_output/"RETURNED.json",d.wire(returned))
        _,files=d.owner_originals(owner_output,"owner.json","stdout.bin","stderr.bin",held)
        report["owner_files"]=files
        if (child_output/"REPORT.json").is_file():
            child_raw=held.read(child_output/"REPORT.json");observed=d.document(child_raw)
            report["child_report"]=d.pin(child_raw,child_output/"REPORT.json")
            report["observed_child_status"]=observed.get("status");report["observed_child_error"]=observed.get("error")
        else:observed=None
        actual_request,receipt=d.validate_completed_owner(returned,held.pinned(files["request"]),
            held.pinned(files["receipt_path"]),schema=OWNER_SCHEMA,seconds=SECONDS,command=argv,
            cwd=root,environment=env,paths=paths,implementation=OWNER_SHA,parent_pid=os.getpid())
        require(observed is not None and observed["schema"]==args.schema
                and observed["status"]=="PASS_BOUNDED_GIT_PHYSICAL_PREPARATION"
                and observed["error"] is None and observed["closure"]==[]
                and observed["actual_pid"]==receipt["qualification_pid"]
                and observed["actual_parent_pid"]==receipt["supervisor_pid"]
                and observed["deadline_ns"]==actual_request["deadline_ns"]
                and actual_request["started_ns"]<observed["finished_ns"]<actual_request["deadline_ns"]
                and d.same(observed["input"],input_ref)
                and d.same(observed["owner_request"],files["request"]),
                "complete actual metadata child relation differs")
        require(held.pinned(files["stderr_path"])==b"" and held.pinned(files["stdout_path"])==
            d.wire({"schema":args.schema,"status":observed["status"],"report":report["child_report"]}),
            "complete metadata original streams differ")
        source_after=d.document(held.pinned(observed["source_after"]))
        after_identity=d.selected_checkout(root,checkout_expected(expected,args.schema,source_after),
            d.new_directory(output/"strict-current"),env,held,plan_schema=driver_plan_schema(args.schema))
        require(d.same(d.document(held.pinned(after_identity["snapshot"])),
                d.document(held.pinned(observed["strict_identity_after"]["snapshot"]))),
                "fresh original strict checkout differs from actual child")
        report.update(strict_identity_after=after_identity,status="PASS_BOUNDED_GIT_TRANSPORT")
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc())
    finally:
        if created:
            for name in ("owner.json.request.json","owner.json","stdout.bin","stderr.bin",
                         "owner.json.stdout.log","owner.json.stderr.log"):
                path=output/"owner"/name
                if path.is_file():
                    try:report.setdefault("owner_originals_retained",{})[name]=d.pin(held.read(path),path)
                    except BaseException as error:report["closure"].append({"owner_original":repr(error)})
        if after_identity is not None:
            try:d.check_snapshot(root,held,d.document(held.pinned(after_identity["snapshot"])))
            except BaseException as error:report["closure"].append({"strict_after":repr(error)})
        try:held.close()
        except BaseException as error:report["closure"].append({"held":repr(error)})
    if created:return terminal(output,report,held,deadline,"PASS_BOUNDED_GIT_TRANSPORT")
    print(d.wire(report).decode(),end="",flush=True)
    return 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child",action="store_true")
    for name in ("root","workspace","output","scratch","tmpdir","input","owner-request"):
        parser.add_argument("--"+name,type=Path)
    for name in ("expected-head","expected-tree","expected-parent","expected-parents-json"):parser.add_argument("--"+name)
    parser.add_argument("--schema",choices=(SCHEMA,SCHEMA_V2),default=SCHEMA)
    args=parser.parse_args()
    require(args.output is not None,"explicit new output required")
    if args.child:
        require(args.input is not None and args.owner_request is not None,"explicit child owner/input required")
        return child(args)
    require(all(getattr(args,k) is not None for k in ("root","workspace","scratch","tmpdir",
                "expected_head","expected_tree")),"complete explicit Git physical preparation required")
    expected_from_args(args)
    return outer(args)

if __name__=="__main__":raise SystemExit(main())
