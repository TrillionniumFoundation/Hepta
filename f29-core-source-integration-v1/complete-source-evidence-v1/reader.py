"""Read original source-control evidence and package exact raw records; never execute artifact or product code."""
import ast,gzip,hashlib,json,os,re,stat,sys,time,zipfile
from pathlib import Path
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1')
OUT=BASE/'complete-source-evidence-v1'
GATE=BASE/'original393-v1'
VIEW=GATE/'runtime/hia-retained-original393-source/source-view'
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def need(ok,message):
 if not ok:raise ValueError(message)
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(s):return{k:str(getattr(s,k))for k in FIELDS}
def read(p):
 a=p.lstat();need(stat.S_ISREG(a.st_mode)and a.st_nlink==1,'nonregular or aliased evidence '+str(p))
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  need(stamp(os.fstat(fd))==stamp(a),'evidence changed before read')
  parts=[]
  while True:
   b=os.read(fd,1048576)
   if not b:break
   parts.append(b)
  need(stamp(os.fstat(fd))==stamp(a),'evidence changed during read')
 finally:os.close(fd)
 need(stamp(p.lstat())==stamp(a),'evidence path changed')
 return b''.join(parts),stamp(a)
def save(name,b):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb')as f:need(f.write(b)==len(b),'short data write')
 need(p.read_bytes()==b,'data readback differs')
 return pin(b)
