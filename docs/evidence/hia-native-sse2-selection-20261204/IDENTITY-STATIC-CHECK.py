import ast,difflib,hashlib,json,pathlib,re
root=pathlib.Path("/workspace/scratch/b1359c98bba6/hia-simd-selector-source-v2")
base=(root/"evidence/ORIGINAL-NATIVE-AUTHOR-WORKFLOW.yml").read_text()
actual=(root/".github/workflows/hia-sse2-native-source-authoring.yml").read_text()
profile=json.loads((root/"docs/evidence/hia-native-sse2-selection-20261204/IDENTITY-AUTHORING-PROFILE.json").read_text())
def snippets(text):
 result=[]
 lines=text.splitlines()
 index=0
 while index<len(lines):
  if "python -I -B - <<'PY'" in lines[index]:
   start=index+1
   index=start
   while index<len(lines) and lines[index]!="          PY":
    index+=1
   assert index<len(lines)
   code="\n".join(line[10:] if line.startswith("          ") else line for line in lines[start:index])+"\n"
   ast.parse(code)
   result.append(code)
  index+=1
 return result
old,new=snippets(base),snippets(actual)
assert len(old)==len(new)==4
assert all(old[i]==new[i] for i in (0,1,3))
for literal in (
 "timeout-minutes: 20",
 "python -I -B tools/hia_native_cold_preseed.py",
 "python -I -B tools/hia_native_cold_prepare.py",
 "assert seeds['passed'] and len(seeds['sources']) == 14 and len(seeds['invocations']) == 53",
 "prep['phase_count'] == 60 and prep['qualification_nodes'] == 479882",
 "assert expected == after, 'native contract metadata or original acceptance changed'",
 "assert changed_contract_inputs == set(native_patch) | (expected_native_changes - {contract_name})",
 "assert set(status.splitlines()) == {' M ' + name for name in modified}, status",
 "assert prep['whole_cold_qualified'] is False and prep['whole_native_delivery_qualified'] is False",
):
 assert literal in base and literal in actual,literal
assert actual.count("--authority-profile common-1898")==1
assert "prep['source_count'] == 1898" in actual
assert "len(new_files) == len(old_files) == 1897" in actual
assert "1882" not in actual and "1881" not in actual and "# F8" not in actual
assert profile["source_authority"]["paths"]==1898 and profile["original_contract"]["files"]==1897
assert len(profile["native_source_delta"])==11
parsed=ast.parse(new[2])
values={}
for node in parsed.body:
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ("native_patch","original_inputs","allowed_native_changes","companion_outputs"):
  values[node.targets[0].id]=ast.literal_eval(node.value)
assert values["native_patch"]=={x["path"]:{k:x[k] for k in ("bytes","sha256")} for x in profile["native_source_delta"]}
assert values["original_inputs"]=={x["path"]:x["old_sha256"] for x in profile["native_source_delta"]}
oldParsed=ast.parse(old[2])
for node in oldParsed.body:
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ("allowed_native_changes","companion_outputs"):
  assert ast.literal_eval(node.value)==values[node.targets[0].id],node.targets[0].id
rows=[]
for path in ([".github/workflows/hia-sse2-native-source-authoring.yml","docs/evidence/hia-native-sse2-selection-20261204/IDENTITY-AUTHORING-PROFILE.json","docs/evidence/hia-native-sse2-selection-20261204/IDENTITY-AUTHORING.md"]):
 raw=(root/path).read_bytes()
 rows.append({"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()})
patch="".join(difflib.unified_diff(base.splitlines(True),actual.splitlines(True),fromfile="original/672b769afd38562772b802dd325ca6db15d8962b",tofile="candidate/hia-sse2-native-source-authoring.yml"))
(root/"evidence/SSE2-IDENTITY-WORKFLOW.patch").write_text(patch)
record={"schema":"hepta.hia.sse2-native-source-identity-static-review.v1","scope":"complete YAML Python-block ASTs, exact command and acceptance-boundary comparison; no author/native/provider execution","passed":True,"python_blocks":len(new),"unchanged_root_trace_outcome_blocks":[0,1,3],"unchanged_original_preseed_and_preparation_commands":True,"unchanged_derived_output_allowlist":True,"native_path_count":1898,"exact_changed_native_inputs":11,"whole_qualification_granted":False,"files":rows,"workflow_patch_sha256":hashlib.sha256(patch.encode()).hexdigest()}
(root/"evidence/SSE2-IDENTITY-STATIC.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
print(json.dumps(record,sort_keys=True))
