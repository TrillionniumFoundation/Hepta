#!/usr/bin/env python3
"""Inventory existing original bytes and missing success records; execute no product."""
import gzip
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

ROOT = Path("/workspace/scratch/38b49c2e4241/native-1913-38b4/supplier-canonical-inventory-v1")
INPUT_PINS = {
  "inputs/construct-MANIFEST.json": {
    "bytes": 714856,
    "sha256": "d8e153094a078885cc5cba28675c384b23a7629080eed1e9079d4b6b651f6bfa",
    "git_blob": "e83a201368ee4c78d86fca76c12d908462b645af"
  },
  "inputs/build-qualification.json": {
    "bytes": 18627,
    "sha256": "4160985e4eb2d43097f54ca718c6751742d178b48d83a69b9f8194d58fb92b1a",
    "git_blob": "ae73af9631ca1898b070f421abd5fad9642167e9"
  },
  "inputs/export-qualification.json": {
    "bytes": 2748,
    "sha256": "994763a51f69965f4234674574c87580a6ffa0d79954b5211e1a14245e91cb7f",
    "git_blob": "3d63c81ca1e2af5f1e67ed513928d56bda8a6035"
  },
  "inputs/failed-chain-qualification.json": {
    "bytes": 6645,
    "sha256": "a527b6e8fd5d83c0ba54f61211641a630e7414a17e80b61e6b259cd0ba37a485",
    "git_blob": "8a32e33d99011d5e27db91f5cc539603fee06923"
  },
  "inputs/construct-original-readback.json": {
    "bytes": 5791,
    "sha256": "39a9cffd25da5bde92555964ca9a6e47e057c1c959b5d2f2697ce7d4dd6f2144",
    "git_blob": "bb3cd13d2420491d9cf0f15ef92fdfb0ae4c8fa7"
  },
  "inputs/failed-cold-original-readback.json": {
    "bytes": 4163,
    "sha256": "f717bbf1211fe131d185fbf47f7d245eed3a96dff6a544c0237f90f0c442de8b",
    "git_blob": "038bfab0af5d08d7e6d217c9f53f68856d086789"
  },
  "inputs/bootstrap-manifest.json": {
    "bytes": 12872,
    "sha256": "fd414e810fe6c9e67d0ce152fc4e39e01154a866e3ac24ee43767e1e2ca7debf",
    "git_blob": "9ccc81d3bf2601c87da7235eeaf997f79796f84b"
  },
  "inputs/frontend-manifest.json": {
    "bytes": 8223,
    "sha256": "b8f0bbaba915d5fd052af5b0b23306e62ed9826a716065101f18484229db6502",
    "git_blob": "a3b08002c03f502f94b9231e547fe52a8e507c8b"
  },
  "inputs/hia_native_cold_chain.py": {
    "bytes": 40341,
    "sha256": "fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb",
    "git_blob": "2a173b1f21d6c168be659f4da62b59d543ada94e"
  }
}
SOURCE = {"commit":"9029e1172bee41697bb856a20b7b763e3b18bd82","tree":"b0e9e921387c6ee612286a8bc518955ce2d656e0","files":11244,"bytes":704615744}
NORMAL = {"commit":"aa91273099b1b7e4b358d7e4e19bb2b3263753d3","tree":"4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b","files":11239,"bytes":704286500}
RETAINED = {"commit":"81635e24f56c18120f7430bece161452324a6718","tree":"d882544cdfd624fa88a1f675dacbc87bc5276cea"}
GATE = ROOT.parent / "source-27-28-readback-v1/artifacts/49500671192.zip"
COLD_DATA = Path("/workspace/scratch/38b49c2e4241/hia-audit-38b4/native-cold-focus-3-38b4/FOCUS_DATA.tar.gz")
PUBLIC_PREFIX = "https://github.com/TrillionniumFoundation/Hepta/blob/"
CONSTRUCT_COMMIT = "2617070f5a52528e969efc893cb8011657e5d898"
COLD_COMMIT = "394f4d49706d90bcf2130eff4d716d2693f67585"
CONSTRUCT_DIR = "docs/audit/evidence/native-aa912-construct-export-actions-38b4/readback/"
COLD_DIR = "docs/audit/evidence/native-aa912-full-cold-post-actions-38b4/readback/"

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def check(raw, expected):
    actual = pin(raw)
    assert all(actual[key] == value for key,value in expected.items())
    return actual

def load(name):
    raw=(ROOT/name).read_bytes()
    check(raw, INPUT_PINS[name])
    return json.loads(raw)

def slim(row):
    return {key:row[key] for key in ("bytes","sha256","git_blob")}

