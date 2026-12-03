from pathlib import Path
import os,sys,json,hashlib,subprocess,tarfile,gzip,shlex,types,zipfile,io,time,copy,stat
os.umask(0o077);started=time.monotonic_ns()
root=Path("/Users/qianqi/HeptaRuntimeTasks/hia-android-wifi-independent-20261203-2c4ada-v3");root.mkdir(mode=0o700)
original=Path("/Users/qianqi/HeptaRuntimeTasks/hia-android-wifi-independent-20261203-2c4ada-v1")
remote="/home/qq/HeptaRuntimeTasks/hia-android-wifi-recovery-20261203-2c4ada-v1/export-v1"
source=Path("/Users/qianqi/HeptaRuntimeTasks/hia-android-wifi-independent-reference-20261203-2c4ada-v5/source")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def need(v,m):
 if not v:raise ValueError(m)
def strict(b):
 def pairs(items):
  d={}
  for k,v in items:need(k not in d,"duplicate JSON");d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
report={"schema":"hepta.android.wifi-independent-final-elf-readback.v3","status":"HOLD","device_reexecuted":False,"key_transferred":False,"commands":[]}
try:
 for name,expected in (("android-wifi-originals.tar.gz",{"bytes":1910887,"sha256":"4e047dbe66dd7ee8edc2a8ef950972c8e39a782b318d908fd1dfa7601c9c764d"}),("INDEX.json",{"bytes":54085,"sha256":"7260ac41b0f63b46fe2c1024a00d54c212f192d11fcaa208769db4d9c7153f62"})):
  raw=(original/name).read_bytes();need(pin(raw)==expected,"complete previously transferred original "+name)
  (root/name).write_bytes(raw)
  report["commands"].append({"action":"read_original_already_transferred_bytes","source":str(original/name),"pin":pin(raw),"network_repeated":False})
 index=strict((root/"INDEX.json").read_bytes());need(index["status"]=="PASS" and index["private_authority_not_exported"] is True,"original public inventory scope")
 inventory={x["path"]:x for x in index["members"]};members={}
 with tarfile.open(root/"android-wifi-originals.tar.gz","r|gz") as archive:
  for member in archive:
   need(member.isfile() and member.name in inventory and member.name not in members,"closed original archive inventory")
   b=archive.extractfile(member).read();need(pin(b)=={k:inventory[member.name][k] for k in ("bytes","sha256")},"full archive member differs")
   members[member.name]=b
 need(set(members)==set(inventory) and len(members)==294,"entire original inventory")
 with gzip.open(root/"android-wifi-originals.tar.gz","rb") as stream:
  while stream.read(1<<20):pass
 model=subprocess.run(["/usr/sbin/sysctl","-n","hw.model"],capture_output=True,timeout=10);need(model.returncode==0,"independent host identity")
 report["reader_host"]={"platform":sys.platform,"machine":os.uname().machine,"model":model.stdout.decode().strip()}
 head=subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(source),"rev-parse","HEAD"],timeout=20).decode().strip()
 need(head=="0c58990a73875458c913a6639da910e5dac33af9","exact original native source checkout")
 entries=subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(source),"ls-files","-s","-z"],timeout=20).split(b"\0")
 need(not (source/".git/objects/info/alternates").exists() and not list((source/".git/objects/pack").glob("*.promisor")),"complete independent object custody")
 source_count=0;source_bytes=0;source_index=hashlib.sha256()
 for entry in entries:
  if not entry:continue
  prefix,name=entry.split(b"\t",1);mode,blob,stage=prefix.split();need(stage==b"0" and mode in (b"100644",b"100755"),"ordinary complete source entry")
  p=source/os.fsdecode(name);need(p.is_file() and not p.is_symlink(),"physical source path")
  st=p.stat();need(st.st_uid==os.getuid() and st.st_nlink==1 and bool(st.st_mode&0o111)==(mode==b"100755"),"source owner/mode/link binding")
  b=p.read_bytes();actual=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
  need(actual==blob.decode(),"exact physical source bytes "+os.fsdecode(name))
  source_count+=1;source_bytes+=len(b);source_index.update(name+b"\0"+hashlib.sha256(b).digest())
 source_status=subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(source),"status","--porcelain=v1","--untracked-files=no"],timeout=20)
 need(not source_status and source_count==8581,"complete 8581-file selected source checkout changed")
 report["source"]={"commit":head,"path":str(source),"files":source_count,"bytes":source_bytes,"complete_physical_source_index_sha256":source_index.hexdigest(),"no_alternates":True,"no_promisor":True,"all_current_files_physically_read":True}
 sys.path.insert(0,str(source))
 from hepta.hia_program_aarch64_android import validate_final_payload
 client_bytes=members["public/inputs/hia_android_lan_client.py"]
 need(pin(client_bytes)["sha256"]=="b4f18b5c73771015724f738fa87fda76283fa1fa6ffb74e75dac283d9c4dc5cc","frozen original native record reader")
 client=types.ModuleType("frozen_android_client");client.__file__=str(root/"archive-original-client.py");exec(compile(client_bytes,client.__file__,"exec"),client.__dict__)
 physical=strict(members["public/REPORT.json"]);need(pin(members["public/REPORT.json"])=={"bytes":101834,"sha256":"1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7"},"full original physical report")
 need(physical["status"]=="PASS_PHYSICAL_ANDROID_WIFI_COLD_RECOVERY" and not physical["cleanup_errors"],"physical outcome")
 binding=strict(members["observer/SOURCE_BINDING.json"])
 need(binding["commit"]=="4a9955d9ef504fa67ebdef5a442fc88641462c82","frozen observer identity")
 for name,expected in binding["files"].items():
  raw=members["observer/"+name];need(pin(raw)=={k:expected[k] for k in ("bytes","sha256")} and hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==expected["git_blob_sha1"],"exact observer source")
 transfer_raw=members["public/inputs/transfer-RESULT.json"]
 need(pin(transfer_raw)=={"bytes":1711,"sha256":"bfef6c48d265b4259883192159d67414ebf033b44da0228a55336ac1276fb70a"},"exact original frozen asset transfer record")
 transfer=strict(transfer_raw)
 need(transfer["source_commit"]=="0c58990a73875458c913a6639da910e5dac33af9" and len(transfer["files"])==11,"complete eleven frozen input assets")
 for name,expected in transfer["files"].items():
  need(Path(name).name==name and pin(members["public/inputs/"+name])==expected,"frozen input asset binding "+name)
 apk=members["public/inputs/hia-direct-arm64-debug.apk"]
 with zipfile.ZipFile(io.BytesIO(apk)) as z:
  need(z.testzip() is None,"complete original APK CRC")
  manifest_raw=z.read("assets/android-manifest.json");manifest=strict(manifest_raw)
  images={v:z.read("lib/arm64-v8a/libhia_sha_v%d.so"%v) for v in (8,9)}
  need(manifest_raw==members["public/inputs/android-manifest.json"],"actual APK input manifest")
  for v in (8,9):need(images[v]==members["public/inputs/libhia_sha_v%d.so"%v],"APK and original standalone ELF bytes")
 objects={v:members["public/inputs/sha-v%d.o"%v] for v in (8,9)}
 bases={v:validate_final_payload(images[v],objects[v]) for v in (8,9)}
 seen=set();receipt_results=[];executed=[];negative=0;wire_receipt_bytes={}
 for row in physical["exchanges"]:
  x=strict(members["public/"+row["directory"]+"/report.json"])
  need(pin(members["public/"+row["directory"]+"/report.json"])==row["report"],"original exchange pin")
  if row["label"]=="offline-old-request":
   need(x["status"]=="FAIL" and "accepted" not in x and x["received_stream"]["bytes"]==0,"original actual WLAN offline refusal");continue
  result=x["response"]["result"];original=None
  if result["status"]=="EXECUTED":
   original=result;executed.append(result["request_id"])
  elif result["status"]=="RETAINED_RECEIPT":
   raw=result["receipt_utf8"].encode();need(pin(raw)=={"bytes":result["receipt_bytes"],"sha256":result["receipt_sha256"]},"whole original native receipt")
   original=strict(raw)
  if original is not None:
   v=original["version"];bound=client.verify_execution(original,manifest,pin(manifest_raw))
   final=validate_final_payload(images[v],objects[v],original["child"])
   need(final["actual_loaded_bytes_verified"] is True and final["final_elf_sha256"]==manifest["images"][str(v)]["final_elf_sha256"],"independent final ELF/live full bytes")
   if result["status"]=="RETAINED_RECEIPT":
    prior=wire_receipt_bytes.setdefault(original["request_id"],result["receipt_utf8"].encode());need(prior==result["receipt_utf8"].encode(),"same retained wire receipt changed")
   receipt_results.append({"request_id":original["request_id"],"child_pid":original["child"]["pid"],"version":v,"final":final,"native":bound})
   if original["request_id"] not in seen:
    seen.add(original["request_id"])
    altered=bytearray(images[v]);altered[final["payload_file_offset"]]^=1
    try:validate_final_payload(bytes(altered),objects[v],original["child"])
    except ValueError:negative+=1
    else:raise ValueError("changed final business byte accepted")
    wrong=copy.deepcopy(original["child"]);wrong["entry_address"]+=4
    try:validate_final_payload(images[v],objects[v],wrong)
    except ValueError:negative+=1
    else:raise ValueError("changed actual entry binding accepted")
 need(executed==["wifi_v8_20261203_2c4ada_v1","wifi_v9_20261203_2c4ada_v1"] and len(seen)==4,"exact two new executions and four distinct LAN-recovered identities")
 need(negative==8 and len(receipt_results)==9,"complete live byte observation inventory")
 report["wire_native_receipt_observations"]=receipt_results
 report["wire_negative_controls"]=negative
 # Independently bind every actual app-file receipt to the original and final state.
 commands={}
 for row in physical["commands"]:
  label=row["label"].split("-",1)[1];commands.setdefault(label,[]).append(row)
 def command_bytes(label):
  rows=commands[label];need(len(rows)==1,"unique selected original app-file command");row=rows[0];need(row["returncode"]==0 and row["timed_out"] is False,"original app-file command failed")
  item=row["stdout"];need(item["private"] is False,"only public app-file receipts")
  raw=members[item["path"]];need(pin(raw)=={k:item[k] for k in ("bytes","sha256")},"complete original app-file stdout")
  return raw
 initial_raw=command_bytes("initial-existing-state");final_raw=command_bytes("final-state")
 need(pin(initial_raw)==physical["original_state"] and pin(initial_raw)["sha256"]=="acb80691fab06c26f61e31a4d28a41f7e99e537fdddb93d9bd9df396a653ac0e","actual original four-request state")
 need(pin(final_raw)==physical["final_state"]["pin"] and pin(final_raw)["sha256"]=="ad47c921e1539a6b75b15b1c6112479085007a5b025e2eda5b466667c8baae4d","actual final six-request state")
 initial=strict(initial_raw);final_state=strict(final_raw)
 need(initial["version"]==8 and initial["generation"]==2 and len(initial["requests"])==4 and "pending" not in initial,"original durable state semantics")
 need(final_state["version"]==8 and final_state["generation"]==4 and len(final_state["requests"])==6 and "pending" not in final_state,"final durable state semantics")
 need(command_bytes("offline-state")==command_bytes("offline-cold-state"),"radio-off cold restart changed committed request state")
 original_ids=set(initial["requests"]);new_ids={"wifi_v8_20261203_2c4ada_v1","wifi_v9_20261203_2c4ada_v1"}
 need(set(final_state["requests"])==original_ids|new_ids and original_ids==set(physical["original_retained_receipts"]),"exact complete durable request inventory")
 file_receipt_results=[];file_receipts={}
 for request_id in sorted(original_ids|new_ids):
  if request_id in original_ids:
   raw=command_bytes("original-"+request_id)
   need(raw==command_bytes("final-original-"+request_id) and pin(raw)==physical["original_retained_receipts"][request_id],"historical native receipt byte-for-byte preserved")
   need(initial["requests"][request_id]==final_state["requests"][request_id],"historical request entry changed")
  else:raw=command_bytes("v8-original-receipt" if request_id.startswith("wifi_v8_") else "v9-original-receipt")
  execution=strict(raw);entry=final_state["requests"][request_id]
  need((execution["request_id"],execution["version"],execution["byte"],execution["size"])==(request_id,entry["version"],entry["byte"],entry["size"]),"exact retained request and original business input")
  need(entry["receipt_sha256"]==pin(raw)["sha256"],"state binds original native receipt")
  if request_id in new_ids:
   need((execution["version"],execution["byte"],execution["size"])==((8,255,1024) if request_id.startswith("wifi_v8_") else (9,65,119)),"new execution exact requested input")
  bound=client.verify_execution(execution,manifest,pin(manifest_raw));v=execution["version"]
  result=validate_final_payload(images[v],objects[v],execution["child"])
  need(result["actual_loaded_bytes_verified"] is True,"all six original native child full-byte reports")
  if request_id in wire_receipt_bytes:need(raw==wire_receipt_bytes[request_id],"authenticated wire retains exact original app-file bytes")
  file_receipts[request_id]=raw
  file_receipt_results.append({"request_id":request_id,"receipt":pin(raw),"child_pid":execution["child"]["pid"],"version":v,"final":result,"native":bound,"historical":request_id in original_ids})
  if request_id not in seen:
   seen.add(request_id)
   altered=bytearray(images[v]);altered[result["payload_file_offset"]]^=1
   try:validate_final_payload(bytes(altered),objects[v],execution["child"])
   except ValueError:negative+=1
   else:raise ValueError("changed historical final business byte accepted")
   wrong=copy.deepcopy(execution["child"]);wrong["entry_address"]+=4
   try:validate_final_payload(images[v],objects[v],wrong)
   except ValueError:negative+=1
   else:raise ValueError("changed historical actual entry binding accepted")
 need(len(file_receipt_results)==len(seen)==6 and negative==12,"all six receipts and twelve concrete refusal controls")
 for row in physical["exchanges"]:
  if row["label"]=="offline-old-request":continue
  x=strict(members["public/"+row["directory"]+"/report.json"]);result=x["response"]["result"]
  if result["status"]=="EXECUTED":need(result==strict(file_receipts[result["request_id"]]),"new authenticated result equals exact app-file receipt")
 report["all_six_app_file_receipts"]=file_receipt_results
 report["historical_receipts_unchanged"]=4
 report["all_eleven_input_pins_verified"]=True
 report["all_new_authenticated_results_match_original_receipts"]=True
 hmac_readback=strict(members["INDEPENDENT-HMAC-READBACK.json"])
 need(pin(members["INDEPENDENT-HMAC-READBACK.json"])==index["hmac_readback"] and hmac_readback["status"]=="PASS_COMPLETE_ORIGINAL_WIRE_AND_PRIVATE_CUSTODY" and hmac_readback["command_streams"]==212,"original-host HMAC custody report")
 for row in physical["commands"]:
  for stream in ("stdout","stderr"):
   item=row[stream]
   if item["private"]:continue
   need(pin(members[item["path"]])=={k:item[k] for k in ("bytes","sha256")},"complete exported original command bytes")
 need(subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(source),"status","--porcelain=v1","--untracked-files=no"],timeout=20)==b"","reader changed original source")
 report.update(status="PASS_INDEPENDENT_ORIGINAL_ELF_LIVE_BYTES_AND_PUBLIC_CUSTODY",archive=index["archive"],members=len(members),physical_report=pin(members["public/REPORT.json"]),native_receipt_observations=receipt_results,distinct_receipts=6,new_native_executions=2,negative_controls=negative,full_gzip_eof_crc=True,original_host_hmac_readback=index["hmac_readback"],source_unchanged=True,whole_delivery_qualified=False)
except Exception as e:
 import traceback
 report["error"]=type(e).__name__+": "+str(e);report["traceback"]=traceback.format_exc()
report["wall_ns"]=time.monotonic_ns()-started
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode();(root/"REPORT.json").write_bytes(raw)
print(json.dumps({"status":report["status"],"report":str(root/"REPORT.json"),"pin":pin(raw),"error":report.get("error"),"members":report.get("members"),"native_observations":len(report.get("native_receipt_observations",[])),"negative_controls":report.get("negative_controls"),"wall_ns":report["wall_ns"]},sort_keys=True))
raise SystemExit(0 if report["status"]=="PASS_INDEPENDENT_ORIGINAL_ELF_LIVE_BYTES_AND_PUBLIC_CUSTODY" else 1)
