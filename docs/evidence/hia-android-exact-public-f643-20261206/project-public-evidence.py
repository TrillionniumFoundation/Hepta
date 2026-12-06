#!/usr/bin/env python3
"""Project immutable completed Android reports without serials, LAN keys or peers."""
import hashlib
import json
import pathlib
import zipfile

BASE = pathlib.Path('/home/qq/hia-android-direct-3b9a3c44')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def canonical(row):
    return (json.dumps(row, sort_keys=True, separators=(',', ':'))+'\n').encode()

def native(row):
    child, owner = row['child'], row['owner']
    before, after = bytes.fromhex(child['payload_before_hex']), bytes.fromhex(child['payload_after_hex'])
    assert before == after and pin(before) == row['complete_loaded_bytes']
    return {'native_stdout': row['native_stdout'], 'complete_loaded_bytes': row['complete_loaded_bytes'],
        'business_word_calls': row['business_word_calls'], 'finite': row['finite'],
        'whole_original_deadline': row['whole_original_deadline'], 'owner': owner,
        'child': {key: child[key] for key in ('machine', 'finite', 'byte', 'size', 'digest',
            'cpu_limit_seconds', 'address_space_limit_bytes', 'core_limit_bytes', 'parent_death_signal',
            'protection', 'payload_bytes', 'file_bytes', 'readback_before_entry', 'readback_after_entry',
            'resource_before', 'resource_after', 'page_size')},
        'whole_child_record': pin(canonical(child)), 'before_after_payload_equal': True}

def build(label, archive_sha, owner_job):
    assert label == 'public-f643'
    path = BASE / 'current-public-build-f643.zip'
    raw = path.read_bytes(); assert pin(raw)['sha256'] == archive_sha
    with zipfile.ZipFile(path) as z:
        report_raw = z.read('REPORT.json'); report = json.loads(report_raw)
        commands=[]
        for i, row in enumerate(report['commands']):
            matches=[name for name in z.namelist() if name.startswith('commands/'+str(i).zfill(3)+'-') and name.endswith('/RESULT.json')]
            assert len(matches)==1
            prefix=matches[0][:-len('RESULT.json')]; result_raw=z.read(matches[0])
            assert json.loads(result_raw)==row
            for stream in ('stdout','stderr'): assert pin(z.read(prefix+stream))==row[stream]
            commands.append({'label':prefix.split('/')[1], 'owner_result':pin(result_raw),
                **{key:row[key] for key in ('seconds','cleanup_seconds','elapsed_ns','returncode','timed_out',
                    'terminal_echild','cleanup_error','stdout','stderr')}})
        assert report['status']=='PASS_BUILD' and len(commands)==14
        image=report['image']
        return {'owner_job':owner_job,'archive':pin(raw),'report':pin(report_raw),
            'source_commit':report['source_manifest']['source_commit'], 'source_tree':report['source_manifest']['source_tree'],
            'source_manifest_sha256':report['source']['manifest']['sha256'],
            'package':report['package'],'commands':commands,
            'command_span_ns':commands and report['commands'][-1]['ended_ns']-report['commands'][0]['started_ns'],
            'command_elapsed_sum_ns':sum(row['elapsed_ns'] for row in commands),
            'native_workspace':report.get('native_workspace'),
            'emission':report['emission'],'apk':pin(z.read('hia-android-current.apk')),
            'final_elf':pin(z.read('libhia_sha_v9.so')),
            'loaded_payload':{'bytes':image['payload_bytes'],'sha256':image['payload_sha256']},
            'application':report['application'],'private_debug_key_included':False,
            'claims':report['claims']}

