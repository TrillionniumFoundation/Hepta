#!/usr/bin/env python3
"""Read-only closure of one fixed ten-call Worker comparison.

The original ABBA owner remains HOLD. This reader runs no native business.
It supports exactly the bounded 39 single-insert transactions emitted by
these fresh manifest-only state roots, not arbitrary production WAL recovery.
"""
from __future__ import annotations
import ast,copy,hashlib,json,math,os,pathlib,re,stat,struct,sys,time,traceback

ROOT=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-evaluate-full-sha-inline-20261203-2c4ada-rog-v1")
BASE=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-E-bootstrap-mcp-component-20261203-2c4ada-v1")
ORDER=[["empty","A"],["empty","B"],["empty","B"],["empty","A"],["fresh","A"],["fresh","B"],["existing","A"],["existing","B"],["existing","B"],["existing","A"]]
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
COLUMNS={1:("id","sha256","uri","kind","metadata","content_key"),
         2:("id","sha256","artifact"),
         5:("sequence","context_id","tool","request_id","wall_ns","status","details")}
PROFILE_NAMES=("artifact","backend","compiler","lowering","plan","target","validation")
RESOURCE_NAMES=("assembly_grammar","buffer_lifecycle_guide","byte_bootstrap_guide","core_language","cost_policy_schema","diagnostics","examples","machine_plan_guide","machine_validation_guide","macro_policy","macro_policy_guide","objective_schema","plan_schema","proof_contract","proof_contract_guide","schema_registry","self_hosting_core_guide","self_hosting_core_support","workload_schema")
MANIFEST_KEYS={"catalog_sha256","cold_start","cold_start_learning_or_net_benefit_proved","consumer_api","execution_authority","initial_slot","installation","profile_manifests","profiles","resources","schema","status","unknown_external_costs"}
HEX64=re.compile(r"[0-9a-f]{64}")
def require(ok,message):
    if not ok: raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(raw):return {"bytes":len(raw),"sha256":sha(raw)}
def encoded(value):return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def strict(raw):
    def unique(items):
        out={}
        for k,v in items:
            require(k not in out,"duplicate JSON member");out[k]=v
        return out
    def bad(x):raise ValueError("non-finite JSON")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
def read(path,maximum=16<<20):
    path=pathlib.Path(path);before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and not before.st_mode&0o022 and before.st_uid in(0,os.geteuid()) and 0<=before.st_size<=maximum,"unsafe input "+str(path))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        captured=os.fstat(fd);require(all(getattr(before,k)==getattr(captured,k)for k in FIELDS),"capture identity changed")
        with os.fdopen(os.dup(fd),"rb")as f:raw=f.read(maximum+1)
        after=path.lstat();last=os.fstat(fd)
        require(len(raw)==before.st_size and all(getattr(before,k)==getattr(after,k)==getattr(last,k)for k in FIELDS),"capture changed")
        return raw,{**pin(raw),"path":str(path),"stat":[getattr(before,k)for k in FIELDS]}
    finally:os.close(fd)
def tree(path):
    path=pathlib.Path(path);data={};records={};directories={}
    require(path.is_dir() and not path.is_symlink(),"missing state root")
    for p in [path,*sorted(path.rglob("*"))]:
        s=p.lstat()
        if stat.S_ISDIR(s.st_mode):
            require(s.st_uid==os.geteuid() and not s.st_mode&0o022,"unsafe state directory")
            directories[str(p.relative_to(path))]=[getattr(s,k)for k in FIELDS]
        else:
            b,r=read(p);rel=str(p.relative_to(path));data[rel]=b;records[rel]=r
    return data,records,directories
def legacy_tree(path):
    path=pathlib.Path(path);rows=[]
    if path.exists():
        for p in sorted(path.rglob("*")):
            s=p.lstat()
            if stat.S_ISDIR(s.st_mode):continue
            b,_=read(p);rows.append({"path":str(p.relative_to(path)),"mode":stat.S_IMODE(s.st_mode),**pin(b)})
    return rows

def typed_row(raw,table):
    require(table in COLUMNS and len(raw)>=32,"row table/header")
    magic,version,got,count=struct.unpack_from("<8s3Q",raw)
    require((magic,version,got,count)==(b"HIAROW01",1,table,len(COLUMNS[table])),"row header")
    offset=32+24*count;require(offset<=len(raw),"row directory extent");values=[]
    for i in range(count):
        tag,at,size=struct.unpack_from("<3Q",raw,32+24*i)
        require(at==offset and size<=len(raw)-offset,"row cell extent")
        payload=raw[at:at+size]
        if tag==0 and size==0:value=None
        elif tag==1 and size==8:value=struct.unpack("<q",payload)[0]
        elif tag==3:value=payload.decode("utf-8")
        else:raise ValueError("unsupported manifest transcript row type")
        values.append(value);offset+=size
    require(offset==len(raw),"row trailing bytes")
    return dict(zip(COLUMNS[table],values,strict=True))

