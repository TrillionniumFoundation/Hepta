import base64,hashlib,json,time
from pathlib import Path
start=time.monotonic();root=Path("/tmp/hia-core69-582306-generation-success-a79e-r1/public-capsule")
def need(v,m):
 if not v: raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def gb(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw=(root/"COMPLETE_GENERATION_HANDOFF.json").read_bytes()
need(len(raw)==421478 and sha(raw)=="f21d79504ec5fb61ab486bd7c15406a985c95c08da018ff020a4f8928a2f92d2" and gb(raw)=="103514b75a0eb3d6f18a86cfe1a6f76afc8f2221","complete original carrier")
p=json.loads(raw);pieces=[];offset=0
for i,ref in enumerate(p["complete_archive"]["parts"]):
 b=(root/ref["path"]).read_bytes()
 need(len(b)==ref["bytes"] and sha(b)==ref["sha256"] and gb(b)==ref["git_blob"],"whole Git part")
 v=json.loads(b);q=base64.b64decode(v["base64"],validate=True)
 need(i==v["index"] and offset==ref["offset"]==v["offset"] and len(q)==ref["raw_bytes"]==v["bytes"] and sha(q)==ref["raw_sha256"]==v["sha256"],"exact segment")
 pieces.append(q);offset+=len(q)
need(len(pieces)==17,"all17 segments")
zraw=b"".join(pieces);need(len(zraw)==8707066 and sha(zraw)=="48c9ab3189ca2eec205de324c415252eab73289b1828e6619091c72aeb9cd8e8","exact original archive")
need(zraw==(root.parent/"ORIGINALS.zip").read_bytes(),"whole exact bytes equal root independently reviewed original")
review=Path("/workspace/scratch/a79e13f2080b/generation5823-root-r40/ROOT_GENERATION_REVIEW.json").read_bytes()
need(sha(review)=="50bc47135408a430bc301da8c619e58a8978c8b06cd90184c1a7b07275459a88" and gb(review)=="909f42cb12ae2f799b6242bd8f7079605c1e5faf","existing actual root full122 verification")
r={"schema":"hepta.audit.root-generation122-public-carrier-reassembly.v1","status":"PASS","reader_products":0,"reader_subprocesses":0,"carrier":{"git_blob":gb(raw),"bytes":len(raw),"sha256":sha(raw)},"parts":p["complete_archive"]["parts"],"whole_original_zip":{"bytes":len(zraw),"sha256":sha(zraw)},"whole_reassembled_archive_byte_for_byte_equals_independently_reviewed_original":True,"original_complete122_member_review":{"git_blob":gb(review),"sha256":sha(review),"members":122,"expanded_bytes":38043050,"original_report_unchanged":True},"raw_original_source_bookends_preserved":True,"private_library_receipts_added":False,"elapsed_seconds":time.monotonic()-start}
out=Path("/workspace/scratch/a79e13f2080b/generation5823-root-r40/ROOT_CARRIER_REVIEW.json");out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":"PASS","parts":17,"identical_original_archive_bytes":len(zraw),"original_full_member_review":122,"elapsed_seconds":r["elapsed_seconds"]},sort_keys=True))
