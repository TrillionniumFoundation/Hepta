"""Read-only complete official artifact custody. No native execution."""
import base64,hashlib,io,json,os,pathlib,signal,stat,sys,time,urllib.request,urllib.parse,urllib.error,zipfile
START=time.monotonic()
LIMIT=300
DEADLINE=START+LIMIT
def check():
    if time.monotonic()>=DEADLINE: raise TimeoutError("independent artifact observation 300 seconds")
def timeout(signum,frame): raise TimeoutError("independent artifact observation 300 seconds")
def pin(b): return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def stamp(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def directory(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_uid)
def owned_open(path,maximum):
    path=pathlib.Path(path)
    if not path.is_absolute() or any(p in (".","..") for p in path.parts):raise ValueError("absolute ordinary input required")
    fds=[];parents=[]
    try:
        fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);fds.append(fd)
        for name in path.parts[1:-1]:
            fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fds[-1])
            parents.append((fds[-1],name,fd,directory(os.fstat(fd))));fds.append(fd)
        parent=fds[-1]
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent);fds.append(fd)
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.getuid() or not 0<=st.st_size<=maximum:raise ValueError("owned bounded regular input required")
        if stamp(os.stat(path.name,dir_fd=parent,follow_symlinks=False))!=stamp(st):raise ValueError("named input differs")
        return (path,fds,parents,st)
    except BaseException:
        for fd in reversed(fds):os.close(fd)
        raise
def validate(opened):
    path,fds,parents,st=opened
    if stamp(os.fstat(fds[-1]))!=stamp(st) or stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))!=stamp(st):raise ValueError("input changed")
    for parent,name,fd,identity in reversed(parents):
        if directory(os.fstat(fd))!=identity or directory(os.stat(name,dir_fd=parent,follow_symlinks=False))!=identity:raise ValueError("parent changed")
def close(opened):
    for fd in reversed(opened[1]):os.close(fd)
def read(path,maximum):
    o=owned_open(path,maximum)
    try:
        parts=[];total=0
        while True:
            check();b=os.read(o[1][-1],min(1<<20,maximum+1-total))
            if not b:break
            parts.append(b);total+=len(b)
            if total>maximum:raise ValueError("full read bound")
        raw=b"".join(parts);validate(o)
        if len(raw)!=o[3].st_size:raise ValueError("full read extent")
        return raw
    finally:close(o)
def save(path,raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        view=memoryview(raw)
        while view:
            check();n=os.write(fd,view)
            if n<=0:raise OSError("short durable output")
            view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)
    if read(path,len(raw))!=raw:raise ValueError("durable full readback differs")
    return pin(raw)
def exact_json(raw):
    def pairs(v):
        r={}
        for k,x in v:
            if k in r:raise ValueError("duplicate JSON field")
            r[k]=x
        return r
    return json.loads(raw,object_pairs_hook=pairs)
def allowed(url):
    p=urllib.parse.urlsplit(url)
    host=p.hostname or ""
    return (p.scheme=="https" and p.username is None and p.password is None
            and p.port in (None,443) and not p.fragment
            and (host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com"))
                 or host=="objects.githubusercontent.com"))
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError("unexpected download redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def hash_fd(fd):
    h=hashlib.sha256();total=0;os.lseek(fd,0,os.SEEK_SET)
    while True:
        check();b=os.read(fd,1<<20)
        if not b:break
        h.update(b);total+=len(b)
    return {"bytes":total,"sha256":h.hexdigest()}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):return None
