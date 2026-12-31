"""Qualify the explicit function-shape diagnostic image on Linux x86-64.

Run from a complete clean checkout using --expected-commit and a fresh absolute
--output directory outside that checkout. This does not select a default backend,
verify instruction bodies or exports, execute user programs, or authorize adoption.
Recorded times are owner observations, not performance comparisons. Output records
contain private paths and invocation tags; review a separate summary for publication.
"""
from pathlib import Path
import argparse,hashlib,io,json,os,platform,re,subprocess,sys,tarfile,time,traceback
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
QUALIFIED_SOURCE_FILES=(
 "hepta/hia_core_admission_result.py",
 "tools/generate_hia_core_admission_result.py",
 "tests/test_hia_core_admission_result.py",
 "examples/hia_bootstrap/core_admission_result.hepta",
 "tools/qualify_hia_core_admission_result.py",
 "tools/hia_core_admission_result_cases.py",
 "tools/hia_core_admission_result_native_child.py",
)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def physical(value):
 return (value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns,value.st_ctime_ns,value.st_mode)

def _require(condition,message):
 if not condition:raise ValueError(message)

def _git(*arguments):
 return subprocess.check_output(["git","--no-replace-objects",*map(str,arguments)],cwd=ROOT)

def source_snapshot(expected_commit):
 """Bind every raw Git blob/mode and stable physical source identity."""
 from tools.hia_core_source_identity import _source_state,_digest_file
 _require(Path(_git("rev-parse","--show-toplevel").decode().strip()).resolve()==ROOT,
          "qualification requires its own source checkout")
 git_directory=Path(_git("rev-parse","--absolute-git-dir").decode().strip())
 common=Path(_git("rev-parse","--git-common-dir").decode().strip())
 common=(ROOT/common).resolve() if not common.is_absolute() else common.resolve()
 for directory in {git_directory,common}:
  _require(not (directory/"objects/info/alternates").exists(),"object alternates are not permitted")
  _require(not any((directory/"objects/pack").glob("*.promisor")),"promisor objects are not permitted")
 config=_git("config","--local","--list","-z").decode()
 _require(not re.search(r"(?:^|\x00)(?:extensions\.partialclone|remote\.[^\n]+\.(?:promisor|partialclonefilter))\n",config,re.I),
          "a complete non-promisor checkout is required")
 state=_source_state()
 _require(state["head"]==expected_commit and not state["status"],"exact clean source commit required")
 rows=[];total=0
 for name,expected_sha256 in sorted(state["files"].items()):
  path=ROOT/name;before=path.lstat();actual=_digest_file(path);after=path.lstat()
  _require(physical(before)==physical(after) and actual==expected_sha256,
           "source changed between raw Git identity and physical capture")
  rows.append((name,actual,physical(after)));total+=after.st_size
 _require(_git("rev-parse","HEAD").decode().strip()==expected_commit
          and not _git("status","--porcelain","--untracked-files=all"),
          "source changed during complete physical capture")
 _require(all(name in state["files"] for name in QUALIFIED_SOURCE_FILES),
          "all diagnostic and qualification sources must be committed members")
 return {"base_commit":expected_commit,"base_tree":state["tree"],
  "tracked_files":len(rows),"tracked_bytes":total,
  "tracked_content_sha256":digest(json.dumps(state["files"],sort_keys=True,separators=(",",":")).encode()),
  "base_physical_and_bytes_sha256":digest(json.dumps(rows,separators=(",",":")).encode()),
  "qualified_sources":{name:state["files"][name] for name in QUALIFIED_SOURCE_FILES}}

def _context(output,expected_commit):
 _require(sys.flags.optimize==0,"qualification requires enabled Python assertions")
 _require(re.fullmatch(r"[0-9a-f]{40}",expected_commit) is not None,"full lowercase commit identity required")
 output=Path(output)
 _require(output.is_absolute() and output==output.resolve(),"output must be absolute and canonical without symlinks")
 _require(output!=ROOT and ROOT not in output.parents,"output must be outside the source checkout")
 return {"output":output,"base":output/"qualification","artifacts":output/"artifacts",
         "source":ROOT,"expected_commit":expected_commit}

def save_record(context,name,value):
 path=context["base"]/name;path.parent.mkdir(parents=True,exist_ok=True)
 raw=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode()
 with path.open("xb") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 return {"path":name,"bytes":len(raw),"sha256":digest(raw)}

