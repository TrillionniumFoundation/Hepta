#!/usr/bin/env python3
"""Fixed four-ref maintenance. No product code or qualification is executed."""
import argparse, hashlib, json, os, pathlib, re, signal, stat, subprocess, sys, time, urllib.error, urllib.request, zipfile

REPOSITORY = "TrillionniumFoundation/Hepta"
REMOTE_URL = "https://github.com/TrillionniumFoundation/Hepta.git"
SOURCE = "cc5541adf0df073aec3aee7b365f927320466792"
SOURCE_TREE = "14cbb91e876f5e1584d450d7125b80dd6b6ccdd8"
CARRIER = "refs/heads/audit/hia-core-four-ancestor-retirement-5ff1fe7-h55-v1"
ANCHOR = "refs/heads/audit/hia-core-b1-source143-5ff1fe7-h48-v1"
ANCHOR_OID = "8d74d9ee30c6ac61a7dc6051724a5614f0a524dc"
MAIN = "refs/heads/main"
TARGETS = {
 "refs/heads/audit/hia-runtime-pair-21328-e54-journal-r7-bb66": "7387fa23710f93e4ee3901ab9d0e4475e01d7cf7",
 "refs/heads/codex/hia-rx-json-terminal-7b17-h17": "b1bae8b2c48a723110ada383cf46f97c8063c33a",
 "refs/heads/work/hia-located-chunks-20261221-a79e": "b4c9b820c37a8aa3137ba40ce019953e213edf10",
 "refs/heads/work/hia-native-worker-source-recovery-7f-20261222-a79e": "dffbeefc59eb3f0188a538263a039c586387c45d",
}
BASE_DIR = ".github/hia-four-ancestor-retirement"
WORKFLOW = ".github/workflows/hia-four-ancestor-retirement.yml"
GENERAL = ("hia-author-tools.yml", "hia-core.yml", "hia-cross-host-preflight.yml",
           "hia-formal.yml", "hia-module-mcp.yml", "hia-native-platforms.yml")
CHANGED = sorted([f".github/workflows/{n}" for n in GENERAL] +
                 [f"{BASE_DIR}/retire.py", f"{BASE_DIR}/contract.json", WORKFLOW])
CONTRACT = {
 "schema":"hia.four-exact-ancestor-retirement.v1", "repository":REPOSITORY,
 "source":SOURCE, "source_tree":SOURCE_TREE, "carrier":CARRIER,
 "anchor":{"ref":ANCHOR,"oid":ANCHOR_OID}, "targets":TARGETS,
 "protected_refs":[MAIN,ANCHOR,CARRIER], "allowed_changed_paths":CHANGED,
 "attempt":1, "delete_attempts":1, "restore_attempts":1,
 "restore_only":"definite successful deletion, confirmed unsafe main, all four still absent",
 "unknown_write_ack":"readonly reconciliation only; never repeat deletion or restore",
 "source_and_native_calls":0, "no_op_main_refspec_is_lease":False,
}
class Refusal(RuntimeError): pass
def require(condition, label):
    if not condition: raise Refusal(label)
def jb(value): return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def oid(value): return type(value) is str and re.fullmatch(r"[0-9a-f]{40}",value) is not None
def fields(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def pin_file(path):
    path=pathlib.Path(path); before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,"non-regular evidence")
    h=hashlib.sha256(); n=0
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:
        require(fields(os.fstat(f.fileno()))==fields(before),"evidence changed before read")
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b); n+=len(b)
        require(fields(os.fstat(f.fileno()))==fields(before),"evidence changed while reading")
    require(fields(path.lstat())==fields(before) and n==before.st_size,"evidence changed after read")
    return {"bytes":n,"sha256":h.hexdigest()}
def read_file(path):
    p=pathlib.Path(path); before=pin_file(p); b=p.read_bytes()
    require(len(b)==before["bytes"] and hashlib.sha256(b).hexdigest()==before["sha256"],"evidence read drift")
    require(pin_file(p)==before,"evidence post-read drift"); return b
def strict_json(b):
    def pairs(rows):
        d={}
        for k,v in rows:
            require(k not in d,"duplicate JSON key");d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs)
def write_new(path,b):
    p=pathlib.Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb")as f:f.write(b);f.flush();os.fsync(f.fileno())
    return pin_file(p)
