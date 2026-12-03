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

import gzip,lzma,math,tarfile
REPO="TrillionniumFoundation/Hepta"
REPO_ID=1432132756
HEAD="9dd80f113053bc936a269be6214f7e1a6d355166"
TREE="aef37c23b21003d2a6ccd1b8245eb35ca2397f84"
PARENT="6f4b683f4aa3661769bf9398471a9b48c5aefd28"
SOURCE="93dc38752bc4300664d57aee58086a7c6d92fda8"
SOURCE_TREE="7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
SOURCE_PARENT="299fd1af52044dbd68e9710a7235744d09a159fd"
RUN=47125282381
JOB=144319867095
ART=15732730385
ART_NAME="qualification-opcode-original-signed-native-complete"
ART_PIN={"bytes":26155266,"sha256":"231e22a815f5d0faabbe2bc6d2948cad8f08c2f88c2d1ffe3fdc0187aef316cf"}
PREFIX="qualification-opcode-original-native-v1/"
REPORT_PINS={
 "inputs":{"bytes":5331,"sha256":"bcbb4be1da88969949675990d69891a69948ea9bc3affbe5b46850f19dc83d14"},
 "construct":{"bytes":57006,"sha256":"df9999506f77349dbd4a903af38bc170837eef0157fc3ef0234a87e5a2f4573d"},
 "compare":{"bytes":2537200,"sha256":"3cdbb87b92d0bc916a089c9abc9213589c67f4b57690b9aa9d4fcc7ba3edc42f"}}
IMAGES={
 "baseline":{"bytes":1172649,"sha256":"0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"},
 "candidate":{"bytes":1174833,"sha256":"cdf1971706c1d209c729395017c63a9dbc30a46ae9dac7a09d8b035797e2df1f"}}
ARMS=("warm-A1","warm-A2","A1","B1","B2","A2")
def need(ok,label):
    check()
    if not ok:raise ValueError(label)
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def integer(x,label):
    need(isinstance(x,str) and x.isdecimal() and str(int(x))==x,label)
    return int(x)
def close_float(a,b,label):
    need(math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-9,label)
def zip_members(archive,maximum,each):
    rows=[];seen=set();total=0
    for info in archive.infolist():
        check();p=pathlib.PurePosixPath(info.filename);mode=(info.external_attr>>16)&65535
        need(info.filename not in seen and not p.is_absolute() and "\\" not in info.filename and all(x not in (".","..") for x in p.parts),"unique canonical ZIP path")
        seen.add(info.filename)
        need(not info.flag_bits&1 and stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR),"ordinary unencrypted ZIP entry")
        need(0<=info.file_size<=maximum,"bounded ZIP entry")
        h=hashlib.sha256();length=0;parts=[]
        with archive.open(info) as stream:
            while True:
                check();raw=stream.read(1<<20)
                if not raw:break
                h.update(raw);length+=len(raw);total+=len(raw);parts.append(raw)
                need(length<=info.file_size and total<=1<<30,"complete ZIP decoded bound")
        need(length==info.file_size,"complete ZIP extent")
        row={"path":info.filename,"bytes":length,"sha256":h.hexdigest(),"mode":mode,"crc32":info.CRC,
             "compressed_bytes":info.compress_size,"compression":info.compress_type,"directory":info.is_dir(),
             "date_time":list(info.date_time),"flag_bits":info.flag_bits,"external_attr":info.external_attr,"header_offset":info.header_offset}
        rows.append(row);each(info,b"".join(parts),row)
    return rows,total
