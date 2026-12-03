"""Independent complete-byte reader of the exact completed six-case native artifact."""
from __future__ import annotations
import base64,gzip,hashlib,io,json,os,pathlib,signal,stat,struct,sys,time,types,zipfile
ROOT=pathlib.Path("/tmp/hia-cg-preflight-zero-v4-custody-a0c846c577cc")
HELPER={"bytes":32829,"sha256":"4a2937190e2fd2b9672c3b827ffd4f3fad0423ad1ac47565b53a6ec13aad3bbd"}
ART={"bytes":17487778,"sha256":"9fa908a26b6ffd020b9357a4914ce02187c6c7da7c8401e9a346632c2b5a7494"}
P="preflight-zero-table-native-v1/"
SOURCE="93dc38752bc4300664d57aee58086a7c6d92fda8"
TREE="7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
SOURCE_PARENT="299fd1af52044dbd68e9710a7235744d09a159fd"
REPORTS={"inputs":{"bytes":10782,"sha256":"653885870b171d0067cf379bc13ef759a74821bf1786dc531b9edd823e5f6fe8"},
 "construct":{"bytes":97094,"sha256":"9b7a50bca485e57c66cd9d39273f9416d7fd2f2126a217ad0a4bee5b25f516ff"},
 "compare":{"bytes":98011,"sha256":"7d07c9e67f6550440d83078ba03b95bb4bcc38c0895fde0fc26a5f7884685c80"}}
