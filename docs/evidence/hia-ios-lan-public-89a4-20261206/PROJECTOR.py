#!/usr/bin/env python3
"""Read-only whitelist projection of an already closed iOS LAN component gate."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import zipfile

def canonical(value):return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def need(value,reason):
    if not value:raise ValueError(reason)

def main():
    parser=argparse.ArgumentParser()
    for name in ("source-root","build-root","source-manifest","emitter-manifest","owners","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-commit",required=True);parser.add_argument("--source-tree",required=True)
    args=parser.parse_args();os.umask(0o077)
    sys.path.insert(0,str(args.source_root))
    from tools.build_hia_ios_lan_reference import admit_source
    from tools.build_hia_darwin_aarch64_reference import macho,inspect_linked
    from tools.hia_ios_lan_client import strict_json,verify_receipt
    source_raw=args.source_manifest.read_bytes();emitter_raw=args.emitter_manifest.read_bytes()
    source,source_identity=admit_source(args.source_manifest,sha256(source_raw).hexdigest(),
                                 args.emitter_manifest,sha256(emitter_raw).hexdigest())
    need(source["source_commit"]==args.source_commit and source["source_tree"]==args.source_tree and len(source["files"])==51,"exact public source inventory")
    root=args.build_root;raw=(root/"RESULT.json").read_bytes();report=strict_json(raw)
    cr=(root/"component/RESULT.json").read_bytes();component=strict_json(cr)
    need(report["status"]=="PASS_MAC_LAN_COMPONENT_AND_UNSIGNED_IOS_APP" and report["source_manifest"]==source and
         component["status"]=="PASS_MAC_COMPONENT_AND_RETAINED_TCP_RECOVERY" and report["component_report"]==pin(cr),
         "actual closed same-source reports")
    need(len(report["commands"])==10 and len(component["controls"])==54 and len(component["processes"])==42
         and len(component["exchanges"])==51 and component["all_direct_children_echild"] is True,"complete frozen denominators")
    main=component["main41"]
    need(main["exchanges"]==41 and main["native_word_calls"]==36 and main["native_calls_after_restart"]==0 and
         main["same_id_receipts_byte_equal"]==9 and main["reset_sequence"]==18 and main["reset_outcome_preserved"]=="UNKNOWN" and
         main["original_session_duration_ns"]==600_000_000_000 and main["same_session_deadline_after_process_restart"] is True,
         "original main-line, reset and restart scope")
    need(report["original_work_ns"]==600_000_000_000 and report["cleanup_ns"]==3_000_000_000 and
         report["ended_ns"]<=report["original_deadline_ns"],"original owner budget")
    commands=[]
    for row in report["commands"]:
        need(row["timed_out"] is False and row["process_group_empty"] is True and row["direct_children_echild"] is True and
             row["cleanup_error"] is None and row["elapsed_ns"]==row["ended_ns"]-row["started_ns"] and
             row["ended_ns"]<=row["deadline_ns"] and row["returncode"]==(1 if row["label"]=="observe-ios-unsigned" else 0),
             "actual command terminal state")
        commands.append({key:row[key] for key in ("label","returncode","elapsed_ns","timed_out","process_group_empty","direct_children_echild","stdout","stderr")})
    processes=[]
    for row in component["processes"]:
        need(row["held_direct_child_reaped"] is True and row["forced_cleanup"] is False and
             row["elapsed_ns"]==row["ended_ns"]-row["started_ns"] and row["automatic_retry"] is False,"actual native fixture terminal")
        processes.append({key:row[key] for key in ("name","returncode","elapsed_ns","held_direct_child_reaped","forced_cleanup","stdout","stderr")})
    need(all(row["status"]=="PASS" for row in component["controls"]),"all controls actually passed")
    bindings={};artifacts=[]
    for name,platform,objname,binary,asset in (
        ("macos",1,"business-macos.o",root/"hia-ios-lan-component",root/"MacAppInput.json"),
        ("ios",2,"business-ios.o",root/"HiaIosLanReference.app/HiaIosLanReference",root/"HiaIosLanReference.app/AppInput.json")):
        object_raw=(root/"emission"/objname).read_bytes();image_raw=binary.read_bytes();image=macho(image_raw,2)
        bound=inspect_linked(object_raw,image_raw,platform)
        need(len(bound["calls"])==131 and sum(x["kind"]=="internal" for x in bound["calls"])==118 and
             bound["payload"]["bytes"]==40472 and bound["final"]==report["linked"][name]["final"],"whole fresh linked business section")
        need(pin(asset.read_bytes())==report["app_inputs"][name],"same app manifest")
        if name=="ios":need(not image["signed"] and "_HIALanTestFault" not in image["names"] and "_faultPoint" not in image["names"],"unsigned iOS excludes Mac controls")
        del bound["payload_bytes"];bindings[name]=bound
        artifacts.extend([(binary,("macos/hia-ios-lan-component" if name=="macos" else "HiaIosLanReference.app/HiaIosLanReference")),
                          (asset,("macos/AppInput.json" if name=="macos" else "HiaIosLanReference.app/AppInput.json")),
                          (root/"emission"/objname,"objects/"+objname)])
    mac_asset=(root/"MacAppInput.json").read_bytes();observations=[]
    first_pid=next(p["pid"] for p in component["processes"] if p["name"]=="main-first")
    restarted_pid=next(p["pid"] for p in component["processes"] if p["name"]=="main-restarted")
    need(first_pid!=restarted_pid,"actual different process after restart")
    for index in range(1,10):
        name="main-"+str(index);receipt=(root/"component/state-main-first"/("receipt-"+name)).read_bytes()
        observed=verify_receipt(receipt,mac_asset,name);original=strict_json(receipt)
        first=(root/"component/exchanges"/("main-%02d-receipt"%(2*index+1))/"original-receipt.json").read_bytes()
        after=(root/"component/exchanges"/("main-%02d-retained"%(22+2*index))/"original-receipt.json").read_bytes()
        need(receipt==first==after and observed["pid"]==first_pid and
             pin(receipt)=={k:main["original_receipts"][index-1][k] for k in ("bytes","sha256")},"complete original receipt bytes at all three observations")
        observed.pop("pid");observations.append({**observed,"original_receipt":pin(receipt),"same_id_after_restart_equal":True})
    reset_raw=(root/"component/exchanges/main-18-run/report.json").read_bytes();reset=strict_json(reset_raw)
    need(reset["status"]=="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT" and reset["business_outcome"]=="UNKNOWN"
         and reset["final_response_bytes_read"]==0,"original reset report remains unknown")
    all_receipts=[root/"component/state-main-first"/("receipt-main-"+str(i)) for i in range(1,10)]
    all_receipts.extend([root/"component/state-transport-controls/receipt-control-original",
                         root/"component/state-crash-after-receipt/receipt-saved-original"])
    actual_native_calls=0
    for path in all_receipts:
        value=strict_json(path.read_bytes());verify_receipt(path.read_bytes(),mac_asset,value["request_id"])
        actual_native_calls+=value["native"]["word_calls"]
    need(actual_native_calls==44,"complete non-replayed native entry count")
    expected_claims={"macos_tcp_component":True,"unsigned_ios_aot_app":True,"physical_ios_execution":False,
        "physical_ios_lan_recovery":False,"os_reboot":False,"alternative_image_adoption":False,
        "self_hosted_apple_compiler":False,"whole_common_installation":False}
    need(report["claims"]==expected_claims,"no broadened device or installation claim")
    value={"schema":"hepta.hia.ios-lan-public-evidence.v1","status":report["status"],
        "tested_source":{"commit":args.source_commit,"tree":args.source_tree,"closed_files":51,
                         "manifest":pin(source_raw),"emitter_subset":pin(emitter_raw),"emitter_files":44},
        "host":report["host"],"original_report":pin(raw),"component_report":pin(cr),
        "budget":{"work_ns":report["original_work_ns"],"cleanup_ns":report["cleanup_ns"],"elapsed_ns":report["elapsed_ns"],
                  "component_elapsed_ns":component["elapsed_ns"],"command_elapsed_sum_ns":sum(x["elapsed_ns"] for x in commands)},
        "commands":commands,"fixture_processes":processes,"controls":component["controls"],
        "main":{"authenticated_exchanges":41,"business_inputs":9,"native_word_calls":36,"replay_native_word_calls":0,
                "original_receipts_byte_equal":9,"actual_different_process_after_restart":True,"reset_sequence":18,
                "original_reset_outcome":"UNKNOWN","original_reset_report":pin(reset_raw),
                "original_session_duration_ns":600_000_000_000,"same_deadline_after_pause_and_restart":True,"observations":observations},
        "whole_component":{"authenticated_exchanges":51,"controls":54,"direct_children":42,"forced_cleanup":0,
                           "actual_native_word_calls":44,"all_direct_children_echild":True},
        "linked":bindings,"app_inputs":report["app_inputs"],"ios_info_plist":report["ios_info_plist"],
        "native_workspace_input":{"scope":"DEVELOPMENT_NOT_COLD_QUALIFICATION",
             "archive":{k:report["input_identity"]["archive"][k] for k in ("bytes","sha256")},
             "producer_source_manifest":{k:report["input_identity"]["producer_source"][k] for k in ("bytes","sha256")},
             "linked_stdout_core":report["emitted"]["business_core"],"binding_sha256":sha256(canonical(report["native_workspace"])).hexdigest(),
             "fresh_direct_macho_emission":True,"fresh_native_workspace_cli_execution_in_this_gate":False,
             "common_installed_producer_qualified":False},
        "claims":expected_claims,"not_observed":["physical iPhone install/launch/LAN","natural 600-second expiry",
            "OS reboot","alternative image adoption or rollback","cold Apple self-hosting","common F/D installation"]}
    public=canonical(value)
    # Inspect only these fixture-generated secrets and never put them in output.
    for path in (root/"component").rglob("session*.json"):
        if not stat.S_ISREG(path.lstat().st_mode):continue
        try:session=strict_json(path.read_bytes())
        except (ValueError,TypeError):continue
        if type(session) is dict:
            for key in ("key_hex","session"):
                if type(session.get(key)) is str:need(session[key].encode() not in public,"private pairing value escaped projection")
    need(b"/Users/" not in public and b"key_hex" not in public,"public projection contains no private path or key field")
    output=args.output.resolve();output.mkdir(mode=0o700)
    outputs={}
    for name,body in (("PUBLIC_EVIDENCE.json",public),("SOURCE.json",source_raw),("EMITTER_SOURCE.json",emitter_raw),
                      ("OWNER_TERMINALS.json",args.owners.read_bytes()),("PROJECTOR.py",Path(__file__).read_bytes())):
        with (output/name).open("xb") as stream:stream.write(body)
        outputs[name]=pin(body)
    readme=("# Public iOS LAN reference execution\n\n"
        "Executed public source **"+args.source_commit+"**, tree **"+args.source_tree+"**.\n"
        "A later evidence-only commit is not the executed source.\n\n"
        "Actual Mac17,2 / Apple M5 / arm64 / macOS "+report["host"]["os"]+" completed all ten commands, "
        "the original 41-exchange main sequence, 54 controls and 42 reaped direct-child fixtures. "
        "Nine original receipts are byte-identical after actual process restart; replay performs zero native calls. "
        "The original sequence-18 TCP reset remains UNKNOWN in its original report, followed by a distinct original-receipt observation.\n\n"
        "The gate consumed %.9f seconds inside the original 600-second work plus three-second cleanup budget. "
        "Both native objects were freshly emitted from admitted actual native workspace stdout; "
        "all 131 relocations and the whole 40472-byte business section were checked. "
        "The iOS App is normal AOT, unsigned, uses UIWindowScene, and contains no Mac-only crash controls.\n\n"
        "This is Mac loopback component execution and an unsigned iOS build. Physical iPhone installation, launch and LAN recovery "
        "remain unqualified. The input compiler lineage remains DEVELOPMENT_NOT_COLD_QUALIFICATION; no common installed F/D producer, "
        "OS reboot, alternative image adoption/rollback or natural ten-minute expiry is claimed. "
        "Earlier private PASS and failed source/helper attempts remain separate original records.\n\n"
        "The private raw archive contains generated session credentials, original packets and negative fixtures. "
        "It must not be published. This directory is a whitelist projection; it contains no session key or local endpoint.\n"
        )%(report["elapsed_ns"]/1e9)
    (output/"README.md").write_text(readme);outputs["README.md"]=pin(readme.encode())
    artifacts.extend([(root/"HiaIosLanReference.app/Info.plist","HiaIosLanReference.app/Info.plist"),
        (root/"emission/business.core.json","business.core.json"),(output/"PUBLIC_EVIDENCE.json","PUBLIC_EVIDENCE.json"),
        (output/"SOURCE.json","SOURCE.json"),(output/"EMITTER_SOURCE.json","EMITTER_SOURCE.json"),(output/"README.md","README.md")])
    package=output.parent/(output.name+"-STATIC-ARTIFACTS.zip");entries={}
    with zipfile.ZipFile(package,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for path,name in artifacts:
            body=path.read_bytes();item=zipfile.ZipInfo(name,(1980,1,1,0,0,0));item.create_system=3
            item.external_attr=path.stat().st_mode<<16;item.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(item,body);entries[name]=pin(body)
        archive.writestr("COLLECTION.json",canonical({"scope":"STATIC_ARTIFACTS_NO_SESSION_STATE","source_commit":args.source_commit,"files":entries}))
    with zipfile.ZipFile(package) as archive:
        need(set(archive.namelist())==set(entries)|{"COLLECTION.json"},"static-only artifact membership")
        for name,identity in entries.items():need(pin(archive.read(name))==identity,"complete static artifact bytes")
    need(admit_source(args.source_manifest,sha256(source_raw).hexdigest(),args.emitter_manifest,sha256(emitter_raw).hexdigest())[1]==source_identity,
         "terminal unchanged exact public source")
    summary={"status":"PASS_PUBLIC_EVIDENCE_PROJECTION","source_commit":args.source_commit,"source_tree":args.source_tree,
             "output":str(output),"files":outputs,"static_artifact_archive":{"path":str(package),"members":len(entries)+1,**pin(package.read_bytes())},
             "report":pin(raw),"elapsed_ns":report["elapsed_ns"],"controls":54,"processes":42}
    (output.parent/(output.name+"-DELIVERY.json")).write_bytes(canonical(summary));print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":main()