def api(path,redirect=False):
    check()
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\n" in token or "\r" in token:raise ValueError("one API credential required")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-D9d-artifact-observer"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(request,timeout=min(30,max(.001,DEADLINE-time.monotonic()))) as response:
            if redirect or response.status!=200:raise ValueError("unexpected fixed API response")
            raw=response.read((4<<20)+1);check()
            if len(raw)>4<<20:raise ValueError("fixed API metadata extent")
            return exact_json(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            location=error.headers["Location"]
            if not allowed(location):raise ValueError("unapproved official artifact redirect")
            return location
        raise RuntimeError("fixed GitHub API status "+str(error.code)) from None

import gzip
REPO="TrillionniumFoundation/Hepta"
HEAD="336e13dae3f4ed17d68a2ba4844a8156b5f1e8d2"
TREE="313bffc41715853c314e41677192d3a1b04ec317"
RUN=47128009539
JOB=144329651822
ART=15733172256
EXPECTED={"bytes":28269275,"sha256":"4a260056ea4c0e90ab5038289d311d22bec2a9ef012698d8dc0f1bb6e5bac082"}
PREFIX="opcode-native-readback-v1/"
KEEP=("report.json","per-case-costs.json","original-member-index.json","native-member-index.json","complete-reports.json.gz","official-metadata.json")
def need(ok,label):
    check()
    if not ok:raise ValueError(label)
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()

CUSTODY_BRANCH="codex/evidence-qualification-opcode-native-custody-20261203-a0c846c577cc-v1"
def request_json(method,path,value=None):
    check()
    if method=="POST":
        if path not in ("git/blobs","git/trees","git/commits","git/refs"):raise ValueError("fixed Git publication endpoints only")
        if path=="git/refs" and value.get("ref")!="refs/heads/"+CUSTODY_BRANCH:raise ValueError("one create-only evidence ref")
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("one Git credential")
    data=None if value is None else json.dumps(value,separators=(",",":")).encode()
    if data is not None and len(data)>2<<20:raise ValueError("bounded Git request")
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,data=data,method=method,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",
        "Content-Type":"application/json","User-Agent":"hepta-fixed-opcode-custody-export"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=min(30,max(.001,DEADLINE-time.monotonic()))) as response:
            if response.status not in ((201,) if method=="POST" else (200,)):raise ValueError("unexpected Git response")
            raw=response.read((4<<20)+1);check()
            if len(raw)>4<<20:raise ValueError("bounded Git metadata")
            return exact_json(raw)
    except urllib.error.HTTPError as error:
        if method=="GET" and path=="git/ref/heads/"+CUSTODY_BRANCH and error.code==404:return None
        raise RuntimeError("fixed Git endpoint HTTP "+str(error.code)) from None
def publish_blob(raw):
    need(type(raw) is bytes and len(raw)<=700*1024,"bounded ASCII custody blob")
    text=raw.decode("ascii")
    expected=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    value=request_json("POST","git/blobs",{"content":text,"encoding":"utf-8"})
    need(value["sha"]==expected,"actual Git blob identity")
    fetched=api("git/blobs/"+expected)
    need(fetched["sha"]==expected and fetched["size"]==len(raw) and fetched["encoding"]=="base64","actual complete Git blob metadata")
    actual=base64.b64decode(fetched["content"],validate=False)
    need(actual==raw and hashlib.sha1(b"blob "+str(len(actual)).encode()+b"\0"+actual).hexdigest()==expected,"fresh complete Git blob bytes")
    return expected
