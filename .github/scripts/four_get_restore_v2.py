"""Restore complete immutable input bytes for an isolated native compiler component."""
import argparse,base64,hashlib,io,json,os,signal,stat,sys,tarfile,time,urllib.request,zipfile
from pathlib import Path
START=time.monotonic();DEADLINE=START+300
REPO="TrillionniumFoundation/Hepta"
INDEX="ca7793210042959b142a6abec107eaad4128e8e2"
CANDIDATE="48b6a8a742df6f8a957164092f90d19157fea237"
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("input restoration 300 seconds")
def alarm(*args):raise TimeoutError("input restoration 300 seconds")
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,300)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def pairs(rows):
    result={}
    for key,value in rows:
        if key in result:raise ValueError("duplicate JSON key")
        result[key]=value
    return result
def js(raw):return json.loads(raw,object_pairs_hook=pairs)
def b64(text):return base64.b64decode(text.replace("\n",""),validate=True)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Git input fetch redirected")
OPENER=urllib.request.build_opener(NoRedirect)
def blob(sha):
    check()
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/git/blobs/"+sha,
        headers={"Accept":"application/vnd.github+json","User-Agent":"hia-component-custody-v1",
        "Authorization":"Bearer "+os.environ["GH_TOKEN"]})
    with OPENER.open(request,timeout=min(30,DEADLINE-time.monotonic())) as response:
        assert response.status==200 and response.geturl()==request.full_url
        raw=bytearray()
        while True:
            check();chunk=response.read(65536)
            if not chunk:break
            raw.extend(chunk);assert len(raw)<=3<<20
    value=js(bytes(raw));assert value["sha"]==sha and value["encoding"]=="base64"
    data=b64(value["content"]);assert len(data)==value["size"]
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha
    return data
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def held(path,maximum=8<<20):
    path=Path(path)
    assert path.is_absolute() and ".." not in path.parts
    fds=[];parents=[]
    try:
        fds.append(os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fds[-1])
            parents.append((fds[-1],part,fd,os.fstat(fd)));fds.append(fd)
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fds[-1]);fds.append(fd)
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid() and before.st_size<=maximum
        chunks=[];count=0
        while True:
            check();block=os.read(fd,min(1<<20,maximum+1-count))
            if not block:break
            chunks.append(block);count+=len(block);assert count<=maximum
        assert count==before.st_size and stamp(os.fstat(fd))==stamp(before)
        assert stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))==stamp(before)
        for parent,name,child,old in parents:
            for now in (os.fstat(child),os.stat(name,dir_fd=parent,follow_symlinks=False)):
                assert (now.st_dev,now.st_ino,now.st_mode)==(old.st_dev,old.st_ino,old.st_mode)
        return b"".join(chunks),stamp(before)
    finally:
        for fd in reversed(fds):os.close(fd)
def save(root,name,raw,mode=0o600):
    path=root/name;path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(),mode);stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert path.read_bytes()==raw
    return {"path":name,"mode":mode,**pin(raw)}
def read_tar(raw,rows,destination,selected):
    assert len({r["path"] for r in rows})==len(rows)
    inventory=[];chosen=[]
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:xz") as tar:
        entries=tar.getmembers()
        assert len(entries)==len(rows)
        for entry,row in zip(entries,rows):
            check()
            assert entry.isfile() and not entry.issym() and not entry.islnk()
            assert entry.name==row["path"] and entry.size==row["bytes"]
            expected_mode=int(row["mode"],8) if isinstance(row["mode"],str) else row["mode"]
            assert entry.mode==expected_mode and not Path(entry.name).is_absolute() and ".." not in Path(entry.name).parts
            digest=hashlib.sha256();count=0;parts=[] if entry.name in selected else None
            stream=tar.extractfile(entry)
            while True:
                check();chunk=stream.read(65536)
                if not chunk:break
                count+=len(chunk);digest.update(chunk)
                if parts is not None:parts.append(chunk)
            assert count==entry.size and digest.hexdigest()==row["sha256"]
            inventory.append({"path":entry.name,"bytes":count,"sha256":digest.hexdigest(),"mode":expected_mode})
            if parts is not None:
                mode=0o500 if entry.name.endswith("original-native-observer") else 0o400
                chosen.append(save(destination,entry.name,b"".join(parts),mode))
    assert {r["path"] for r in chosen}==set(selected)
    return inventory,chosen
