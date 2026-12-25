"""Exact union of already qualified #2035 and #2037 source donors."""
from pathlib import Path
import ast,difflib,hashlib,json,shutil,tomllib
base=Path(__file__).resolve().parent.parent/'repo'
out=Path(__file__).resolve().parent/'source'
root=Path(__file__).resolve().parents[2]
pointer=root/'hia-pointer-recovered-2035/public-package'
expression=root/'hia-wave17-expression-recovered'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
p=json.load((pointer/'experiments/hia_native_json_pointer_package_20261225/source-delta.json').open())
e=json.load((root/'hia-wave17-expression-recovered-delta.json').open())
P={k:(pointer/k,v,p['source_delta_git_blob_sha1'][k]) for k,v in p['source_delta_sha256'].items()}
E={v['path']:(expression/v['path'],v['sha256'],v['sha']) for v in e['entries'] if not v['path'].startswith('evidence/')}
assert len(P)==9 and len(E)==14
for donor in (P,E):
 for n,(f,s,g) in donor.items():assert h(f)==s and blob(f)==g,n
reg={'MANIFEST.in','pyproject.toml','tools/hia_selfhost_contract.py'}
generated={'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
assert set(P)&set(E)==reg|generated
def insert_only(b,vs):
 inserts={}
 for v in vs:
  for tag,i,j,k,l in difflib.SequenceMatcher(None,b,v,autojunk=False).get_opcodes():
   if tag=='equal':continue
   assert tag=='insert' and i==j,(tag,i,j,k,l)
   q=v[k:l];prev=inserts.setdefault(i,[])
   if q not in prev:prev.append(q)
 result=[]
 for i in range(len(b)+1):
  for seq in inserts.get(i,[]):result+=seq
  if i<len(b):result.append(b[i])
 return result
rows={}
for label,donor in [('pointer',P),('expression',E)]:
 for n,(f,s,g) in donor.items():
  if n in reg|generated:continue
  q=out/n;q.parent.mkdir(parents=True,exist_ok=True)
  assert not q.exists() or q.read_bytes()==f.read_bytes() or (base/n).is_file() and q.read_bytes()==(base/n).read_bytes()
  shutil.copyfile(f,q);assert h(q)==s and blob(q)==g
  rows[n]={'donor':label,'new_sha256':s,'new_git_blob':g}
for n in sorted(reg):
 raw=(base/n).read_bytes();v=[P[n][0].read_bytes(),E[n][0].read_bytes()]
 if n=='pyproject.toml':
  def data(x):return tomllib.loads(x.decode())['tool']['setuptools']['package-data']['hepta']
  merged=insert_only(data(raw),[data(x) for x in v]);assert len(merged)==len(set(merged))==20
  old=next(x for x in raw.splitlines(keepends=True) if x.startswith(b'hepta = ['))
  fresh=('hepta = '+json.dumps(merged,ensure_ascii=False,separators=(', ',': '))+'\n').encode()
  assert raw.count(old)==1;result=raw.replace(old,fresh)
  check=tomllib.loads(raw.decode());check['tool']['setuptools']['package-data']['hepta']=merged;assert check==tomllib.loads(result.decode())
 else:result=b''.join(insert_only(raw.splitlines(keepends=True),[x.splitlines(keepends=True) for x in v]))
 q=out/n;assert q.read_bytes() in (raw,result);q.write_bytes(result)
 if n.endswith('.py'):ast.parse(result)
 rows[n]={'donor':'strict_additive_union','new_sha256':h(q),'new_git_blob':blob(q),'pointer_sha256':P[n][1],'expression_sha256':E[n][1]}
assert len(rows)==18
j={'status':'EXACT_DONOR_SOURCE_UNION_STAGED','base_head':'efc1b3748dae1f199dae75bde4f9e75aa12de377','base_tree':'735f113561967e118d7a9e8814a820f70c38bee0','pointer_head':'1c17465dcdc2e5100ea44b7ebff37f0e30b24bb1','expression_head':'fd4ee5049a9b85ede3f5a361a4b7d172be046c48','paths':rows,'regenerate':sorted(generated)}
(Path(__file__).resolve().parent/'union-source-delta.json').write_text(json.dumps(j,sort_keys=True,indent=2)+'\n')
print(json.dumps({'staged_paths':len(rows),'direct_resources':20,'generated_support_pending':True},sort_keys=True))
