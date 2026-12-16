import ast,json,pathlib
BASE=pathlib.Path(__file__).resolve().parent
SOURCE=BASE/'source'
v=json.loads((BASE/'IMPORT_INPUTS.json').read_bytes())
available=set(v['available'])
for name,raw in v['newfiles'].items():
 p=SOURCE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw.encode())
needed=set();seen=set();queue=['tools/hia_current_core_pipeline_native_profile.py','tools/build_hia_native_distribution.py']
def add(module):
 stem=module.replace('.','/')
 for p in (stem+'.py',stem+'/__init__.py'):
  if p in available and p not in seen:queue.append(p)
while queue:
 name=queue.pop()
 if name in seen:continue
 seen.add(name);p=SOURCE/name
 if not p.is_file():needed.add(name);continue
 package=name[:-3].replace('/','.').split('.')[:-1]
 if name.endswith('/__init__.py'):package=name[:-12].replace('/','.').split('.')
 nodes=[ast.parse(p.read_bytes())]
 imports=[]
 while nodes:
  node=nodes.pop()
  if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda)):continue
  if isinstance(node,(ast.Import,ast.ImportFrom)):imports.append(node)
  nodes.extend(ast.iter_child_nodes(node))
 for node in imports:
  if isinstance(node,ast.Import):
   for alias in node.names:add(alias.name)
  elif isinstance(node,ast.ImportFrom):
   prefix=package[:len(package)-node.level+1] if node.level else []
   module='.'.join(prefix+([node.module] if node.module else []))
   add(module)
   for alias in node.names:
    if alias.name!='*':add(module+'.'+alias.name)
result={'needed':sorted(needed),'static_closure':sorted(seen),'executed_project_code':False}
(BASE/'IMPORT_RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result))