def wal_records(wal):
    require(type(wal)is bytes and 0<len(wal)<=1<<20,"WAL extent")
    at=0;records=[];rows=[];commits=[];pending=None;lastrow={1:0,2:0,5:0}
    while at<len(wal):
        require(len(records)<4096 and len(wal)-at>=96,"WAL truncated header")
        magic,total,tid,kind,table,nk,nv,aux=struct.unpack_from("<8s7Q",wal,at)
        require(magic==b"HIAWAL01" and total==96+nk+nv and 96<=total<=len(wal)-at,"WAL record extent")
        raw=wal[at:at+total]
        require(hashlib.sha256(raw[:-32]).digest()==raw[-32:],"WAL record digest")
        record={"offset":at,"bytes":total,"transaction":tid,"kind":kind,"table":table,"sha256":sha(raw)}
        if kind==1:
            require(pending is None and (table,nk,nv,aux)==(0,0,0,0) and tid==len(records)+1,"WAL BEGIN")
            pending={"transaction":tid,"puts":[]}
        elif kind==2:
            require(pending is not None and tid==pending["transaction"] and table in COLUMNS and nk==32 and nv>0 and aux==0,"WAL PUT")
            key=raw[64:96];km,kv,kt,rowid=struct.unpack("<8s3Q",key)
            require((km,kv,kt)==(b"HIARID01",1,table) and rowid==lastrow[table]+1,"WAL row key")
            values=typed_row(raw[96:-32],table)
            row={"table":table,"rowid":rowid,"values":values,"record":record}
            pending["puts"].append(row);lastrow[table]=rowid
        elif kind==4:
            require(pending is not None and tid==pending["transaction"] and (table,nk,nv)==(0,0,0) and aux==len(pending["puts"])==1,"WAL COMMIT")
            rows.extend(pending["puts"]);pending=None
            commits.append({"generation":len(commits)+1,"end":at+total,"records":len(records)+1,"last_transaction":tid})
        else:raise ValueError("unsupported manifest transcript WAL operation")
        records.append(record);at+=total
    require(pending is None and at==len(wal),"WAL uncommitted suffix")
    require(len(records)==117 and len(commits)==39 and lastrow=={1:28,2:8,5:3},"unexpected manifest transcript shape")
    return {"records":records,"rows":rows,"commits":commits,"wal":pin(wal)}

def anchors(wal,namespace,values,parsed):
    require(type(namespace)is bytes and len(namespace)==16 and namespace!=bytes(16),"namespace extent")
    boundaries=[{"generation":0,"end":0,"records":0,"last_transaction":0},*parsed["commits"]]
    names=["anchor.%016x"%x["generation"]for x in boundaries]
    require(set(values)==set(names) and len(values)==40,"anchor sequence")
    out=[]
    for boundary,name in zip(boundaries,names,strict=True):
        raw=values[name];require(len(raw)==128,"anchor extent")
        head=struct.unpack_from("<8s7Q",raw)
        expected=(b"HIAWAK01",1,boundary["generation"],boundary["end"],boundary["records"],boundary["generation"],boundary["last_transaction"],0)
        require(head==expected,"anchor counters/commit boundary")
        require(raw[64:80]==namespace and raw[112:]==bytes(16),"anchor namespace/reserved")
        require(raw[80:112]==hashlib.sha256(wal[:boundary["end"]]).digest(),"anchor WAL-prefix digest")
        out.append({"name":name,**pin(raw),"wal_end":boundary["end"]})
    require(boundaries[-1]["end"]==len(wal),"anchor leaves uncommitted extent")
    return out

