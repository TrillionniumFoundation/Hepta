import base64,hashlib,json,pathlib,struct,zipfile
base=pathlib.Path('/tmp/hia-parent-facts-original-49515441001')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def read(name):return (base/'raw'/name).read_bytes()
manifest=json.loads((base/'MANIFEST.json').read_bytes())
files=[]
for row in manifest['members']:
 raw=read(row['path']);assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 files.append({'path':'raw/'+row['path'],'pin':pin(raw),'content_base64':base64.b64encode(raw).decode()})
a=json.loads(read('RESULT.json'));c=json.loads(read('child/CHILD_RESULT.json'));o=json.loads(read('parent-facts.OWNER.json'));i=json.loads(read('child/output/parent-facts.result.json'))
wire=read('child/output/parent-facts.stdout');assert len(wire)==24 and wire[:8]==b'HIAPID01'; pid,ppid=struct.unpack('<QQ',wire[8:])
assert (pid,ppid)==(2,1)
assert a['facts']==c['facts'] and a['facts']['wire']==pin(wire)
assert a['passed'] is True and c['passed'] is True and a['hia_product_executions']==c['hia_product_executions']==0
assert a['inputs_preserved'] is True and c['inputs_preserved'] is True
assert a['source_before']==a['source_after']==c['source_before']==c['source_after'] and len(a['source_before']['files'])==7
assert a['environment_before']==a['environment_after']==c['environment_before']==c['environment_after']
assert c['probe_image']==c['probe_image_after'] and c['probe_image']['pin']==pin(read('child/installed/namespace-parent-facts'))
assert a['runner']=={'GITHUB_REF':'refs/heads/audit/hia-installed-parent-namespace-facts-38b4-v1','GITHUB_RUN_ATTEMPT':'1','GITHUB_RUN_ID':'49515441001','GITHUB_SHA':'63e23474c02f4d92270820b9b65802b35fb12983','ImageOS':'ubuntu22','ImageVersion':'20261207.385.1'}
assert o['qualification_seconds']==180 and o['cleanup_seconds']==3 and o['returncode']==0 and o['status']=='OWNED_PROCESS_COMPLETED' and o['timed_out'] is False
assert o['exit_observed_before_deadline'] is True and o['cleanup']['complete'] is True and o['cleanup']['observed_echild'] is True and o['cleanup']['remaining_direct_children']==[]
assert len(a['commands'])==1 and a['commands'][0]['returncode']==0 and a['commands'][0]['evidence_complete'] is True
assert a['commands'][0]['owner_receipt']=={k:pin(read('parent-facts.OWNER.json'))[k] for k in ('bytes','sha256')}
assert i['returncode']==0 and i['stdout']=={k:pin(wire)[k] for k in ('bytes','sha256')} and i['stderr']['bytes']==0
assert i['isolation']['passed'] is True and i['isolation']['root_entries']==['dev','installed','output','proc','tmp'] and set(i['isolation']['namespaces'])=={'mnt','net','pid'} and len(i['isolation']['original_inputs_unavailable'])==3
summary={'schema':'hepta.audit.namespace-parent-facts-original-readback-summary.v1','readback_passed':True,'run_id':49515441001,'job_id':152440771764,'attempt':1,'head':'63e23474c02f4d92270820b9b65802b35fb12983','artifact_id':16867908331,'archive':manifest['archive'],'members':manifest['member_count'],'expanded_bytes':manifest['expanded_bytes'],'facts':{'pid':pid,'ppid':ppid,'wire':pin(wire),'raw_hex':wire.hex()},'outer_result':pin(read('RESULT.json')),'child_result':pin(read('child/CHILD_RESULT.json')),'owner':pin(read('parent-facts.OWNER.json')),'source_seven_files_unchanged':True,'environment_unchanged':True,'isolated_five_roots':i['isolation']['root_entries'],'original_origins_unavailable':i['isolation']['original_inputs_unavailable'],'owner_seconds':180,'cleanup_seconds':3,'owner_returncode':0,'timed_out':False,'cleanup_complete':True,'observed_echild':True,'native_hia_product_executions':0,'original_install_run':49507872047,'original_install_exit_code':65,'original_install_failed_preserved':True,'fix_native_qualified':False,'installed_rebuild_qualified':False,'current1913_qualified':False,'reader_note':'First read completed ZIP CRC, all members and MANIFEST; its display loop then misselected outer empty parent-facts.stdout and asserted. This successor only reads the existing exact retained files. No download, probe, HIA or product replay.'}
raw=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode();(base/'SUMMARY.json').write_bytes(raw)
for path in ('original.zip','MANIFEST.json','SUMMARY.json'):
 raw=(base/path).read_bytes();files.append({'path':path,'pin':pin(raw),'content_base64':base64.b64encode(raw).decode()})
print(json.dumps({'summary':summary,'files':files}))
