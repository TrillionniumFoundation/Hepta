from pathlib import Path
import ast,subprocess,json,collections,argparse
parser=argparse.ArgumentParser(); parser.add_argument('--repository',type=Path,required=True); parser.add_argument('--main',required=True); parser.add_argument('--candidate',required=True); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); root=args.repository.resolve(); refs={'main':args.main,'candidate':args.candidate}
def git(*p):return subprocess.check_output(['git','-C',str(root),*p])
def files(ref):
 out={}
 for x in git('ls-tree','-rz',ref).split(b'\0'):
  if not x:continue
  a,p=x.split(b'\t');path=p.decode();m,k,oid=a.decode().split()
  if k=='blob' and path.startswith('hepta/') and path.endswith('.py'):
   mod=path[:-3].replace('/','.')
   if mod.endswith('.__init__'):mod=mod[:-9]
   out[mod]=(path,oid)
 return out
def batch(identities):
 fod=subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 out={}
 for oid in identities:
  fod.stdin.write(oid.encode()+b'\n');fod.stdin.flush()
  row=fod.stdout.readline().decode().strip().split();assert row[0]==oid and row[1]=='blob'
  body=fod.stdout.read(int(row[2]));assert fod.stdout.read(1)==b'\n';out[oid]=body
 fod.stdin.close();assert fod.wait()==0;return out
def analyze(ref):
 f=files(ref); bs=batch([oid for path,oid in f.values()]);g={};dyn={};parse_errors=[]
 for mod,(path,oid) in f.items():
  try:a=ast.parse(bs[oid],filename=path)
  except (SyntaxError,ValueError) as e:parse_errors.append([path,str(e)]);continue
  package=mod if path.endswith('/__init__.py') else mod.rpartition('.')[0]
  edges=set(); nonliteral=0; explicit_dynamic=set()
  def add(s):
   if s in f:edges.add(s)
   while '.' in s:
    s=s.rpartition('.')[0]
    if s in f:edges.add(s)
  for n in ast.walk(a):
   if isinstance(n,ast.Import):
    for x in n.names:add(x.name)
   elif isinstance(n,ast.ImportFrom):
    if n.level:
     parts=package.split('.'); k=n.level-1
     if k>=len(parts):continue
     base='.'.join(parts[:len(parts)-k]); base+='.'+n.module if n.module else ''
    else:base=n.module or ''
    add(base)
    for x in n.names:
     if x.name!='*':add(base+'.'+x.name)
   elif isinstance(n,ast.Call) and ((isinstance(n.func,ast.Name) and n.func.id=='__import__') or (isinstance(n.func,ast.Attribute) and n.func.attr=='import_module')):
    if n.args and isinstance(n.args[0],ast.Constant) and type(n.args[0].value) is str:
     v=n.args[0].value
     if not v.startswith('.'):add(v);explicit_dynamic.add(v)
     else:nonliteral+=1
    else: nonliteral+=1
  g[mod]=sorted(edges-{mod});dyn[mod]={'nonliteral_or_relative_dynamic_import_calls':nonliteral,'literal_dynamic_imports':sorted(explicit_dynamic)}
 roots=[x for x in ('hepta','hepta.cli','hepta.__main__') if x in f];seen={r:[r] for r in roots};queue=collections.deque(roots)
 while queue:
  m=queue.popleft()
  for n in g.get(m,[]):
   if n not in seen:seen[n]=seen[m]+[n];queue.append(n)
 return {'commit':ref,'tree':git('rev-parse',ref+'^{tree}').decode().strip(),'package_python_files':len(f),'parsed':len(g),'parse_errors':parse_errors,'roots':roots,'direct_cli_edges':g.get('hepta.cli',[]),'statically_reachable_modules':len(seen),'static_paths':seen,'dynamic_import_sites_reachable':{m:dyn[m] for m in seen if m in dyn and (dyn[m]['nonliteral_or_relative_dynamic_import_calls'] or dyn[m]['literal_dynamic_imports'])},'all_python_module_paths':{k:v[0] for k,v in f.items()}}
a={k:analyze(v) for k,v in refs.items()}
o={'schema':'hepta.hia.dot.static-package-cli-import-closure.v1','scope':'all AST import sites, including conditional/lazy imports, package ancestors and literal absolute dynamic imports; static reachability only, no runtime trace or dynamic closure/semantic authority claim','main':a['main'],'candidate':a['candidate'],'candidate_new_static_modules':sorted(set(a['candidate']['static_paths'])-set(a['main']['static_paths'])),'candidate_lost_static_modules':sorted(set(a['main']['static_paths'])-set(a['candidate']['static_paths'])),'whole_native_delivery_qualified':False,'no_code_executed_from_sources':True}
args.output.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
print({k:{x:v[x] for x in ('package_python_files','parsed','statically_reachable_modules','parse_errors')} for k,v in a.items()});print('new static',len(o['candidate_new_static_modules']),'lost',len(o['candidate_lost_static_modules']))