def observation(label, owner_job):
    path=BASE/('qualification-'+label)/'RESULT.json';raw=path.read_bytes();report=json.loads(raw)
    assert report['status']=='PASS_CURRENT_DIRECT_ANDROID_FINITE_LAN_APP_RESTART'
    folder=path.parent; commands=[]
    for i,row in enumerate(report['commands']):
        choices=list((folder/'commands').glob(str(i).zfill(3)+'-*'));assert len(choices)==1
        result_raw=(choices[0]/'RESULT.json').read_bytes();assert json.loads(result_raw)==row
        for stream in ('stdout','stderr'):
            actual=pin((choices[0]/stream).read_bytes());assert actual=={key:row[stream][key] for key in actual}
        commands.append({'label':choices[0].name,'owner_result':pin(result_raw),
            **{key:row[key] for key in ('max_seconds','cleanup_seconds','elapsed_ns','returncode','timed_out',
                'terminal_echild','process_group_empty','cleanup_started_ns','cleanup_deadline_ns','error')},
            'stdout':{key:row['stdout'][key] for key in ('bytes','sha256')},
            'stderr':{key:row['stderr'][key] for key in ('bytes','sha256')}})
    exchanges=[]
    for row in report['lan_exchanges']:
        target=pathlib.Path(row['path'])/'report.json';target.relative_to(folder/'lan')
        exchange_raw=target.read_bytes();assert pin(exchange_raw)==row['report'];exchange=json.loads(exchange_raw)
        exchanges.append({'sequence':row['sequence'],'operation':row['command'][0],'status':row['status'],
            'report':pin(exchange_raw),'business_outcome':exchange.get('business_outcome'),
            'stream_eof_observed':exchange.get('stream_eof_observed'),
            'final_response_bytes_read':exchange.get('final_response_bytes_read')})
    checks=report['checks']; originals=[]
    for row in checks['originals']:
        assert row['digest']==hashlib.sha256(bytes([row['byte']])*row['size']).hexdigest()
        originals.append({key:row[key] for key in ('request_id','byte','size','version','generation','digest','receipt')}
            | {'native':native(row['native'])})
    assert len(exchanges)==41 and len(originals)==9 and checks['native_word_calls_this_observation']==72
    return {'owner_job':owner_job,'report_path':str(path),'report':pin(raw),'status':report['status'],
        'package':report['package'],'device':report['device'],'device_identity_redacted':True,
        'claims':report['claims'],'build_binding':report['build_binding'],
        'work_ns':report['original_work_ns'],'cleanup_ns':report['cleanup_ns'],
        'elapsed_ns':report['ended_ns']-report['entry_ns'],
        'completed_inside_original_deadline':report['ended_ns']<=report['original_deadline_ns'],
        'commands':commands,'lan_exchanges':exchanges,'finite':native(checks['finite']),
        'original_finite_observations':checks['finite']['original_finite_observations'],
        'originals':originals,'replayed':checks['replayed'],'recovery':checks['recovery'],
        'server_events':checks['server_events'],
        'visibility':{key:checks[key] for key in ('visible_initial','visible_restarted','visible_stopped')},
        'native_word_calls':72,'native_children':checks['native_children_this_observation'],
        'replay_native_calls':checks['replay_native_calls'],'alternative_image_adoption':checks['alternative_image_adoption']}

def expiry(name, job):
    path=BASE/name/'RESULT.json';raw=path.read_bytes();r=json.loads(raw)
    result={'owner_job':job,'report_path':str(path),'report':pin(raw),'status':r['status'],
        'work_ns':r['original_work_ns'],'cleanup_ns':r['cleanup_ns'],'elapsed_ns':r['ended_ns']-r['entry_ns'],
        'commands':len(r['commands']),'lan_connections':len(r['lan_exchanges']),'no_business':r['no_business'],
        'all_terminal_echild':all(x['terminal_echild'] is True for x in r['commands']),
        'all_groups_empty':all(x['process_group_empty'] is True for x in r['commands']),
        'timed_out_commands':sum(x['timed_out'] is True for x in r['commands']),
        'original_main_report':r['original_main_report']}
    if 'natural_expiry' in r['checks']:
        v=r['checks']['natural_expiry'];result['natural_expiry']=v
        result['clear_after_deadline_ns']=v['observed_elapsed_ns']-v['original_deadline_elapsed_ns']
        result['business_state_unchanged']=r['business_state_unchanged']
        result['original_session_deadline_unchanged']=r['original_session_deadline_unchanged']
        result['zero_request_session_unchanged']=r['zero_request_session_unchanged']
    return result

