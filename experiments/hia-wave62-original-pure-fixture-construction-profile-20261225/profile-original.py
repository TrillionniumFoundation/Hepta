"""One exact original W57 pure construction profile. No verification or execution."""
if not __debug__:raise SystemExit('assertions required')
import cProfile,gzip,hashlib,json,os,pstats,sys,time
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent
R=Path('<W57-original-source>')
CORPUS=Path('<authentic-restored-corpus>')
OUT=W/'actual-first'
H=lambda b:hashlib.sha256(b).hexdigest()
CAN=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
SUPPORT='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
PY='c08e67fa3fd6865386a70c557484e76703c72067208f97d70aadccbf7169a86c'
BATCH='849b0c016b9c890695d6437cc6de0535309b1e130c19515bc4e468b4e35f8bfe'
CORPUS_PINS={'signed':('9ed1908878067c81ca0eff16629a0022045f460790809831f8737c3909a1b2f7','9173097ab604e5fb04fda2a14ea037d5d9e040aaa2b61b792c159a3bd2be3a74',557,52),'scalar-casts':('3580f8bf97084daee80d79c0fdd29a49fda537aa82cae75f6bf9ef349c2f45bd','46247c837dbf4925d0d0e5d3bda234079ee19766f82c1f5b25b4f8e7073d4a72',686,58)}
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.version_info[:3]==(3,14,4)
assert os.environ.get('PATH')=='' and H(Path(sys.executable).read_bytes())==PY
rawsupport=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();assert H(rawsupport)==SUPPORT
pins=json.loads(rawsupport)['source_identity']['files']
assert H(CAN({**pins,'docs/HIA_SELFHOST_CORE_SUPPORT.json':SUPPORT}))=='cf3b9fd78ed07394f83ff0dbf2a98f08614641bf4b1fd101afd979b6e0a33c77'
for p in ('tools/hia_selfhost_batch.py','tools/hia_selfhost_signed_cases.py','tools/hia_selfhost_scalar_casts.py','tools/hia_selfhost_bulk.py','tools/hia_selfhost_multi_results.py','tools/hia_selfhost_cases.py','hepta/hia_agent_assembly.py'):
 assert H((R/p).read_bytes())==pins[p],p
assert pins['tools/hia_selfhost_batch.py']==BATCH
# The prior restore receipt establishes exact original archive member custody.
restore=ROOT/'hia-wave57-cold-pure-fixture-cost-audit/CORPUS-RESTORATION.json'
rd=json.loads(restore.read_bytes());assert rd['actual_original_archive_sha256']=='86bbb6b54a113341f63d6569a43f0e820772ddb684d9db0ddd2ce380f8bfadce'
for f,p in CORPUS_PINS.items():
 raw=(CORPUS/('reference-'+f+'.worker.json')).read_bytes()
 assert H(raw)==p[0] and any(q['sha256']==p[0] and q['bytes']==len(raw) for q in rd['actual_restored_members'])
assert not OUT.exists();OUT.mkdir()
sys.path.insert(0,str(R))
from tools import hia_selfhost_batch as batch,hia_selfhost_signed_cases as signed,hia_selfhost_scalar_casts as casts
# Warm import only, so deterministic construction profile excludes module
# import startup, not any construction, parser, renderer or verification.
from hepta import hia_agent_assembly as assembly
assert Path(batch.__file__).resolve()==R/'tools/hia_selfhost_batch.py'
assert Path(signed.__file__).resolve()==R/'tools/hia_selfhost_signed_cases.py' and Path(casts.__file__).resolve()==R/'tools/hia_selfhost_scalar_casts.py'
def tag(filename):
 p=Path(filename)
 try:return p.relative_to(R).as_posix()
 except ValueError:return filename if filename.startswith('~') or filename.startswith('<') else p.name
