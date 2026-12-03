from pathlib import Path
import os,json,hashlib,hmac,struct,tarfile,gzip,time,types,stat
os.umask(0o077);started=time.monotonic_ns()
root=Path("/home/qq/HeptaRuntimeTasks/hia-android-wifi-recovery-20261203-2c4ada-v1")
attempt=root/"attempt-v1";public=attempt/"public";private=attempt/"private"
export=root/"export-v1";export.mkdir(mode=0o700)
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def need(v,m):
 if not v:raise ValueError(m)
def strict(b):
 def pairs(items):
  d={}
  for k,v in items:need(k not in d,"duplicate JSON");d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def save(path,v):
 b=(json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
 with path.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return pin(b)
r={"schema":"hepta.android.wifi-independent-wire-custody.v1","status":"HOLD","private_key_exported":False,"device_reexecuted":False,"whole_delivery_qualified":False}
try:
 raw=(public/"REPORT.json").read_bytes();need(pin(raw)["sha256"]=="1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7","original report pin");report=strict(raw)
 need(report["status"]=="PASS_PHYSICAL_ANDROID_WIFI_COLD_RECOVERY" and not report["cleanup_errors"],"original physical terminal scope")
 session=strict((private/"session-original.json").read_bytes());key=bytes.fromhex(session["key_hex"]);sid=session["session"]
 original_client=(public/"inputs/hia_android_lan_client.py").read_bytes()
 need(pin(original_client)["sha256"]=="b4f18b5c73771015724f738fa87fda76283fa1fa6ffb74e75dac283d9c4dc5cc","original client pin")
 client=types.ModuleType("frozen_readback_client");client.__file__=str(public/"inputs/hia_android_lan_client.py");exec(compile(original_client,client.__file__,"exec"),client.__dict__)
 manifest_raw=(public/"inputs/android-manifest.json").read_bytes();manifest=strict(manifest_raw);manifest_pin=pin(manifest_raw)
 command_streams=0;private_streams=0;session_records=0;events=None;device_serial=None;leaks=[session["key_hex"].encode()]
 for row in report["commands"]:
  need(row["timed_out"] is False,"original observer command timeout")
  for stream in ("stdout","stderr"):
   item=row[stream];p=attempt/item["path"];need(p.resolve().is_relative_to(attempt.resolve()),"closed captured path")
   b=p.read_bytes();need(pin(b)=={k:item[k] for k in ("bytes","sha256")},"complete original stream changed")
   command_streams+=1;private_streams+=item["private"]
   if stream=="stdout" and item["private"] and "session" in row["label"] and b.startswith(b"{"):
    v=strict(b)
    if v.get("schema")=="hepta.hia.android-lan-private.v1":
     leaks.append(v["key_hex"].encode())
     if v["session"]==sid:
      for name in ("key_hex","address","port","bundle_sha256","boot_count","started_elapsed_ns","deadline_elapsed_ns"):need(v[name]==session[name],"session/key/deadline changed")
      session_records+=1
   if row["label"].endswith("complete-server-events") and stream=="stdout":events=strict(b);need(pin(b)==report["connection_inventory"]["events"],"original socket event pin")
 devices=(private/"usb-devices.stdout").read_text().splitlines()[1:]
 for line in devices:
  words=line.split()
  if words and hashlib.sha256(words[0].encode()).hexdigest()==report["device"]["serial_sha256"]:device_serial=words[0];leaks.append(words[0].encode())
 need(device_serial is not None,"original private USB identity")
 for name in ("network-identity-before.json","network-identity-after.json"):
  v=strict((private/name).read_bytes())
  for field in ("SSID","BSSID"):leaks.extend([v[field].encode(),v[field].strip('"').encode()])
 need(strict((private/"network-identity-before.json").read_bytes())==strict((private/"network-identity-after.json").read_bytes()),"original network identity changed")
 need(events is not None and len(events)==19,"complete original server event inventory")
 wires=[];native=[];receipts={}
 for row in report["exchanges"]:
  d=public/row["directory"];exchange_raw=(d/"report.json").read_bytes();need(pin(exchange_raw)==row["report"],"exchange report changed")
  x=strict(exchange_raw);seq=row["sequence"];payload=("\t".join([sid,str(seq),*row["command"]])+"\n").encode("ascii");frame=(d/"request.frame").read_bytes()
  need(frame[:8]==b"HIADLAN1" and struct.unpack(">I",frame[8:12])[0]==len(payload) and frame[12:-32]==payload,"entire canonical request")
  need(hmac.compare_digest(frame[-32:],hmac.digest(key,b"hepta.hia.android-lan.request.v1\0"+frame[:-32],"sha256")),"original request MAC")
  stream=(d/"response-stream.bin").read_bytes();need(pin(stream)==x["received_stream"],"complete captured response stream")
  need(pin(frame)==x["request_frame"] and pin(payload)==x["request"],"request complete capture pins")
  if row["label"]=="offline-old-request":
   need(x["status"]=="FAIL" and not stream and "accepted" not in x and "actual_peer" not in x,"offline refusal without acceptance")
   need(not any(e.get("sequence")==seq for e in events),"offline request reached server")
   wires.append({"sequence":seq,"offline":True,"request":pin(frame),"response":pin(stream)});continue
  parsed=[];offset=0
  for name in ("accepted.frame","result.frame"):
   b=(d/name).read_bytes();need(len(b)>=44 and b[:8]==b"HIADLAR1","response frame magic")
   n=struct.unpack(">I",b[8:12])[0];need(0<n<=4<<20 and len(b)==n+44,"complete bounded frame")
   need(hmac.compare_digest(b[-32:],hmac.digest(key,b"hepta.hia.android-lan.response.v1\0"+b[:-32],"sha256")),"original response MAC")
   value=strict(b[12:-32]);need(value["schema"]=="hepta.hia.android-lan-response.v1" and value["session"]==sid and value["sequence"]==seq and value["request_sha256"]==pin(payload)["sha256"],"response authority")
   need(stream[offset:offset+len(b)]==b,"exact original frame stream");offset+=len(b);parsed.append(value)
  need(offset==len(stream) and x["stream_eof_observed"] is True and parsed==[x["accepted"],x["response"]],"complete original response through EOF")
  need(parsed[0]["phase"]=="TRANSPORT_ACCEPTED" and parsed[1]["phase"]=="RESULT","authenticated phases")
  matches=[e for e in events if e.get("sequence")==seq];need(len(matches)==1,"unique actual socket")
  e=matches[0];need([e["local_address"],e["local_port"]]==x["actual_peer"] and [e["peer_address"],e["peer_port"]]==x["actual_local"],"exact endpoint tuple")
  need(e["within_connection_deadline"] is True and e["elapsed_ns"]<=8000000000 and e["response_delivery_claimed"] is False,"original server custody")
  result=parsed[1]["result"]
  if result["status"]=="EXECUTED":
   need(row["command"][0]=="run" and (result["request_id"],result["byte"],result["size"])==(row["command"][1],int(row["command"][2]),int(row["command"][3])),"exact native input")
   native.append(client.verify_execution(result,manifest,manifest_pin));receipts[result["request_id"]]=result
  if result["status"]=="RETAINED_RECEIPT":
   b=result["receipt_utf8"].encode();need(pin(b)=={"bytes":result["receipt_bytes"],"sha256":result["receipt_sha256"]},"entire retained receipt")
   v=strict(b);need(v["request_id"]==row["command"][1]==result["request_id"],"retained identity")
   client.verify_execution(v,manifest,manifest_pin);receipts[v["request_id"]]=v
  wires.append({"sequence":seq,"request":pin(frame),"response":pin(stream),"result_status":result["status"]})
 need(len(wires)==20 and len(native)==2 and [x["version"] for x in native]==[8,9],"actual complete wire/native scope")
 need(report["radio_disable_to_enable_ns"]==11057940947 and report["cold_process"]["old_pid"]!=report["cold_process"]["new_pid"],"original radio/cold observations")
 r.update(status="PASS_COMPLETE_ORIGINAL_WIRE_AND_PRIVATE_CUSTODY",original_report=pin(raw),command_streams=command_streams,private_streams=private_streams,session_records=session_records,exchanges=wires,native_executions=native,complete_receipts=len(receipts),server_events=19)
 r["wall_ns"]=time.monotonic_ns()-started
 report_pin=save(export/"INDEPENDENT-HMAC-READBACK.json",r)
 files={}
 for p in sorted(public.rglob("*")):
  if p.is_file():files["public/"+p.relative_to(public).as_posix()]=p
 for p in sorted((root/"source").rglob("*")):
  if p.is_file():files["observer/"+p.relative_to(root/"source").as_posix()]=p
 for name in ("PREPARATION.json","guard-controls.stdout","guard-controls.stderr"):files["preparation/"+name]=root/name
 files["INDEPENDENT-HMAC-READBACK.json"]=export/"INDEPENDENT-HMAC-READBACK.json"
 inventory=[]
 for name,p in files.items():
  b=p.read_bytes();need(not p.is_symlink() and p.stat().st_nlink==1,"ordinary owned archive member")
  need(not any(secret and secret in b for secret in leaks),"private authority leaked into public member "+name)
  inventory.append({"path":name,**pin(b)})
 archive=export/"android-wifi-originals.tar.gz"
 with tarfile.open(archive,"x:gz",compresslevel=6) as tar:
  for name,p in files.items():tar.add(p,arcname=name,recursive=False)
 expected={x["path"]:x for x in inventory};seen=set()
 with tarfile.open(archive,"r|gz") as tar:
  for member in tar:
   need(member.isfile() and member.name in expected and member.name not in seen,"closed archive");seen.add(member.name);b=tar.extractfile(member).read();need(pin(b)=={k:expected[member.name][k] for k in ("bytes","sha256")},"archive original bytes differ")
 need(seen==set(expected),"full archive inventory")
 with gzip.open(archive,"rb") as stream:
  while stream.read(1<<20):pass
 raw=archive.read_bytes();meta={"schema":"hepta.android.wifi-original-archive.v1","status":"PASS","archive":{"path":str(archive),**pin(raw),"git_blob_sha1":hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()},"members":inventory,"public_original_report_sha256":"1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7","private_authority_not_exported":True,"all_original_member_bytes_read":True,"gzip_eof_crc":True,"hmac_readback":report_pin}
 meta_pin=save(export/"INDEX.json",meta)
 print(json.dumps({"status":"PASS_PRIVATE_HMAC_AND_COMPLETE_PUBLIC_ARCHIVE","archive":meta["archive"],"members":len(inventory),"index":meta_pin,"hmac_readback":report_pin,"command_streams":command_streams,"session_records":session_records,"wall_ns":time.monotonic_ns()-started},sort_keys=True))
except Exception as e:
 import traceback
 failure={"status":"HOLD","error":type(e).__name__+": "+str(e),"traceback":traceback.format_exc(),"device_reexecuted":False}
 save(export/"FAILURE.json",failure);print(json.dumps(failure,sort_keys=True));raise
