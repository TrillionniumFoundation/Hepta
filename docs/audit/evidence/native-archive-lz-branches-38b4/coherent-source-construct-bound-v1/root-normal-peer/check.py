from pathlib import Path
import binascii,gzip,hashlib,json,zipfile
ROOT=Path(__file__).resolve().parent
ORIGINAL=ROOT.parent/"native-continuation-001/after-prepare-normal61-original-001"
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
def check(raw,expected):
 p=pin(raw);assert all(p[k]==v for k,v in expected.items() if k in p);return p
def merkle(rows):
 root={}
 for row in rows:
  parts=row["path"].split("/");assert all(x not in ("",".","..") for x in parts)
  node=root
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node;node[parts[-1]]=(row["mode"],row["git_blob"])
 def encode(node):
  items=[]
  for name,value in node.items():
   if isinstance(value,dict):kind="40000";sha=encode(value);key=name.encode()+b"/"
   else:kind,sha=value;key=name.encode()
   items.append((key,kind.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  body=b"".join(v for _,v in sorted(items));return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
 return encode(root)
archive=(ORIGINAL/"ORIGINAL_ARTIFACT.zip").read_bytes()
ap=check(archive,dict(bytes=13275428,sha256="8c2ed4b400388619665ca93bf4b1a031c4549d325280916468581a5c399b693d"))
manifest=json.loads((ORIGINAL/"readback/ARTIFACT_MANIFEST.json").read_bytes())
assert manifest["run_id"]==49664052864 and manifest["job_id"]==152970173406 and manifest["artifact_id"]==16939965597
members={}
with zipfile.ZipFile(ORIGINAL/"ORIGINAL_ARTIFACT.zip") as z:
 for info in z.infolist():
  assert not info.is_dir() and info.filename not in members
  b=z.read(info);assert len(b)==info.file_size and binascii.crc32(b)&0xffffffff==info.CRC
  members[info.filename]=b
assert len(members)==343 and sum(map(len,members.values()))==51544387
assert set(members)=={r["path"] for r in manifest["members"]}
for r in manifest["members"]:check(members[r["path"]],r)
outer=json.loads(members["RESULT.json"])
assert outer["status"]=="PASS" and not outer["postflight_errors"]
assert outer["source_head"]=="27cf72205df9af0c740f13c1f54acc078ee2b0df"
assert outer["runner_unchanged"] and outer["authority_unchanged"]
assert outer["changed_sources"]==[] and outer["normal_preparation_calls"]==11
assert outer["source_control_actual_map_matches"] and not outer["source_control_tests_reexecuted"]
assert outer["native_contract_generated"] and outer["native_source_count"]==1913
assert outer["captured_inputs_before"]==outer["captured_inputs_after"]
maps=[]
for name,expected in (("SOURCE_BEFORE.json.gz",outer["source_before"]),("SOURCE_AFTER.json.gz",outer["source_after"]),("PRESEED_SOURCE_AFTER.json.gz",outer["preseed_source_after"])):
 raw=gzip.decompress(members[name]);check(raw,expected);rows=json.loads(raw)
 assert len(rows)==11344 and sum(r["bytes"] for r in rows)==722051693
 assert merkle(rows)=="21d6514982d9a055a45e321b7de81a98d41835b2";maps.append(rows)
assert maps[0]==maps[1]==maps[2]
assert gzip.decompress(members["PRESEED_PHYSICAL_BEFORE.json.gz"])==gzip.decompress(members["PRESEED_PHYSICAL_AFTER.json.gz"])
assert members["RUNNER_BEFORE.json"]==members["RUNNER_AFTER.json"]
fresh=json.loads(members["fresh-preseed/report.json"]);prepared=json.loads(members["preparation/report.json"])
assert fresh["passed"] and prepared["passed"] and prepared["base_commit"]==outer["source_head"]
assert len(fresh["invocations"])==61 and len(prepared["calls"])==11
for i,call in enumerate(fresh["invocations"]):
 assert call["returncode"]==0
 for suffix,key in (("stdin.bin","input"),("stdout.bin","stdout"),("stderr.bin","stderr")):
  check(members[f"fresh-preseed/calls/{i:03d}-{call['label']}.{suffix}"],call[key])
for call in prepared["calls"]:
 assert call["returncode"]==0
 for key in ("stdout","stderr"):check(members[f"preparation/{call['label']}.{key}"],call[key])
 owner=call["process_ownership"]
 assert owner["cleanup"]["complete"] and owner["cleanup"]["leader_reaped"] and owner["cleanup"]["observed_echild"]
 assert not owner["cleanup"]["deadline_exceeded"] and owner["cleanup"]["remaining_direct_children"]==[] and not owner["cleanup"]["errors"]
for call in outer["calls"]:
 assert call["returncode"]==0 and not call["timed_out"] and call["echild"] and call["leader_reaped"] and call["process_group_absent"] and call["waitpid"] is None
assert outer["limits"]==dict(kill_wait_seconds=3,original_contract_producer_seconds=30,original_module_seconds=120,original_native_preseed_invocation_seconds=30,outer_preparation_seconds=600,outer_preseed_seconds=600,term_wait_seconds=3)
assert prepared["phase_count"]==60 and prepared["source_count"]==1913 and prepared["source_bytes"]==350760204 and prepared["plan_regeneration_twice_exact"]
old_images=ROOT.parent/"current-budgeted-native-emission-001/images"
for name,member in (("assembly","fresh-preseed/bootstrap/hia-seed-assembly"),("projector","fresh-preseed/bootstrap/hia-seed-projector"),("backend","fresh-preseed/products/seed-cold-bulk-word.tool")):
 assert members[member]==(old_images/name).read_bytes()
summary=dict(schema="hepta.same-source-normal61-root-peer.v1",status="PASS",artifact_id=16939965597,artifact=ap,run_id=49664052864,job_id=152970173406,attempt=1,source=outer["source_head"],tree="21d6514982d9a055a45e321b7de81a98d41835b2",source_files=11344,source_bytes=722051693,all_members=343,expanded_bytes=51544387,source_changes=[],source_hash_maps_all_equal=True,source_merkle_independently_recomputed=True,source_physical_maps_exact=True,runner_before_after_exact=True,fresh_invocations=61,normal_prepare_calls=11,all_actual_call_streams_checked=True,normal_owner_seconds=[r["wall_seconds"] for r in outer["calls"]],outer_seconds=outer["wall_seconds"],current_three_seed_images_equal_compilation_inputs=True,whole_cold_qualified=False,whole_native_delivery_qualified=False,source_or_native_code_reexecuted=False)
(ROOT/"ROOT_REVIEW.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps(summary))

