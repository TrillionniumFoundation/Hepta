"""Rebuild the exact seven-leaf budget shared product using only native tools."""
from pathlib import Path
import os,sys,fcntl,hashlib,subprocess,struct,json,traceback
sys.dont_write_bytecode=True
root=Path('/run/media/qian-qi/TOSHIBA_DEV_1TB/hia-followthrough-working-20261126-620a/llvm-public')
base=Path('/tmp/hia-620a-llvm-public')
out=base/'budget-native-release-v1';out.mkdir(parents=True,exist_ok=False)
report={'schema':'hepta.hia.program-llvm-budget-native-release-qualification.v1','passed':False,
        'full_release_pass':False,'production_activated':False,'calls':[]}
fds=[]
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save():(out/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
def seal(name,raw):
 fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);at=0
 while at<len(raw):at+=os.write(fd,raw[at:])
 os.fchmod(fd,0o500);fcntl.fcntl(fd,fcntl.F_ADD_SEALS,15);assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==15
 fds.append(fd);return fd
def run(name,fd,argv,data):
 p=subprocess.run(['/proc/self/fd/'+str(fd),*argv],pass_fds=(fd,),input=data,capture_output=True,
  timeout=30 if argv==['compile']else 180,env={'PATH':'','LANG':'C','LC_ALL':'C'})
 (out/(name+'.stdout')).write_bytes(p.stdout);(out/(name+'.stderr')).write_bytes(p.stderr)
 report['calls'].append({'name':name,'image':pin(os.pread(fd,os.fstat(fd).st_size,0)),'argv':argv,
  'input':pin(data),'returncode':p.returncode,'stdout':pin(p.stdout),'stderr':pin(p.stderr)})
 save();assert p.returncode==0 and not p.stderr,(name,p.returncode,p.stderr[:2000])
 return p.stdout