def validate_rows(rows,contents,request_id):
    artifacts={};uris=set();keys=set();profiles={};costs=[]
    for row in rows:
        v=row["values"]
        if row["table"]==1:
            require(re.fullmatch(r"a-[0-9a-f]{32}",v["id"])is not None and re.fullmatch(r"hia://artifacts/[0-9a-f]{32}",v["uri"])is not None,"artifact identifier/URI")
            require(v["id"]not in artifacts and v["uri"]not in uris and v["content_key"]not in keys,"duplicate artifact identity")
            require(type(v["sha256"])is str and HEX64.fullmatch(v["sha256"]) and type(v["kind"])is str and type(v["metadata"])is str,"artifact fields")
            metadata=strict(v["metadata"])
            require(encoded(metadata).decode()==v["metadata"],"artifact metadata canonical encoding")
            expected=sha(encoded({"sha256":v["sha256"],"kind":v["kind"],"metadata":metadata}))
            require(v["content_key"]==expected,"artifact content-key derivation")
            require(v["sha256"]in contents and sha(contents[v["sha256"]])==v["sha256"],"artifact physical bytes")
            artifacts[v["id"]]={**v,"rowid":row["rowid"],"record_offset":row["record"]["offset"]}
            uris.add(v["uri"]);keys.add(v["content_key"])
        elif row["table"]==2:
            require(v["id"]not in profiles and HEX64.fullmatch(v["sha256"]) and type(v["artifact"])is str,"profile row")
            ref=strict(v["artifact"]);require(encoded(ref).decode()==v["artifact"],"profile reference encoding")
            profiles[v["id"]]={**v,"reference":ref}
        elif row["table"]==5:
            require(type(v["sequence"])is int and v["sequence"]==row["rowid"] and v["context_id"]is None and v["tool"]=="hia_describe" and v["request_id"]==request_id and v["status"]=="completed","cost row business binding")
            require(type(v["wall_ns"])is str and re.fullmatch(r"0|[1-9][0-9]{0,11}",v["wall_ns"]) and 0<=int(v["wall_ns"])<=120_000_000_000,"cost recorded bound")
            require(strict(v["details"])=={"error":None,"replayed":False} and encoded(strict(v["details"])).decode()==v["details"],"cost details")
            costs.append(v)
        else:raise ValueError("unexpected table")
    require(len(artifacts)==28 and len(profiles)==8 and len(costs)==3,"table counts")
    require({v["sha256"]for v in artifacts.values()}==set(contents) and len(contents)==28,"physical artifact inventory")
    for p in profiles.values():
        validate_ref(p["reference"],artifacts)
        require(p["sha256"]==p["reference"]["sha256"],"profile content binding")
    return {"artifacts":artifacts,"profiles":profiles,"costs":costs}

def validate_ref(ref,artifacts):
    require(type(ref)is dict and set(ref)=={"id","sha256","uri"} and all(type(v)is str for v in ref.values()),"reference schema")
    require(ref["id"]in artifacts,"reference missing WAL id")
    row=artifacts[ref["id"]]
    require(all(ref[k]==row[k]for k in("id","sha256","uri")),"reference WAL binding")
    return row

def validate_response(raw,body,installation,expected_manifest=None):
    obj=strict(raw)
    require(type(obj)is dict and set(obj)=={"schema","complete","tool","request_sha256","profile_sha256","catalog_sha256","worker_sha256","backend_sha256","native_helpers_sha256","response"},"response envelope fields")
    require(obj["schema"]=="hia-agent-worker-report-v1" and obj["complete"]is True and obj["tool"]=="hia_describe","response completion")
    require(all(obj[k]==body[k]for k in("request_sha256","profile_sha256","catalog_sha256")),"response request identity")
    require(all(obj[k]==installation[k]for k in installation),"response installation identity")
    response=obj["response"];require(set(response)=={"contract_version","request_id","result","status"} and response["contract_version"]=="hepta.hia.agent-native.v1" and response["status"]=="completed","business response")
    require(response["request_id"]=="r-ccd0519b64108e64610a497f8c56c60a5ebcbaadcf660771ec17b9dba2e2090c","request identifier")
    result=response["result"]
    require(set(result)=={"artifact_profiles","backend_profiles","catalog_sha256","language_catalogs","manifest","next_cursor","resources"} and result["next_cursor"]is None and result["catalog_sha256"]==body["catalog_sha256"],"manifest response shape")
    require(result["resources"]==[result["manifest"]],"response manifest repetition")
    if expected_manifest is not None:require(result["manifest"]==expected_manifest,"response manifest differs")
    return obj