out=BASE/'public-android-f643-evidence.json'
assert not out.exists()
b=build('public-f643','e7d05467508e5fba2118436cd871f708d1181104795cbf94d6184fe0d4d082b2','1a24c91c1c2-e37d-149f8')
d=observation('public-f643','1a24c95695d-e37d-14a18')
assert b['source_commit']=='f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c'
assert b['source_tree']=='81c14eac81bedb81d98f093e6f6f2d0897a54e38'
assert b['source_manifest_sha256']=='f35a37e8459dafd2894a242a669490678b0e5e1b3f6fbf41045092ed473ae479'
assert b['package']==d['package']=='org.hepta.directarm64.nativeworkspace.public20261206a'
assert d['native_word_calls']==72 and d['native_children']==10 and d['replay_native_calls']==0
assert d['work_ns']==600000000000 and d['cleanup_ns']==3000000000
assert all(x['terminal_echild'] is True and x['process_group_empty'] is True and x['timed_out'] is False and x['error'] is None for x in d['commands'])
old_raw=(BASE/'qualification-v1/RESULT.json').read_bytes();old=json.loads(old_raw)
assert old['status']=='UNKNOWN' and pin(old_raw)['sha256']=='7ab4e085f375d83fbdb4f6e06d5ba819c163b192f9de30a6ca459fec8cc9a001'
result={'schema':'hepta.hia.android-exact-public-native-workspace-evidence.v1',
 'qualification_scope':'actual public f643 source, finite direct AArch64 business, bounded foreground Activity, actual LAN and app-process restart',
 'source_is_actual_public_git_commit':True,'build':b,'device':d,
 'collection_sidecar_failure':{'owner_job':'1a24c924d96-e37d-149fe','exit_code':1,'cause':'sidecar selected app_file_observation instead of device_receipts as JSON reader','build_reexecuted':False},
 'corrected_read_only_collection_admission':{'owner_job':'1a24c9302e1-e37d-14a01','exit_code':0,'same_archive':b['archive']},
 'preserved_previous_unknown':{'report':pin(old_raw),'status':old['status'],'owner_job':'1a24c4c692c-e37d-146ec','package':old['package']},
 'prior_private_source_passes_remain_separate':['0aa5af6aaf98243efed4878e670402d3b8d89354','1e5a879e24017c3313624799819640a0db1ea8b5'],
 'open':{'device_os_reboot':True,'alternative_image_adoption_and_rollback':True,'whole_runtime_pair':True,
 'self_hosted_android_compiler':True,'background_android_platform':True,'iOS_device_installation':True}}
raw=canonical(result)
inventory=json.loads((BASE/'device-inventory.json').read_bytes())
assert inventory[0][0].encode() not in raw
private=json.loads((BASE/'qualification-public-f643/lan-session-private.json').read_bytes())
for key in ('address','key_hex','secret','secret_hex','auth_key','hmac_key'):
 value=private.get(key)
 if isinstance(value,str) and len(value)>4:assert value.encode() not in raw,key
with out.open('xb') as f:f.write(raw)
print(json.dumps({'status':'PASS_EXACT_PUBLIC_EVIDENCE_PROJECTION','path':str(out),'pin':pin(raw),
 'device_report':d['report'],'device_elapsed_ns':d['elapsed_ns'],'work_ns':d['work_ns'],'cleanup_ns':d['cleanup_ns'],
 'native_word_calls':d['native_word_calls'],'native_children':d['native_children'],'replay_native_calls':d['replay_native_calls'],
 'commands':len(d['commands']),'lan_exchanges':len(d['lan_exchanges']),
 'forced_cleanup_intervals':sum(x['cleanup_started_ns'] is not None for x in d['commands']),
 'all_echild_and_group_empty':True,'device_model':d['device']['ro.product.model'],
 'contains_device_serial_or_lan_secret':False},sort_keys=True))