def fixture_context():
 parser=argparse.ArgumentParser(description="Freeze original fixtures before any native execution")
 parser.add_argument("--output",required=True);parser.add_argument("--expected-commit",required=True)
 args=parser.parse_args();context=_context(args.output,args.expected_commit)
 _require(context["base"].is_dir() and not (context["base"]/"plan.json").exists(),
          "fixture preparation requires a fresh qualification directory")
 return context

def native_child_context():
 parser=argparse.ArgumentParser(description="One bounded native diagnostic group")
 parser.add_argument("group");parser.add_argument("output");parser.add_argument("expected_commit")
 args=parser.parse_args();context=_context(args.output,args.expected_commit)
 record=json.loads((context["base"]/"run-start.json").read_bytes())
 _require(record["source_before"]["base_commit"]==args.expected_commit
          and record["source_root"]==str(ROOT) and record["expected_commit"]==args.expected_commit,
          "native child source must match the parent binding")
 _require(_git("rev-parse","HEAD").decode().strip()==args.expected_commit,"native child commit drift")
 _require(record["plan_sha256"]==digest((context["base"]/"plan.json").read_bytes())
          and record["diagnostic_child_sha256"]==digest((ROOT/"tools/hia_core_admission_result_native_child.py").read_bytes()),
          "native child plan or implementation drift")
 return context

def _prepare(context):
 from hepta.clang_capture import run_bounded
 from hepta.hia_agent_assembly import render_assembly
 from tools.generate_hia_core_admission_result import document
 from tools.hia_selfhost_contract import validated_snapshot
 before=source_snapshot(context["expected_commit"]);_,contract_sources=validated_snapshot()
 value=document();rendered=render_assembly(value).encode()
 _require(rendered==(ROOT/"examples/hia_bootstrap/core_admission_result.hepta").read_bytes(),
          "generator and committed HIA differ")
 functions=value["functions"];blocks=[block for fn in functions for block in fn["blocks"]]
 counts={"functions":len(functions),"blocks":len(blocks),
  "operations":sum(len(block["ops"]) for block in blocks),
  "operations_and_terminators":sum(len(block["ops"])+1 for block in blocks),
  "max_blocks_per_function":max(len(fn["blocks"]) for fn in functions),
  "max_function_parameters":max(len(fn["params"]) for fn in functions),
  "max_block_parameters":max(len(block["params"]) for block in blocks),"source_bytes":len(rendered)}
 _require(counts["functions"]<=128 and counts["blocks"]<=1536 and counts["operations_and_terminators"]<=8192
          and counts["max_blocks_per_function"]<=256 and counts["max_function_parameters"]<=16
          and counts["max_block_parameters"]<=16 and len(rendered)<=1<<20,"retained compiler capacity exceeded")
 storage={"schema":"hepta.hia.core-admission-result-qualification-storage.v1","source_root":str(ROOT),
  "output_root":str(context["output"]),"expected_commit":context["expected_commit"],"source_before":before,
  "generated_module_counts":counts,
  "support_source_snapshot_sha256":digest(json.dumps(contract_sources,sort_keys=True,separators=(",",":")).encode()),
  "fresh_output":True,"original_locations_retained":True,"archives_are_backup_not_physical_owner":True,
  "fixture_preparation_guard":{"wall_seconds":30,"cleanup_seconds":3,"new_source_only_guard_not_original_native_budget":True}}
 save_record(context,"remote-storage-plan.json",storage)
 started=time.monotonic();record={"status":"STARTED","source_before":before}
 try:
  child=run_bounded([sys.executable,"-B",str(ROOT/"tools/hia_core_admission_result_cases.py"),
   "--output",str(context["output"]),"--expected-commit",context["expected_commit"]],
   cwd=ROOT,timeout=30,stdout_limit=1<<20,stderr_limit=1<<20)
  for name,raw in (("stdout",child.raw_stdout),("stderr",child.raw_stderr)):
   with (context["base"]/("fixture-preparation."+name+".log")).open("xb") as stream:
    stream.write(raw);stream.flush();os.fsync(stream.fileno())
  _require(child.returncode==0,"fixture preparation did not complete")
  record.update(status="FIXTURE_PREPARATION_COMPLETED",returncode=child.returncode,
                stdout_sha256=digest(child.raw_stdout),stderr_sha256=digest(child.raw_stderr))
 except BaseException as error:
  record.update(status="FAILED",error_type=type(error).__name__,error=str(error))
  capture=getattr(error,"capture",None)
  if capture is not None:
   record["returncode"]=capture.returncode
   for name in ("stdout","stderr"):
    path=context["base"]/("fixture-preparation."+name+".log")
    if not path.exists():path.write_bytes(getattr(capture,name))
  raise
 finally:
  record["wall_seconds"]=time.monotonic()-started
  try:
   after=source_snapshot(context["expected_commit"]);record["source_after"]=after
   _require(before==after,"source changed while preparing fixtures")
  except BaseException as error:
   record.update(status="FAILED",source_after_error_type=type(error).__name__,source_after_error=str(error));raise
  finally:save_record(context,"fixture-preparation-owner.json",record)

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--expected-commit",required=True);parser.add_argument("--output",required=True)
 args=parser.parse_args(argv);os.umask(0o077)
 os.environ["GIT_NO_LAZY_FETCH"]="1";os.environ["GIT_OPTIONAL_LOCKS"]="0";os.environ["PYTHONDONTWRITEBYTECODE"]="1"
 _require(sys.platform=="linux" and platform.machine().lower() in {"x86_64","amd64"},"Linux x86-64 required")
 _require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ),
          "inherited manifest selectors are forbidden")
 for key in ("GIT_DIR","GIT_WORK_TREE","GIT_COMMON_DIR","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES",
             "GIT_CONFIG","GIT_CONFIG_COUNT","GIT_REPLACE_REF_BASE"):
  _require(key not in os.environ,"inherited Git source override forbidden")
 context=_context(args.output,args.expected_commit);source_snapshot(context["expected_commit"])
 context["output"].mkdir(mode=0o700);context["base"].mkdir(mode=0o700)
 _prepare(context);_execute(context)

