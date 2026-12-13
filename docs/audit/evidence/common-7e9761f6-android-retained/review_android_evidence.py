"""Independent retained-evidence review. No Hepta imports or native/tool execution."""
import argparse, collections, hashlib, json, re, struct, zipfile
from pathlib import Path, PurePosixPath

COMMIT="7e9761f656f1ebb271f60927faa6514afbc70fcd"
TREE="79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca"
MAP_SHA="8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81"
MANIFEST_SHA="910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7"
ANDROID_SHA="656c4b3302e5d1d72719c949f020023a813cb2763d6db6946dd5c359b8841f1c"
BUNDLE_SHA="c50568b041d76923468e4662c8e5867ba2601b1406dce3134741b4f31aafd640"

def sha(data): return hashlib.sha256(data).hexdigest()
def check(value, label):
    if not value: raise ValueError(label)
def jread(z,n): return json.loads(z.read(n))
def archive(path,size,digest):
    data=path.read_bytes()
    check(len(data)==size and sha(data)==digest,"archive identity")
    z=zipfile.ZipFile(path); names=z.namelist()
    check(len(names)==len(set(names)),"duplicate archive names")
    check(all(not PurePosixPath(n).is_absolute() and ".." not in PurePosixPath(n).parts and not n.endswith("/") for n in names),"archive paths")
    check(z.testzip() is None,"archive CRC")
    return z

class ELF:
    """Independent ELF64 LE section/symbol reader, never an ELF loader."""
    def __init__(self,data,kind):
        self.data=data; h=struct.unpack_from("<16sHHIQQQIHHHHHH",data)
        check(h[0][:7]==b"\x7fELF\x02\x01\x01" and h[1:4]==(kind,183,1),"ELF64 LE EM_AARCH64 type")
        check(h[8]==64 and h[11]==64 and h[6]+64*h[12]<=len(data),"ELF section bounds")
        self.sections=[struct.unpack_from("<IIQQQQIIQQ",data,h[6]+64*i) for i in range(h[12])]
        self.symbols=collections.defaultdict(list)
        for s in self.sections:
            if s[1]!=2: continue
            check(s[9]==24 and s[5]%24==0,"symbol geometry")
            strings=self.section(s[6])
            for off in range(s[4],s[4]+s[5],24):
                e=struct.unpack_from("<IBBHQQ",data,off)
                check(e[0]<len(strings),"string offset")
                end=strings.find(b"\0",e[0]);check(end>=e[0],"terminated symbol")
                name=strings[e[0]:end].decode("ascii")
                if name:self.symbols[name].append(e)
        self.programs=[]
        if h[10]:
            check(h[9]==56 and h[5]+56*h[10]<=len(data),"program bounds")
            self.programs=[struct.unpack_from("<IIQQQQQQ",data,h[5]+56*i) for i in range(h[10])]
    def section(self,i):
        check(0<=i<len(self.sections),"section index")
        s=self.sections[i];check(s[4]+s[5]<=len(self.data),"section bounds")
        return self.data[s[4]:s[4]+s[5]]
    def function(self,name):
        check(len(self.symbols[name])==1,"unique function")
        _,info,_,idx,value,size=self.symbols[name][0]
        check(info==18 and size>0 and 0<idx<len(self.sections),"global defined function")
        s=self.sections[idx]; start=value-s[3]
        check(s[2]&4 and not s[2]&1 and 0<=start and start+size<=s[5],"executable function range")
        return self.section(idx)[start:start+size],value,size

def oracle(core,arguments):
    check(core["schema"]=="hepta.hia.program.v8" and len(core["functions"])==1,"finite Core")
    f=core["functions"][0];check(f["effects"]==[] and len(f["blocks"])==1,"pure single block")
    check(len(f["params"])==len(arguments),"arity");v={}
    for p,a in zip(f["params"],arguments):
        check(p["type"] in {"u8","u32","u64"} and type(a) is int and 0<=a<1<<int(p["type"][1:]),"typed input")
        v[p["name"]]=a
    block=f["blocks"][0];check(block["id"]==f["entry"],"entry")
    for op in block["ops"]:
        check(len(op["out"])==1,"single SSA result");out=op["out"][0]
        check(out["type"] in {"u8","u32","u64"} and out["name"] not in v,"unsigned fresh SSA")
        if op["op"]=="const":value=op["attrs"]["value"]
        else:
            args=[v[a] for a in op["args"]];check(len(args)==2,"binary operator")
            a,b=args
            if op["op"]=="int.add.wrap":value=a+b
            elif op["op"]=="int.sub.wrap":value=a-b
            elif op["op"]=="int.mul.wrap":value=a*b
            else:raise ValueError("unsupported evidence opcode")
        v[out["name"]]=value&((1<<int(out["type"][1:]))-1)
    check(block["term"]["op"]=="ret" and len(block["term"]["values"])==1,"return")
    return v[block["term"]["values"][0]]

