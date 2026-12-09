"""Independently re-read the full owned-chain 362-method archive; no product execution."""
from pathlib import Path,PurePosixPath
from hashlib import sha1,sha256
import argparse,io,json,os,re,stat,struct,tarfile,time,traceback
BASE=Path('/home/qq/hia-audit-96e358051fdd-verifier-chain362-complete-evidence-v1')
OUT=Path('/home/qq/hia-audit-96e358051fdd-root-chain362-complete-review-v1')
PINS={'originals.tar.xz':(4795256,'4decc9f4b6c798104a3edd028f423b1eb5e884af681e44e92bd9e3607b78be37'),
'MANIFEST.json':(1319351,'738e6d610e1ae95291df4752beed62d43cee36d7761589f769b0fa0d7400309d'),
'DATA-REVIEW.json':(85029,'15e3a71c769d237df44b9124abc5f13f4ca7cbb5cb82db1ee44deed6bbf805c9'),
'RESULT.json':(848,'77314f2748f7b395c1830c176e32403a9e8eebbb926a028ca8c65c3fe2bf7e0c')}
START=time.monotonic();DEADLINE=START+180;HELD={};BODIES={};created=False
report={'schema':'hepta.audit.chain362.root-complete-archive-review.v1','passed':False,'data_only':True,'product_execution':False,'source_writes':False,'budget_seconds':180,'errors':[]}
def need(ok,message):
    if not ok:raise ValueError(message)
def tick():need(time.monotonic()<DEADLINE,'data180 deadline')
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def physical(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path,expected):
    tick();path=Path(path);need(path.is_absolute() and path.resolve(strict=True)==path,'input path')
    before=path.lstat();need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid(),'input file kind/owner')
    need(before.st_size==expected[0] and before.st_size<=16<<20,'input extent')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(physical(os.fstat(fd))==physical(before),'opened identity')
        chunks=[]
        while True:
            tick();chunk=os.read(fd,1048576)
            if not chunk:break
            chunks.append(chunk)
        raw=b''.join(chunks)
        need(physical(os.fstat(fd))==physical(before),'descriptor changed')
    finally:os.close(fd)
    need(physical(path.lstat())==physical(before),'path changed')
    need((len(raw),sha256(raw).hexdigest())==tuple(expected),'complete pin '+str(path))
    value=(raw,physical(before));need(str(path) not in HELD or HELD[str(path)]==value,'re-read differs')
    HELD[str(path)]=value
    return raw
def pairs(values):
    obj={}
    for k,v in values:need(k not in obj,'duplicate JSON key');obj[k]=v
    return obj
def bad_number(value):raise ValueError('nonfinite JSON '+value)
def doc(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad_number)
def obj(name):return doc(BODIES[name])
def encode(value):return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
def put(name,body):
    p=OUT/name
    with p.open('xb') as f:f.write(body);f.flush();os.fsync(f.fileno())
    p.chmod(0o600);need(p.read_bytes()==body,'output readback')
def match(name,row):
    need(pin(BODIES[name])=={k:row[k] for k in ('bytes','sha256')},'member/reference '+name)
def strict(owner):
    need(owner['complete'] and owner['observed_echild'] and owner['cleanup_budget_seconds']==3,'owner complete')
    need(owner['elapsed_seconds']<=3 and not owner['external_operator_unit_cleanup_required'],'owner budget')
    for k in ('errors','interrupted_signals','live_children_killed','remaining_direct_children'):need(owner[k]==[],'owner '+k)
def tree(rows):
    root={}
    for name,row in rows.items():
        p=PurePosixPath(name);need(not p.is_absolute() and p.as_posix()==name and all(x not in ('.','..','.git') for x in p.parts),'Git path')
        d=root
        for part in p.parts[:-1]:
            if part not in d:d[part]={}
            need(type(d[part]) is dict,'Git prefix');d=d[part]
        need(p.parts[-1] not in d and row['git_mode'] in ('100644','100755'),'Git leaf')
        d[p.parts[-1]]=(row['git_mode'],row['git_blob'])
    def walk(d):
        pieces=[]
        for n,x in sorted(d.items(),key=lambda kv:(kv[0]+('/' if isinstance(kv[1],dict) else '')).encode()):
            mode,oid=('40000',walk(x)) if isinstance(x,dict) else x
            pieces.append(mode.encode()+b' '+n.encode()+b'\0'+bytes.fromhex(oid))
        b=b''.join(pieces);return sha1(b'tree '+str(len(b)).encode()+b'\0'+b).hexdigest()
    return walk(root)