def _execute(context):
 BASE,ARTIFACTS,SOURCE=context['base'],context['artifacts'],context['source']
 save=lambda name,value:save_record(context,name,value)
 snapshot=lambda:source_snapshot(context['expected_commit'])
 from tools.qualify_hia_selfhost import build_seed,compile_stage,SOURCE as COMPILER_SOURCE
 from hepta.clang_capture import run_bounded
 os.umask(0o077)
 assert not any(k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST') for k in os.environ)
 before=snapshot()
 plan=json.loads((BASE/'plan.json').read_bytes())
 assert plan['status']=='FIXED_BEFORE_NATIVE_EXECUTION' and plan['total_fixtures']==938
 assert plan['diagnostic_supervision']['wall_seconds_per_group']==20
 assert not (BASE/'run-start.json').exists()
 ARTIFACTS.mkdir(mode=0o700)
 folder=ARTIFACTS/'build';folder.mkdir(mode=0o700)
 record={'status':'STARTED','source_root':str(SOURCE),'expected_commit':context['expected_commit'],'source_before':before,'plan_sha256':digest((BASE/'plan.json').read_bytes()),
  'storage_plan_sha256':digest((BASE/'remote-storage-plan.json').read_bytes()),
  'runner_sha256':digest(Path(__file__).read_bytes()),'diagnostic_child_sha256':digest((ROOT/'tools/hia_core_admission_result_native_child.py').read_bytes()),
  'stages':[],'groups':[],'no_timeout_retry':True,'native_diagnostic_pass':False}
 save('run-start.json',record)
 start=time.monotonic()
 def artifact_identity():
  out={}
  for p in sorted(folder.rglob('*')):
   if not p.is_file():continue
   before=p.lstat();raw=p.read_bytes();after=p.lstat()
   assert not p.is_symlink() and physical(before)==physical(after)
   out[str(p.relative_to(folder))]={'bytes':len(raw),'sha256':digest(raw),'physical':physical(after)}
  return out
 def record_stage(name,image,receipt_name):
  row={'stage':name,'image_path':str(image.relative_to(ARTIFACTS)),'image_bytes':image.stat().st_size,
       'image_sha256':digest(image.read_bytes()),'receipt_sha256':digest((folder/receipt_name).read_bytes())}
  record['stages'].append(row);save('stages/'+name+'.json',row);print(json.dumps(row),flush=True)
 try:
  seed,_=build_seed(folder);record_stage('B0',seed,'B0.receipt.json')
  source=COMPILER_SOURCE.read_bytes()
  first,_=compile_stage(folder,'B1',seed,source,image_format='seed-shared');record_stage('B1',first,'B1.receipt.json')
  compiler,_=compile_stage(folder,'B2',first,source);record_stage('B2',compiler,'B2.receipt.json')
  assert first.read_bytes()==compiler.read_bytes();record['B1_equals_B2']=True
  raw_source=(SOURCE/'examples/hia_bootstrap/core_admission_result.hepta').read_bytes()
  image,receipt=compile_stage(folder,'core-admission-result',compiler,raw_source)
  assert receipt['forbidden_compiler_modules_loaded']==[]
  record_stage('core-admission-result',image,'core-admission-result.receipt.json')
  from hepta.hia_core_admission_result import IMAGE_SCHEMA
  manifest={'schema':IMAGE_SCHEMA,'source_sha256':digest(raw_source),'image_path':image.name,
            'image_sha256':digest(image.read_bytes()),'compiler_sha256':digest(compiler.read_bytes())}
  with (folder/'manifest.json').open('x') as stream:
   json.dump(manifest,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  record['manifest_sha256']=digest((folder/'manifest.json').read_bytes())
  built_identity=artifact_identity();record['build_artifacts']=built_identity
  save('build-complete.json',record)
  for group in [r['group'] for r in plan['diagnostic_groups']]+['protocol-and-custody']:
   out=BASE/'groups'/group;out.mkdir(mode=0o700,parents=True)
   group_record={'group':group,'status':'STARTED','wall_seconds':20,'cleanup_seconds':3,
                 'runner_sha256':record['diagnostic_child_sha256']}
   save('groups/'+group+'/owner-start.json',group_record)
   child=None;started=time.monotonic()
   try:
    child=run_bounded([sys.executable,'-B',str(ROOT/'tools/hia_core_admission_result_native_child.py'),group,
                      str(context['output']),context['expected_commit']],
                      cwd=BASE,timeout=20,stdout_limit=1<<20,stderr_limit=1<<20)
    for stream_name,raw in (('stdout',child.raw_stdout),('stderr',child.raw_stderr)):
     assert type(raw) is bytes
     with (out/(stream_name+'.log')).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert child.returncode==0,(group,child.returncode,child.stderr)
    result_path=out/'result.json';result=json.loads(result_path.read_bytes())
    assert result['status']=='NATIVE_DIAGNOSTIC_GROUP_PASS' and result['group']==group
    assert result['manifest_sha256']==record['manifest_sha256']
    assert result['runner_sha256']==record['diagnostic_child_sha256']
    assert result['loaded_before']==result['loaded_after']
    assert result['private_input_unchanged_checks']==result['native_entry_calls']
    raw=(out/'observations.jsonl').read_bytes()
    assert digest(raw)==result['observation_sha256'] and len(raw)==result['observation_bytes']
    observations=[json.loads(line) for line in raw.splitlines()]
    assert len(observations)==result['observations'] and observations
    if group!='protocol-and-custody':
     fixture=next(r for r in plan['diagnostic_groups'] if r['group']==group)
     assert result['fixture_cases']==fixture['cases'] and result['fixture_sha256']==fixture['sha256']
     assert len(observations)==2*fixture['cases']==result['native_entry_calls']==result['distinct_result_tags']
     assert all(row['actual']==row['expected'] for row in observations)
    else:
     assert result['observations']==53 and result['native_entry_calls']==8
    try:os.waitpid(-1,os.WNOHANG)
    except ChildProcessError:no_children=True
    else:raise AssertionError('waitable/live direct child after run_bounded')
    assert artifact_identity()==built_identity
    assert digest((ROOT/'tools/hia_core_admission_result_native_child.py').read_bytes())==record['diagnostic_child_sha256']
    group_record.update(status='NATIVE_GROUP_OWNER_PASS',returncode=child.returncode,
      elapsed_seconds=time.monotonic()-started,direct_children_ECHILD=no_children,
      cleanup_boundary='original run_bounded process-group signal plus direct leader reap; not MCP worker ownership',
      stdout_bytes=len(child.raw_stdout),stdout_sha256=digest(child.raw_stdout),
      stderr_bytes=len(child.raw_stderr),stderr_sha256=digest(child.raw_stderr),
      result_sha256=digest(result_path.read_bytes()),result=result)
   except BaseException as error:
    group_record.update(status='FAILED',error_type=type(error).__name__,error=str(error),
                        elapsed_seconds=time.monotonic()-started)
    capture=getattr(error,'capture',None)
    if capture is not None:
     group_record['capture_error']=getattr(error,'capture_error',None)
     group_record['returncode']=capture.returncode
     for stream_name in ('stdout','stderr'):
      path=out/(stream_name+'.log')
      if not path.exists():path.write_bytes(getattr(capture,stream_name))
    raise
   finally:
    record['groups'].append(group_record);save('groups/'+group+'/owner-result.json',group_record)
    print(json.dumps({k:v for k,v in group_record.items() if k!='result'}),flush=True)
  assert len(record['groups'])==7 and all(g['status']=='NATIVE_GROUP_OWNER_PASS' for g in record['groups'])
  assert sum(g['result']['native_entry_calls'] for g in record['groups'])==1884
  record['native_diagnostic_pass']=True
 except BaseException as error:
  record.update(status='FAILED',error_type=type(error).__name__,error=str(error))
  traceback.print_exc()
 finally:
  record['wall_seconds']=time.monotonic()-start
  try:
   after=snapshot();record['source_after']=after;record['source_before_after_equal']=before==after
   assert before==after
   if 'built_identity' in locals():
    record['build_artifacts_after']=artifact_identity();assert record['build_artifacts_after']==built_identity
   if record['status']=='STARTED':
    assert record['native_diagnostic_pass'];record['status']='FUNCTION_SHAPE_RESULT_NATIVE_QUALIFICATION_PASS'
  except BaseException as error:
   record.update(status='FAILED',source_after_error_type=type(error).__name__,source_after_error=str(error))
  save('result.json',record)
  print(json.dumps({'status':record['status'],'stages':len(record['stages']),'groups':len(record['groups']),
                    'native_entry_calls':sum(g.get('result',{}).get('native_entry_calls',0) for g in record['groups']),
                    'source_before_after_equal':record.get('source_before_after_equal')}),flush=True)
  # Preserve every produced artifact, original stdout/stderr, complete captured
  # observations, frozen inputs and harness; no archive is an execution owner.
  archive=context['output']/'function-shape-result-qualification.private.tar.gz'
  entries=[]
  for root,prefix in ((BASE,'qualification'),(ARTIFACTS,'native-artifacts')):
   for p in sorted(root.rglob('*')):
    if p.is_file() and '__pycache__' not in p.parts:entries.append((p,prefix+'/'+str(p.relative_to(root))))
  entries.extend((ROOT/name,'qualified-source/'+name) for name in QUALIFIED_SOURCE_FILES)
  manifest=[]
  with archive.open('xb') as rawout:
   with tarfile.open(fileobj=rawout,mode='w:gz') as tar:
    for p,name in entries:
     a=p.lstat();raw=p.read_bytes();b=p.lstat();assert physical(a)==physical(b)
     info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
     manifest.append({'path':name,'bytes':len(raw),'sha256':digest(raw)})
    blob=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    info=tarfile.TarInfo('ARCHIVE_CONTENTS.json');info.size=len(blob);info.mode=0o600;info.mtime=0
    tar.addfile(info,io.BytesIO(blob))
   rawout.flush();os.fsync(rawout.fileno())
  with tarfile.open(archive,'r:gz') as tar:
   for item in manifest:
    raw=tar.extractfile(item['path']).read();assert len(raw)==item['bytes'] and digest(raw)==item['sha256']
  retain={'status':'ARCHIVE_CONTENTS_VERIFIED','path':str(archive),'bytes':archive.stat().st_size,
          'sha256':digest(archive.read_bytes()),'entries':len(manifest)+1,'manifest_bytes':len(blob),
          'manifest_sha256':digest(blob),'qualification_status':record['status'],'is_backup_not_original_physical_owner':True}
  save('retention.json',retain);print(json.dumps(retain),flush=True)
 if record['status']!='FUNCTION_SHAPE_RESULT_NATIVE_QUALIFICATION_PASS':raise SystemExit(1)
 

if __name__=='__main__':
 main()

