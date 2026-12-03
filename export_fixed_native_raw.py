"""Preserve fixed completed official artifacts in one new data-only Git branch."""
from __future__ import annotations
import argparse,base64,hashlib,io,json,os,pathlib,signal,sys,time,types,urllib.request,urllib.error,zipfile
START=time.monotonic()
REPO="TrillionniumFoundation/Hepta"
REPO_ID=1432132756
HELPER={"bytes":32829,"sha256":"4a2937190e2fd2b9672c3b827ffd4f3fad0423ad1ac47565b53a6ec13aad3bbd"}
CHUNK=512<<10
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def git_id(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    for key in ("output","manifest","helper"):ap.add_argument("--"+key,type=pathlib.Path,required=True)
    for key in ("manifest-sha256","self-sha256","observer-commit"):ap.add_argument("--"+key,required=True)
    a=ap.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise ValueError("isolated unoptimized observer")
    helper_raw=a.helper.read_bytes()
    if pin(helper_raw)!=HELPER:raise ValueError("original complete helper identity")
    c=types.ModuleType("retained_readback");c.__file__=str(a.helper)
    exec(compile(helper_raw,str(a.helper),"exec"),c.__dict__)
    c.START=START;c.DEADLINE=START+300
    out=a.output.absolute();out.mkdir(mode=0o700)
    result={"schema":"hepta.fixed-preflight-artifact-git-custody.v1","passed":False,"budget_seconds":300,
            "native_executed":False,"product_qualification":False,"original_outcomes_unchanged":True,
            "artifacts":[],"chunks":[],"data_ref_created":False}
    signal.signal(signal.SIGALRM,c.timeout);signal.signal(signal.SIGTERM,c.timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,c.DEADLINE-time.monotonic()))
    def request(method,path,payload=None,missing=False):
        c.check()
        c.need(method in ("GET","POST"),"only exact create/read API")
        body=None if payload is None else c.encoded(payload)
        token=os.environ["GITHUB_TOKEN"]
        c.need(token and "\r" not in token and "\n" not in token,"credential shape")
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                 "X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-preflight-byte-custody"}
        if body is not None:headers["Content-Type"]="application/json"
        req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,data=body,headers=headers,method=method)
        try:
            with urllib.request.build_opener(c.NoRedirect()).open(req,timeout=min(30,max(.001,c.DEADLINE-time.monotonic()))) as response:
                c.need(response.status==(201 if method=="POST" else 200),"expected API status")
                raw=response.read((4<<20)+1);c.need(len(raw)<=4<<20,"bounded complete API response")
                return c.exact_json(raw)
        except urllib.error.HTTPError as e:
            if method=="GET" and missing and e.code==404:return None
            raise RuntimeError("fixed Git API status "+str(e.code)) from None
    def blob(raw):
        s=raw.decode("ascii")
        made=request("POST","git/blobs",{"encoding":"utf-8","content":s})
        want=git_id(raw);c.need(made["sha"]==want,"actual created blob identity")
        got=request("GET","git/blobs/"+want)
        c.need(got["encoding"]=="base64" and got["size"]==len(raw),"returned blob shape")
        back=base64.b64decode("".join(got["content"].split()),validate=True)
        c.need(back==raw and git_id(back)==want,"whole fresh blob bytes")
        return want
    try:
        own=c.read(pathlib.Path(__file__).absolute(),65536)
        c.need(pin(own)["sha256"]==a.self_sha256,"complete observer self identity")
        raw_manifest=c.read(a.manifest.absolute(),65536)
        c.need(pin(raw_manifest)["sha256"]==a.manifest_sha256,"exact fixed input manifest")
        manifest=c.exact_json(raw_manifest)
        c.need(set(manifest)=={"schema","branch","artifacts"} and manifest["schema"]=="hepta.fixed-preflight-artifact-git-input.v1","exact manifest fields")
        branch=manifest["branch"]
        c.need(branch=="codex/evidence-preflight-zero-full170-raw-custody-20261203-a0c846c577cc-v1","only new fixed custody ref")
        c.need(request("GET","git/ref/heads/"+branch,missing=True) is None,"create-only absent data ref")
        observer=request("GET","git/commits/"+a.observer_commit)
        c.need(observer["sha"]==a.observer_commit and len(a.observer_commit)==40,"actual isolated observer commit")
        inputs=manifest["artifacts"]
        c.need(type(inputs) is list and 1<=len(inputs)<=2 and len({x["id"] for x in inputs})==len(inputs),"one or two distinct fixed actual artifacts")
        tree=[];files=[];full_metadata=[]
        for ordinal,item in enumerate(inputs):
            c.need(set(item)=={"id","name","run","job","head","conclusion","bytes","sha256"},"exact artifact fields")
            c.need(item["conclusion"] in ("success","failure","cancelled") and 0<item["bytes"]<=128<<20,"explicit original terminal and artifact extent")
            run=request("GET","actions/runs/"+str(item["run"]));job=request("GET","actions/jobs/"+str(item["job"]))
            meta=request("GET","actions/artifacts/"+str(item["id"]))
            c.need(run["id"]==item["run"] and run["head_sha"]==item["head"] and run["run_attempt"]==1
                   and run["status"]=="completed" and run["conclusion"]==item["conclusion"]
                   and run["repository"]["id"]==REPO_ID and run["repository"]["full_name"]==REPO,"actual original terminal identity")
            c.need(job["id"]==item["job"] and job["run_id"]==item["run"] and job["head_sha"]==item["head"]
                   and job["status"]=="completed" and job["conclusion"]==item["conclusion"],"actual original job identity")
            wanted={k:item[k] for k in ("bytes","sha256")}
            c.need(meta["id"]==item["id"] and meta["name"]==item["name"] and meta["size_in_bytes"]==item["bytes"]
                   and meta["digest"]=="sha256:"+item["sha256"] and meta["expired"] is False
                   and meta["workflow_run"]["id"]==item["run"] and meta["workflow_run"]["head_sha"]==item["head"]
                   and meta["workflow_run"]["repository_id"]==REPO_ID,"complete fixed official metadata")
            full_metadata.append({"run":run,"job":job,"artifact":meta})
            path=out/("artifact-"+str(item["id"])+".zip")
            url=c.api("actions/artifacts/"+str(item["id"])+"/zip",redirect=True)
            total=0;digest=hashlib.sha256()
            with urllib.request.build_opener(c.Redirect()).open(url,timeout=min(30,max(.001,c.DEADLINE-time.monotonic()))) as response,path.open("xb") as f:
                os.fchmod(f.fileno(),0o600)
                while True:
                    c.check();raw=response.read(min(1<<20,item["bytes"]+1-total))
                    if not raw:break
                    total+=len(raw);digest.update(raw);f.write(raw);c.need(total<=item["bytes"],"download exact extent")
                f.flush();os.fsync(f.fileno())
            c.need({"bytes":total,"sha256":digest.hexdigest()}==wanted,"whole downloaded original artifact")
            opened=c.owned_open(path,item["bytes"])
            try:
                fd=opened[1][-1];c.need(c.hash_fd(fd)==wanted,"whole held official before")
                with os.fdopen(os.dup(fd),"rb") as stream,zipfile.ZipFile(stream) as z:
                    member_rows,decoded=c.zip_members(z,128<<20,lambda info,raw,row:None)
                c.validate(opened);c.need(c.hash_fd(fd)==wanted,"whole held official after member CRC/SHA")
                os.lseek(fd,0,os.SEEK_SET);parts=[];rejoined=hashlib.sha256();offset=0
                while offset<item["bytes"]:
                    c.check();raw=os.read(fd,min(CHUNK,item["bytes"]-offset));c.need(bool(raw),"no short archive FD")
                    carrier=base64.b64encode(raw)+b"\n";oid=blob(carrier)
                    name="artifact-"+str(item["id"])+"/part-"+str(len(parts)).zfill(4)+".base64"
                    entry={"path":name,"mode":"100644","type":"blob","sha":oid};tree.append(entry)
                    row={"path":name,"blob":oid,"offset":offset,"raw":pin(raw),"carrier":pin(carrier)}
                    parts.append(row);result["chunks"].append(row);rejoined.update(raw);offset+=len(raw)
                    c.save(out/("chunk-"+str(len(result["chunks"])).zfill(4)+".json"),c.encoded(row))
                c.need(not os.read(fd,1) and offset==item["bytes"] and rejoined.hexdigest()==item["sha256"],"entire ordered chunk domain")
                c.validate(opened);c.need(c.hash_fd(fd)==wanted,"complete original artifact unchanged after external readback");c.validate(opened)
            finally:c.close(opened)
            member_raw=c.encoded({"artifact":item,"members":member_rows,"decoded_bytes":decoded})
            member_oid=blob(member_raw);member_path="artifact-"+str(item["id"])+"/complete-member-pins.json"
            tree.append({"path":member_path,"mode":"100644","type":"blob","sha":member_oid})
            item_result={"source":item,"parts":parts,"members":{"path":member_path,"blob":member_oid,**pin(member_raw)},
                         "all_original_members_CRC_SHA":True,"official_before_after_equal":True}
            files.append(item_result);result["artifacts"].append(item_result)
        metadata_raw=c.encoded(full_metadata);metadata_oid=blob(metadata_raw)
        tree.append({"path":"official-metadata.json","mode":"100644","type":"blob","sha":metadata_oid})
        c.need(c.read(a.manifest.absolute(),65536)==raw_manifest and c.read(pathlib.Path(__file__).absolute(),65536)==own
               and c.read(a.helper.absolute(),65536)==helper_raw,"all three observer inputs unchanged")
        index={"schema":"hepta.preflight-zero-table-native-official-raw-index.v1","observer":pin(own),"retained_helper":HELPER,
               "input_manifest":pin(raw_manifest),"observer_commit":a.observer_commit,"budget_seconds":300,
               "native_executed":False,"product_qualification":False,"original_outcomes_unchanged":True,"artifacts":files,
               "official_metadata":{"blob":metadata_oid,**pin(metadata_raw)}}
        index_raw=c.encoded(index);index_oid=blob(index_raw)
        tree.append({"path":"index.json","mode":"100644","type":"blob","sha":index_oid})
        made_tree=request("POST","git/trees",{"tree":tree})
        read_tree=request("GET","git/trees/"+made_tree["sha"]+"?recursive=1")
        c.need(not read_tree["truncated"],"complete newly created custody tree")
        expected={(e["path"],e["mode"],e["type"],e["sha"]) for e in tree}
        actual={(e["path"],e["mode"],e["type"],e["sha"]) for e in read_tree["tree"] if e["type"]=="blob"}
        c.need(actual==expected and len(actual)==len(tree),"exact data-only tree no source or workflows")
        commit=request("POST","git/commits",{"message":"Retain fixed original zero-table native artifact bytes",
            "tree":made_tree["sha"],"parents":[a.observer_commit]})
        fresh=request("GET","git/commits/"+commit["sha"])
        c.need(fresh["tree"]["sha"]==made_tree["sha"] and [p["sha"] for p in fresh["parents"]]==[a.observer_commit],"exact new data commit")
        c.need(request("GET","git/ref/heads/"+branch,missing=True) is None,"still create-only absent ref")
        created=request("POST","git/refs",{"ref":"refs/heads/"+branch,"sha":commit["sha"]})
        result["data_ref_created"]=True
        back=request("GET","git/ref/heads/"+branch)
        c.need(created["object"]["sha"]==back["object"]["sha"]==commit["sha"],"actual create-only data ref")
        result.update(passed=True,index={"blob":index_oid,**pin(index_raw)},commit=commit["sha"],tree=made_tree["sha"],
                      branch=branch,elapsed_seconds=time.monotonic()-START)
        c.save(out/"report.json",c.encoded(result));c.need(c.read(out/"report.json",4<<20)==c.encoded(result),"complete final durable readback")
        c.check();print(json.dumps({"passed":True,"index":result["index"],"head":result["commit"],"tree":result["tree"],
                     "artifacts":len(files),"chunks":len(result["chunks"]),"elapsed_seconds":time.monotonic()-START}),flush=True);c.check()
    except BaseException as error:
        signal.setitimer(signal.ITIMER_REAL,0)
        result.update(passed=False,error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
        if len(raw)>2<<20:raise RuntimeError("bounded HOLD extent") from error
        with (out/"HOLD.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        print(json.dumps({"passed":False,"error_type":type(error).__name__,"error":str(error),
                          "data_ref_created":result["data_ref_created"]}),flush=True)
        raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
