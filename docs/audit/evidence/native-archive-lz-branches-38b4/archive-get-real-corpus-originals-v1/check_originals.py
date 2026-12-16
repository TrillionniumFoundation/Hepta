"""Read every retained real archive comparison output; no product execution."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct

ROOT=Path("/workspace/scratch/38b49c2e4241")
OBS=ROOT/"archive-get-runtime-001/archive-pair-001"
SOURCE=OBS/"attempt001"
HERE=Path(__file__).resolve().parent


def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}


def stamp(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]


def read(path):
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and not path.is_symlink()
    raw=path.read_bytes()
    assert stamp(path.lstat())==stamp(before) and len(raw)==before.st_size
    return raw,{"path":str(path),"mode":stat.S_IMODE(before.st_mode),"physical":stamp(before),**pin(raw)}


def check_pin(raw,row):
    assert pin(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")}


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    path=HERE/name
    path.write_bytes(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main():
    manifest=[]
    paths=sorted(p for p in SOURCE.rglob("*") if p.is_file())
    assert len(paths)==143
    rawmap={}
    for path in paths:
        raw,row=read(path);row["path"]=str(path.relative_to(SOURCE));manifest.append(row)
        rawmap[row["path"]]=raw
    assert sum(r["bytes"] for r in manifest)==279182664
    outer=json.loads(rawmap["RESULT.json"]);component=json.loads(rawmap["component/RESULT.json"])
    owner=json.loads(rawmap["owner.json"]);request=json.loads(rawmap["owner.json.request.json"])
    assert pin(rawmap["RESULT.json"])["git_blob"]=="89b8d1762dfe88f3852f87d76992f75f11dcda72"
    assert pin(rawmap["component/RESULT.json"])["git_blob"]=="41ce027ccbbb027cdb83b75fef8fc322360bdf44"
    assert pin(rawmap["owner.json"])["git_blob"]=="346942ceaa8d8a401a2ddcb8b27d3e700724173f"
    assert outer["success"] is True and component["success"] is True
    assert outer["source"]=="27cf72205df9af0c740f13c1f54acc078ee2b0df"
    assert outer["source_tree"]=="21d6514982d9a055a45e321b7de81a98d41835b2"
    check_pin(rawmap["component/RESULT.json"],outer["component_result"])
    assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0
    assert owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True
    assert owner["qualification_seconds"]==request["qualification_seconds"]==180
    assert owner["cleanup_seconds"]==request["cleanup_seconds"]==3
    assert request["deadline_ns"]==request["started_ns"]+180_000_000_000
    assert owner["implementation_sha256"]==request["implementation_sha256"]=="36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
    assert owner["request_sha256"]==hashlib.sha256(rawmap["owner.json.request.json"]).hexdigest()
    assert outer["owner"]["receipt_sha256"]==hashlib.sha256(rawmap["owner.json"]).hexdigest()
    assert outer["owner"]["supervisor_returncode"]==0
    assert {k:v for k,v in outer["owner"].items() if k not in ("receipt_sha256","supervisor_returncode")}==owner
    cleanup=owner["cleanup"]
    assert cleanup["complete"] is True and cleanup["observed_echild"] is True
    assert cleanup["leader_reaped"] is True and cleanup["remaining_direct_children"]==[]
    assert cleanup["deadline_exceeded"] is False and cleanup["errors"]==[]
    assert cleanup["elapsed_ns"]==553162 and not owner["event_overflow"]
    maps=[rawmap[n] for n in ("INPUTS_BEFORE.json","INPUTS_AFTER.json","component/INPUTS_BEFORE.json","component/INPUTS_AFTER.json")]
    assert all(x==maps[0] for x in maps)
    inputs=json.loads(maps[0]);assert inputs["errors"]=={} and len(inputs["files"])==36
    for name,row in inputs["files"].items():
        raw,current=read(Path(name));check_pin(raw,row)
        assert current["physical"]==row["physical"] and current["mode"]==row["mode"]
        for parent,identity in row["parents"].items():
            s=Path(parent).lstat();assert [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]==identity
    config=json.loads((OBS/"INPUTS.json").read_bytes())
    relation=json.loads(Path(config["inputs"]["corpus_relation"]["path"]).read_bytes())
    corpus=json.loads(Path(config["inputs"]["corpus_manifest"]["path"]).read_bytes())
    refs={r["phase"]:r for r in relation["phases"]}
    fixed={r["original_member"]:Path(r["local_path"]).read_bytes() for r in corpus["files"]}
    assert len(component["calls"])==8 and len(component["pairs"])==3
    results=[]
    for call in component["calls"]:
        prefix="component/"+call["name"]+"/"
        assert json.loads(rawmap[prefix+"RESULT.json"])==call
        assert call["success"] is True and call["timed_out"] is False
        assert call["same_original_shared_deadline"]==request["deadline_ns"]
        assert call["timeout_maximum_seconds"]==183 and 0<call["timeout_seconds"]<=183
        negative="changed-journal" in call["name"]
        name=call["name"].rsplit("-",1)[0] if not negative else "base"
        reference=refs[name]
        plan=rawmap[prefix+"plan.bin"];receipt=rawmap[prefix+"reconstructed-component-input.hiaqok"]
        archive=rawmap[prefix+"evidence.hiaqar"];stdout=rawmap[prefix+"stdout.bin"];stderr=rawmap[prefix+"stderr.bin"]
        check_pin(plan,call["plan"]);check_pin(receipt,call["component_report"])
        assert call["component_report_is_original_driver_stdout"] is False
        assert struct.unpack_from("<Q",plan,8)[0]==call["plan_nodes"]==reference["nodes"]
        for n in ("request.bin","stdout.bin","stderr.bin","evidence.hiaqar"):
            check_pin(rawmap[prefix+n],call[n])
            assert stat.S_IMODE((SOURCE/prefix/n).stat().st_mode)==call[n]["mode"]
        req=rawmap[prefix+"request.bin"]
        assert len(req)==128 and req[:8]==b"HIAQARQ1"
        fields=struct.unpack_from("<10Q",req)
        assert fields[1]==owner["qualification_pid"] and fields[2]==request["deadline_ns"]
        assert fields[7]==len(plan) and fields[8]==reference["nodes"]
        fds=[fields[i] for i in (3,4,5,6,9)]
        assert len(set(fds))==5 and all(3<=fd<=2147483647 for fd in fds)
        assert req[80:112]==hashlib.sha256(plan).digest() and req[112:]==bytes(16)
        assert call["returncode"]==call["expected_exit"]==(74 if negative else 0) and not stderr
        phase_prefix=prefix+"phase/"
        members={p[len(phase_prefix):]:v for p,v in rawmap.items() if p.startswith(phase_prefix)}
        assert set(members)==set(reference["golden_members"])==set(call["phase_inputs"])
        for member,value in members.items():
            check_pin(value,call["phase_inputs"][member])
            original=fixed["chain/cold/qualification/"+name+"/"+member]
            if negative and member=="evidence.hiaqj":
                changed=bytearray(original);changed[-1]^=1;assert value==bytes(changed)
            else:assert value==original
        if negative:
            assert stdout==archive==b""
        else:
            golden=fixed["chain/cold/qualification/"+name+".hiaqar"]
            assert archive==golden and pin(archive)==reference["golden_archive"]
            assert len(stdout)==128 and stdout[:8]==b"HIAQAS01"
            count,size,nodes=struct.unpack_from("<3Q",stdout,8)
            assert (count,size,nodes)==(len(members),len(archive),reference["nodes"])
            assert stdout[32:64]==hashlib.sha256(plan).digest()
            assert stdout[64:96]==receipt[32:] and stdout[96:]==hashlib.sha256(archive).digest()
            assert archive[:64]==b"HIAQAR01"+struct.pack("<3Q",count,nodes,len(plan))+hashlib.sha256(plan).digest()
            at=64;parsed={}
            for _ in range(count):
                assert len(archive)-at>=176
                n,size=struct.unpack_from("<2Q",archive,at)
                assert 1<=n<=127 and size<=len(archive)-at-176
                name_raw=archive[at+48:at+176];assert name_raw[n:]==bytes(128-n)
                member=name_raw[:n].decode("ascii");assert member in members and member not in parsed
                payload=archive[at+176:at+176+size]
                assert payload==members[member] and hashlib.sha256(payload).digest()==archive[at+16:at+48]
                parsed[member]=pin(payload);at+=176+size
            assert at==len(archive) and parsed==call["members"]==reference["golden_members"]
            assert stat.S_IMODE((SOURCE/phase_prefix).stat().st_mode)==0o500
            assert all(stat.S_IMODE((SOURCE/phase_prefix/m).stat().st_mode)==0o400 for m in members)
            assert stat.S_IMODE((SOURCE/prefix/"evidence.hiaqar").stat().st_mode)==0o400
        results.append({"name":call["name"],"returncode":call["returncode"],
                        "native_elapsed_ns":call["native_elapsed_ns"],
                        "archive":pin(archive),"stdout":pin(stdout),"stderr":pin(stderr),
                        "phase_member_count":len(members),"all_original_bytes_checked":True})
    for pair in component["pairs"]:
        assert pair==json.loads(rawmap["component/"+pair["phase"]+"-PAIR.json"])
        old,new=pair["lanes"]["original"],pair["lanes"]["candidate"]
        assert old["evidence.hiaqar"]==new["evidence.hiaqar"] and old["stdout.bin"]==new["stdout.bin"]
        assert old["members"]==new["members"]
        assert pair["single_pair_original_over_candidate"]==old["native_elapsed_ns"]/new["native_elapsed_ns"]
    assert outer["whole_cold_qualified"] is False and component["whole_cold_qualified"] is False
    assert outer["driver_executed"] is False and component["driver_reexecuted"] is False
    assert outer["archive_member_programs_executed"] is False and component["archive_members_executed"] is False
    assert outer["installed_entry_executed"] is False and component["installed_entry_executed"] is False
    assert component["benchmark_statistical_qualification"] is False
    assert [str(x.relative_to(SOURCE)) for x in sorted(p for p in SOURCE.rglob("*") if p.is_file())]==[r["path"] for r in manifest]
    for row in manifest:
        assert stamp((SOURCE/row["path"]).lstat())==row["physical"]
    mf={"schema":"hepta.actual-archive-component-original-manifest.v1","source":str(SOURCE),
        "files":manifest,"file_count":143,"bytes":279182664,"all_files_read_in_full":True}
    mfpin=save("MANIFEST.json",mf)
    report={"schema":"hepta.actual-archive-component-original-readback.v1",
        "status":"COMPLETE_ORIGINAL_READBACK_PASS","actual_outer":pin(rawmap["RESULT.json"]),
        "actual_component":pin(rawmap["component/RESULT.json"]),"actual_owner":pin(rawmap["owner.json"]),
        "original_manifest":mfpin,"files":143,"bytes":279182664,"fixed_inputs":36,
        "four_input_maps_full_bytes_equal":True,"current_inputs_equal_original_physical_and_byte_maps":True,
        "qualification_seconds":180,"cleanup_seconds":3,"cleanup_elapsed_ns":553162,
        "owner_kernel_echild":True,"owner_no_remaining_direct_children":True,
        "positive_calls":6,"changed_journal_refusals":2,"calls":results,
        "outer_wall_ns":outer["wall_ns"],"component_wall_ns":component["wall_ns"],
        "product_executed_by_reader":False,"driver_execution_claimed":False,
        "reconstructed_metadata_is_native_driver_stdout":False,"whole_cold_qualified":False,
        "statistical_performance_claimed":False,"candidate_integration_requested":False,
        "preservation_note":"This is a complete actual filesystem readback. Raw-output public transport is recorded separately; this report alone does not claim all 279 MB are published."}
    rp=save("READBACK.json",report)
    print(json.dumps({"status":report["status"],"report":rp,"manifest":mfpin,"files":143,"bytes":279182664,
                      "all_eight_calls_checked":True,"fixed_inputs":36}))


if __name__=="__main__":
    main()
