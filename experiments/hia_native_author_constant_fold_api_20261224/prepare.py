"""Minimal exact current source projection for scoped explicit author API testing."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import sys,shutil,hashlib,json,ast
from pathlib import Path
D,R,O=map(lambda x:Path(x).resolve(),sys.argv[1:4]);assert not O.exists();O.mkdir()
for directory in ('hepta','tools'):
 shutil.copytree(R/directory,O/directory,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
sha=lambda b:hashlib.sha256(b).hexdigest()
for name in ('hia_author_constant_fold.hepta','hia_author_constant_fold_frame.py','hia_author_constant_fold_native.py'):
 assert not (O/'hepta'/name).exists();shutil.copyfile(D/name,O/'hepta'/name)
base=(R/'tools/generate_hia_selfhost.py').read_text();candidate=(D/'generate_hia_selfhost.py').read_text();prefix='\ndef document_native_liveness_fold('
assert sha(base.encode())=='af724737b4b7e22cfa4737b1b098d9047effe948b6ab4d06e533f87b452d53a7'
# Single additive AST def, all original code exact.
a=ast.parse(base);b=ast.parse(candidate);new=[n for n in b.body if isinstance(n,ast.FunctionDef) and n.name=='document_native_liveness_fold'];assert len(new)==1
b.body.remove(new[0]);assert ast.dump(a)==ast.dump(b)
(O/'tools/generate_hia_selfhost.py').write_text(candidate)
# Every other copied package/author file exactly matches the original projection.
rows={}
for directory in ('hepta','tools'):
 for p in sorted((O/directory).rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(O).as_posix();orig=R/rel
  if orig.is_file() and rel!='tools/generate_hia_selfhost.py':assert p.read_bytes()==orig.read_bytes()
  if rel in ['tools/generate_hia_selfhost.py','hepta/hia_author_constant_fold.hepta','hepta/hia_author_constant_fold_frame.py','hepta/hia_author_constant_fold_native.py']:rows[rel]=sha(p.read_bytes())
print(json.dumps({'base_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'scoped_overlay':rows},sort_keys=True))
