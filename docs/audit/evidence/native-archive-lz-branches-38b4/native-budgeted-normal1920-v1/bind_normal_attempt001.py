"""Create the reviewed normal11 successor using only fixed source and data bindings."""
from pathlib import Path
import ast, difflib, hashlib, json, pprint, zipfile
HERE=Path(__file__).resolve().parent
ORIGINAL=HERE/"originals"
OUT=HERE/"bound"
SOURCE=Path("/tmp/hia-unified-native-core-pipeline-001/source")
PREFIX="docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/"
BRANCH="audit/hia-native-budgeted-core-normal1920-retained-38b4-v1"
WORKFLOW=".github/workflows/hia-native-budgeted-core-normal1920.yml"
HEAD="5cb6a81861295e3a7072ead12993a7e5093e3cf5"
TREE="83b1084186303481405f5182adc04f62ae8af76c"
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def functions(raw):
 text=raw.decode();lines=text.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
def main():
 assert not OUT.exists()
 OUT.mkdir(mode=0o700)
 original=(ORIGINAL/"observe_original_normal.py").read_bytes()
 workflow=(ORIGINAL/"workflow_original_normal.yml").read_bytes()
 assert pin(original)["git_blob"]=="f7c4f03ba5056505bbec27d8136223263d42031d"
 assert pin(workflow)["git_blob"]=="9fde22f9f62fa452e5d9a7ab13a22beb0bad9cdf"
 original_ast=ast.parse(original);source=original.decode();edits=[]
 def replace(old,new,count=1):
  nonlocal source
  assert old!=new and source.count(old)==count,(old[:100],source.count(old),count)
  source=source.replace(old,new);edits.append({"old":old,"new":new,"occurrences":count})
 def bind(name,value):
  node=next(n for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
  lines=source.splitlines(keepends=True)
  old="".join(lines[node.lineno-1:node.end_lineno]).rstrip("\n")
  replace(old,name+" = "+pprint.pformat(value,width=110,sort_dicts=False))
 manifest_raw=(ORIGINAL/"ARTIFACT_MANIFEST.json").read_bytes();manifest=json.loads(manifest_raw)
 parts=json.loads((ORIGINAL/"PARTS_PUBLIC.json").read_bytes())
 artifact=parts["archive"]
 with zipfile.ZipFile(ORIGINAL/"ORIGINALS.zip") as z:
  report_raw=z.read("fresh-preseed/report.json")
  prior=json.loads(report_raw)
 archive_raw=(ORIGINAL/"ORIGINALS.zip").read_bytes()
 assert pin(archive_raw)==artifact
 at=0
 for part in parts["parts"]:
  raw=archive_raw[at:at+part["bytes"]];assert pin(raw)=={k:part[k] for k in pin(raw)};at+=len(raw)
 assert at==len(archive_raw)
 retained={"commit":"4b934c1e400d4e7561d0cff6ba1c7bb64623843b","artifact":artifact,
  "manifest":{"path":PREFIX+"ARTIFACT_MANIFEST.json",**pin(manifest_raw)},
  "parts":[{k:p[k] for k in ("path","bytes","git_blob","sha256")} for p in parts["parts"]],
  "member_count":333,"member_bytes":47911927,
  "preseed_report":next(r for r in manifest["members"] if r["path"]=="fresh-preseed/report.json")}
 replace('Observe explicit 1919 private-header preparation using the original same-input preseed.',
         'Observe explicit 1920 native-budgeted preparation using the original same-input preseed.')
 replace("RESTORED = Path('/home/runner/work/_temp/hia-authority-entry-fresh-preseed-normal-49740569038-1/evidence')",
         "RESTORED = Path('/home/runner/work/_temp/hia-private-header-core-pipeline-fresh61-normal-49846639333-1/evidence')")
 bind("PRESEED_HEAD","352d4edc034859c31fc18eb33c47b36e7d79ee65")
 bind("RETAINED_ARTIFACT",retained)
 bind("HEAD",HEAD);bind("SOURCE_COUNT",11481);bind("SOURCE_BYTES",728074578);bind("TREE",TREE)
 authority=(SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
 bind("NATIVE_AUTHORITY_PIN",{k:pin(authority)[k] for k in ("bytes","sha256")})
 bind("NATIVE_AUTHORITY_COUNT",1920)
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SAME_BYTES_WRITE_AUTHOR_PINS" for t in n.targets))
 authors=ast.literal_eval(node.value)
 old_name="tools/generate_hia_private_header_core_worker_sources.py"
 new_name="tools/generate_hia_native_budgeted_core_worker_sources.py"
 authors={new_name if k==old_name else k:({q:pin((SOURCE/new_name).read_bytes())[q] for q in ("bytes","sha256")} if k==old_name else v) for k,v in authors.items()}
 bind("SAME_BYTES_WRITE_AUTHOR_PINS",authors)
 bind("RUNNER_BRANCH",BRANCH);bind("RUNNER_FILES",(WORKFLOW,"observe_native_prepare.py"))
 replace("PRIVATE_HEADER_PROFILE = 'private-header-core-native-pipeline-v1'\n","PRIVATE_HEADER_PROFILE = 'private-header-core-native-pipeline-v1'\nNATIVE_BUDGETED_PROFILE = 'native-budgeted-core-native-pipeline-v1'\n")
 replace("final exact joint 1919 source is unbound","final exact joint 1920 source is unbound")
 replace("hepta.audit.private-header-core-pipeline-retained-preseed-normal.v1","hepta.audit.native-budgeted-core-pipeline-retained-preseed-normal.v1")
 replace("    'private_header_profile': PRIVATE_HEADER_PROFILE,\n","    'private_header_profile': PRIVATE_HEADER_PROFILE,\n    'native_budgeted_profile': NATIVE_BUDGETED_PROFILE,\n")
 replace("original_manifest['run_id']==49740569038","original_manifest['run_id']==49846639333")
 replace("original_manifest['runner_head']=='bca4851badb42e9ffcb0e08a17de459850e257eb'","original_manifest['runner_head']=='e0897541ffd0c249ca58eb639d6e10d36ef39561'")
 replace("len(rows)==declaration['member_count']==343","len(rows)==declaration['member_count']==333")
 replace("declaration['member_bytes']==51550571","declaration['member_bytes']==47911927")
 replace("'original_run':49740569038,'original_job':153227994283","'original_run':49846639333,'original_job':153594356112")
 replace("'original_runner_head':'bca4851badb42e9ffcb0e08a17de459850e257eb'","'original_runner_head':'e0897541ffd0c249ca58eb639d6e10d36ef39561'")
 replace("'tools.hia_private_header_core_pipeline_native_prepare'","'tools.hia_native_budgeted_core_pipeline_native_prepare'")
 replace("        '--private-header-profile', PRIVATE_HEADER_PROFILE]\n","        '--private-header-profile', PRIVATE_HEADER_PROFILE,\n        '--native-budgeted-profile', NATIVE_BUDGETED_PROFILE]\n")
 replace("    assert body['private_header_profile'] == PRIVATE_HEADER_PROFILE\n","    assert body['private_header_profile'] == PRIVATE_HEADER_PROFILE\n    assert body['native_budgeted_profile'] == NATIVE_BUDGETED_PROFILE\n")
 bound=source.encode();ast.parse(bound)
 inverse=source
 for edit in reversed(edits):
  assert inverse.count(edit["new"])==edit["occurrences"],edit["new"][:100]
  inverse=inverse.replace(edit["new"],edit["old"])
 assert inverse.encode()==original
 old_functions=functions(original);new_functions=functions(bound)
 assert old_functions.keys()==new_functions.keys()
 changed=[k for k in old_functions if old_functions[k]!=new_functions[k]]
 assert changed==["restore_preseed"],changed
 restore_inverse=new_functions["restore_preseed"].decode()
 for edit in reversed(edits):
  if edit["new"] in restore_inverse:restore_inverse=restore_inverse.replace(edit["new"],edit["old"])
 assert restore_inverse.encode()==old_functions["restore_preseed"]
 marker=b"    begin, timed = time.monotonic(), False\n"
 old_at=original.index(marker);new_at=bound.index(marker)
 owner=original[old_at:old_at+1347];assert bound[new_at:new_at+1347]==owner
 assert len(owner)==1347 and pin(owner)["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
 tail=original[original.index(b"except BaseException:\n    report['status'] = 'FAIL'\n"):]
 assert bound.endswith(tail)
 wf=workflow.decode();wf_edits=[]
 def wf_replace(old,new,count=1):
  nonlocal wf
  assert wf.count(old)==count,(old,wf.count(old))
  wf=wf.replace(old,new);wf_edits.append({"old":old,"new":new,"occurrences":count})
 wf_replace("name: Private-header Core pipeline 1919 preparation with retained same-input preseed","name: Native-budgeted Core pipeline 1920 preparation with retained same-input preseed")
 wf_replace("hia-private-header-core-pipeline-native-prepare-retained-38b4-v1","hia-native-budgeted-core-normal1920-retained-38b4-v1",2)
 wf_replace("188b63b545d58d63db9e32061e982fd922ded3ed",HEAD)
 wf_replace("hia-private-header-core-pipeline-normal-prepare-","hia-native-budgeted-core-normal1920-",3)
 wf_inverse=wf
 for edit in reversed(wf_edits):
  assert wf_inverse.count(edit["new"])==edit["occurrences"]
  wf_inverse=wf_inverse.replace(edit["new"],edit["old"])
 assert wf_inverse.encode()==workflow
 files={"observe_native_prepare.py":bound,WORKFLOW:wf.encode()}
 for name,raw in files.items():
  path=OUT/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(0o644)
 (HERE/"SOURCE.diff").write_text("".join(difflib.unified_diff(original.decode().splitlines(True),source.splitlines(True),fromfile="f7c4f03b-original-normal",tofile="1920-bound-normal")))
 (HERE/"WORKFLOW.diff").write_text("".join(difflib.unified_diff(workflow.decode().splitlines(True),wf.splitlines(True),fromfile="9fde22f9-original-workflow",tofile="1920-bound-workflow")))
 (HERE/"EDITS.json").write_text(json.dumps({"observer":edits,"workflow":wf_edits},indent=2,sort_keys=True)+"\n")
 proof={"schema":"hepta.audit.native-budgeted-normal1920-static.v1","status":"STATIC_PASS_NOT_EXECUTED",
  "old_observer":pin(original),"new_observer":pin(bound),"old_workflow":pin(workflow),"new_workflow":pin(wf.encode()),
  "new_source":{"head":HEAD,"tree":TREE,"files":11481,"bytes":728074578},"retained_artifact":retained,
  "function_count":len(old_functions),"unchanged_functions":[k for k in old_functions if k not in changed],
  "changed_function":changed,"changed_function_only_original_artifact_literals":True,
  "complete_forward_and_inverse_equal":True,"workflow_forward_and_inverse_equal":True,
  "owner":pin(owner),"exception_finally_exit_tail":pin(tail),"exception_finally_exit_tail_unchanged":True,
  "expected_source_inputs":21,"original_preseed_calls":61,"new_preseed_calls":0,"normal_preparation_calls":11,
  "source_authority_paths":1920,"same_bytes_write_domain_unchanged":True,
  "source_gate_executed":False,"normal_preparation_executed":False,"cold_qualified":False,
  "strict_final_same_head_gate_changed":False,"preseed_reuse_is_generation_only":True,
  "budgets":{"outer_prepare":600,"module":120,"contract":30,"term_wait":3,"kill_wait":3}}
 (HERE/"BOUND_REVIEW.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
 (HERE/"RUNNER_PLAN.json").write_text(json.dumps({"branch":BRANCH,"workflow":WORKFLOW,"files":{n:pin(r) for n,r in files.items()},"activation":"NOT_CREATED","source_commit":HEAD},indent=2,sort_keys=True)+"\n")
 print(json.dumps({"observer":pin(bound),"workflow":pin(wf.encode()),"function_count":len(old_functions),"unchanged":len(old_functions)-len(changed),"tail":pin(tail)},sort_keys=True))
if __name__=="__main__":main()
