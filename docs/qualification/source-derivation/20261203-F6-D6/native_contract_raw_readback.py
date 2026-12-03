from pathlib import Path
from hashlib import sha256,sha1
import base64,json,sys
value=json.load(sys.stdin)
out=Path("/Users/qianqi/HeptaRuntimeTasks/hia-F6-preparation-20261203-2c4ada-v1/original-log-native-contract-readback-v1");out.mkdir(mode=0o700,exist_ok=False)
before=value["before"].encode();after=base64.b64decode(value["after_base64"],validate=True)
assert len(before)==len(after)==369551
assert sha256(before).hexdigest()=="fd1de642a4057e93e3da04af30e06be1edf8a53ca77b7c72c1a84280702ae4d4"
assert sha256(after).hexdigest()=="fd87f5579783ed08120b28d90ce48433ced8bcb1c1bb6cf3e67d45cca15f558a"
blob=sha1(b"blob "+str(len(after)).encode()+b"\0"+after).hexdigest();assert blob=="24b55ef2a561225ccc9d1f496c07f567b6dfcbb2"
old=json.loads(before);new=json.loads(after);oldmap=old["source_identity"]["files"];newmap=new["source_identity"]["files"]
patch={
 "examples/hia_bootstrap/source_artifact_page_manifest.hepta":"d23cd9515e21a1b3e6b3da99723d938353ada82c9ad39f83d7839b841c17138a",
 "examples/hia_bootstrap/artifact_page_manifest_tables.hiastd":"0ff81886a52da7128e1edbc6e2bcf6cf419dd916a306aaf408e5c3257d670c79",
 "examples/hia_bootstrap/worker_install_profile.hiastd":"0811e34723acd6a0a80137e541fc3dbafdb5722b890cb34bc490b8d1993d920c",
 "examples/hia_bootstrap/worker_install_v2_profile.hiastd":"f31cd75c829e0092743f66ad5df1f5208feff35f7605cae9dbaad1143366dfe3",
}
assert len(oldmap)==len(newmap)==1881 and set(oldmap)==set(newmap)
assert {name for name in oldmap if oldmap[name]!=newmap[name]}==set(patch)
expected=before
for name,digest in patch.items():
 assert newmap[name]==digest
 needle=oldmap[name].encode();assert expected.count(needle)==1
 expected=expected.replace(needle,digest.encode())
assert expected==after,"Only four literal source digests may change; all other raw bytes including uint64 must remain identical."
old["source_identity"]["files"]=newmap;assert old==new
author=value["author_result"];assert author["changed_sources"]==["docs/HIA_SELFHOST_CORE_SUPPORT.json"]
assert set(author["authored_files"])=={"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
assert author["contract"]["git_blob"]==blob and author["source_manifest"]=={"bytes":188299,"sha256":"ec118e5581d998f31943585dfd6ec42b53a2922bf7b5e06b29ed8fb5e3ff03e2"}
assert author["source"]["head"]=="706a5f8d08648a2589c1e48350bd87e18217e580" and author["source"]["tree"]=="cef56d28b92de40ed9c0e781710fe0e22e18d358"
assert not author["qualification_granted"] and not author["whole_cold_qualified"] and not author["whole_native_delivery_qualified"]
(out/"before-contract.json").write_bytes(before);(out/"native-contract-producer.json").write_bytes(after)
(out/"author-result.json").write_text(json.dumps(author,indent=2,sort_keys=True)+"\n")
workflow=value["workflow"];oldsha="9e3a915bd5bf5dcebc5c9624c570486f5b59755953cd27a5b933a3d2e2391be0";newsha=author["source_manifest"]["sha256"]
assert workflow.count(oldsha)==1
derived=workflow.replace(oldsha,newsha)
(out/"hia-native-source-derivation-f6.yml").write_text(derived)
report={"schema":"hepta.hia.F6.native-contract-authenticated-log-readback.v1","status":"EXACT_NATIVE_CONTRACT_ONLY_FOUR_DIGEST_REPLACEMENTS_PASS","author_head":author["source"]["head"],"author_tree":author["source"]["tree"],"authenticated_original_run":47049401954,"original_job":144057204011,"original_base64_parts":241,"native_contract":{"bytes":len(after),"sha256":sha256(after).hexdigest(),"git_blob":blob},"original_contract_sha256":sha256(before).hexdigest(),"exact_raw_four_digest_replacements":True,"source_paths_unchanged":True,"native_source_count":1882,"contract_sources":1881,"phase_count":60,"qualification_nodes":479882,"budgets_changed":False,"source_manifest":author["source_manifest"],"test_blob":value["test_blob"],"derivation_workflow":{"bytes":len(derived.encode()),"sha256":sha256(derived.encode()).hexdigest(),"only_old_manifest_digest_replaced":True},"whole_cold_qualified":False,"whole_native_delivery_qualified":False,"full_author_ZIP_readback_pending":True}
(out/"READBACK.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