def carrier(raw):
    value=doc(raw)
    if type(value) is dict and 'content' in value:
        texts=[x['text'] for x in value['content'] if x.get('type')=='text']
        need(len(texts)==1,'carrier one original text');return doc(texts[0])
    return value
def elf(raw,kind):
    need(len(raw)>=64 and raw[:7]==b'\x7fELF\x02\x01\x01','ELF header')
    values=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    et,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=values
    need(et==kind and machine==62 and version==1 and ehsize==64 and shsize==64 and 0<shnum<256,'ELF domain')
    need(shoff+shnum*64<=len(raw),'section bounds')
    sections=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*64) for i in range(shnum)]
    for sec in sections:
        need(not (sec[2]&1 and sec[2]&4),'writable executable section')
        if sec[1]!=8:need(sec[4]+sec[5]<=len(raw),'section file extent')
    if phnum:
        need(phsize==56 and phnum<64 and phoff+phnum*56<=len(raw),'program header bounds')
        for i in range(phnum):
            typ,pflags,offset,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',raw,phoff+i*56)
            need(offset+fs<=len(raw) and fs<=ms,'segment extent')
            need((pflags&3)!=3,'writable executable segment')
    selected=[s for s in sections if s[1]==(11 if kind==3 else 2)]
    need(len(selected)==1,'symbol table domain')
    syms=selected[0];need(syms[9]==24 and syms[5]%24==0 and syms[6]<len(sections),'symbol extent')
    strings=sections[syms[6]];need(strings[1]==3,'symbol string table')
    text=raw[strings[4]:strings[4]+strings[5]];defined=[];undefined=[]
    for offset in range(syms[4],syms[4]+syms[5],24):
        name,info,other,index,value,size=struct.unpack_from('<IBBHQQ',raw,offset)
        need(name<len(text),'symbol name offset')
        end=text.find(b'\0',name);need(end>=name and end-name<256,'symbol name extent')
        label=text[name:end].decode('ascii')
        if label and info>>4 in (1,2):
            (undefined if index==0 else defined).append(label)
    need(sorted(defined)==['main'] and sorted(undefined)==['calloc','free'],'ELF actual symbol set')
    return {'format':'ELF64-LE','machine':62,'type':et,'defined':sorted(defined),'undefined':sorted(undefined),'sections':shnum,'program_headers':phnum,'no_writable_executable_segment_or_section':True}

