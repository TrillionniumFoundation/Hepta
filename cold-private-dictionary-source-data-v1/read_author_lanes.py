"""Run exact development policy-source functions with pinned pure helper modules.
This is a source construction fixture, not a full-checkout/native qualification.
"""
from pathlib import Path
import ast,hashlib,importlib.util,json,re,sys,time,types
ROOT=Path(__file__).resolve().parent
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
for row in json.loads((ROOT/'reference-inputs.json').read_text()):
 assert pin((ROOT/'reference'/row['path']).read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')},row['path']
package=types.ModuleType('tools');package.__path__=[];sys.modules['tools']=package
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
codec=module('tools.hia_cold_codec_loops',ROOT/'candidate/tools/hia_cold_codec_loops.py')
byte_loops=module('tools.hia_cold_byte_loops',ROOT/'reference/tools/hia_cold_byte_loops.py')
frame=module('tools.hia_cold_driver_frame',ROOT/'reference/tools/hia_cold_driver_frame.py')
memo=module('tools.hia_cold_chunk_digest_memo',ROOT/'reference/tools/hia_cold_chunk_digest_memo.py')
fixed=module('tools.hia_cold_fixed_write_groups',ROOT/'before/tools/hia_cold_fixed_write_groups.py')
backref=module('tools.hia_cold_journal_backrefs',ROOT/'reference/tools/hia_cold_journal_backrefs.py')
def assignments(path,selected,env):
 tree=ast.parse(path.read_text())
 for node in tree.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in selected:
   exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
 return env
legacy=assignments(ROOT/'reference/tools/generate_hia_cold_qualification_codec.py',{'MAGIC','CODEC'},{})
lz=assignments(ROOT/'reference/tools/generate_hia_cold_qualification_codec_lz.py',{'MAGIC','LEGACY','LZ','CODEC'},
               {'ORIGINAL_CODEC':legacy['CODEC'],'LEGACY_MAGIC':legacy['MAGIC']})
release=assignments(ROOT/'reference/tools/generate_hia_release_owner.py',{'POLICY'},{})
def author(path):
 raw=path.read_text();tree=ast.parse(raw)
 env=dict(ast=ast,re=re,CODEC=lz['CODEC'],BACKREF_HELPERS=backref.HELPERS,
          RELEASE_HELPERS=release['POLICY'],accelerate=byte_loops.accelerate,
          specialize=codec.specialize,guarded_driver_frame=frame.guarded_driver_frame)
 for node in tree.body:
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('SOURCE','HELPERS') for t in node.targets):
   exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
 node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='policy_source')
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
 return env['policy_source']
before=author(ROOT/'before/tools/generate_hia_cold_qualification_driver.py')
after=author(ROOT/'candidate/tools/generate_hia_cold_qualification_driver.py')
start=time.monotonic_ns();results=[]
out=ROOT/'source-variants';out.mkdir(exist_ok=False)
for word in (False,True):
 for memoized in (False,True):
  old=before(word=word,digest_memo=memoized);new=after(word=word,digest_memo=memoized)
  name='word-'+str(word)+'-digest-'+str(memoized)
  (out/(name+'.before.txt')).write_text(old);(out/(name+'.after.txt')).write_text(new)
  if word and memoized:
   assert old==(ROOT/'current-policy.txt').read_text()
   assert new==(ROOT/'candidate-policy.txt').read_text()
   assert codec.original_word_dictionary(new)==old
  else:assert old==new
  results.append(dict(word=word,digest_memo=memoized,before=pin(old.encode()),after=pin(new.encode()),equal=old==new))
report=dict(schema='hepta.private-word-dictionary-exact-author-lanes.v1',development_source_fixture_only=True,
 actual_before_after_policy_source_functions=True,actual_pinned_helper_function_sources=True,
 native_executed=False,source_variants=results,historical_three_lanes_full_byte_equal=True,
 original_codec_three_tests_not_run=True,elapsed_ns=time.monotonic_ns()-start)
(ROOT/'author-lanes.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
