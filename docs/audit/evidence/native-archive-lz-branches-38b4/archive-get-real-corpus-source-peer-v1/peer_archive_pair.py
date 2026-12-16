"""Static peer of the fixed real-corpus archive comparison. No native call."""
from pathlib import Path
import ast
import hashlib
import json
import stat
import struct

ROOT = Path("/workspace/scratch/38b49c2e4241")
HERE = Path(__file__).resolve().parent
BASE = ROOT / "archive-get-runtime-001/archive-pair-001"
PACKER = ROOT / "archive-get-runtime-001/packer-build-001/attempt001"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}


def read_fixed(path, expected):
    raw = path.read_bytes()
    assert pin(raw) == {k: expected[k] for k in ("bytes", "sha256", "git_blob")}, str(path)
    return raw


def main():
    observer = (BASE/"observe.py").read_bytes()
    config_raw = (BASE/"INPUTS.json").read_bytes()
    io = (BASE/"observation_io.py").read_bytes()
    assert pin(observer)["git_blob"] == "75781624483c5f9d7ce4ea790a7cd7eaa25ed618"
    assert pin(config_raw)["git_blob"] == "a8e461e1d9fbaaf271a60628c0cd765c90b82007"
    assert pin(io)["git_blob"] == "e05f32426fd720e2141bb1f918d1bfe2aa29ed3e"
    config = json.loads(config_raw)
    fixed = {role:read_fixed(Path(row["path"]),row) for role,row in config["inputs"].items()}
    assert len(fixed) == 10
    historical_owner = (HERE/"historical-process-owner.py").read_bytes()
    assert fixed["owner"] == historical_owner
    assert pin(historical_owner)["git_blob"] == "6f600ab75894859b9840c0311cc8891a67b6c53a"
    corpus = json.loads(fixed["corpus_manifest"])
    relation = json.loads(fixed["corpus_relation"])
    assert corpus["run_id"] == relation["run_id"] == config["actual_cold_run"] == 49697254040
    assert corpus["artifact_id"] == relation["artifact_id"] == config["actual_cold_artifact"] == 16952804621
    assert len(corpus["files"]) == relation["input_file_count"] == config["raw_corpus_files"] == 23
    assert relation["status"] == "COMPLETE_DATA_RELATION_PASS"
    assert relation["native_driver_stdout_retained"] is False
    assert relation["reconstructed_component_metadata_is_native_receipt"] is False
    assert relation["driver_qualification_claimed"] is False and relation["whole_cold_qualified"] is False
    assert config["driver_report_origin"] == "Reconstructed component input from actual plan/header/journal bytes; original 64-byte driver stdout was not retained. No driver or whole-cold qualification inherited."
    data = {}
    for row in corpus["files"]:
        assert row["original_member"] not in data
        data[row["original_member"]] = read_fixed(Path(row["local_path"]),row)
    dataset_rows = []
    for selected, reference in zip(config["phases"], relation["phases"]):
        name = selected["name"]
        assert name == reference["phase"]
        assert set(selected["order"]) == {"original","candidate"} and len(selected["order"]) == 2
        plan = data["chain/cold/source/examples/hia_bootstrap/cold_plans/"+name+".hiacases"]
        journal = data["chain/cold/qualification/"+name+"/evidence.hiaqj"]
        archive = data["chain/cold/qualification/"+name+".hiaqar"]
        assert plan[:8] == b"HIAQPL01" and archive[:8] == b"HIAQAR01"
        nodes = struct.unpack_from("<Q",plan,8)[0]
        assert nodes == struct.unpack_from("<Q",archive,16)[0] == reference["nodes"]
        assert pin(plan)==reference["plan"] and pin(journal)==reference["journal"]
        assert pin(archive)==reference["golden_archive"]
        reconstructed = b"HIAQOK01"+struct.pack("<3Q",nodes,len(plan),len(journal))+hashlib.sha256(journal).digest()
        assert reconstructed == fixed["reconstructed_report:"+name]
        assert pin(reconstructed)=={k:reference["reconstructed_component_metadata"][k] for k in ("bytes","sha256","git_blob")}
        dataset_rows.append({"phase":name,"nodes":nodes,"golden":pin(archive),"order":selected["order"],
                             "metadata":pin(reconstructed),"original_driver_stdout":False})
    assert [r["phase"] for r in dataset_rows]==["reference-signed","reference-scalar-casts","base"]
    packer = json.loads(fixed["normal_packer_result"])
    assert packer["status"]=="NORMAL_PACKER_BUILD_PASS"
    assert packer["original_archive_full_byte_equal"] is True
    assert packer["complete_input_bytes_and_physical_identity_unchanged"] is True
    assert packer["archive_payload_executed"] is False and packer["whole_cold_qualified"] is False
    assert len(packer["calls"])==6
    for row in packer["calls"]:
        assert row["returncode"]==0 and row["timed_out"] is False
        assert row["root_reaped"] is True and row["group_present_after_cleanup"] is False
        assert row["image_unchanged"] is True and not row["observation_error"]
        for stream in ("stdin","stdout","stderr"):
            read_fixed(PACKER/"calls"/row["label"]/(stream+".bin"),row[stream])
    for key,index in (("original",4),("candidate",5)):
        assert pin(fixed[key+"_archive"]) == packer[key+"_archive"] == packer["calls"][index]["stdout"]
        assert fixed[key+"_archive"] == (PACKER/"calls"/packer["calls"][index]["label"]/"stdout.bin").read_bytes()
        assert stat.S_IMODE(Path(config["inputs"][key+"_archive"]["path"]).stat().st_mode)==0o600
    text=observer.decode()
    assert (config["qualification_seconds"],config["cleanup_seconds"],config["positive_archive_calls"],
            config["changed_journal_refusal_calls"]) == (180,3,6,2)
    for exact in [
        'qualification_seconds=180, cleanup_seconds=3',
        'row["timeout_seconds"] = min(183, left)',
        'request["deadline_ns"]',
        'changed[-1] ^= 1',
        '"expected_exit": 74 if rejected else 0',
        'require(not stdout and not actual, "rejected journal published archive or success")',
        'actual == golden',
        'old["stdout.bin"] == new["stdout.bin"]',
        'old["members"] == new["members"]',
        'stat.S_IMODE(phase.stat().st_mode) == 0o500',
        'stat.S_IMODE(p.stat().st_mode) == 0o400',
        'before == after and not after["errors"]',
    ]: assert exact in text,exact
    tree=ast.parse(observer)
    archive_fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="archive_call")
    run_calls=[n for n in ast.walk(archive_fn) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name)
               and n.func.value.id=="subprocess" and n.func.attr=="run"]
    assert len(run_calls)==1
    arg0=ast.get_source_segment(text,run_calls[0].args[0])
    assert arg0=='["/proc/self/fd/" + str(image_fd)]'
    pack=[n for n in ast.walk(archive_fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
          and isinstance(n.func.value,ast.Name) and n.func.value.id=="struct" and n.func.attr=="pack"]
    assert len(pack)==1 and ast.literal_eval(pack[0].args[0])=="<10Q" and len(pack[0].args)==11
    assert [ast.get_source_segment(text,n) for n in pack[0].args[1:]] == [
        'int.from_bytes(b"HIAQARQ1", "little")','os.getpid()','deadline','directory','journal',
        'receipt_fd','plan_fd','len(plan)','nodes','archive_fd']
    assert 'request += hashlib.sha256(plan).digest() + bytes(16)' in text
    assert 'require(len(request) == 128' in text
    report={
        "schema":"hepta.archive-get-real-corpus-static-peer.v1","status":"STATIC_PEER_GO",
        "observer":pin(observer),"configuration":pin(config_raw),"io":pin(io),
        "historical_harness":pin(fixed["original_harness"]),"owner":pin(fixed["owner"]),
        "owner_full_bytes_equal_between_historical_aa912_and_current_27cf":True,
        "owner_historical_source":"aa91273099b1b7e4b358d7e4e19bb2b3263753d3",
        "owner_current_source":"27cf72205df9af0c740f13c1f54acc078ee2b0df",
        "fixed_input_count":10,"raw_actual_corpus_file_count":23,
        "normal_packer_actual_six_calls_and_all_18_streams_rechecked":True,
        "original_and_candidate_images_equal_their_actual_packer_outputs":True,
        "datasets":dataset_rows,
        "original_archive_request_128_bytes_field_order_preserved":True,
        "positive_calls":6,"changed_last_journal_byte_refusals":2,"expected_refusal":74,
        "body_seconds":180,"cleanup_seconds":3,"single_owner_shared_deadline":True,
        "per_archive_timeout_capped_by_original_remaining_deadline":True,
        "full_archive_and_receipt_member_inventory_and_500_400_modes_required":True,
        "only_private_corpus_copies_mutated":True,
        "complete_original_inputs_finally_rechecked":True,
        "member_programs_executed_by_observer":False,"installed_entry_fixture_requested":False,
        "native_calls_by_peer":0,"whole_cold_qualification_claimed":False,
        "native_driver_stdout_retained":False,"metadata_origin_explicit":True,
        "attempt_exists_at_peer":(BASE/"attempt001").exists(),
    }
    raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    (HERE/"ARCHIVE_PAIR_ROOT_PEER.json").write_bytes(raw)
    print(json.dumps({"status":report["status"],"report":pin(raw),"owner":pin(fixed["owner"]),
                      "attempt_exists_at_peer":report["attempt_exists_at_peer"]}))


if __name__=="__main__":
    main()
