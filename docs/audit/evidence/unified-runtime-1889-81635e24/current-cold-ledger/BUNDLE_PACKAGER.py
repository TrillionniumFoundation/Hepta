from pathlib import Path
import ast,hashlib,json,os,stat,subprocess,zipfile
os.umask(0o022)
root=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/Hepta");run=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1");gate=run/"ledger-current-cold-v1";out=run/"ledger-operator-bundle-v1"
HEAD="81635e24f56c18120f7430bece161452324a6718";TREE="d882544cdfd624fa88a1f675dacbc87bc5276cea"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def read(p):return p.read_bytes()
def obj(p):return json.loads(read(p))
def git(*args):return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],text=True).strip()
assert git("rev-parse","HEAD")==HEAD and git("rev-parse","HEAD^{tree}")==TREE and not git("status","--porcelain","--untracked-files=all")
before={n:hashlib.sha256(read(root/n)).hexdigest() for n in sorted(git("ls-files").splitlines())}
assert len(before)==11025 and pin(enc(before))=={"bytes":1395108,"sha256":"54fa9484db4870d8c8372758bc0b6629e7794f8a50ffffaf48a849ae5363d0e6"}
qualification_raw=read(gate/"RESULT.json");q=json.loads(qualification_raw)
assert q["passed"] is True and q["source_head"]==HEAD and q["source_tree"]==TREE
assert q["native_candidate_compiled_from_current_cold"] is True and q["ledger_controls"]==16 and q["helper_controls"]==9
assert q["source_before"]==q["source_after"]==pin(enc(before)) and q["all_source_unchanged"] is True and q["git_clean"] is True
assert all(q[name] is False for name in ("whole_native_delivery_qualified","worker_business_executed","installed_worker_selection_qualified","retirement_or_deletion_executed","production_activated","new_cold_executed"))
build_raw=read(gate/"native-build/build.json");build=json.loads(build_raw)
assert build["status"]=="NATIVE_CANDIDATE_BUILT"
image_path=gate/"native-build"/build["manifest"]["image_path"];image=read(image_path)
assert pin(image)=={"bytes":107165,"sha256":"7c686dc9677a38bad9b6be18799d3e7349fa6614351e5b88d8cee474813117d1"}
assert build["manifest"]["compiler_sha256"]=="cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"
cold_raw=read(run/"native-cold-storage/cold/final-cold.json");cold=json.loads(cold_raw)
assert pin(cold_raw)=={"bytes":260558,"sha256":"54106a932eb6fdbcd08e379fcc3fb355c121f478ab8708831235e8dbfec72198"}
assert len(cold["source_manifest"])==1889 and all(before[n]==d for n,d in cold["source_manifest"].items())
native_path="examples/hia_bootstrap/installed_release_ledger.hepta";native=read(root/native_path)
assert pin(native)=={"bytes":70936,"sha256":"699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d"}
assert build["manifest"]["source_sha256"]==cold["source_manifest"][native_path]==pin(native)["sha256"]
helper_path="tools/hia_installed_release_ledger_helper.py";helper=read(root/helper_path)
tree=ast.parse(helper);assign=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="MODULES" for t in n.targets))
names=ast.literal_eval(assign.value)
assert names==("hepta.hia_loaded_source","hepta.hia_native_admission_io","hepta.hia_json_preflight_native","hepta.hia_installed_release_ledger_protocol","hepta.hia_installed_release_ledger_native","hepta.hia_installed_release_journal","hepta.hia_installed_release_helper_ops")
source_paths=[native_path,helper_path,*[n.replace(".","/")+".py" for n in names]]
source_bytes={p:read(root/p) for p in source_paths}
source_custody={p:{**pin(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"mode":git("ls-files","-s","--",p).split()[0]} for p,b in source_bytes.items()}
files={**source_bytes,"native/installed_release_ledger.flat":image,
"evidence/build-original.json":build_raw,"evidence/current-cold-original.json":cold_raw,
"evidence/qualification-original.json":qualification_raw,
"evidence/ledger-controls-original.json":read(gate/"ledger-controls/RESULT.json"),
"evidence/helper-controls-original.json":read(gate/"helper-controls/RESULT.json"),
"evidence/SOURCE_MAP.json":enc(before),
"evidence/SOURCE_CUSTODY.json":enc({"schema":"hepta.audit.current-cold-ledger-source-custody.v1","head":HEAD,"tree":TREE,"whole_source_files":11025,"whole_source_map":pin(enc(before)),"native_source_count":1889,"cold_source_count":1888,"files":source_custody})}
manifest={"schema":"hepta.hia.installed-release-ledger-operator-bundle.v1","source_head":HEAD,"source_tree":TREE,"whole_source_files":11025,"native_source_profile":"native-unified-runtime-1889-stage37-v1","native_source_count":1889,"cold_source_count":1888,"native_source":native_path,"policy_image":"native/installed_release_ledger.flat","helper_entry":helper_path,"module_paths":{n:n.replace(".","/")+".py" for n in names},"image_build":"actual same-source B3 compilation, full raw build receipt retained","cold":pin(cold_raw),"compiler":q["compiler"],"finite_controls":{"ledger":16,"helper":9,"helper_process_observations":q["helper_process_observations"],"helper_subject_sha256":"b317fd820bfe2deacc8f73797c737cf6d9630c16704157ad4bce294210d99be6","helper_subject_scope":"Retained c703 subject with fresh synthetic local authority and journal only."},"configuration_schema":"hepta.hia.installed-release-ledger-helper-config.v1","request_schema":"hepta.hia.installed-release-ledger-helper-request.v1","fixed_operations":["bind_first_owner","observe","fence_original"],"operator_configuration_initialized":False,"active_journal_created":False,"worker_business_executed":False,"process_launch_authorized":False,"installed_release_deletion_authorized":False,"retirement_or_deletion_executed":False,"whole_native_delivery_qualified":False,"production_activated":False,"members":{p:pin(b) for p,b in sorted(files.items())}}
files["BUNDLE.json"]=enc(manifest)
assert not out.exists()
out.mkdir(mode=0o700)
for name,b in sorted(files.items()):
 p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o400)
archive=run/"ledger-operator-bundle-v1.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in sorted(files.items()):
  i=zipfile.ZipInfo(name,(2026,12,14,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o400)<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
with zipfile.ZipFile(archive) as z:
 assert sorted(z.namelist())==sorted(files) and z.testzip() is None
 assert all(z.read(n)==b and read(out/n)==b for n,b in files.items())
after={n:hashlib.sha256(read(root/n)).hexdigest() for n in before}
assert after==before and git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=all")
assert read(image_path)==image and read(gate/"RESULT.json")==qualification_raw and read(run/"native-cold-storage/cold/final-cold.json")==cold_raw
summary={"schema":"hepta.audit.current-cold-ledger-operator-bundle-publication.v1","passed":True,"source_head":HEAD,"source_tree":TREE,"source_before":pin(enc(before)),"source_after":pin(enc(after)),"source_unchanged":True,"bundle_path":str(out),"archive":{"path":str(archive),**pin(read(archive))},"manifest":pin(files["BUNDLE.json"]),"members":{p:pin(b) for p,b in sorted(files.items())},"actual_new_image_compiled_from_current_cold":True,"new_native_executed_by_packager":False,"operator_configuration_initialized":False,"worker_business_executed":False,"whole_native_delivery_qualified":False,"production_activated":False}
(run/"ledger-operator-bundle-v1.PUBLICATION.json").write_bytes(enc(summary))
print(json.dumps(summary,sort_keys=True),flush=True)
