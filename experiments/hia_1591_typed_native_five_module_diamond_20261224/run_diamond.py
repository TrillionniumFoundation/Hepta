"""Original pure-scalar typed module v1 five-module native source-tree experiment."""
import hashlib,json,os,platform,shutil,subprocess,sys,struct
from pathlib import Path
HEAD='576965f6ca5717d6d445017ef4eb7f196dc506d3';TREE='9b391a813af762d2d259fbbf856da1a9910239cc';CONTRACT='4f6615ce82a5ee815da18836d24baa67690ef4d64758607374383c8bc7182826';COLD='0a57db4671ebdca9edfad91d19ae2641314e5e31e13e8df094c9f9c141c3f01a';NESTED='7725e3fc1aea0ee4967aa4b93e4355eaaf902e592dd61e21b213a3b277599130';B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96';FIXTURE='80883cbb24242ecaca95cc16ad1205a73207f0be106d1849dd9d535fd5583160'
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
class ActualRefusal(Exception):pass
def child(root,repo,out,compiler,cold,nr):
 from tools.build_hia_json_preflight import build,current_sources
 from hepta.hia_scalar_modules import build_scalar_workspace
 from hepta.hia_scalar_module_object_native import ModuleImageSelection
 from hepta.hia_program import verify_program,execute_program
 import generate_diamond as gen
 d=out/'candidate';d.mkdir(mode=0o700);fixture=d/'fixture';args=sys.argv;sys.argv=['generate_diamond',str(fixture)]
 try:gen.main()
 finally:sys.argv=args
 qraw=(fixture/'fixture.json').read_bytes();q=json.loads(qraw);w=(fixture/'workspace.json').read_bytes();need(sha(qraw)==FIXTURE and sha(w)==q['workspace_sha256'],'exact independently authored diamond')
 roles={'graph':'core-module-graph','object':'scalar-module-object','linker':'elf-linker'};options={};rr={}
 for role,candidate in roles.items():
  p=build(d/role,compiler,root/'cold.json',candidate=candidate);b=p.read_bytes();m=json.loads(b);r=json.loads((p.parent/'build.json').read_bytes());image=p.parent/m['image_path']
  need(r['status']=='NATIVE_CANDIDATE_BUILT' and m['compiler_sha256']==B3 and r['cold_report_sha256']==COLD and not r['production_activated'] and sha(image.read_bytes())==m['image_sha256'],'exact current development image')
  rr[role]={'manifest_sha256':sha(b),'source_sha256':m['source_sha256'],'image_sha256':m['image_sha256'],'image_bytes':image.stat().st_size,'build_receipt_sha256':sha((p.parent/'build.json').read_bytes()),'compiler_sha256':m['compiler_sha256'],'schema':m['schema']}
  options[role+'_manifest']=str(p);options[role+'_manifest_sha256']=sha(b)
 def build_run(raw,label,expected):
  dest=d/label
  try:exe=build_scalar_workspace(raw,dest,entry='check_all',**options)
  except (ValueError,OverflowError,RuntimeError) as e:raise ActualRefusal(str(e)) from e
  r=json.loads((dest/'build.json').read_bytes());need(r['status']=='NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED' and r['native_entries']=={'graph':1,'module_object':5,'linker':1} and r['compiler_sha256']==B3 and not r['host_instruction_or_relocation_emission'] and not r['target_executed'],'actual original 5-module native path')
  linked=(dest/'linked-core.json').read_bytes();core=verify_program(linked);need(core.sha256==r['core_sha256'] and core.canonical_bytes==linked,'exact linked Core')
  doc=core.as_dict();ops=sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']);need(len(doc['functions'])==q['total_functions']==91 and ops==q['total_operations']==12129,'complete original graph materialization')
  vm=execute_program(core,'check_all',[]);need(vm['status']=='returned' and vm['result']==expected,'independent exact linked Core reference')
  need(sha(exe.read_bytes())==r['executable_sha256'] and (dest/'workspace.json').read_bytes()==raw,'native linked source custody')
  exe.chmod(0o700);p=subprocess.run([str(exe)],capture_output=True,timeout=15);need(p.returncode==expected and not p.stdout and not p.stderr,'actual complete-u8 diamond root result')
  objects=[]
  for row in r['modules']:
   i=row['module_index'];ob=dest/row['object_path'];source=dest/('module-'+str(i)+'.hepta');packet=dest/('module-'+str(i)+'.packet.bin')
   need(sha(ob.read_bytes())==row['object_sha256'] and sha(source.read_bytes())==row['source_sha256'] and sha(packet.read_bytes())==row['packet_sha256'],'exact original module artifact identity')
   objects.append({'module_index':i,'object_sha256':row['object_sha256'],'object_bytes':ob.stat().st_size,'source_sha256':row['source_sha256'],'source_bytes':source.stat().st_size,'packet_sha256':row['packet_sha256'],'packet_bytes':packet.stat().st_size})
  need(sha(exe.read_bytes())==r['executable_sha256'],'actual target bytes unchanged')
  return r,{'status':'ACTUAL_NATIVE_DIAMOND_FULL_U8_ROOT_RETURNED','workspace_sha256':sha(raw),'linked_core_sha256':core.sha256,'linked_functions':len(doc['functions']),'linked_operations':ops,'independent_linked_VM_result':vm['result'],'actual_root_full_u8_returncode':p.returncode,'expected_full_u8':expected,'native_entries':r['native_entries'],'executable_sha256':r['executable_sha256'],'executable_bytes':exe.stat().st_size,'modules':objects,'build_receipt_sha256':sha((dest/'build.json').read_bytes()),'host_JSON_Core_admission_framing_filesystem_custody':r['host_JSON_Core_admission_framing_filesystem_custody']}
 report={'source_commit':HEAD,'source_tree':TREE,'source_contract_sha256':CONTRACT,'cold_sha256':COLD,'nested_sha256':NESTED,'B3_sha256':B3,'fixture':q,'roles':rr,'production_activated':False,'whole_selfhost_qualified':False,'no_installed_scope':True}
 try:r,pos=build_run(w,'positive',0)
 except ActualRefusal as e:
  report.update({'status':'ORIGINAL_TYPED_DIAMOND_PROFILE_REFUSED','reason':str(e),'positive_output_absent':not (d/'positive').exists(),'target_executed':False});(d/'report.json').write_bytes(wire(report));return
 report['positive']=pos
 bad=json.loads(w);op=[z for z in bad['modules'][0]['core']['functions'][0]['blocks'][0]['ops'] if z['out'][0]['name']=='e0'];need(len(op)==1 and op[0]['op']=='const','exact intentional mutation')
 old=op[0]['attrs']['value'];op[0]['attrs']['value']=old^1
 _,neg=build_run(wire(bad),'wrong_expected_control',1);neg['only_expected_u8_changed']={'old':old,'new':old^1};need(all(a['object_sha256']==b['object_sha256'] for a,b in zip(pos['modules'][1:],neg['modules'][1:])),'unchanged four dependency objects');report['wrong_expected_control']=neg
 mismatch=json.loads(w);rows=[z for z in mismatch['modules'][0]['core']['functions'][0]['blocks'][0]['ops'] if z['op']=='call' and z['out'][0]['name']=='v0'];need(len(rows)==1 and rows[0]['attrs']['function']=='mid_a_route00' and len(rows[0]['args'])==2,'exact typed mismatch probe');rows[0]['args'].append(rows[0]['args'][0])
 try:build_scalar_workspace(wire(mismatch),d/'wrong_typed_signature',entry='check_all',**options)
 except (ValueError,OverflowError,RuntimeError) as e:report['typed_signature_refusal']={'reason':str(e),'output_absent':not (d/'wrong_typed_signature').exists(),'alias':'mid_a_route00','actual_call_arity':3,'declared_import_arity':2}
 else:raise AssertionError('unexpected wrong typed signature admission')
 need(report['typed_signature_refusal']['output_absent'],'wrong typed signature produced output')
 linker=ModuleImageSelection('linker',options['linker_manifest'],options['linker_manifest_sha256']);objs=tuple((d/'positive'/x['object_path']).read_bytes() for x in r['modules'])
 try:linker.native.link(objs[:-1],b'check_all')
 except (ValueError,OverflowError) as e:report['missing_shared_leaf_refusal']={'reason':str(e),'public_payload_returned':False}
 else:raise AssertionError('unexpected missing shared leaf acceptance')
 need(current_sources()==json.loads(cold)['source_manifest'] and sha(compiler.read_bytes())==B3,'exact original current source and native compiler preserved')
 report.update({'status':'ACTUAL_ORIGINAL_TYPED_FIVE_MODULE_DIAMOND_NATIVE_PASS','target_executed':True,'full_u8_root_fixed_oracle_rows':len(q['fixed_root_oracle_rows']),'expected_external_call_sites':q['actual_expected_external_call_sites'],'host_instruction_or_relocation_emission':False})
 (d/'report.json').write_bytes(wire(report))
