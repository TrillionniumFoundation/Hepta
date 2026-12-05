from __future__ import annotations
import ast, difflib, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXPECTED={
 "reader-old.py":"9f2f7106003eef5976970875729062581e1a4f86",
 "reader-v4.py":"977d72661feb34274a4164263949154bd6b3028d",
 "provider-v3.py":"8975d0b575488be44cc103fcdc2b6375437b4dba",
 "provider-v4.py":"977527379e9204fd3f8c803a38fd17c0f11bc9f2",
}
def observe():
 result={}
 for name,blob in EXPECTED.items():
  p=ROOT/name; a=p.stat(); raw=p.read_bytes(); b=p.stat()
  stamp=lambda s:[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
  assert stamp(a)==stamp(b)
  actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  assert actual==blob
  result[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":actual,"physical":stamp(b),"raw":raw}
 return result
def definitions(raw):
 text=raw.decode(); tree=ast.parse(text)
 out={}
 for node in tree.body:
  if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
   out[node.name]=ast.get_source_segment(text,node)
   if isinstance(node,ast.ClassDef):
    for child in node.body:
     if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef)):
      out[node.name+"."+child.name]=ast.get_source_segment(text,child)
 return out
before=observe()
old,new=(definitions(before[name]["raw"]) for name in ("reader-old.py","reader-v4.py"))
added=sorted(set(new)-set(old)); changed=sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])
assert added==["post_configuration_readback"] and changed==["read_completed_attempt", "validate_selection"]
assert set(old)<=set(new)
pold,pnew=(definitions(before[name]["raw"]) for name in ("provider-v3.py","provider-v4.py"))
pchanged=sorted(k for k in pold.keys()&pnew.keys() if pold[k]!=pnew[k])
assert set(pold)==set(pnew)
assert len(pchanged)==2 and any(x.endswith(".invoke") for x in pchanged)
after=observe(); assert before==after
relations=[]
for a,b in (("reader-old.py","reader-v4.py"),("provider-v3.py","provider-v4.py")):
 left,right=before[a]["raw"].decode(),before[b]["raw"].decode()
 edits=[]
 for op,i,j,k,l in difflib.SequenceMatcher(None,left.splitlines(keepends=True),right.splitlines(keepends=True),autojunk=False).get_opcodes():
  if op!="equal":
   old_text="".join(left.splitlines(keepends=True)[i:j]); new_text="".join(right.splitlines(keepends=True)[k:l])
   edits.append({"before":old_text,"after":new_text,"before_line_interval":[i,j],"after_line_interval":[k,l]})
 old_lines=left.splitlines(keepends=True); new_lines=right.splitlines(keepends=True)
 forward=old_lines[:]
 for e in reversed(edits): forward[e["before_line_interval"][0]:e["before_line_interval"][1]]=e["after"].splitlines(keepends=True)
 inverse=new_lines[:]
 for e in reversed(edits): inverse[e["after_line_interval"][0]:e["after_line_interval"][1]]=e["before"].splitlines(keepends=True)
 assert "".join(forward)==right and "".join(inverse)==left
 relations.append({"original":a,"current":b,"complete_forward_equal":True,"complete_inverse_equal":True,"edits":edits})
report={"schema":"hepta.maintenance-app-server-v4-independent-source-review.v1",
 "result":"NO_BLOCKING_SOURCE_FINDING_IN_REVIEWED_RELATION",
 "source_pins":{k:{j:v[j] for j in ("bytes","sha256","git_blob")} for k,v in before.items()},
 "whole_source_bytes_and_physical_before_after_equal":True,
 "reader_added":added,"reader_changed":changed,
 "prior_review_observer_failure":{"reason":"The first AST observation expected one changed reader definition and correctly stopped when validate_selection was also changed. The observed additional change requires the explicit v2 evidence_layout. No product module was imported or executed; the original failed review script and output are retained."},
 "reader_other_definitions_whole_source_unchanged":sorted(k for k in old if k not in changed),
 "provider_changed_definitions":pchanged,
 "reviewed_relationships":[
  "The producer samples the final wrapper endpoint after its complete source, executable, seed, configuration and private-suffix readbacks. Both process.wall_ns and total_observed_wall_ns receive that one elapsed value.",
  "The reader requires exact integer wall fields, total==process.wall, final endpoint>=actual original owner cleanup, and invocation_deadline=min(original cell deadline, invocation_start+original remaining). It computes within from that same final endpoint, remaining elapsed and actual inclusive model token count.",
  "A fully settled over-deadline or over-token attempt is accepted only as provider_status failed with within false. Its complete original six-counter updates, charge and denominator remain retained; no count is zeroed or changed to an unknown charge merely for exceeding budget.",
  "Owner request, actual driver argv, original source identity, request bytes, cleanup/ECHILD and lifecycle endpoints remain the original reader logic. Seven writes and the single turn request remain completely bound; a partial write cannot settle.",
  "The new private suffix is read completely at mode0600, with whole SHA and all nine physical fields checked against the producer capture, then added to the same terminal full-byte physical re-read.",
  "Only actual suffix lines after the validated configuration boundary are replayed through the captured Conversation. It must generate exactly the original turn request and produce exactly the entire retained protocol result, including original answer, warning, usage and terminal state.",
  "The explicit v2 selection requires the named private-post-configuration-wire-v1 evidence_layout; the prior selection schema cannot be silently granted the new raw-suffix claim.",
  "The four excluded initial response contents are explicitly not reconstructed; only their original pins and validated source/owner projection are relied on. This independent source review does not turn those pins into a raw full-stream claim.",
  "Missing usage, nonterminal effects, invalid source/custody or malformed original evidence still raise UnsettledProvider and do not gain parent or task authority."
 ],
 "evidence_read":{"producer_controls_result_git_blob":"f2d8dcf074f558eab27ad0062d3d678cc2a90436",
  "observed_old":{"tests":1,"failures":1},"observed_new":{"tests":9,"failures":0,"errors":0,"skipped":0},
  "producer_result_read_only":True,"controls_reexecuted_by_reviewer":False,
  "reader_43_controls_reported_by_author_not_reexecuted_or_independently_raw_joined":True},
 "scope":{"original_source_only_review":True,"product_modules_imported":False,"native_executions":0,"model_requests":0,"parent_qualified":False,"cell_qualified":False,"authentication_qualified":False},
 "relations":relations}
raw=(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
p=ROOT/"INDEPENDENT-REVIEW.json"
with p.open("xb") as f:f.write(raw)
print(json.dumps({"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"reader_unchanged_definitions":len(report["reader_other_definitions_whole_source_unchanged"]),"provider_changed":pchanged}))
