"""Exact F299 test-fixture repair; no production/native qualification."""
import argparse, ast, base64, gzip, hashlib, io, json, os, stat, subprocess, sys, tarfile, time, traceback
from pathlib import Path
START=time.monotonic()
DEADLINE=START+300
F="299fd1af52044dbd68e9710a7235744d09a159fd"
TREE="37823d85a410062d908d28e2c9e92928deebde8a"
BUNDLE_SHA="d0029ab5d1f39d70402843352c62bf6606ba8e221eb468039815a0944c80aa98"
SELECTORS=("tests.test_hia_native_cold_ci_regressions","tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests")
PATHS=("tests/test_hia_native_cold_ci_regressions.py","tests/test_hia_agent_installed_resources.py")
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("independent fixture observer 300 seconds")
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def held(path):
    path=Path(path);assert path.is_absolute() and ".." not in path.parts
    fds=[];chain=[]
    try:
        fds.append(os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fds[-1])
            chain.append((fds[-1],part,fd,os.fstat(fd)));fds.append(fd)
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fds[-1]);fds.append(fd)
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1 and before.st_size<=64<<20
        chunks=[]
        while True:
            check();chunk=os.read(fd,1<<20)
            if not chunk:break
            chunks.append(chunk)
        raw=b"".join(chunks)
        assert len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))
        for parent,name,child,old in chain:
            for now in (os.fstat(child),os.stat(name,dir_fd=parent,follow_symlinks=False)):
                assert (now.st_dev,now.st_ino,now.st_mode)==(old.st_dev,old.st_ino,old.st_mode)
        return raw,stamp(before)
    finally:
        for fd in reversed(fds):os.close(fd)
def save(root,name,value):
    raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:
        os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
    assert held(p)[0]==raw
    return pin(raw)
