import ast, hashlib, json
from pathlib import Path
ROOT=Path('/tmp/hia-root-recovered-a79e-r23')
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()}
def exact(b,d):
    assert pin(b)=={k:d[k] for k in pin(b)}
raw=(ROOT/'ai395-normal-origin-candidate.json').read_bytes()
assert pin(raw)=={'bytes':95595,'sha256':'b938ec1cda5ab2359de554637de8a1d9ae0348aef1645ee461e517302b8c31d2','git_blob':'7a929d6a15d284585e79e75a46b8a06b7a08fb33'}
d=json.loads(raw);c=d['candidate'];before=c['before']['utf8'].encode();after=c['after']['utf8'].encode()
exact(before,c['before']);exact(after,c['after']);b=before
for s in c['spans']:
    exact(b,s['whole_before']);o=s['offset_utf8'];old=s['before_utf8'].encode();new=s['after_utf8'].encode()
    assert b[o:o+len(old)]==old
    b=b[:o]+new+b[o+len(old):];exact(b,s['whole_after'])
assert len(c['spans'])==10 and b==after
for s in reversed(c['spans']):
    o=s['offset_utf8'];old=s['before_utf8'].encode();new=s['after_utf8'].encode();assert b[o:o+len(new)]==new
    b=b[:o]+old+b[o+len(new):]
assert b==before
func=lambda source:{n.name:n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
of=func(before);nf=func(after);unchanged=d['source_relation']['unchanged_functions']
assert len(unchanged)==8 and set(of)==set(unchanged)|{'main'} and set(nf)==set(of)|{'fetch_arguments','select_origin'}
for name in unchanged:assert ast.dump(of[name],include_attributes=False)==ast.dump(nf[name],include_attributes=False)
assert c['original_budgets']=={'cleanup':3,'outer':240,'owner':180,'single_fetch_maximum':120}
assert c['private_source_nlink_rule']==1
assert c['source_selection']=={'kind':'official-https-origin','repository':'https://github.com/TrillionniumFoundation/Hepta.git','commit':'fa31c11e353d9ad5b56293c5fadaefab8316581f','history':'full-no-shallow','tls_verify':True}
assert c['prepare_helper_unchanged']=={'bytes':48741,'git_blob':'e9c8eccee9c0139e20423598aa17cba508a7220e','sha256':'323f679b88ccf3448b422a6d88d4dc9b586a82db52a93f68f41cb2b45e7fc9b5'}
fetch=[n for n in ast.walk(nf['main']) if isinstance(n,ast.Call) and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value=='carrier.fetch']
assert len(fetch)==1 and fetch[0].func.attr=='git'
assert [(n.arg,ast.literal_eval(n.value)) for n in fetch[0].keywords]==[('maximum',120)]
for literal in [b"session.admit_repository('Carrier',repo,final_identity,preserve_boundary=b'')",b"session.capture('TLS_CA_BUNDLE',TLS_CA,single=True,tool=True)",b'DEADLINE = START + 180 * 1000000000',b'direct_raw_object_writes=0, git_fetch_invocations=1']:
    assert literal in after
assert after.count(b'session.admit_repository(')==1 and b'DONOR =' not in after
m=d['metadata_controls'];exact(d['test_source']['utf8'].encode(),d['test_source'])
r=m['execution']['returned_result'];assert r['exit_code']==0 and r['output'].count(' ... ok\n')==12 and '\nRan 12 tests in 0.003s\n\nOK\n' in r['output']
assert m['tests']==12 and m['project_executions']==m['actual_origin_fetches']==0
fr=m['original_failure_report_utf8'].encode();fp=pin(fr)
assert fp=={'bytes':c['old_failure']['report_bytes'],'sha256':c['old_failure']['report_sha256'],'git_blob':c['old_failure']['report_git']}
f=json.loads(fr);assert f['status']=='FAIL' and f['product_executions']==0 and len(f['commands'])==2 and len(f['closure'])==1
assert 'ordinary complete single-link file required' in f['error']['message']
for row in f['commands']:
    assert row['returncode']==0 and row['ECHILD'] and row['original_group_absent'] and row['cleanup_errors']==[] and row['timed_out'] is False
    assert not any(x in row['argv'] for x in ['fetch','clone'])
def body(item):
    assert item['status']=='fulfilled';v=item['value'];assert not v['isError']
    return v.get('structuredContent') or json.loads(''.join(x['text'] for x in v['content'] if x['type']=='text'))
status=body(m['original_failure_status']);stream=body(m['original_failure_streams']);observed=body(m['original_file_info'])
assert status['job_id']==c['old_failure']['job_id'] and status['state']=='failed' and status['exit_code']==1 and status['timed_out'] is False
assert status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed']
assert stream['stdout']['offset']==0 and stream['stdout']['eof'] and stream['stderr']['eof']
tr=bytes.fromhex(stream['stdout']['bytes_hex']);assert len(tr)==stream['stdout']['size']==status['log_bytes']['stdout']['stored']==689
t=json.loads(tr);assert t['status']=='FAIL' and t['product_executions']==0
assert {k:t['report'][k] for k in ('bytes','sha256')}=={k:fp[k] for k in ('bytes','sha256')}
assert observed['metadata']['link_count']==2 and observed['metadata']['uid']==1000 and observed['sha256']=='6101758e9e7ed446e1d8219f19052425d0352205731a80bada61bd56896e1f48'
review={'schema':'hepta.audit.ai395-official-origin-root-review.v1','status':'PASS_SOURCE_REVIEW_ONLY','candidate':pin(raw),'before':pin(before),'after':pin(after),'complete_forward_inverse_spans':10,'unchanged_full_function_asts':unchanged,'actual_controls':{'count':12,'exit_code':0,'seconds':0.003,'scope':'candidate selector AST only; combined original output, not a network or product run'},'historical_failure':{'job_id':status['job_id'],'status':'FAIL','report':fp,'full_h_stdout_bytes':689,'product_executions':0,'private_git_pack_link_count':2},'source_selection':c['source_selection'],'original_budgets':c['original_budgets'],'original_prepare_unchanged':c['prepare_helper_unchanged'],'source_review':['New independent create-only root; failed private donor is not consumed or mutated.','One ordinary official HTTPS fetch with TLS verification and physically captured CA bundle.','No depth, filter, credential prompt, automatic retry or fallback; complete reachable history required.','Exact published 22 raw Git objects and 7249-file final source identity remain required.','Original repository admission, fsck, index, source bytes and native identity tails remain required.','Private files retain the original single-link rule; no security policy or product workflow changes.'],'root_executions':0,'root_test_reruns':0,'product_qualification':False,'next_action':'Run this exact normal source preparation once, preserving all original evidence and deadlines; actual preparation must pass before the original installation chain.'}
out=ROOT/'ai395-official-origin-root-review.json';out.write_text(json.dumps(review,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':review['status'],'review':pin(out.read_bytes()),'spans':10,'unchanged_functions':8,'actual_controls':12},sort_keys=True))
