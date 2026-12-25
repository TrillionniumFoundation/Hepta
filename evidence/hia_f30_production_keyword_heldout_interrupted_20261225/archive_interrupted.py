"""Preserve only actual extant partial final scope after transport/VM interruption."""
from pathlib import Path
import hashlib,json,zipfile,stat,shutil,os
P=Path;home=P(__file__).resolve().parent;scope='keyword-heldout';p=home/scope
sha=lambda b:hashlib.sha256(b).hexdigest()
prraw=(home/'preregister.json').read_bytes();pr=json.loads(prraw)
assert sha(prraw)=='75159598637331e382ace350e8ce155c5c0c4f1f42832c2deafc132c6915d90d'
assert not (p/'owner.json').exists() and not (p/'candidate/campaign.json').exists()
arms=sorted((p/'candidate').glob('arm-*'));assert len(arms)==1 and arms[0].name=='arm-00'
arm=arms[0];assert not (arm/'arm.json').exists()
pre=json.loads((home/'preflight/candidate/preflight.json').read_bytes())
expected={r['position']:r for r in pre['records'] if (r['profile'],r['split'])==('keyword','heldout')}
observed=[]
for receipt in sorted(arm.glob('case-*.receipt.json')):
    label=receipt.name.removesuffix('.receipt.json');i=int(label.rsplit('-',1)[1])
    raw=receipt.read_bytes();r=json.loads(raw);c=pr['splits']['heldout'][i];e=expected[i]
    src=(arm/(label+'.input.bin')).read_bytes();out=(arm/(label+'.output.bin')).read_bytes()
    assert sha(src)==c['sha256']==e['source_sha256']==r['input_sha256']
    assert sha(out)==e['output_sha256']==r['output_sha256']
    assert r['artifact_sha256']==pr['images']['keyword']['A']['sha256'] and r['status']=='returned' and r['core_u32']==e['outcome'][1]
    assert r['source_unchanged'] is True and r['forbidden_compiler_modules_loaded']==[]
    observed.append({'position':i,'id':c['id'],'receipt_sha256':sha(raw),'source_sha256':sha(src),'output_sha256':sha(out),
                     'complete_actual_original_case_receipt_matches_frozen_preflight':True})
requests=[]
for request in sorted(arm.glob('case-*.request.json')):
    label=request.name.removesuffix('.request.json');i=int(label.rsplit('-',1)[1]);r=json.loads(request.read_bytes())
    src=(arm/(label+'.input.bin')).read_bytes();c=pr['splits']['heldout'][i]
    assert sha(src)==c['sha256']==r['source_sha256'] and r['image_sha256']==pr['images']['keyword']['A']['sha256']
    requests.append({'position':i,'id':c['id'],'request_sha256':sha(request.read_bytes()),'source_sha256':sha(src),
                     'actual_receipt_present':(arm/(label+'.receipt.json')).is_file(),'actual_output_present':(arm/(label+'.output.bin')).is_file()})
assert len(observed)==4 and len(requests)==5
out=home/(scope+'-interrupted-publish');out.mkdir()
rows={};unique={}
def add(name,f):
    raw=f.read_bytes();h=sha(raw);rows[name]={'sha256':h,'bytes':len(raw),'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
for f in sorted(p.rglob('*')):
    if f.is_file():
        assert not f.is_symlink();add(scope+'/'+str(f.relative_to(p)),f)
for name in ('keyword-heldout-launch.json','keyword-heldout-prelaunch/STARTED.json','between-scope-reconnect.json'):
    add(name,home/name)
archive=home/(scope+'-interrupted-content.zip')
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for h,f in sorted(unique.items()):
        info=zipfile.ZipInfo(h);info.compress_type=zipfile.ZIP_DEFLATED
        with z.open(info,'w') as w,f.open('rb') as r:shutil.copyfileobj(r,w,1<<20)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(unique)
    for name,r in rows.items():
        f=home/name;b=f.read_bytes();assert b==z.read(r['sha256']) and len(b)==r['bytes'] and sha(b)==r['sha256'] and stat.S_IMODE(f.stat().st_mode)==r['mode']
parts=[];h=hashlib.sha256()
with archive.open('rb') as f:
    for i,b in enumerate(iter(lambda:f.read(180000),b'')):
        name=f'{scope}-interrupted-content.zip.part{i:03d}';(out/name).write_bytes(b);parts.append({'path':name,'bytes':len(b),'sha256':sha(b)})
for row in parts:
    b=(out/row['path']).read_bytes();assert sha(b)==row['sha256'];h.update(b)
assert h.hexdigest()==sha(archive.read_bytes())
(out/'raw-custody.json').write_text(json.dumps({'scope':scope,'actual_extant_partial_files':rows,'original_raw_bytes':sum(r['bytes'] for r in rows.values()),
 'unique_contents':len(unique),'packed_bytes':archive.stat().st_size,'packed_sha256':h.hexdigest(),'parts':parts,
 'every_actual_extant_raw_byte_and_mode_verified':True,'actual_owner_terminal_receipt_present':False,
 'recovery':'join ordered parts; SHA-named ZIP contents; restore paths/modes; no absent historical/terminal files synthesized'},sort_keys=True,indent=2)+'\n')
report={'schema':'hepta.hia.f30-production-keyword-heldout-interrupted.v1','status':'INCONCLUSIVE_TRANSPORT_INTERRUPTED_NO_ACTUAL_OWNER_TERMINAL',
 'immutable_preregister_sha256':sha(prraw),'preregister_pr':2048,'prelaunch_pr':2060,'attempt_id':'f30-keyword-heldout-20261225T015343Z',
 'actual_launch_requested_utc':'2026-12-25T01:54:06Z','observed_reconnect_during_owner':True,
 'actual_complete_arm_count':0,'actual_original_completed_case_receipts':observed,'actual_original_requested_cases':requests,
 'owner_terminal_receipt_present':False,'campaign_terminal_report_present':False,'actual_owner_returncode':None,
 'current_reconnected_boot_id_sha256':sha(P('/proc/sys/kernel/random/boot_id').read_bytes()),
 'current_host_uptime_seconds':float(P('/proc/uptime').read_text().split()[0]),
 'new_owner_relaunched':False,'old_partial_raw_reconstructed':False,
 'previous_independent_complete_remote_terminal_PRS':[2055,2057,2059],
 'overall_preregistered_four_scope_verdict':'NOT_COMPLETED_NO_ADOPTION_OR_POOLED_VERDICT',
 'current_cold_qualified':False,'default_changed':False}
(out/'interruption-report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
shutil.copyfile(p/'owner.json.request.json',out/'actual-owner-request.json')
shutil.copyfile(home/'keyword-heldout-launch.json',out/'actual-launch-request.json')
shutil.copyfile(P(__file__),out/'archive_interrupted.py')
print(len(rows),sum(r['bytes'] for r in rows.values()),len(unique),archive.stat().st_size,len(parts),h.hexdigest(),len(observed),len(requests))