def profile(label,fn,*args):
 prof=cProfile.Profile();cpu=time.process_time_ns();wall=time.monotonic_ns();prof.enable()
 try:value=fn(*args)
 finally:prof.disable()
 elapsed=time.monotonic_ns()-wall;process=time.process_time_ns()-cpu
 s=pstats.Stats(prof);rows=[]
 for (file,line,name),(cc,nc,tt,ct,callers) in s.stats.items():
  rows.append({'file':tag(file),'line':line,'function':name,'primitive_calls':cc,'calls':nc,'self_seconds':tt,'cumulative_seconds':ct})
 rows.sort(key=lambda x:(-x['self_seconds'],x['file'],x['line'],x['function']))
 # Explicit original fixture profile is syntax parsing/rendering only. No
 # full Core verifier, public assembler or VM execution should be called.
 forbidden=[x for x in rows if (x['file'].startswith(('hepta/','tools/')) and x['function'] in ('verify_program','assemble_program','execute_program','compile_stage','invoke','_admit_assembly_document'))]
 assert not forbidden,forbidden
 raw=CAN(rows);(OUT/(label+'-PROFILE.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
 return value,{'profile_stats':label+'-PROFILE.json.gz','profile_raw_sha256':H(raw),'profile_total_calls':s.total_calls,'profile_primitive_calls':s.prim_calls,'profile_total_self_seconds':s.total_tt,'profiled_wall_ns_diagnostic':elapsed,'profiled_process_ns_diagnostic':process,'top_self':rows[:25],'top_cumulative':sorted(rows,key=lambda x:-x['cumulative_seconds'])[:25],'no_full_verifier_assembler_or_VM_calls':True}
out={}
for family,mod in (('signed',signed),('scalar-casts',casts)):
 p=CORPUS_PINS[family];prior_raw=(CORPUS/('reference-'+family+'.worker.json')).read_bytes();assert H(prior_raw)==p[0]
 prior=json.loads(prior_raw);assert prior['reference_sha256']==p[1] and H(CAN(prior['reference']))==p[1] and prior['source_manifest_sha256']=='cf3b9fd78ed07394f83ff0dbf2a98f08614641bf4b1fd101afd979b6e0a33c77'
 rows,genprof=profile(family+'-unbatched',mod.unbatched_cases)
 before=CAN(rows);assert len(rows)==p[2]
 actual,batchprof=profile(family+'-batch',batch.batch_cases,rows)
 result=CAN(actual);assert CAN(rows)==before and len(actual)==p[3]
 expected=[{k:v for k,v in row.items() if k!='reference_result'} for row in prior['reference']['cases']]
 assert result==CAN(expected),'full original batch source, row and order mismatch'
 for n,b in ((family+'-UNBATCHED.json.gz',before),(family+'-BATCH.json.gz',result)):(OUT/n).write_bytes(gzip.compress(b,mtime=0))
 out[family]={'actual_unbatched_rows':len(rows),'actual_unbatched_raw_sha256':H(before),'actual_batched_rows':len(actual),'actual_batched_raw_sha256':H(result),'actual_batch_source_bytes':sum(len(c['source'].encode()) for c in actual),'all_original_exact_complete_rows_order_source_input_result_fields':True,'input_rows_unchanged':True,'reference_raw_sha256':p[0],'reference_payload_sha256':p[1],'unbatched_profile':genprof,'batch_profile':batchprof}
# All imported project source leaves used by the fixed construction are exact.
observed={}
for name,mod in list(sys.modules.items()):
 if name=='hepta' or name.startswith('hepta.') or name=='tools' or name.startswith('tools.'):
  f=getattr(mod,'__file__',None)
  if f is None:continue
  p=Path(f).resolve();assert p.is_relative_to(R),(name,p)
  rel=p.relative_to(R).as_posix();assert rel in pins and H(p.read_bytes())==pins[rel],(name,rel)
  observed[rel]=pins[rel]
report={'status':'PASS_EXACT_ORIGINAL_W57_PURE_FIXTURE_CONSTRUCTION_PROFILE','exact_original_source_support_sha256':SUPPORT,'exact_original_batch_sha256':BATCH,'original_python_sha256':PY,'original_restore_receipt_sha256':H(restore.read_bytes()),'actual_imported_source_files':observed,'profiles':out,'cProfile_overhead_expected':True,'benchmark_or_adoption_claim':False,'includes_syntax_parse_and_render_no_full_verification_or_execution':True,'native_execution':False,'default_changed':False,'current_cold_rerun':False}
(OUT/'REPORT.json').write_bytes(CAN(report)+b'\n');print(json.dumps({'status':report['status'],'actual_families':list(out),'report_sha256':H((OUT/'REPORT.json').read_bytes()),'profiled_calls':{k:{q:v[q+'_profile']['profile_total_calls'] for q in ('unbatched','batch')}for k,v in out.items()}},sort_keys=True))
