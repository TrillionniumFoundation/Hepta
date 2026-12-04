#!/usr/bin/env python3
"""Independent full-byte/AST and retained-original review; imports no product code."""
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

ROOT = Path(__file__).resolve().parent
PRIVATE = Path('/home/hia-android-activity-retention-20261204-b1359-v1/private-originals')
started = time.monotonic_ns()
inputs = json.loads((ROOT / 'INPUT.json').read_bytes())
texts = {}; pins = {}
for row in inputs['files']:
    raw = (ROOT / row['file']).read_bytes()
    assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['git_blob']
    texts[row['label']] = raw.decode('utf-8'); pins[row['label']] = row

def apply(source, patch, reverse=False):
    lines = source.splitlines(keepends=True); records = patch.splitlines(keepends=True)
    assert records[0].startswith('--- ') and records[1].startswith('+++ ')
    result = []; cursor = 0; i = 2; hunks = 0
    while i < len(records):
        m = re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n', records[i])
        assert m, records[i]
        a, ac, b, bc = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
        pos = (b if reverse else a) - 1
        if (bc if reverse else ac) == 0: pos += 1
        assert cursor <= pos <= len(lines)
        result.extend(lines[cursor:pos]); cursor = pos; i += 1; used = emitted = 0
        while i < len(records) and not records[i].startswith('@@ '):
            tag, body = records[i][0], records[i][1:]
            if reverse: tag = {'+':'-', '-':'+', ' ':' '}[tag]
            assert tag in (' ', '+', '-')
            if tag in (' ', '-'):
                assert cursor < len(lines) and lines[cursor] == body
                cursor += 1; used += 1
            if tag in (' ', '+'): result.append(body); emitted += 1
            i += 1
        assert used == (bc if reverse else ac) and emitted == (ac if reverse else bc)
        hunks += 1
    result.extend(lines[cursor:])
    return ''.join(result), hunks

relations = []; patch_all = ''
for name in ('runner', 'tests', 'manifest'):
    before, after = texts['old_' + name], texts['new_' + name]
    patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='old_' + name, tofile='new_' + name))
    f, n = apply(before, patch); r, m = apply(after, patch, True)
    assert f == after and r == before and n == m
    relations.append({'file':name, 'hunks':n, 'whole_forward':True, 'whole_inverse':True,
        'patch_bytes':len(patch.encode()), 'patch_sha256':hashlib.sha256(patch.encode()).hexdigest()})
    patch_all += patch
(ROOT / 'SOURCE.patch').write_bytes(patch_all.encode())
trees = {name:ast.parse(texts[name]) for name in ('old_runner','new_runner','old_tests','new_tests')}
def top(label, name):
    return next(n for n in trees[label].body if isinstance(n, (ast.FunctionDef,ast.ClassDef)) and n.name == name)
def body(label, node): return ''.join(texts[label].splitlines(True)[node.lineno-1:node.end_lineno])
def same(name):
    old, new = top('old_runner',name), top('new_runner',name)
    assert body('old_runner',old) == body('new_runner',new)
    assert ast.dump(old,include_attributes=False) == ast.dump(new,include_attributes=False)
    return name
unchanged = [same(n) for n in ('UnknownOutcome','need','canonical','pin','save_new','read_file',
    'installed_package_paths','retained_installation','retained_finite','source_inputs','load_helpers',
    'server_identity','client_limits','wait_cleanup')]
gates = {label:{n.name:n for n in top(label,'Gate').body if isinstance(n,ast.FunctionDef)}
    for label in ('old_runner','new_runner')}
assert set(gates['old_runner']) == set(gates['new_runner'])
unchanged_methods = []
for name, old in gates['old_runner'].items():
    new = gates['new_runner'][name]
    before, after = body('old_runner',old), body('new_runner',new)
    if name == 'activity':
        assert before.count("['shell', 'am', 'start'") == after.count("['exec-out', 'am', 'start'") == 1
        assert before.replace("['shell', 'am', 'start'", "['exec-out', 'am', 'start'") == after
    else:
        assert before == after and ast.dump(old,include_attributes=False) == ast.dump(new,include_attributes=False)
        unchanged_methods.append(name)
