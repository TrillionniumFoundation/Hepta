#!/usr/bin/env python3
"""Read-only independent source/receipt relations; no author, VM, native or MCP run."""
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

HERE=Path(__file__).resolve().parent
ROOT=Path('/home/hia-explicit-env-caller-20261204-b1359-v1')
BASE=Path('/home/hia-explicit-env-source-20261204-b1359-v1/source')
started=time.monotonic_ns()
paths={'old_author':ROOT/'hepta-original/tools/generate_hia_mcp_service_config.py',
    'new_author':ROOT/'hepta/tools/generate_hia_mcp_service_config.py',
    'generated':ROOT/'hepta/examples/hia_bootstrap/mcp_service_config.hepta',
    'tests':ROOT/'hepta/tests/test_hia_mcp_service_environment.py',
    'old_fixture':ROOT/'hepta/tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py',
    'harness':ROOT/'run_service_config_controls.py',
    'new_workflow':ROOT/'hepta/.github/workflows/hia-explicit-environment-source-authoring.yml',
    'old_workflow':HERE/'old_workflow.yml'}
texts={};pins={};physical={}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
    'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def stamp(st):return tuple(getattr(st,k) for k in FIELDS)
def capture(label,path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
        blocks=[]
        while True:
            b=os.read(fd,65536)
            if not b:break
            blocks.append(b)
        raw=b''.join(blocks);assert len(raw)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(path.lstat())
    finally:os.close(fd)
    texts[label]=raw.decode();pins[label]=pin(raw);physical[label]=(path,stamp(a));return raw
for label,path in paths.items():capture(label,path)
assert texts['old_author']==texts['old_fixture']
assert pins['old_workflow']['git_blob']=='e0e5e145c1343977288e68942042ca15eb7c4417'
assert pins['new_workflow']=={'bytes':22443,'sha256':'d448cdb3c69f7b0e844bf9ccc377634380458617bb5ec920ab5cc1998a2f7726','git_blob':'1aeb20333330b79b1253bae296ae270054a01d95'}

def apply(source,patch,reverse=False):
    lines=source.splitlines(True);records=patch.splitlines(True);out=[];cursor=0;i=2;hunks=0
    assert records[0].startswith('--- ') and records[1].startswith('+++ ')
    while i<len(records):
        m=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n',records[i]);assert m
        a,ac,b,bc=int(m[1]),int(m[2] or 1),int(m[3]),int(m[4] or 1)
        pos=(b if reverse else a)-1+(int((bc if reverse else ac)==0));assert cursor<=pos<=len(lines)
        out.extend(lines[cursor:pos]);cursor=pos;i+=1;used=emitted=0
        while i<len(records) and not records[i].startswith('@@ '):
            tag,body=records[i][0],records[i][1:]
            if reverse:tag={'+':'-','-':'+',' ':' '}[tag]
            if tag in (' ','-'):assert lines[cursor]==body;cursor+=1;used+=1
            if tag in (' ','+'):out.append(body);emitted+=1
            assert tag in (' ','+','-');i+=1
        assert used==(bc if reverse else ac) and emitted==(ac if reverse else bc);hunks+=1
    out.extend(lines[cursor:]);return ''.join(out),hunks
pairs=[];allpatch=''
for name in ('author','workflow'):
    old,new=texts['old_'+name],texts['new_'+name]
    patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='old_'+name,tofile='new_'+name))
    f,n=apply(old,patch);r,m=apply(new,patch,True);assert f==new and r==old and n==m
    pairs.append({'file':name,'hunks':n,'whole_forward':True,'whole_inverse':True,'patch_pin':pin(patch.encode())});allpatch+=patch
(HERE/'SOURCE.patch').write_bytes(allpatch.encode())
trees={key:ast.parse(texts[key]) for key in ('old_author','new_author')}
def assignment(key,name):
    return next(n.value for n in trees[key].body if isinstance(n,ast.Assign)
        and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name)
