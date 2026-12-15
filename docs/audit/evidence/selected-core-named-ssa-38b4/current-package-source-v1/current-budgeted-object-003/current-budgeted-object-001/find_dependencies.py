from pathlib import Path
import ast,json
root=Path(__file__).resolve().parent
dest=root/"source"
full=json.loads(Path("/tmp/hia-normal-package-49633842651-original-38b4-v1/history-inputs/normal-author-001/AFTER_GENERATE.json").read_bytes())["files"]
missing={}
for path in dest.rglob("*.py"):
 a=ast.parse(path.read_bytes());rel=str(path.relative_to(dest));pkg=rel.split("/")[:-1]
 for node in a.body:
  if isinstance(node,ast.Import):names=[x.name for x in node.names]
  elif isinstance(node,ast.ImportFrom):
   module=node.module or ""
   if node.level:module=".".join(pkg[:len(pkg)-node.level+1]+([module] if module else []))
   names=[module,*[module+"."+x.name for x in node.names]]
  else:continue
  for name in names:
   for candidate in [name.replace(".","/")+".py",name.replace(".","/")+"/__init__.py"]:
    if candidate in full and not (dest/candidate).exists():
     missing[candidate]={k:full[candidate][k] for k in ["bytes","sha256","git_blob"]}
print(json.dumps(missing))
