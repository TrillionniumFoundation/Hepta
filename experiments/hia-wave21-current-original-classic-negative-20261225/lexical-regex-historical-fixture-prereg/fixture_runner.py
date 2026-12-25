"""Separate exact dependency-corrected environment; unchanged frozen original quality runner."""
import argparse,hashlib,importlib,importlib.metadata,json,runpy,sys
from pathlib import Path
D=Path(__file__).resolve().parent;L=D.parent;W=L.parent.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source';P=D/'projection'
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def verify():
 f=read(D/'corrected-prereg.json');assert h((L/'prereg.json').read_bytes())==f['original_prereg_sha256'] and h((L/'quality_lexical.py').read_bytes())==f['unchanged_runner_sha256'] and h((L/'candidate_assembly.py').read_bytes())==f['unchanged_candidate_sha256']
 assert h((D/'dependency-custody.json').read_bytes())==f['dependency_custody_sha256'] and h((D/'dependency-projection.zip').read_bytes())==f['dependency_projection_sha256']
 dep=read(D/'dependency-custody.json');files={str(p.relative_to(P)):p for p in P.rglob('*') if p.is_file()};assert set(files)==set(dep['projection_files'])
 for rel,p in files.items():
  v=dep['projection_files'][rel];b=p.read_bytes();assert len(b)==v['bytes'] and h(b)==v['sha256'] and p.stat().st_mode&0o777==v['mode']
 assert h(Path(sys.executable).resolve().read_bytes())==f['interpreter_sha256'] and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
 assert all('site-packages' not in x for x in sys.path)
 return f,dep
def verify_fixture():
 f=read(D/'fixture-prereg.json');assert h((D/'corrected-prereg.json').read_bytes())==f['corrected_prereg_sha256'];assert h((D/'corrected_runner.py').read_bytes())==f['corrected_runner_sha256']
 for row in f['fixture_files']:
  x=W/row['path'];assert x.is_file() and x.stat().st_size==row['bytes'] and h(x.read_bytes())==row['sha256']
 return f
def main(a):
 d=a.out.resolve();f,dep=verify();fixture=verify_fixture()
 if a.inside:
  import os
  assert not any(k.startswith('HEPTA_') for k in os.environ)
  if a.mode=='unit':
   os.environ['HEPTA_HIA_CLI_DEVELOPMENT_MANIFEST']=str(W/'hia-recovered-common-cli-1225/cli/manifest.json')
   os.environ['HEPTA_HIA_CLI_FIXTURE_EVIDENCE']=str(d/'cli-fixture')
  sys.path.insert(0,str(P));loaded={}
  for name in ('jsonschema','attrs','attr','referencing','rpds','rpds.rpds','jsonschema_specifications','typing_extensions'):
   mod=importlib.import_module(name);p=Path(mod.__file__).resolve();assert p.is_relative_to(P);rel=str(p.relative_to(P));v=dep['projection_files'][rel];assert h(p.read_bytes())==v['sha256'];loaded[name]={'relative_origin':rel,'sha256':v['sha256']}
  versions={n:importlib.metadata.version(n) for n in dep['installed_environment']};assert all(versions[n]==x['version'] for n,x in dep['installed_environment'].items())
  (d/'dependency-origins.json').write_text(json.dumps({'versions':versions,'modules':loaded,'projection_sha256':f['dependency_projection_sha256'],'isolated_no_site':True},sort_keys=True,indent=2)+'\n')
  script=L/'quality_lexical.py';sys.argv=[str(script),'--mode',a.mode,'--out',str(d),'--kind',a.kind,'--family',a.family,'--inside']
  try:runpy.run_path(str(script),run_name='__main__')
  finally:verify();verify_fixture()
  result=read(d/'result.json')
  if a.mode=='unit':
   assert result['tests_run']==77 and result['skipped']==result['errors']==result['failures']==0
   observed=read(d/'cli-fixture/observations.json');assert observed['scope']=='EXPLICIT_DEVELOPMENT_ONLY' and len(observed['observations'])==10 and not observed['whole_native_delivery_qualified']
 else:
  d.mkdir();sys.path.insert(0,str(S));from tools.hia_selfhost_process_owner import run_owned
  cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--mode',a.mode,'--kind',a.kind,'--family',a.family,'--out',str(d),'--inside']
  r=run_owned(cmd,cwd=str(d),env={'PATH':'/usr/bin:/bin','HOME':str(d),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.raw',stderr_path=d/'stderr.raw',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(r['returncode'],r['cleanup'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('unit','reference'),required=True);p.add_argument('--kind',choices=('A','B'),required=True);p.add_argument('--family',choices=('signed','scalar-casts','names'),default='signed');p.add_argument('--out',type=Path,required=True);p.add_argument('--inside',action='store_true');main(p.parse_args())
