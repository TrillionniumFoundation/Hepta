"""Independent complete readback of the original direct AArch64 CI artifact."""
from pathlib import Path
import hashlib,json,struct,stat
ROOT=Path("/dev/shm/root-hia-aarch64-direct-recovery-20261204-b1359-v3")
ART=ROOT/"native-ci-47333204806"
BASE=ART/"hia-direct-aarch64-native"
SOURCE=ROOT/"source"

def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(relative):return (BASE/relative).read_bytes()
def record(path):
    raw=path.read_bytes()
    return {"bytes":len(raw),"sha256":digest(raw)}

expected=json.loads((ART/"EXPECTED-SOURCE-TREE.json").read_text())
before=json.loads(read("source-before.json"));after=json.loads(read("source-after.json"))
assert before==after and len(before)==3920
assert len({r["path"] for r in before})==len(before)
assert set(expected)=={r["path"] for r in before}
for row in before:
    path=SOURCE/row["path"];raw=path.read_bytes()
    assert digest(raw)==row["sha256"] and len(raw)==row["bytes"],row["path"]
    gitsha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert gitsha==expected[row["path"]]["sha"],row["path"]
    want=0o755 if expected[row["path"]]["mode"]=="100755" else 0o644
    assert stat.S_IMODE(row["physical"]["st_mode"])==want,row["path"]

report=json.loads(read("REPORT.json"))
assert report["schema"]=="hepta.hia.direct-aarch64-native-finite-qualification.v1"
assert report["passed"] is True and report["native_linux_execution"] is True and report["prepare_only"] is False
for key in ("physical_device_execution","installed_release_qualified","mcp_qualified",
            "loaded_machine_code_proved","whole_backend_refinement_proved"):
    assert report[key] is False,key
assert report["host_before"]==report["host_after"]
host=report["host_before"]
assert host["system"]=="Linux" and host["machine"].lower() in ("aarch64","arm64")
assert host["python_elf_machine"]==183 and host["byteorder"]=="little" and host["pointer_bytes"]==8
assert host["runner_environment"]["GITHUB_SHA"]=="7c8ab109a90ef91361fef325013355bfa8e96462"
assert host["runner_environment"]["GITHUB_RUN_ID"]=="47333204806"
assert len(report["commands"])==140 and len(report["results"])==report["scenario_denominator"]==34
assert report["budgets_seconds"]=={"object":30,"runtime_compile":35,"link":45,"execute":25}
commands={}
for index,command in enumerate(report["commands"]):
    assert command["number"]==index and command["complete"] is True and command["terminal_echild"] is True
    folder=BASE/"commands"/(str(index).zfill(4)+"-"+command["label"])
    assert json.loads((folder/"RESULT.json").read_text())==command
    intent=json.loads((folder/"INTENT.json").read_text())
    assert all(command[key]==value for key,value in intent.items())
    for stream in ("stdout","stderr"):
        raw=(folder/stream).read_bytes()
        assert len(raw)==command[stream+"_bytes"] and digest(raw)==command[stream+"_sha256"]
    assert command["label"] not in commands
    commands[command["label"]]=(command,folder)

def elf_shape(raw,exports):
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    assert h[0][:7]==b"\x7fELF\x02\x01\x01" and h[1:4]==(2,183,1)
    entry,phoff,shoff=h[4:7];phsize,phnum,shsize,shnum=h[9:13]
    assert phsize==56 and 0<phnum<=128 and shsize==64 and 0<shnum<=4096
    assert phoff+phsize*phnum<=len(raw) and shoff+shsize*shnum<=len(raw)
    segments=[struct.unpack_from("<IIQQQQQQ",raw,phoff+i*56) for i in range(phnum)]
    assert not any(p[0] in (2,3) for p in segments)
    assert all(p[5]<=p[6] and p[2]+p[5]<=len(raw) for p in segments)
    assert not any(p[0]==1 and p[1]&3==3 for p in segments)
    stacks=[p for p in segments if p[0]==0x6474e551]
    assert len(stacks)==1 and stacks[0][1]==6
    assert any(p[0]==1 and p[1]&1 and p[3]<=entry<p[3]+p[5] for p in segments)
    sections=[struct.unpack_from("<IIQQQQIIQQ",raw,shoff+i*64) for i in range(shnum)]
    assert all(s[1]==8 or s[4]+s[5]<=len(raw) for s in sections)
    assert not any(s[1] in (4,9) and s[5] for s in sections)
    symtabs=[s for s in sections if s[1]==2]
    assert len(symtabs)==1
    table=symtabs[0];assert table[9]==24 and table[5]%24==0 and table[6]<shnum
    strings=sections[table[6]];assert strings[1]==3
    names=raw[strings[4]:strings[4]+strings[5]];found={}
    for offset in range(table[4],table[4]+table[5],24):
        name_at,info,other,section,value,size=struct.unpack_from("<IBBHQQ",raw,offset)
        if info>>4==0 or name_at==0:continue
        assert name_at<len(names);end=names.find(b"\0",name_at);assert end>name_at
        name=names[name_at:end].decode("ascii")
        assert info>>4==1 and info&15==2 and 0<section<shnum and size>0 and name not in found
        assert value%4==0 and size%4==0
        s=sections[section]
        assert s[2]&6==6 and s[3]<=value and value+size<=s[3]+s[5]
        position=s[4]+value-s[3];function_bytes=raw[position:position+size];assert len(function_bytes)==size
        found[name]={"address":value,"bytes":size,"sha256":digest(function_bytes)}
    assert set(found)==set(exports)|{"malloc","calloc","free","abort","memcpy","memmove","memset","_start"}
    assert found["_start"]["address"]==entry
    return {"entry":entry,"functions":found,"load_segments":[list(p) for p in segments if p[0]==1],
            "no_dynamic_loader":True,"non_wx":True,"stack_nonexecutable":True,"no_final_relocations":True}

