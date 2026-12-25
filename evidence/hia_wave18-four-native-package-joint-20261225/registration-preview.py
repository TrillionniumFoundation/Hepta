"""Source-only preview of independently qualified four donor registration union.
Derived metadata and actual source/installed verification are intentionally pending.
"""
from pathlib import Path
import difflib,json,tomllib,ast,hashlib
r=Path(__file__).resolve().parent;root=r.parents[1];base=root/'hia-wave17-recovered/repo'
donors=[root/'hia-pointer-recovered-2035/public-package',root/'hia-wave17-expression-recovered',root/'hia-author-environment-join-package-2030/source',root/'hia-diagnostic-v3-recovered-2032/package/source']
def insert_only(b,vs):
 inserts={}
 for d,v in vs:
  for tag,i,j,k,l in difflib.SequenceMatcher(None,b,v,autojunk=False).get_opcodes():
   if tag=='equal':continue
   assert tag=='insert' and i==j,(str(d),tag,i,j,k,l)
   q=v[k:l];prev=inserts.setdefault(i,[])
   if q not in prev:prev.append(q)
 result=[]
 for i in range(len(b)+1):
  for seq in inserts.get(i,[]):result+=seq
  if i<len(b):result.append(b[i])
 return result
def sha(b):return hashlib.sha256(b).hexdigest()
out=r/'registration';out.mkdir(exist_ok=True);rows={}
for n in ('MANIFEST.in','pyproject.toml','tools/hia_selfhost_contract.py'):
 b=(base/n).read_bytes();vs=[(d,(d/n).read_bytes()) for d in donors]
 if n=='pyproject.toml':
  def data(x):return tomllib.loads(x.decode())['tool']['setuptools']['package-data']['hepta']
  merged=insert_only(data(b),[(d,data(x)) for d,x in vs]);assert len(merged)==len(set(merged))==23
  old=next(x for x in b.splitlines(keepends=True) if x.startswith(b'hepta = ['))
  f=('hepta = '+json.dumps(merged,ensure_ascii=False,separators=(', ',': '))+'\n').encode();x=b.replace(old,f)
  check=tomllib.loads(b.decode());check['tool']['setuptools']['package-data']['hepta']=merged;assert check==tomllib.loads(x.decode())
 else:x=b''.join(insert_only(b.splitlines(keepends=True),[(d,v.splitlines(keepends=True)) for d,v in vs]))
 if n.endswith('.py'):ast.parse(x)
 q=out/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(x)
 rows[n]={'base_sha256':sha(b),'donor_sha256':[sha(v) for _,v in vs],'preview_sha256':sha(x)}
(r/'registration-preview.json').write_text(json.dumps({'status':'SOURCE_ONLY_PREVIEW_NO_QUALIFICATION','direct_resources':23,'rows':rows},sort_keys=True,indent=2)+'\n')
print('all four donor additive registration union, 23 distinct direct resources')