def git(source,*args):
    check()
    r=subprocess.run(["git","-C",str(source),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=min(30,max(.001,DEADLINE-time.monotonic())))
    assert r.returncode==0,(args,r.stderr.decode(errors="replace"))
    return r.stdout
def read_tree(source,expected_changes=None):
    assert git(source,"rev-parse","HEAD").strip().decode()==F
    assert git(source,"rev-parse","HEAD^{tree}").strip().decode()==TREE
    listing=git(source,"ls-tree","-rz","--full-tree","HEAD")
    rows=[]
    for entry in listing.split(b"\0"):
        if not entry:continue
        head,name=entry.split(b"\t",1);mode,kind,sha=head.decode().split()
        name=name.decode();assert kind=="blob" and mode in ("100644","100755")
        assert not name.startswith("/") and ".." not in Path(name).parts
        raw,version=held(source/name)
        item={"path":name,"git_blob":sha,"mode":mode,**pin(raw)}
        actual_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert stat.S_IMODE(version[2])==int(mode,8)&0o777
        if expected_changes and name in expected_changes:
            assert item["sha256"]==expected_changes[name]["sha256"] and item["bytes"]==expected_changes[name]["bytes"]
        else:assert actual_blob==sha,name
        item["actual_git_blob"]=actual_blob
        rows.append(item)
    assert len(rows)==8591
    if expected_changes is None:assert sum(r["bytes"] for r in rows)==562972600
    return rows
def export(root):
    members=[]
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w",format=tarfile.USTAR_FORMAT) as z:
        for p in sorted(root.rglob("*")):
            if p.is_dir():continue
            if p.name=="complete-outcomes.tar.gz":continue
            raw,_=held(p);name=p.relative_to(root).as_posix()
            info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600
            z.addfile(info,io.BytesIO(raw));members.append({"path":name,"mode":0o600,**pin(raw)})
    compressed=gzip.compress(buf.getvalue(),mtime=0)
    assert len(compressed)<4<<20 and len(buf.getvalue())<32<<20
    restored=gzip.decompress(compressed);assert restored==buf.getvalue()
    with tarfile.open(fileobj=io.BytesIO(restored),mode="r:") as z:
        actual=z.getmembers();assert len(actual)==len(members)
        for info,item in zip(actual,members):
            assert info.isfile() and info.name==item["path"] and info.mode==item["mode"]
            assert pin(z.extractfile(info).read())=={k:item[k] for k in ("bytes","sha256")}
    save(root,"complete-outcomes.tar.gz",compressed)
    print("PACKAGING_FIXTURE_COMPLETE_OUTCOMES "+json.dumps({"schema":"hepta.F299.fixture-outcomes.v1","archive":{**pin(compressed),"base64":base64.b64encode(compressed).decode()},"decoded_bytes":len(restored),"members":members},sort_keys=True),flush=True)
def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--bundle",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--self-sha256",required=True);a=ap.parse_args()
    source=a.source.absolute();out=a.output.absolute();out.mkdir(mode=0o700)
    own=held(Path(__file__).absolute());assert pin(own[0])["sha256"]==a.self_sha256
    report={"schema":"hepta.F299.required-packaging-fixtures.v1","passed":False,"base_commit":F,"base_tree":TREE,"original_failed_D":"93dc38752bc4300664d57aee58086a7c6d92fda8","original_failed_job":"144156584085","production_changed":False,"native_qualification":False,"wholecold_qualified":False,"observer_budget_seconds":300,"test_work_seconds":180,"cleanup_seconds":3,"original_inner_limits_unchanged":True,"selectors":SELECTORS,"self":pin(own[0])}
    failure=None
    try:
        bundle_raw,bundle_version=held(a.bundle.absolute());assert pin(bundle_raw)["sha256"]==BUNDLE_SHA
        bundle=json.loads(bundle_raw);assert bundle["base_commit"]==F and bundle["production_changed"] is False
        files=bundle["files"];assert tuple(x["path"] for x in files)==PATHS
        before=read_tree(source);save(out,"source-before.json",before)
        assert git(source,"status","--porcelain=v1","--untracked-files=all")==b""
        planned=[]
        for row in files:
            before_raw= row["before"].encode();after_raw=row["after"].encode()
            assert pin(before_raw)==row["before_pin"] and pin(after_raw)==row["after_pin"]
            assert held(source/row["path"])[0]==before_raw
            inverse=row["after"]
            for edit in reversed(row["edits"]):
                assert inverse.count(edit["after"])==1
                inverse=inverse.replace(edit["after"],edit["before"])
            assert inverse==row["before"]
            old=ast.parse(row["before"]);new=ast.parse(row["after"])
            def ids(tree):
                return [(c.name,f.name) for c in tree.body if isinstance(c,ast.ClassDef) for f in c.body if isinstance(f,ast.FunctionDef) and f.name.startswith("test_")]
            assert ids(old)==ids(new)
            wanted={"NativeTransportCampaignRegressionTests","NativeSourceSnapshotMetadataTests"} if row["path"]==PATHS[0] else {"AgentInstalledResourceSourceTests"}
            planned.extend("tests."+Path(row["path"]).stem+"."+cl+"."+fn for cl,fn in ids(old) if cl in wanted)
            target=source/row["path"];temp=target.with_name(target.name+".fixture-candidate.tmp")
            with temp.open("xb") as f:
                os.fchmod(f.fileno(),0o644);f.write(after_raw);f.flush();os.fsync(f.fileno())
            assert held(temp)[0]==after_raw;os.replace(temp,target);assert held(target)[0]==after_raw
        assert len(planned)==8 and len(set(planned))==8
        report["original_test_identities"]=planned
        report["candidate_files"]=[{"path":x["path"],"before":x["before_pin"],"after":x["after_pin"],"whole_inverse_equal":True} for x in files]
        save(out,"candidate.diff",git(source,"diff","--",*PATHS))
        command=["timeout","--signal=TERM","--kill-after=3s",str(min(180,max(.001,DEADLINE-time.monotonic())))+"s",sys.executable,"-I","-B","tools/run_hia_unittest_gate.py",*SELECTORS]
        start=time.monotonic()
        with (out/"gate.stdout").open("xb") as stdout,(out/"gate.stderr").open("xb") as stderr:
            completed=subprocess.run(command,cwd=source,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
            stdout.flush();os.fsync(stdout.fileno());stderr.flush();os.fsync(stderr.fileno())
        ended=time.monotonic()
        stdout=held(out/"gate.stdout")[0];stderr=held(out/"gate.stderr")[0]
        report["actual_gate"]={"command":command,"return_code":completed.returncode,"elapsed_seconds":ended-start,"stdout":pin(stdout),"stderr":pin(stderr)}
        expected_after={x["path"]:x["after_pin"] for x in files}
        after=read_tree(source,expected_after);save(out,"source-after.json",after)
        old_by={r["path"]:r for r in before};new_by={r["path"]:r for r in after}
        changed=[p for p in old_by if old_by[p]!=new_by[p]]
        assert set(changed)==set(PATHS)
        assert all(old_by[p]==new_by[p] for p in old_by if p not in PATHS)
        changed_git=git(source,"diff","--name-only","-z").split(b"\0")
        assert set(x.decode() for x in changed_git if x)==set(PATHS)
        assert git(source,"ls-files","--others","--exclude-standard","-z")==b""
        assert held(a.bundle.absolute())==(bundle_raw,bundle_version)
        assert held(Path(__file__).absolute())==own
        assert completed.returncode==0,report["actual_gate"]
        assert ended-start<=180
        text=stderr.decode()
        for identity in planned:
            module,cl,method=identity.rsplit(".",2)
            assert text.count(method+" ("+module+"."+cl+"."+method+") ... ok")==1,identity
        assert "Ran 8 tests in " in text and text.rstrip().endswith("OK")
        assert "skipped" not in text and "expected failure" not in text and "unexpected success" not in text
        report.update(passed=True,source_files=len(after),unchanged_source_files=len(after)-2,changed_source_files=changed,elapsed_seconds=time.monotonic()-START)
        check();save(out,"report.json",report)
    except BaseException as exc:
        failure=exc;report.update(passed=False,error={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()},elapsed_seconds=time.monotonic()-START)
        save(out,"failure.json",report)
    export(out)
    if time.monotonic()>=DEADLINE:
        save(out,"late-outcome.json",{"passed":False,"elapsed_seconds":time.monotonic()-START,"original_report_is_not_terminal_admission":True});raise TimeoutError("late observer output")
    print(json.dumps({"schema":"hepta.F299.fixture-terminal.v1","passed":failure is None,"elapsed_seconds":time.monotonic()-START,"original_product_refs_changed":False}),flush=True)
    check()
    if failure is not None:raise SystemExit(1)
if __name__=="__main__":main()
