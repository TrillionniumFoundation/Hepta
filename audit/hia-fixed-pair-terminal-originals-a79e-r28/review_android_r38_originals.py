import hashlib,json
from pathlib import Path
R=Path('/tmp/hia-root-recovered-a79e-r23')
p=json.loads((R/'android-r38-complete-packet.json').read_bytes())
outer_raw=(R/'android-r38-outer-original.json').read_bytes();inner_raw=(R/'android-r38-inner-original.json').read_bytes()
o=json.loads(outer_raw);i=json.loads(inner_raw)
assert len(outer_raw)==3045206 and hashlib.sha256(outer_raw).hexdigest()=='4ee3a98d5abe7f43859da873bc64a3f3497a768a882c5efec04260fe3b8b8ba3'
assert len(inner_raw)==3385268 and hashlib.sha256(inner_raw).hexdigest()=='a99db01ad378c9ac22fe3d33c131a9abeeedc566b1f090bc22e6f70ed5776341'
assert o['status']=='PASS_ORIGINAL_C7_ANDROID_A_B_A' and i['status']=='PASS'
assert o['source_pair']=={'core':'0605017aae16820ec4dbb1a948b3d87914a5bd5f','runtime':'121c17d79028c9194c6bb5a70f96c3ce2d3f5ccd'}
assert o['checks']==i['checks']==5616 and o['processes']==i['processes']==6
assert o['original_main_returncode']==0 and o['closure']==[] and o['error'] is None
assert i['elapsed']==o['original_elapsed']<i['whole_seconds']==900
assert i['cleanup_reserve']==o['original_cleanup_reserve']==90
assert o['elapsed_seconds']<o['whole_seconds']==960
assert i['rounds']==o['original_rounds'];rows=i['rounds']
assert [x['generation'] for x in rows]==list('AABBAA')
assert [x['previous'] for x in rows]==['','A','A','B','B','A']
assert [x['version'] for x in rows]==['1','1','2','2','1','1']
assert len({x['pid'] for x in rows})==6 and len({x['uid'] for x in rows})==1
assert {x['package'] for x in rows}=={o['package']}
assert {x['source'] for x in rows}=={o['source_pair']['core']}
assert [x['verified'] for x in rows]==[f'round-{j}-checks-936' for j in range(1,7)]
assert len(i['steps'])==11 and all(x['status']=='COMPLETE' for x in i['steps'])
for k in ['original_R_refusal','restored_exact_A','package_removed','stage_removed']:assert o[k] is True and i[k] is True
assert i['unknown_effect'] is False and o['whole_android_release_qualified'] is False and i['whole_android_release_qualified'] is False
assert o['runtime_code_consumed'] is False and o['android_worker_supported'] is False and o['server_starts']==o['server_stops']==0
assert len(o['commands'])==572
for row in o['commands']:
 assert row['returncode']==0 and row['ECHILD'] is True and row['group_absent'] is True and row['cleanup_errors']==[] and row['timed_out'] is False
for k in ['source','git','tool_domains']:assert o[k+'_before']['sha256']==o[k+'_after']['sha256'] and o[k+'_before']['bytes']==o[k+'_after']['bytes']
assert all(v==o['held_after'][k] for k,v in o['held_before'].items())
assert o['remote_before']==o['remote_after']
t=o['tunnel_cleanup'];assert t['ECHILD'] and t['group_absent'] and t['errors']==[] and t['remote_daemon_signal_count']==0
def body(v):return v.get('structuredContent') or json.loads(''.join(x['text'] for x in v['content'] if x['type']=='text'))
s=body(p['original_process_status']);read=body(p['original_process_read'])
assert s['state']=='succeeded' and s['exit_code']==0 and s['output_complete'] and s['output_durable'] and s['terminal_publication_confirmed'] and s['timed_out'] is False
assert s['job_id']==p['actual_job']=='1a2d1840607-5600-e03'
assert read['stdout']['eof'] and read['stderr']['eof'] and read['stdout']['offset']==0 and read['stderr']['size']==0
terminal_raw=bytes.fromhex(read['stdout']['bytes_hex']);assert len(terminal_raw)==766
terminal=json.loads(terminal_raw);assert terminal['status']==o['status']
review={'schema':'hepta.audit.Android-C7-R4-R38-root-original-review.v1','status':'PASS_FULL_REPORT_AND_ORIGINAL_TERMINAL_READBACK','actual_job':p['actual_job'],'source_pair':o['source_pair'],'outer_report_sha256':hashlib.sha256(outer_raw).hexdigest(),'inner_report_sha256':hashlib.sha256(inner_raw).hexdigest(),'rounds':rows,'actual_checks':5616,'original_commands':572,'original_steps':i['steps'],'original_device_seconds':900,'cleanup_reserve':90,'outer_budget':960,'inner_elapsed':i['elapsed'],'outer_elapsed':o['elapsed_seconds'],'original_known_B_recovery':o['prior_known_B_recovery'],'closure':[],'original_source_Git_tools_held_and_daemon_unchanged':True,'read_only_retry_count':0,'package_removed':True,'stage_removed':True,'runtime_code_consumed':False,'android_worker_supported':False,'whole_android_release_qualified':False,'qualification_transferred_to_b931_db57':False,'per_command_actual_files_and_complete_archive_owner':'core_optimizer; full original archive custody continues separately','root_device_actions':0}
out=R/'android-r38-root-review.json';out.write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':review['status'],'original_checks':5616,'commands':572,'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))
