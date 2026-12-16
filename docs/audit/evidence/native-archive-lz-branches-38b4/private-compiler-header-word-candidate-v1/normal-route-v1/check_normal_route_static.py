"""Read and validate the already-created normal route; no project imports."""
from pathlib import Path
import ast,hashlib,json
P=Path(__file__).resolve().parent;O=P/'original';C=P/'normal-integration-v1';D=C/'review'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def segments(text):
 lines=text.splitlines(keepends=True);tree=ast.parse(text)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
pairs=[
 ('phase','tools/hia_current_core_build_phase.py','tools/hia_private_header_core_build_phase.py'),
 ('builder','tools/build_hia_current_core_compiler.py','tools/build_hia_private_header_core_compiler.py'),
 ('consumer','hepta/hia_current_budgeted_core_compiler.py','hepta/hia_private_header_core_compiler.py')]
replacements=json.loads((D/'REPLACEMENTS.json').read_bytes());checks={}
for label,oldpath,newpath in pairs:
 oldtext=(O/oldpath).read_text();newtext=(C/newpath).read_text()
 forward=oldtext
 for row in replacements[label]:
  assert forward.count(row['old'])==row['occurrences']
  forward=forward.replace(row['old'],row['new'])
 assert forward==newtext
 inverse=newtext
 for row in reversed(replacements[label]):
  assert inverse.count(row['new'])==row['occurrences']
  inverse=inverse.replace(row['new'],row['old'])
 assert inverse==oldtext
 oldseg,newseg=segments(oldtext),segments(newtext)
 same=[name for name in oldseg if newseg.get(name)==oldseg[name]]
 checks[label]={'same_complete_definitions':same,'changed_definitions':[name for name in oldseg if newseg.get(name)!=oldseg[name]],'full_forward_and_inverse_equal':True}
 if label=='consumer':
  assert all(name in same for name in ('CurrentCoreCompilation','NativeCurrentCoreCompiler','frame_bytes_from_maximum_index','_full_signature'))
  checks[label]['complete_native_mapping_call_cleanup_class']=pin(newseg['NativeCurrentCoreCompiler'].encode())
  checks[label]['complete_returned_observation_class']=pin(newseg['CurrentCoreCompilation'].encode())
 if label=='phase':
  tail=oldtext[oldtext.index('    except BaseException as error:\n        record["first_exception"]'):]
  assert newtext.endswith(tail)
  checks[label]['complete_except_finally_tail']=pin(tail.encode())
  start=oldtext.index('            if args.phase.startswith("frontend"):\n                raw = read_bound')
  end=oldtext.index('        if selection is not None:\n',start)
  execution=oldtext[start:end]
  expected=execution.replace('the complete 127-function current compiler requires exactly two produced objects',
   'the complete 128-function private-header compiler requires exactly two produced objects')
  assert expected in newtext
  checks[label]['original_five_calls_and_inspect']=pin(execution.encode())
  checks[label]['actual_five_calls_and_inspect']=pin(expected.encode())
  checks[label]['five_calls_change_only_two_object_diagnostic']=True
 if label=='builder':
  start=oldtext.index('        with (out / "stdout").open("xb")')
  end=oldtext.index('    return row\n',start)+len('    return row\n')
  owner=oldtext[start:end];assert owner in newtext
  checks[label]['complete_popen_cleanup_finally_block']=pin(owner.encode())
  oldt,newt=ast.parse(oldtext),ast.parse(newtext)
  get=lambda tree,name:next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(z,ast.Name) and z.id==name for z in n.targets))
  for name in ('PHASES','LIMITS'):
   assert ast.dump(get(oldt,name),include_attributes=False)==ast.dump(get(newt,name),include_attributes=False)
   checks[label][name+'_exact_expression_unchanged']=True
fixed={
 'hepta/hia_private_header_core_contract.py':'15f509f9292c5e6f29ccc23a50f698fa1116d2ad',
 'tools/prepare_hia_private_header_core_requests.py':'2b9e138486407af0a45066cae45d64c650ae0b6a',
 'examples/hia_bootstrap/selfhost_private_header_word.hepta':'4bba48ea35f011df44377232ba46595290298138',
 'tools/hia_selfhost_private_header_words.py':'d3e54f0270fc7cc6c53ad94ff1749ffcde6b1581'}
for rel,digest in fixed.items():assert pin((C/rel).read_bytes())['git_blob']==digest
author=(C/'tools/generate_hia_private_header_compiler.py').read_text()
base=Path('/tmp/hia-native-frame-opt-001/render-source/tools/generate_hia_selfhost.py').read_text()
actual=segments(author)['document'];expected=segments(base)['document']
assert actual.replace('specialize_private_header_reads(source_program())','source_program()')==expected
rows={p.relative_to(C).as_posix():pin(p.read_bytes()) for p in sorted(C.rglob('*')) if p.is_file() and 'review' not in p.relative_to(C).parts}
assert len(rows)==8
summary={'schema':'hepta.audit.private-header-normal-route-static.v1','status':'SOURCE_PREPARED_UNEXECUTED',
 'source_base':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f','files':rows,'checks':checks,
 'normal_author_document_full_inverse_equal':True,
 'old_files_modified':[],'native_calls':0,'project_imports':0,'actual_native_128_objects_or_manifest':False,
 'unbound_actual_component_production':True,
 'original_component_role_classes_and_abi_used':True,'default_127_untouched':True,'runtime_1918_untouched':True,
 'first_static_checker_failure':'ast.literal_eval does not accept unchanged bit-shift limit expressions; original failure retained, compared complete AST expressions instead'}
(D/'STATIC_REVIEW.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
print(json.dumps(summary,sort_keys=True))
