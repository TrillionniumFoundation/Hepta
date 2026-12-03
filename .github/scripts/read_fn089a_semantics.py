"""Bind the retained Fn089a original artifacts to complete current source bytes.
Read-only verification of actual Git and held-FD inputs; no compiler invocation.
The source view is an explicit clean-Df477 plus immutable-Fn overlay map, never
a claim that a complete Fn checkout or a cold/installed gate has run.
"""
import argparse, hashlib, io, json, os, signal, stat, struct, subprocess, sys, time, traceback, urllib.request, zipfile, tarfile
from pathlib import Path, PurePosixPath

HEAD="089a3314a829263ac050eb16c469acab14b0ee05"
TREE="ebae2a366c097aaea5ad406a84c35cb9d0ee9a83"
PARENT="e3b81147aa45aa1d8ea5a793bddf4f46a571e214"
BASE="f4777644ece3bda58a7d19cfe106170708470f18"
BASE_TREE="92eb563f628839d206c4cb1f8ae36da7ad32b0bd"
RUN=47029965200
SOURCE_DELTA={
 ".github/workflows/hia-native-source-derivation.yml",".github/workflows/hia-verified-kernels.yml",
 "docs/HIA_SELFHOST_CORE_SUPPORT.json","examples/hia_bootstrap/cold_qualification_driver.hepta",
 "tests/test_hia_cold_bulk_word.py","tests/test_hia_cold_chunk_digest_memo.py",
 "tests/test_hia_cold_driver_frame.py","tests/test_hia_cold_driver_frame_current.py",
 "tools/generate_hia_cold_qualification_driver.py","tools/hia_cold_chunk_digest_memo.py",
 "tools/hia_selfhost_contract.py","tools/qualify_hia_cold_driver_frame.py"}
NATIVE_DELTA={"docs/HIA_SELFHOST_CORE_SUPPORT.json","examples/hia_bootstrap/cold_qualification_driver.hepta"}
BOOT=("hia-seed-assembly","hia-seed-projector","hia-seed-backend","hia-seed-filter-pack","hia-cold-qualification-driver","hia-independent-subprocess","hia-cold-process-owner","hia-cold-build")
DELIVERY={"native/bootstrap/linux-x86_64/bin/"+n for n in BOOT}|{
 "native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/manifest.json",
 "native/frontend/linux-x86_64/sources.hiasxm","native/frontend/linux-x86_64/bin/hia-native-distribution",
 "native/frontend/linux-x86_64/bin/hia-subprocess-wheel"}

def unique(rows):
    out={}
    for k,v in rows:
        assert k not in out,("duplicate JSON key",k)
        out[k]=v
    return out
