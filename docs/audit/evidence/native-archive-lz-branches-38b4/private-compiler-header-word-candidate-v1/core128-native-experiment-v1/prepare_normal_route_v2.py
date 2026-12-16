"""Create a separate v2 for two explicit source/receipt relationships; no product execution."""
from pathlib import Path
import ast,difflib,hashlib,json
P=Path(__file__).resolve().parent;A=P/'normal-integration-v1';B=P/'normal-integration-v2';B.mkdir(mode=0o700)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
changes={}
for rel in json.loads((A/'review/STATIC_REVIEW.json').read_bytes())['files']:
 old=(A/rel).read_text();new=old;replacements=[]
 if rel=='tools/hia_private_header_core_build_phase.py':
  replacements=[('            projection = project_private_header_compiler_core(source_raw, predecessor_raw)\n',
   '            if config["source_profile"] != CURRENT_PROFILE:\n                raise ValueError("explicit source profile differs from the parent configuration")\n            projection = project_private_header_compiler_core(source_raw, predecessor_raw)\n')]
 elif rel=='hepta/hia_private_header_core_compiler.py':
  replacements=[
   ('def _validate_original_build(raws):','def _validate_original_build(raws, predecessor_source_pin):'),
   ("        children[phase] = child\n    for index in (0, 1):",
    "        children[phase] = child\n    prepared = children['prepare']\n    _require(prepared.get('source_profile') == CURRENT_PROFILE\n             and prepared.get('predecessor_source_pin') == predecessor_source_pin,\n             'original preparation source profile or predecessor differs')\n    for index in (0, 1):"),
   ('    _validate_original_build(raws)\n','    _validate_original_build(raws, _pin(predecessor_source))\n')]
 for oldtext,newtext in replacements:
  assert new.count(oldtext)==1;new=new.replace(oldtext,newtext,1)
 inverse=new
 for oldtext,newtext in reversed(replacements):
  assert inverse.count(newtext)==1;inverse=inverse.replace(newtext,oldtext,1)
 assert inverse==old
 target=B/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(new)
 if rel.endswith('.py'):ast.parse(new)
 if replacements:
  changes[rel]={'before':pin(old.encode()),'after':pin(new.encode()),'replacements':replacements,'inverse_exact':True}
  d=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='v1/'+rel,tofile='v2/'+rel))
  (B/(Path(rel).name+'.diff')).write_text(d)
def item(s,name,cls=False):
 tree=ast.parse(s);n=next(x for x in tree.body if isinstance(x,ast.ClassDef if cls else ast.FunctionDef) and x.name==name);return ''.join(s.splitlines(True)[n.lineno-1:n.end_lineno])
old=(A/'hepta/hia_private_header_core_compiler.py').read_text();new=(B/'hepta/hia_private_header_core_compiler.py').read_text()
for name in ('NativeCurrentCoreCompiler','CurrentCoreCompilation'):assert item(old,name,True)==item(new,name,True)
old=(A/'tools/hia_private_header_core_build_phase.py').read_text();new=(B/'tools/hia_private_header_core_build_phase.py').read_text()
tail=old[old.index('    except BaseException as error:\n'):];assert new.endswith(tail)
result={'schema':'hepta.audit.private-header-core128-normal-route-v2-static.v1','status':'STATIC_SOURCE_RELATION_PASS','v1_preserved':True,'changes':changes,
 'all_files':{p.relative_to(B).as_posix():pin(p.read_bytes()) for p in sorted(B.rglob('*')) if p.is_file() and not p.name.endswith('.diff')},
 'native_classes_exact':True,'phase_except_finally_exact':pin(tail.encode()),'old127_modified':False,'normal_builder_unchanged':True,'native_calls':0,'project_imports':0}
(B/'STATIC_REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','changes','native_classes_exact','native_calls')},sort_keys=True))
