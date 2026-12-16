"""Pure stdlib static comparison; no project imports or observer execution."""
from pathlib import Path
import ast, difflib, hashlib, json
R=Path(__file__).resolve().parent
old=(R/"before/observe_native_prepare.py").read_bytes()
new=(R/"draft/observe_native_prepare.py").read_bytes()
ow=(R/"before/workflow.yml").read_bytes()
nw=(R/"draft/.github/workflows/hia-current-core-pipeline-native-prepare.yml").read_bytes()
edits=json.loads((R/"EDITS.json").read_bytes())
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
for before,after,rows in ((old,new,edits["observer"]),(ow,nw,edits["workflow"])):
    inverse=after.decode()
    for row in reversed(rows):
        assert inverse.count(row["after"])==row["count"],row["label"]
        inverse=inverse.replace(row["after"],row["before"])
    assert inverse.encode()==before
    forward=before.decode()
    for row in rows:
        assert forward.count(row["before"])==row["count"],row["label"]
        forward=forward.replace(row["before"],row["after"])
    assert forward.encode()==after
def segments(raw):
    text=raw.decode();tree=ast.parse(text);lines=text.splitlines(keepends=True)
    return tree,{n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in tree.body
        if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
ot,of=segments(old);nt,nf=segments(new)
assert of.keys()==nf.keys()
changed=sorted(n for n in of if of[n]!=nf[n]);assert changed==["capture"],changed
marker=b"    begin, timed = time.monotonic(), False\n"
assert old.count(marker)==new.count(marker)==1
owner=old[old.index(marker):old.index(marker)+1347]
assert owner==new[new.index(marker):new.index(marker)+1347]
assert pin(owner)["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
tail=b"\nfinally:\n    post_errors = []"
finally_raw=old[old.index(tail):]
assert finally_raw==new[new.index(tail):] and len(finally_raw)==5276
def assignments(tree):
    return {n.targets[0].id:ast.dump(n.value,include_attributes=False) for n in tree.body
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
a,b=assignments(ot),assignments(nt)
changed_bindings=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
assert changed_bindings==sorted(("CORE_PIPELINE_PROFILE","HEAD","SOURCE_COUNT","SOURCE_BYTES",
    "TREE","NATIVE_AUTHORITY_PIN","NATIVE_AUTHORITY_COUNT","RUNNER_BRANCH","RUNNER_FILES",
    "report","source_physical_before")),changed_bindings
diff="".join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
    fromfile="before/observe_native_prepare.py",tofile="after/observe_native_prepare.py"))
diff+="".join(difflib.unified_diff(ow.decode().splitlines(True),nw.decode().splitlines(True),
    fromfile="before/workflow.yml",tofile="after/workflow.yml"))
(R/"SOURCE.diff").write_text(diff)
result=dict(schema="hepta.audit.pipeline1918-normal-runner-static.v1",status="STATIC_PASS",
    source="b8540852a833cd58e93c5fd4db3c728eccc49931",
    source_tree="b66e053de108cc092bd339b97bf634b6aacbad13",
    observer_before=pin(old),observer_after=pin(new),workflow_before=pin(ow),workflow_after=pin(nw),
    whole_forward_inverse=True,changed_functions=changed,
    other_functions_byte_identical=sorted(set(of)-set(changed)),changed_bindings=changed_bindings,
    owner=pin(owner),finally_body=pin(finally_raw),diff=pin(diff.encode()),
    original1917_full_cross_stage_physical_map_claimed=False,
    project_imports=False,native_executed=False,normal11_executed=False,runner_activated=False)
(R/"STATIC.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(dict(status=result["status"],functions=len(of),changed=changed,diff=result["diff"])))