def main():
    need(len(sys.argv)==3 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolated fixed arguments")
    own=read(pathlib.Path(__file__).absolute(),65536);need(pin(own)["sha256"]==sys.argv[2],"full exporter source")
    out=pathlib.Path(sys.argv[1]).absolute();out.mkdir(mode=0o700)
    result={"schema":"hepta.opcode-readback-bounded-export.v1","passed":False,"native_executed":False,"observation_seconds":300}
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout);signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    try:
        commit=api("git/commits/"+HEAD);run=api("actions/runs/"+str(RUN));job=api("actions/jobs/"+str(JOB));meta=api("actions/artifacts/"+str(ART))
        need(commit["sha"]==HEAD and commit["tree"]["sha"]==TREE and [p["sha"] for p in commit["parents"]]==["9dd80f113053bc936a269be6214f7e1a6d355166"],"actual original readback commit")
        need(run["id"]==RUN and run["head_sha"]==HEAD and run["run_attempt"]==1 and run["status"]=="completed" and run["conclusion"]=="success","original successful readback run")
        need(job["id"]==JOB and job["run_id"]==RUN and job["head_sha"]==HEAD and job["status"]=="completed" and job["conclusion"]=="success","original successful readback job")
        need(meta["id"]==ART and meta["size_in_bytes"]==EXPECTED["bytes"] and meta["digest"]=="sha256:"+EXPECTED["sha256"] and meta["expired"] is False
             and meta["workflow_run"]["id"]==RUN and meta["workflow_run"]["head_sha"]==HEAD,"fixed complete artifact")
        url=api("actions/artifacts/"+str(ART)+"/zip",redirect=True);path=out/"official.zip";amount=0;h=hashlib.sha256()
        with urllib.request.build_opener(Redirect()).open(url,timeout=min(30,max(.001,DEADLINE-time.monotonic()))) as response,path.open("xb") as target:
            os.fchmod(target.fileno(),0o600)
            while True:
                check();raw=response.read(min(1<<20,EXPECTED["bytes"]+1-amount))
                if not raw:break
                target.write(raw);h.update(raw);amount+=len(raw);need(amount<=EXPECTED["bytes"],"artifact download bound")
            target.flush();os.fsync(target.fileno())
        need({"bytes":amount,"sha256":h.hexdigest()}==EXPECTED,"entire official download")
        held=owned_open(path,EXPECTED["bytes"]);selected={};raw_archive=None;index=[]
        try:
            need(hash_fd(held[1][-1])==EXPECTED,"entire actual file read")
            with os.fdopen(os.dup(held[1][-1]),"rb") as f,zipfile.ZipFile(f) as z:
                infos=z.infolist();need(len({x.filename for x in infos})==len(infos)<=128,"bounded unique member set")
                total=0
                for info in infos:
                    check();p=pathlib.PurePosixPath(info.filename);mode=(info.external_attr>>16)&65535
                    need(not p.is_absolute() and all(v not in (".","..") for v in p.parts) and "\\" not in info.filename and not info.flag_bits&1,"ordinary archive path")
                    need(stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR) and info.file_size<=64<<20,"ordinary bounded member")
                    retain=info.filename in {PREFIX+x for x in KEEP} or info.filename==PREFIX+"all-original-members.tar.xz"
                    parts=[];hh=hashlib.sha256();count=0
                    with z.open(info) as source:
                        while True:
                            check();raw=source.read(1<<20)
                            if not raw:break
                            hh.update(raw);count+=len(raw);total+=len(raw)
                            need(count<=info.file_size and total<=256<<20,"complete archive extent")
                            if retain:parts.append(raw)
                    need(count==info.file_size,"complete member")
                    row={"path":info.filename,"bytes":count,"sha256":hh.hexdigest(),"mode":mode,"crc32":info.CRC};index.append(row)
                    if retain:
                        value=b"".join(parts);need(pin(value)=={k:row[k] for k in ("bytes","sha256")},"retained bytes")
                        if info.filename==PREFIX+"all-original-members.tar.xz":raw_archive=value
                        else:selected[info.filename[len(PREFIX):]]=value
            validate(held);need(hash_fd(held[1][-1])==EXPECTED,"complete artifact after read");validate(held)
        finally:close(held)
        need(set(selected)==set(KEEP) and raw_archive is not None,"all actual original readback outputs")
        readback=exact_json(selected["report.json"])
        need(readback["passed"] is True and readback["native_executed"] is False and readback["native_calls"]==1040
             and readback["original_cases"]==170 and readback["all_original_cases_full_bytes_equal"] is True
             and readback["all_original_members_lossless_readback"] is True
             and readback["lossless_original_members_archive"]==pin(raw_archive),"original complete readback status and retained raw")
        metadata={"schema":"hepta.opcode-readback-complete-reports-export.v1","source_artifact":EXPECTED,"official":meta,"source_head":HEAD,
                  "original_full_member_index":index,"files":{name:{"pin":pin(raw),"base64":base64.b64encode(raw).decode()} for name,raw in selected.items()}}
        report_raw=gzip.compress(encoded(metadata),compresslevel=9,mtime=0);need(gzip.decompress(report_raw)==encoded(metadata),"complete report archive")
        parts_dir=out/"parts";parts_dir.mkdir(mode=0o700);chunks=[];items={}
        for name,raw in (("complete-reports.json.gz",report_raw),("all-original-members.tar.xz",raw_archive)):
            items[name]=pin(raw)
            for offset in range(0,len(raw),524288):
                check();data=raw[offset:offset+524288];row={"ordinal":len(chunks),"item":name,"offset":offset,"pin":pin(data),"base64":base64.b64encode(data).decode()}
                raw_row=encoded(row);filename="part-"+str(len(chunks)).rjust(3,"0")+".json";save(parts_dir/filename,raw_row)
                chunks.append({k:row[k] for k in ("ordinal","item","offset","pin")}|{"file":filename,"encoded":pin(raw_row)})
        need(0<len(chunks)<=64,"bounded complete chunk count")
        descriptor={"schema":"hepta.opcode-readback-chunks.v1","passed":True,"source_artifact":EXPECTED,"source_run":RUN,"source_job":JOB,"items":items,"chunks":chunks}
        descriptor_raw=encoded(descriptor);save(parts_dir/"descriptor.json",descriptor_raw)
        for name,expected in items.items():
            joined=b"".join(base64.b64decode(exact_json(read(parts_dir/c["file"],1<<20))["base64"],validate=True) for c in chunks if c["item"]==name)
            need(pin(joined)==expected,"complete chunk reconstruction")
        need(read(pathlib.Path(__file__).absolute(),65536)==own,"exporter unchanged")
        need(request_json("GET","git/ref/heads/"+CUSTODY_BRANCH) is None,"create-only evidence ref must not pre-exist")
        tree_entries=[];remote_chunks=[]
        for chunk in chunks:
            data=exact_json(read(parts_dir/chunk["file"],1<<20))
            body=base64.b64decode(data["base64"],validate=True)
            need(pin(body)==chunk["pin"],"actual original chunk bytes")
            carrier=base64.b64encode(body);sha=publish_blob(carrier);name="raw/part-"+str(chunk["ordinal"]).rjust(3,"0")+".base64"
            tree_entries.append({"path":name,"mode":"100644","type":"blob","sha":sha})
            remote_chunks.append({k:v for k,v in chunk.items() if k not in ("file","encoded")}|{"path":name,"git_blob":sha,"carrier":pin(carrier)})
        index={"schema":"hepta.opcode-native-lossless-git-custody.v1","source_readback_run":RUN,"source_readback_job":JOB,
               "source_readback_head":HEAD,"source_artifact":EXPECTED,"source_artifact_id":ART,
               "original_native_run":47125282381,"original_native_job":144319867095,
               "original_native_head":"9dd80f113053bc936a269be6214f7e1a6d355166",
               "fixed_source_commit":"93dc38752bc4300664d57aee58086a7c6d92fda8",
               "fixed_source_tree":"7b48fe7bda828f7fc28f110ce84f04d6b3afcef3",
               "reader":pin(own),"items":items,"chunks":remote_chunks,"all_chunk_bytes_read_back_from_Git":True,
               "native_executed":False,"whole_cold_qualified":False,"product_or_existing_refs_changed":False,
               "scope":"Lossless logical bytes of every original native artifact member plus complete original readback reports; original official ZIP metadata and every member mode are retained in the reports."}
        index_raw=encoded(index);index_blob=publish_blob(index_raw);tree_entries.append({"path":"index.json","mode":"100644","type":"blob","sha":index_blob})
        tree=request_json("POST","git/trees",{"tree":tree_entries});tree_sha=tree["sha"]
        fetched_tree=api("git/trees/"+tree_sha+"?recursive=1")
        want={e["path"]:{k:e[k] for k in ("mode","type","sha")} for e in tree_entries}
        got={e["path"]:{k:e[k] for k in ("mode","type","sha")} for e in fetched_tree["tree"] if e["type"]!="tree"}
        need(fetched_tree["sha"]==tree_sha and fetched_tree["truncated"] is False and got==want,"entire data-only Git tree")
        commit=request_json("POST","git/commits",{"message":"evidence: preserve complete fixed opcode experiment raw bytes and per-case costs",
                  "tree":tree_sha,"parents":[HEAD]})
        commit_sha=commit["sha"];fetched_commit=api("git/commits/"+commit_sha)
        need(fetched_commit["sha"]==commit_sha and fetched_commit["tree"]["sha"]==tree_sha and [p["sha"] for p in fetched_commit["parents"]]==[HEAD],"actual data-only custody commit")
        result.update(custody_tree=tree_sha,custody_commit=commit_sha,index_git_blob=index_blob,index=pin(index_raw),remote_chunks=len(remote_chunks))
        save(out/"publication-before-ref.json",encoded(result))
        ref=request_json("POST","git/refs",{"ref":"refs/heads/"+CUSTODY_BRANCH,"sha":commit_sha})
        fresh=request_json("GET","git/ref/heads/"+CUSTODY_BRANCH)
        need(ref["ref"]=="refs/heads/"+CUSTODY_BRANCH and ref["object"]["sha"]==commit_sha and fresh["object"]["sha"]==commit_sha,"actual create-only evidence ref")
        need(read(pathlib.Path(__file__).absolute(),65536)==own,"exporter source after complete publication")
        result.update(passed=True,descriptor=pin(descriptor_raw),items=items,chunks=len(chunks),full_artifact_readback=True,
                      all_exported_bytes_roundtrip_equal=True,all_remote_chunks_full_readback=True,custody_branch=CUSTODY_BRANCH,
                      elapsed_seconds=time.monotonic()-START)
        save(out/"report.json",encoded(result));check()
        print("OPCODE_EXPORT_INDEX "+base64.b64encode(index_raw).decode(),flush=True);check()
        print("OPCODE_EXPORT_TERMINAL "+json.dumps(result,sort_keys=True),flush=True);check()
    except BaseException as e:
        signal.setitimer(signal.ITIMER_REAL,0);message=str(e)
        if "https://" in message or "http://" in message:message="network failure; private URL not exported"
        result.update(passed=False,error_type=type(e).__name__,error=message,elapsed_seconds=time.monotonic()-START)
        raw=encoded(result)
        with (out/"HOLD.json").open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
        print("OPCODE_EXPORT_HOLD "+json.dumps({"error_type":type(e).__name__,"error":message}),flush=True);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
