import ast
import base64
import hashlib
import json
import re
import zlib
from pathlib import Path
ROOT=Path('/tmp/hia-root-recovered-a79e-r23')
raw=(ROOT/'helper-lstat-actual-141-originals.json').read_bytes(); p=json.loads(raw)
def pin(b): return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)=={'bytes':1504939,'sha256':'d1283153a9134162a12364716ac9a9123dfc8f8c2b9da54fb8e1050fbf412447','git_blob':'2b179e8e1d468ecdda4abfc1207691da34cb003c'}
assert p['source_commit']=='a568484798b8236f026b3cb557c928326d7aef75'
assert p['source_candidate_blob']=='c52c841240594e6db459bd79eb57ddf69d6f6568'
assert p['actual_after_blob']=='9fc4aa902acde480c23f2e35ebd58835b1e59f24'
sources=ast.parse(p['r2']['request']['stdin'])
payload=next(n.value.value for n in sources.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAYLOAD' for t in n.targets))
values=json.loads(zlib.decompress(base64.b64decode(payload,validate=True)))
for key,file in [('helper','helper-production.py'),('before_test','helper-before.py'),('after_test','helper-after.py')]:
    b=values[key].encode(); assert b==(ROOT/file).read_bytes() and pin(b)==values['pins'][key]
all_records={}; records=[]
for section,rows in [('r1-report',json.loads(p['r1']['report_and_final_original'])['files']),('r1-stream',json.loads(p['r1']['streams_original'])['files']),('r2',p['r2']['complete_test_originals'])]:
    all_records[section]={}
    for row in rows:
        b=row['text'].encode(); assert row['eof'] is True and len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256']
        name=Path(row['path']).name; assert name not in all_records[section]
        all_records[section][name]=b; records.append({'section':section,'name':name,**pin(b)})
        dest=ROOT/'helper-actual-originals'/section/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
old_status=json.loads(p['r1']['status_original']); status=json.loads(p['r2']['status_original'])
assert old_status['job_id']=='1a2d13d976c-5600-942' and old_status['exit_code']==1 and old_status['state']=='failed'
assert status['job_id']=='1a2d13f9e6c-5600-956' and status['exit_code']==0 and status['state']=='succeeded'
for row in (old_status,status):
    assert row['output_complete'] and row['output_durable'] and row['terminal_publication_confirmed']
    assert not row['timed_out'] and not row['cancelled'] and not row['automatic_retry']
    assert not any(row['log_truncated'].values())
report=json.loads(all_records['r2']['REPORT.json']); final=json.loads(all_records['r2']['FINAL.json'])
assert report['status']=='REGRESSION_PASS' and report['closure']==[] and report['elapsed_seconds']<570
assert report['whole_seconds']==570 and report['component_seconds']==180 and report['cleanup_seconds']==3
assert report['python']['version'].startswith('3.14.10 ')
assert report['python']['lstat_source'].endswith('return os.lstat(self)\n')
assert report['before']['source_execution_repeated'] is False
for group in ('source','prefix','mapped','tools','baseline_inputs'):
    assert all(report[group+'_before'][k]==report[group+'_after'][k] for k in ('bytes','sha256','git_blob'))
assert len(report['commands'])==2
for c in report['commands']:
    assert c['returncode']==0 and c['process_reaped'] and c['waitpid']=='ECHILD' and c['group']=='absent' and not c['timed_out']
    assert c['limit_seconds']==180 and c['cleanup_seconds']==3
    for stream in ('stdout','stderr'):
        name=Path(c[stream]['path']).name
        assert pin(all_records['r2'][name])=={k:c[stream][k] for k in ('bytes','sha256','git_blob')}
full=report['commands'][1]
assert full['label']=='candidate-full' and full['argv'][1:]==['-I','-B','tests/test_hia_native_helper_mcp_integration.py','-v']
before=json.loads(all_records['r2']['BEFORE_TESTS.json']); after=json.loads(all_records['r2']['CANDIDATE_TESTS.json'])
discovered=json.loads(all_records['r2']['candidate-discovery.stdout'])
assert all_records['r1-stream']['before-discovery.stdout']==all_records['r2']['candidate-discovery.stdout']
assert before['discovered']==after['discovered']==discovered and len(discovered)==len(set(discovered))==141
assert len(before['completed'])==len(after['completed'])==141
assert [x['id'] for x in before['completed']]==[x['id'] for x in after['completed']]==discovered
assert before['failures']==[{'id':'SourceImportBindingTests.test_one_fresh_type_capture_preserves_root_and_selected_package_sources','status':'FAIL'}]
assert not after['failures'] and all(x['status']=='ok' for x in after['completed'])
for b,passed in [(all_records['r1-stream']['before-full.stderr'],False),(all_records['r2']['candidate-full.stderr'],True)]:
    text=b.decode();assert re.search(r'(?m)^Ran 141 tests in ',text)
    ids=re.findall(r'(?m)^test_\w+ \(__main__\.([^)]+)\) \.\.\. ',text)
    assert ids==discovered,(len(ids),len(discovered))
    if passed: assert text.endswith('\nOK\n') and 'skipped=' not in text
    else: assert text.endswith('\nFAILED (failures=1)\n')
review={'schema':'hepta.runtime.python314-lstat-actual-root-review.v1','status':'PASS_COMPLETE_141_RUN_REVIEW',
 'source_packet':pin(raw),'verified_complete_original_files':records,'python':report['python']['version'],
 'baseline_job':old_status['job_id'],'baseline_natural_tests':141,'baseline_passed':140,'baseline_failed':1,'baseline_reexecuted':False,
 'candidate_job':status['job_id'],'candidate_natural_tests':141,'candidate_passed':141,'candidate_failed':0,
 'test_identity_sets_equal':True,'production_helper_unchanged':values['pins']['helper'],
 'actual_test_seconds':full['elapsed_seconds'],'whole_elapsed_seconds':report['elapsed_seconds'],
 'owner_seconds':180,'cleanup_seconds':3,'whole_seconds':570,'closure':[],
 'same_source_prefix_mapping_tool_and_baseline_snapshot_pins':True,
 'full_46_member_archive_transport_complete':p['physical_archive']['full_archive_transport_complete'],
 'native_or_release_qualified':False}
(ROOT/'helper-lstat-actual-root-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps({k:v for k,v in review.items() if k!='verified_complete_original_files'},indent=2))