def validate_manifest(ref,rows,contents,installation):
    artifact=validate_ref(ref,rows["artifacts"])
    require(artifact["kind"]=="discovery" and artifact["metadata"]=="{}","manifest artifact kind")
    manifest=strict(contents[ref["sha256"]])
    require(set(manifest)==MANIFEST_KEYS and manifest["schema"]=="hepta.hia.agent.manifest.v1","manifest schema")
    require(manifest["installation"]==installation and manifest["catalog_sha256"]==installation["catalog_sha256"],"manifest installation")
    require(set(manifest["profiles"])==set(PROFILE_NAMES) and set(manifest["profile_manifests"])==set(PROFILE_NAMES) and set(manifest["resources"])==set(RESOURCE_NAMES),"manifest reference names")
    bound=[]
    for group,names in(("profile_manifests",PROFILE_NAMES),("resources",RESOURCE_NAMES)):
        for name in names:
            r=manifest[group][name];item=validate_ref(r,rows["artifacts"])
            if group=="profile_manifests":
                p=manifest["profiles"][name]
                require(set(p)=={"id","sha256"} and p["sha256"]==r["sha256"] and p["id"]in rows["profiles"],"manifest profile identity")
                require(rows["profiles"][p["id"]]["reference"]==r,"profile row reference")
            bound.append({"group":group,"name":name,"reference":r,"content":pin(contents[r["sha256"]]),"rowid":item["rowid"],"record_offset":item["record_offset"],"content_key":item["content_key"],"kind":item["kind"],"metadata":item["metadata"]})
    require(len(bound)==26 and len({r["reference"]["id"]for r in bound})==26,"manifest distinct references")
    return manifest,bound

def state_view(data,request_id,manifest_ref,installation):
    names=set(data);require("store/namespace.bin"in names and "store/wal.data"in names and data.get("store/wal.lock")==b"","store files")
    av={p.split("/",1)[1]:b for p,b in data.items()if p.startswith("store/anchor.")}
    contents={p.split("/",1)[1]:b for p,b in data.items()if p.startswith("artifacts/")}
    require(all(HEX64.fullmatch(k)for k in contents),"artifact file names")
    expected={"store/namespace.bin","store/wal.data","store/wal.lock"}|{"store/"+n for n in av}|{"artifacts/"+n for n in contents}
    require(names==expected and len(names)==71,"state inventory")
    wal=data["store/wal.data"];parsed=wal_records(wal);anchor_rows=anchors(wal,data["store/namespace.bin"],av,parsed)
    rows=validate_rows(parsed["rows"],contents,request_id)
    manifest,bound=validate_manifest(manifest_ref,rows,contents,installation)
    return {"parsed":parsed,"anchors":anchor_rows,"namespace":data["store/namespace.bin"].hex(),"rows":rows,"contents":contents,"manifest":manifest,"references":bound}

def compare_states(a,b,responses):
    am,bm=a["manifest"],b["manifest"]
    for key in MANIFEST_KEYS-{"profile_manifests","resources"}:
        require(am[key]==bm[key],"non-reference manifest difference: "+key)
    pairs=[]
    for ar,br in zip(a["references"],b["references"],strict=True):
        require((ar["group"],ar["name"])==(br["group"],br["name"]),"reference order")
        require(ar["content"]==br["content"] and all(ar[k]==br[k]for k in("content_key","kind","metadata")),"reference content differs")
        require(a["contents"][ar["reference"]["sha256"]]==b["contents"][br["reference"]["sha256"]],"reference full bytes differ")
        pairs.append({"group":ar["group"],"name":ar["name"],"A":ar["reference"],"B":br["reference"],"content":ar["content"],"content_key":ar["content_key"]})
    for name in a["rows"]["profiles"]:
        require(name in b["rows"]["profiles"] and a["rows"]["profiles"][name]["sha256"]==b["rows"]["profiles"][name]["sha256"],"profile inventory differs")
        ar=a["rows"]["profiles"][name]["reference"];br=b["rows"]["profiles"][name]["reference"]
        require(a["contents"][ar["sha256"]]==b["contents"][br["sha256"]],"profile full bytes differ")
    require(set(a["rows"]["profiles"])==set(b["rows"]["profiles"]),"profile names differ")
    aa={v["content_key"]:v for v in a["rows"]["artifacts"].values()if v["id"]!=responses["A"]["response"]["result"]["manifest"]["id"]}
    ba={v["content_key"]:v for v in b["rows"]["artifacts"].values()if v["id"]!=responses["B"]["response"]["result"]["manifest"]["id"]}
    require(set(aa)==set(ba) and len(aa)==27,"non-manifest artifact content inventory")
    for key,av in aa.items():
        bv=ba[key];require(all(av[k]==bv[k]for k in("sha256","kind","metadata","content_key"))and a["contents"][av["sha256"]]==b["contents"][bv["sha256"]],"artifact semantic/full-byte difference")
    ao,bo=responses["A"],responses["B"]
    require(set(ao)==set(bo),"response envelope shape differs")
    for key in ao.keys()-{"response"}:require(ao[key]==bo[key],"response non-business differs")
    for key in ao["response"].keys()-{"result"}:require(ao["response"][key]==bo["response"][key],"response metadata differs")
    for key in ao["response"]["result"].keys()-{"manifest","resources"}:require(ao["response"]["result"][key]==bo["response"]["result"][key],"response fixed result differs")
    return pairs