try:
 sys.path.insert(0,str(root))
 from tools.build_hia_source_build import _named_source_request
 from tools.build_hia_native_store_release import _kit_with_objects
 from tools.generate_hia_native_controller_release import BOOT,FILTER_POLICY
 from tools import generate_hia_program_llvm_budget_packer as analysis_pack
 from tools import generate_hia_program_llvm_budget_values_packer as values_pack
 from tools import generate_hia_program_llvm_budget_native_release as declaration
 vb=json.loads((base/'budget-values-native-v3/build.json').read_text())
 ab=json.loads((base/'budget-pipeline-native-v2/build.json').read_text())
 assert vb['native_pack_reference_byteequal']and vb['native_role_count']==7
 assert ab['native_pack_reference_byteequal']
 leafnames=['program_llvm_budget_values','program_llvm_budget_owner','program_llvm_budget_decode',
  'program_llvm_budget_graph','program_llvm_budget_heap','program_llvm_budget_report','native_scalar_proof_hash']
 leafpaths=[BOOT+n+'.hepta'for n in leafnames]
 expected_leaf={leafpaths[0]:vb['sources']['program_llvm_budget_values']['flat']}
 for path,row in zip(leafpaths[1:],ab['roles'],strict=True):
  expected_leaf[path]={'bytes':row['bytes'],'sha256':row['sha256']}
 compiler_raw=Path('/home/qian-qi/hia-followthrough-evidence-20261126-620a/shared-custody/hia-source-build-494833.bin').read_bytes()
 assert pin(compiler_raw)==vb['compiler']=={'bytes':813129,'sha256':'494833999e25ac74ea6ad1de41235c01bfa036951f212604026cb8be686c78af'}
 compiler=seal('llvm-budget-source-builder',compiler_raw)
 paths=set(leafpaths)|{BOOT+n+'.hepta'for n in('program_llvm_budget_packer','program_llvm_budget_values_packer','multiversion_runtime_linker')}
 paths|={BOOT+name for name in(FILTER_POLICY,'native_filter_packer.hepta','selfhost.hepta','source_release_kit.hepta','source_build_packer.hepta')}
 assert len(paths)==15
 (out/'source').mkdir();(out/'build').mkdir()
 flats={};modules=[];source_files={}
 for path in sorted(paths):
  raw=(root/path).read_bytes()
  if path in vb['source_files']:assert pin(raw)==vb['source_files'][path],path
  target=out/'source'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
  name=Path(path).stem
  a=run(name+'.compile1',compiler,['compile'],raw);b=run(name+'.compile2',compiler,['compile'],raw)
  assert a==b and(root/path).read_bytes()==raw,path
  if path in expected_leaf:assert pin(a)==expected_leaf[path],(path,pin(a),expected_leaf[path])
  flats[path]=a;(out/'build'/(name+'.flat')).write_bytes(a);source_files[path]=pin(raw)
  modules.append({'path':path,'source':pin(raw),'flat':pin(a),'two_builds_identical':True})
  print('LLVM_BUDGET_RELEASE_DOUBLE_COMPILE',name,len(a),flush=True)
 for path in('tools/hia_program_llvm_budget_bridge.S','tools/hia_program_llvm_budget_values_bridge.S'):
  raw=(root/path).read_bytes();target=out/'source'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);source_files[path]=pin(raw)
  if path in vb['source_files']:assert pin(raw)==vb['source_files'][path]
 aliases=('source_build_policy.hepta','selfhost.hepta','source_build_packer.hepta')
 kitpaths=('source_release_kit.hepta','selfhost.hepta','source_build_packer.hepta')
 sources={a:(root/BOOT/p).read_bytes()for a,p in zip(aliases,kitpaths,strict=True)}
 bundle=run('kit-composer-sources',compiler,['sources'],_named_source_request(sources))
 composer_raw=run('kit-composer-pack',compiler,['pack'],bundle);composer=seal('llvm-budget-kit-composer',composer_raw)
 assert pin(composer_raw)=={'bytes':796132,'sha256':'68f3086de87e964ba93f0d070976f672e7066a4b736cf6575f2c7fa708496ef7'}
 kitpaths=(FILTER_POLICY,'selfhost.hepta','native_filter_packer.hepta')
 sources={a:(root/BOOT/p).read_bytes()for a,p in zip(aliases,kitpaths,strict=True)}
 frame=run('small-kit',composer,['build'],_named_source_request(sources,tag=b'HIAKOBJ1'))
 body,objects=_kit_with_objects(frame)
 for alias,path in zip(aliases,kitpaths,strict=True):assert objects[alias]==flats[BOOT+path]
 kit_pin=pin(body);assert kit_pin=={'bytes':698613,'sha256':'6294787f6b3a54e049d3a937da67ccbaead07e9ab3859d0dfff7c8e57340cc05'}
 small=seal('llvm-budget-small-filter-kit',body);(out/'build/small-filter-kit.bin').write_bytes(body)
 wrappers={};wrapperfds={}
 for name in('program_llvm_budget_packer','program_llvm_budget_values_packer','multiversion_runtime_linker'):
  flat=flats[BOOT+name+'.hepta'];wire=b'HIANPF01'+struct.pack('<2Q',1,len(flat))+flat
  body=run(name+'.filter',small,['build'],wire)
  wrappers[name]=pin(body);wrapperfds[name]=seal(name,body);(out/'build'/(name+'.filter')).write_bytes(body)
 parts=[flats[p]for p in leafpaths[1:]]
 wire=b'HIABGPK1'+struct.pack('<8Q',6,*map(len,parts),1)+b''.join(parts)
 analysis=run('budget-analysis-flat',wrapperfds['program_llvm_budget_packer'],[],wire)
 assert analysis==analysis_pack.reference_flat(parts)and pin(analysis)==ab['products']['program-llvm-budget.flat']
 (out/'build/program-llvm-budget.flat').write_bytes(analysis)
 parts=[flats[leafpaths[0]],analysis]
 wire=b'HIABGVPK'+struct.pack('<4Q',2,*map(len,parts),0)+b''.join(parts)
 obj=run('budget-values-object',wrapperfds['program_llvm_budget_values_packer'],[],wire)
 assert obj==values_pack.reference_object(parts)and pin(obj)==vb['products']['program-llvm-budget-values.o']
 image=run('budget-values-shared',wrapperfds['multiversion_runtime_linker'],[],obj)
 assert pin(image)=={'bytes':1102608,'sha256':'ff1214e5d76637f43c212e04dedd93ac25b72495d3cd21e631c540faebc9287e'}
 assert image==(base/'budget-values-shared-v1/hia-program-llvm-budget-values.so').read_bytes()
 (out/'build/program-llvm-budget-values.o').write_bytes(obj);(out/'build/hia-program-llvm-budget-values.so').write_bytes(image)
 evidence={}
 for name,directory,groups in(
  ('value_comparison','budget-values-cases-v1',238),
  ('actual_faults','budget-value-faults-v1',4),
  ('atomic_snapshot','budget-value-snapshot-v1',1),
  ('raw_analysis','budget-pipeline-cases-v2',199)):
  path=base/directory/'report.json';raw=path.read_bytes();doc=json.loads(raw)
  count=doc['groups'];count=len(count)if isinstance(count,list)else count
  assert doc['passed']is True and count==groups,(name,count)
  assert doc['product']==(vb['products']['program-llvm-budget-values.flat']if name!='raw_analysis'else ab['products']['program-llvm-budget.flat'])
  evidence[name]={'path':str(path),'report':pin(raw),'groups':groups}
  target=out/'evidence'/directory/'report.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 receipt={'schema':'hepta.hia.program-llvm-budget-native-release-build.v1','status':'PASS',
  'native_construction_passed':True,'recursive_algorithm_leaves':7,
  'full_release_pass':False,'production_activated':False,'whole_public_llvm_qualified':False,
  'general_custom_key_hash_equality_qualified':False,
  'compiler':pin(compiler_raw),'modules':modules,'source_files':source_files,
  'algorithm_leaf_paths':leafpaths,'native_kit_composer':pin(composer_raw),
  'kits':{'small':kit_pin},'wrappers':wrappers,'analysis_flat':pin(analysis),'object':pin(obj),
  'products':{'hia-program-llvm-budget-values.so':pin(image)},'component_evidence':evidence,
  'production_source_only':True,'empty_PATH_native_construction':True,'compile_seconds':30}
 text=json.dumps(receipt,indent=2,sort_keys=True)+'\n';(out/'build-receipt.json').write_text(text)
 destination=root/declaration.RECEIPT;assert not destination.exists();destination.write_text(text)
 recipe,compile_paths,resources=declaration.build_recipe();raw=recipe.binary()
 destination=root/declaration.RECIPE;assert not destination.exists();destination.write_bytes(raw)
 (out/'release_stage_llvm_budget.hiastd').write_bytes(raw)
 report.update(passed=True,products=receipt['products'],receipt=pin(text.encode()),
  recipe={'path':declaration.RECIPE,**pin(raw),'nodes':len(recipe.nodes),'handles':recipe.next_handle-1,
  'paths':compile_paths,'resources':resources,'published':recipe.published},
  hia_std_recipe_execution_pending_full_release=True)
 print('LLVM_BUDGET_NATIVE_RELEASE_CONSTRUCTION_PASS',json.dumps(report['products']),len(raw),len(recipe.nodes),flush=True)
except BaseException as e:report.update(failure=repr(e),traceback=traceback.format_exc());raise
finally:
 save()
 for fd in fds:os.close(fd)
