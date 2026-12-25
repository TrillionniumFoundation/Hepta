"""Independent exact support + original complete author input projection, without links."""
import json,hashlib,sys,shutil
from pathlib import Path
R,D,C=map(lambda p:Path(p).resolve(),sys.argv[1:4]);sys.path.insert(0,str(R));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();from tools.refresh_hia_derived import input_paths
m=json.loads((D/'source-only-delta.json').read_bytes());s=R/'docs/HIA_SELFHOST_CORE_SUPPORT.json';assert sha(s)==m['base_support_sha256'];pins=json.loads(s.read_bytes())['source_identity']['files'];assert len(pins)==5453;members=set(pins)|set(input_paths(R))|{'docs/HIA_SELFHOST_CORE_SUPPORT.json','tests/__init__.py','docs/CURRENT.md'};assert not C.exists();C.mkdir()
for n in sorted(members):
 f=R/n;g=C/n;g.parent.mkdir(parents=True,exist_ok=True);assert f.is_file() and not f.is_symlink(),n
 if n in pins:assert sha(f)==pins[n],n
 shutil.copy2(f,g);assert f.stat().st_ino!=g.stat().st_ino and sha(f)==sha(g)
for row in m['entries']:
 p=C/row['path'];source=Path(row['file']);assert sha(source)==row['sha256'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,p);assert sha(p)==row['sha256']
assert all(sha(R/n)==v for n,v in pins.items()) and sha(s)==m['base_support_sha256'];out={'status':'EXACT_INDEPENDENT_CANONICAL_PACKAGE_SOURCE_PROJECTION','base_source_tree':m['base_source_tree'],'base_support_sha256':sha(s),'base_pins':len(pins),'copied_members':len(members),'old_base_unchanged':True,'all_source_donor_sha_exact':True,'complete_original_author_input_domain':True};(D/'projection.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