old_keys=ast.literal_eval(assignment('old_author','KEYS'));new_keys=ast.literal_eval(assignment('new_author','KEYS'))
assert len(old_keys)==47 and new_keys==old_keys+('hia_environment_profile',)
assert len(set(new_keys))==48
old_policy=ast.literal_eval(assignment('old_author','POLICY'));new_policy=ast.literal_eval(assignment('new_author','POLICY'))
guard='''    environment = lookup(w, profile, K_HIA_ENVIRONMENT_PROFILE)
    if environment != NONE:
        if literal(w, environment, 9, 0) == False:
            return False
        if literal(w, lookup(w, host, K_EXECUTION_MODE), 2, 0) == False:
            return False
        if object(w, lookup(w, host, K_NATIVE_JOBS)) == False:
            return False
'''
assert new_policy.count(guard)==1 and new_policy.replace(guard,'',1)==old_policy
unchanged=[]
old_nodes={n.name:n for n in trees['old_author'].body if isinstance(n,ast.FunctionDef)}
new_nodes={n.name:n for n in trees['new_author'].body if isinstance(n,ast.FunctionDef)}
assert old_nodes.keys()==new_nodes.keys()
def whole(label,node):return ''.join(texts[label].splitlines(True)[node.lineno-1:node.end_lineno])
for name,node in old_nodes.items():
    if name!='source_program':
        assert whole('old_author',node)==whole('new_author',new_nodes[name])
        assert ast.dump(node,include_attributes=False)==ast.dump(new_nodes[name],include_attributes=False)
        unchanged.append(name)
for name in ('LIMIT','OUTPUT_BYTES','WORKSPACE_BYTES','SOURCE'):
    assert ast.dump(assignment('old_author',name),include_attributes=False)==ast.dump(assignment('new_author',name),include_attributes=False)

# Strict inverse of both additions to the workflow, not a permissive YAML projection.
old_line=next(x for x in texts['old_workflow'].splitlines(True) if x.lstrip().startswith('native_patch = '))
new_line=next(x for x in texts['new_workflow'].splitlines(True) if x.lstrip().startswith('native_patch = '))
old_patch=ast.literal_eval(ast.parse(old_line.strip()).body[0].value)
new_patch=ast.literal_eval(ast.parse(new_line.strip()).body[0].value)
assert len(old_patch)==5 and len(new_patch)==6 and all(new_patch[k]==v for k,v in old_patch.items())
added=set(new_patch)-set(old_patch);assert added=={'examples/hia_bootstrap/mcp_service_config.hepta'}
assert new_patch[next(iter(added))]=={k:pins['generated'][k] for k in ('bytes','sha256')}
restored=texts['new_workflow'].replace(new_line,old_line,1).replace(
    '# Only the six reviewed native workload-environment source inputs changed.',
    '# Only the five reviewed native workload-environment source inputs changed.',1)
assert restored==texts['old_workflow']

for name in ('INTENT.json','RESULT.json','OWNER.json','OWNER.json.request.json','stdout','stderr','OWNER.json.stdout.log','OWNER.json.stderr.log'):
    capture('evidence/'+name,ROOT/'service-config-controls-v1'/name)