start = "        need(reader.integer(latest['version']) == 9"
end = "        final_apk, err, _ = gate.adb('terminal-installed-apk'"
sections = []
for label in ('old_runner','new_runner'):
    text = texts[label]; assert text.count(start) == text.count(end) == 1
    sections.append(text[text.index(start):text.index(end)])
assert sections[0].count("['shell', 'am', 'force-stop'") == 1
assert sections[0].replace("['shell', 'am', 'force-stop'", "['exec-out', 'am', 'force-stop'") == sections[1]
run = top('new_runner','run')
attempt = next(n for n in run.body if isinstance(n,ast.Try))
branch = next(n for n in attempt.body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
    and isinstance(n.test.left,ast.Attribute) and n.test.left.attr == 'retained_activity')
def calls(nodes, attr):
    return [n for n in ast.walk(ast.Module(body=nodes,type_ignores=[])) if isinstance(n,ast.Call)
        and isinstance(n.func,ast.Attribute) and n.func.attr == attr]
assert len(calls(branch.body,'activity')) == 0 and len(calls(branch.orelse,'activity')) == 1
assert len(calls(branch.body,'adb')) == 0
for node in ast.walk(top('new_runner','retained_activity')):
    if isinstance(node,ast.Call):
        name = node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else None
        assert name not in ('Popen','adb','activity','exchange','exec','system','spawn')
current = top('new_runner','current_retained_activity')
assert not calls(current.body,'activity') and not calls(current.body,'exchange')
for node in calls(current.body,'adb'):
    assert not any(k.arg == 'mutation' and not isinstance(k.value,ast.Constant) or
        k.arg == 'mutation' and k.value.value is not False for k in node.keywords)
constants = {}
for node in trees['new_runner'].body:
    if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
        try: constants[node.targets[0].id] = ast.literal_eval(node.value)
        except (ValueError,TypeError): pass