specs=json.loads(read("SCENARIOS.json"))
assert len(specs)==34 and len({x["name"] for x in specs})==34
results=[];positive=traps=negatives=0
for spec,result in zip(specs,report["results"]):
    name=spec["name"];assert name==result["name"] and result["native_observed"] is True
    folder=BASE/name
    assert json.loads((folder/"SCENARIO.json").read_text())==spec
    assert json.loads((folder/"RESULT.json").read_text())==result
    core=(folder/"core.json").read_bytes()
    assert json.loads(core)==spec["document"]
    metadata=json.loads((folder/"object.json").read_text());assert metadata==result["object"]
    assert metadata["supplied_core_sha256"]==digest(core)
    assert metadata["target"]=="aarch64-unknown-linux-gnu"
    assert metadata["llvm_imported"] is False and metadata["external_object_compiler_or_assembler"] is False
    obj=(folder/"core.o").read_bytes()
    assert len(obj)==metadata["object_bytes"] and digest(obj)==metadata["object_sha256"]
    assert struct.unpack_from("<HHI",obj,16)==(1,183,1)
    input_raw=(folder/"input-execution.json").read_bytes()
    assert input_raw.endswith(b"\n") and digest(input_raw[:-1])==metadata["input_execution_sha256"]
    input_report=json.loads(input_raw);assert input_report["native_helpers"]==[]
    assert all(key in expected and expected[key] for key in
               ["hepta/"+filename for filename in input_report["python_sources"]])
    for filename,sha in input_report["python_sources"].items():
        assert digest((SOURCE/"hepta"/filename).read_bytes())==sha
    assert digest((folder/"runtime.c").read_bytes())==result["runtime_source_sha256"]
    for key,filename in (("runtime_object","runtime.o"),("final_elf","program.elf")):
        pin=record(folder/filename);assert all(result[key][k]==v for k,v in pin.items())
    compiled,cf=commands["compile-"+name];linked,lf=commands["link-"+name]
    emitted,ef=commands["emit-"+name];execution,xf=commands["execute-"+name]
    assert all(x["returncode"]==0 for x in (compiled,linked,emitted))
    assert compiled["timeout_seconds"]==35 and linked["timeout_seconds"]==45
    assert emitted["timeout_seconds"]==30 and execution["timeout_seconds"]==25
    assert len(execution["argv"])==1 and execution["argv"][0].endswith("/"+name+"/program.elf")
    assert execution["returncode"]==spec["expected_returncode"]==result["returncode"]
    assert (xf/"stderr").read_bytes()==b""
    lines=(xf/"stdout").read_text().splitlines()
    values=[];counts=[]
    for line in lines:
        words=line.split()
        if words[:2]==["HIA_DIRECT_AARCH64","case"] and len(words)==4:
            values.append([int(words[2]),int(words[3])])
        elif words[:2]==["HIA_AARCH64","resources"] and len(words)==6:
            counts.append(list(map(int,words[2:])))
        else:raise AssertionError((name,line))
    assert values==result["observed_cases"] and counts==result["observed_counters"]
    if spec["expected_returncode"]==0:
        assert values==[[i,int(row["expected"])&((1<<64)-1)] for i,row in enumerate(spec["rows"])]
        assert counts==[spec["counters"]];positive+=len(values)
    elif spec["expected_returncode"]==134:
        assert values==counts==[];traps+=1
    elif name=="wrong-sum-rejected":
        assert values==[[0,113]] and counts==[] and execution["returncode"]==11;negatives+=1
    elif name=="unreleased-runtime-rejected":
        assert values==[[i,int(row["expected"])&((1<<64)-1)] for i,row in enumerate(spec["rows"])]
        assert counts==[[4,0,4,1]] and execution["returncode"]==38;negatives+=1
    else:raise AssertionError(name)
    shape=elf_shape((folder/"program.elf").read_bytes(),metadata["exports"])
    results.append({"name":name,"returncode":execution["returncode"],"observed_values":len(values),
                    "counters":counts,"object_sha256":digest(obj),
                    "final_elf":record(folder/"program.elf"),"elf":shape})
assert positive==report["expected_positive_call_denominator"]==354
assert traps==25 and negatives==2
observed={"schema":"hia.direct-aarch64-independent-artifact-inspection.v1","passed":True,
          "head":"7c8ab109a90ef91361fef325013355bfa8e96462",
          "run_id":47333204806,"job_id":145041871823,"artifact_id":15841470474,
          "original_report":record(BASE/"REPORT.json"),"source_files":len(before),
          "source_bytes":sum(x["bytes"] for x in before),
          "sources_match_candidate_git_blobs":True,"source_before_after_equal":True,
          "commands":140,"all_terminal_echild":True,"native_scenarios":34,
          "positive_abi_calls":354,"expected_trap_processes":25,"deliberate_observer_negatives":2,
          "direct_elf_execution_argv_checked":True,"all_object_and_elf_bytes_checked":True,
          "host":host,"elapsed_ns":report["elapsed_ns"],"results":results,
          "physical_device_qualified":False,"installed_release_qualified":False,
          "loaded_machine_code_proved":False,"whole_backend_refinement_proved":False}
raw=(json.dumps(observed,sort_keys=True,indent=2)+"\n").encode()
(ART/"INDEPENDENT-READBACK.json").write_bytes(raw)
print(json.dumps({k:v for k,v in observed.items() if k not in ("host","results")},indent=2))
print(json.dumps({"inspection_bytes":len(raw),"inspection_sha256":digest(raw)}))