SELECTED=(43,44,45,48,55,152);ARMS=("warm-A1","warm-A2","A1","B1","B2","A2")
START=time.monotonic()
def raw_pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def main():
    helper=(ROOT/"retained_original_reader.py").read_bytes()
    if raw_pin(helper)!=HELPER:raise ValueError("complete unchanged original reader helper")
    old=types.ModuleType("retained_original_reader");old.__file__=str(ROOT/"retained_original_reader.py")
    exec(compile(helper,old.__file__,"exec"),old.__dict__)
    old.START=START;old.DEADLINE=START+300
    need=old.need;pin=old.pin;doc=old.exact_json
    result={"schema":"hepta.preflight-zero-table-six-case-independent-readback.v1","passed":False,
      "native_executed":False,"whole_cold_qualified":False,"Slot_bootstrap_qualified":False,
      "default_adopted":False,"full170_interface_qualified":False,"original_HOLD_runs_retained":[47178091689,47179245913],
      "observation_budget_seconds":300,"reused_reader_helper":HELPER}
    signal.signal(signal.SIGALRM,old.timeout);signal.signal(signal.SIGTERM,old.timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,old.DEADLINE-time.monotonic()))
    try:
        own=old.read(pathlib.Path(__file__).absolute(),65536)
        opened=old.owned_open(ROOT/"official.zip",ART["bytes"]);members={}
        try:
            need(old.hash_fd(opened[1][-1])==ART,"whole official before SHA")
            with os.fdopen(os.dup(opened[1][-1]),"rb") as stream,zipfile.ZipFile(stream) as archive:
                outer_rows,decoded=old.zip_members(archive,64<<20,lambda info,raw,row:members.__setitem__(info.filename,raw))
            old.validate(opened);need(old.hash_fd(opened[1][-1])==ART,"whole official after SHA");old.validate(opened)
        finally:old.close(opened)
        need(len(outer_rows)==83 and decoded==30838482,"exact observed official member set size")
        need({n.split("/",1)[0] for n in members}=={P[:-1],P[:-1]+"-owner-controls",P[:-1]+"-argv-controls"},"only original three output roots")
        need(not any(pathlib.PurePosixPath(n).name in ("failure.json","HOLD.json") or n.endswith("-HOLD.json") for n in members),"no failure or late markers")
        def raw_at(name):need(P+name in members,"original member "+name);return members[P+name]
        def doc_at(name):return doc(raw_at(name))
        reports={name:doc_at(name+"/report.json") for name in REPORTS}
        for name,want in REPORTS.items():need(pin(raw_at(name+"/report.json"))==want and reports[name]["passed"] is True,"exact full report")
        identity=reports["inputs"]["source_identity"]
        need(identity["commit"]==SOURCE and identity["tree"]==TREE and identity["sole_parent"]==SOURCE_PARENT
             and identity["files"]==8591 and identity["actual_index_equal"] is True,"actual source identity")
        def tree_hash(files):
            root={}
            for name,row in files.items():
                parts=name.split("/");need(name and all(p not in ("",".","..") for p in parts),"source canonical path")
                node=root
                for part in parts[:-1]:
                    if part not in node:node[part]={}
                    need(type(node[part]) is dict,"tree/file collision");node=node[part]
                need(parts[-1] not in node and row["mode"] in ("100644","100755"),"unique source leaf mode")
                node[parts[-1]]=(row["mode"],row["git_blob"])
            def finish(node):
                ordered=sorted(node,key=lambda name:(name+("/" if type(node[name]) is dict else "")).encode())
                body=bytearray()
                for name in ordered:
                    value=node[name]
                    if type(value) is dict:mode,oid="40000",finish(value)
                    else:mode,oid=value
                    need(len(oid)==40 and bytes.fromhex(oid).hex()==oid,"source object hex")
                    body.extend(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid))
                return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
            return finish(root)
        snapshots={};all_source=None
        for name in REPORTS:
            before=gzip.decompress(raw_at(name+"/source-before.json.gz"));after=gzip.decompress(raw_at(name+"/source-after.json.gz"))
            need(before==after,"whole source snapshot raw equality "+name)
            inventory=doc(before);files=inventory["files"]
            need(inventory["file_count"]==len(files)==8591 and inventory["total_bytes"]==562972600,"complete source inventory")
            need(sum(r["bytes"] for r in files.values())==562972600 and tree_hash(files)==TREE,"all source paths/modes/Git objects rebuild actual tree")
            for row in files.values():
                version=row["version"]
                need(len(version)==8 and stat.S_ISREG(version[2]) and stat.S_IMODE(version[2])==int(row["mode"][-3:],8)
                     and version[4]==1 and version[5]==row["bytes"] and len(row["sha256"])==64,"whole source recorded FD identity")
            need(reports[name]["source_identity"]==identity and reports[name]["source_before_after_equal"] is True,"source report binding")
            if all_source is None:all_source=before
            else:need(all_source==before,"source snapshots equal across all phases")
            snapshots[name]=pin(before)
        terminals={}
        for phase,limit,inside in (("restore",300,"inputs"),("construct",180,"construct"),("compare",180,"compare")):
            terminal=doc_at(phase+"-terminal.json")
            need(terminal["passed"] and terminal["mode"]==phase and terminal["budget_seconds"]==limit
                 and terminal["cleanup_seconds"]==3 and terminal["report"]==REPORTS[inside] and terminal["elapsed_seconds"]<=limit
                 and len(terminal["child_rows"])==1,"complete actual terminal")
            row=terminal["child_rows"][0]
            need(row==doc_at(phase+".outer.json"),"raw original outer row")
            need(row["stdout"]==pin(raw_at(phase+".stdout")) and row["stderr"]==pin(raw_at(phase+".stderr")),"outer complete streams")
            need(row["returncode"]==0 and not row["timed_out"] and row["error"] is None and row["cleanup_error"] is None
                 and row["group_absent"] and row["leader_reaped"] and 0<=row["cleanup_seconds"]<=3,"outer owned terminal")
            need(int(row["started_monotonic_ns"])<=int(row["ended_monotonic_ns"])<=int(row["deadline_monotonic_ns"]),"outer absolute end")
            terminals[phase]=terminal
        expected_manifest=json.loads((ROOT/"expected-observer-pins.json").read_bytes())
        for t in terminals.values():need(t["observer_source_pins"]==expected_manifest,"exact frozen observer pins")
        controls=doc(members[P[:-1]+"-owner-controls/report.json"]);argv=doc(members[P[:-1]+"-argv-controls/report.json"])
        need(controls["passed"] and len(controls["cases"])==8 and len({r["case"] for r in controls["cases"]})==8
             and controls["component"]==expected_manifest[".github/scripts/opcode_process_owner.py"],"all original eight controls")
        need(argv["passed"] and argv["actual_explicit_argv"] and argv["invalid_argv_prelaunch"]==3
             and argv["component"]==controls["component"],"original explicit argv control")
        restored=reports["inputs"];built=reports["construct"];compared=reports["compare"]
        need(restored["case_count"]==170 and restored["positive_cases"]==152 and restored["negative_cases"]==18
             and restored["selected_cases"]==list(SELECTED),"complete original input scope")
        case_zip=raw_at("inputs/original-cases.zip");need(pin(case_zip)==restored["case_archive"],"whole original case ZIP")
        case_members={}
        with zipfile.ZipFile(io.BytesIO(case_zip)) as z:
            case_rows,case_decoded=old.zip_members(z,16<<20,lambda info,raw,row:case_members.__setitem__(info.filename,raw))
        need(len(case_rows)==1191 and pin(case_members["case-index.json"])==restored["case_index"],"full original case index")
        cases=doc(case_members["case-index.json"])
        need(len(cases)==170 and [r["ordinal"] for r in cases]==list(range(170)),"every original case")
        expected={"case-index.json"}
        for case in cases:
            for name,want in case["members"].items():need(pin(case_members[name])==want,"complete original case member");expected.add(name)
        need(expected==set(case_members) and sum(r["exit_code"]==0 for r in cases)==152 and sum(r["exit_code"]!=0 for r in cases)==18,"exact original152+18")
        need(built["native_construction_calls"]==len(built["calls"])==35 and built["compiler_invocations"]==34
             and built["native_ABI_child_invocations"]==1 and built["whole_original_baseline_exact"] and built["wrapper_binding_verified"]
             and built["unchanged_original_sections"]==7 and built["native_ABI_passed"] and built["native_ABI_calls"]==144,"complete native construction scope")
        need(raw_at("construct/baseline.elf")==raw_at("inputs/target.elf"),"original baseline whole bytes")
        for name in ("baseline","candidate"):
            need(pin(raw_at("construct/"+name+".elf"))==built["products"][name]==compared["products"][name],"whole actual image")
        need(compared["construction_report"]==REPORTS["construct"] and compared["selected_case_ids"]==list(SELECTED)
             and compared["complete_original_cases_per_arm"]==6 and len(compared["calls"])==36
             and compared["all_complete_outputs_stderr_exit_equal"],"actual six-case component")
        all_native=0;negative=0;native_indexes={};by_arm={};construction=None
        for phase,report,count in (("construct",built,35),("compare",compared,36)):
            rawzip=raw_at(phase+"/native-exchanges.zip");need(pin(rawzip)==report["raw_exchange_archive"],"complete raw exchange ZIP")
            retained={}
            with zipfile.ZipFile(io.BytesIO(rawzip)) as z:
                index,total=old.zip_members(z,32<<20,lambda info,raw,row:retained.__setitem__(info.filename,raw))
            need([r["path"] for r in index]==[r["path"] for r in report["raw_exchange_members"]],"exact raw exchange inventory")
            for row,want in zip(index,report["raw_exchange_members"]):
                need({k:row[k] for k in ("path","bytes","sha256")}=={k:want[k] for k in ("path","bytes","sha256")}
                     and stat.S_IMODE(row["mode"])==want["mode"],"every full exchange raw/mode")
            native_indexes[phase]={"zip":pin(rawzip),"members":len(index),"decoded_bytes":total}
            need(len(report["calls"])==count,"exact actual owner count")
            for ordinal,row in enumerate(report["calls"]):
                need(row["ordinal"]==ordinal,"original call order");old.actual_owner(row)
                prefix="call-"+str(ordinal).rjust(4,"0")+"-"+row["label"]
                recorded=doc(retained[prefix+".owner.json"]);inverse=dict(row)
                for key in ("entire_original_output_stderr_and_exit_equal","arm","original_record","original_case_ordinal"):inverse.pop(key,None)
                need(recorded==inverse,"raw original owner before semantic annotation")
                stdin=retained[prefix+".stdin"];stdout=retained[prefix+".stdout"];stderr=retained[prefix+".stderr"]
                need(row["prepared_stdin"]==pin(stdin) and row["stdout"]==pin(stdout) and row["stderr"]==pin(stderr),"all complete native frame bytes")
                if phase=="compare":
                    arm=ARMS[ordinal//6];case=cases[SELECTED[ordinal%6]];image="candidate" if arm.startswith("B") else "baseline"
                    need(row["arm"]==arm and row["original_case_ordinal"]==case["ordinal"] and row["original_record"]==case["record"]
                         and row["image"]==built["products"][image] and row["explicit_argv_hex"]==row["original_argv_hex"]==case["argv_hex"],"actual same original case/argv/image")
                    p=case["prefix"]
                    need(stdin==case_members[p+".stdin"] and stdout==case_members[p+".stdout"] and stderr==case_members[p+".stderr"]
                         and row["return_code"]==case["exit_code"] and row["entire_original_output_stderr_and_exit_equal"],"full original result equality")
                    by_arm.setdefault(arm,[]).append(row);negative+=row["return_code"]!=0
                else:need(row["return_code"]==0 and not stderr,"all actual construction calls")
                all_native+=1
            if phase=="construct":construction=retained
        need(all_native==71 and negative==6,"all71 actual owners and six original refusals")
        def call_raw(label,suffix):
            row=next(r for r in built["calls"] if r["label"]==label)
            return construction["call-"+str(row["ordinal"]).rjust(4,"0")+"-"+label+suffix]
        def unpack_wire(wire):
            need(wire[:8]==b"HIASBA01" and len(wire)>=40,"original assembly frame")
            sizes=struct.unpack_from("<4Q",wire,8);at=40;parts=[]
            for amount in sizes:need(amount>0 and at+amount<=len(wire),"assembly extent");parts.append(wire[at:at+amount]);at+=amount
            need(at==len(wire),"whole assembly wire");return parts
        before_parts=unpack_wire(call_raw("baseline",".stdin"));after_parts=unpack_wire(call_raw("candidate",".stdin"))
        need(before_parts[0]==after_parts[0] and before_parts[3]==after_parts[3],"all seven untouched sections")
        for module,pos in (("core",1),("canonical",2)):
            for variant,parts in (("baseline",before_parts),("candidate",after_parts)):
                need(parts[pos]==construction[variant+"-"+module+".flat"],"actual section assembly payload")
                assembled=call_raw(variant+"-"+module+"-assembly",".stdout");function="f32" if module=="core" else "f12"
                label="preflight-"+module+"-"+variant
                expected=b"["+assembled+b","+json.dumps(function).encode()+b",1]"
                need(call_raw(label+"-project",".stdin")==expected,"ABI root projected from actual same construction source")
                flat=raw_at("construct/"+label+".flat")
                need(flat==call_raw(label+"-emit",".stdout"),"actual emitted ABI root complete bytes")
        abi_raw=raw_at("construct/native-ABI-full-report.json");need(pin(abi_raw)==built["native_ABI_report"],"complete ABI raw report pin")
        need(abi_raw==call_raw("native-ABI-full-overlap-controls",".stdout"),"same owned ABI child stdout")
        abi=doc(abi_raw)
        need(abi["passed"] and abi["actual_native_function_calls"]==144 and abi["fixture_cases"]==36 and abi["modules"]==2
             and len(abi["calls"])==72 and not abi["whole_cold_qualified"] and not abi["public_Core_loan_qualification"],"exact original ABI scope")
        seen=set()
        for key,want in abi["image_pins"].items():need(pin(raw_at("construct/preflight-"+key+".flat"))==want==built["native_ABI_image_pins"][key],"actual four ABI image bytes")
        for row in abi["calls"]:
            key=(row["module"],row["case"]);need(key not in seen and key[0] in ("core","canonical"),"unique ABI pair");seen.add(key)
            a=row["baseline"];b=row["candidate"];need(a["status"]==b["status"]==row["expected_status"],"actual native ABI status")
            ab=[base64.b64decode(v,validate=True) for v in a["all_backing_with_canaries_base64"]]
            bb=[base64.b64decode(v,validate=True) for v in b["all_backing_with_canaries_base64"]]
            initial=[base64.b64decode(v,validate=True) for v in row["initial_groups_base64"]]
            need(len(ab)==len(bb)==len(initial) and ab==bb and all(len(v)==len(i)+64 for v,i in zip(ab,initial)),"all actual backing bytes")
            need(all(v[:32]==bytes(range(32)) and v[-32:]==bytes(range(32)) for v in ab+bb)
                 and row["baseline_canaries_intact"] and row["candidate_canaries_intact"] and row["whole_backing_bytes_equal"],"actual complete canary bytes")
        need({k[1] for k in seen if k[0]=="core"}=={k[1] for k in seen if k[0]=="canonical"} and len(seen)==72,"all36 both-module ABI cases")
        for arm,reported in zip(ARMS,compared["arms"]):
            rows=by_arm[arm]
            need(reported["arm"]==arm and reported["calls"]==6 and int(reported["actual_child_wall_ns_sum"])==sum(int(r["actual_child_wall_ns"]) for r in rows),"actual arm wall sum")
            for k in ("user","system"):old.close_float(reported["actual_child_"+k+"_cpu_seconds"],sum(r["child_"+k+"_cpu_seconds"] for r in rows),"actual RUSAGE_CHILDREN arm sum")
        result.update(passed=True,run=47179983017,job=144516251128,artifact=15762238628,artifact_pin=ART,
          all83_official_members_full_CRC_SHA=True,official_decoded_bytes=decoded,all1191_original_case_members_full_CRC_SHA=True,
          all71_native_owner_frames_full_bytes=True,all144_actual_ABI_calls_full_status_backing_canaries=True,
          ABI_report=pin(abi_raw),native_indexes=native_indexes,source_snapshots=snapshots,
          all8591_source_paths_modes_blobIDs_rebuild_exact_D93_tree=True,
          source_scope="Original full physical before/after inventories; this reader does not rematerialize or re-execute native source.",
          phase_seconds={k:v["elapsed_seconds"] for k,v in terminals.items()},products=built["products"],arms=compared["arms"],
          source_self=pin(own),elapsed_seconds=time.monotonic()-START)
        old.save(ROOT/"semantic-report.json",old.encoded(result))
        need(old.read(pathlib.Path(__file__).absolute(),65536)==own,"reader unchanged")
        old.save(ROOT/"native-ABI-full-report.json",abi_raw)
        old.save(ROOT/"complete-observer-terminal.json",old.encoded(terminals))
        old.save(ROOT/"native-official-member-pins.json",old.encoded(outer_rows))
        old.check();print(old.encoded(result).decode(),end="",flush=True);old.check()
    except BaseException as e:
        signal.setitimer(signal.ITIMER_REAL,0);result.update(passed=False,error_type=type(e).__name__,error=str(e),elapsed_seconds=time.monotonic()-START)
        raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
        with (ROOT/"semantic-HOLD.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        print(json.dumps({"passed":False,"error":str(e)}),flush=True);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
