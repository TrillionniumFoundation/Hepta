"""Static byte and AST checks only. Never import or execute reviewed modules."""
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).parent
CANDIDATE=Path(sys.argv[1]).absolute()
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
         "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def funcs(text):
 tree=ast.parse(text)
 return {n.name:ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef)}
def assignment(tree,name):
 rows=[n for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1
       and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
 assert len(rows)==1
 value=rows[0].value
 if isinstance(value,ast.BinOp) and isinstance(value.op,ast.LShift):
  left,right=ast.literal_eval(value.left),ast.literal_eval(value.right)
  assert type(left) is int and type(right) is int and 0<=right<=30
  return left<<right
 return ast.literal_eval(value)
names=("publish_normal_package_data.py","INPUTS.json","observe_normal_package.py",
 "prepare_package_input.py",".github/workflows/hia-normal-package.yml")
raws={name:(CANDIDATE/name).read_bytes() for name in names}
pins={name:pin(raw) for name,raw in raws.items()}
pub=raws["publish_normal_package_data.py"].decode()
pubast=ast.parse(pub)
prior=(ROOT/"publisher_partial_18745.py").read_text()
pf,nf=funcs(prior),funcs(pub)
assert set(nf)-set(pf)=={"main","publish_blob"}
assert set(pf)-set(nf)==set()
same=sorted(k for k in pf if pf[k]==nf[k])
changed=sorted(k for k in pf if pf[k]!=nf[k])
assert changed==["inventory"] and len(same)==15
inv=nf["inventory"].replace('    def walk_error(error):\n        errors.append("directory read error: " + str(error))\n',"")
inv=inv.replace("os.walk(root, followlinks=False, onerror=walk_error)","os.walk(root, followlinks=False)")
assert inv==pf["inventory"]
helper=Path("/workspace/scratch/38b49c2e4241/runtime-38b4/normal-package-publisher-draft-v1/publish_blob_original.py").read_bytes()
assert pin(helper)["git_blob"]=="57b136aa2baee2bbe630dd7de7e86ca8c1774843"
assert funcs(helper.decode())["publish_blob"]==nf["publish_blob"]
assert helper.decode() in pub
oldobserver=(ROOT/"original_observer.py").read_text()
observer=raws["observe_normal_package.py"].decode()
replacements=[
 ("ROOT = Path('/workspace/scratch/38b49c2e4241/integrated-source-input-v1')",
  "ROOT = Path(os.environ['HIA_PACKAGE_OBSERVATION_ROOT']).absolute()"),
 ("SOURCE = ROOT / 'source'","SOURCE = Path(os.environ['HIA_PACKAGE_SOURCE']).absolute()"),
 ("REPO = ROOT / 'objects.git'","REPO = SOURCE"),
 ("HEAD = '478453fa9bd2cffbabc4f70bdbeeae7bbb1d4fb7'","HEAD = 'c5ba1b963bc6c0b993c4b0ed79591526fa154d94'"),
 ("TREE = '5d25905ac6ed3e9746467c1825e96c7630eaf987'","TREE = 'c15c2f8884d44074892c747485dc8fc753fa0937'")]
restored=observer
for a,b in reversed(replacements):
 assert restored.count(b)==1
 restored=restored.replace(b,a)
assert restored==oldobserver
assert funcs(observer)==funcs(oldobserver)
assert raws["observe_normal_package.py"]==(ROOT/"observe_normal_package.py").read_bytes()
assert raws["prepare_package_input.py"]==(ROOT/"prepare_package_input.py").read_bytes()
assert raws[".github/workflows/hia-normal-package.yml"]==(ROOT/"hia-normal-package.yml").read_bytes()
binding=json.loads(raws["INPUTS.json"])
expected={"head":"c5ba1b963bc6c0b993c4b0ed79591526fa154d94",
 "tree":"c15c2f8884d44074892c747485dc8fc753fa0937","files":11342,"bytes":709247002}
assert binding["source"]==expected==assignment(pubast,"SOURCE")
assert binding["retained_base"]=={"head":"d869ec9e0b24d858e50cf1d133604bcb1210e50b",
 "tree":"5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc"}
assert binding["branch"]==assignment(pubast,"BRANCH")=="audit/hia-current53-normal-package-38b4-v1"
assert binding["observer"]==pins["observe_normal_package.py"]==assignment(pubast,"OBSERVER")
assert binding["preflight"]==pins["prepare_package_input.py"]==assignment(pubast,"PREFLIGHT")
assert binding["workflow"]==pins[".github/workflows/hia-normal-package.yml"]
assert assignment(pubast,"INPUTS_PIN")==pins["INPUTS.json"]
assert binding["source_gate_expected_after_new_package"]==53
assert all(binding[k] is False for k in ("source_gate_passed","native_construct_qualified","whole_native_delivery_qualified"))
assert assignment(pubast,"MAX_FILE")==32<<20
assert assignment(pubast,"MAX_TOTAL")==128<<20
assert assignment(pubast,"GENERATED")==(
 "tools/hia_build_profile_current_package.py",
 "tests/fixtures/hia_build_profile_current_package_v1.json",
 "tests/fixtures/hia_build_profile_current_package_history_v1.json.gz")
assert assignment(pubast,"MAPS")==("BEFORE.json","AFTER_GENERATE.json","AFTER_CHECK.json","AFTER_CONTROLS.json")
assert assignment(pubast,"STAGES")==("generate","check","controls")
assert assignment(pubast,"SUPPORT")==("INPUT_TREE.json","INPUT_COMMIT.bin","RETAINED_BASE_COMMIT.bin","PREFLIGHT.json")
assert binding["publication"]=={"repository":"TrillionniumFoundation/Hepta","git_blobs_only":True,
 "original_success_files":18,"source_preflight_files":4,"reader_files":5,
 "maximum_file_bytes":33554432,"maximum_total_bytes":134217728,"product_executed_by_publisher":False}
modules=[]
for node in pubast.body:
 if isinstance(node,ast.Import):modules.extend(alias.name for alias in node.names)
 elif isinstance(node,ast.ImportFrom):modules.append(node.module)
assert set(modules)=={"pathlib","hashlib","ast","base64","json","os","re","stat","sys","time","urllib.request"}
blocked={"eval","exec","compile","__import__"}
assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in blocked for n in ast.walk(pubast))
endpoints=[n.value for n in ast.walk(pubast) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith("https://")]
assert sorted(endpoints)==[
 "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
 "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/"]
result={"schema":"hepta.audit.normal-package-complete-runner-static.v1","scope":"STATIC_BYTE_AST_ONLY",
 "files":pins,"prior_publisher_functions_unchanged":same,"only_prior_function_changed":changed,
 "inventory_complete_inverse":True,"original_fixed_blob_publisher_complete_bytes_unchanged":True,
 "normal_observer_full_inverse":True,"all_eight_original_observer_functions_unchanged":True,
 "preflight_and_workflow_unchanged":True,"fixed_input_binding_consistent":True,
 "source_identity":expected,"retained_identity":binding["retained_base"],
 "project_modules_imported":False,"publisher_executed":False,"product_gate_executed":False,
 "native_vm_worker_or_installed_executed":False,"workflow_activated":False,
 "normal_gate_limits":{"stages":3,"each_seconds":180,"cleanup_seconds":[3,3],"data_controls":8},
 "publication_only_fixed_git_blob_endpoints":endpoints,"whole_native_qualification":False}
out=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
target=CANDIDATE.parent/(CANDIDATE.name+"-STATIC.json")
target.write_bytes(out)
print(json.dumps({"report":str(target),**pin(out),"prior_functions_unchanged":len(same)},sort_keys=True))