def review(args):
    z=archive(args.android_archive,548399,ANDROID_SHA)
    b=archive(args.producer_bundle,529209,BUNDLE_SHA)
    inventory=json.loads(args.archive_inventory.read_bytes())["inventory"]
    check(set(z.namelist())==set(inventory) and len(inventory)==65 and len(b.namelist())==210,"original inventory")
    for n,p in inventory.items():
        raw=z.read(n);check(len(raw)==p["bytes"] and sha(raw)==p["sha256"],"original member "+n)
    s=jread(z,"android-retained-v1/summary.json");public=jread(z,"PUBLIC_ANDROID_SUMMARY.json")
    check(s["status"]==public["status"]=="PASS" and public["summary_sha256"]==sha(z.read("android-retained-v1/summary.json")),"original summary")
    check(sha(b.read("subjects-manifest.json"))==MANIFEST_SHA,"subject manifest")
    m=jread(b,"subjects-manifest.json"); refs={}
    def pins(x):
        if isinstance(x,dict):
            if {"path","bytes","sha256"}<=x.keys():
                n=x["path"];raw=b.read(n)
                check(len(raw)==x["bytes"] and sha(raw)==x["sha256"],"producer pin "+n)
                check(refs.setdefault(n,x)==x,"consistent repeated pin")
            for v in x.values():pins(v)
        elif isinstance(x,list):
            for v in x:pins(v)
    pins(m)
    check(set(refs)|{"subjects-manifest.json"}==set(b.namelist()),"complete producer inventory")
    source=m["producer_source"]
    check(source["commit"]==COMMIT and source["tree"]==TREE and source["files"]==3250,"producer source")
    rawmap=z.read("consumer-source-manifest.json");cm=json.loads(rawmap)
    pm=jread(b,source["manifest"]["path"])
    check(len(cm)==3250 and sha(rawmap)==MAP_SHA and {n:v["sha256"] for n,v in pm.items()}==cm,"all source projections")
    check(s["source_before"]==s["source_after"] and s["source_before"]["files"]==cm and s["source_before"]["git_tree"]==TREE,"complete source before/after")
    check(s["source_manifest_sha256"]==MAP_SHA and s["retained_subjects_before"]==s["retained_subjects_after"],"custody snapshots")
    check(s["retained_subjects_before"]["manifest_sha256"]==MANIFEST_SHA,"retained manifest identity")
    check(s["artifacts_before"]==s["artifacts_after"],"all artifact before/after")
    for n,p in s["artifacts_before"].items():check(sha(z.read("android-retained-v1/"+n))==p,"artifact "+n)
    check(s["observer_source_before"]==s["observer_source_after"],"observer source snapshots")
    for n,p in s["observer_source_before"].items():check(cm[n]==p,"observer author identity")
    for src,n in [("android_arm64_scalar_observer.c","observer.c"),("android_arm64_scalar_observer.S","observer.S"),("android_arm64_scalar_link.ld","link.ld")]:
        check(sha(z.read("android-retained-v1/"+n))==cm["tools/"+src],"retained observer source")
    subjects=[x for x in m["subjects"] if x["target"]=="aarch64-linux-android"]
    check(len(subjects)==11 and len(m["subjects"])==22,"subject counts")
    anchor=next(x for x in m["producer_anchors"] if x["target"]=="aarch64-linux-android")
    owner=jread(b,anchor["owner"]["path"]);ps=jread(b,anchor["summary"]["path"])
    check(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and not owner["timed_out"] and owner["exit_observed_before_deadline"],"producer terminal")
    check(owner["cleanup"]["complete"] and owner["cleanup"]["observed_echild"] and owner["cleanup"]["remaining_direct_children"]==[],"producer cleanup")
    check(owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3,"original producer budget")
    check(ps["status"]=="PASS" and ps["objects"]==11 and ps["worker_processes"]==135 and ps["source_commit"]==COMMIT and ps["source_tree"]==TREE,"producer source terminal")
    check(ps["original_owner_receipt_sha256"]==owner["receipt_sha256"] and ps["owned_result_sha256"]==sha(b.read(anchor["owner"]["path"])),"producer terminal binding")
    fixture=z.read("android-retained-v1/fixture.inc").decode("ascii")
    targets=re.findall(r"&([A-Za-z0-9_]+), text_(\d+),(\d+),call_(\d+)",fixture)
    fc=re.findall(r"\{(\d+),\{((?:UINT64_C\(\d+\),?)+)\},UINT64_C\((\d+)\)\}",fixture)
    check(len(targets)==11 and len(fc)==868,"compiled fixture table counts")
    executable=z.read("android-retained-v1/observer.elf");linked=ELF(executable,2)
    check(all(not(p[1]&1 and p[1]&2) for p in linked.programs if p[0]==1),"declared no WX load segment")
    check(all(p[0] not in {2,3} for p in linked.programs),"static executable")
    stack=[p for p in linked.programs if p[0]==0x6474E551]
    check(len(stack)==1 and not stack[0][1]&1,"declared nonexecutable stack")
    programs=[];expected_texts=[];cases=[]
    for i,sub in enumerate(subjects):
        name=sub["name"];check(targets[i][0]==name and targets[i][1]==targets[i][3]==str(i),"fixture function selection")
        raw=b.read(sub["object"]["path"]);check(raw==z.read("android-retained-v1/"+name+".o"),"supplied object identity")
        obj=ELF(raw,1);check(all(h[5]==0 for h in obj.sections if h[1] in {4,9}),"zero relocations")
        text,_,size=obj.function(name);live,address,live_size=linked.function(name)
        check(text==live and size==live_size==int(targets[i][2]),"object to executable function bytes")
        load=[p for p in linked.programs if p[0]==1 and p[3]<=address and address+size<=p[3]+p[5]]
        check(len(load)==1 and load[0][1]&5==5 and not load[0][1]&2,"declared RX function segment")
        array=re.search(r"text_"+str(i)+r"\[\] = \{([0-9,]+)\};",fixture)
        check(array is not None and bytes(map(int,array.group(1).split(",")))==text,"observer expected text")
        expected_texts.append(text);core=jread(b,sub["canonical_core"]["path"])
        check(core==jread(b,sub["raw_core"]["path"]) and core["functions"][0]["name"]==name,"canonical input and symbol")
        rows=jread(b,sub["cases"]["path"])
        for row in rows:
            expected=oracle(core,row["arguments"])
            check(type(row["expected"]) is int and expected==row["expected"],"independent Core semantics")
            cases.append((i,row["arguments"]+[0]*(6-len(row["arguments"])),expected))
        build=s["builds"][i]
        check(build["object_sha256"]==sha(raw) and build["core_sha256"]==sub["canonical_core"]["sha256"] and build["installation"]==anchor["installation"],"build input/output/installation binding")
        producer=build["native_build"]["producer"]
        check(producer["codegen_backend"]=="hia-native-arm64" and producer["native_owner_count"]==6,"six HIA owners")
        for role in m["owner_manifests"]:check(producer[role]==m["owner_binding"][role],"exact owner identity "+role)
        check(producer["compiler_sha256"]==m["owner_binding"]["compiler_sha256"] and not producer["external_assembler_used"] and not producer["external_linker_used"] and not producer["fallback_used"],"HIA object route")
        programs.append(dict(name=name,cases=len(rows),parameters=len(core["functions"][0]["params"]),return_type=core["functions"][0]["returns"][0],object_sha256=sha(raw),core_sha256=sub["canonical_core"]["sha256"],text_bytes=size,text_sha256=sha(text),linked_symbol_address=address))
    check(len(cases)==868,"case total")
    for original,expected in zip(fc,cases):
        index,values,result=original
        actual=(int(index),[int(x) for x in re.findall(r"UINT64_C\((\d+)\)",values)],int(result))
        check(actual==expected,"compiled fixture versus retained cases")
    native=z.read("android-retained-v1/native.stdout");lines=native.decode("ascii").splitlines()
    check(len(lines)==890,"full raw observation line count")
    for phase,rows in [("before",lines[:11]),("after",lines[-11:])]:
        for i,line in enumerate(rows):check(line=="text "+str(i)+" "+phase+" "+expected_texts[i].hex(),"live full function "+phase)
    for i,(line,case) in enumerate(zip(lines[11:-11],cases)):
        words=line.split(" ");check(words[:2]==["case",str(i)] and len(words)==19,"case shape")
        check(all(re.fullmatch("[0-9a-f]{16}",w) for w in words[2:]),"full u64 spelling")
        values=[int(w,16) for w in words[2:]];returned,obs=values[0],values[1:]
        check(returned==obs[0]==case[2],"full X0 without narrowing")
        check(obs[1]==obs[2] and obs[1]%16==0,"SP preservation/alignment")
        check(obs[3:14]==[0x13579bdf24680000|r for r in range(19,30)],"x19..x29 preservation")
        check(obs[14]==obs[15],"x18 preservation")
    check(s["whole_timeout_seconds"]==240 and s["cleanup_reserved_within_whole_seconds"]==45 and s["command_cleanup_timeout_seconds"]==3 and s["wall_seconds"]<240,"whole and cleanup budgets")
    check(s["native_requests"]==s["native_invocations"]==1,"one finite native request")
    check(s["device_before"]==s["device_after"] and s["device_identity_stable"],"recorded identity binding")
    check(s["device_artifact_before"]==s["device_artifact_after"]==sha(executable),"device executable before/after")
    check(s["device_shell_v2_confirmed"] and s["device_execution_terminal_observed"],"original remote terminal")
    commands={x["label"]:x for x in s["commands"]};check(len(commands)==len(s["commands"])==20,"command set")
    omissions=[];budgets={"compile-c":35,"compile-assembly":35,"link":45,"device-push":15,"native":20}
    for label,c in commands.items():
        check(c["status"]=="COMPLETED" and c["returncode"]==0,"command terminal "+label)
        check(c["declared_timeout_seconds"]==c["effective_timeout_seconds"]==budgets.get(label,5),"individual budget")
        for stream in ["stdout","stderr"]:
            raw=z.read("android-retained-v1/"+label+"."+stream)
            check(len(raw)==c[stream+"_retained_bytes"] and sha(raw)==c[stream+"_retained_sha256"],"retained output")
            if not c["identity_output_omitted"]:check(len(raw)==c[stream+"_total_bytes"] and sha(raw)==c[stream+"_original_prefix_sha256"],"complete nonidentity output")
        if c["identity_output_omitted"]:omissions.append(label)
    device_dir=s["device_directory"]
    check(commands["native"]["argv"][-3:]==["shell","-T",device_dir+"/observer.elf"],"real executable route")
    check(s["device_cleanup_confirmed"] and s["cleanup_status"]=="CONFIRMED" and s["device_directory_created"] and not s["device_directory_creation_unknown"],"owned directory cleanup")
    check(commands["device-remove-own-file"]["cleanup_phase"] and commands["device-remove-own-directory"]["cleanup_phase"],"reserved cleanup phase")
    check(commands["device-remove-own-file"]["argv"][-3:]==["rm","-f",device_dir+"/observer.elf"] and commands["device-remove-own-directory"]["argv"][-2:]==["rmdir",device_dir],"only owned paths removed")
    for label in ["device-before-sha256","device-after-sha256"]:
        check(z.read("android-retained-v1/"+label+".stdout").decode().split()==[sha(executable),device_dir+"/observer.elf"],"original device digest output")
    false_claims=["loaded_mapping_permissions_observed","detached_descendant_containment","refinement_proof","benchmark","self_hosted","mcp_producer","native_owner_images_mapped_on_target","bionic_jni_or_app_delivery_qualified","whole_release_qualified","target_object_reemitted"]
    for key in false_claims:check(s[key] is False,"nonclaim "+key)
    check(s["observation"]["whole_abi_formally_proved"] is False and s["observation"]["fp_simd_registers_observed"] is False,"integer-only finite ABI scope")
    sensitive=[]
    def privacy(v,path):
        if isinstance(v,dict):
            for k,x in v.items():
                if k.lower() in {"env","environ","environment","serial","boot_id","password","access_token","private_key","secret"}:sensitive.append(path+"/"+k)
                privacy(x,path+"/"+k)
        elif isinstance(v,list):
            for i,x in enumerate(v):privacy(x,path+"/"+str(i))
    for a,label in [(z,"android"),(b,"producer")]:
        for n in a.namelist():
            if n.endswith(".json"):privacy(jread(a,n),label+"/"+n)
    check(not sensitive,"private environment or raw identity fields")
    result={
      "schema":"hepta.audit.android-retained-independent-review.v1","status":"PASS",
      "review_mode":"read-only evidence inspection; no repository imports, compiler, solver, ADB or native execution",
      "original_execution_job":"1a26f304c17-10ced-13532",
      "original_archive_session":"dpty-1bf43300615dc4978ad07773c3a728e744146c788b0751078bed37a05bd41340",
      "source":{"commit":COMMIT,"tree":TREE,"files":3250,"bare_map_sha256":MAP_SHA,
        "consumer_snapshot_sha256":s["source_before"]["sha256"],
        "producer_source_map_file_sha256":source["manifest"]["sha256"],
        "producer_snapshot_sha256":source["source_snapshot_sha256"],
        "all_3250_content_hash_projections_equal":True,
        "hash_format_note":"The bare map is original sorted indent-2 + LF path-to-SHA JSON. Producer map additionally records Git blobs, modes and sizes. Consumer/producer snapshot digests retain their original schemas. Different serializations are not asserted identical."},
      "archives":{"android":{"file":"android-original-evidence.zip","bytes":548399,"sha256":ANDROID_SHA,"members":65},"producer":{"file":"subjects-bundle.zip","bytes":529209,"sha256":BUNDLE_SHA,"members":210}},
      "subjects_manifest_sha256":MANIFEST_SHA,
      "original_summary_sha256":sha(z.read("android-retained-v1/summary.json")),
      "original_native_stdout_sha256":sha(native),"original_observer_elf_sha256":sha(executable),
      "checks":{k:True for k in ["all_original_archive_member_pins","all_producer_manifest_references","complete_source_projection_before_after","retained_supplied_object_identity","ELF64_EM_AARCH64_zero_object_relocations","object_to_linked_function_bytes","linked_to_live_full_bytes_before_after","independent_finite_Core_oracle_and_compiled_fixture","all_full_X0","all_x18_x19_through_x29_SP","declared_ELF_segment_permissions","original_command_output_terminal_and_budget","owned_device_cleanup","original_producer_180_plus_3_terminal"]},
      "programs":programs,"counts":{"programs":11,"cases":868,"full_X0_comparisons":868,"live_function_byte_snapshots":22,"native_stdout_lines":890,"commands":20,"producer_referenced_files":len(refs)},
      "budget":{"whole_seconds":240,"cleanup_reserved_within_whole_seconds":45,"per_command_cleanup_seconds":3,"native_command_seconds":20,"original_reported_wall_seconds":s["wall_seconds"]},
      "privacy":{"identity_command_outputs_omitted_in_original":omissions,"raw_identity_reconstructed_here":False,"inherited_environment_requests_in_archives":False,"selected_sensitive_JSON_fields_present":False},
      "limitations":{**{k:False for k in false_claims},"fp_simd_registers_observed":False,"whole_abi_formally_proved":False,"whole_official_CI_qualified":False,"Runtime_joint_qualified_by_this_review":False,"new_native_execution_by_reviewer":False,"historical_continuous_custody_proved":False},
      "scope_note":"Finite supplied-object Android observation only. Actual mapping permissions, all-program safety, native Android compiler execution, JNI/app delivery, benchmark advantage, whole release, and later source trees are not established. The separate original source20 gate failed two catalog assertions; this evidence does not replace it."}
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"counts":result["counts"],"review_bytes":args.output.stat().st_size,"review_sha256":sha(args.output.read_bytes())},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ["android-archive","producer-bundle","archive-inventory","output"]:p.add_argument("--"+n,type=Path,required=True)
    review(p.parse_args())

