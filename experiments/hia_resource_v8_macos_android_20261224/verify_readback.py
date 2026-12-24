"""Independent local retained physical Mac/Android result readback, no host action."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
RAW="c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21"
DESC="985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"
EXPECTED={
 "macos-resource.o":"ffc761c8081f3150e50c4ae884cd283a339aac70bd6f03eca1b7b7aa1041ab76",
 "android-resource.o":"92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4",
 "libresource_macos.dylib":"45eb4d9d7a25ddab9d9d9953c507f0899dfc41c5b9dc20992971c33bd31f13d1",
 "observer_macos":"b41b63f693e407735f0b1e09c6035b2ea5a29d3e30c5fee699460bfb5e71be4e",
 "libresource_android.so":"36ec5abe5113d6c2f829db04192db1863ed81f6117a8bec775788eadfcf58805",
 "observer_android":"e2bee8a9615c8caf17359e009166aa5943065efef61c1f519fcdca1da9ff9633"}
def rows(raw,desc):
    assert len(raw)==34480 and sha(raw)==RAW and raw[:16]==b"HRSCV801"+struct.pack("<Q",1077)
    r=list(struct.iter_unpack("<4Q",raw[16:]));assert r[:2]==[(0,0,8559,1),(1,0,1070,1)]
    value=bytearray()
    for i,(kind,index,word,abi) in enumerate(r[2:1072]):
        assert (kind,index,abi)==(2,i,1) and word.to_bytes(8,"little")==desc[8*i:8*i+8].ljust(8,b"\0")
        value.extend(word.to_bytes(8,"little"))
    assert r[1072:]==[(2,i,0,1) for i in (1070,1071,1<<32,1<<63,(1<<64)-1)] and bytes(value[:8559])==desc and value[8559:]==b"\0"
    return sha(value[:8559])
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--directory",type=Path,required=True);a.add_argument("--descriptor",type=Path,required=True);a.add_argument("--linux-raw",type=Path,required=True)
    n=a.parse_args();root=n.directory;d=n.descriptor.read_bytes();assert len(d)==8559 and sha(d)==DESC
    assert {k:sha((root/k).read_bytes()) for k in EXPECTED}==EXPECTED
    linux=n.linux_raw.read_bytes();assert sha(linux)==RAW
    private=(root/"private-durable-receipts.json").read_bytes();p=json.loads(private)
    raw={t:(root/(t+"-actual.bin")).read_bytes() for t in ("macos","android")}
    assert raw["macos"]==raw["android"]==linux and all(rows(x,d)==DESC for x in raw.values())
    mac,android=p["mac"],p["android"];assert mac["actual_calls"]==android["actual_calls"]==1077 and mac["actual_exit"]==android["actual_exit"]==0 and mac["x18_unchanged"]==android["x18_unchanged"]==1077 and mac["actual_raw_sha256"]==android["actual_raw_sha256"]==RAW
    assert mac["actual_native_execution"] and android["actual_native_execution"] and android["actual_sdk"]==36 and android["normal_authorized_transport"] and android["own_target_directory_removed"] and android["prior_exact_identity_digests_checked_before_after"]==3
    assert mac["actual_loaded_dylib_text_rx_path_before_after"] and android["actual_loaded_dso_bionic_text_rx_inode_before_after"] and mac["actual_abi_gpr_fpr_sp_lr_stack_guard"] and android["actual_abi_gpr_fpr_sp_lr_stack_guard"]
    assert len(android["commands"])==26 and all(x["exit"]==0 and x["stderr_bytes"]==0 for x in android["commands"]) and [x["id"] for x in android["commands"][-3:]]==["own-file-cleanup","own-directory-cleanup","own-directory-absent"]
    assert all(x["exit"]==0 for x in p["build"]["commands"]) and "SyntaxWarning" in p["host_python_warning"] and "invalid escape sequence" in p["host_python_warning"]
    report={"original_remote_head":"a16ecafb4025e565d4a2876aa7f4099faab98339","original_descriptor_sha256":DESC,"exact_object_link_observer_hashes":EXPECTED,
      "independent_local_readback_all_mac_rows":1077,"independent_local_readback_all_android_rows":1077,"all_physical_and_original_linux_raw_byte_equal":True,"source_resource_reconstructed_sha256":DESC,"actual_raw_bytes_each":34480,"actual_raw_sha256_each":RAW,"all_words_each":1070,"all_invalid_each":5,"metadata_each":2,"zero_padding_verified_each":True,
      "mac":mac,"android":{k:v for k,v in android.items() if k!="commands"},"android_all_26_commands_exit_zero_stderr_zero":True,"android_owned_cleanup_verified":True,"private_complete_durable_receipt_sha256":sha(private),"android_guest_stderr_bytes":0,"android_host_python_warning_only":True,
      "original_linux_arm64_public_raw_blob":"737596b6932ae1f62ff3036f93d474f87d641dcf","retained_readback_executed_no_target":True,"production":False}
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
