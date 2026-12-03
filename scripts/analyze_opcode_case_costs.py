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

# This successor only reads fixed retained evidence. It runs no product code.
import ast,collections
CUSTODY_COMMIT="44a78068e1ab9e81ec955a5853a8d0c4fb619983"
CUSTODY_TREE="fd02db9f6198429e14bbba346695d218ec6ea6e5"
INDEX_PIN={"bytes":11866,"sha256":"64095a7ae773743e735e95870b0baad5f2355062cece4e222ac68ad5f7bb943c"}
CASE_PIN={"bytes":2310836,"sha256":"640231742ee043922dd335e7581bcb3d319ee8b12145ebf713eff9241b4a62f4"}
COST_PIN={"bytes":429615,"sha256":"e48e67d30417ea33077d11b42d433f2b0eb206de68d028cf083ef3f0c36767af"}
CORE_PIN={"bytes":464026,"sha256":"68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"}
AUTHOR_PIN={"bytes":30787,"sha256":"2585c24855a498cbca714af156db659d1a37720d82bd785488ecc709e9a1036e"}
WRAPPER_PIN={"bytes":18406,"sha256":"ddfd54db9dd14f63447a2c568670b13a49294037903c6253a05a64971a27b25e"}
FUNCTION_PINS={"f0":{"bytes":4694,"sha256":"60ff3fb981838332db9941e43721ff59a446b1592406de6f358d4655a07ef32f"},"f56":{"bytes":630,"sha256":"1f5123a5d1aeb7dab2d1d1caefb4636bf4bbdab29c0aa61fc06c503c38ceaced"},"f66":{"bytes":6499,"sha256":"8a8bb5baee09760fbc15f554762964b792436fe992194208774fc06c8b16486a"},"f67":{"bytes":3756,"sha256":"827ff4b1b62f9c9db503f275e7500dc8d3f820d58efa0269fe20554e71d464e1"},"f68":{"bytes":14415,"sha256":"b974e02bb880d1dd4da25fa8bd3fa3ae204804e1f3ea1bb4997e9fd6a5cca436"},"f69":{"bytes":9359,"sha256":"650957af08abfde61ef218d5d53bdb234d1772cc1aa9346d1179706edd3b57fb"},"f71":{"bytes":39442,"sha256":"a698d9ff59de73f68b8078639285b60c14467f410e3043f168a8008e2eb22edc"}}
def complete_json_member(wrapper,name):
    row=wrapper["files"][name];raw=base64.b64decode(row["base64"],validate=True)
    need(pin(raw)==row["pin"],"complete wrapper member "+name)
    return raw,exact_json(raw)