def actual_owner(row):
    need(row["error"] is None and row["cleanup_error"] is None and row["streams_complete"] is True and row["timed_out"] is False,
         "actual owner errors/complete streams")
    need(row["leader_reaped"] is True and row["owned_group_absent"] is True and 0<=row["cleanup_seconds"]<=3,"original owned cleanup")
    start=integer(row["started_monotonic_ns"],"owner start")
    work=integer(row["work_ended_monotonic_ns"],"owner completed work")
    deadline=integer(row["work_deadline_monotonic_ns"],"owner deadline")
    end=integer(row["ended_monotonic_ns"],"owner end")
    wall=integer(row["actual_child_wall_ns"],"owner actual wall")
    need(start<=work<=deadline and start<=end and end-start==wall and deadline-start<=20_000_000_000,"actual original per-call work limit")
    for key in ("child_user_cpu_seconds","child_system_cpu_seconds"):
        need(isinstance(row[key],(int,float)) and math.isfinite(row[key]) and row[key]>=0,"finite actual child CPU")
    need(row["major_faults"]>=0 and row["minor_faults"]>=0,"actual child resource counters")
def main():
    global DEADLINE
    need(len(sys.argv)==3 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolated observer arguments")
    own=read(pathlib.Path(__file__).absolute(),65536)
    need(pin(own)["sha256"]==sys.argv[2],"entire observer source pin")
    out=pathlib.Path(sys.argv[1]).absolute();out.mkdir(mode=0o700)
    result={"schema":"hepta.opcode-original-native-independent-readback.v1","passed":False,"native_executed":False,
            "whole_cold_qualified":False,"default_profile_changed":False,"experiment_adopted":False,"original_failures_reclassified":False,
            "reader":pin(own),"observation_budget_seconds":300}
    signal.signal(signal.SIGALRM,timeout);signal.signal(signal.SIGTERM,timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    try:
        commit=api("git/commits/"+HEAD);source=api("git/commits/"+SOURCE)
        need(commit["sha"]==HEAD and commit["tree"]["sha"]==TREE and [p["sha"] for p in commit["parents"]]==[PARENT],"exact experiment Git identity")
        need(source["sha"]==SOURCE and source["tree"]["sha"]==SOURCE_TREE and [p["sha"] for p in source["parents"]]==[SOURCE_PARENT],"exact frozen product identity")
        pins_object=api("git/blobs/10283cd90a17e29fe8808ce9b14b15e4e6666a28")
        pins_raw=base64.b64decode(pins_object["content"],validate=False)
        need(pin(pins_raw)=={"bytes":3199,"sha256":"f0f3be7b7bef2a8e745e2583170cdd8a74b45ff4e7619371dae99981e6119912"}
             and hashlib.sha1(b"blob "+str(len(pins_raw)).encode()+b"\0"+pins_raw).hexdigest()=="10283cd90a17e29fe8808ce9b14b15e4e6666a28","complete frozen observer source map")
        expected_observer_pins=exact_json(pins_raw)
        run=api("actions/runs/"+str(RUN));job=api("actions/jobs/"+str(JOB));meta=api("actions/artifacts/"+str(ART))
        need(run["id"]==RUN and run["head_sha"]==HEAD and run["run_attempt"]==1 and run["status"]=="completed" and run["conclusion"]=="success"
             and run["repository"]["id"]==REPO_ID and run["repository"]["full_name"]==REPO
             and run["path"]==".github/workflows/hia-qualification-opcode-native.yml","actual original experiment terminal")
        need(job["id"]==JOB and job["run_id"]==RUN and job["head_sha"]==HEAD and job["status"]=="completed" and job["conclusion"]=="success"
             and all(s["status"]=="completed" and s["conclusion"]=="success" for s in job["steps"]),"all actual original steps success")
        need(meta["id"]==ART and meta["name"]==ART_NAME and meta["size_in_bytes"]==ART_PIN["bytes"]
             and meta["digest"]=="sha256:"+ART_PIN["sha256"] and meta["expired"] is False
             and meta["workflow_run"]["id"]==RUN and meta["workflow_run"]["head_sha"]==HEAD
             and meta["workflow_run"]["repository_id"]==REPO_ID,"fixed official complete artifact")
        public={"experiment_commit":commit,"source_commit":source,"run":run,"job":job,"artifact":meta}
        save(out/"official-metadata.json",encoded(public))
        url=api("actions/artifacts/"+str(ART)+"/zip",redirect=True)
        opener=urllib.request.build_opener(Redirect());path=out/"original-official-artifact.zip";h=hashlib.sha256();count=0
        with opener.open(url,timeout=min(30,max(.001,DEADLINE-time.monotonic()))) as response,path.open("xb") as target:
            os.fchmod(target.fileno(),0o600)
            while True:
                check();raw=response.read(min(1<<20,ART_PIN["bytes"]+1-count))
                if not raw:break
                count+=len(raw);h.update(raw);target.write(raw);need(count<=ART_PIN["bytes"],"official download extent")
            target.flush();os.fsync(target.fileno())
        need({"bytes":count,"sha256":h.hexdigest()}==ART_PIN,"official entire ZIP digest")
        held=owned_open(path,ART_PIN["bytes"]);members={};outer_rows=[]
        try:
            need(hash_fd(held[1][-1])==ART_PIN,"actual full download held-FD readback")
            with os.fdopen(os.dup(held[1][-1]),"rb") as f,zipfile.ZipFile(f) as z:
                def retain(info,raw,row):members[info.filename]=raw
                outer_rows,decoded=zip_members(z,64<<20,retain)
            validate(held);need(hash_fd(held[1][-1])==ART_PIN,"full outer ZIP after digest");validate(held)
        finally:close(held)
        def raw_at(name):need(PREFIX+name in members,"required actual artifact member "+name);return members[PREFIX+name]
        def doc_at(name):return exact_json(raw_at(name))
        for phase in ("inputs","construct","compare"):
            need(PREFIX+phase+"/failure.json" not in members,"no inner failure marker")
        for phase in ("restore","construct","compare"):
            need(PREFIX+phase+"-HOLD.json" not in members,"no late/outer HOLD marker")
        reports={name:doc_at(name+"/report.json") for name in REPORT_PINS}
        for name,expected in REPORT_PINS.items():
            need(pin(raw_at(name+"/report.json"))==expected and reports[name]["passed"] is True,"complete original phase report")
        identity=reports["inputs"]["source_identity"]
        need(identity["commit"]==SOURCE and identity["tree"]==SOURCE_TREE and identity["sole_parent"]==SOURCE_PARENT
             and identity["files"]==8591 and identity["actual_index_equal"] is True,"actual source report identity")
        tree=api("git/trees/"+SOURCE_TREE+"?recursive=1")
        need(tree["sha"]==SOURCE_TREE and tree["truncated"] is False,"complete actual source Git tree")
        current={row["path"]:{"mode":row["mode"],"git_blob":row["sha"]} for row in tree["tree"] if row["type"]=="blob"}
        need(len(current)==8591,"full source Git count")
        snapshots={}
        for phase in REPORT_PINS:
            before=gzip.decompress(raw_at(phase+"/source-before.json.gz"));after=gzip.decompress(raw_at(phase+"/source-after.json.gz"))
            need(before==after,"complete raw source before/after "+phase)
            inventory=exact_json(before)
            need(inventory["file_count"]==8591 and inventory["total_bytes"]==562972600 and set(inventory["files"])==set(current),"complete physical source inventory")
            total=0
            for name,row in inventory["files"].items():
                need({k:row[k] for k in ("mode","git_blob")}==current[name],"physical source Git authority")
                need(len(row["sha256"])==64 and isinstance(row["bytes"],int) and row["bytes"]>=0,"full physical source pins")
                v=row["version"]
                need(stat.S_ISREG(v[2]) and stat.S_IMODE(v[2])==int(row["mode"][-3:],8) and v[4]==1 and v[5]==row["bytes"],"full physical source FD metadata")
                total+=row["bytes"]
            need(total==562972600,"full physical source total")
            # Between phases only directory accesses are permitted; full physical versions are retained.
            snapshots[phase]=pin(before)
            need(reports[phase]["source_identity"]==identity and reports[phase]["source_before_after_equal"] is True,"phase source identity binding")
        outer_terminal={}
        for phase,limit,child_names,inside in (
            ("restore",300,("transport","input-restoration"),"inputs"),
            ("construct",180,("construct",),"construct"),("compare",180,("compare",),"compare")):
            terminal=doc_at(phase+"-terminal.json")
            need(terminal["mode"]==phase and terminal["passed"] is True and terminal["budget_seconds"]==limit and terminal["cleanup_seconds"]==3
                 and terminal["report"]==REPORT_PINS[inside] and terminal["elapsed_seconds"]<=limit,"original terminal and work budget")
            need(terminal["observer_source_pins"]==expected_observer_pins,"complete original observer source pins")
            need(len(terminal["child_rows"])==len(child_names),"outer owner exact child inventory")
            for name,row in zip(child_names,terminal["child_rows"]):
                need(doc_at(name+".outer.json")==row,"full original outer owner record")
                need(row["stdout"]==pin(raw_at(name+".stdout")) and row["stderr"]==pin(raw_at(name+".stderr")),"actual outer raw streams")
                need(row["returncode"]==0 and row["timed_out"] is False and row["error"] is None and row["cleanup_error"] is None
                     and row["leader_reaped"] is True and row["group_absent"] is True and 0<=row["cleanup_seconds"]<=3,"original outer cleanup")
                need(integer(row["started_monotonic_ns"],"outer start")<=integer(row["ended_monotonic_ns"],"outer end")<=integer(row["deadline_monotonic_ns"],"outer deadline"),"original outer absolute deadline")
            outer_terminal[phase]=terminal
        restored=reports["inputs"]
        need(restored["case_count"]==170 and restored["positive_cases"]==152 and restored["negative_cases"]==18
             and restored["all_plan_nodes"]==15953 and restored["all_original_RUNs"]==796,"entire original signed corpus")
        case_raw=raw_at("inputs/original-cases.zip")
        need(pin(case_raw)==restored["case_archive"],"whole original case archive")
        cases_members={}
        with zipfile.ZipFile(io.BytesIO(case_raw)) as z:
            case_index,case_decoded=zip_members(z,16<<20,lambda info,raw,row:cases_members.__setitem__(info.filename,raw))
        need(len(case_index)==restored["case_members"] and pin(cases_members["case-index.json"])==restored["case_index"],"entire original case index")
        cases=exact_json(cases_members["case-index.json"]);need(len(cases)==170 and [r["ordinal"] for r in cases]==list(range(170)),"original 170 case order")
        expected_case_members={"case-index.json"}
        for case in cases:
            for name,wanted in case["members"].items():
                need(pin(cases_members[name])==wanted,"full original case member digest");expected_case_members.add(name)
        need(set(cases_members)==expected_case_members,"complete exact original case member set")
        built=reports["construct"];compared=reports["compare"]
        need(built["native_construction_calls"]==20 and len(built["calls"])==20 and built["whole_original_baseline_exact"] is True
             and built["wrapper_binding_verified"] is True and built["unchanged_original_sections"]==8,"whole original actual construction")
        for image,wanted in IMAGES.items():
            need(built["products"][image]==wanted and compared["products"][image]==wanted
                 and pin(raw_at("construct/"+image+".elf"))==wanted,"complete actual constructed image")
        need(raw_at("construct/baseline.elf")==raw_at("inputs/target.elf"),"fresh full baseline byte equality")
        need(compared["construction_report"]==REPORT_PINS["construct"] and compared["case_archive"]==restored["case_archive"]
             and compared["all_complete_outputs_stderr_exit_equal"] is True and compared["complete_original_cases_per_arm"]==170
             and compared["positive_cases_per_arm"]==152 and compared["negative_cases_per_arm"]==18
             and len(compared["calls"])==1020 and len(compared["arms"])==6,"complete six actual original case passes")
        complete_native=0;negative_native=0;native_indexes={}
        by_arm={}
        per_case=[]
        for phase,report in (("construct",built),("compare",compared)):
            raw_zip=raw_at(phase+"/native-exchanges.zip")
            need(pin(raw_zip)==report["raw_exchange_archive"],"actual raw native archive")
            retained={}
            with zipfile.ZipFile(io.BytesIO(raw_zip)) as z:
                index,native_decoded=zip_members(z,16<<20,lambda info,raw,row:retained.__setitem__(info.filename,raw))
            need([r["path"] for r in index]==[r["path"] for r in report["raw_exchange_members"]],"all actual native exchange inventory")
            for actual,wanted in zip(index,report["raw_exchange_members"]):
                need({k:actual[k] for k in ("path","bytes","sha256")}=={k:wanted[k] for k in ("path","bytes","sha256")}
                     and stat.S_IMODE(actual["mode"])==wanted["mode"],"all actual native exchange full bytes/mode")
            native_indexes[phase]={"zip":pin(raw_zip),"members":len(index),"decoded_bytes":native_decoded,"index":index}
            if phase=="construct":
                def assembly_parts(wire):
                    need(wire[:8]==b"HIASBA01" and len(wire)>=40,"original actual assembly packing wire")
                    sizes=[int.from_bytes(wire[at:at+8],"little") for at in range(8,40,8)];at=40;parts=[]
                    for size in sizes:
                        need(size>0 and at+size<=len(wire),"complete assembly section extent");parts.append(wire[at:at+size]);at+=size
                    need(at==len(wire),"entire actual assembly packing wire");return parts
                oldparts=assembly_parts(retained["call-0018-baseline.stdin"]);newparts=assembly_parts(retained["call-0019-candidate.stdin"])
                need(oldparts[0]==newparts[0] and oldparts[2:]==newparts[2:] and oldparts[1]==retained["baseline-core.flat"]
                     and newparts[1]==retained["candidate-core.flat"],"all other actual frontend sections byte-equal")
                baseline=raw_at("construct/baseline.elf");candidate=raw_at("construct/candidate.elf");prefix=len(baseline)-sum(map(len,oldparts))
                need(prefix>0 and baseline[prefix:]==b"".join(oldparts) and candidate[prefix:]==b"".join(newparts),
                     "entire actual linked payload bytes")
            for ordinal,row in enumerate(report["calls"]):
                need(row["ordinal"]==ordinal,"original native call order")
                actual_owner(row);name="call-"+str(ordinal).rjust(4,"0")+"-"+row["label"]
                before=exact_json(retained[name+".owner.json"])
                inverse=dict(row)
                for key in ("entire_original_output_stderr_and_exit_equal","arm","original_record","original_case_ordinal"):inverse.pop(key,None)
                need(before==inverse,"raw owner before semantic annotations")
                stdin=retained[name+".stdin"];stdout=retained[name+".stdout"];stderr=retained[name+".stderr"]
                need(row["prepared_stdin"]==pin(stdin) and row["stdout"]==pin(stdout) and row["stderr"]==pin(stderr),"full native stdin/stdout/stderr owner binding")
                if phase=="compare":
                    arm=ARMS[ordinal//170];case=cases[ordinal%170];which="candidate" if arm.startswith("B") else "baseline"
                    need(row["arm"]==arm and row["original_case_ordinal"]==case["ordinal"] and row["original_record"]==case["record"]
                         and row["image"]==IMAGES[which] and row["original_argv_hex"]==case["argv_hex"] and row["explicit_argv_hex"]==case["argv_hex"],"actual image argv and original case identity")
                    prefix=case["prefix"]
                    need(stdin==cases_members[prefix+".stdin"] and stdout==cases_members[prefix+".stdout"] and stderr==cases_members[prefix+".stderr"]
                         and row["return_code"]==case["exit_code"],"complete byte-for-byte original actual result")
                    need(row["entire_original_output_stderr_and_exit_equal"] is True,"complete equality annotation")
                    by_arm.setdefault(arm,[]).append(row);negative_native+=row["return_code"]!=0
                else:need(row["return_code"]==0 and not stderr,"actual construction result")
                complete_native+=1
        need(complete_native==1040 and negative_native==108,"all twenty construction and 1020 comparison calls")
        for wanted,arm in zip(compared["arms"],ARMS):
            rows=by_arm[arm]
            need(wanted["arm"]==arm and wanted["calls"]==170 and integer(wanted["actual_child_wall_ns_sum"],"arm wall")==sum(int(r["actual_child_wall_ns"]) for r in rows),"actual complete arm wall sum")
            close_float(wanted["actual_child_user_cpu_seconds"],sum(r["child_user_cpu_seconds"] for r in rows),"actual arm user CPU")
            close_float(wanted["actual_child_system_cpu_seconds"],sum(r["child_system_cpu_seconds"] for r in rows),"actual arm system CPU")
        for case in cases:
            n=case["ordinal"];prefix=case["prefix"];stdin=cases_members[prefix+".stdin"];record={"ordinal":n,"original_record":case["record"],"expected_exit":case["exit_code"],
                "stdin":pin(stdin),"stdout":pin(cases_members[prefix+".stdout"]),"stdin_prefix_hex":stdin[:256].hex(),"argv_hex":case["argv_hex"],"arms":{}}
            for arm in ARMS:
                row=by_arm[arm][n]
                record["arms"][arm]={key:row[key] for key in ("actual_child_wall_ns","child_user_cpu_seconds","child_system_cpu_seconds","major_faults","minor_faults")}
            record["baseline_measured_cpu_seconds_mean"]=sum(sum(record["arms"][arm][k] for k in ("child_user_cpu_seconds","child_system_cpu_seconds")) for arm in ("A1","A2"))/2
            record["candidate_measured_cpu_seconds_mean"]=sum(sum(record["arms"][arm][k] for k in ("child_user_cpu_seconds","child_system_cpu_seconds")) for arm in ("B1","B2"))/2
            per_case.append(record)
        per_case.sort(key=lambda r:(-r["baseline_measured_cpu_seconds_mean"],r["ordinal"]))
        total_cpu=sum(r["baseline_measured_cpu_seconds_mean"] for r in per_case)
        for row in per_case:row["baseline_cpu_share"]=row["baseline_measured_cpu_seconds_mean"]/total_cpu
        save(out/"per-case-costs.json",encoded(per_case))
        save(out/"original-member-index.json",encoded(outer_rows))
        save(out/"native-member-index.json",encoded(native_indexes))
        selected={}
        for name,raw in members.items():
            p=pathlib.PurePosixPath(name)
            if p.name in ("report.json","restore-terminal.json","construct-terminal.json","compare-terminal.json") or p.name.endswith(".outer.json"):
                selected[name]={"pin":pin(raw),"base64":base64.b64encode(raw).decode()}
        selected["derived/per-case-costs.json"]={"pin":pin(encoded(per_case)),"base64":base64.b64encode(encoded(per_case)).decode()}
        selected_raw=gzip.compress(encoded(selected),compresslevel=9,mtime=0)
        save(out/"complete-reports.json.gz",selected_raw)
        # Lossless secondary archive contains every original logical member.
        archive_path=out/"all-original-members.tar.xz"
        with lzma.open(archive_path,"xb",preset=6) as compressed,tarfile.open(fileobj=compressed,mode="w|") as tar:
            for row in outer_rows:
                check();name=row["path"];info=tarfile.TarInfo(name);info.mode=stat.S_IMODE(row["mode"]);info.uid=0;info.gid=0;info.mtime=0
                info.type=tarfile.DIRTYPE if row["directory"] else tarfile.REGTYPE;info.size=0 if row["directory"] else row["bytes"]
                tar.addfile(info,None if row["directory"] else io.BytesIO(members[name]))
        with archive_path.open("rb") as f:os.fsync(f.fileno())
        archive_raw=read(archive_path,128<<20);seen=[]
        with lzma.open(io.BytesIO(archive_raw),"rb") as compressed,tarfile.open(fileobj=compressed,mode="r|") as tar:
            for info in tar:
                check();row=outer_rows[len(seen)];need(info.name==row["path"].rstrip("/") and info.mode==stat.S_IMODE(row["mode"]),"full lossless member order/mode")
                body=b"" if info.isdir() else tar.extractfile(info).read()
                need(body==members[row["path"]],"full lossless archive member bytes");seen.append(row["path"])
        need(seen==[r["path"] for r in outer_rows],"full lossless archive exact member set")
        result.update(passed=True,original_artifact=ART_PIN,original_head=HEAD,source_identity=identity,
            original_official_member_count=len(outer_rows),original_official_decoded_bytes=decoded,
            original_artifact_full_CRC_SHA_read=True,native_all_raw_members_read=True,all_original_cases_full_bytes_equal=True,
            original_phase_terminal={p:{"budget_seconds":v["budget_seconds"],"elapsed_seconds":v["elapsed_seconds"],"report":v["report"]} for p,v in outer_terminal.items()},
            native_calls=complete_native,actual_negative_comparison_calls=negative_native,original_cases=170,
            original_image=IMAGES["baseline"],candidate_image=IMAGES["candidate"],source_full_before_after=snapshots,
            source_scope="Full original 8591-entry physical before/after inventories matched fresh immutable Git tree; this reader does not re-execute or physically rematerialize product source.",
            new_full_physical_source_files_read=False,original_source_inventories_full_read=True,
            arms=compared["arms"],per_case_costs=pin(encoded(per_case)),complete_reports=pin(selected_raw),
            lossless_original_members_archive=pin(archive_raw),all_original_members_lossless_readback=True,
            cpu_scope="Sum of actual per-child wait4 resource differences from isolated sequential component calls; not whole cold.",
            next_hotpath_status="Per-case costs retained for source attribution; no new hotpath is inferred from shape alone.",
            decision="Do not adopt this candidate: observed mean timing difference is smaller than actual baseline drift.",
            elapsed_seconds=time.monotonic()-START)
        raw=encoded(result);save(out/"report.json",raw)
        need(read(pathlib.Path(__file__).absolute(),65536)==own,"complete reader source before/after")
        check();print("OPCODE_READBACK_REPORT "+base64.b64encode(raw).decode(),flush=True);check()
        print("OPCODE_COMPLETE_REPORTS_GZIP "+base64.b64encode(selected_raw).decode(),flush=True);check()
        for ordinal,at in enumerate(range(0,len(archive_raw),524288)):
            part=archive_raw[at:at+524288]
            print("OPCODE_RAW_ARCHIVE_PART "+json.dumps({"ordinal":ordinal,"offset":at,"pin":pin(part),"base64":base64.b64encode(part).decode()},separators=(",",":")),flush=True);check()
        print("OPCODE_READBACK_TERMINAL "+json.dumps({"passed":True,"report":pin(raw),"archive":pin(archive_raw),"elapsed_seconds":time.monotonic()-START}),flush=True);check()
    except BaseException as e:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        message=str(e)
        if "https://" in message or "http://" in message:message="network failure; private URL not exported"
        result.update(passed=False,error_type=type(e).__name__,error=message,elapsed_seconds=time.monotonic()-START)
        failure=encoded(result)
        if len(failure)>2<<20:failure=encoded({"passed":False,"error_type":type(e).__name__,"error":message,"failure_report_extent_exceeded":True})
        with (out/"HOLD.json").open("xb") as stream:
            os.fchmod(stream.fileno(),0o600);stream.write(failure);stream.flush();os.fsync(stream.fileno())
        if (out/"HOLD.json").read_bytes()!=failure:raise RuntimeError("failure report full readback")
        print("OPCODE_READBACK_HOLD "+json.dumps({"error_type":type(e).__name__,"error":message}),flush=True);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