def negative_controls(data,view,body,installation,response):
    done=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,UnicodeError,struct.error):done.append(name)
        else:raise ValueError("negative control accepted: "+name)
    wal=data["store/wal.data"];parsed=view["parsed"];anchor_values={k.split("/",1)[1]:v for k,v in data.items()if k.startswith("store/anchor.")}
    def edited_record(index,relative,replacement):
        row=parsed["records"][index];out=bytearray(wal);at=row["offset"];out[at+relative:at+relative+len(replacement)]=replacement
        end=at+row["bytes"];out[end-32:end]=hashlib.sha256(out[at:end-32]).digest()
        return bytes(out)
    reject("WAL_truncated",lambda:wal_records(wal[:-1]))
    bad=bytearray(wal);bad[64]^=1
    reject("WAL_digest",lambda:wal_records(bytes(bad)))
    reject("WAL_magic",lambda:wal_records(edited_record(0,0,b"BADWAL01")))
    reject("WAL_extent",lambda:wal_records(edited_record(0,8,struct.pack("<Q",95))))
    reject("BEGIN_transaction_sequence",lambda:wal_records(edited_record(0,16,struct.pack("<Q",9))))
    reject("unsupported_operation",lambda:wal_records(edited_record(1,24,struct.pack("<Q",3))))
    reject("PUT_wrong_transaction",lambda:wal_records(edited_record(1,16,struct.pack("<Q",2))))
    reject("PUT_wrong_key_table",lambda:wal_records(edited_record(1,80,struct.pack("<Q",2))))
    reject("PUT_wrong_rowid",lambda:wal_records(edited_record(1,88,struct.pack("<Q",2))))
    reject("row_wrong_table",lambda:wal_records(edited_record(1,112,struct.pack("<Q",2))))
    reject("row_wrong_columns",lambda:wal_records(edited_record(1,120,struct.pack("<Q",5))))
    reject("row_cell_type",lambda:wal_records(edited_record(1,128,struct.pack("<Q",4))))
    reject("row_cell_offset",lambda:wal_records(edited_record(1,136,struct.pack("<Q",175))))
    reject("COMMIT_count",lambda:wal_records(edited_record(2,56,struct.pack("<Q",0))))
    reject("uncommitted_suffix",lambda:wal_records(wal[:-96]))
    reject("anchor_missing",lambda:anchors(wal,data["store/namespace.bin"],dict(list(anchor_values.items())[:-1]),parsed))
    bad_anchors=dict(anchor_values);name=sorted(bad_anchors)[-1];raw=bytearray(bad_anchors[name]);raw[80]^=1;bad_anchors[name]=bytes(raw)
    reject("anchor_WAL_digest",lambda:anchors(wal,data["store/namespace.bin"],bad_anchors,parsed))
    reject("anchor_namespace",lambda:anchors(wal,bytes(16),anchor_values,parsed))
    reject("anchor_foreign_nonzero_namespace",lambda:anchors(wal,bytes(15)+b"\x01",anchor_values,parsed))
    bad_anchors=dict(anchor_values);raw=bytearray(bad_anchors[name]);struct.pack_into("<Q",raw,48,1);bad_anchors[name]=bytes(raw)
    reject("anchor_last_transaction",lambda:anchors(wal,data["store/namespace.bin"],bad_anchors,parsed))
    for field in("id","uri","content_key"):
        rows=copy.deepcopy(parsed["rows"]);arts=[r for r in rows if r["table"]==1];arts[1]["values"][field]=arts[0]["values"][field]
        reject("duplicate_artifact_"+field,lambda rows=rows:validate_rows(rows,view["contents"],response["response"]["request_id"]))
    rows=copy.deepcopy(parsed["rows"]);next(r for r in rows if r["table"]==1)["values"]["content_key"]="0"*64
    reject("artifact_content_key",lambda:validate_rows(rows,view["contents"],response["response"]["request_id"]))
    contents=dict(view["contents"]);name=next(iter(contents));contents[name]+=b"x"
    reject("artifact_full_bytes",lambda:validate_rows(parsed["rows"],contents,response["response"]["request_id"]))
    ref=copy.deepcopy(response["response"]["result"]["manifest"]);ref["uri"]="hia://artifacts/"+"0"*32
    reject("manifest_URI_swap",lambda:validate_manifest(ref,view["rows"],view["contents"],installation))
    ref=copy.deepcopy(response["response"]["result"]["manifest"]);ref["id"]="a-"+"0"*32
    reject("manifest_unknown_id",lambda:validate_manifest(ref,view["rows"],view["contents"],installation))
    rows=copy.deepcopy(parsed["rows"]);next(r for r in rows if r["table"]==2)["values"]["sha256"]="0"*64
    reject("profile_SHA_binding",lambda:validate_rows(rows,view["contents"],response["response"]["request_id"]))
    rows=copy.deepcopy(parsed["rows"]);next(r for r in rows if r["table"]==5)["values"]["status"]="pending"
    reject("cost_uncompleted",lambda:validate_rows(rows,view["contents"],response["response"]["request_id"]))
    for field,badvalue in(("complete",False),("request_sha256","0"*64),("native_helpers_sha256","0"*64)):
        obj=copy.deepcopy(response);obj[field]=badvalue
        reject("response_"+field,lambda obj=obj:validate_response(encoded(obj),body,installation))
    obj=copy.deepcopy(response);obj["response"]["result"]["resources"]=[]
    reject("response_resource_binding",lambda:validate_response(encoded(obj),body,installation))
    other=copy.deepcopy(view);other["manifest"]["consumer_api"]="changed"
    reject("cross_state_non_reference_mutation",lambda:compare_states(view,other,{"A":response,"B":response}))
    require(len(done)==34,"negative control accounting")
    return done