intent=json.loads(texts['evidence/INTENT.json']);report=json.loads(texts['evidence/RESULT.json'])
owner=json.loads(texts['evidence/OWNER.json']);request=json.loads(texts['evidence/OWNER.json.request.json'])
assert report['before']==report['after']==intent['selected_sources'] and report['selected_sources_unchanged'] is True
assert report['whole_source_custody_claimed'] is False and report['native_child_or_mcp_effect'] is False
assert report['owner']==dict(owner,receipt_sha256=pins['evidence/OWNER.json']['sha256'],supervisor_returncode=0)
assert owner['request_sha256']==pins['evidence/OWNER.json.request.json']['sha256']
assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['timed_out'] is False
assert owner['qualification_seconds']==request['qualification_seconds']==intent['qualification_seconds']==120
assert owner['cleanup_seconds']==request['cleanup_seconds']==intent['cleanup_seconds']==3
assert owner['implementation_sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
assert request['deadline_ns']==request['started_ns']+120000000000 and owner['exit_observed_before_deadline'] is True
cleanup=owner['cleanup'];assert cleanup['complete'] is True and cleanup['leader_reaped'] is True and cleanup['observed_echild'] is True
assert cleanup['remaining_direct_children']==cleanup['errors']==[] and cleanup['deadline_exceeded'] is False
assert owner['interrupted_signals']==[] and owner['event_overflow'] is False and owner['subreaper_enabled'] is True
assert owner['historical_descendant_inventory_complete'] is False
assert request['command']==intent['argv'] and request['env']==intent['environment']
assert request['command']==['/usr/bin/python3','-I','-B',str(paths['tests']),'-v']
assert request['cwd']==str(ROOT/'hepta')
assert texts['evidence/stdout']==texts['evidence/OWNER.json.stdout.log']==texts['evidence/OWNER.json.stderr.log']==''
stderr=texts['evidence/stderr'];assert '\nRan 6 tests in 74.184s\n\nOK\n' in stderr and stderr.count(' ... ok\n')==6
assert report['stdout']['sha256']==pins['evidence/stdout']['sha256'] and report['stderr']['sha256']==pins['evidence/stderr']['sha256']
candidate={'tools/generate_hia_mcp_service_config.py':'new_author','examples/hia_bootstrap/mcp_service_config.hepta':'generated',
    'tests/test_hia_mcp_service_environment.py':'tests','tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py':'old_fixture'}
assert set(candidate)==set(report['before']['candidate'])
for path,label in candidate.items():assert all(report['before']['candidate'][path][k]==pins[label][k] for k in ('bytes','sha256','git_blob'))
for path,old in report['before']['selected_helpers'].items():
    label='helper/'+path;capture(label,BASE/path)
    assert all(old[k]==pins[label][k] for k in ('bytes','sha256','git_blob'))
events=owner['events'];start=next(e for e in events if e['kind']=='qualification_started')
end=next(e for e in events if e['kind']=='qualification_exit_observed')
reaped=next(e for e in events if e['kind']=='owned_child_reaped')
assert start['pid']==end['pid']==reaped['pid']==owner['qualification_pid']
assert end['si_status']==reaped['returncode']==0 and end['monotonic_ns']<request['deadline_ns']
for label,(path,before) in physical.items():
    assert stamp(path.lstat())==before and pin(path.read_bytes())==pins[label]
result={'schema':'hepta.mcp-service-environment-independent-source-review-relations.v1','reviewer':'/root/maintenance_economics',
    'whole_pairs':pairs,'pins':pins,'old_fixture_entire_bytes_equal_original_author':True,
    'old_key_count':47,'new_key_count':48,'all_old_key_ordinals_preserved':True,
    'policy_whole_inverse_after_only_new_eight_line_guard':True,'unchanged_author_definitions_whole_text_and_ast':unchanged,
    'all_original_capacity_constants_unchanged':True,'workflow_entire_inverse_after_one_comment_and_one_dictionary_entry':True,
    'workflow_only_new_native_source_pin_matches_generated':True,
    'actual_six_test_evidence_read_full':True,'tests_rerun_by_reviewer':False,'actual_source_before_after_equal':True,
    'selected_helper_count':len(report['before']['selected_helpers']),
    'actual_owner_elapsed_to_exit_observation_ns':end['monotonic_ns']-start['monotonic_ns'],
    'actual_cleanup_elapsed_ns':cleanup['elapsed_ns'],'actual_owner_returncode':0,
    'actual_owner_echild_and_remaining_empty':True,'historical_descendant_inventory_complete':False,
    'whole_source_custody_claimed':False,'scope':'Exact full source/fixture/workflow bytes, AST/string inverse and eight complete original owner/stream artifacts. No author render, VM suite, native or MCP rerun.',
    'new_vm_executions':0,'new_native_executions':0,'new_mcp_effects':0,'qualification':False,
    'started_ns':started,'ended_ns':time.monotonic_ns()}
(HERE/'PURE-SOURCE-RELATIONS.json').write_bytes((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'whole_pairs':2,'actual_tests':6,'old_keys':47,'new_keys':48,'source_only':True,
    'result_pin':pin((HERE/'PURE-SOURCE-RELATIONS.json').read_bytes())}))