assert constants['WORK_NS'] == 600000000000 and constants['CLEANUP_NS'] == 3000000000
assert 'resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))' in body('new_runner',top('new_runner','client_limits'))
def tests(label):
    return {(cls.name,n.name):n for cls in trees[label].body if isinstance(cls,ast.ClassDef)
        for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')}
old_tests,new_tests = tests('old_tests'),tests('new_tests')
assert len(old_tests)==47 and len(new_tests)==59 and set(old_tests)<=set(new_tests)
for key,node in old_tests.items():
    assert body('old_tests',node)==body('new_tests',new_tests[key])
    assert ast.dump(node,include_attributes=False)==ast.dump(new_tests[key],include_attributes=False)
old_manifest,new_manifest=json.loads(texts['old_manifest']),json.loads(texts['new_manifest'])
assert old_manifest.keys()==new_manifest.keys()
assert old_manifest['files'].keys()==new_manifest['files'].keys()
for path,row in old_manifest['files'].items():
    if path == 'tools/qualify_hia_android_aarch64_device.py':
        assert {k:new_manifest['files'][path][k] for k in ('bytes','sha256','git_blob')} == {k:pins['new_runner'][k] for k in ('bytes','sha256','git_blob')}
        assert new_manifest['files'][path]['mode']==420
    else: assert row==new_manifest['files'][path]
controls=json.loads(texts['actual_59_controls'])
assert controls['source_before']==controls['source_after'] and controls['source_unchanged'] is True
assert controls['passed'] is True and controls['returncode']==0 and controls['timed_out'] is False
assert controls['echild'] is True and controls['group_empty'] is True
assert controls['intent']['qualification_ns']==60000000000 and controls['intent']['cleanup_ns']==3000000000
assert controls['new_device_or_native_dispatch']==0 and controls['intent']['native_dispatch'] is False and controls['intent']['device_dispatch'] is False
assert texts['actual_59_stdout']=='TEST_COUNTS 59 0 0 0\n'
assert '\nRan 59 tests in 1.617s\n\nOK\n' in texts['actual_59_stderr']
for stream in ('stdout','stderr'):
    raw=texts['actual_59_'+stream].encode()
    assert controls[stream]=={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
for label,path in [('new_runner','tools/qualify_hia_android_aarch64_device.py'),
    ('new_tests','tests/test_hia_android_aarch64_device.py'),('new_manifest','examples/hia_android_aarch64/DEVICE_SOURCE_PINS.json')]:
    assert all(controls['source_before'][path][k]==pins[label][k] for k in ('bytes','sha256','git_blob'))

# These are exact private original bytes, read locally without product imports or any device access.
# Only aggregate facts and one-way digests leave this script; no private path, serial or argv is emitted.
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
captures={}; original_pins=[]
def signature(st): return tuple(getattr(st,k) for k in FIELDS)
def capture(name,expected):
    path=PRIVATE/name; fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd); assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
        chunks=[]
        while True:
            block=os.read(fd,65536)
            if not block: break
            chunks.append(block)
        raw=b''.join(chunks)
        assert signature(before)==signature(os.fstat(fd))==signature(path.lstat())
    finally: os.close(fd)
    actual={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    assert actual==expected
    captures[name]=(raw,signature(before)); original_pins.append({'label':name,**actual})
    return raw
def doc(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            assert k not in d; d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)
unknown=doc(capture('activity-unknown-RESULT.json',constants['RETAINED_ACTIVITY_RESULT']))
effect=doc(capture('activity-effect-RESULT.json',constants['ACTIVITY_EFFECT_RESULT']))
owner_rows={}
for label,constant in [('activity-unknown-owner','RETAINED_ACTIVITY_OWNER_FILES'),('activity-effect-owner','ACTIVITY_EFFECT_OWNER_FILES')]:
    expected=constants[constant]; directory=PRIVATE/label
    assert sorted(os.listdir(directory))==sorted(expected)
    initial=signature(directory.lstat()); rows={}
    for name,(size,digest) in expected.items(): rows[name]=capture(label+'/'+name,{'bytes':size,'sha256':digest})
    assert initial==signature(directory.lstat()) and sorted(os.listdir(directory))==sorted(expected)
    owner_rows[label]=rows
assert unknown['status']=='UNKNOWN' and len(unknown['commands'])==11 and unknown['lan_exchanges']==[]
assert unknown['error']=='UnknownOutcome: original mutating ADB result unconfirmed: activity-status'
assert all(v is False for v in unknown['claims'].values())
assert unknown['original_work_ns']==600000000000 and unknown['cleanup_ns']==3000000000
assert unknown['original_deadline_ns']==unknown['entry_ns']+600000000000
assert unknown['entry_ns']<=unknown['ended_ns']<=unknown['original_deadline_ns']
assert unknown['commands'][-1]['returncode']==-6 and unknown['commands'][-1]['mutation'] is True
assert 'shell' in unknown['commands'][-1]['argv']
assert effect['status']=='PASS_READ_ONLY_EFFECT_CAPTURE' and len(effect['commands'])==6
assert effect['mutation_calls']==effect['finite_calls']==effect['lan_calls']==0
assert effect['source_before']==unknown['source'] and effect['claims']==unknown['claims']
assert effect['adb_server']==unknown['adb_server'] and effect['adb_binary']==unknown['adb_binary']
assert effect['original_work_ns']==12000000000 and effect['cleanup_ns']==3000000000
assert effect['original_deadline_ns']==effect['entry_ns']+12000000000
assert effect['prior_original_deadline_ns']==unknown['original_deadline_ns']
assert effect['entry_ns']>=unknown['ended_ns'] and effect['ended_ns']<=effect['original_deadline_ns']
assert {k:effect['original_unknown_report'][k] for k in ('bytes','sha256')}==constants['RETAINED_ACTIVITY_RESULT']
for label,code,document in [('activity-unknown-owner',1,unknown),('activity-effect-owner',0,effect)]:
    rows=owner_rows[label]; req,end,start,witness=[doc(rows[n]) for n in ('request.json','exit.json','started.json','exit.witness.json')]
    assert start==doc(rows['owner-intent.json'])
    assert req['job_id']==start['job_id']==end['job_id']==witness['job_id']
    assert req['launch_nonce']==start['launch_nonce']==end['launch_nonce']==witness['launch_nonce']
    assert type(end['exit_code']) is int and end['exit_code']==code
    assert end['output_complete'] is True and end['output_durable'] is True
    assert end['cancelled'] is False and end['timed_out'] is False
    assert witness['exit_sha256']==hashlib.sha256(rows['exit.json']).hexdigest()
    for stream in ('stdout','stderr'):
        assert end['log_synced'][stream] is True and end['log_truncated'][stream] is False and end['log_errors'][stream] is None
        assert end['log_bytes'][stream]=={'seen':len(rows[stream+'.log']),'stored':len(rows[stream+'.log'])}
    outer=doc(rows['stdout.log'])
    if code:
        assert outer['status']=='UNKNOWN' and outer['claims']==document['claims'] and outer['command_count']==11 and outer['lan_connection_count']==0
        assert effect['original_unknown_job']==req['job_id']
    else:
        assert outer=={'status':effect['status'],'commands':6,'mutations':0,
            'report_bytes':constants['ACTIVITY_EFFECT_RESULT']['bytes'],'report_sha256':constants['ACTIVITY_EFFECT_RESULT']['sha256']}
for collection in (unknown['commands'],effect['commands']):
    for row in collection:
        assert row['terminal_echild'] is True and row['process_group_empty'] is True
        assert row['timed_out'] is False and row['cleanup_seconds']==3 and row['client_fork_limit']==0
for name,(raw,physical) in captures.items():
    assert (PRIVATE/name).read_bytes()==raw and signature((PRIVATE/name).lstat())==physical

report={'schema':'hepta.android-activity-independent-source-relations.v1',
    'reviewer':'/root/maintenance_economics','input_pins':pins,'whole_pairs':relations,
    'unchanged_definitions_whole_text_and_ast':unchanged,'unchanged_gate_methods_whole_text_and_ast':unchanged_methods,
    'lan_business_body_equal_except_one_exact_shell_to_exec_out_token':True,
    'activity_transport_equal_except_one_exact_shell_to_exec_out_token':True,
    'retained_startup_activity_calls':0,'default_startup_activity_calls':1,
    'retained_custody_helper_has_no_dispatch_calls':True,'current_retained_check_has_no_mutations':True,
    'original_nproc_zero_and_all_client_limits_unchanged':True,'work_ns':constants['WORK_NS'],'cleanup_ns':constants['CLEANUP_NS'],
    'all_47_original_test_bodies_whole_text_and_ast_unchanged':True,'new_test_methods':12,
    'author_59_control_evidence_full_bytes_verified':True,'author_control_elapsed_ns':controls['elapsed_ns'],
    'control_suite_rerun_by_reviewer':False,'local_original_files_read_full_and_rechecked':original_pins,
    'local_original_unknown_status_preserved':True,'original_command_count':11,'readonly_effect_command_count':6,
    'fixed_original_outer_owners_closed_and_full_eof':True,
    'private_original_command_files_independently_reacquired_here':False,
    'review_scope':'Full source, manifest, tests, evidence, byte inverse and AST; locally read exact two complete private original reports and eighteen outer-owner files. No product imports, actual continuation or suite rerun.',
    'new_device_calls':0,'new_native_calls':0,'new_model_calls':0,'whole_device_gate_qualified':False,
    'started_ns':started,'ended_ns':time.monotonic_ns()}
(ROOT/'PURE-SOURCE-RELATIONS.json').write_bytes((json.dumps(report,sort_keys=True,separators=(',',':'))+'\n').encode())
print(json.dumps({'whole_pairs':len(relations),'all_original_47_test_bodies_unchanged':True,
    'local_original_files':len(captures),'new_device_calls':0,'new_native_calls':0,
    'report_sha256':hashlib.sha256((ROOT/'PURE-SOURCE-RELATIONS.json').read_bytes()).hexdigest()}))