def main():
    os.umask(0o077);out=ROOT/"runtime-ABBA-readback-v2";out.mkdir(mode=0o700,exist_ok=False)
    began=time.monotonic();report={"schema":"hepta.actual-full-Worker-SHA-readonly-ABBA-closure.v1","status":"HOLD","new_native_executions":0,"original_observer_status":"HOLD","original_observer_report_unchanged":False,"whole_Worker_qualified":False,"whole_package_qualified":False,"statistical_superiority_claim":False,"original_business_key_reused":False}
    captured={}
    def cap(path,digest=None):
        raw,row=read(path);require(digest is None or sha(raw)==digest,"input expected SHA "+str(path));captured[str(path)]=row;return raw
    try:
        original_path=ROOT/"runtime-ABBA-v1/REPORT.json";raw=cap(original_path,"d85a904e61981c7454308253effb07670f21a648283483be081e99b622ac7754");original=strict(raw)
        require(original["status"]=="HOLD" and original["error"]["type"]=="AssertionError" and len(original["calls"])==10,"original observer disposition")
        require(original["plan"]["call_order"]==ORDER and original["plan"]["source_commit"]=="778ac467f324887f9156cda8739492f346f99826","frozen plan")
        report["original_report"]=pin(raw);report["original_error"]=original["error"];report["frozen_plan"]=original["plan"];report["machine"]=original["machine"]
        helper_raw=cap(BASE/"hia_e_worker_bootstrap_entry_component.py",original["plan"]["owner_sha256"])
        for rel,digest in(("hepta/hia_agent_store_native.py","466c91da58b1df84dee618a9eb69145777ac13c3e14c7e598bbbdaae978523b1"),("hepta/hia_agent_store.py","28f8eeeee9b788c36678523434663783406ae7816823be24aeebcd8b201d9367")):cap(ROOT/"source"/rel,digest)
        asttree=ast.parse((ROOT/"source/hepta/hia_agent_store_native.py").read_text());literal={}
        for node in asttree.body:
            if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)and node.targets[0].id in("_COLUMNS","_TABLE_IDS"):literal[node.targets[0].id]=ast.literal_eval(node.value)
        require({i:tuple(literal["_COLUMNS"][literal["_TABLE_IDS"][i-1]])for i in COLUMNS}==COLUMNS,"pure row/table source mapping")
        for path,before in original["installation_preflight_inputs"].items():
            _,now=read(path);require(now==before,"post-run original input identity drift: "+path);captured[path]=now
        report["original_preflight_input_count"]=len(original["installation_preflight_inputs"])
        report["original_preflight_inputs_unchanged_after_all_calls"]=True
        sourcepins={"tools/generate_hia_readonly_worker_capsule.py":"4b753bfe647adec62f1288dfc0a85591aa22183fd6c06165b55d2c3d5d48da31","examples/hia_bootstrap/worker_evaluate_full_capsule.hepta":"60edca2e8ea7f54a64320471a43714137c9e51a81b643b2b6660037fac91716e","tests/test_hia_worker_full_authority_sha_inline.py":"c3198746ce8144a091be7db728b878acc341ebcf606203859665d165c9df4589"}
        for rel,digest in sourcepins.items():cap(ROOT/"source"/rel,digest)
        report["candidate_source_pins"]=sourcepins
        phase_raw=cap(BASE/"worker-phase-diagnosis-v2/REPORT.json","188704bf09b4c12de6864df0a5fb371d2769a9fdcbe719d0837c1638405ab149")
        phase=strict(phase_raw);require(phase["original_failed_component_state_unchanged"]is True,"old state prior custody")
        original_mcp=strict(cap(BASE/"mcp-v1/report.json",original["plan"]["original_component_report_sha256"]))
        first=sorted(original_mcp["original_native_jobs"].values(),key=lambda x:x["record"]["created_unix_ms"])[0]["record"];oldstate=pathlib.Path(first["args"][first["args"].index("--state-root")+1])
        require(legacy_tree(oldstate)==phase["original_state_before"],"original failed component state changed")
        report["original_failed_component_state_matches_prior_frozen_phase"]=True;report["prior_phase_report"]=pin(phase_raw)
        expected_installation={field:first["args"][first["args"].index(flag)+1]for field,flag in(("worker_sha256","--expected-worker-sha256"),("backend_sha256","--expected-backend-sha256"),("catalog_sha256","--expected-catalog-sha256"),("native_helpers_sha256","--expected-native-helpers-sha256"))}
        views={};responses={};response_raws={"A":[],"B":[]};body=None;installation=None
        actual_calls=[]
        for expected,row in zip(ORDER,original["calls"],strict=True):
            require([row["kind"],row["variant"]]==expected,"call order")
            call=row["call"];i=row["ordinal"];kind,label=expected
            require(i==len(actual_calls)+1 and call["status"]=="exited" and type(call["returncode"])is int and call["returncode"]==(4 if kind=="empty" else 0),"original native terminal")
            require(all(call.get(k)is True for k in("cleanup_confirmed","exact_child_echild","streams_complete"))and call["wall_limit_seconds"]==120 and call["cleanup_limit_seconds"]==3 and call["work_seconds"]<=120 and call["cleanup_seconds"]<=3 and "error"not in call and "cleanup_error"not in call,"original owner bounds")
            require(call["stdin_descriptor"]["sealed"]is True and call["stdin_descriptor"]["seals"]==15 and call["stdin_descriptor"]["offset"]==0 and call["automatic_retry"]is False,"original sealed input")
            folder=ROOT/"runtime-ABBA-v1"/("%02d-%s-%s"%(i,kind,label));process=strict(cap(folder/"process.json"))
            require(process==call,"raw per-call receipt")
            streams={}
            for name in("stdout","stderr"):
                streams[name]=cap(folder/(name+".raw"),call["files"][name]["sha256"]);require(pin(streams[name])==call["files"][name],"raw stream size")
            stdin=cap(folder/"stdin.raw",call["stdin"]["sha256"]);require(pin(stdin)==call["stdin"]and len(stdin)==call["stdin_descriptor"]["bytes"],"raw stdin")
            require(call["executable"]=={"bytes":original["plan"][label]["entry_bytes"],"sha256":original["plan"][label]["entry_sha256"]},"actual entry pin")
            expected_args=list(first["args"]);expected_args[expected_args.index("--state-root")+1]=str(ROOT/"runtime-ABBA-v1"/("private-state-"+label));expected_args[expected_args.index("--native-helpers-manifest")+1]=str(ROOT/"runtime-entry-preparation-v1"/("installation-"+label)/"worker.json")
            require(call["arguments"]==expected_args and call["installed_path"]==str(ROOT/"runtime-entry-preparation-v1"/("installation-"+label)/"hia-agent-worker")and call["argv"]==[call["installed_path"],*expected_args],"actual argv binding")
            if kind=="empty":
                require(streams=={"stdout":b"","stderr":b"native HIA Worker launcher refused\n"}and stdin==b""and row["state_file_count"]==0,"empty-input refusal")
            else:
                require(streams["stderr"]==b"" and len(stdin)==350 and sha(stdin)==original["plan"]["request_sha256"],"positive raw streams")
                current=strict(stdin);require(sha(encoded({k:v for k,v in current.items()if k!="request_sha256"}))==current["request_sha256"],"request semantic digest")
                if body is None:
                    body=current;installation={k:strict(streams["stdout"])[k]for k in("worker_sha256","backend_sha256","catalog_sha256","native_helpers_sha256")}
                    require(installation==expected_installation and installation["native_helpers_sha256"]==original["plan"]["profile_sha256"],"frozen installation")
                    require(set(body)=={"schema","tool","arguments","catalog_sha256","profile_sha256","request_sha256"} and body["schema"]=="hia-agent-worker-request-v1" and body["tool"]=="hia_describe" and body["arguments"]=={"section":"manifest"},"exact request contract")
                require(current==body,"request bytes/semantics differ")
                responses[label]=validate_response(streams["stdout"],body,installation)
                response_raws[label].append(streams["stdout"])
            actual_calls.append(row)
        for label in("A","B"):
            require(len(response_raws[label])==3 and len(set(response_raws[label]))==1,"same-state response bytes differ")
            data,records,dirs=tree(ROOT/"runtime-ABBA-v1"/("private-state-"+label))
            views[label]=state_view(data,responses[label]["response"]["request_id"],responses[label]["response"]["result"]["manifest"],installation)
            views[label]["physical_before"]={"files":records,"directories":dirs};views[label]["raw_data"]=data
        require(views["A"]["namespace"]!=views["B"]["namespace"],"independent namespaces unexpectedly equal")
        pairs=compare_states(views["A"],views["B"],responses)
        for label in("A","B"):
            result=responses[label]["response"]["result"]
            for key,pname in(("artifact_profiles","artifact"),("backend_profiles","backend")):require(result[key]==[views[label]["manifest"]["profiles"][pname]],"result profile projection")
            lang=result["language_catalogs"];require(len(lang)==1 and lang[0]["id"]=="hepta.hia.program.v8" and views[label]["rows"]["profiles"][lang[0]["id"]]["sha256"]==lang[0]["sha256"],"language catalog projection")
        controls=negative_controls(views["A"]["raw_data"],views["A"],body,installation,responses["A"])
        report["negative_controls"]=controls;report["references_cross_state"]=pairs;report["calls"]=actual_calls
        report["state_closure"]={}
        for label,view in views.items():
            report["state_closure"][label]={"namespace_hex":view["namespace"],"WAL":view["parsed"]["wal"],"records":view["parsed"]["records"],"commits":view["parsed"]["commits"],"anchors":view["anchors"],"rows":view["rows"],"manifest":view["manifest"],"references":view["references"],"response":pin(response_raws[label][0]),"physical_before":view["physical_before"]}
            data,records,dirs=tree(ROOT/"runtime-ABBA-v1"/("private-state-"+label))
            require(data==view["raw_data"]and {"files":records,"directories":dirs}==view["physical_before"],"state mutated during readback")
        for path,before in captured.items():require(read(path)[1]==before,"input mutated during readback")
        require(legacy_tree(oldstate)==phase["original_state_before"],"old state mutated during readback")
        report["captured_inputs"]=captured;report["all_captured_inputs_and_states_unchanged"]=True
        summary={}
        for kind in("empty","existing"):
            by={}
            for label in("A","B"):
                rr=[r for r in actual_calls if r["kind"]==kind and r["variant"]==label];require(len(rr)==2,"sample accounting")
                by[label]={"wall_seconds":[r["call"]["work_seconds"]for r in rr],"user_seconds":[r["child_user_seconds"]for r in rr],"system_seconds":[r["child_system_seconds"]for r in rr]}
                by[label]["mean_wall_seconds"]=sum(by[label]["wall_seconds"])/2
            summary[kind]={"variants":by,"relative_mean_wall_change":by["B"]["mean_wall_seconds"]/by["A"]["mean_wall_seconds"]-1}
        report["fixed_component_samples"]=summary;report["fresh_initialization_samples"]=[r for r in actual_calls if r["kind"]=="fresh"]
        report["original_observer_report_unchanged"]=read(original_path)[0]==raw
        report["same_state_responses_byte_identical"]=True;report["cross_state_difference_scope"]="Only manifest/resource reference id, URI and the manifest content digest derived from its fully WAL-bound references differ. All other response/manifest fields and all 27 non-manifest artifact bytes are equal; both cost ledgers remain separately recorded."
        report["status"]="FIXED_COMPONENT_ABBA_READBACK_PASS"
    except BaseException as exc:
        report["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
    report["elapsed_seconds"]=time.monotonic()-began
    payload=json.dumps(report,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n"
    with (out/"REPORT.json").open("xb")as f:f.write(payload);f.flush();os.fsync(f.fileno())
    print(json.dumps({"status":report["status"],"path":str(out/"REPORT.json"),**pin(payload),"elapsed_seconds":report["elapsed_seconds"],"error":report.get("error"),"negative_controls":len(report.get("negative_controls",[])),"samples":report.get("fixed_component_samples")},sort_keys=True),flush=True)
    return 0 if report["status"]=="FIXED_COMPONENT_ABBA_READBACK_PASS"else 1
if __name__=="__main__":raise SystemExit(main())
