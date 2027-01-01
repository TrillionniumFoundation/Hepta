"""Read the retained original bytes and fixed current source bindings; do not run products."""
import ast
import hashlib
import json
from pathlib import Path
import time

START = time.monotonic()
BASE = Path('/tmp/hia-core69-runtime775-native-consumer-preparation-a79e-r1')
OUT = Path('/tmp/hia-root-r41-public-control')
PAIR = {'core':'69ba20ce81f3145cccdcd785db3cbc18cae9a64c', 'runtime':'775fe613f04bc41fe3371b70491508762ef4993c'}

def need(value, message):
    if not value:
        raise AssertionError(message)

def pin(raw):
    return {'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest(), 'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def ref_matches(raw, expected):
    actual = pin(raw)
    return all(actual[k] == v for k,v in expected.items() if k in actual)

raw = (BASE/'MAC_NATIVE_INACTIVE_HANDOFF.json').read_bytes()
need(pin(raw) == {'bytes':1048560,'sha256':'bbe3d8daa7d35c835ef42059fd72366800ccf54f6658744ded2e90bebdd208d6','git_blob':'006c1920376d6053e1f646e43a994d0975514fba'}, 'complete current packet')
packet = json.loads(raw)
need(packet['source_pair'] == PAIR and packet['ready'] is False and packet['product_dispatches'] == 0, 'unactivated fixed pair')
need(packet['original_product_budget'] == {'H_seconds':210,'cleanup_seconds':3,'native_seconds':90,'outer_seconds':180}, 'original budgets')
need(packet['original_calls'] == 868 and packet['original_objects'] == 11, 'original finite workload')
records = packet['complete_originals']
need(len(records) == 53, 'all retained small originals')
total = 0
for name, row in records.items():
    b = row['utf8'].encode()
    need(pin(b) == {k:row[k] for k in ('bytes','sha256','git_blob')}, 'packet full original '+name)
    need((BASE/name).read_bytes() == b, 'local full original '+name)
    total += len(b)
need(total == packet['complete_original_bytes'], 'retained original byte total')

derivations = []
for before_name, after_name, derivation_name in [
    ('mac-before/CONSUMER.py','mac-native/CONSUMER.py','mac-native/CONSUMER_DERIVATION.json'),
    ('mac-before/PREPARE.py','mac-native/PREPARE.py','mac-native/PREPARE_DERIVATION.json'),
    ('mac-tools/BEFORE.py','mac-tools/RUN.py','mac-tools/DERIVATION.json'),
]:
    before = (BASE/before_name).read_bytes()
    after = (BASE/after_name).read_bytes()
    d = json.loads((BASE/derivation_name).read_bytes())
    endpoints = d.get('files', d)
    need(pin(before) == endpoints['before'] and pin(after) == endpoints['after'], 'derivation endpoint bytes')
    b = before
    for s in d['spans']:
        old,new = s['before'].encode(),s['after'].encode()
        i = s['offset']
        need(pin(b) == s['input'] and b[i:i+len(old)] == old, 'whole forward stage input')
        b = b[:i]+new+b[i+len(old):]
        need(pin(b) == s['output'], 'whole forward stage output')
    need(b == after, 'complete forward derivation')
    for s in reversed(d['spans']):
        old,new = s['before'].encode(),s['after'].encode()
        i = s['offset']
        need(pin(b) == s['output'] and b[i:i+len(new)] == new, 'whole inverse stage input')
        b = b[:i]+old+b[i+len(new):]
        need(pin(b) == s['input'], 'whole inverse stage output')
    need(b == before, 'complete inverse derivation')
    before_functions = {n.name:ast.dump(n, include_attributes=False) for n in ast.parse(before).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    after_functions = {n.name:ast.dump(n, include_attributes=False) for n in ast.parse(after).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    need(before_functions == after_functions, 'all original function ASTs unchanged')
    derivations.append({'before':pin(before),'after':pin(after),'spans':len(d['spans']),'unchanged_functions':sorted(before_functions)})

old_raw = (OUT/'MAC868_ORIGINAL_BASELINE_REQUEST.json').read_bytes()
need(pin(old_raw)['git_blob'] == '7b07fbba91da4bfc1a697476bdbe7d707a9a6340', 'independent original request Git blob')
old = json.loads(old_raw)
need(old['args'][-1].encode() == (BASE/'mac-before/CONSUMER.py').read_bytes(), 'original actual consumer is the derivation base')
qraw = (BASE/'mac-native/PRODUCT_REQUEST_BOUND_READY_FALSE.json').read_bytes()
q = json.loads(qraw)
p = json.loads(q['stdin'])
need(q['args'][:-1] == ['-I','-B','-c'] and q['args'][-1].encode() == (BASE/'mac-native/CONSUMER.py').read_bytes() and p['source'] == q['args'][-1], 'same actual caller and preserved stdin source')
need(set(p) == {'source','preparation_report','ready'} and p['ready'] is False, 'explicit inactive single consumer')
for name in ('host','cwd','env','executable','timeout_seconds'):
    need(q[name] == old[name], 'original H execution profile '+name)
need(q['timeout_seconds'] == 210, 'original H210')
need(q['idempotency_key'] == 'hia-core69-runtime775-macos-retained868-original-a79e-r1', 'unique current key')

prepared = json.loads((BASE/'mac-native/REPORT.json').read_bytes())
tools = json.loads((BASE/'mac-tools/REPORT.json').read_bytes())
need(ref_matches((BASE/'mac-native/REPORT.json').read_bytes(), p['preparation_report']), 'actual preparation report binding')
need(prepared['status'] == 'PASS_METADATA_ONLY' and prepared['source_pair'] == PAIR, 'actual same-pair admission')
need(prepared['ready'] is False and prepared['native_consumer_executed'] is False and prepared['Runtime_product_execution'] is False and prepared['target_objects_reemitted'] is False, 'admission scope')
need(prepared['cases'] == 868 and prepared['objects'] == 11 and prepared['native_consumer_seconds'] == 90 and prepared['metadata_seconds'] == 180, 'original finite workload budgets')
need(tools['status'] == 'PASS_TOOL_METADATA_ONLY' and tools['intended_source_pair'] == PAIR, 'actual fresh tool observation')
for report in (prepared, tools):
    need(report['closure'] == [] and report['error'] is None and report['held_before'] == report['held_after'] and report['elapsed'] < 180, 'unchanged held input reports')
    need(len(report['commands']) == 8, 'all eight platform commands')
    for c in report['commands']:
        need(c['status'] == 'COMPLETE' and c['returncode'] == 0 and c['timed_out'] is False and c['ECHILD'] is True and c['group_absent'] is True and c['cleanup_errors'] == [] and c['cleanup_seconds'] == 3 and c['elapsed'] <= c['timeout_seconds'], 'original command completion')
need(prepared['readonly_platform_input_profile'] == tools['readonly_platform_input_profile'], 'identical root-owned platform bytes/physical identity')
need(prepared['original_775_admit_transfer'] is True and prepared['transfer_after_same'] is True, 'same original transfer reader')
need(prepared['Runtime_metadata_view'] == {'complete_Runtime_checkout':False,'files':2,'original_reader_unmodified':True,'source_pair_blob':'2f94a747053d810b64f374e477d4a7b531ecdab1'}, 'limited Runtime metadata view, no full-source claim')

indexes = Path('/tmp/hia-core69-582306-generation-success-a79e-r1/originals/source-pair-generation')
core_rows = json.loads((indexes/'CORE_BEFORE.json').read_bytes())
runtime_rows = json.loads((indexes/'RUNTIME_AFTER.json').read_bytes())
need(len(core_rows) == 7453 and len(runtime_rows) == 12530, 'independently retained fixed pair indexes')
need(sum(v['bytes'] for v in core_rows.values()) == 301482624 and sum(v['bytes'] for v in runtime_rows.values()) == 496460291, 'complete original source byte counts')
for path,key in [('tests/hia_arm64_github_qualification.py','reader'),('config/hia-source-pair.json','runtime_pair_manifest')]:
    need(all(runtime_rows[path][k] == prepared[key][k] for k in ('bytes','sha256')), 'current fixed Runtime actual file '+path)
need(core_rows['tools/qualify_hia_macos_arm64_scalar.py']['sha256'] == 'db5c01cd822c98888bdc080baed6fd287026a1b2e2a3aa3e372896f2a422a3de', 'unchanged actual native qualifier')
need(prepared['archive']['bytes'] == 24082568 and prepared['archive']['sha256'] == '3939a9535e3804c84b403a4bf63f70dcb57a8f6f442dd760c19aececbcd2b2cb', 'current original ARM subjects archive')
for key,commit,tree,count,size in [('hepta',PAIR['core'],'33398686d46206fbc5cc370a81c83d6d8c8acfc0',7453,301482624),('runtime',PAIR['runtime'],'e679f68dceeaafaeb521198e8e3fa5a966297d2f',12530,496460291)]:
    v = prepared['producer_source_pair']['sources'][key]
    need((v['commit'],v['tree'],v['files'],v['bytes']) == (commit,tree,count,size), 'producer fixed source identity '+key)
for n in range(7):
    z = json.loads((BASE/f'mac-native/transport/H_STATUS_{n:02d}.json').read_bytes())
    def body(v):
        if isinstance(v,dict) and v.get('structuredContent') is not None:
            s=v['structuredContent']; return s.get('result',s) if isinstance(s,dict) else s
        if isinstance(v,dict) and isinstance(v.get('content'),list):
            for c in v['content']:
                if c.get('type')=='text':
                    try:return body(json.loads(c['text']))
                    except (ValueError,TypeError):pass
        return v
    z=body(z)
    need(z['state']=='succeeded' and z['exit_code']==0 and z['output_complete'] is True and z['output_durable'] is True, 'complete original transport '+str(n))

token = '"ready":false'
need(q['stdin'].count(token)==1, 'one exact active-bit edit')
active = dict(q)
active['stdin'] = q['stdin'].replace(token,'"ready":true',1)
need(active['stdin'].replace('"ready":true',token,1) == q['stdin'], 'exact inverse active-bit edit')
need(json.loads(active['stdin']) == dict(p,ready=True), 'no other stdin change')
active_raw = (json.dumps(active,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
report = {'schema':'hepta.audit.root-review-Core69-runtime775-Mac868-activation.v1','status':'PASS_ACTIVATION_REVIEW','source_pair':PAIR,'complete_packet':pin(raw),'complete_original_count':len(records),'complete_original_bytes':total,'derivations':derivations,'original_actual_baseline_request':pin(old_raw),'current_inactive_request':pin(qraw),'active_request':pin(active_raw),'actual_preparation_job':packet['actual_preparation_job'],'actual_tool_job':packet['actual_tool_job'],'original_workload':{'objects':11,'calls':868},'original_budgets':packet['original_product_budget'],'project_or_native_execution_by_this_reader':False,'product_qualification_inherited_from_older_pair':False,'Runtime_metadata_view':prepared['Runtime_metadata_view'],'root_full_remote_physical_archive_review_completed':False,'runtime_binary_execution_claimed':False,'remote_source_and_python_bookends_enforced_by_original_consumer':True,'elapsed':time.monotonic()-START}
(OUT/'MAC868_ROOT_ACTIVATION_REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
(OUT/'MAC868_ACTIVE_REQUEST.json').write_bytes(active_raw)
print(json.dumps({'status':report['status'],'originals':len(records),'bytes':total,'derivation_spans':[d['spans'] for d in derivations],'active_request':pin(active_raw),'elapsed':report['elapsed']},sort_keys=True))