def review():
    ap=argparse.ArgumentParser();ap.add_argument("--self-sha256",required=True);a=ap.parse_args()
    me=Path(__file__).resolve(strict=True);read(me,(me.stat().st_size,a.self_sha256))
    outer={name:read(BASE/name,value) for name,value in PINS.items()}
    manifest=doc(outer["MANIFEST.json"]);collection=doc(outer["RESULT.json"])
    need(manifest["schema"]=="hepta.audit.exact-original-evidence-archive.v1","manifest schema")
    original=manifest["files"]
    need(len(original)==manifest["original_members"]==2305,"complete original domain")
    need(collection["passed"] and collection["product_executed"] is False
         and collection["archive_members"]==2307 and collection["original_members"]==2305
         and collection["elapsed_seconds"]<180,"original data collection")
    need(pin(outer["DATA-REVIEW.json"])==manifest["data_review"]==collection["data_review"],"review binding")
    need(pin(outer["originals.tar.xz"])=={k:collection["archive"][k] for k in ("bytes","sha256")},"archive binding")
    expected=set(original)|{"MANIFEST.json","DATA-REVIEW.json"}
    seen=set();total=0;inventory={}
    with tarfile.open(fileobj=io.BytesIO(outer["originals.tar.xz"]),mode="r:xz") as archive:
        for member in archive:
            tick();name=member.name;p=PurePosixPath(name)
            need(name in expected and name not in seen and p.as_posix()==name
                 and not p.is_absolute() and ".." not in p.parts,"exact tar path")
            need(member.isfile() and not member.sparse and member.uid==member.gid==0
                 and member.mtime==0,"ordinary deterministic member")
            row=original[name] if name in original else {"bytes":PINS[name][0],"sha256":PINS[name][1],"mode":0o444}
            need(member.size==row["bytes"] and 0<=member.size<=16<<20
                 and member.mode==row["mode"],"member extent/mode")
            raw=archive.extractfile(member).read(member.size+1)
            need(pin(raw)=={k:row[k] for k in ("bytes","sha256")},"full member body "+name)
            seen.add(name);total+=len(raw);need(total<=98360278,"archive total bound")
            BODIES[name]=raw;inventory[name]=pin(raw)
    need(seen==expected and len(seen)==2307 and total==collection["uncompressed_bytes"]==98360278,"complete archive read")
    need(BODIES["MANIFEST.json"]==outer["MANIFEST.json"] and BODIES["DATA-REVIEW.json"]==outer["DATA-REVIEW.json"],"inner/outer originals")
    metadata=obj("collector/METADATA.json")
    need(pin(BODIES["collector/collector.py"])=={"bytes":24295,"sha256":"6554d41cff0ddc001b31c3d8e0c24592a125d9dbbaae267504ac543ab08a68f8"},"frozen collector")
    need(pin(BODIES["collector/METADATA.json"])=={"bytes":156886,"sha256":"972e2c2157643c4afc9efeb6f7611a0fa6fa6ab6b7480b45d58a2bdf37321e45"},"frozen collector metadata")
    need(len(metadata["protocol"])==11,"exact eleven product protocol files")
    for name,row in metadata["protocol"].items():
        match("protocol/"+name,row)
        need(original["protocol/"+name]["mode"]==0o600,"protocol private mode")
    baseline=obj("protocol/chain-workspace-native-baseline-v1.json")
    result=obj("native/RESULT.json");match("native/RESULT.json",metadata["native_result"])
    need(result["passed"] and not result["errors"] and result["actual_methods"]==362
         and result["elapsed_seconds"]<900 and result["aggregate_budget_seconds"]==900
         and result["original_compile_seconds"]==20 and result["nominal_call_seconds"]==30
         and result["full_source_environment_products_unchanged"],"actual native component")
    for key in ("whole_language_selfhost_qualified","new_source_matching_cold","production_activated",
                "github_actions_executed","old_319_are_tests_of_chain_owners","old_259_are_tests_of_returned_owners","legacy_209_are_tests_of_resource_owners"):
        need(result[key] is False,"bounded qualification "+key)
    labels=["00-environment","01-native-build","02-prior-native-cases","03-native-json-cases",
            "04-native-nested-cases","05-native-resource-cases","06-native-returned-cases","07-native-chain-cases"]
    need([row["label"] for row in result["steps"]]==labels,"exact native phases")
    ids=[];method_groups=[]
    for index,step in enumerate(result["steps"]):
        need(step["passed"] and step["returncode"]==0 and not step["errors"],"native phase passed")
        strict(step["process_owner"]);need(obj("native/"+step["label"]+".RESULT.json")==step,"complete original phase")
        for stream in ("stdout","stderr"):match("native/"+step["label"]+"."+stream,step[stream])
        if index>=2:
            log=BODIES["native/"+step["label"]+".stderr"].decode()
            found=re.findall(r"^(test\S+) \(([^)]+)\) \.\.\. ok$",log,re.M)
            expected_count=(77,82,50,50,60,43)[index-2]
            need(len(found)==len(set(found))==expected_count and re.search(r"\nRan "+str(expected_count)+r" tests in [0-9.]+s\n\nOK\n?\Z",log),"full original methods")
            group=[owner+"::"+method for method,owner in found];ids+=group
            method_groups.append({"label":step["label"],"methods":group,"count":expected_count})
    strict(result["terminal_process_owner"]);need(len(ids)==len(set(ids))==362,"unique method total")
    maps={}
    for stem,key in (("INPUTS","source"),("ENVIRONMENT","environment"),("PRODUCTS","products"),("BUILT","built_products")):
        before="native/"+stem+"-before.json";after="native/"+stem+"-after.json"
        match(before,result[key+"_before"]);match(after,result[key+"_after"])
        need(BODIES[before]==BODIES[after],"full byte-equal maps "+stem)
        maps[stem]=obj(before)
    base=obj("native/BASE-before.json");match("native/BASE-before.json",result["pristine_published_development_base"])
    current=maps["INPUTS"];rows=current["files"];old=base["files"]
    need(len(rows)==9386 and len(old)==9372 and sum(x["bytes"] for x in rows.values())==607641566,"source map extent")
    need(current["head"]==base["head"]==metadata["base_head"]=="a5669cc24b26e524a57a8487032cb6b14850d03f","base commit")
    need(current["tree"]==base["tree"]==metadata["base_tree"]=="7f09534e3ceb4c540da839b7f44119b3173c9b40","base tree")
    need(current["parent"]==base["parent"]==metadata["base_parent"],"base parent")
    need(set(rows)==set(old)|set(baseline["new_files"]) and not set(old)&set(baseline["new_files"])
         and len(baseline["new_files"])==14,"exact new fourteen")
    need(all(rows[name]==row for name,row in old.items()),"all9372 previous file rows unchanged")
    for name,row in baseline["new_files"].items():
        need(all(rows[name][k]==row[k] for k in ("bytes","sha256","git_blob"))
             and rows[name]["git_mode"]=="100644" and rows[name]["mode"]==0o644,"new complete file "+name)
    need(current["staged"]==base["staged"]=={n:{k:r[k] for k in ("git_mode","git_blob")} for n,r in old.items()},"actual index logical graph")
    need(tree(old)==metadata["base_tree"] and tree(rows)==metadata["overlay_tree"]=="542f38c0e18eb2deddb3bb774bad2fd3f5d92e89","independent complete Git trees")
    commit=BODIES["protocol/DEVELOPMENT-BASE-COMMIT.reconstructed.raw"]
    need(pin(commit)==current["raw_commit"]==baseline["raw_commit"],"raw commit binding")
    need(sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==current["head"],"raw commit Git identity")
    headers=commit.split(b"\n\n",1)[0].splitlines()
    need([h for h in headers if h.startswith(b"tree ")]==[b"tree "+metadata["base_tree"].encode()]
         and [h for h in headers if h.startswith(b"parent ")]==[b"parent "+metadata["base_parent"].encode()],"commit exact parent tree")
    source_review=obj("reviews/SOURCE-v2-INPUTS.json")
    selected={n[7:]:body for n,body in BODIES.items() if n.startswith("source/")}
    selected_rows={r["path"]:r for r in source_review["reference_sources"]+source_review["new_files"]}
    need(source_review["all_source_count"]==132 and len(source_review["reference_sources"])==118
         and len(source_review["new_files"])==14 and len(selected)==132
         and set(selected)==set(selected_rows),"complete predeclared source body domain")
    for name,raw in selected.items():
        need(pin(raw)=={k:selected_rows[name][k] for k in ("bytes","sha256")}=={k:rows[name][k] for k in ("bytes","sha256")},"source body "+name)
        need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==rows[name]["git_blob"],"source Git blob")
        need(original["source/"+name]["mode"]==rows[name]["mode"]
             and original["source/"+name]["physical"]==rows[name]["physical"],"original source physical identity")
    for name,count,domain in (("PUBLISHED-PARENT-48-SOURCE.tar.xz",48,old),("chain-workspace-new-source-v2.tar.xz",14,baseline["new_files"])):
        paths=set()
        with tarfile.open(fileobj=io.BytesIO(BODIES["protocol/"+name]),mode="r:xz") as archive:
            for member in archive:
                need(member.isfile() and not member.sparse and member.name.startswith("development-source/"),"retained source prefix")
                relative=member.name[len("development-source/"):]
                need(relative in domain and relative not in paths and PurePosixPath(relative).as_posix()==relative,"retained source relative domain")
                raw=archive.extractfile(member).read()
                need(raw==selected[relative] and pin(raw)=={k:domain[relative][k] for k in ("bytes","sha256")}
                     and member.mode==rows[relative]["mode"],"full retained source bytes")
                paths.add(relative)
        need(len(paths)==count and (count!=14 or paths==set(baseline["new_files"])),"all retained archive members")
    need(len(maps["BUILT"])==149 and {n[13:] for n in BODIES if n.startswith("native/build/")}==set(maps["BUILT"]),"all built files")
    for name,row in maps["BUILT"].items():match("native/build/"+name,row)
    build=obj("native/build/BUILD-RESULT.json")
    need(build["passed"] and len(build["native_compile_receipts"])==17
         and (build["legacy_native_compile_count"],build["resource_native_compile_count"],build["returned_native_compile_count"],build["chain_native_compile_count"])==(6,3,4,4),"actual seventeen compile roles")
    compile_rows=[]
    for role,receipt in build["native_compile_receipts"].items():
        need(receipt["status"]=="returned" and receipt["abi_status"]==0 and receipt["source_unchanged"]
             and receipt["forbidden_compiler_modules_loaded"]==[],"native compile actual receipt")
        need(receipt["image_sha256"]==baseline["products"]["compiler"]["sha256"]
             and receipt["wall_elapsed_ns"]<20000000000,"unchanged compiler and twenty seconds")
        need(receipt["limits"]=={"address_bytes":268435456,"core_dumpable":False,"cpu_seconds":10,
             "output_capacity":1048576,"stack_bytes":8388608,"workspace_bytes":1048576},"unchanged native limits")
        header=receipt["workspace_header"]
        need(header["64"]<=128 and header["80"]<=1536 and header["112"]<=8192,"unchanged Core caps")
        relative=Path(receipt["produced_image"]).relative_to(Path(baseline["output"])/"build").as_posix()
        need(relative.endswith(".image.bin"),"exact compile image path")
        prefix="native/build/"+relative[:-len(".image.bin")]
        source=BODIES[prefix+".input.bin"];output=BODIES[prefix+".output.bin"];image=BODIES["native/build/"+relative]
        need(pin(source)=={"bytes":receipt["input_bytes"],"sha256":receipt["input_sha256"]}
             and pin(output)=={"bytes":1048576,"sha256":receipt["output_sha256"]}
             and pin(image)=={"bytes":receipt["produced_bytes"],"sha256":receipt["produced_sha256"]}
             and output[:len(image)]==image and obj(prefix+".receipt.json")==receipt,"all complete compiler buffers")
        blob=sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest()
        matching=[n for n,r in rows.items() if r["bytes"]==len(source) and r["sha256"]==receipt["input_sha256"] and r["git_blob"]==blob]
        need(matching,"actual compiled source in full map")
        compile_rows.append({"role":role,"input":pin(source),"output":pin(output),"image":pin(image),"source_paths":matching,"wall_elapsed_ns":receipt["wall_elapsed_ns"]})
    group_reports={}
    for label,count,key,scope in (("PRIOR",77,"prior_test_report","prior-77"),("JSON",82,"json_test_report","json-82"),
         ("NESTED",50,"nested_test_report","nested-50"),("RESOURCE",50,"resource_test_report","resource-50"),("RETURNED",60,"returned_test_report","returned-60"),("CHAIN",43,"chain_test_report","chain-43")):
        name="native/"+label+"-NATIVE-TESTS.json";match(name,result[key]);value=obj(name);group_reports[label]=value
        need(value["passed"] and value["tests_run"]==count and not any(value[k] for k in ("failures","errors","skipped","expected_failures","unexpected_successes")),"zero skipped and all methods")
        for case in value.get("cases",value.get("native_case_observations",[])):
            for filename,row in case.get("captured_outputs",{}).items():match("cases/"+scope+"/"+case["name"]+"/"+filename,row)
    chain=group_reports["CHAIN"];cases=chain["cases"]
    need(len(cases)==34 and {c["name"] for c in cases}==set(baseline["expected_chain_case_names"]),"exact34 chain fixtures")
    need({str(s):sum(c["expected_stage"]==s for c in cases) for s in (None,"framing","types","nominal")}=={"None":7,"framing":4,"types":5,"nominal":18},"exact chain outcomes")
    need(sum("first_type_returncode" in c for c in cases)==30 and sum("function_returncode" in c for c in cases)==25,"pipeline stage counts")
    exact_diagnostics=[]
    for case in cases:
        prefix="cases/chain-43/"+case["name"]+"/"
        need(sha256(BODIES[prefix+"input.json"]).hexdigest()==case["input_sha256"],"full workspace input")
        if case["expected_stage"]=="nominal":
            wanted=baseline["chain_exact_nominal_diagnostics"][case["name"]]
            need(case["refusal"]==wanted["code"]+": "+wanted["message"],"exact nominal refusal")
            stdin=BODIES[prefix+"nominal-input.json"]
            for channel in ("admission","diagnostic"):
                capture=case["native_nominal_capture"][channel];raw=BODIES[prefix+"nominal-"+channel+".stdout"]
                need(capture["returncode"]==2 and capture["leader_reaped"] and capture["wall_seconds"]<=30
                     and capture["stdout_complete"] and capture["stderr_complete"] and capture["stderr_bytes"]==0,"real bounded nominal call")
                need(pin(stdin)=={"bytes":capture["stdin_bytes"],"sha256":capture["stdin_sha256"]}
                     and capture["stdin_written_bytes"]==len(stdin)
                     and pin(raw)=={"bytes":capture["stdout_bytes"],"sha256":capture["stdout_sha256"]},"full native nominal streams")
            need(not BODIES[prefix+"nominal-admission.stdout"],"refusal output empty")
            need(obj(prefix+"nominal-diagnostic.stdout")=={"diagnostics":[{"code":"E_DRIVER","message":case["refusal"],"phase":"driver"}],"ok":False,"status":"error"},"independent exact native diagnostic JSON")
            exact_diagnostics.append({"case":case["name"],"diagnostic":case["refusal"],"stdin":pin(stdin),"diagnostic_stdout":pin(BODIES[prefix+"nominal-diagnostic.stdout"])})
        elif case["expected_stage"] is None:
            receipt=obj(prefix+"link-receipt.json")
            need(receipt["nominal_profile"]==4 and receipt["parameter_field_origins_checked_by_native_nominal_owner"]
                 and [s["stage"] for s in receipt["stages"]]==["framing","types","functions","materializer","nominal","exports","primitive"]
                 and receipt["host_type_or_function_resolver"] is False,"native chain admission order")
            need(pin(BODIES[prefix+"linked-core.json"])=={"bytes":receipt["linked_core_bytes"],"sha256":receipt["linked_core_sha256"]},"actual linked Core")
    for label,job in metadata["jobs"].items():
        status=carrier(BODIES["authority/"+label+"-status.raw.json"])
        need(status["job_id"]==job["id"] and status["state"]=="succeeded" and status["exit_code"]==0
             and status["output_complete"] and status["output_durable"] and status["terminal_publication_confirmed"]
             and not status["timed_out"],"actual durable authority "+label)
    launch=carrier(BODIES["authority/native-launch.raw.json"])
    need(launch["job"]["id"]=="1a25ae5d4ef-e37d-23080" and launch["job"]["request_digest"]=="9c7d3690bf14c8d1cb9139b4e59f306a0e4cc1be1f6d289e4a3199a02ba51ddc"
         and launch["job"]["idempotency_key"]==metadata["jobs"]["native"]["key"],"original native launch")
    prep=obj("preparation/PREPARATION.json")
    need(prep["passed"] and not prep["errors"] and not prep["product_protocols_executed"]
         and prep["elapsed_seconds"]<900 and prep["preparation_budget_seconds"]==900,"original data preparation")
    strict(prep["post_environment_process_owner"]);strict(prep["terminal_process_owner"])
    for before,after in (("BASE-INPUTS-before.json","BASE-INPUTS-after.json"),("INPUTS-before.json","INPUTS-after.json"),
          ("DEVELOPMENT-INPUTS-before.json","DEVELOPMENT-INPUTS-after.json"),("DEVELOPMENT-INPUTS-before.json","DEVELOPMENT-INPUTS-final.json"),
          ("ORIGINAL-VENV-before.json","ORIGINAL-VENV-after.json"),("PRIVATE-VENV-before.json","PRIVATE-VENV-after.json")):
        need(BODIES["preparation/"+before]==BODIES["preparation/"+after],"preparation full map pair")
    product_rows=[]
    need(set(maps["PRODUCTS"])==set(baseline["products"])=={"compiler","nominal"},"two predecessor products")
    for name,row in maps["PRODUCTS"].items():
        raw=BODIES["prior-products/"+name]
        need(pin(raw)=={k:row[k] for k in ("bytes","sha256")},"complete predecessor product")
        need(all(row[k]==baseline["products"][name][k] for k in ("path","bytes","sha256")),"fixed predecessor selection")
        product_rows.append({"role":name,"original_path":row["path"],"identity":pin(raw)})
    need("authority/native-process-read-SSH255.raw.json" in BODIES,"transport observation failure preserved")
    need(obj("publication/PUBLICATION-MATERIALS.json")["logical_tree"]==tree(rows),"publication tree bound")
    source_packet=io.BytesIO()
    with tarfile.open(fileobj=source_packet,mode="w:xz",preset=6) as archive:
        for name,raw in sorted(selected.items()):
            info=tarfile.TarInfo(name);info.size=len(raw);info.mode=rows[name]["mode"];info.mtime=0
            archive.addfile(info,io.BytesIO(raw))
    put("SOURCE-132.tar.xz",source_packet.getvalue())
    put("MEMBER-READBACK.json",encode(inventory))
    put("METHODS-362.json",encode(method_groups))
    report.update(all2307_members_read_and_matched=True,original_members=2305,
         original_member_bytes=sum(x["bytes"] for x in original.values()),total_uncompressed_bytes=total,
         archive=pin(outer["originals.tar.xz"]),manifest=pin(outer["MANIFEST.json"]),actual_native_job=metadata["jobs"]["native"],
         actual_native_elapsed_seconds=result["elapsed_seconds"],actual_unique_methods=362,groups=[77,82,50,50,60,43],skipped=0,
         exact132_source_bodies=True,complete_149_built_files=True,source_files=9386,source_bytes=607641566,
         independent_logical_tree=tree(rows),all_four_full_map_pairs_byte_equal=True,nine_native_strict_owners=True,
         seventeen_full_input_output_image_compile_receipts=compile_rows,exact_chain_nominal_raw_captures=exact_diagnostics,
         new_fixture_outcomes={"accepted":7,"framing":4,"types":5,"nominal":18},chain_controls=9,
         complete_reused_predecessor_products=product_rows,source_packet=pin(source_packet.getvalue()),
         transport_observation_failure_preserved=True,full_source608MB_bodies_read=False,full_venv_bodies_read=False,
         current_original_product_paths_reobserved=False,current_products_executed=False,
         historical319_are_tests_of_chain_owners=False,historical259_are_tests_of_returned_owners=False,fresh_cold_qualified=False,whole_language_qualified=False,
         performance_or_new_ABI_qualified=False,production_activated=False)

os.umask(0o077)
try:
    need(not OUT.exists() and OUT.parent.resolve(strict=True)==OUT.parent,'new private output')
    OUT.mkdir(mode=0o700);created=True
    review()
except BaseException as error:report['errors'].append(type(error).__name__+': '+str(error));report['traceback']=traceback.format_exc()
finally:
    try:
        for path,(raw,identity) in tuple(HELD.items()):
            need(read(Path(path),(len(raw),sha256(raw).hexdigest()))==raw and physical(Path(path).lstat())==identity,'terminal exact source input')
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report['terminal_echild']=True
        else:raise ValueError('unexpected child in data reader')
        tick();report['all_archive_and_protocol_input_bytes_physical_unchanged']=True
    except BaseException as error:report['errors'].append('terminal '+type(error).__name__+': '+str(error))
    report['elapsed_seconds']=time.monotonic()-START
    report['passed']=not report['errors'] and report.get('all2307_members_read_and_matched') is True and report.get('terminal_echild') is True and report['elapsed_seconds']<180
    if created:put('RESULT.json',encode(report))
    print(json.dumps({'passed':report['passed'],'output':str(OUT),'elapsed_seconds':report['elapsed_seconds'],'errors':report['errors']},sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