def main():
 payload=json.load(sys.stdin);OUT.mkdir(exist_ok=False);save('reader.py',payload['driver'].encode())
 started=time.monotonic_ns()
 raw,attrs=read(GATE/'report.json')
 need(pin(raw)['git_blob']=='ec963130c07bd2d1829eaab8c7cc205465a47e55','actual original393 wrapper report differs')
 wrapper=json.loads(raw)
 raw_result,_=read(GATE/'original-result.json')
 need(pin(raw_result)==wrapper['original_result']['stored'],'complete original qualifier report differs')
 result=json.loads(raw_result)
 need(wrapper['status']=='PASS_ORIGINAL_RETAINED_393_SOURCE_DOMAIN'and result['passed']is True and result['returncode']==0 and not result['timed_out'],'original gate result is not pass')
 need(result['expected_tests']==result['reported_tests']==393 and result['original_timeout_seconds']==900,'original gate budget/count differs')
 need(result['source_head']=='ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9','original gate source HEAD differs')
 need(all(result[k]is False for k in ('physical_current_source_qualified','current_product_execution_qualified','whole_native_stack_qualified')),'source evidence scope enlarged')
 stderr,_=read(GATE/'tests.stderr');stdout,_=read(GATE/'tests.stdout')
 need(pin(stderr)==wrapper['tests.stderr']['stored']and pin(stdout)==wrapper['tests.stdout']['stored'],'whole original streams differ')
 need(not stdout,'unexpected original test stdout')
 pattern=re.compile(r'^(test[^ ]+) \(([^\n]+)\) \.\.\. ok$',re.M)
 lines=stderr.decode().splitlines()
 methods=[]
 for line in lines[:393]:
  match=pattern.fullmatch(line);need(match is not None,'non-success original method line')
  need(match.group(2).split('.')[-1]==match.group(1),'original method text/id mismatch')
  methods.append(match.group(2))
 need(len(methods)==len(set(methods))==393,'original method identity set is incomplete')
 need(lines[393:]==['','-'*70,'Ran 393 tests in 52.759s','','OK'],'original stderr tail differs')
 qualifier=(BASE/'source/tools/qualify_hia_current_source_generation.py').read_bytes()
 q=ast.parse(qualifier);assigns={n.targets[0].id:n.value for n in q.body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
 selectors=ast.literal_eval(assigns['SELECTORS']);need(len(selectors)==47,'original selector count differs')
 planned=[];module_records=[];groups=[]
 for selector in selectors:
  bits=selector.split('.');module='.'.join(bits[:2]);name=module.replace('.','/')+'.py'
  b,st=read(VIEW/name)
  need({'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}==result['original_test_modules'][name],'full original test module differs '+name)
  tree=ast.parse(b)
  classes=[n for n in tree.body if isinstance(n,ast.ClassDef)and(len(bits)==2 or n.name==bits[2])and any(ast.unparse(base)in ('unittest.TestCase','TestCase')for base in n.bases)]
  selected=[]
  for cls in sorted(classes,key=lambda n:n.name):
   bases=[ast.unparse(base)for base in cls.bases]
   need(any(base in ('unittest.TestCase','TestCase')for base in bases),'data reader encountered non-direct unittest class')
   for method in sorted((n for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))and n.name.startswith('test')),key=lambda n:n.name):
    selected.append(module+'.'+cls.name+'.'+method.name)
  need(selected,'empty original AST selector')
  planned.extend(selected);groups.append({'selector':selector,'method_ids':selected})
  module_records.append({'path':name,'pin':pin(b),'stamp':st})
 need(planned==methods,'complete original AST method sequence differs from real output')
 snapshots={}
 for which in ('candidate','reference'):
  values=[]
  for when in ('before','after'):
   p=GATE/(which+'-'+when+'.json.gz');compressed,st=read(p)
   expected=wrapper[which+'_'+when]
   need(pin(compressed)==expected['stored'],'original compressed source snapshot differs')
   dec=gzip.decompress(compressed);need(pin(dec)==expected['decoded'],'original source snapshot full decoded pin differs')
   rows=json.loads(dec);need(len(rows)==8603,'original source snapshot domain differs')
   values.append(rows)
  need(values[0]==values[1],'actual source attributes changed')
  snapshots[which]={'count':8603,'nine_fields':list(FIELDS),'complete_before_after_equal':True,'before':wrapper[which+'_before'],'after':wrapper[which+'_after']}
 summary={'schema':'hepta.original393.independent-full-data-readback.v1','status':'PASS_ORIGINAL_393_RAW_DATA','original_tests_executed_by_reader':False,'native_or_artifact_executed':False,'actual_job':'1a242da27b0-e37d-b4b6','wrapper':pin(raw),'original_result':pin(raw_result),'stdout':pin(stdout),'stderr':pin(stderr),'groups':groups,'all_393_original_ids_in_order':methods,'complete_original_module_records':module_records,'source_snapshots':snapshots,'original_budget_seconds':900,'cleanup_seconds':3,'workflow_outer_minutes':30,'original_unittest_seconds':result['reported_unittest_seconds'],'original_elapsed_seconds':result['elapsed_seconds'],'whole_native_stack_qualified':False,'current_product_execution_qualified':False,'physical_current_source_qualified':False,'reader_elapsed_ns':str(time.monotonic_ns()-started)}
 save('independent-report.json',(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
 prefixes=('evidence','before','after','diff','inverse','ordinary-source-controls-v1','independent-source-controls-v1','independent-readback-v1','git-materialization-v1','original393-environment-v1','original393-venv-v2','original393-v1')
 selected={}
 for prefix in prefixes:
  top=BASE/prefix
  if not top.is_dir():continue
  for folder,dirs,files in os.walk(top,followlinks=False):
   folder=Path(folder)
   if folder==VIEW:
    dirs[:]=[];continue
   dirs[:]=sorted(d for d in dirs if not(folder/d).is_symlink())
   for name in sorted(files):
    p=folder/name
    need(not p.is_symlink(),'unexpected evidence symlink')
    key=str(p.relative_to(BASE));selected[key]=p
 for name in ('driver.py','report.json','00.stdout','00.stderr','01.stdout','01.stderr'):
  p=BASE/'original393-venv-v1'/name
  if p.is_file():selected[str(p.relative_to(BASE))]=p
 for record in module_records:
  key='original393-original-modules/'+record['path'];selected[key]=VIEW/record['path']
 for p in (BASE/'prepare_source.py',BASE/'payload.json',OUT/'reader.py',OUT/'independent-report.json'):
  selected[str(p.relative_to(BASE))]=p
 need(len(selected)<=4096,'source evidence file count exceeds explicit bound')
 rows=[];total=0
 zip_path=OUT/'source-controls-and-original393.zip'
 with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for key,p in sorted(selected.items()):
   b,st=read(p);total+=len(b)
   need(total<=512*1024*1024,'source evidence decoded bound exceeded')
   row={'path':key,'physical_path':str(p),'pin':pin(b),'stamp':st};rows.append(row)
   z.writestr(key,b)
  index={'schema':'hepta.source-controls.complete-raw-evidence-index.v1','files':rows,'decoded_bytes':total,'original_393_source_view_complete_module_count':len(set(r['path']for r in module_records)),'whole_8603_source_view_raw_included':False,'source_view_boundary':'All original47 selector module bytes included; other source-view bytes remain original remote artifacts. Complete source custody and both8603 physical inventories are included; source product objects are already immutable Git data.','artifact_code_executed':False}
  index_raw=(json.dumps(index,indent=2,sort_keys=True)+'\n').encode()
  z.writestr('INDEX.json',index_raw)
 save('INDEX.json',index_raw)
 with zipfile.ZipFile(zip_path)as z:
  need(len(z.infolist())==len(rows)+1,'archive member domain differs')
  for row in rows:need(pin(z.read(row['path']))==row['pin'],'archive full member readback differs')
  need(z.read('INDEX.json')==index_raw,'archive index readback differs')
 zip_raw=zip_path.read_bytes();need(len(zip_raw)<=64*1024*1024,'encoded source evidence exceeds bound')
 final={'schema':'hepta.source-controls.complete-raw-evidence-export.v1','zip':{'path':str(zip_path),**pin(zip_raw)},'index':pin(index_raw),'files':len(rows)+1,'decoded_bytes':total+len(index_raw),'whole_zip_and_all_members_readback':True,'independent_report':pin((OUT/'independent-report.json').read_bytes()),'original393_methods':393,'native_executed':False}
 save('export.json',(json.dumps(final,indent=2,sort_keys=True)+'\n').encode())
 print(json.dumps(final,sort_keys=True),flush=True)
if __name__=='__main__':main()
