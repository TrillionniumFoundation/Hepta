from pathlib import Path
import ast,base64,hashlib,json,re,stat,struct,tarfile
B=Path('/tmp/hia-F5-default-complete-96e358'); O=B/'originals'
def strict(raw):
    def pairs(rows):
        out={}
        for k,v in rows:assert k not in out;out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def take(row):return {k:row[k] for k in ('bytes','sha256')}
def gid(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def owner(row):
    assert row['complete'] and row['observed_echild'] and row['external_operator_unit_cleanup_required'] is False
    assert all(row[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
    assert all(x['returncode']==0 for x in row['reaped'])
def tree_id(rows):
    root={}
    for path,row in rows.items():
        p=Path(path);assert not p.is_absolute() and '..' not in p.parts and p.as_posix()==path
        d=root
        for part in p.parts[:-1]:d=d.setdefault(part,{})
        assert p.name not in d;d[p.name]=(row['git_mode'],row['git_blob'])
    def fold(d):
        entries=[]
        for name,v in d.items():
            mode,target=('40000',fold(v)) if isinstance(v,dict) else v
            entries.append(((name+('/' if mode=='40000' else '')).encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(target)))
        return gid('tree',b''.join(v for k,v in sorted(entries)))
    return fold(root)
def parse_index(raw):
    assert hashlib.sha1(raw[:-20]).digest()==raw[-20:]
    signature,version,count=struct.unpack_from('>4sII',raw);assert signature==b'DIRC' and version in (2,3) and count==9324
    pos=12;rows={};headers={}
    for i in range(count):
        start=pos;assert pos+62<len(raw)-20
        fields=struct.unpack_from('>10I',raw,pos);oid=raw[pos+40:pos+60].hex();flags=struct.unpack_from('>H',raw,pos+60)[0]
        pos+=62;extended=0
        if flags&0x4000:
            assert version>=3;extended=struct.unpack_from('>H',raw,pos)[0];pos+=2
        end=raw.index(b'\0',pos);name=raw[pos:end].decode();assert name not in rows and flags&0x3000==0
        assert flags&0xfff==min(len(name.encode()),0xfff)
        pos=start+((end-start+1+7)//8)*8;assert raw[end:pos]==b'\0'*(pos-end)
        rows[name]=(format(fields[6],'o'),oid)
        headers[name]={'flags':flags,'extended':extended,'stat':fields}
    extensions=[]
    while pos<len(raw)-20:
        tag=raw[pos:pos+4];size=struct.unpack_from('>I',raw,pos+4)[0];pos+=8
        assert pos+size<=len(raw)-20;extensions.append((tag,raw[pos:pos+size]));pos+=size
    assert pos==len(raw)-20
    return rows,headers,extensions

archive=(B/'originals.tar.xz').read_bytes()
assert pin(archive)=={'bytes':1461512,'sha256':'b2e5382041ecd96913f88e078e466a0a9e88d9e10e0ab3f5d5012527abcafc08'}
with tarfile.open(B/'originals.tar.xz') as t:
    members=t.getmembers();assert len(members)==len({x.name for x in members})==75
    assert all(x.isfile() and not x.issparse() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
    bodies={x.name:t.extractfile(x).read() for x in members}
manifest=strict(bodies['MANIFEST.json']);spec=strict((B/'METADATA.json').read_bytes());collector=strict((B/'RESULT.json').read_bytes())
assert bodies['MANIFEST.json']==(B/'MANIFEST.json').read_bytes()
assert pin(bodies['MANIFEST.json'])=={'bytes':29104,'sha256':'030f257f8b3f9b965542caef37ea3bde028c54ca46b4ea0be2dfe226f0b000aa'}
assert manifest['original_file_count']==len(manifest['files'])==73
assert len(spec['files'])==67 and len(spec['provided'])==6
pins={x['member']:take(x) for x in [*spec['files'],*spec['provided']]};assert len(pins)==73
assert set(bodies)==set(pins)|{'MANIFEST.json','WHEEL-STREAM-REVIEW.json'}
assert sum(len(bodies[k]) for k in pins)==manifest['original_bytes']==17904309
for row in manifest['files']:
    name=row['path'];assert pin(bodies[name])==take(row)==pins[name] and bodies[name]==(O/name).read_bytes()
for name in ('MANIFEST.json','WHEEL-STREAM-REVIEW.json'):assert bodies[name]==(O/name).read_bytes()==(B/name).read_bytes()
assert collector['status']=='COMPLETE' and collector['pure_data_only'] and not collector['source_or_product_modified']
assert collector['product_or_git_execution_count']==0 and collector['wheel_bodies_in_archive'] is False
assert collector['archive']==pin(archive) and collector['manifest']==pin(bodies['MANIFEST.json']) and collector['wheel_stream_review']==pin(bodies['WHEEL-STREAM-REVIEW.json'])
assert collector['original_file_count']==73 and collector['archive_member_count']==75 and collector['original_bytes']==17904309
assert collector['wall_seconds']==8.273466712795198<180
assert collector['all_control_originals_reread_equal'] and collector['all_four_wheels_streamed_twice_unchanged'] and collector['full_archive_readback_equal']
assert collector['collector']==pin((B/'collect-F5-default-complete-v1.py').read_bytes()) and collector['spec']==pin((B/'METADATA.json').read_bytes())
def doc(name):return strict(bodies[name])
def carrier(name):return strict(doc(name)['content'][0]['text'])
head='18fe607db5f0c0b0b1ff950c7115e5d15e282095';tree='d7a247203c0a9237d73e170483f6de5a1235ad39';parent='2586e821a936bb980fb884f3b0cab641f037eb0c'
r=doc('original/RESULT.json');assert pin(bodies['original/RESULT.json'])=={'bytes':17678,'sha256':'da83891a3b8c06a299be29ed3673d1b059865c1dc9c8e3e6fd7aaafbf5b51448'}
assert r['passed'] and r['all_original_run_blocks_passed'] and r['all_original_run_blocks_unchanged'] and r['all_source_bytes_modes_head_staged_entries_unchanged']
assert r['elapsed_seconds']==5789.232439900283<r['original_job_budget_seconds']==21600
assert (r['source_head'],r['source_tree'],r['source_parent'])==(head,tree,parent)
assert all(r[k] is False for k in ('absolute_safety_proved','general_execution_authority_granted','whole_language_soundness_proved','whole_worker_business_qualified','github_actions_execution'))
assert r['wrapper']==pin(bodies['protocol/ORIGINAL-DEFAULT-OWNER.py']) and r['baseline']==pin(bodies['protocol/DEFAULT_BASELINE.json'])
baseline=doc('protocol/DEFAULT_BASELINE.json');assert baseline['job_seconds']==21600 and baseline['source']=={'bytes':600353343,'files':9324,'head':head,'tree':tree,'parent':parent}
assert bodies['original/INPUTS-before.json']==bodies['original/INPUTS-after.json']
assert bodies['original/INPUTS-before.commit']==bodies['original/INPUTS-after.commit']
assert bodies['original/INPUTS-before.staged']==bodies['original/INPUTS-after.staged']
index_values={}
for side in ('before','after'):
    prefix='original/INPUTS-'+side;raw=bodies[prefix+'.json'];m=strict(raw);rows={x['path']:x for x in m['files']}
    assert len(rows)==len(m['files'])==9324 and sum(x['bytes'] for x in rows.values())==600353343
    assert m['head']==head and m['tree']==tree and tree_id(rows)==tree
    assert pin(raw)==take(r['source_'+side])=={'bytes':2755863,'sha256':'61bbd36509a12915aa30dd7ba5eea358e6f2bf8743c31edcbe63122b15f048c4'}
    for row in rows.values():assert row['git_mode'] in ('100644','100755') and row['mode']==(0o500 if row['git_mode']=='100755' else 0o400)
    commit=bodies[prefix+'.commit'];assert gid('commit',commit)==head and pin(commit)==r['git_'+side]['commit']
    headers=commit.split(b'\n\n',1)[0].splitlines();assert headers[0]==b'tree '+tree.encode() and [x[7:].decode() for x in headers if x.startswith(b'parent ')]==[parent]
    staged={}
    for item in bodies[prefix+'.staged'].split(b'\0'):
        if not item:continue
        meta,name=item.split(b'\t',1);mode,blob,stage=meta.decode().split();name=name.decode();assert stage=='0' and name not in staged;staged[name]=(mode,blob)
    assert staged=={n:(x['git_mode'],x['git_blob']) for n,x in rows.items()}
    assert pin(bodies[prefix+'.staged'])==r['git_'+side]['staged_entries'] and pin(bodies[prefix+'.index'])==r['git_'+side]['index']
    index_values[side]=parse_index(bodies[prefix+'.index']);assert index_values[side][0]==staged
assert index_values['before'][0]==index_values['after'][0] and index_values['before'][2]==index_values['after'][2]
for name,a in index_values['before'][1].items():
    z=index_values['after'][1][name];assert a['flags']==z['flags'] and a['extended']==z['extended'] and a['stat'][6]==z['stat'][6]
assert r['raw_git_index_bytes_equal_observation'] is False and bodies['original/INPUTS-before.index']!=bodies['original/INPUTS-after.index']
sources={n[7:]:v for n,v in bodies.items() if n.startswith('source/')};assert len(sources)==len(baseline['critical_source_pins'])==31
for name,raw in sources.items():
    wanted=baseline['critical_source_pins'][name]
    assert set(wanted)=={'bytes','sha256','git_blob','git_mode'}
    assert pin(raw)==take(rows[name])==take(wanted) and gid('blob',raw)==rows[name]['git_blob']==wanted['git_blob']
    assert rows[name]['git_mode']==wanted['git_mode']
workflow=sources['.github/workflows/hia-native-default-install.yml'];assert pin(workflow)==r['workflow_pin']==take(baseline['workflow'])
assert pin(bodies['original/workflow-environment.txt'])==r['workflow_environment']
lines=workflow.decode().splitlines();scripts=[]
for i,line in enumerate(lines):
    if not line.startswith('        run: '):continue
    value=line[13:]
    if value!='|':scripts.append((value+'\n').encode());continue
    block=[]
    for nextline in lines[i+1:]:
        if not nextline.startswith('          '):break
        block.append(nextline[10:])
    scripts.append(('\n'.join(block)+'\n').encode())
assert len(scripts)==len(r['steps'])==4
reaped=[]
for i,step in enumerate(r['steps']):
    assert step['exit_code']==0 and step['elapsed_seconds']<step['timeout_seconds']<=21600
    owner(step['process_ownership']);reaped.extend(step['process_ownership']['reaped'])
    assert scripts[i]==bodies[f'original/step-{i:02d}.sh']
    for ext,k in [('sh','script'),('stdout','stdout'),('stderr','stderr')]:assert pin(bodies[f'original/step-{i:02d}.{ext}'])==take(step[k])
    assert take(step['script'])==take(baseline['run_blocks'][i])
owner(r['process_cleanup_before_source_reread']);owner(r['terminal_process_ownership']);assert len(reaped)==3
assert r['python_identity']['version'].startswith('3.12.14 ') and r['python_identity']['dependencies']==baseline['dependencies']
assert r['workflow_python_requirement']==baseline['python_requirement']=='3.12.14'
assert len(r['evidence'])==12
for name,row in r['evidence'].items():assert pin(bodies['original/'+name])==row

prefix='original/tmp/hia-native-default-install/'
actual=doc(prefix+'result.json');assert actual['passed'] and actual['source_head']==head and actual['public_default_calls']==actual['actual_native_builds']==2
assert actual['reference_build_called'] is False and actual['terminal_source_unchanged'] and not actual['whole_native_delivery_qualified'] and not actual['worker_business_qualified']
assert [x['name'] for x in actual['cases']]==['omitted','explicit-false']
wheelpin={'bytes':316129396,'sha256':'bb3f1d1a84712de32fdd58c4a08063bca2dbf267b0400848ccf3ea2bc0c88c2d'}
clis=[];case_summaries=[]
for i,case in enumerate(actual['cases']):
    name=case['name'];cp=prefix+name+'/';release=cp+'work-0/release/'
    assert case['config_settings_supplied'] is bool(i) and case['config_settings']==({'hia.reference-wheel':'false'} if i else None)
    assert case['qualified_first_cold_reused'] is bool(i) and case['observed_reference_calls']==[]
    assert len(case['actual_native_adapter_calls'])==1 and case['actual_native_adapter_calls'][0]['returned'] and case['actual_native_adapter_calls'][0]['wheel_pin']==wheelpin
    gate=doc(cp+'artifact-gate/result.json');adapter=doc(release+'build.json');native=doc(release+'distribution.json');wheel=doc(release+'wheel/build.json')
    assert gate==case['artifact_gate'] and pin(bodies[release+'build.json'])==case['native_build_report'] and pin(bodies[release+'wheel/build.json'])==case['native_wheel_report']
    assert all(d['passed'] for d in (gate,adapter,native,wheel))
    assert adapter['source_head']==head and adapter['terminal_inputs_unchanged'] and not adapter['qualification_granted_by_bridge']
    assert take(adapter['native_receipt'])==pin(bodies[release+'distribution.json']) and adapter['native_wheel_build']==pin(bodies[release+'wheel/build.json'])
    assert len(adapter['calls'])==1 and adapter['calls'][0]['returncode']==0 and adapter['calls'][0]['terminal'] and adapter['calls'][0]['native_descendants_only']
    assert adapter['calls'][0]['stdout']==pin(bodies[release+'distribution.json']) and adapter['calls'][0]['elapsed_ns']<=adapter['calls'][0]['timeout_seconds']*10**9
    assert native['scope']=='distribution' and native['native_distribution_qualified'] and native['source_and_inputs_unchanged'] and native['cold_fresh'] is False
    assert native['installed_rebuild_equal'] and native['installed_verify_passed'] and native['installed_members_verified']==369 and not native['whole_worker_or_public_qualification_claimed']
    assert len(native['stages'])==8 and sum(x['executed'] for x in native['stages'])==7
    for stage,wanted in zip(native['stages'],baseline['native_stages'],strict=True):
        assert (stage['name'],stage['wall_limit_seconds'],stage['cleanup_wall_limit_seconds'])==(wanted['name'],wanted['seconds'],wanted['cleanup'])
        assert stage['executed'] is (stage['name']!='cold')
    assert take(native['wheel'])==wheel['wheel']==gate['archive']['wheel']==wheelpin
    assert wheel['zip_readback_verified'] and wheel['source_and_package_fenced'] and wheel['source_and_inputs_unchanged'] and wheel['native_zip_all_bytes'] and wheel['published']
    assert wheel['complete_release_members_preserved'] and wheel['members']==369 and len(wheel['wheel_members'])==373
    archived=gate['archive'];assert archived['archive_members']==373 and archived['member_count']==369 and len(archived['archive_member_pins'])==373 and len(archived['members'])==369
    assert {row['name']:{k:row[k] for k in ('bytes','sha256','mode')} for row in wheel['wheel_members']}==archived['archive_member_pins']
    assert gate['installed_members']==len(gate['installed'])==376 and gate['command_members']==369 and gate['all_installed_native_members_identical'] and gate['no_hosted_runtime_files'] and gate['terminal_inputs_unchanged']
    for member,row in archived['members'].items():assert take(row)==gate['installed']['bin/'+member]
    assert gate['producer']==pin(bodies[release+'wheel/build.json'])
    assert gate['pip']['passed'] and gate['pip']['returncode']==0 and gate['pip']['terminal'] and gate['pip']['seconds']<gate['pip']['timeout_seconds']
    assert case['ordinary_installation']['passed'] and case['ordinary_installation']['returncode']==0 and case['ordinary_installation']['terminal']
    assert gate['original_cli_cases']==len(gate['cli'])==7
    assert [c['name'] for c in gate['cli']]==['help','version','capabilities','catalog','bad-command','check-assembly','import-assembly']
    for cli in gate['cli']:
        assert cli['equal']
        left,right=cli['ordinary'],cli['installed']
        for call in (left,right):assert call['passed'] and call['terminal'] and call['seconds']<call['timeout_seconds'] and call['returncode']==(2 if cli['name']=='bad-command' else 0) and call['execve']==1
        for key in ('returncode','stdout','stderr','execve','execveat'):assert left[key]==right[key]
        clis.extend((left,right))
    dispatch=wheel['dispatch_qualification'];assert dispatch['passed'] and dispatch['exact_native_v2_cold_admitted'] and dispatch['ordinary_reproduced_equal'] and dispatch['source_seed_reproduces_current_B3']
    assert dispatch['layout_modes']==[1,2] and dispatch['negative_admission_controls']==2
    assert len(dispatch['source_manifest'])==1911 and all(rows[n]['sha256']==v for n,v in dispatch['source_manifest'].items())
    case_summaries.append({'case':name,'native_stages':8,'executed_stages':7,'installed_members':376,'wheel_members':373,'command_members':369,'CLI_comparisons':7})
assert len(clis)==28 and sum(x['execve'] for x in clis)==28 and sum(x['execveat'] for x in clis)==16
cold=doc(prefix+'omitted/work-0/cold.json');first=doc(prefix+'omitted/work-0/cold.native-cold/distribution.json')
assert cold['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0 and cold['qualification_wall_limit_seconds']==180 and cold['cleanup_wall_limit_seconds']==3
assert cold['wall_elapsed_ns']<=183*10**9 and cold['nested_wall_elapsed_ns']<=180*10**9 and cold['cleanup_wall_elapsed_ns']<=3*10**9
assert len(cold['source_manifest'])==1911 and all(rows[n]['sha256']==v for n,v in cold['source_manifest'].items())
assert len(cold['qualification_families'])==19 and len(cold['checks'])==14 and all(cold['checks'].values())
assert len(cold['phases'])==len({x['id'] for x in cold['phases']})==60
assert all(x['returncode']==0 and x['cleanup_complete'] and x['sealed'] and x['node_count']==x['nodes_retained'] for x in cold['phases'])
assert len(cold['generation_sha256'])==len(cold['modified_generation_sha256'])==3
assert len(set(cold['generation_sha256']))==1
modified=cold['modified_generation_sha256']
assert modified[0]!=modified[1]==modified[2]!=cold['generation_sha256'][0]
for case in actual['cases']:
    assert case['actual_cold']==pin(bodies[prefix+'omitted/work-0/cold.json']) and case['actual_compiler']['sha256']==cold['generation_sha256'][0]
assert first['passed'] and first['scope']=='cold_only' and first['cold_fresh'] and not first['native_distribution_qualified'] and first['source_and_inputs_unchanged']
assert [x['name'] for x in first['stages']]==['bootstrap','cold']
assert all(x['executed'] and x['wall_limit_seconds']==360 and x['cleanup_wall_limit_seconds']==3 for x in first['stages'])
wheel_stream=doc('WHEEL-STREAM-REVIEW.json');assert wheel_stream['all_four_pins_identical'] and wheel_stream['no_product_executed']
assert len(wheel_stream['observations'])==len({x['path'] for x in wheel_stream['observations']})==4
for row,wanted in zip(wheel_stream['observations'],spec['streamed_only_wheels'],strict=True):
    assert take(row)==take(wanted)==wheelpin and row['path']==wanted['path'] and row['scope']=='COMPLETE_FILE_STREAM_HASH_NO_BODY_IN_ARCHIVE'
    assert stat.S_ISREG(row['physical'][2]) and row['physical'][3]==1 and row['physical'][4]==316129396
launch=carrier('authority/ORIGINAL-LAUNCH.raw.json');terminal=carrier('authority/ORIGINAL-TERMINAL.raw.json');request=doc('authority/ORIGINAL-REQUEST.json')
assert launch['job']['id']==terminal['job_id']=='1a258a9eb4a-e37d-1f737' and launch['job']['request_digest']=='4db938233a72b6098db4f889269e223c27ac8d2f8c7eb0069ffba452180bf2dd'
assert launch['job']['host']==request['host']=='ai395' and launch['reused'] is False and launch['launch']['ok']
for k in ('args','cwd','executable','idempotency_key'):assert launch['job'][k]==request[k]
assert request['timeout_seconds']==21630 and terminal['state']=='succeeded' and terminal['exit_code']==0
assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
assert not terminal['cancelled'] and not terminal['timed_out'] and not terminal['automatic_retry']
assert all(v is None for v in terminal['log_errors'].values()) and not any(terminal['log_truncated'].values())
failed=doc('reviews/INITIAL-PREPRODUCT-FAILURE.json');repair=doc('reviews/PRIVATE-PERMISSION-REPAIR.json')
assert not failed['passed'] and failed['steps']==[] and repair['passed'] and repair['old_failed_result_unchanged'] and not repair['product_executed'] and not repair['source_bytes_or_git_logical_identity_changed']
report={'schema':'hepta.audit.root-F5-default-complete-controls.v1','passed_data_review':True,'archive':pin(archive),'manifest':pin(bodies['MANIFEST.json']),
 'original_members':73,'original_bytes':17904309,'all75_archive_bodies_read':True,'full_source_maps':2,'source_files':9324,'source_bytes':600353343,
 'logical_tree_independently_reconstructed':tree,'actual_raw_commit':head,'sole_parent':parent,'selected_complete_source_bodies':31,
 'raw_indices_independently_parsed':True,'raw_indices_changed_only_stat_cache_and_checksum':True,'staged_entries_identical':True,
 'four_original_scripts_and_full_streams_read':True,'complete_original_inner_reports':12,'strict_outer_owners':6,'adopted_descendants_exit_zero':3,
 'elapsed_seconds':r['elapsed_seconds'],'original_budget_seconds':21600,'h_seconds':21630,'actual_native_builds':2,'fresh_cold_campaigns':1,
 'cold_source_count':1911,'cold_phases':60,'cold_families':19,'cold_checks':14,'cases':case_summaries,'CLI_comparisons':14,'CLI_invocations':28,
 'whole_wheel_pin':wheelpin,'remote_actual_wheel_paths':4,'full_remote_reads_per_path':2,'total_remote_wheel_bytes_streamed':2529035168,
 'wheel_bodies_downloaded_or_in_archive':False,'initial_failure_and_private_mode_repair_preserved':True,'new_product_execution':False,
 'limitations':['All 600353343 source body bytes were not downloaded; full inventories plus 31 critical bodies were read.',
 'Wheel, installed payload bodies, all cold raw phase archives and inner syscall/CLI raw streams are not this control archive; corresponding original result/receipt records and wheel complete remote rehashes were reviewed.',
 'Default qualification belongs to exact F5 and this original protocol; native18, Runtime767, whole-language selfhost and general safety are not thereby qualified.']}
out=B/'ROOT-COMPLETE-READBACK.json';raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();assert not out.exists();out.write_bytes(raw);print(json.dumps({'path':str(out),**pin(raw),'passed':True}))
