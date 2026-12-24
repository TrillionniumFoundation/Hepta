"""Original explicit effect-zero typed-scalar-v1 source-tree development pipeline."""
import json,sys,subprocess,struct,os,platform,shutil,hashlib,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stock_capacity import H,T,C,COLD,NESTED,B3,FIXTURE_SHA,sha,dump,need
class ActualProfileRefusal(Exception):pass
def child(root,repo,out,compiler,cold,nested):
 from tools.build_hia_json_preflight import build,current_sources
 from hepta.hia_scalar_modules import build_scalar_workspace
 from hepta.hia_scalar_module_object_native import ModuleImageSelection
 d=out/'candidate';d.mkdir(mode=0o700);fixture=root/'scalar-capacity-stock/candidate/fixture'
 fraw=(fixture/'fixture.json').read_bytes();q=json.loads(fraw);w=(fixture/'workspace.json').read_bytes()
 need(sha(fraw)==FIXTURE_SHA and sha(w)==q['workspace_sha256'],'exact original synthetic fixture')
 roles={'graph':'core-module-graph','object':'scalar-module-object','linker':'elf-linker'}
 options={};role_rows={}
 for role,candidate in roles.items():
  p=build(d/role,compiler,root/'cold.json',candidate=candidate)
  b=p.read_bytes();m=json.loads(b);r=json.loads((p.parent/'build.json').read_bytes())
  need(r['status']=='NATIVE_CANDIDATE_BUILT' and m['compiler_sha256']==B3 and r['cold_report_sha256']==COLD and not r['production_activated'],'same-source original development component')
  image=p.parent/m['image_path'];need(sha(image.read_bytes())==m['image_sha256'],'exact component image')
  role_rows[role]={'manifest_sha256':sha(b),'source_sha256':m['source_sha256'],'image_sha256':m['image_sha256'],'image_bytes':image.stat().st_size,'compiler_sha256':m['compiler_sha256'],'build_receipt_sha256':sha((p.parent/'build.json').read_bytes()),'schema':m['schema'],'status':r['status']}
  options[role+'_manifest']=str(p);options[role+'_manifest_sha256']=sha(b)
 # Source-tree explicit development path only. No installed or fallback route.
 def build_and_exec(raw,label,expected):
  dest=d/label
  try:exe=build_scalar_workspace(raw,dest,entry='check_all',**options)
  except (ValueError,OverflowError,RuntimeError) as e:raise ActualProfileRefusal(str(e)) from e
  record=json.loads((dest/'build.json').read_bytes())
  need(record['status']=='NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED' and record['native_entries']=={'graph':1,'module_object':3,'linker':1} and record['compiler_sha256']==B3 and not record['target_executed'] and not record['host_instruction_or_relocation_emission'],'exact original typed scalar native path')
  need(sha(exe.read_bytes())==record['executable_sha256'] and (dest/'workspace.json').read_bytes()==raw,'native ELF and source exact')
  linked=json.loads((dest/'linked-core.json').read_bytes());need(sha((dest/'linked-core.json').read_bytes())==record['core_sha256'],'exact linked Core bytes')
  functions=sum(len(m['core']['functions']) for m in json.loads(raw)['modules']);ops=sum(len(b['ops']) for f in linked['functions'] for b in f['blocks'])
  need(len(linked['functions'])==functions==73 and ops==q['workspace_total_operations']==9649,'all exact functions and ops admitted')
  exe.chmod(0o700);s=subprocess.run([str(exe)],capture_output=True,timeout=15);need(s.returncode==expected and not s.stdout and not s.stderr,'actual finite full-u8 root result')
  # The immutable original output record remains linked-unexecuted; observation is separate.
  objects=[]
  for m in record['modules']:
   file=dest/m['object_path'];obj=file.read_bytes();need(sha(obj)==m['object_sha256'],'native object custody')
   packet=dest/('module-'+str(m['module_index'])+'.packet.bin');source=dest/('module-'+str(m['module_index'])+'.hepta')
   need(sha(packet.read_bytes())==m['packet_sha256'] and sha(source.read_bytes())==m['source_sha256'],'native packet/source custody')
   objects.append({'module_index':m['module_index'],'source_sha256':m['source_sha256'],'source_bytes':source.stat().st_size,'packet_sha256':m['packet_sha256'],'packet_bytes':packet.stat().st_size,'object_sha256':m['object_sha256'],'object_bytes':file.stat().st_size})
  need(sha(exe.read_bytes())==record['executable_sha256'],'actual target bytes unchanged')
  return record,{'status':'ACTUAL_NATIVE_TYPED_ROOT_RETURNED','workspace_sha256':sha(raw),'linked_core_sha256':record['core_sha256'],'linked_core_functions':functions,'linked_core_ops':ops,'modules':objects,'native_entries':record['native_entries'],'executable_sha256':record['executable_sha256'],'executable_bytes':exe.stat().st_size,'actual_returncode_full_u8':s.returncode,'expected_full_u8':expected,'stderr_bytes':len(s.stderr),'stdout_bytes':len(s.stdout),'build_receipt_sha256':sha((dest/'build.json').read_bytes()),'source_tree_explicit':True,'host_JSON_Core_admission_framing_filesystem_custody':record['host_JSON_Core_admission_framing_filesystem_custody']}
 result={'source_commit':H,'source_tree':T,'source_contract_sha256':C,'cold_sha256':COLD,'nested_sha256':NESTED,'B3_sha256':B3,'workspace_sha256':sha(w),'workspace_total_ops':q['workspace_total_operations'],'roles':role_rows,'original_stock_disjoint_report_sha256':sha((root/'scalar-capacity-stock/candidate/report.json').read_bytes()),'no_installed_scope':True,'production_activated':False,'whole_selfhost_qualified':False}
 try:record,row=build_and_exec(w,'positive',0)
 except ActualProfileRefusal as e:
  result.update({'status':'ORIGINAL_EXPLICIT_SCALAR_MODULE_PROFILE_REFUSED','reason':str(e),'actual_positive_target_executed':False,'output_path_absent':not (d/'positive').exists()});dump(d/'report.json',result);return
 result['actual_positive']=row
 # Deliberate separate source changes only expected result for a single root check.
 bad=json.loads(w);rootfn=bad['modules'][0]['core']['functions'][-1];need(rootfn['name']=='check_all','exact root')
 target=[z for z in rootfn['blocks'][0]['ops'] if z['out'][0]['name']=='e0'];need(len(target)==1 and target[0]['op']=='const','exact negative expected field')
 old=target[0]['attrs']['value'];target[0]['attrs']['value']=old^1
 br=json.dumps(bad,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
 _,negative=build_and_exec(br,'wrong_expected_control',1);negative['only_expected_u8_changed']={'symbol':'m0_f00','old':old,'new':old^1}
 result['actual_wrong_expected_control']=negative
 # Real original linker negative: missing one required module object; no output by API on refusal.
 selection=ModuleImageSelection('linker',options['linker_manifest'],options['linker_manifest_sha256'])
 objects=tuple((d/'positive'/x['object_path']).read_bytes() for x in record['modules'])
 try:selection.native.link(objects[:2],b'check_all')
 except (ValueError,OverflowError) as e:result['actual_missing_module_linker_refusal']={'reason':str(e),'public_payload_returned':False}
 else:raise AssertionError('unexpected missing-module link acceptance')
 need(current_sources()==json.loads(cold)['source_manifest'] and sha(compiler.read_bytes())==B3 and sha((fixture/'workspace.json').read_bytes())==q['workspace_sha256'],'unchanged exact candidate source/cold/fixture')
 result.update({'status':'ACTUAL_ORIGINAL_PURE_SCALAR_V1_NATIVE_CROSS_MODULE_AGGREGATE','actual_positive_target_executed':True,'ordinary_full_u8_oracle_calls':72,'cross_module_imports':48,'root_xor_or_reduction_full_u8':True,'whole_program_full_u64_claim':False})
 dump(d/'report.json',result)
def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';sys.path[:0]=[str(repo),str(Path(__file__).resolve().parent)];out=root/'scalar-capacity-typed'
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and sha(compiler.read_bytes())==B3 and np.is_relative_to(root/'cold.cold') and compiler.is_relative_to(root/'cold.cold') and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(x is True for x in n['checks'].values()) and len(n['checks'])>=5149 and len(c['checks'])==11 and all(x is True for x in c['checks'].values()) and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==C,'exact current fresh source B3')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'exact current admission')
 if mode=='child':return child(root,repo,out,compiler,cold,nr)
 def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],check=True,capture_output=True,timeout=20).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[H,T] and not git('status','--porcelain=v1','--untracked-files=all'),'exact current source')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));group=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((group/'memory.current').read_text());mx=(group/'memory.max').read_text().strip();cpu=(group/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':mx,'cgroup_cpu_max':cpu}
 need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and mx!='max' and int(mx)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);dump(out/'preflight.json',res)
 env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),'child'],cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['timed_out'],'actual original bounded process failed; preserve')
 r=(out/'candidate/report.json').read_bytes();x=json.loads(r);need(current_sources()==members,'current source unchanged')
 print(json.dumps({'result':x,'report_sha256':sha(r),'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns']},sort_keys=True))
if __name__=='__main__':main()