def js(raw):return json.loads(raw,object_pairs_hook=unique)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def same(raw,expected):return all(pin(raw)[k]==expected[k] for k in ("bytes","sha256"))
def oid(raw,kind="blob"):return hashlib.sha1(kind.encode()+b" "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read_fd(path,maximum=64<<20):
    path=Path(path);assert path.is_absolute() and ".." not in path.parts
    parent=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for name in path.parts[1:-1]:
            new=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            os.close(parent);parent=new
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        try:
            before=os.fstat(fd)
            assert stat.S_ISREG(before.st_mode) and before.st_uid==os.geteuid() and before.st_nlink==1
            assert 0<=before.st_size<=maximum
            chunks=[];n=0
            while True:
                data=os.read(fd,min(1<<20,maximum+1-n))
                if not data:break
                chunks.append(data);n+=len(data);assert n<=maximum
            raw=b"".join(chunks)
            assert len(raw)==before.st_size and ident(os.fstat(fd))==ident(before)
            after=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
            assert ident(after)==ident(before)
            return raw,before
        finally:os.close(fd)
    finally:os.close(parent)
def write(path,raw,mode=0o600):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    try:
        with os.fdopen(fd,"wb",closefd=False) as f:f.write(raw);f.flush();os.fchmod(fd,mode);os.fsync(fd)
    finally:os.close(fd)
    assert read_fd(path)[0]==raw
def dump(path,value):write(path,(json.dumps(value,indent=2)+"\n").encode())
def network(url,limit=8<<20):
    req=urllib.request.Request(url,headers={"User-Agent":"Hepta-original-source-readback","Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        raw=response.read(limit+1);assert len(raw)<=limit
    return raw
def timeout(_s,_f):raise TimeoutError("source readback observer 300-second limit")
def main():
    assert sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0
    ap=argparse.ArgumentParser();ap.add_argument("--directory",type=Path,required=True)
    ap.add_argument("--base-source",type=Path,required=True);ap.add_argument("--expected-reader-sha256",required=True);args=ap.parse_args()
    reader_path=Path(__file__).absolute();reader_raw,reader_info=read_fd(reader_path,1<<20)
    reader_before={"path":str(reader_path),**pin(reader_raw),"fd_identity":list(ident(reader_info))}
    assert reader_before["sha256"]==args.expected_reader_sha256
    root=args.directory;source=args.base_source;out=root/"semantic-readback-v1"
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    started=time.monotonic();signal.signal(signal.SIGALRM,timeout);signal.alarm(300)
    result={"schema":"hepta.Fn089a.complete-source-derivation-explicit-map.v5","passed":False,
            "source":{"head":HEAD,"tree":TREE,"tracked_status":""},"run":RUN,
            "source_materialization":"actual clean Df477 plus explicitly named immutable Fn overlays",
            "complete_Fn_checkout_qualified":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,
            "observer_reader_before":reader_before,"admission_requires":"actual terminal exit 0 and output_complete; no failure.json or late marker"}
    zips={};handles={};zip_versions={};zip_pins={}
    try:
        def git(*argv):return subprocess.check_output(["git","--no-replace-objects","-C",str(source),*argv],timeout=30)
        def base_identity():
            value={"head":git("rev-parse","HEAD").decode().strip(),
                   "tree":git("rev-parse","HEAD^{tree}").decode().strip(),
                   "tracked_status":git("status","--porcelain").decode()}
            assert value=={"head":BASE,"tree":BASE_TREE,"tracked_status":""}
            return value
        base_before=base_identity()
        base_rows={}
        for row in git("ls-tree","-r","-z",BASE).split(b"\0"):
            if row:
                metadata,name=row.split(b"\t",1);mode,kind,sha=metadata.decode().split()
                assert kind=="blob" and mode in ("100644","100755")
                base_rows[name.decode()]=(mode,sha)
        assert len(base_rows)==8582
        api="https://api.github.com/repos/TrillionniumFoundation/Hepta/"
        commit_raw=network(api+"git/commits/"+HEAD);commit=js(commit_raw)
        assert commit["sha"]==HEAD and commit["tree"]["sha"]==TREE
        assert [p["sha"] for p in commit["parents"]]==[PARENT]
        tree_raw=network(api+"git/trees/"+TREE+"?recursive=1");tree=js(tree_raw)
        assert tree["sha"]==TREE and tree["truncated"] is False
        rows={};dirs={"":TREE}
        for row in tree["tree"]:
            path=row["path"];p=PurePosixPath(path)
            assert not p.is_absolute() and ".." not in p.parts
            if row["type"]=="tree":
                assert row["mode"]=="040000" and path not in dirs;dirs[path]=row["sha"]
            else:
                assert row["type"]=="blob" and row["mode"] in ("100644","100755") and path not in rows
                rows[path]=(row["mode"],row["sha"])
        assert len(rows)==8584
        # Reconstruct every actual Git tree object from the complete API tree.
        children={p:[] for p in dirs}
        for path,(mode,sha) in rows.items():
            parent,name=path.rsplit("/",1) if "/" in path else ("",path)
            assert parent in children;children[parent].append((name,mode,sha,False))
        for path,sha in dirs.items():
            if path:
                parent,name=path.rsplit("/",1) if "/" in path else ("",path)
                assert parent in children;children[parent].append((name,"40000",sha,True))
        for path,items in children.items():
            items.sort(key=lambda x:x[0].encode()+ (b"/" if x[3] else b""))
            data=b"".join(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha) for name,mode,sha,_ in items)
            assert oid(data,"tree")==dirs[path],("actual Git tree",path)
        changed={p for p in set(rows)|set(base_rows) if rows.get(p)!=base_rows.get(p)}
        assert changed-DELIVERY==SOURCE_DELTA and not (set(base_rows)-set(rows))
        dump(out/"actual-git-commit.json",commit);dump(out/"actual-complete-git-tree.json",tree)
        # All repository reader code is first admitted by held FD and actual Git bytes.
        for name in ("tools/capture_hia_native_source_manifest.py","tools/export_hia_native_cold_bootstrap.py"):
            raw,_=read_fd(source/name)
            assert rows[name]==base_rows[name] and oid(raw)==rows[name][1]
            assert git("cat-file","blob",rows[name][1])==raw
        cache=out/"empty-pycache";cache.mkdir(mode=0o700)
        sys.pycache_prefix=str(cache);sys.path.insert(0,str(source))
        from tools.export_hia_native_cold_bootstrap import owned_receipt,manifest as parse_manifest
        overlays={};fd_rows={}
        class GitBlobs:
            def __enter__(self):
                self.p=subprocess.Popen(["git","--no-replace-objects","-C",str(source),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
                return self
            def read(self,sha):
                self.p.stdin.write((sha+"\n").encode());self.p.stdin.flush()
                actual,kind,n=self.p.stdout.readline().decode().split()
                assert actual==sha and kind=="blob"
                data=self.p.stdout.read(int(n));assert len(data)==int(n) and self.p.stdout.read(1)==b"\n"
                assert oid(data)==sha;return data
            def __exit__(self,*unused):
                self.p.stdin.close()
                try:assert self.p.wait(timeout=10)==0
                finally:
                    if self.p.poll() is None:self.p.kill();self.p.wait()
        with GitBlobs() as objects:
            def source_read(name):
                assert name in rows and name not in DELIVERY
                mode,sha=rows[name]
                if rows[name]==base_rows.get(name):
                    raw,info=read_fd(source/name);actual=objects.read(sha);location=source/name
                else:
                    assert name in SOURCE_DELTA
                    if name not in overlays:
                        actual=network("https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"+HEAD+"/"+name,2<<20)
                        assert oid(actual)==sha
                        location=out/"source-overlays"/name;write(location,actual,0o755 if mode=="100755" else 0o644)
                        overlays[name]={"bytes":len(actual),"sha256":hashlib.sha256(actual).hexdigest(),"git_blob":sha,"actual_git_bytes":actual}
                    location=out/"source-overlays"/name;raw,info=read_fd(location);actual=overlays[name]["actual_git_bytes"]
                assert raw==actual and oid(raw)==sha
                assert ("100755" if info.st_mode&0o111 else "100644")==mode
                fd_rows[name]={**pin(raw),"git_blob":sha,"git_mode":mode,"physical_path":str(location),"fd_identity":list(ident(info))}
                return raw
            request=js(read_fd(root.parent/"Fn089a-delivery-readback-input-v1"/"input.private.json")[0])
            meta={r["kind"]:r["official"] for r in request["artifacts"]}
            inventories={}
            for kind,row in meta.items():
                assert row["workflow_run"]["id"]==RUN and row["workflow_run"]["head_sha"]==HEAD
                path=root/(kind+".zip");fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
                stream=os.fdopen(fd,"rb");handles[kind]=stream;s=os.fstat(fd)
                assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and s.st_size==row["size_in_bytes"]
                version=ident(s);sha=hashlib.file_digest(stream,"sha256").hexdigest()
                assert "sha256:"+sha==row["digest"] and ident(os.fstat(fd))==version
                zip_versions[kind]=version;zip_pins[kind]={"artifact_id":row["id"],"bytes":s.st_size,"sha256":sha}
                stream.seek(0);zips[kind]=zipfile.ZipFile(stream);inventory={}
                for member in zips[kind].infolist():
                    p=PurePosixPath(member.filename)
                    assert member.filename not in inventory and not member.is_dir() and not p.is_absolute() and ".." not in p.parts
                    assert not stat.S_ISLNK(member.external_attr>>16)
                    with zips[kind].open(member) as data:sha=hashlib.file_digest(data,"sha256").hexdigest()
                    inventory[member.filename]={"bytes":member.file_size,"sha256":sha,"crc32":member.CRC}
                inventories[kind]=inventory
            def read(kind,name):
                data=zips[kind].read(name);assert same(data,inventories[kind][name]);return data
            def er(name):return read("evidence",name)
            raw=read("delivery","delivery-manifest.json");assert raw==er("delivery-manifest.json")
            delivery=js(raw);identity=result["source"]
            assert delivery["source"]==identity and int(delivery["github_run_id"])==RUN and delivery["passed"] is True and delivery["source_derivation_only"] is True
            assert all(delivery[k] is False for k in ("whole_cold_qualified","whole_native_delivery_qualified","historical_qualification_reused","production_authority_changed"))
            assert js(er("source-identity.json"))==identity
            outcome_raw=er("ci-outcomes.json");outcomes=js(outcome_raw)
            assert outcome_raw==read("delivery","ci-outcomes.json") and outcomes["expected_head"]==HEAD
            assert all(v=={"outcome":"success","conclusion":"success"} for v in outcomes["steps"].values())
            assert set(delivery["files"])==DELIVERY and len(DELIVERY)==13
            tarraw=read("delivery","delivery.tar");assert pin(tarraw)==delivery["archive"];products={}
            with tarfile.open(fileobj=io.BytesIO(tarraw),mode="r:") as tar:
                members=tar.getmembers();assert len(members)==13 and {m.name for m in members}==DELIVERY
                for m in members:
                    assert m.isfile() and not m.issym() and not m.islnk()
                    data=tar.extractfile(m).read();expected=delivery["files"][m.name]
                    assert same(data,expected) and m.mode==expected["mode"] and oid(data)==expected["git_blob"]
                    assert expected["git_mode"]==("100755" if m.mode&0o111 else "100644")
                    physical,info=read_fd(root/"delivery-files"/m.name)
                    assert data==physical and stat.S_IMODE(info.st_mode)==m.mode;products[m.name]=data
            report_names={"authoring/report.json","bootstrap.export.json","build/qualification.json","frontend/qualification.json","preparation/report.json","preseed/report.json"}
            assert set(delivery["reports"])==report_names
            reports={}
            for name in sorted(report_names):
                data=er(name);assert pin(data)==delivery["reports"][name]
                v=js(data);assert v["passed"] is True;reports[name]=v
            prep=reports["preparation/report.json"];preseed=reports["preseed/report.json"]
            assert prep["base_commit"]==HEAD and not prep["changed_sources"]
            assert prep["source_count"]==1894 and prep["phase_count"]==60 and prep["qualification_nodes"]==479882
            assert prep["plan_regeneration_twice_exact"] and len(prep["calls"])==9 and all(c["returncode"]==0 for c in prep["calls"])
            assert len(preseed["sources"])==14 and len(preseed["invocations"])==53
            sm=er("preparation/source-manifest.hiasxm");assert pin(sm)==prep["source_manifest"];files=parse_manifest(sm)
            assert len(files)==1894
            capture=js(er("source-input/report.json"))
            assert capture["source_before"]==capture["source_after"]==identity and capture["all_git_blob_and_descriptor_bytes_verified"] is True
            assert er("source-input/source-manifest.hiasxm")==sm and capture["manifest"]==pin(sm)
            captured={r["path"]:r for r in capture["files"]}
            assert len(capture["files"])==len(captured)==1894 and set(captured)==set(files)
            authority=js(source_read("docs/HIA_NATIVE_SOURCE_AUTHORITY.json"))
            assert len(authority["paths"])==1894 and set(authority["paths"])==set(files)
            assert set(files)&changed==NATIVE_DELTA
            total=0
            for name,expected in files.items():
                data=source_read(name);bound=captured[name];assert pin(data)==expected and same(data,bound)
                assert bound["git_blob"]==rows[name][1] and bound["git_mode"]==rows[name][0];total+=len(data)
            assert total==prep["source_bytes"]==342858058
            edges=js(er("direct-edge-native/qualification.json"))
            assert edges["passed"] is True and edges["source_unchanged"] is True and edges["whole_cold_qualified"] is False
            assert set(edges["profiles"])=={"endian-shift","bulk-word","bulk-word-cached"}
            assert pin(er("direct-edge-native/observations.jsonl"))==edges["observations"]
            for name,expected in edges["source_pins"].items():assert pin(source_read(name))==expected
            author=reports["authoring/report.json"]
            assert author["source_before"]==author["source_after"]==identity and author["normal_source_imports"] is True and author["native_executed"] is False
            build=reports["build/qualification.json"];owner_raw=er("build/toolchain/process-owner.receipt")
            assert pin(owner_raw)==build["owner_receipt"];owner=owned_receipt(owner_raw)
            assert build["source_head"]==HEAD and build["source_count"]==1894 and build["returncode"]==0
            assert build["native_qualification_limit_seconds"]==180 and build["native_cleanup_limit_seconds"]==3 and build["wall_elapsed_ns"]<=360000000000
            assert all(build[k]==owner[k] for k in ("native_nested_ns","native_cleanup_ns"))
            assert build["no_python_or_host_compiler_descendant"] and len(build["stages"])==7 and er("build/toolchain/source.manifest.hiasxm")==sm
            for index,stage in enumerate(build["stages"]):
                assert stage["id"]==index
                plan_path="examples/hia_bootstrap/cold_build_plans/"+str(index).zfill(2)+"-"+stage["name"]+".hiacases"
                plan=source_read(plan_path);assert pin(plan)==files[plan_path] and hashlib.sha256(plan).hexdigest()==stage["plan_sha256"]
                assert plan[:8]==b"HIAQPL01" and struct.unpack_from("<Q",plan,8)[0]==stage["nodes"]
                receipt=er("build/toolchain/build-evidence/s"+str(index)+"/driver.receipt")
                journal=inventories["evidence"]["build/toolchain/build-evidence/s"+str(index)+"/evidence.hiaqj"]
                assert pin(receipt)==stage["receipt"] and all(journal[k]==stage["journal"][k] for k in ("bytes","sha256"))
                assert len(receipt)==64 and receipt[:8]==b"HIAQOK01"
                assert struct.unpack_from("<3Q",receipt,8)==(stage["nodes"],len(plan),journal["bytes"]) and receipt[32:]==bytes.fromhex(journal["sha256"])
            export=reports["bootstrap.export.json"]
            assert export["source_before"]==export["source_after"]==identity and export["owner"]==owner
            assert export["all_seven_current_roots_source_rebuilt_equal"] and export["eighth_entry_source_rebuilt_equal"]
            assert export["original_preseed_invocations"]==53 and export["original_stage_count"]==7 and export["source_count"]==1894 and export["additional_trust_roots"]==0
            boot=js(products["native/bootstrap/linux-x86_64/manifest.json"])
            assert boot["source"]["commit"]==HEAD and boot["source"]["tree"]==TREE
            assert products["native/bootstrap/linux-x86_64/manifest.json"]==er("bootstrap/manifest.json")
            for name in BOOT:assert products["native/bootstrap/linux-x86_64/bin/"+name]==er("bootstrap/bin/"+name)
            front=reports["frontend/qualification.json"]
            assert front["source_before"]==front["source_after"]==identity and front["independent_rebuilds"]==2 and front["complete_product_bytes_equal"]
            assert front["native_component_construction_passed"] and front["additional_trust_roots"]==0
            for name in ("bin/hia-native-distribution","bin/hia-subprocess-wheel","manifest.json","sources.hiasxm"):
                assert products["native/frontend/linux-x86_64/"+name]==er("frontend/frontend/"+name)
            qraw=er("digest-memo-native-frame/qualification.json");q=js(qraw)
            assert q["passed"] is True and q["mode"]=="current-source-compiler" and not q["historical_qualification_reused"]
            assert q["whole_cold_qualified"] is False and q["whole_native_delivery_qualified"] is False and q["budget_cleanup_and_trace_changed"] is False
            assert q["counts"]=={"complete-overlap":143,"poisoned-owner-bytes":45,"short-source-before-call":216,"short-views-and-partial-writes":2340,"source-argument-capture":70}
            cases=er("digest-memo-native-frame/cases.jsonl");assert pin(cases)==q["cases"]
            lines=cases.splitlines();assert len(lines)==2814
            for line in lines:js(line)
            cc=q["current_source_compiler"]
            assert cc["source_files"]==355 and cc["bootstrap_files"]==7 and cc["compiles"]==14 and cc["invocations"]==51 and cc["sealed_executions"]==8 and cc["complete_physical_receipts_verified"]
            assert len(q["products"])==17
            for name,expected in q["products"].items():assert same(er("digest-memo-native-frame/"+name),expected)
            assert len(q["benchmarks"])==3 and all(b["calls_each_sample"]==200000 and len(b["process_time_ns"]["old"])==len(b["process_time_ns"]["new"])==6 for b in q["benchmarks"])
            assert len(q["plans"])==4 and {p["group"] for p in q["plans"]}=={"boundaries","zero","random","driver-code"}
            for p in q["plans"]:
                assert set(p["runs"])=={"old","new"}
                for side,record in p["runs"].items():
                    assert record["returncode"]==0
                    prefix="digest-memo-native-frame/"+p["group"]+"-"+side+"/"
                    for key,filename in (("journal","journal.hiaqj"),("receipt","stdout.bin"),("plan","plan.bin"),("sample","sample.bin"),("current_physical_execution","execution.json")):
                        assert same(er(prefix+filename),record[key])
                    execution=js(er(prefix+"execution.json"))
                    assert execution["group"]==p["group"] and execution["lane"]==side and execution["returncode"]==0
                    assert execution["body_seconds"]==180 and execution["cleanup_seconds"]==3 and execution["subprocess_timeout_seconds"]==183
                    assert execution["whole_cold_qualified"] is False
                    receipt=er(prefix+"stdout.bin");journal=er(prefix+"journal.hiaqj");plan=er(prefix+"plan.bin")
                    assert er(prefix+"stderr.bin")==b"" and len(receipt)==64 and receipt[:8]==b"HIAQOK01"
                    assert receipt[32:]==hashlib.sha256(journal).digest() and struct.unpack_from("<3Q",receipt,8)==(record["nodes"],len(plan),len(journal))
            source_test_raw=er("digest-memo-source-tests.log")
            assert pin(source_test_raw)=={"bytes":9391,"sha256":"f665c156a8ab48b32a7a4933312c1710f8f82d6b0a8051a477ace27834f9478e"}
            source_tests=source_test_raw.decode()
            assert "\nRan 47 tests in " in source_tests and source_tests.endswith("\nOK\n") and "... skipped" not in source_tests
            source_cases=[line for line in source_tests.splitlines() if line.startswith("test_")]
            assert len(source_cases)==len(set(source_cases))==47 and all(line.endswith(" ... ok") for line in source_cases)
            # Bind the current frame source claims to this exact Fn map as well.
            producer=js(er("digest-memo-native-frame/construction/current-source-producer.json"))
            compiler=js(er("digest-memo-native-frame/construction/construction.json"))
            for name,expected in cc["construction_receipts"].items():assert same(er("digest-memo-native-frame/construction/"+name),expected)
            assert len(compiler["calls"])==51 and len(compiler["compiles"])==14 and len(producer["source_pins"])==355
            source_root=producer["source_root"].rstrip("/")+"/"
            for name,expected in producer["source_pins"].items():
                relative=name[len(source_root):] if name.startswith(source_root) else name
                assert not relative.startswith("/") and same(source_read(relative),expected)
            prefix="digest-memo-native-frame/"
            assert [(p["group"],p["lane"]) for p in producer["sealed_executions"]]==[(g,l) for g in ("boundaries","zero","random","driver-code") for l in ("old","new")]
            for execution in producer["sealed_executions"]:
                assert execution["returncode"]==0
                section="digest-memo-native-frame/"+execution["group"]+"-"+execution["lane"]+"/"
                assert set(execution["files"])=={"journal.hiaqj","stdout.bin","stderr.bin","plan.bin","request.bin","sample.bin","execution.json"}
                for name,expected in execution["files"].items():assert same(er(section+name),expected)
            for call in compiler["calls"]:
                assert call["returncode"]==0 and call["timeout_seconds"]==30
                for label in ("input","stdout","stderr"):
                    path=call[label+"_path"];marker="/digest-memo-native-frame/"
                    assert marker in path
                    name=prefix+path.split(marker,1)[1]
                    raw=er(name);assert len(raw)==call[label+"_bytes"]
                    if label=="stderr":assert raw==bytes.fromhex(call["stderr_hex"])
                    else:assert hashlib.sha256(raw).hexdigest()==call[label+"_sha256"]
            for name,record in fd_rows.items():
                data,info=read_fd(Path(record["physical_path"]))
                assert pin(data)=={k:record[k] for k in ("bytes","sha256")} and list(ident(info))==record["fd_identity"]
        for kind,stream in handles.items():
            assert ident(os.fstat(stream.fileno()))==zip_versions[kind]
            stream.seek(0);assert hashlib.file_digest(stream,"sha256").hexdigest()==zip_pins[kind]["sha256"]
            assert ident(os.fstat(stream.fileno()))==zip_versions[kind]==ident((root/(kind+".zip")).lstat())
        assert base_identity()==base_before
        reader_after_raw,reader_after_info=read_fd(reader_path,1<<20)
        assert reader_after_raw==reader_raw and ident(reader_after_info)==ident(reader_info)
        elapsed=time.monotonic()-started;assert elapsed<=300
        result["observer_reader_after"]={"path":str(reader_path),**pin(reader_after_raw),"fd_identity":list(ident(reader_after_info))}
        result.update({"passed":True,"elapsed_seconds":elapsed,"base_identity":base_before,"base_source":str(source),
          "actual_Fn_git_tree":TREE,"actual_Fn_tree_entries":len(rows),"all_actual_Git_tree_objects_reconstructed":True,
          "source_count":1894,"source_bytes":total,"source_manifest":pin(sm),"native_overlay_paths":sorted(NATIVE_DELTA),
          "read_overlay_paths":sorted(overlays),"source_fd_files":len(fd_rows),"source_fd_and_Git_whole_bytes_verified":True,
          "archives":zip_pins,"all_zip_members_crc_sha256_verified":True,"zip_member_counts":{k:len(v) for k,v in inventories.items()},
          "decoded_bytes":sum(v["bytes"] for rows in inventories.values() for v in rows.values()),
          "delivery_members":delivery["files"],"producer_reports_verified":delivery["reports"],"owner":owner,
          "seven_stage_passed":True,"frontend_independent_rebuilds":2,"frontend_complete_product_bytes_equal":True,
          "native_frame":{"qualification":pin(qraw),"cases":2814,"invocations":51,"products":17,"source_files":355,"benchmarks":3,"paired_plan_groups":4,"source_tests":47,"elapsed_ns":q["elapsed_ns"]}})
        dump(out/"member-pins.json",inventories);dump(out/"source-fd-pins.json",fd_rows);dump(out/"report.json",result)
        print(json.dumps({k:v for k,v in result.items() if k not in ("delivery_members","producer_reports_verified")},sort_keys=True),flush=True)
        # Every durable write, complete readback, and flushed output is inside the same deadline.
        if time.monotonic()-started>300:raise TimeoutError("source readback completed after the original 300-second deadline")
    except BaseException as error:
        result.update({"passed":False,"status":"HOLD","late_outcome":isinstance(error,TimeoutError),"error_type":type(error).__name__,"error":str(error),"traceback":traceback.format_exc(),"elapsed_seconds":time.monotonic()-started})
        dump(out/"failure.json",result);print(json.dumps({"passed":False,"error_type":type(error).__name__,"report":str(out/"failure.json")}))
        raise
    finally:
        for z in zips.values():z.close()
        for stream in handles.values():stream.close()
        signal.alarm(0)
if __name__=="__main__":main()
