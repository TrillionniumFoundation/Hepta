import base64,hashlib,io,json,struct,sys,termios,zipfile
from pathlib import PurePosixPath
flags=termios.tcgetattr(0);flags[3]&=~(termios.ECHO|termios.ICANON);termios.tcsetattr(0,termios.TCSANOW,flags)
print("READY",flush=True)
head=json.loads(sys.stdin.buffer.readline())
raw=base64.b64decode(sys.stdin.buffer.readline().strip(),validate=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(b):return {"bytes":len(b),"sha256":sha(b)}
cap=head["capsule"]
assert pin(raw)==cap["archive"]
assert hashlib.sha1(("blob "+str(len(raw))+"\\0").replace("\\0","\0").encode()+raw).hexdigest()=="8c95cc90af690b421fa917140af8f3ef7c0f718b"
data={}
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert len(z.infolist())==cap["members"]==194
 assert z.testzip() is None
 for m in z.infolist():
  name=PurePosixPath(m.filename)
  assert not name.is_absolute() and ".." not in name.parts and not m.is_dir() and m.filename not in data
  b=z.read(m)
  assert pin(b)==cap["files"][m.filename]
  data[m.filename]=b
assert set(data)==set(cap["files"]) and sum(map(len,data.values()))==cap["uncompressed_bytes"]==4434279
for path,expected in head["fixture_pins"].items():assert pin(data["source/"+path])==expected
assert data["SOURCE_BEFORE.json"]==data["SOURCE_AFTER.json"]
source=json.loads(data["SOURCE_BEFORE.json"]);assert len(source)==10992
result=json.loads(data["RESULT.json"]);qual=json.loads(data["qualification.json"])
assert result["passed"] is True and qual["passed"] is True and result["head"]==cap["source_head"]=="7e59285f92f4bb95f53f7fc2e26d3ed98dd2faf3"
assert result["consumer_owner"]["qualification_seconds"]==120 and result["consumer_owner"]["cleanup_seconds"]==3
assert result["consumer_owner"]["cleanup"]["complete"] and result["consumer_owner"]["cleanup"]["observed_echild"]
def text_section(b,kind):
 assert b[:7]==bytes((127,69,76,70,2,1,1))
 h=struct.unpack_from("<HHIQQQIHHHHHH",b,16)
 assert h[0]==kind and h[1]==62 and h[2]==1 and h[10]==64 and 0<h[11]<=128 and h[12]<h[11]
 assert h[5]+64*h[11]<=len(b)
 sections=[struct.unpack_from("<IIQQQQIIQQ",b,h[5]+i*64) for i in range(h[11])]
 names=sections[h[12]];assert names[4]+names[5]<=len(b)
 tab=b[names[4]:names[4]+names[5]];chosen=[]
 for row in sections:
  assert row[0]<len(tab)
  end=tab.find(b"\0",row[0]);assert end>=0
  if tab[row[0]:end]==b".text":chosen.append(row)
 assert len(chosen)==1
 row=chosen[0];assert row[1]==1 and row[2]&4 and not row[2]&1 and 0<row[5]<=1<<20 and row[4]+row[5]<=len(b)
 return b[row[4]:row[4]+row[5]]
programs=[]
patterns=(0,0xffffff00,0xffffffffffffff00,0x8080808080808000)
for name,profile in (("mixed","mixed"),("nested","mixed"),("payloadless","payloadless"),("six_return_slots","six"),("two_aliases_same_identity","mixed")):
 prefix="observations/"+name+"/"
 c=json.loads(data[prefix+"consumer.json"]);d=json.loads(data[prefix+"delivery.json"])
 obj=data[prefix+"subject.o"];shared=data[prefix+"subject.so"]
 ot=text_section(obj,1);st=text_section(shared,3)
 assert bytes.fromhex(c["loaded_text_before_hex"])==bytes.fromhex(c["loaded_text_after_hex"])==st
 assert c["text_bytes"]==len(st) and 0<=c["export_offset"]<len(st)
 assert c["passed"] and c["loaded_rx_before"] and c["loaded_rx_after"] and c["calls"]==1024
 assert pin(obj)==d["object"] and pin(shared)==d["linked_shared"] and pin(st)==d["text"]
 assert d["external_C_consumer"]["returncode"]==d["external_linker"]["returncode"]==0
 stdout=[b for path,b in data.items() if path.startswith("consumer-stdout/") and path.endswith("-"+name+"-consumer.stdout")]
 assert len(stdout)==1 and stdout[0]==data[prefix+"consumer.json"]
 assert pin(stdout[0])==d["external_C_consumer"]["stdout"]
 assert len(c["observations"])==1024 and c["all_input_soundness_proved"] is False
 for i,row in enumerate(c["observations"]):
  x=i%256
  assert row["low_u8"]==x and int(row["argument_u64"])==patterns[i//256]|x
  if profile=="mixed":
   tag=x%4
   want=5000 if tag==0 else (10000+x if tag==1 else 20000+257+x)
  elif profile=="payloadless":want=11 if x%2==0 else 29
  else:
   vals=[x,(x+1)%256,(x+3)%256,(x+7)%256,(x+15)%256]
   want=1000+sum(v*256**j for j,v in enumerate(vals))
  assert int(row["full_rax_u64"])==want and int(row["expected_u64"])==want
 programs.append({"name":name,"calls":1024,"object":pin(obj),"linked":pin(shared),"whole_loaded_text":pin(st),"object_text":pin(ot),"independent_integer_expected_match":True,"whole_rax_checked":True})
negative_expected={"same_layout_distinct_nominal_identity":"nominal","duplicate_variant":"nominal","duplicate_field_within_variant":"nominal","nonexhaustive_match":"nominal","unknown_variant":"nominal","wrong_payload_type":"nominal","stored_readbuf_payload":"nominal","stored_mutbuf_payload":"nominal","exported_payload_exposes_private_type":"types","enum_record_cycle":"types","unresolved_type_import":"types","generic_enum":"framing","enum_payload_occurrences_above_16":"framing"}
negative=[]
for name,stage in negative_expected.items():
 prefix="observations/"+name+"/";r=json.loads(data[prefix+"observation.json"])
 assert r["accepted"] is False and r["completed"] is False and r["native_stage_capture"]["failed_stage"]==stage
 assert not any(path.startswith(prefix) and path.endswith((".o",".so")) for path in data)
 for f,p in r["buffers"].items():assert pin(data[prefix+f])==p
 negative.append({"name":name,"stage":stage,"buffer_count":len(r["buffers"]),"original_acceptance":False})
report={"schema":"hepta.audit.root-enum-original-capsule-review.v1","status":"PASS","public_evidence_commit":"0c6f6d3d212b7d2a8b5fc1e6efb9adad35f0cce7","archive":pin(raw),"members":len(data),"uncompressed_bytes":sum(map(len,data.values())),"all_member_crc_size_sha256_checked":True,"source_map_rows":len(source),"source_maps_byte_identical":True,"source_map":pin(data["SOURCE_BEFORE.json"]),"original_consumer_source":cap["source_head"],"original_cold_source":cap["native_cold_source_head"],"programs":programs,"full_rax_observations":sum(p["calls"] for p in programs),"negative_cases":negative,"native_code_executed_by_this_review":False,"binary_loaded_by_this_review":False,"original_sources_currently_read_on_target":False,"whole_language_soundness_proved":False,"whole_native_delivery_qualified":False}
print(json.dumps(report,sort_keys=True),flush=True)