def statistics(document):
    need(type(document) is dict and document.get("schema")=="hepta.hia.program.v8" and document.get("module")=="loan_reference",
         "actual positive canonical whole program")
    functions=document.get("functions")
    need(type(functions) is list and functions and len(functions)<=4096,"canonical function inventory")
    names=set();ops=collections.Counter();returns=[];block_count=0;max_params=0
    for fn in functions:
        need(type(fn) is dict and type(fn.get("name")) is str and fn["name"] not in names,"unique function")
        names.add(fn["name"]);types=fn.get("returns");blocks=fn.get("blocks")
        need(type(types) is list and all(type(t) is str for t in types) and type(blocks) is list and blocks,"actual canonical function members")
        for block in blocks:
            need(type(block) is dict and type(block.get("id")) is str and type(block.get("params")) is list and type(block.get("ops")) is list,"actual canonical block")
            max_params=max(max_params,len(block["params"]));block_count+=1
            for op in block["ops"]:
                need(type(op) is dict and type(op.get("op")) is str,"actual canonical instruction")
                ops[op["op"]]+=1
            term=block.get("term");need(type(term) is dict and type(term.get("op")) is str,"actual canonical terminator")
            if term["op"]=="ret":
                values=term.get("values")
                need(type(values) is list and all(type(n) is str for n in values) and len(values)==len(types),"native-accepted return arity remains whole")
                n=len(values)
                returns.append({"function":fn["name"],"block":block["id"],"width":n,
                                "types":dict(sorted(collections.Counter(types).items())),
                                "original_seven_indexed_list_pass_traversals":7*n*(n-1)//2})
    return {"functions":len(functions),"blocks":block_count,"instruction_count":sum(ops.values()),
            "opcodes":dict(sorted(ops.items())),"const_instruction_count":ops["const"],"max_block_params":max_params,
            "return_blocks":returns,"maximum_return_width":max((r["width"] for r in returns),default=0),
            "seven_indexed_list_pass_traversals":sum(r["original_seven_indexed_list_pass_traversals"] for r in returns)}
def check_source(core,author,wrapper):
    need(pin(core)==CORE_PIN and pin(author)==AUTHOR_PIN and pin(wrapper)==WRAPPER_PIN,"all actual complete source inputs")
    tree=ast.parse(author);body_text=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=="BODY" for t in n.targets))
    defs=ast.parse(body_text).body;need(all(isinstance(n,ast.FunctionDef) for n in defs),"complete original BODY functions")
    names=[n.name for n in defs];need(names.index("finish_return")==26 and names.index("transfer")==28 and len(names)==29,
                                "original complete function order")
    finish=next(n for n in defs if n.name=="finish_return")
    loops=[n for n in ast.walk(finish) if isinstance(n,ast.While) and ast.dump(n.test,include_attributes=False)==
           ast.dump(ast.parse("i < count(w, values)",mode="eval").body,include_attributes=False)]
    item_calls=[n for n in ast.walk(finish) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="item"]
    need(len(loops)==6 and len(item_calls)==8,"original six return loops and eight item call sites")
    text=core.decode("utf-8");functions={}
    for chunk in text.split("\nfn "):
        if chunk.startswith("hia-asm."):continue
        name=chunk.split("(",1)[0];functions[name]="fn "+chunk
    # The final function includes the source's last newline; all selected
    # functions are internal and retain their exact trailing 'end' bytes.
    for name,wanted in FUNCTION_PINS.items():
        raw=functions[name].encode();need(pin(raw)==wanted,"actual published complete "+name)
    need(functions["f68"].count('"function":"f56"')==8,"actual published return item calls")
    for caller,callee in (("f0","f69"),("f69","f66"),("f66","f71"),("f66","f67"),("f67","f68")):
        need('"function":"'+callee+'"' in functions[caller],"actual published admission path")
    need("core_call_hole:" in wrapper.decode() and "canonical_call_hole:" in wrapper.decode()
         and 'compact_option: .asciz "--agent-compact"' in wrapper.decode(),"actual compact Core wrapper")
    return {"core":pin(core),"author":pin(author),"wrapper":pin(wrapper),"function_pins":FUNCTION_PINS,
            "finish_return_function":"f68","item_function":"f56","instruction_function":"f71",
            "original_indexed_return_loops":6,"original_item_call_sites":8,
            "known_seven_unconditional_indexed_list_passes":7,
            "additional_return_loan_origin_walk_not_in_count":True,
            "source_control_flow_implication":"Successful compact wrapper admission calls Core; Core visits all blocks and instruction ops before return validation. This is source/accepted-input reasoning, not a runtime per-function counter.",
            "per_function_time_or_CPU_measured":False,"alias_safety_of_any_future_rewrite_proved":False}
