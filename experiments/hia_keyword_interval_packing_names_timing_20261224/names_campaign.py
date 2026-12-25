"""Explicit scoped original two-label names A/B; no matching candidate cold or default claim."""
import pathlib,sys,json,hashlib,shutil,resource,time,math,subprocess,zipfile,importlib.util,inspect,os
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path;home=P(__file__).resolve().parent;root=P('/tmp/hia24d-current/2017-cold.cold/source');sys.path[:0]=[str(home),str(root)]
from tools import qualify_hia_selfhost as legacy,qualify_hia_selfhost_keyword_bundle as kw,generate_hia_selfhost_keyword_modules as author
from tools.build_hia_selfhost_keyword_bundle import require_cold
sha=lambda b:hashlib.sha256(b).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(ok,m):
 if not ok:raise ValueError(m)
def dump(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def load(p):return json.loads(p.read_bytes())
# Exact current original runner inverse; original child source unmodified and current original source manifest remains a host identity, never candidate source qualification.
original=inspect.getsource(kw._run_family).rstrip('\n');saved=(home/'original-run-family.py').read_text().rstrip('\n');need(original==saved,'original names family runner moved/changed');selected=(home/'explicit-run-family.py').read_text();node=selected[selected.index('def explicit_run_family'):].rstrip('\n');inverse=node.replace('def explicit_run_family(directory,family,label,compiler,manifest,component_pins,archives,activity,explicit_source):','def _run_family(directory,family,label,compiler,manifest,component_pins,archives,activity):',1).replace('    inputs["source"]=pin(explicit_source)','    inputs["source"]=pin(ROOT/SOURCE_PATHS["semantic"])',1);need(inverse==saved,'exact explicit semantic source pin only wrapper change')
spec=importlib.util.spec_from_file_location('explicit_names_family_runner',home/'explicit-run-family.py');runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)

def verified_setup(setup,profile):
 record=load(setup/'setup.json');need(record['status']=='SCOPED_EXACT_NAMES_INPUT_SETUP_PASS','actual scoped names setup not completed');profile_record=record['profiles'][profile];selected=setup/profile/'inputs'
 for k,v in profile_record['selected_inputs'].items():f=selected/k;need(f.is_file() and sha(f.read_bytes())==v['sha256'] and f.stat().st_size==v['bytes'] and f.stat().st_mode&511==v['mode'],'exact selected original/candidate fixed input '+k)
 return profile_record,selected

def cpu_usage():
 a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN);return round((a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime)*1e9)

def phase_semantics(phase_dir,label):
 report=load(phase_dir/f'phase-names-{label}.json');receipt=load(phase_dir/f'phase-names-{label}.process.json');need(report['status']=='PASS' and all(report['checks'].values()) and sha((phase_dir/f'phase-names-{label}.json').read_bytes())==receipt['report_sha256'],'actual original names phase report and every check pass');arc=P(receipt['raw_artifacts']['archive']);need(sha(arc.read_bytes())==receipt['raw_artifacts']['archive_sha256'],'original sealed phase raw archive identity')
 direct={};ordinary={};recurrence={}
 with zipfile.ZipFile(arc) as z:
  m=z.read('HIA_ARCHIVE_MANIFEST.json');need(sha(m)==receipt['raw_artifacts']['manifest_sha256'],'original sealed manifest unchanged');man=json.loads(m)
  for n in z.namelist():
   if not n.endswith('.receipt.json'):continue
   raw=z.read(n);need(sha(raw)==man['files'][n]['sha256'],'actual direct receipt raw hash');r=json.loads(raw)
   if type(r.get('native_elapsed_ns')) is not int:continue
   fields=('input_sha256','output_sha256','produced_sha256','source_unchanged','output_unchanged','result_u64','core_u32','abi_status','status','return_encoding','workspace_header','limits','format','input_bytes','produced_bytes')
   v={k:r.get(k) for k in fields};direct[n]=v;name=n.split('/')[-1]
   if '-alpha-R' in name or '-module-R' in name or '-alpha-E' in name:recurrence[n]=v
   else:ordinary[n]=v
 # Ordinary original direct compiler and observation inputs/status/full emitted output exact across old/new profiles. Complete workspace header can differ only if actual data changes (refuse), no omitted field changes.
 need(len(ordinary)==356,'exact ordinary native case inventory for original names label');need(len(recurrence)==18,'complete component recurrence+delivery original native receipt inventory')
 return {'label':label,'checks':report['checks'],'fixture_inventory':report['fixture_inventory'],'ordinary':ordinary,'direct':direct,'recurrence':recurrence,'worker_wall_ns':receipt['wall_elapsed_ns'],'body_ns':report['elapsed_ns'],'archive_sha256':receipt['raw_artifacts']['archive_sha256'],'report_sha256':receipt['report_sha256'],'component_image_sha256':report['component_image_sha256'],'input_sha256':report['input_sha256']}

