from pathlib import Path
from hashlib import sha1, sha256
import ast
import json

ROOT = Path("/tmp/root-current-base-normal11-38b4-observer")
RUN = Path("/tmp/root-current-base-normal11-38b4-attempt003")
OUT = Path("/tmp/hepta-native-continuation-38b4/normal11-metadata-peer-001")
OUT.mkdir(parents=True, exist_ok=True)

def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest(),
                git_blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())

old_raw=(ROOT/"observe_prepare_unbound.py").read_bytes()
new_raw=(ROOT/"observe_prepare_metadata_unbound.py").read_bytes()
old,new=old_raw.decode(),new_raw.decode()
tree=ast.parse(new)
assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="RETAINED_METADATA_REWRITES" for t in n.targets))
names=ast.literal_eval(assignment.value)
expected=("docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json",
"examples/hia_bootstrap/cold_plans/base.json",
"examples/hia_bootstrap/cold_plans/modified-exports.json",
"examples/hia_bootstrap/cold_plans/original-exports.json",
"examples/hia_bootstrap/cold_plans/reference-core.json",
"examples/hia_bootstrap/cold_plans/reference-exports.json",
"examples/hia_bootstrap/cold_plans/reference-names.json")
assert names==expected
lines=new.splitlines(keepends=True)
constant="".join(lines[assignment.lineno-3:assignment.end_lineno])
assert constant.startswith("# The unchanged normal authors rewrite these seven development records.\n")
assert new.count(constant)==1
restored=new.replace(constant,"")
assert restored.count("/tmp/root-current-base-normal11-38b4-attempt004")==1
restored=restored.replace("/tmp/root-current-base-normal11-38b4-attempt004",
                          "/tmp/root-current-base-normal11-38b4-attempt003")
start=restored.index("        metadata_rewrites_exact = before is not None\n")
end=restored.index('        report["actual_changes_match_normal_preparation_report"]',start)
removed=restored[start:end]
restored=restored[:start]+'        report["all_source_changes_within_native_authority_or_plan_metadata"] = set(physical_changes) <= allowed\n'+restored[end:]
assert restored==old
old_defs={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
new_defs={n.name:ast.get_source_segment(new,n) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
helpers=[n for n in old_defs if n!="main"]
assert len(helpers)==5 and all(old_defs[n]==new_defs[n] for n in helpers)
for literal in ('qualification_seconds=180, cleanup_seconds=3',
                'set(changes) <= allowed',
                'set(physical_changes) <= allowed | set(RETAINED_METADATA_REWRITES)',
                'and metadata_rewrites_exact'):
    assert literal in new
before_raw=(RUN/"SOURCE_BEFORE.json").read_bytes()
after_raw=(RUN/"SOURCE_AFTER.json").read_bytes()
before=json.loads(before_raw); after=json.loads(after_raw)
assert not before["errors"] and not after["errors"]
assert set(before["files"])==set(after["files"])
rows=[]
for name in names:
    matches=[p for p in before["files"] if p.endswith("/"+name)]
    assert len(matches)==1
    path=matches[0]; a=before["files"][path]; b=after["files"][path]
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    ap={k:v for k,v in a["physical"].items() if k not in ("st_mtime_ns","st_ctime_ns")}
    bp={k:v for k,v in b["physical"].items() if k not in ("st_mtime_ns","st_ctime_ns")}
    assert ap==bp
    changes=[k for k in a["physical"] if a["physical"][k]!=b["physical"][k]]
    assert set(changes)<= {"st_mtime_ns","st_ctime_ns"}
    rows.append(dict(path=name, before=a, after=b, changed_physical_fields=changes))
prior=json.loads((RUN/"RESULT.json").read_bytes())
assert prior["passed"] is False
report=dict(status="STATIC_PEER_GO_UNBOUND_OBSERVER_ONLY",
 original=pin(old_raw),successor=pin(new_raw),whole_inverse_exact=True,
 declared_metadata=list(names),complete_unchanged_helpers=helpers,
 original_source_map_files=len(before["files"]),
 original_source_before=pin(before_raw),original_source_after=pin(after_raw),
 actual_original_rows=rows,
 all_seven_full_bytes_and_other_physical_fields_equal=True,
 byte_changes_still_limited_to_original_authority_and_two_plan_metadata=True,
 owner_seconds=180,cleanup_seconds=3,
 original_attempt003_still_failed=True,
 project_imported=False,new_project_calls=0,native_executed=False)
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
(OUT/"PEER.json").write_bytes(raw)
print(json.dumps(dict(status=report["status"],source_files=len(before["files"]),
 successor=report["successor"],peer=pin(raw),output=str(OUT/"PEER.json"))))