def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,required=True);ap.add_argument("--self-sha256",required=True);args=ap.parse_args()
    root=args.output.absolute();root.mkdir(mode=0o700)
    self_before=held(Path(__file__).absolute());assert pin(self_before[0])["sha256"]==args.self_sha256
    report={"schema":"hepta.four-get-inline-input-restoration.v1","passed":False,"budget_seconds":300,
      "source_commit":"5cd0aac79eb88481930ff777cbcce5a566b5ab9a","native_executed":False,
      "whole_cold_qualified":False,"parts":[]}
    try:
        index_raw=blob(INDEX);index=js(index_raw)
        assert index["archive"]=={"bytes":34765540,"sha256":"e2646915540066169360413bc6e27e86ce47a4d5e2cbabb6ed1bff7e77e507c9","encoding":"xz tar; concatenate decoded part data_base64 in index order"}
        assert len(index["parts"])==49
        save(root,"original-index.json",index_raw)
        archive=bytearray()
        for n,row in enumerate(index["parts"]):
            assert row["index"]==n and row["offset"]==len(archive)
            carrier_raw=blob(row["git_blob"]);value=js(carrier_raw)
            assert value["schema"]=="hepta.retained-evidence-archive-part.v1"
            assert value["index"]==n and value["offset"]==len(archive)
            assert value["archive_bytes"]==34765540 and value["archive_sha256"]==index["archive"]["sha256"]
            chunk=b64(value["data_base64"])
            assert pin(chunk)=={"bytes":row["bytes"],"sha256":row["sha256"]}
            assert value["bytes"]==row["bytes"] and value["sha256"]==row["sha256"]
            archive.extend(chunk)
            report["parts"].append({"index":n,"git_blob":row["git_blob"],"carrier":pin(carrier_raw),**pin(chunk)})
        archive=bytes(archive)
        assert pin(archive)=={k:index["archive"][k] for k in ("bytes","sha256")}
        save(root,"complete-original-inputs.tar.xz",archive,0o400)
        selected={"actual-cases/actual-inputs-results.zip","actual-cases/report.json","native/original-B3.flat","native/original-native-observer","baseline.hepta","authority.json"}
        old_rows=index["full_original_bytes_local_archive_readback"]["members"]
        assert len(old_rows)==31
        report["original_members"],report["original_selected"]=read_tar(archive,old_rows,root/"original",selected)
        candidate_raw=blob(CANDIDATE)
        assert pin(candidate_raw)=={"bytes":122812,"sha256":"c9062019a8af32f7c822ef3fafb4273cdd42a53c33f08f928f99395965f06235"}
        candidate=js(candidate_raw)
        assert candidate["source"]==report["source_commit"] and candidate["observer_commit"]=="f2a4c974b1a76c0f17c077f7453fad08668a632c"
        assert candidate["run"]==47097905404 and candidate["job"]==144223669613
        assert candidate["actual_result"]=="SOURCE_COUNT_AND_ALPHA_RELATION_PASS_NOT_NATIVE_QUALIFIED"
        raw=b64(candidate["archive"]["base64"])
        assert pin(raw)=={"bytes":90448,"sha256":"e0f411a265de5f1097a0d25f0242e7b87693311e302242de5cf41b7adb98af8a"}
        save(root,"candidate-source-carrier.json",candidate_raw,0o400)
        save(root,"complete-candidate-source.tar.xz",raw,0o400)
        assert len(candidate["members"])==8
        report["candidate_members"],report["candidate_selected"]=read_tar(raw,candidate["members"],root/"candidate",{r["path"] for r in candidate["members"]})
        before=(root/"original/baseline.hepta").read_bytes()
        assert before==(root/"candidate/get-inline-four-source-v5/baseline.hepta").read_bytes()
        assert pin(before)=={"bytes":474960,"sha256":"4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"}
        assert pin((root/"candidate/get-inline-four-source-v5/candidate.hepta").read_bytes())=={"bytes":475120,"sha256":"341dc327f4f1c0b449dceb0d342c6d51f8f207c24c6fbca6b3957f015a170071"}
        cases_raw=(root/"original/actual-cases/report.json").read_bytes()
        assert pin(cases_raw)=={"bytes":1313210,"sha256":"88cec25212d8b4fd4d3ac7f8aee00510868a9296f14d54551bfc5585fe7f853c"}
        cases=js(cases_raw);assert cases["passed"] and len(cases["cases"])==403
        assert len({c["id"] for c in cases["cases"]})==403
        zip_raw=(root/"original/actual-cases/actual-inputs-results.zip").read_bytes()
        assert pin(zip_raw)==cases["archive"]=={"bytes":9001504,"sha256":"74e21c3a08f8d7ba25b731599dd32e5cb09c4da698fc44a454bb30a09ae80aeb"}
        with zipfile.ZipFile(io.BytesIO(zip_raw)) as z:
            expected_names={"original-B3.flat"} | {case[key] for case in cases["cases"] for key in ("source_member","original_result_member")}
            assert len(expected_names)==807 and len(cases["members"])==807
            assert z.namelist()==[r["path"] for r in cases["members"]] and len(z.namelist())==807
            assert len(set(z.namelist()))==807 and set(z.namelist())==expected_names
            assert z.read("original-B3.flat")==(root/"original/native/original-B3.flat").read_bytes()
            for row in cases["members"]:
                check();assert pin(z.read(row["path"]))=={k:row[k] for k in ("bytes","sha256")}
        assert held(Path(__file__).absolute())==self_before
        report.update(passed=True,self=pin(self_before[0]),original_index_git=INDEX,candidate_carrier_git=CANDIDATE,
            original_input_archive=pin(archive),candidate_input_archive=pin(raw),
            actual_cases=403,full_original_case_members=807,elapsed_seconds=time.monotonic()-START)
        save(root,"restoration-report.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
        check();print("FOUR_GET_INPUT_RESTORATION_PASS "+json.dumps({"parts":49,"original_members":31,"candidate_members":8,"actual_cases":403,"elapsed_seconds":time.monotonic()-START}),flush=True);check()
    except BaseException as error:
        report.update(passed=False,error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        save(root,"restoration-failure.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode());raise
if __name__=="__main__":main()