def arm(setup,profile,out):
 pr,selected=verified_setup(setup,profile);out.mkdir();compiler=P('/tmp/hia24d-current/2017-cold.cold/qualification.evidence/B3.image.bin');cold=P('/tmp/hia24d-current/2017-cold.json');manifest,raw,coldraw=require_cold(compiler,cold);identity=legacy._phase_manifest_digest(manifest);need(identity==pr['source_manifest_sha256'],'exact original host source identity unchanged')
 for k in ('modified-selfhost.hepta','independent-keyword-names-reference.json',legacy.PHASE_REFERENCE_FILES['names'],'native-observer.elf'):
  f=selected/k;q=out/k;shutil.copyfile(f,q);q.chmod(f.stat().st_mode&511);need(q.read_bytes()==f.read_bytes(),'exact scoped input copy')
 explicit_source=selected/'selected-semantic.hepta';need(sha(explicit_source.read_bytes())==pr['explicit_semantic_source_sha256'],'exact selected explicit compiler source')
 # Both actual original/modified names workers, exactly two slots and one unchanged archive lane.
 def worker(label,g,activity,archives):
  try:
   activity.record('worker_started');pins={k:kw.pin(selected/(g+'-'+k+'.image.bin')) for k in author.SOURCE_PATHS};return runner.explicit_run_family(out,'names',label,selected/(g+'-bundle.image.bin'),manifest,pins,archives,activity,explicit_source)
  except BaseException as e:activity.fail(e);raise
 t=time.monotonic_ns();u=cpu_usage()
 with legacy._PhaseArchivePool() as archives:
  with ThreadPoolExecutor(max_workers=2) as pool:
   scheduled=[]
   for label,g in (('original','B3'),('modified','M3')):
    activity=kw._PhaseActivity(out,'names',label,identity);future=pool.submit(worker,label,g,activity,archives);scheduled.append(('names',label,future))
   result=legacy._collect_qualification_phases(out,scheduled)
 cpu=cpu_usage()-u;wall=time.monotonic_ns()-t
 need(len(result)==2 and all(r[0]['status']=='PASS' for r in result),'actual original unmodified names workers fail');need(require_cold(compiler,cold)==(manifest,raw,coldraw),'original host source/B3/cold unchanged');verified_setup(setup,profile)
 sem={label:phase_semantics(out,label) for label in ('original','modified')};dump(out/'result.json',{'status':'SCOPED_EXACT_NAMES_TWO_WORKER_PASS','profile':profile,'host_original_source_manifest_sha256':identity,'explicit_semantic_source_sha256':pr['explicit_semantic_source_sha256'],'explicit_modified_source_sha256':pr['explicit_modified_source_sha256'],'wall_ns':wall,'cpu_ns':cpu,'phases':sem,'original_max_two_workers':True,'matching_candidate_cold':False,'whole_keyword_qualified':False,'default_changed':False,'authority':'DENY_ALL'})

def campaign(setup,side,out):
 out.mkdir();order=('old','new','new','old') if side=='ABBA' else ('new','old','old','new');rows=[];same={};ordinary=None
 for i,profile in enumerate(order):
  d=out/f'{i}-{profile}';cmd=[sys.executable,'-I','-S','-B',str(P(__file__).resolve()),'--setup',str(setup),'--arm',profile,'--output',str(d)];proc=subprocess.run(cmd,cwd=out,capture_output=True);(out/f'{i}-{profile}.stdout.log').write_bytes(proc.stdout);(out/f'{i}-{profile}.stderr.log').write_bytes(proc.stderr);need(proc.returncode==0,'actual scoped names arm refused; preserve without retry');r=load(d/'result.json');need(r['status']=='SCOPED_EXACT_NAMES_TWO_WORKER_PASS','actual names complete two-worker report');sem={k:{x:v[x] for x in ('checks','fixture_inventory','direct','component_image_sha256','input_sha256')} for k,v in r['phases'].items()};ord_sem={k:{x:v[x] for x in ('checks','fixture_inventory','ordinary')} for k,v in r['phases'].items()}
  if profile in same:need(same[profile]==sem,'same-image repeated profile actual semantic receipts differ')
  else:same[profile]=sem
  if ordinary is not None:need(ordinary==ord_sem,'actual old/new ordinary same-input names checks/output/receipt semantics differ')
  else:ordinary=ord_sem
  rows.append({'arm':i,'profile':profile,'wall_ns':r['wall_ns'],'cpu_ns':r['cpu_ns'],'result_sha256':sha((d/'result.json').read_bytes()),'ordinary_semantic_sha256':sha(enc(ord_sem)),'profile_full_native_semantic_sha256':sha(enc(sem))})
 pairs=[]
 for i,j in (((0,1),(3,2)) if side=='ABBA' else ((1,0),(2,3))):
  a,b=rows[i],rows[j];need(a['profile']=='old' and b['profile']=='new','predeclared pair order');pairs.append({'old_arm':i,'new_arm':j,'saved_wall_ns':a['wall_ns']-b['wall_ns'],'wall_ratio':b['wall_ns']/a['wall_ns'],'cpu_ratio':b['cpu_ns']/a['cpu_ns']})
 dump(out/'result.json',{'status':'SCOPED_NAMES_CAMPAIGN_COMPLETE','order':side,'rows':rows,'pairs':pairs,'all_original_names_checks_and_exact_ordinary_input_output_receipts':True,'same_image_profile_native_receipt_cases_exact':True,'original_max_workers':2,'whole_keyword_qualified':False,'default_changed':False,'authority':'DENY_ALL'})

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--setup',type=P,required=True);p.add_argument('--output',type=P,required=True);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--arm',choices=('old','new'));g.add_argument('--campaign',choices=('ABBA','BAAB'));a=p.parse_args()
 if a.arm:arm(a.setup.resolve(),a.arm,a.output.resolve())
 else:campaign(a.setup.resolve(),a.campaign,a.output.resolve())