class Recorder:
    def __init__(self,root):
        self.root=pathlib.Path(root);self.root.mkdir(mode=0o700,parents=True,exist_ok=False)
        self.paths=[];self.count=0
    def reserve(self,name):
        require(name not in self.paths and ".." not in pathlib.PurePosixPath(name).parts,"duplicate/unsafe evidence path")
        p=self.root/name;require(not p.exists() and not p.is_symlink(),"existing evidence")
        self.paths.append(name);return p
    def put(self,name,value,raw=False):
        p=self.reserve(name);write_new(p,value if raw else jb(value));return p
    def seal(self):
        rows=[dict(path=n,**pin_file(self.root/n))for n in sorted(self.paths) if (self.root/n).exists()]
        write_new(self.root/"MANIFEST.json",jb({"files":rows}))
        return rows
class Git:
    def __init__(self,repo,rec,remote="origin",local_test=False):
        self.repo=pathlib.Path(repo);self.rec=rec;self.remote=remote
        self.hooks=rec.root.parent/(rec.root.name+"-empty-hooks");self.hooks.mkdir(mode=0o700,exist_ok=False)
        self.base=["git","-c","core.hooksPath="+str(self.hooks),"-c","push.followTags=false",
                   "-c","push.default=nothing","-c","remote.origin.mirror=false","-c","submodule.recurse=false",
                   "-C",str(self.repo)]
        self.env=os.environ.copy()
        for k in list(self.env):
            if k.startswith(("GIT_TRACE","GIT_CONFIG")) or k in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES","GIT_REPLACE_REF_BASE","GIT_CURL_VERBOSE","GIT_TEMPLATE_DIR","GIT_EXEC_PATH","GIT_PROXY_COMMAND","GIT_SSH","GIT_SSH_COMMAND","GIT_ASKPASS"):
                self.env.pop(k,None)
        self.env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS="1",
                        GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0")
        if not local_test:
            self.base[1:1]=["-c","protocol.file.allow=never","-c","protocol.ext.allow=never"]
        self.local_test=local_test
    def call(self,label,args,input_bytes=None,input_path=None,timeout=300):
        self.rec.count+=1;name=f"{self.rec.count:04d}-{label}"
        require(input_bytes is None or input_path is None,"two Git stdin sources")
        if input_bytes is not None:self.rec.put(name+".stdin",input_bytes,True)
        op=self.rec.reserve(name+".stdout");ep=self.rec.reserve(name+".stderr")
        argv=self.base+list(args);self.rec.put(name+".argv.json",argv)
        start=time.monotonic_ns();timed=False;term=False;kill=False;p=None
        source=open(input_path,"rb")if input_path is not None else subprocess.PIPE
        try:
            with open(op,"xb")as out,open(ep,"xb")as err:
                p=subprocess.Popen(argv,stdin=source,stdout=out,stderr=err,env=self.env,start_new_session=True)
                try:p.communicate(input=input_bytes,timeout=timeout)
                except subprocess.TimeoutExpired:
                    timed=True;term=True
                    try:os.killpg(p.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    try:p.communicate(timeout=3)
                    except subprocess.TimeoutExpired:
                        kill=True
                        try:os.killpg(p.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                        p.communicate(timeout=3)
        finally:
            if input_path is not None:source.close()
        result={"argv":argv,"returncode":p.returncode,"timed_out":timed,"term_sent":term,"kill_sent":kill,
                "leader_reaped":p.returncode is not None,"elapsed_ns":time.monotonic_ns()-start,
                "stdout":dict(path=op.name,**pin_file(op)),"stderr":dict(path=ep.name,**pin_file(ep))}
        self.rec.put(name+".result.json",result)
        return result,op,ep
    def read(self,label,args,input_bytes=None):
        r,p,_=self.call(label,args,input_bytes)
        require(r["returncode"]==0 and not r["timed_out"],"Git read failed: "+label)
        return read_file(p)
    def snapshot(self,label):
        b=self.read(label,["ls-remote",self.remote]);out={}
        for line in b.decode("ascii").splitlines():
            values=line.split("\t");require(len(values)==2 and oid(values[0]),"invalid ref advertisement")
            sha,ref=values;require(ref not in out,"duplicate advertised ref");out[ref]=sha
        return out
    def admit_remote(self):
        url=self.read("origin-url",["remote","get-url",self.remote]).decode().strip()
        if not self.local_test:require(url in (REMOTE_URL,REMOTE_URL[:-4]),"wrong repository URL")
        require(self.read("no-shallow",["rev-parse","--is-shallow-repository"]).strip()==b"false","shallow repository")
        require(self.read("no-replace",["for-each-ref","--format=%(refname)","refs/replace"])==b"","replacement refs")
        for label,key in (("no-pushurl",r"^remote\.origin\.pushurl$"),("no-url-rewrite",r"^url\..*\.(insteadof|pushinsteadof)$")):
            r,p,_=self.call(label,["config","--local","--get-regexp",key])
            require(r["returncode"]==1 and read_file(p)==b"","unexpected remote URL override")
    def fetch(self,roots,label):
        require(roots and all(oid(x)for x in roots),"invalid requested OID")
        r,_,_=self.call(label,["fetch","--no-tags","--no-recurse-submodules","--filter=tree:0",self.remote,*sorted(set(roots))],timeout=600)
        require(r["returncode"]==0 and not r["timed_out"],"ordinary metadata fetch failed")
    def graph(self,roots,label):
        self.fetch(roots,label+"-fetch")
        lines=self.read(label+"-parents",["rev-list","--parents","--topo-order","--stdin"],("\n".join(roots)+"\n").encode()).decode().splitlines()
        expected=[x.split()for x in lines];ids=[x[0]for x in expected]
        require(len(ids)==len(set(ids)) and all(oid(x)for row in expected for x in row),"bad parent inventory")
        raw=self.read(label+"-raw",["cat-file","--batch"],("\n".join(ids)+"\n").encode())
        rows=parse_commit_batch(raw);require(sorted([k,*v["parents"]]for k,v in rows.items())==sorted(expected),"raw parent mismatch")
        require(all(x in rows for x in roots),"root missing")
        self.rec.put(label+"-graph.json",{k:v for k,v in sorted(rows.items())});return rows
    def push(self,targets,restore=False):
        leases=["--force-with-lease="+ref+":"+(""if restore else sha)for ref,sha in sorted(targets.items())]
        specs=[(sha if restore else "")+":"+ref for ref,sha in sorted(targets.items())]
        return self.call("restore"if restore else"delete",["push","--atomic","--porcelain",*leases,self.remote,*specs],timeout=180)
def parse_commit_batch(raw):
    out={};pos=0
    while pos<len(raw):
        end=raw.index(b"\n",pos);head=raw[pos:end].split();require(len(head)==3 and head[1]==b"commit","non-commit batch row")
        sha=head[0].decode();n=int(head[2]);pos=end+1;body=raw[pos:pos+n];pos+=n
        require(len(body)==n and raw[pos:pos+1]==b"\n","truncated commit");pos+=1
        require(oid(sha) and sha not in out and hashlib.sha1(b"commit "+str(n).encode()+b"\0"+body).hexdigest()==sha,"bad commit OID")
        h=body.split(b"\n\n",1)[0].splitlines()
        parents=[x[7:].decode()for x in h if x.startswith(b"parent ")]
        trees=[x[5:].decode()for x in h if x.startswith(b"tree ")]
        require(len(trees)==1 and oid(trees[0])and all(oid(x)for x in parents),"bad commit headers")
        out[sha]={"parents":parents,"tree":trees[0]}
    require(all(x in out for v in out.values()for x in v["parents"]),"incomplete raw parent closure")
    return out
def reach(rows,start):
    require(start in rows,"missing ancestry start");seen=set();todo=[start]
    while todo:
        x=todo.pop()
        if x in seen:continue
        require(x in rows,"missing ancestor");seen.add(x);todo.extend(rows[x]["parents"])
    return seen
def observed_delta(before,after,excluded=()):
    return [{"ref":r,"before":before.get(r),"after":after.get(r),"attribution":"not inferred"}for r in sorted(set(before)|set(after))if r not in excluded and before.get(r)!=after.get(r)]
def parse_push_deleted(raw,targets):
    found=[]
    for line in raw.decode("utf-8","strict").splitlines():
        fields_=line.split("\t")
        if len(fields_)==3:
            require(fields_[0]=="-" and fields_[2]=="[deleted]","unexpected push status")
            require(fields_[1].startswith(":"),"non-deletion refspec in acknowledgment")
            found.append(fields_[1][1:])
    require(sorted(found)==sorted(targets) and len(found)==4,"missing/extra deletion acknowledgments")
def retire_transaction(git,admitted,targets,anchor_ref,anchor_oid,marker):
    """Real mutations are confined to targets. Callers must release the upload gate first."""
    require(len(targets)==4 and MAIN not in targets and anchor_ref not in targets,"invalid target set")
    require(all(oid(v)for v in targets.values()),"bad target head")
    require(all(admitted.get(r)==s for r,s in targets.items())and oid(admitted.get(MAIN)),"bad admitted snapshot")
    before=git.snapshot("last-read")
    require(oid(admitted.get(CARRIER)) and CARRIER not in targets,"missing protected carrier")
    protected={MAIN:admitted[MAIN],CARRIER:admitted[CARRIER],anchor_ref:anchor_oid,**targets}
    require(all(before.get(r)==s for r,s in protected.items()),"pre-delete protected-ref drift")
    write_new(marker,jb({"kind":"delete-attempt","main":admitted[MAIN],"targets":targets}))
    result,out,_=git.push(targets)
    report={"delete":result,"delete_attempts":1,"restore_attempts":0,"source_native_calls":0,"main_atomic_lease":False}
    # Every acknowledgment failure is read-only from this point.
    if result["returncode"]!=0 or result["timed_out"]:
        try:
            after=git.snapshot("ack-failure-reconciliation");report["observed_refs"]=after
            unchanged=all(after.get(r)==s for r,s in targets.items())
            report["status"]="DELETE_REJECTED_NO_TARGET_CHANGE_OBSERVED"if unchanged else"UNKNOWN_DELETE_ACKNOWLEDGMENT"
        except Exception as exc:report.update(status="UNKNOWN_DELETE_ACKNOWLEDGMENT",reconciliation_error=type(exc).__name__+": "+str(exc))
        return report
    try:parse_push_deleted(read_file(out),targets)
    except Exception as exc:
        report.update(status="UNKNOWN_DELETE_ACKNOWLEDGMENT",acknowledgment_error=str(exc))
        try:report["observed_refs"]=git.snapshot("unexpected-ack-reconciliation")
        except Exception as inner:report["reconciliation_error"]=str(inner)
        return report
    first=git.snapshot("post-delete-first")
    if any(r in first for r in targets):
        report.update(status="TARGET_RECREATED_AFTER_DELETION",observed_refs=first);return report
    main1=first.get(MAIN);require(oid(main1),"post-delete main absent")
    rows=git.graph([main1],"post-main");anc=reach(rows,main1)
    safe=admitted[MAIN]in anc and all(s in anc for s in targets.values())
    second=git.snapshot("post-delete-second")
    report.update(post_first=first,post_second=second,unattributed_other_ref_changes=observed_delta(before,second,targets))
    if any(second.get(r)!=first.get(r)for r in (MAIN,CARRIER,anchor_ref,*targets)):
        report["status"]="POST_DELETE_PROTECTED_STATE_MOVED";return report
    if safe:
        stable_anchors=second.get(anchor_ref)==anchor_oid and second.get(CARRIER)==admitted[CARRIER]
        report["status"]="RETIRED"if stable_anchors else"ANCHOR_MOVED_AFTER_DELETION"
        report["main_fast_forwarded"]=main1!=admitted[MAIN];return report
    # Definite successful deletion + fully verified unsafe main + all names still absent.
    require(all(r not in second for r in targets),"restoration names no longer absent")
    write_new(pathlib.Path(marker).with_name("restore-attempt.json"),jb({"targets":targets,"unsafe_main":main1}))
    restored,_,_=git.push(targets,restore=True);report["restore_attempts"]=1;report["restore"]=restored
    final=git.snapshot("restoration-readback");report["restoration_refs"]=final
    if restored["returncode"]==0 and not restored["timed_out"]and all(final.get(r)==s for r,s in targets.items()):
        report["status"]="RESTORED_AFTER_CONFIRMED_UNSAFE_MAIN"
    else:report["status"]="RESTORATION_REJECTED_OR_UNKNOWN"
    return report

def verify_object_batch(path,expected):
    seen={};before=pin_file(path)
    with open(path,"rb")as f:
        while True:
            line=f.readline()
            if not line:break
            h=line.rstrip(b"\n").split();require(len(h)==3,"bad object batch header")
            sha,kind,n=h[0].decode(),h[1].decode(),int(h[2])
            require(sha in expected and expected[sha]==kind and sha not in seen and n>=0,"unexpected preserved object")
            h1=hashlib.sha1(kind.encode()+b" "+str(n).encode()+b"\0");h2=hashlib.sha256();left=n
            while left:
                b=f.read(min(left,1024*1024));require(b,"truncated object body");left-=len(b);h1.update(b);h2.update(b)
            require(f.read(1)==b"\n" and h1.hexdigest()==sha,"preserved object hash mismatch")
            seen[sha]={"type":kind,"bytes":n,"sha256":h2.hexdigest()}
    require(set(seen)==set(expected) and pin_file(path)==before,"object inventory/identity mismatch")
    return seen
def preserve_objects(git,rows,tips,state):
    import base64
    wanted={sha:"commit"for sha in rows}
    trees=sorted({rows[x]["tree"]for x in tips})
    r,_,_=git.call("tip-tree-fetch",["fetch","--no-tags","--no-recurse-submodules","--filter=blob:none",git.remote,*trees],timeout=600)
    require(r["returncode"]==0 and not r["timed_out"],"tip tree fetch failed")
    inventories={}
    for index,tip in enumerate(tips):
        wanted[rows[tip]["tree"]]="tree"
        raw=git.read(f"tip-{index}-tree",["ls-tree","-r","-t","-z",tip]);entries=[]
        for line in raw.split(b"\0"):
            if not line:continue
            meta,path=line.split(b"\t",1);mode,kind,sha=meta.decode("ascii").split()
            require(kind in ("tree","blob") and oid(sha),"unsupported tip tree object")
            require((kind=="tree"and mode=="040000")or(kind=="blob"and mode in("100644","100755","120000")),"unsupported Git mode")
            require(wanted.get(sha,kind)==kind,"object type conflict");wanted[sha]=kind
            entries.append({"mode":mode,"type":kind,"oid":sha,"path_base64":base64.b64encode(path).decode()})
        inventories[tip]={"root_tree":rows[tip]["tree"],"entries":entries}
    git.rec.put("TIP_TREE_INVENTORIES.json",inventories)
    have=set(git.read("existing-object-ids",["cat-file","--batch-all-objects","--batch-check=%(objectname)"]).decode().splitlines())
    missing=sorted(set(wanted)-have)
    for start in range(0,len(missing),256):
        block=missing[start:start+256]
        r,_,_=git.call(f"missing-tip-objects-{start:06d}",["fetch","--no-tags","--no-recurse-submodules","--stdin",git.remote],("\n".join(block)+"\n").encode(),timeout=600)
        require(r["returncode"]==0 and not r["timed_out"],"exact tip object fetch failed")
    ids=("\n".join(sorted(wanted))+"\n").encode()
    r,pack,_=git.call("preserved-nonthin-pack",["pack-objects","--stdout","--no-reuse-delta","--no-reuse-object","--window=0","--threads=1","--compression=1"],ids,timeout=600)
    require(r["returncode"]==0 and not r["timed_out"],"preservation pack failed")
    verify=pathlib.Path(state)/"independent-object-receiver.git"
    r,_,_=git.call("independent-init",["init","--bare",str(verify)])
    require(r["returncode"]==0,"independent receiver init failed")
    require(not(verify/"objects/info/alternates").exists() and not(verify/"shallow").exists(),"receiver is not independent")
    r,_,_=git.call("independent-index-pack",["--git-dir="+str(verify),"index-pack","--stdin"],input_path=pack,timeout=600)
    require(r["returncode"]==0 and not r["timed_out"],"independent pack import failed")
    actual=set(git.read("independent-object-ids",["--git-dir="+str(verify),"cat-file","--batch-all-objects","--batch-check=%(objectname)"]).decode().splitlines())
    require(actual==set(wanted),"preservation pack object set mismatch")
    r,raw,_=git.call("independent-full-object-readback",["--git-dir="+str(verify),"cat-file","--batch"],ids,timeout=600)
    require(r["returncode"]==0 and not r["timed_out"],"independent raw object readback failed")
    verified=verify_object_batch(raw,wanted)
    git.rec.put("PRESERVED_OBJECTS.json",verified)
    return {"object_count":len(wanted),"raw_object_bytes":sum(x["bytes"]for x in verified.values()),
            "pack":dict(path=pack.name,**pin_file(pack)),"readback":dict(path=raw.name,**pin_file(raw)),
            "historical_raw_commits_complete":True,"all_five_tip_trees_complete":True,
            "all_historical_trees_or_blobs_complete":False}
def context_admission(git,state):
    env=os.environ
    require(env.get("GITHUB_ACTIONS")=="true" and env.get("GITHUB_REPOSITORY")==REPOSITORY,"wrong Actions repository")
    require(env.get("GITHUB_REF")==CARRIER and env.get("GITHUB_EVENT_NAME")=="push","wrong trigger/ref")
    require(env.get("GITHUB_RUN_ATTEMPT")=="1" and re.fullmatch(r"[1-9][0-9]*",env.get("GITHUB_RUN_ID","")),"not first exact run")
    sha=env.get("GITHUB_SHA","");require(oid(sha),"invalid carrier SHA")
    require(git.read("carrier-head",["rev-parse","HEAD"]).decode().strip()==sha,"checkout mismatch")
    require(jb(strict_json(read_file(git.repo/BASE_DIR/"contract.json")))==jb(CONTRACT),"contract changed")
    raw=git.read("carrier-commit",["cat-file","commit",sha])
    require(hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==sha,"carrier raw OID mismatch")
    parents=[x[7:].decode()for x in raw.split(b"\n\n",1)[0].splitlines()if x.startswith(b"parent ")]
    require(parents==[SOURCE],"carrier is not a sole source child")
    require(git.read("reviewed-source-tree",["rev-parse",SOURCE+"^{tree}"]).decode().strip()==SOURCE_TREE,"source tree mismatch")
    changes=git.read("carrier-changed-paths",["diff-tree","--no-commit-id","--name-only","-r","-z",SOURCE,sha]).split(b"\0")
    require(sorted(x.decode()for x in changes if x)==CHANGED,"carrier changed path domain differs")
    pins={}
    for index,path in enumerate(CHANGED):
        frozen=git.read(f"carrier-blob-{index}",["show",sha+":"+path])
        actual=read_file(git.repo/path);require(actual==frozen,"carrier physical byte mismatch")
        pins[path]={"bytes":len(actual),"sha256":hashlib.sha256(actual).hexdigest()}
    addition=("      - '"+CARRIER.removeprefix("refs/heads/")+"'\n").encode()
    token=b"  push:\n    branches-ignore:\n"
    for i,name in enumerate(GENERAL):
        path=".github/workflows/"+name
        before=git.read(f"workflow-before-{i}",["show",SOURCE+":"+path])
        after=read_file(git.repo/path)
        require(before.count(token)==1 and addition not in before,"ambiguous workflow exclusion")
        require(after==before.replace(token,token+addition,1),"workflow differs beyond exact carrier exclusion")
    return {"repository":REPOSITORY,"carrier":sha,"ref":CARRIER,"run_id":env["GITHUB_RUN_ID"],"attempt":1,
            "source":SOURCE,"source_tree":SOURCE_TREE,"pins":pins,"python":sys.version,"source_native_calls":0}
def evidence_zip(root,rows,output):
    root=pathlib.Path(root)
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=1)as z:
        for row in rows:
            p=root/row["path"];require(pin_file(p)=={k:row[k]for k in("bytes","sha256")},"evidence drift before archive")
            z.write(p,row["path"])
        z.write(root/"MANIFEST.json","MANIFEST.json")
    with zipfile.ZipFile(output)as z:
        require(len(z.namelist())==len(rows)+1 and len(z.namelist())==len(set(z.namelist())),"archive inventory mismatch")
        for row in rows:
            h=hashlib.sha256();n=0
            with z.open(row["path"])as f:
                for b in iter(lambda:f.read(1024*1024),b""):h.update(b);n+=len(b)
            require(n==row["bytes"]and h.hexdigest()==row["sha256"],"archive content mismatch")
    return pin_file(output)
def load_preparation(state):
    root=state/"prepare"
    manifest=strict_json(read_file(root/"MANIFEST.json"))
    require(set(manifest)=={"files"} and type(manifest["files"])is list,"bad preparation manifest")
    names=set()
    for row in manifest["files"]:
        require(set(row)=={"path","bytes","sha256"}and type(row["path"])is str,"bad manifest entry")
        path=pathlib.PurePosixPath(row["path"])
        require(not path.is_absolute()and".."not in path.parts and row["path"]not in names,"unsafe manifest entry")
        names.add(row["path"]);require(pin_file(root/row["path"])=={"bytes":row["bytes"],"sha256":row["sha256"]},"preparation original drift")
    require("PREPARATION.json"in names,"missing preparation")
    p=strict_json(read_file(root/"PREPARATION.json"));require(p["status"]=="PREPARED","preparation was not successful")
    seal=strict_json(read_file(state/"PRESERVATION.json"))
    require(pin_file(state/"preservation.zip")==seal["archive"],"preservation archive drift")
    require(pin_file(root/"MANIFEST.json")==seal["manifest"],"preparation manifest changed")
    with zipfile.ZipFile(state/"preservation.zip")as z:
        require(z.read("MANIFEST.json")==read_file(root/"MANIFEST.json"),"preservation manifest mismatch")
    return p,seal
def admit_artifact_metadata(value,artifact_id,digest,context):
    require(type(artifact_id)is int and artifact_id>0,"missing actual uploaded artifact ID")
    require(type(digest)is str and re.fullmatch(r"[0-9a-f]{64}",digest),"missing actual upload digest")
    require(type(value)is dict and value.get("id")==artifact_id and type(value.get("id"))is int,"artifact ID mismatch")
    require(value.get("name")==f"hia-core-four-ref-preservation-{context['run_id']}-1","artifact name mismatch")
    require(value.get("digest")=="sha256:"+digest and value.get("expired")is False,"artifact digest/expiry mismatch")
    require(type(value.get("size_in_bytes"))is int and value["size_in_bytes"]>0,"empty uploaded artifact")
    w=value.get("workflow_run")
    require(type(w)is dict and type(w.get("id"))is int and w.get("id")==int(context["run_id"])and w.get("head_sha")==context["carrier"],"artifact run/source mismatch")
    require(w.get("head_branch")==CARRIER.removeprefix("refs/heads/"),"artifact branch mismatch")
    return True
def verify_uploaded_archive(downloaded,digest,preservation):
    actual=pin_file(downloaded);require(actual["sha256"]==digest,"uploaded archive digest mismatch")
    expected=pin_file(preservation)
    with zipfile.ZipFile(downloaded)as z:
        require(z.namelist()==["preservation.zip"],"unexpected uploaded artifact members")
        row=z.getinfo("preservation.zip");require(row.file_size==expected["bytes"],"uploaded preservation size mismatch")
        h=hashlib.sha256();n=0
        with z.open(row)as f:
            for b in iter(lambda:f.read(1024*1024),b""):h.update(b);n+=len(b)
        require(n==expected["bytes"]and h.hexdigest()==expected["sha256"],"uploaded preservation bytes differ")
    return {"download":actual,"preservation":expected}
def download_artifact_original(artifact_id,token,rec):
    # A redirect location is a short-lived secret; it is never logged or archived.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    req=urllib.request.Request("https://api.github.com/repos/"+REPOSITORY+"/actions/artifacts/"+str(artifact_id)+"/zip",
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    response=None
    try:
        try:response=urllib.request.build_opener(NoRedirect()).open(req,timeout=30)
        except urllib.error.HTTPError as exc:
            require(exc.code==302,"artifact download API rejected; stop without alternate credentials")
            location=exc.headers.get("Location","")
            from urllib.parse import urlsplit
            u=urlsplit(location)
            require(u.scheme=="https" and u.hostname and not u.username and not u.password,"unsafe artifact redirect")
            require(u.hostname.endswith((".blob.core.windows.net",".githubusercontent.com",".amazonaws.com")),"unexpected official artifact host")
            response=urllib.request.urlopen(urllib.request.Request(location),timeout=60)
        path=rec.reserve("UPLOADED_ARTIFACT.zip")
        with response,open(path,"xb")as f:
            for b in iter(lambda:response.read(1024*1024),b""):f.write(b)
            f.flush();os.fsync(f.fileno())
        return path
    except Refusal:raise
    except Exception:raise Refusal("original artifact download failed; no alternate account, token or endpoint")from None

def artifact_readback(artifact_id,digest,context,rec,preservation):
    token=os.environ.get("GITHUB_TOKEN","");require(bool(token),"no existing repository token")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    req=urllib.request.Request("https://api.github.com/repos/"+REPOSITORY+"/actions/artifacts/"+str(artifact_id),
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=30)as response:
            raw=response.read(1024*1024+1);require(len(raw)<=1024*1024,"oversize artifact metadata")
    except urllib.error.HTTPError as exc:
        body=exc.read(1024*1024)
        rec.put("ARTIFACT_API_REFUSAL.json",{"status":exc.code,"body":body.decode("utf-8","replace")})
        raise Refusal("artifact API rejected; no alternate credentials or permissions")from exc
    rec.put("ARTIFACT_API.json",raw,True);value=strict_json(raw)
    admit_artifact_metadata(value,artifact_id,digest,context)
    downloaded=download_artifact_original(artifact_id,token,rec)
    verified=verify_uploaded_archive(downloaded,digest,preservation)
    return {"id":artifact_id,"digest":digest,"run_id":context["run_id"],"complete_download_readback":verified}
def prepare_phase(repo,state):
    rec=Recorder(state/"prepare");git=Git(repo,rec)
    error=None;rows=None
    try:
        git.admit_remote();context=context_admission(git,state)
        before=git.snapshot("initial-refs")
        require(all(before.get(r)==s for r,s in TARGETS.items()),"initial exact targets changed")
        require(before.get(ANCHOR)==ANCHOR_OID and before.get(CARRIER)==context["carrier"]and oid(before.get(MAIN)),"initial protected refs changed")
        roots=sorted(set([before[MAIN],ANCHOR_OID,*TARGETS.values()]))
        graph=git.graph(roots,"complete-main-anchor")
        a=reach(graph,before[MAIN]);anchor=reach(graph,ANCHOR_OID)
        require(SOURCE in a and all(v in a and v in anchor for v in TARGETS.values()),"targets/source are not current ancestors")
        preservation=preserve_objects(git,graph,[before[MAIN],*TARGETS.values()],state)
        rec.put("PREPARATION.json",{"status":"PREPARED","context":context,"before_refs":before,
          "main_graph_count":len(a),"raw_union_count":len(graph),"preservation":preservation})
    except Exception as exc:
        error=exc;rec.put("FAILURE.json",{"phase":"prepare","type":type(exc).__name__,"error":str(exc),"remote_writes":0})
    finally:rows=rec.seal()
    if error:raise error
    archive=evidence_zip(rec.root,rows,state/"preservation.zip")
    write_new(state/"PRESERVATION.json",jb({"archive":archive,"manifest":pin_file(rec.root/"MANIFEST.json"),"source_native_calls":0}))
def delete_phase(repo,state,artifact_id,digest):
    rec=Recorder(state/"delete");git=Git(repo,rec);error=None;result=None
    try:
        git.admit_remote();context=context_admission(git,state)
        prepared,seal=load_preparation(state)
        require(jb(context)==jb(prepared["context"]),"context/code changed between prepare/delete")
        upload=artifact_readback(artifact_id,digest,context,rec,state/"preservation.zip")
        rec.put("UPLOAD_RELEASE.json",{"artifact":upload,"local_preservation":seal})
        result=retire_transaction(git,prepared["before_refs"],TARGETS,ANCHOR,ANCHOR_OID,state/"delete-attempt.json")
        rec.put("RESULT.json",result)
    except Exception as exc:
        error=exc;rec.put("FAILURE.json",{"phase":"delete","type":type(exc).__name__,"error":str(exc),
          "delete_marker_present":(state/"delete-attempt.json").exists(),"restore_marker_present":(state/"restore-attempt.json").exists(),
          "write_result":"see original command receipts; never infer success from an exception"})
    finally:rec.seal()
    if error:raise error
    require(result["status"]=="RETIRED","maintenance did not complete: "+result["status"])
def seal_phase(state):
    rows=[]
    for phase in("prepare","delete"):
        root=state/phase;manifest=root/"MANIFEST.json"
        if not manifest.exists():continue
        entries=strict_json(read_file(manifest))["files"]
        for r in entries:
            require(pin_file(root/r["path"])=={"bytes":r["bytes"],"sha256":r["sha256"]},"phase evidence drift")
            rows.append(dict(r,path=phase+"/"+r["path"]))
        rows.append(dict(path=phase+"/MANIFEST.json",**pin_file(manifest)))
    for name in("PRESERVATION.json","delete-attempt.json","restore-attempt.json","preservation.zip"):
        if(state/name).exists():rows.append(dict(path=name,**pin_file(state/name)))
    require(rows,"no retained evidence to seal")
    write_new(state/"MANIFEST.json",jb({"files":rows}))
    archive=evidence_zip(state,rows,state/"final-evidence.zip")
    write_new(state/"FINAL_ARCHIVE.json",jb({"archive":archive,"source_native_calls":0,"status":"EVIDENCE_SEALED_NOT_A_RETIREMENT_CLAIM"}))
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("phase",choices=["prepare","delete","seal"])
    p.add_argument("--artifact-id",type=int);p.add_argument("--artifact-digest");a=p.parse_args()
    run=os.environ.get("GITHUB_RUN_ID","");attempt=os.environ.get("GITHUB_RUN_ATTEMPT","")
    require(re.fullmatch(r"[1-9][0-9]*",run)is not None and attempt=="1","invalid run/attempt")
    root=pathlib.Path(os.environ["RUNNER_TEMP"]);require(root.is_absolute()and root.resolve()==root,"unsafe runner temp")
    state=root/f"hia-four-retirement-{run}-{attempt}"
    repo=pathlib.Path(os.environ["GITHUB_WORKSPACE"]);require(repo.is_absolute()and repo.resolve()==repo,"unsafe workspace")
    require(pathlib.Path(__file__).resolve()==repo/BASE_DIR/"retire.py","wrong controller path")
    if a.phase=="prepare":
        require(a.artifact_id is None and a.artifact_digest is None,"unexpected prepare inputs")
        state.mkdir(mode=0o700,exist_ok=False);prepare_phase(repo,state)
    elif a.phase=="delete":
        require(state.is_dir()and not state.is_symlink(),"missing state")
        require(a.artifact_id is not None and a.artifact_digest is not None,"upload release absent")
        delete_phase(repo,state,a.artifact_id,a.artifact_digest)
    else:
        require(a.artifact_id is None and a.artifact_digest is None,"unexpected seal inputs")
        seal_phase(state)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr);sys.exit(1)


