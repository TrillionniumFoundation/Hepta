#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha1,sha256
import ast,json,os,stat,subprocess
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
WORK=ROOT/"source-ci-dependencies-v1";SOURCE=WORK/"source"
OUT=WORK/"publication-input";OUT.mkdir(mode=0o700)
controls=json.loads((WORK/"controls-v1/report.json").read_bytes())
assert controls["passed"] and controls["history_workflow_controls"]==27
assert controls["clean_environment_red_then_green_original_discovery"] and controls["actual_exact_yaml_setup_command_executed"]
assert controls["source_before"]==controls["source_after"] and not controls["qualification_granted"]
HEAD="19c431305b6f34dfcc0f9ad897ab9d740fe332a6";TREE="4815a8c466567bb04f2b3e9b5148692f5bcdb0b0"
env=os.environ.copy();env["GIT_OPTIONAL_LOCKS"]="0";env.pop("GIT_INDEX_FILE",None)
def git(*args,index=False,data=None):
 chosen=env.copy()
 if index:chosen["GIT_INDEX_FILE"]=str(OUT/"exact-source.index")
 p=subprocess.run(["/usr/bin/git","--no-replace-objects",*args],cwd=SOURCE,env=chosen,input=data,capture_output=True,timeout=90)
 assert p.returncode==0,(args,p.returncode,p.stderr)
 return p.stdout
assert git("rev-parse","HEAD").decode().strip()==HEAD and git("rev-parse","HEAD^{tree}").decode().strip()==TREE
assert not git("diff","--cached","--name-only")
names=sorted(controls["source_after"])
assert set(git("diff","--name-only").decode().splitlines())==set(names) and len(names)==4
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
before={name:git("show",HEAD+":"+name) for name in names}
after={name:(SOURCE/name).read_bytes() for name in names}
assert {name:pin(raw) for name,raw in after.items()}==controls["source_after"]
tests="tests/test_hia_c2_source_history.py";history="tools/hia_c2_source_history.py"
def methods(raw):
 cls,=[n for n in ast.parse(raw).body if isinstance(n,ast.ClassDef)]
 return {n.name:ast.dump(n,include_attributes=False) for n in cls.body if isinstance(n,ast.FunctionDef)}
old_methods,new_methods=methods(before[tests]),methods(after[tests])
assert len(old_methods)==14 and len(new_methods)==18 and all(new_methods[k]==v for k,v in old_methods.items())
functions=lambda raw:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
assert functions(before[history])==functions(after[history])
authority="docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
assert (SOURCE/authority).read_bytes()==git("show",HEAD+":"+authority)
git("read-tree",HEAD,index=True);files=[]
for name,raw in after.items():
 p=SOURCE/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 row=git("ls-tree","HEAD","--",name).decode().strip()
 mode,kind,old_blob=row.split("\t")[0].split()
 assert mode=="100644" and kind=="blob"
 blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 assert git("hash-object","-w","--stdin",data=raw).decode().strip()==blob
 git("update-index","--add","--cacheinfo",mode,blob,name,index=True)
 files.append({"path":name,"source_path":str(p),"git_mode":mode,"git_blob":blob,"old_git_blob":old_blob,**pin(raw)})
tree=git("write-tree",index=True).decode().strip()
assert set(git("diff-tree","--no-commit-id","--name-only","-r",TREE,tree).decode().splitlines())==set(names)
patch=git("diff","--binary","--abbrev=40");(OUT/"complete.patch").write_bytes(patch)
result={"schema":"hia.source-ci-prerequisite-publication.v1","passed":True,"parent":HEAD,"base_tree":TREE,"candidate_tree":tree,
 "files":files,"controls":pin((WORK/"controls-v1/report.json").read_bytes()),"history_workflow_controls":27,
 "new_methods":4,"original_14_methods_AST_identical":True,"all_history_reader_function_AST_identical":True,
 "actual_clean_environment_original_discovery_before_setup":1,"actual_clean_environment_original_discovery_after_setup":0,
 "production_native_authority_paths":1910,"production_native_budget_changed":False,"qualification_granted":False,"patch":pin(patch)}
(OUT/"manifest.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(json.dumps(result,sort_keys=True),flush=True)
