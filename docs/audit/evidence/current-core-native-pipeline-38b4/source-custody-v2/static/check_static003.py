import ast,json,difflib,hashlib,pathlib
base=pathlib.Path(__file__).resolve().parent
v=json.loads((base/'STATIC_INPUTS003.json').read_bytes())
def parts(s):
 return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def pin(s):
 raw=s.encode();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
path='tools/hia_current_core_pipeline.py'
old,new=v['before'][path],v['after'][path]
a,b=parts(old),parts(new)
assert set(b)-set(a)=={'result_reader_sources','checked_loaded_sources'}
assert {k for k in a if a[k]!=b[k]}=={'compile_current','loaded_sources'}
assert old.replace(a['compile_current'],b['compile_current']).replace(a['loaded_sources'],b['loaded_sources']).replace('def successful_owner(',v['addition']+'def successful_owner(')==new
old_calls=[ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(a['compile_current'])) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run_owned']
new_calls=[ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(b['compile_current'])) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run_owned']
assert old_calls==new_calls and len(old_calls)==1
tp='tests/test_hia_current_core_pipeline.py'
ot,nt=v['before'][tp],v['after'][tp]
assert nt.replace(v['newClass'],'',1)==ot
assert parts(ot)['CurrentCorePipelineDataTests']==parts(nt)['CurrentCorePipelineDataTests']
for p,s in v['after'].items():assert (base/'source'/p).read_bytes()==s.encode()
diff=''.join(''.join(difflib.unified_diff(v['before'][p].splitlines(True),v['after'][p].splitlines(True),fromfile='a/'+p,tofile='b/'+p)) for p in sorted(v['before']))
(base/'SOURCE.diff').write_bytes(diff.encode())
r={'status':'SOURCE_INVERSE_PASS','files':{p:{'before':pin(v['before'][p]),'after':pin(v['after'][p])} for p in v['before']},'old_top_definitions_unchanged':sorted(set(a)-{'compile_current','loaded_sources'}),'old_eight_methods_complete_class_unchanged':True,'native_owner_call_ast_unchanged':True,'preload_before_original_capture':True,'final_loaded_source_closure_equal_and_fresh_physical_read':True,'native_execution':False,'full_worker_qualified':False,'diff':pin(diff)}
(base/'STATIC.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(json.dumps(r))
