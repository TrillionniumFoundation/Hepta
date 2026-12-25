"""Separate non-timed independent original/candidate before-B1 names/reference setup."""
import pathlib,sys,json,hashlib,shutil,secrets
P=pathlib.Path;home=P(__file__).resolve().parent;root=P('/tmp/hia24d-current/2017-cold.cold/source');sys.path[:0]=[str(home),str(root)]
from tools import qualify_hia_selfhost as legacy,qualify_hia_selfhost_keyword_bundle as kw,generate_hia_selfhost_keyword_modules as author,hia_selfhost_keyword_names as names
from tools.build_hia_selfhost_keyword_bundle import require_cold
from tools.hia_evidence_archive import OWNER,archive_completed_stage,verify_archive
sha=lambda b:hashlib.sha256(b).hexdigest();enc=lambda x:(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def need(ok,m):
 if not ok:raise ValueError(m)
def dump(f,x):f.write_bytes(enc(x))
def load(f):return json.loads(f.read_bytes())
out=P(sys.argv[1]);out.mkdir();compiler=P('/tmp/hia24d-current/2017-cold.cold/qualification.evidence/B3.image.bin');cold=P('/tmp/hia24d-current/2017-cold.json');manifest,classic_raw,coldraw=require_cold(compiler,cold);need(sha(classic_raw)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and sha(coldraw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','exact current admitted source and B3');old_sources={k:(root/v).read_bytes() for k,v in author.SOURCE_PATHS.items()};new_sources={**old_sources,'semantic':(home.parent/'preflight-fixed/new-semantic.hepta').read_bytes()};need(sha(old_sources['semantic'])=='d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942' and sha(new_sources['semantic'])=='293d726dca06737f08814f341cd4eb8d731164350866ca942942ffab046e3e49','exact previously actual verified source candidate')
prior_ordinary=load(home.parent/'actual-run/candidate/original-inputs/independent-keyword-names-reference.json')['ordinary'];rows={}
for profile,sources in (('old',old_sources),('new',new_sources)):
 d=out/profile;d.mkdir();stage=d/'stage';stage.mkdir();selection=d/'inputs';selection.mkdir();token=secrets.token_hex(32);(stage/OWNER).write_text(token);modified={**sources,'semantic':legacy.mutate_compiler(sources['semantic'])}
 # All original ordinary VM admissions are freshly produced, separately per profile, and exact historical ordinary rows retained. All source-specific component fixtures before B1.
 ordinary=names.independent_ordinary_reference();need(names.ordinary_reference(ordinary)==prior_ordinary,'fresh exact original ordinary names reference differs');ordinary_raw=enc(ordinary);component=names._prepare_reference(sources,modified,ordinary,ordinary_raw);payload={'schema':names.ORACLE_SCHEMA,'before_B1':True,'ordinary_reference':ordinary,'component_reference':component}
 names.materialize_reference(payload,stage/legacy.PHASE_REFERENCE_FILES['names'],stage/'independent-keyword-names-reference.json');dump(stage/'independent-keyword-names-oracle-reference.json',payload);(stage/'selected-semantic.hepta').write_bytes(sources['semantic']);(stage/'modified-selfhost.hepta').write_bytes(modified['semantic']);reference=kw.observer_reference();dump(stage/'independent-native-observer-reference.json',reference)
 need(legacy.NATIVE_OBSERVER is None,'original pre-observer generation transport unchanged');previous=compiler;generations=[]
 for label in ('B1','B2','B3','M1','M2','M3'):
  s=sources if label.startswith('B') else modified;imgs,bundle,r=kw.generation(stage,label,previous,s);generations.append(r);previous=bundle
 for k in author.SOURCE_PATHS:
  v=[r['components'][k]['sha256'] for r in generations];need(v[0]==v[1]==v[2] and v[3]!=v[4]==v[5],'original exact component recurrence and modified literal causality '+profile+' '+k)
 v=[r['bundle']['sha256'] for r in generations];need(v[0]==v[1]==v[2] and v[3]!=v[4]==v[5]!=v[2],'actual original own bundle recurrence and modified causality '+profile)
 observer,observer_receipt=kw.build_observer(stage,stage/'B3-bundle.image.bin',reference);need(sha(observer.read_bytes())==reference['expected_image_sha256'],'actual native observer exact independent reference')
 if profile=='old':need(v[2]=='a834f44da472b4c5d27d3ee733395f7254350b7030a94c19def916b250716d2d','exact original archived B3 bundle')
 else:need(v[2]=='79213962a0ccc93a716a6a42821b7b1283d51d08d08bedab930d5fe2ea054b50','exact prior actual candidate B1/B2 bundle')
 files=['selected-semantic.hepta','modified-selfhost.hepta','independent-keyword-names-oracle-reference.json','independent-keyword-names-reference.json',legacy.PHASE_REFERENCE_FILES['names'],'independent-native-observer-reference.json','native-observer.elf']+[f'{g}-{k}.image.bin' for g in ('B3','M3') for k in (*author.SOURCE_PATHS,'bundle')]
 selected={}
 for name in files:
  f=stage/name;q=selection/name;raw=f.read_bytes();q.write_bytes(raw);q.chmod(f.stat().st_mode&511);need(q.read_bytes()==raw,'exact selected input copy');selected[name]={'sha256':sha(raw),'bytes':len(raw),'mode':q.stat().st_mode&511}
 # Archive only this fresh actual setup stage, not any prior immutable evidence.
 r=archive_completed_stage(stage,token);arc=P(r['archive']);m=verify_archive(arc);need(sha(arc.read_bytes())==r['archive_sha256'] and sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())==r['manifest_sha256'],'actual setup archive custody')
 rows[profile]={'profile':profile,'source_manifest_sha256':legacy._phase_manifest_digest(manifest),'explicit_semantic_source_sha256':sha(sources['semantic']),'explicit_modified_source_sha256':sha(modified['semantic']),'ordinary_reference_sha256':sha(ordinary_raw),'before_B1_component_reference_sha256':sha(enc(component)),'all_original_component_reference_fixture_core_admissions':12,'selected_inputs':selected,'generation_receipts':generations,'observer_build':observer_receipt,'archive':r,'qualification_authority':False}
 dump(d/'setup.json',rows[profile])
need(rows['old']['ordinary_reference_sha256']==rows['new']['ordinary_reference_sha256'],'exact independent original ordinary references across profiles');need(require_cold(compiler,cold)==(manifest,classic_raw,coldraw),'original current host source/B3/cold identity unchanged');dump(out/'setup.json',{'status':'SCOPED_EXACT_NAMES_INPUT_SETUP_PASS','profiles':rows,'matching_candidate_cold':False,'default_changed':False,'authority':'DENY_ALL','timing_scored':False})