def public(commit, path):
    return PUBLIC_PREFIX + commit + "/" + path

def member_record(row, archive, report, producer):
    return {"member_path":row["path"], **slim(row), "archive":archive,
            "zip_mode":row["zip_mode"], "producer":producer,
            "full_original_byte_readback":report,
            "original_member_bytes_reread_by_this_inventory":False}

def main():
    values={name:load(name) for name in INPUT_PINS if name.endswith(".json")}
    build=values["inputs/build-qualification.json"]
    export=values["inputs/export-qualification.json"]
    chain=values["inputs/failed-chain-qualification.json"]
    construct=values["inputs/construct-original-readback.json"]
    cold=values["inputs/failed-cold-original-readback.json"]
    cm=values["inputs/construct-MANIFEST.json"]
    bm=values["inputs/bootstrap-manifest.json"]
    fm=values["inputs/frontend-manifest.json"]
    check((ROOT/"inputs/hia_native_cold_chain.py").read_bytes(), INPUT_PINS["inputs/hia_native_cold_chain.py"])
    construct_members={row["path"]:row for row in cm["members"]}
    assert len(construct_members)==len(cm["members"])==2037
    assert build["passed"] is True and build["installed_count"]==len(build["installed"])==48
    assert build["source_head"]==export["source_head"]==NORMAL["commit"] and export["passed"] is True
    assert construct["status"]=="PASS" and construct["installed_products"]==48
    assert construct["all_zip_members_crc_size_sha_git_checked"] is True
    assert construct["all_installed_product_bytes_match_original_report"] is True
    assert construct["all_native_export_bytes_match_original_manifest"] is True
    assert cm["archive"]==construct["archive"]
    with tarfile.open(COLD_DATA,"r:gz") as archive:
        cold_manifest_raw=archive.extractfile("original/MANIFEST.json").read()
    check(cold_manifest_raw,cold["manifest"])
    cold_manifest=json.loads(cold_manifest_raw)
    cold_members={row["path"]:row for row in cold_manifest["members"]}
    assert len(cold_members)==len(cold_manifest["members"])==2074
    assert cold_manifest["archive"]==cold["archive"]
    assert cold["all_zip_members_crc_size_sha_git_checked"] is True
    assert chain["source_head"]==NORMAL["commit"] and chain["passed"] is False
    assert [row["label"] for row in chain["commands"]]==["full-cold"]
    assert chain["commands"][0]["returncode"]==1
    assert cold["native_owner"]["header_u64_decimal"][9]=="124"
    assert cold["original_180_seconds_unchanged"] is True and cold["original_cleanup_3_seconds_unchanged"] is True
    for name in ("final_cold_report_present","post_bootstrap_present","ordinary_release_present",
                 "whole_cold_qualified","whole_native_delivery_qualified","installed_rebuild_qualified"):
        assert cold[name] is False
    gate_raw=GATE.read_bytes()
    gate_pin=check(gate_raw,{"bytes":2062906,"sha256":"cd399b4a2002b7e93d4ddb7d48c29158b76771430d5456009571bbebbe4fee0e",
                           "git_blob":"3daacedf03c1d5135450f40867e6fd19541f93c2"})
    with zipfile.ZipFile(GATE) as archive:
        gate_result=json.loads(archive.read("RESULT.json"))
        before=gzip.decompress(archive.read("SOURCE_BEFORE.json.gz"))
        after=gzip.decompress(archive.read("SOURCE_AFTER.json.gz"))
        assert before==after
        check(after,gate_result["source_after"]["map"])
        physical=json.loads(after)
    assert gate_result["passed"] is True and gate_result["test"]["tests"]==28 and gate_result["test"]["skipped"]==0
    assert gate_result["source_head"]==SOURCE["commit"] and gate_result["source_tree"]==SOURCE["tree"]
    assert len(physical)==SOURCE["files"] and sum(row["bytes"] for row in physical.values())==SOURCE["bytes"]
    normal_data_raw=(ROOT.parent/"registry-data-v2/NORMAL_NATIVE_DATA.json").read_bytes()
    normal_data_pin=check(normal_data_raw,{"bytes":334798,"sha256":"0656fdbf5d2b95239fddd140218a54fddf66f16bc436ef0d876905b8fdd809eb",
                                          "git_blob":"513823f3f1eb7c4c5ad0e1a3d70f17f95c547203"})
    normal_data=json.loads(normal_data_raw)
    native=normal_data["native_files"]
    assert len(native)==1913 and sum(row["bytes"] for row in native.values())==350589660
    for name,row in native.items():
        assert all(physical[name][key]==row[key] for key in ("bytes","sha256"))
        exported=construct_members["export/run/source/"+name]
        assert all(exported[key]==physical[name][key] for key in ("bytes","sha256","git_blob"))
        assert all(cold_members["chain/cold/source/"+name][key]==physical[name][key]
                   for key in ("bytes","sha256","git_blob"))
    observed_construct={"source":NORMAL,"run_id":construct["run_id"],"job_id":construct["job_id"],
                        "artifact_id":construct["artifact_id"],"native_construction_result":"PASS",
                        "native_export_result":"PASS","whole_cold_qualified":False,
                        "report":INPUT_PINS["inputs/build-qualification.json"],
                        "report_url":public(CONSTRUCT_COMMIT,CONSTRUCT_DIR+"members/build/qualification.json")}
    observed_cold={"source":NORMAL,"run_id":cold["original_run_id"],"job_id":cold["original_job_id"],
                   "artifact_id":cold["artifact_id"],"complete_chain_result":"FAIL",
                   "completed_command_labels":["full-cold"],"successful_command_labels":[],
                   "first_command_returncode":1,"native_owner_returncode":124,
                   "native_owner_limit_seconds":180,"cleanup_limit_seconds":3,
                   "outer_observer_timeout":False,"qualification":INPUT_PINS["inputs/failed-chain-qualification.json"],
                   "qualification_url":public(COLD_COMMIT,COLD_DIR+"members/chain/qualification.json")}
    construct_readback={"pin":INPUT_PINS["inputs/construct-original-readback.json"],
                        "url":public(CONSTRUCT_COMMIT,CONSTRUCT_DIR+"RESULT.json")}
    cold_readback={"pin":INPUT_PINS["inputs/failed-cold-original-readback.json"],
                   "url":public(COLD_COMMIT,COLD_DIR+"RESULT.json")}
    compiler_member=cold_members["chain/cold/qualification/base/B3.flat"]
    assert compiler_member["sha256"]=="66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a"
    assert all(slim(cold_members["chain/cold/qualification/base/"+g+".flat"])==slim(compiler_member)
               for g in ("B1","B2","B3"))
    assert not any(name.startswith("chain/source-bootstrap/") for name in cold_members)
    assert not any(name.endswith("/hia-source-build") for name in construct_members)
    assert "chain/cold/final-cold.json" not in cold_members
    actual_builder_expected="chain/source-bootstrap/hia-source-build"
    supplier={
        "compiler":{
            "state":"ACTUAL_B3_BYTES_PRESENT_FROM_FAILED_FULL_COLD",
            "observed":member_record(compiler_member,cold["archive"],cold_readback,observed_cold),
            "original_locator":chain["cold_storage"]+"/cold/qualification/base/B3.flat",
            "B1_B2_B3_full_byte_identity_equal":True,
            "qualifying_successful_original":None,
            "current_1913_admission_ready":False,
            "missing":"Successful complete same-source full-cold result and required generation/phase/check custody; B3 existence alone is insufficient."},
        "source_builder":{
            "state":"NOT_PRODUCED_BY_CURRENT_POST_BOOTSTRAP",
            "observed":None,"bytes":None,"sha256":None,"git_blob":None,
            "expected_member_path_from_original_producer":actual_builder_expected,
            "path_is_observed":False,
            "producer_source":{"path":"tools/hia_native_cold_chain.py",**INPUT_PINS["inputs/hia_native_cold_chain.py"]},
            "producer_stage":"post-bootstrap",
            "absent_from_complete_construct_and_failed_cold_archives":True,
            "qualifying_successful_original":None,"current_1913_admission_ready":False,
            "missing":"Actual source-bootstrap/hia-source-build plus original successful post-bootstrap installation map and matching B3/final-cold receipts."},
        "post_release_report":{
            "state":"ORIGINAL_FAILED_CHAIN_REPORT_PRESENT",
            "observed":{"member_path":"chain/qualification.json",**INPUT_PINS["inputs/failed-chain-qualification.json"],
                        "producer":observed_cold,"url":public(COLD_COMMIT,COLD_DIR+"members/chain/qualification.json")},
            "qualifying_successful_original":None,"current_1913_admission_ready":False,
            "missing":"Complete six-command successful chain: full-cold, post-bootstrap, ordinary-release, depot-install, depot-verify, installed-source-rebuild."},
        "publication_report":{
            "state":"NO_CURRENT_CANONICAL_PUBLICATION_RUN_OR_REPORT",
            "observed":None,"bytes":None,"sha256":None,"git_blob":None,
            "qualifying_successful_original":None,"current_1913_admission_ready":False,
            "missing":"Original seven-stage canonical publication owner/report, exact source/head/tree and previous successful cold/chain, plus all thirteen actual portable file bytes."},
        "cold_report":{
            "state":"FINAL_COLD_REPORT_NOT_PRODUCED",
            "observed":None,"bytes":None,"sha256":None,"git_blob":None,
            "expected_member_path_from_original_producer":"chain/cold/final-cold.json","path_is_observed":False,
            "absent_from_complete_failed_cold_archive":True,
            "qualifying_successful_original":None,"current_1913_admission_ready":False,
            "missing":"Actual final-cold.json with original fourteen checks, three generations, sixty phase plans and nineteen families successfully completed."}}
    bootstrap_path="native/bootstrap/linux-x86_64/manifest.json"
    frontend_path="native/frontend/linux-x86_64/manifest.json"
    for name,rawname in ((bootstrap_path,"inputs/bootstrap-manifest.json"),(frontend_path,"inputs/frontend-manifest.json")):
        assert all(physical[name][key]==INPUT_PINS[rawname][key] for key in ("bytes","sha256","git_blob"))
    assert bm["source"]["commit"]==fm["publication_projection"]["source"]["commit"]==RETAINED["commit"]
    assert bm["source"]["tree"]==fm["publication_projection"]["source"]["tree"]==RETAINED["tree"]
    paths=["native/bootstrap/linux-x86_64/"+row["path"] for row in bm["executables"].values()]
    paths += [bootstrap_path]
    paths += ["native/frontend/linux-x86_64/"+row["path"] for row in fm["executables"].values()]
    paths += [frontend_path,"native/frontend/linux-x86_64/sources.hiasxm"]
    assert len(paths)==len(set(paths))==13
    canonical=[]
    image_differences=[]
    for name in paths:
        actual=physical[name]
        row={"path":name,**slim(actual),"git_mode":actual["git_mode"],"captured_mode":actual["mode"],
             "actual_bytes_present_in_current_source_capture":True,
             "actual_capture_run_id":49500671192,"declared_producer_source":RETAINED,
             "current_1913_canonical_successful_original":None,"current_1913_admission_ready":False,
             "state":"RETAINED_1889_CANONICAL_BYTES_IN_CURRENT_CHECKOUT",
             "public_current_source_url":public(SOURCE["commit"],name)}
        leaf=Path(name).name
        if name.startswith("native/bootstrap/linux-x86_64/bin/"):
            expected=bm["executables"][leaf]
            assert all(actual[key]==expected[key] for key in ("bytes","sha256"))
            row["retained_manifest"]=INPUT_PINS["inputs/bootstrap-manifest.json"]
            row["retained_construction_scope"]=bm["construction"]["scope"]
            row["retained_reports"]=bm["construction"]["reports"]
            member=construct_members["build/toolchain/"+leaf]
            assert all(build["installed"][leaf][key]==member[key] for key in ("bytes","sha256"))
            row["actual_aa912_constructed_image"]=member_record(member,construct["archive"],construct_readback,observed_construct)
            row["current_construction_bytes_equal_retained_canonical"]=slim(actual)==slim(member)
            if not row["current_construction_bytes_equal_retained_canonical"]:
                image_differences.append({"path":name,"retained":slim(actual),"actual_constructed":slim(member)})
        elif name.startswith("native/frontend/linux-x86_64/bin/"):
            expected=fm["executables"][leaf]
            assert all(actual[key]==expected[key] for key in ("bytes","sha256"))
            row["retained_manifest"]=INPUT_PINS["inputs/frontend-manifest.json"]
            row["retained_producer_install_mode"]=expected["mode"]
            row["git_mode_is_not_producer_install_mode"]=True
            row["retained_independent_frontend_receipts"]=fm["construction"]["receipts"]
        elif name.endswith("sources.hiasxm"):
            assert all(actual[key]==fm["source_manifest"][key] for key in ("bytes","sha256"))
            row["retained_manifest"]=INPUT_PINS["inputs/frontend-manifest.json"]
        else:
            row["manifest_source_identity_is_retained"]=True
        canonical.append(row)
    assert len(image_differences)==1
    assert image_differences[0]["path"]=="native/bootstrap/linux-x86_64/bin/hia-cold-build"
    native_source_rows=fm["native_sources"]
    mismatches=[]
    for name,old in native_source_rows.items():
        now=physical[name]
        if any(old[key]!=now[key] for key in ("bytes","sha256")):
            mismatches.append({"path":name,"retained_manifest_row":old,"actual_current":slim(now)})
    assert len(native_source_rows)==14 and len(mismatches)==1
    assert mismatches[0]["path"]=="examples/hia_bootstrap/selfhost.hepta"
    producer_paths=[
        "tools/export_hia_native_cold_bootstrap.py","tools/export_hia_native_final_bootstrap.py",
        "tools/author_hia_native_distribution_frontend.py","tools/author_hia_native_final_distribution_frontend.py",
        "tools/construct_hia_native_distribution_frontend.py","tools/project_hia_native_delivery.py"]
    producers=[{"path":name,**slim(physical[name]),"git_mode":physical[name]["git_mode"],
                "current_execution_performed_by_inventory":False} for name in producer_paths]
    result={
        "schema":"hepta.audit.current1913.actual-supplier-and-canonical-inventory.v1",
        "status":"DATA_MAPPING_PASS_CURRENT_NATIVE_QUALIFICATION_OPEN",
        "actual_capture_source":SOURCE,"actual_capture_gate":{"run_id":49500671192,"job_id":152390008813,
             "artifact_id":16860822398,"archive":gate_pin,"tests":28,"skipped":0,
             "scope":"SOURCE_CONTROLS_ONLY"},
        "native_inputs":{"count":1913,"bytes":350589660,
             "all_current_native_capture_rows_equal_original_aa912_construct_export_and_failed_cold":True,
             "normal_data":normal_data_pin,
             "physical_captures_not_replaced_by_historical_comparison":True},
        "producer_source_identity":NORMAL,
        "full_current_host_source_is_not_the_same_commit_as_producer":True,
        "source_identity_equality_does_not_transfer_qualification":True,
        "five_current_suppliers":supplier,
        "successful_current_supplier_count":0,
        "retained_supplier_contract":{
            "input_profile":"unified-runtime-1889-post-release-and-publication-v1","source":RETAINED,
            "classification":"Original strict 1889 contract; none of these pins is a current 1913 qualification.",
            "inputs":{
                "compiler":{"bytes":646696,"sha256":"cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"},
                "source_builder":{"bytes":819827,"sha256":"a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb"},
                "post_release_report":{"bytes":66978,"sha256":"01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"},
                "publication_report":{"bytes":20387,"sha256":"ec962de36c596c280fe94b5d05e73e410238eae5ee585ce2694154437fb7785f"},
                "cold_report":{"bytes":260558,"sha256":"54106a932eb6fdbcd08e379fcc3fb355c121f478ab8708831235e8dbfec72198"}},
            "current_admission_ready":False},
        "canonical_assets":canonical,
        "canonical_counts":{"required":13,"actual_retained_bytes_captured":13,
                            "new_current_successful_canonical_publications":0},
        "canonical_bootstrap_image_difference_from_actual_construct":image_differences,
        "frontend_source_rows":{"total":14,"matching_current":13,"mismatches":mismatches,
             "strict_old_fingerprint_must_remain":True,"manual_pin_replacement_permitted":False},
        "normal_canonical_producer_sources":producers,
        "required_canonical_stage_labels":["preseed","preparation","build","export","authoring","frontend","binding"],
        "required_future_c6":{"actual_current_record_available":False,
             "retained_b456_record_not_transferred":True,
             "missing":"A fresh actual component producer record bound to the same complete final source, real five suppliers and all thirteen current canonical assets."},
        "input_pins":INPUT_PINS,
        "original_construct_manifest_url":public(CONSTRUCT_COMMIT,CONSTRUCT_DIR+"MANIFEST.json"),
        "original_failed_cold_manifest":{"pin":cold["manifest"],"url":public(COLD_COMMIT,COLD_DIR+"MANIFEST.json")},
        "evidence_boundaries":{
             "inventory_executed_no_native_program":True,"inventory_executed_no_test":True,
             "original_27_28_source_controls_not_replayed":True,"old_failed_cold_report_not_relabelled":True,
             "original_native_descendants_only_false_was_default_before_trace_summary_not_a_non_native_descendant_finding":True,
             "current_1913_registry_activated":False,"ordinary_qualified":False,
             "whole_cold_qualified":False,"whole_native_delivery_qualified":False}}
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    out=ROOT/"SUPPLIER_CANONICAL_MAP.json"
    if out.exists():
        assert out.read_bytes()==raw
    else:
        out.write_bytes(raw)
    print(json.dumps({"status":result["status"],"map":pin(raw),"suppliers":len(supplier),
        "successful_current_suppliers":0,"canonical_assets":len(canonical),
        "new_current_canonical":0,"current_bootstrap_image_differences":len(image_differences),
        "frontend_source_mismatches":len(mismatches)}))
if __name__=="__main__":
    main()
