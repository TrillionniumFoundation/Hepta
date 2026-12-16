"""Correct the complete historical A5 tail fact without any component execution."""
from pathlib import Path
import ast, difflib, hashlib, json
P=Path('/tmp/hia-private-header-core128-001')
OLD=P/'ordinary-experiment-v1';NEW=P/'ordinary-experiment-v2'
NEW.mkdir(mode=0o700)
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(j):return (json.dumps(j,sort_keys=True,indent=2)+'\n').encode()
def write(p,b):
 with p.open('xb') as f:f.write(b)
reviews={}
for case in ('original','candidate'):
 src=OLD/case;dst=NEW/case;dst.mkdir(mode=0o700)
 cfg=json.loads((src/'INPUTS.json').read_bytes());oldcp=pin((src/'INPUTS.json').read_bytes())
 assert cfg['recovery']['historical_monolithic_output_fill']==0
 cfg['recovery']['historical_monolithic_output_fill']=165
 cp=pin(wire(cfg));write(dst/'INPUTS.json',wire(cfg))
 for n in ['HOST_INTERPRETER.json','observation_io.py']:write(dst/n,(src/n).read_bytes())
 write(dst/'prepare_local_inputs.py',Path(__file__).read_bytes())
 dec=json.loads((src/'DECLARED_INPUTS.json').read_bytes());dec['inputs']=cp
 write(dst/'DECLARED_INPUTS.json',wire(dec))
 for label,name in [('OBSERVER','observe_compiler.py'),('PHASE','component_phase.py')]:
  old=(src/name).read_text();new=old
  changes=[{'before':'INPUTS_PIN = '+json.dumps(oldcp,sort_keys=True,separators=(',',':')),
            'after':'INPUTS_PIN = '+json.dumps(cp,sort_keys=True,separators=(',',':')),'count':1}]
  if label=='OBSERVER':
   changes.extend([
    {'before':'out = Path('+json.dumps(str(src/'attempt001'))+')','after':'out = Path('+json.dumps(str(dst/'attempt001'))+')','count':1},
    {'before':"full_output != reference + b'\\0' * ((1 << 20) - len(reference))",
     'after':"full_output != reference + b'\\xa5' * ((1 << 20) - len(reference))",'count':1}])
  for r in changes:
   assert new.count(r['before'])==r['count']
   new=new.replace(r['before'],r['after'])
  ast.parse(new);write(dst/name,new.encode())
  combined=json.loads((src/(label+'_REPLACEMENTS.json')).read_bytes())+changes
  orig=(P/'ordinary-original'/name).read_text();forward=orig
  for r in combined:
   assert forward.count(r['before'])==r['count'];forward=forward.replace(r['before'],r['after'])
  assert forward==new
  back=new
  for r in reversed(combined):
   assert back.count(r['after'])==r['count'];back=back.replace(r['after'],r['before'])
  assert back==orig
  write(dst/(label+'_REPLACEMENTS.json'),wire(combined))
  write(dst/(label+'.diff'),''.join(difflib.unified_diff(orig.splitlines(True),new.splitlines(True),fromfile='ordinary-original/'+name,tofile='v2/'+case+'/'+name)).encode())
  write(dst/(label+'_V2.diff'),''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='v1/'+case+'/'+name,tofile='v2/'+case+'/'+name)).encode())
 names={'INPUTS.json','DECLARED_INPUTS.json','prepare_local_inputs.py','observation_io.py','component_phase.py','observe_compiler.py','HOST_INTERPRETER.json'}
 write(dst/'OBSERVER_FILES.json',wire({'schema':'hepta.audit.private-header.compiler-observer-files.v1','files':{n:pin((dst/n).read_bytes()) for n in sorted(names)}}))
 review=json.loads((src/'STATIC_REVIEW.json').read_bytes());review['inputs']=cp
 review['observer']=pin((dst/'observe_compiler.py').read_bytes());review['phase']=pin((dst/'component_phase.py').read_bytes())
 review['v1_data_reader_failure_preserved']=pin((OLD/'FROZEN_READBACK.json').read_bytes())
 review['correction']='The complete retained HIAOBR02 output tail is A5, not zero; original files are unchanged.'
 review['attempt_exists']=(dst/'attempt001').exists();assert not review['attempt_exists']
 write(dst/'STATIC_REVIEW.json',wire(review));reviews[case]=review
 raw=Path(cfg['monolithic_originals']['stdout']['path']).read_bytes();n=cfg['actual_input']['bytes'];ref=Path(cfg['reference_path']).read_bytes()
 assert raw[24+n:24+n+(1<<20)]==ref+b'\xa5'*((1<<20)-len(ref))
write(NEW/'OBSERVER_BINDINGS.json',wire(reviews))
write(NEW/'CORRECTION.json',wire({'schema':'hepta.audit.private-header-frozen-observer-correction.v1','v1_reader':pin((OLD/'FROZEN_READBACK.json').read_bytes()),'v1_failed_before_product_calls':True,'new_product_calls':0,'actual_both_full_HIAOBR02_output_tails_equal_A5':True,'old_source_and_normal_selector_unchanged':True,'budgets_unchanged':True,'v1_drafts_preserved':True}))
print(json.dumps({c:{k:r[k] for k in ['inputs','observer','phase','attempt_exists']} for c,r in reviews.items()},sort_keys=True))
