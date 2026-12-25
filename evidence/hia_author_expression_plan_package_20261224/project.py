"""Independent compact candidate from exact support plus complete original author input domain."""
import hashlib,json,sys,shutil
from pathlib import Path
R,D,C=map(lambda a:Path(a).resolve(),sys.argv[1:4]);sys.path.insert(0,str(R));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
from tools.refresh_hia_derived import input_paths
support=R/'docs/HIA_SELFHOST_CORE_SUPPORT.json';basehash='abfe86567f53e36e5d272146bd4f09cf0024654b4d845ee5e9c2e5cfe2e3ef8a';assert sha(support)==basehash;pins=json.loads(support.read_bytes())['source_identity']['files'];assert len(pins)==5441
members=set(pins)|set(input_paths(R))|{'docs/HIA_SELFHOST_CORE_SUPPORT.json','tests/__init__.py','docs/CURRENT.md'};paths=['MANIFEST.in','pyproject.toml','hepta/hia_author_expression_plan.hepta','hepta/hia_author_expression_plan_frame.py','hepta/hia_author_expression_plan_native.py','docs/HIA_NATIVE_AUTHOR_EXPRESSION_PLAN_API.md','tests/test_hia_author_expression_plan_native.py','tools/generate_hia_author_expression_plan.py','tools/qualify_hia_author_expression_plan_api.py','tools/generate_hia_selfhost.py','tools/hia_selfhost_contract.py']
assert not C.exists();C.mkdir()
for n in sorted(members):
 f=R/n;t=C/n;t.parent.mkdir(parents=True,exist_ok=True);assert f.is_file() and not f.is_symlink(),n
 if n in pins:assert sha(f)==pins[n],n
 shutil.copy2(f,t);assert t.stat().st_ino!=f.stat().st_ino and sha(t)==sha(f)
for n in paths:
 p=C/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(D/n,p);assert p.read_bytes()==(D/n).read_bytes()
assert all(sha(R/n)==h for n,h in pins.items()) and sha(support)==basehash
report={'base_source_only_tree':'085856559390d48451621f5b4faccf9ead5f5e52','base_support_sha256':basehash,'original_pins':len(pins),'copied_members':len(members),'complete_original_author_input_domain':True,'changed_paths':{n:sha(C/n) for n in paths},'independent_copies':True,'base_unchanged':True};(D/'projection.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