def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';sys.path[:0]=[str(repo),str(Path(__file__).resolve().parent)];out=root/'scalar-diamond-typed'
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and sha(compiler.read_bytes())==B3 and c['status']=='COLD_SELFHOST_REPLAY_PASS' and len(c['checks'])==11 and all(c['checks'].values()) and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(n['checks'].values()) and len(n['checks'])==5157 and len(c['source_manifest'])==2374 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==CONTRACT,'exact #1591 fresh source-bound cold native B3')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'exact current source admission')
 if mode=='child':return child(root,repo,out,compiler,cold,nr)
 def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],check=True,capture_output=True,timeout=20).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE] and not git('status','--porcelain=v1','--untracked-files=all'),'exact current source')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));g=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((g/'memory.current').read_text());mx=(g/'memory.max').read_text().strip();cpu=(g/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':mx,'cgroup_cpu_max':cpu}
 need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and mx!='max' and int(mx)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);(out/'preflight.json').write_bytes(wire(res));env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),'child'],cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['timed_out'],'original bounded experiment did not complete; preserve failure')
 r=(out/'candidate/report.json').read_bytes();x=json.loads(r);need(current_sources()==members,'exact source preserved after actual experiment')
 print(json.dumps({'report_sha256':sha(r),'result':x,'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns']},sort_keys=True))
if __name__=='__main__':main()