def main():
    need(len(sys.argv)==5 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
         "isolated fixed read-only analysis invocation")
    own=read(pathlib.Path(__file__).absolute(),65536);need(pin(own)["sha256"]==sys.argv[4],"complete reader source")
    data=pathlib.Path(sys.argv[1]).absolute();inputs=pathlib.Path(sys.argv[2]).absolute();out=pathlib.Path(sys.argv[3]).absolute()
    out.mkdir(mode=0o700)
    result={"schema":"hepta.opcode-original-case-cost-attribution.v1","passed":False,"native_executed":False,
            "product_source_modified":False,"whole_cold_qualified":False,"original_failures_reclassified":False,
            "candidate_adopted":False,"observation_budget_seconds":300,"reader":pin(own)}
    observed={}
    def take(path,limit):
        value=read(path,limit);observed[str(path)]=pin(value);return value
    signal.signal(signal.SIGALRM,timeout);signal.signal(signal.SIGTERM,timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    try:
        commit=api("git/commits/"+CUSTODY_COMMIT);tree=api("git/trees/"+CUSTODY_TREE+"?recursive=1")
        need(commit["sha"]==CUSTODY_COMMIT and commit["tree"]["sha"]==CUSTODY_TREE
             and [p["sha"] for p in commit["parents"]]==["336e13dae3f4ed17d68a2ba4844a8156b5f1e8d2"]
             and tree["sha"]==CUSTODY_TREE and tree["truncated"] is False,"exact data-only custody")
        index_raw=take(data/"index.json",1<<20);need(pin(index_raw)==INDEX_PIN,"complete independently read index")
        index=exact_json(index_raw);need(len(index["chunks"])==22,"all original raw chunks")
        actual={r["path"]:{k:r[k] for k in ("mode","type","sha")} for r in tree["tree"] if r["type"]!="tree"}
        expected={"index.json":{"mode":"100644","type":"blob","sha":"fffe6c08efb676cf5b92aa8faf9574201eb1fb57"}}
        items={name:bytearray() for name in index["items"]}
        for ordinal,row in enumerate(index["chunks"]):
            need(row["ordinal"]==ordinal and row["offset"]==len(items[row["item"]]),"complete ordered chunks")
            expected[row["path"]]={"mode":"100644","type":"blob","sha":row["git_blob"]}
            carrier=take(data/row["path"],700000);need(pin(carrier)==row["carrier"],"whole ASCII carrier")
            need(hashlib.sha1(b"blob "+str(len(carrier)).encode()+b"\0"+carrier).hexdigest()==row["git_blob"],"actual carrier Git blob")
            raw=base64.b64decode(carrier,validate=True);need(pin(raw)==row["pin"],"whole raw chunk")
            items[row["item"]].extend(raw)
        need(actual==expected,"complete exact data-only tree")
        for name,value in items.items():need(pin(value)==index["items"][name],"complete reassembled item "+name)
        metadata_raw=gzip.decompress(items["complete-reports.json.gz"]);need(len(metadata_raw)<8<<20,"metadata extent")
        metadata=exact_json(metadata_raw)
        _,old_index=complete_json_member(metadata,"original-member-index.json")
        cost_raw,costs=complete_json_member(metadata,"per-case-costs.json");need(pin(cost_raw)==COST_PIN,"full actual 170-case cost table")
        need(len(costs)==170 and {c["ordinal"] for c in costs}==set(range(170)),"all original cost rows")
        by_ordinal={c["ordinal"]:c for c in costs}
        retained={};seen=[]
        with lzma.open(io.BytesIO(items["all-original-members.tar.xz"]),"rb") as stream,tarfile.open(fileobj=stream,mode="r|") as tar:
            for member in tar:
                check();need(len(seen)<len(old_index),"no extra archived member")
                row=old_index[len(seen)];need(member.name==row["path"].rstrip("/") and member.mode==stat.S_IMODE(row["mode"])
                    and not member.issym() and not member.islnk() and (member.isfile() or member.isdir()),"all original member names/types/modes")
                need(member.size==row["bytes"] and member.size<=64<<20,"bounded complete member extent")
                raw=b"" if member.isdir() else tar.extractfile(member).read(member.size+1)
                need(pin(raw)=={k:row[k] for k in ("bytes","sha256")},"complete original member bytes")
                if row["path"].endswith(("inputs/original-cases.zip","inputs/baseline.hepta","inputs/target.elf")):retained[row["path"]]=raw
                seen.append(row["path"])
        need(len(seen)==80 and seen==[r["path"] for r in old_index],"all original 80 members")
        case_raw=retained[PREFIX+"inputs/original-cases.zip"];need(pin(case_raw)==CASE_PIN,"complete original cases ZIP")
        case_members={}
        with zipfile.ZipFile(io.BytesIO(case_raw)) as z:
            case_index,case_decoded=zip_members(z,16<<20,lambda info,raw,row:case_members.__setitem__(info.filename,raw))
        need(len(case_index)==1191,"all original case ZIP members")
        cases=exact_json(case_members["case-index.json"]);need(len(cases)==170 and [x["ordinal"] for x in cases]==list(range(170)),"full exact case inventory")
        expected_case_names={"case-index.json"}
        for case in cases:
            for name,wanted in case["members"].items():
                need(pin(case_members[name])==wanted,"all original raw case members");expected_case_names.add(name)
        need(set(case_members)==expected_case_names,"exact complete case member set")
        core=take(inputs/"actual-core.hepta",1<<20);author=take(inputs/"core-author.py",65536);wrapper=take(inputs/"core-wrapper.S",65536)
        need(core==retained[PREFIX+"inputs/baseline.hepta"],"actual selected source equals original construction input")
        need(pin(retained[PREFIX+"inputs/target.elf"])==IMAGES["baseline"],"actual unchanged original native image")
        source=check_source(core,author,wrapper)
        rows=[];examples={};positive=0;all_ops=collections.Counter()
        for case in cases:
            check();ordinal=case["ordinal"];cost=by_ordinal[ordinal]
            stdin=case_members[case["prefix"]+".stdin"];stdout=case_members[case["prefix"]+".stdout"]
            need(pin(stdin)==cost["stdin"] and pin(stdout)==cost["stdout"] and cost["expected_exit"]==case["exit_code"]
                 and cost["original_record"]==case["record"] and case["argv_hex"]==cost["argv_hex"],"full cost and actual raw case binding")
            row={"ordinal":ordinal,"original_record":case["record"],"stdin":pin(stdin),"stdout":pin(stdout),
                 "exit_code":case["exit_code"],"baseline_cpu_seconds_mean":cost["baseline_measured_cpu_seconds_mean"],
                 "candidate_cpu_seconds_mean":cost["candidate_measured_cpu_seconds_mean"],"baseline_cpu_share":cost["baseline_cpu_share"]}
            if case["exit_code"]==0:
                need(case["argv_hex"]==["6368696c64","2d2d6167656e742d636f6d70616374"]\
                     and stdin.startswith(b"hia-asm.v1 hepta.hia.program.v8 loan_reference\n"),"actual complete positive compact source kind")
                doc=exact_json(stdout);facts=statistics(doc);row["program"]=facts;all_ops.update(facts["opcodes"]);positive+=1
            else:row["program"]=None
            rows.append(row)
            if ordinal in {0,43,44,45,152}:
                examples[str(ordinal)]={"original_record":case["record"],"stdin":{"pin":pin(stdin),"base64":base64.b64encode(stdin).decode()},
                                        "stdout":{"pin":pin(stdout),"base64":base64.b64encode(stdout).decode()},"exit_code":case["exit_code"]}
        need(positive==152,"all original 152 positive and 18 negative cases")
        rows.sort(key=lambda row:(-row["baseline_cpu_seconds_mean"],row["ordinal"]))
        total=sum(r["baseline_cpu_seconds_mean"] for r in rows);groups={}
        for row in rows:
            key="negative" if row["program"] is None else str(row["program"]["maximum_return_width"])
            group=groups.setdefault(key,{"cases":0,"baseline_cpu_seconds_mean_sum":0.0,"ordinals":[]})
            group["cases"]+=1;group["baseline_cpu_seconds_mean_sum"]+=row["baseline_cpu_seconds_mean"];group["ordinals"].append(row["ordinal"])
        for group in groups.values():group["baseline_cpu_share_percent"]=100*group["baseline_cpu_seconds_mean_sum"]/total
        table=encoded(rows);example_raw=encoded(examples)
        table_gz=gzip.compress(table,mtime=0);examples_gz=gzip.compress(example_raw,mtime=0)
        need(len(table_gz)<=200000 and len(examples_gz)<=200000,"bounded complete exported analysis")
        save(out/"per-case-program-costs.json.gz",table_gz);save(out/"actual-examples.json.gz",examples_gz)
        save(out/"source-attribution.json",encoded(source))
        for path,wanted in observed.items():need(pin(read(path,wanted["bytes"]))==wanted,"all physical analysis inputs before/after")
        need(read(pathlib.Path(__file__).absolute(),65536)==own,"entire reader before/after")
        result.update(passed=True,custody_commit=CUSTODY_COMMIT,custody_tree=CUSTODY_TREE,custody_index=INDEX_PIN,
            complete_original_members=80,complete_raw_case_members=1191,original_case_count=170,positive_cases=152,negative_cases=18,
            case_archive=CASE_PIN,cost_table=COST_PIN,actual_native_image=IMAGES["baseline"],source_attribution=source,
            CPU_scope="Per-call RUSAGE_CHILDREN before/after deltas from the prior actual native experiment; no CPU measurement executed by this analysis.",
            grouped_by_maximum_return_width=groups,all_positive_opcodes=dict(sorted(all_ops.items())),top_20_cases=rows[:20],
            complete_table={"raw":pin(table),"gzip":pin(table_gz)},actual_examples={"raw":pin(example_raw),"gzip":pin(examples_gz)},
            static_work_count_scope="7*n*(n-1)/2 counts the original successful six values-list passes plus the types-list pass. Additional return-loan origin traversal is omitted. It is not a CPU estimate or a proven optimization benefit.",
            source_alias_safety_of_future_candidate=False,optimization_proposed_or_qualified=False,elapsed_seconds=time.monotonic()-START)
        raw=encoded(result);need(len(raw)<=200000,"bounded complete report");save(out/"report.json",raw)
        check();print("OPCODE_COST_ATTRIBUTION_REPORT "+base64.b64encode(raw).decode(),flush=True);check()
        print("OPCODE_COST_ATTRIBUTION_TABLE "+base64.b64encode(table_gz).decode(),flush=True);check()
        print("OPCODE_COST_ATTRIBUTION_EXAMPLES "+base64.b64encode(examples_gz).decode(),flush=True);check()
        print("OPCODE_COST_ATTRIBUTION_TERMINAL "+json.dumps({"passed":True,"report":pin(raw),"elapsed_seconds":time.monotonic()-START}),flush=True);check()
    except BaseException as error:
        signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGTERM,signal.SIG_IGN)
        message=str(error)
        if "https://" in message or "http://" in message:message="network failure; private URL not exported"
        result.update(passed=False,error_type=type(error).__name__,error=message,elapsed_seconds=time.monotonic()-START)
        raw=encoded(result)
        if len(raw)>2<<20:raw=encoded({"passed":False,"error_type":type(error).__name__,"error":message})
        with (out/"HOLD.json").open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
        if (out/"HOLD.json").read_bytes()!=raw:raise RuntimeError("complete HOLD readback")
        print("OPCODE_COST_ATTRIBUTION_HOLD "+json.dumps({"error_type":type(error).__name__,"error":message}),flush=True);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
