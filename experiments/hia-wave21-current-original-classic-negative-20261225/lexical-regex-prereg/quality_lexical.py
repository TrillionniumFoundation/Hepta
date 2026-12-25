"""Explicit experimental parser quality and reference harness; no default/authority change."""
import argparse,hashlib,importlib,importlib.util,json,os,resource,sys,time,unittest,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;W=R.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source'
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
def read(p):return json.loads(p.read_bytes())
def ru():
 a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN);return [a.ru_utime,a.ru_stime,b.ru_utime,b.ru_stime]
def snapshot():
 from tools.hia_selfhost_contract import validated_snapshot
 from tools.hia_selfhost_references import digest
 _,m=validated_snapshot();assert len(m)==5497 and digest(m)=='7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90';return m
def host():
 return {'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'uname':list(os.uname()),'affinity':sorted(os.sched_getaffinity(0))}
def load_candidate(name):
 p=D/'candidate_assembly.py';f=read(D/'prereg.json');assert h(p.read_bytes())==f['candidate_module_sha256']
 spec=importlib.util.spec_from_file_location(name,p);mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
def verify_pins():
 f=read(D/'prereg.json');assert h((S/'hepta/hia_agent_assembly.py').read_bytes())==f['original_module_sha256'] and h((D/'candidate_assembly.py').read_bytes())==f['candidate_module_sha256']
 for name,v in f['original_unit_suites'].items():assert h((S/'tests'/name).read_bytes())==v
 assert h((D/'frozen-sources.zip').read_bytes())==f['frozen_source_zip_sha256']
 return f
def error(exc):
 return {'class':type(exc).__name__,'code':getattr(exc,'code',None),'message':str(exc),'line':getattr(exc,'line',None),'column':getattr(exc,'column',None),'source_name':getattr(exc,'source_name',None),'phase':getattr(exc,'phase',None),'source_span':getattr(exc,'source_span',None),'related_locations':getattr(exc,'related_locations',None),'source_sha256':getattr(exc,'source_sha256',None),'source_bytes':getattr(exc,'source_bytes',None),'cause':({'class':type(exc.__cause__).__name__,'code':getattr(exc.__cause__,'code',None),'message':str(exc.__cause__)} if exc.__cause__ is not None else None)}
def observe(call):
 from hepta.hia_program import HIAProgramRejected
 try:return {'status':'accepted','value':call()}
 except HIAProgramRejected as exc:return {'status':'refused','error':error(exc)}
def parser_quality(out,index):
 from hepta import hia_agent_assembly as a
 b=load_candidate('hepta._explicit_lexical_candidate');assert a.verify_program is b.verify_program
 assert b._NAME_RE.pattern==a._NAME and b._NAME_RE.flags==a.re.compile(a._NAME).flags
 assert b._PARAMETER_RE.pattern==rf'({a._NAME})\s*:\s*({a._NAME})' and b._PARAMETER_RE.flags==a.re.compile(rf'({a._NAME})\s*:\s*({a._NAME})').flags
 f=verify_pins();rows=[];before=snapshot()
 if index==-1:
  for name,values in f['direct_lexical_controls'].items():
   if name=='fixed_error_line':continue
   for i,v in enumerate(values):
    x=observe(lambda:getattr(a,name)(v,17));y=observe(lambda:getattr(b,name)(v,17));assert x==y,(name,i,x,y);rows.append({'helper':name,'index':i,'result':x})
 else:
  shard=f['source_shards'][index];by={x['file']:x for x in f['source_roster']}
  with zipfile.ZipFile(D/'frozen-sources.zip') as z:
   for name in shard['files']:
    src=z.read(name);assert h(src)==by[name]['sha256'];source_name='frozen/'+name
    x=observe(lambda:a._parse_assembly_document(src));y=observe(lambda:b._parse_assembly_document(src));assert x==y,(name,'syntax')
    syntax=x if x['status']=='refused' else {'status':'accepted','document_sha256':h(json.dumps(x['value'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())}
    def admitted(mod):
     p=mod.assemble_program(src,source_name=source_name);return p.canonical_bytes.hex()
    x=observe(lambda:admitted(a));y=observe(lambda:admitted(b));assert x==y,(name,'semantic')
    def mapped(mod):
     p,m=mod.assemble_program_with_map(src,source_name=source_name);return {'canonical_bytes_hex':p.canonical_bytes.hex(),'source_map':m}
    u=observe(lambda:mapped(a));v=observe(lambda:mapped(b));assert u==v,(name,'position')
    # Preserve full raw canonical output and original source map or exact refusal once after byte equality.
    j(out/(name+'.json'),{'source_sha256':h(src),'syntax':syntax,'full_semantic':x,'full_source_map':u})
    rows.append({'file':name,'syntax_status':syntax['status'],'semantic_status':x['status'],'source_map_status':u['status'],'exact_raw_result_sha256':h((out/(name+'.json')).read_bytes())})
 assert snapshot()==before and verify_pins()==f
 j(out/'result.json',{'status':'PASS_EXACT_FROZEN_LEXICAL_PARITY','shard':index,'rows':rows,'all_full_verifiers_unchanged':True,'default_unchanged':True})
def install_variant(kind):
 if kind=='A':
  from hepta import hia_agent_assembly as original
  assert h(Path(original.__file__).read_bytes())==read(D/'prereg.json')['original_module_sha256'];return
 import hepta
 mod=load_candidate('hepta.hia_agent_assembly');hepta.hia_agent_assembly=mod
 from hepta.hia_program import verify_program
 assert mod.verify_program is verify_program
def unit_quality(out,kind):
 f=verify_pins();install_variant(kind);before=snapshot()
 names=['tests.'+n.removesuffix('.py') for n in f['original_unit_suites']]
 loader=unittest.TestLoader();suite=loader.loadTestsFromNames(names)
 with (out/'unit.log').open('w') as stream:r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 assert snapshot()==before and verify_pins()==f
 j(out/'result.json',{'status':'PASS' if r.wasSuccessful() else 'FAIL','kind':kind,'tests_run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped),'original_verifier_unchanged':True})
 if not r.wasSuccessful():raise AssertionError('original unit suite failed')
def reference(out,family,kind):
 f=verify_pins();hs=host()
 # Same full original source before/after and fresh independent original author,
 # explicit candidate parser source pin separate; never fabricate an original
 # source-bound reference admission envelope for a modified module.
 t0=time.monotonic_ns();u0=ru();install_variant(kind);before=snapshot()
 from tools.hia_selfhost_references import BUILDERS
 mod,name=BUILDERS[family];builder=getattr(importlib.import_module(mod),name);ref=builder()
 after=snapshot();assert before==after
 raw=(json.dumps(ref,sort_keys=True,indent=2)+'\n').encode()
 (out/'actual-reference.json').write_bytes(raw);assert h(raw)==f['prior_exact_reference_payloads'][family]['sha256'] and raw==(D/(family+'-prior-reference.json')).read_bytes()
 wall=time.monotonic_ns()-t0;u1=ru()
 assert host()==hs and verify_pins()==f
 j(out/'result.json',{'status':'PASS_EXACT_REFERENCE','family':family,'kind':kind,'host':hs,'original_source_manifest_exact':True,'explicit_parser_sha256':f['original_module_sha256'] if kind=='A' else f['candidate_module_sha256'],'payload_sha256':h(raw),'wall_ns':wall,'process_cpu_seconds_components':[y-x for x,y in zip(u0,u1)],'current_admission':False,'no_original_envelope_claim':True})
def main(a):
 sys.path.insert(0,str(S));d=a.out.resolve()
 if a.inside:
  if a.mode=='parser':parser_quality(d,a.shard)
  elif a.mode=='unit':unit_quality(d,a.kind)
  else:reference(d,a.family,a.kind)
 else:
  d.mkdir();from tools.hia_selfhost_process_owner import run_owned
  cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--mode',a.mode,'--out',str(d),'--shard',str(a.shard),'--family',a.family,'--kind',a.kind,'--inside']
  r=run_owned(cmd,cwd=str(d),env={'PATH':'/usr/bin:/bin','HOME':str(d),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.raw',stderr_path=d/'stderr.raw',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(r['returncode'],r['cleanup'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('parser','unit','reference'),required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--shard',type=int,default=-1);p.add_argument('--family',choices=('signed','scalar-casts','names'),default='signed');p.add_argument('--kind',choices=('A','B'),default='A');p.add_argument('--inside',action='store_true');main(p.parse_args())
