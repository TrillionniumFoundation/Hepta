"""Bind only fixed original normal inputs into the reviewed construction observer."""
from pathlib import Path
import ast,difflib,gzip,hashlib,json
BASE=Path('/workspace/scratch/38b49c2e4241/native-continuation-001')
HERE=Path(__file__).resolve().parent
NORMAL=BASE/'after-prepare-normal61-original-001'
HEAD='27cf72205df9af0c740f13c1f54acc078ee2b0df'
TREE='21d6514982d9a055a45e321b7de81a98d41835b2'
PUBLIC_COMMIT='e3c61bd18d5ae8250c7444e04de24fe428daad4a'
PREFIX='docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-normal61-original-v1/'
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def load(path):
    return json.loads(path.read_bytes())
def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
readback=load(NORMAL/'readback/READBACK.json')
prep=load(NORMAL/'readback/members/preparation/report.json')
seed=load(NORMAL/'readback/members/fresh-preseed/report.json')
outer=load(NORMAL/'readback/members/RESULT.json')
identity=load(NORMAL/'transport-3m/CURRENT_CUSTODY_IDENTITY.json')
publication=load(NORMAL/'PUBLICATION_READBACK.json')
assert publication['status']=='COMPLETE_ORIGINAL_DATA_PUBLISHED_AND_READ_BACK'
assert publication['publication_commit']==PUBLIC_COMMIT and publication['part_count']==5
assert publication['all_active_parts_full_original_bytes_read_back'] is True
assert publication['complete_ordered_public_parts_equal_original_zip'] is True
assert identity['original_run_success'] is identity['original_job_success'] is True
assert readback['status']=='READBACK_PASS' and readback['prepared_source_freeze_permitted'] is True
assert readback['source_head']==outer['source_head']==prep['base_commit']==HEAD
assert seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head']==HEAD
assert outer['before_source_tree']==outer['prepared_tree']==readback['before_tree']==readback['after_tree']==TREE
assert outer['changed_sources']==prep['changed_sources']==prep['changed_development_artifacts']==[]
assert readback['source_files']==11344 and readback['source_bytes_after']==722051693
assert readback['member_count']==343 and readback['expanded_bytes']==51544387
assert readback['original_preseed_calls']==61 and readback['original_preparation_calls']==11
source_commit=(BASE/'after-prepare-source53-original-001/local-readback/original/SOURCE_BEFORE.commit').read_bytes()
assert hashlib.sha1(b'commit '+str(len(source_commit)).encode()+b'\0'+source_commit).hexdigest()==HEAD
manifest=load(NORMAL/'readback/ARTIFACT_MANIFEST.json')
assert manifest['run_id']==49664052864 and manifest['job_id']==152970173406 and manifest['artifact_id']==16939965597
assert manifest['runner_head']=='2bb46e57de27a865df47e6c839f31cb52b2d06f1'
assert manifest['runner_tree']=='078101e958f8e5e9eb6bd20a5e948e6c0b438f42'
assert manifest['source_head']==HEAD and manifest['source_tree']==TREE
member_index={r['path']:r for r in manifest['members']}
for name in ('RESULT.json','preparation/report.json','fresh-preseed/report.json','DRIVER.py'):
    assert all(pin((NORMAL/'readback/members'/name).read_bytes())[k]==member_index[name][k]
        for k in ('bytes','sha256','git_blob'))
parts=[]; reconstructed=[]
for i,row in enumerate(identity['ordered_parts']):
    assert row['index']==i and row['offset']==i*3*1024*1024
    raw=(NORMAL/'transport-3m'/row['path']).read_bytes()
    assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
    assert 0<len(raw)<=3*1024*1024
    reconstructed.append(raw)
    parts.append(dict(commit=PUBLIC_COMMIT,path=PREFIX+'transport-3m/'+row['path'],**pin(raw)))
assert len(parts)==5 and b''.join(reconstructed)==(NORMAL/'ORIGINAL_ARTIFACT.zip').read_bytes()
archive_pin=pin(b''.join(reconstructed))
assert archive_pin==readback['artifact']==manifest['artifact']
public_inputs={
    'normal/actions-original.zip':dict(**archive_pin,parts=tuple(parts)),
    'normal/ARTIFACT_MANIFEST.json':dict(commit=PUBLIC_COMMIT,path=PREFIX+'normal/ARTIFACT_MANIFEST.json',
        **pin((NORMAL/'readback/ARTIFACT_MANIFEST.json').read_bytes()))}
values={
    'PREPARED_FROM_TREE':TREE,'PREPARED_FROM_BYTES':722051693,
    'ORIGINAL_NORMAL_RUN':49664052864,'ORIGINAL_NORMAL_JOB':152970173406,
    'ORIGINAL_NORMAL_RUNNER':manifest['runner_head'],'ORIGINAL_NORMAL_RUNNER_TREE':manifest['runner_tree'],
    'ORIGINAL_NORMAL_OBSERVER_PIN':pin((NORMAL/'readback/members/DRIVER.py').read_bytes()),
    'NORMAL_ARCHIVE_MEMBER_COUNT':343,'NORMAL_ARCHIVE_PART_COUNT':len(parts),
    'NORMAL_ARCHIVE_EXPANDED_BYTES':51544387,
    'NORMAL_OUTER_PIN':pin((NORMAL/'readback/members/RESULT.json').read_bytes()),
    'NORMAL_CHANGED_COUNT':0,'NORMAL_CHANGED_PATHS':(),
    'HEAD':HEAD,'TREE':TREE,'PREPARED_FROM':HEAD,'COUNT':11344,'SOURCE_BYTES':722051693,
    'PREPARATION_PIN':pin((NORMAL/'readback/members/preparation/report.json').read_bytes()),
    'PRESEED_PIN':pin((NORMAL/'readback/members/fresh-preseed/report.json').read_bytes()),
    'PUBLIC_INPUTS':public_inputs,'ROOTS':readback['current_roots']}
assert len(values)==22 and len(values['ROOTS'])==7
original_raw=(BASE/'construct-actual-parts-unbound-001/observe_native_construct_export_unbound.py').read_bytes()
assert pin(original_raw)['git_blob']=='e555ea4d166aa5851f4c946cb84a31e2ce515957'
original=original_raw.decode();bound=original;changes=[]
for name,value in values.items():
    before='\n'+name+' = None\n';after='\n'+name+' = '+repr(value)+'\n'
    assert bound.count(before)==1,name
    bound=bound.replace(before,after,1);changes.append((before,after))
restored=bound
for before,after in reversed(changes):
    assert restored.count(after)==1
    restored=restored.replace(after,before,1)
assert restored==original
assert functions(bound)==functions(original) and len(functions(original))==19
start=original.index('    sys.path.insert(0, str(SOURCE))\n    from tools.hia_native_cold_chain import capture_chain_command')
finish=original.index('\nexcept BaseException:\n    report',start)
owner=original[start:finish].encode()
assert len(owner)==2353 and pin(owner)['sha256']=='6275d5fdf86459d264e846be2afa284f1ac91e82406f804a4a47826258a8e35d'
assert owner in bound.encode() and bound.encode()[-2544:]==original_raw[-2544:]
wf_raw=(BASE/'construct-actual-parts-unbound-001/workflow.yml').read_bytes()
assert pin(wf_raw)['git_blob']=='b3d0773772031cfb056a257c5c148bd5cce0a3f4'
wf=wf_raw.decode();assert wf.count('UNBOUND_FINAL_PRODUCT_COMMIT')==1
new_wf=wf.replace('UNBOUND_FINAL_PRODUCT_COMMIT',HEAD)
assert new_wf.replace(HEAD,'UNBOUND_FINAL_PRODUCT_COMMIT')==wf
out=HERE/'bound';out.mkdir(mode=0o700,exist_ok=False)
(out/'observe_native_construct_export.py').write_text(bound)
(out/'workflow.yml').write_text(new_wf)
source_diff=''.join(difflib.unified_diff(original.splitlines(True),bound.splitlines(True),
    fromfile='reviewed-parts-slot-unbound/observer.py',tofile='actual27cf-normal/observer.py'))
workflow_diff=''.join(difflib.unified_diff(wf.splitlines(True),new_wf.splitlines(True),
    fromfile='reviewed-unbound/workflow.yml',tofile='actual27cf-normal/workflow.yml'))
(out/'SOURCE.diff').write_text(source_diff);(out/'WORKFLOW.diff').write_text(workflow_diff)
report={'schema':'hepta.audit.same-source-construct-actual-normal-binding.v1','status':'BOUND_STATIC_REVIEW_PASS',
    'source_head':HEAD,'source_tree':TREE,'source_files':11344,'source_bytes':722051693,
    'actual_normal_run':49664052864,'actual_normal_job':152970173406,'actual_normal_artifact':16939965597,
    'original_before_after_tree_identical':True,'actual_source_change_lists_empty':True,
    'actual_helper_head_equals_source_head':True,'actual_preparation_base_equals_source_head':True,
    'source53_original_commit_raw_recomputed':True,'original_normal_calls':[61,11],
    'archive':archive_pin,'archive_member_count':343,'archive_expanded_bytes':51544387,
    'archive_part_count':len(parts),'archive_maximum_part_bytes':3*1024*1024,
    'full_ordered_parts_reconstructed_exactly':True,'public_commit':PUBLIC_COMMIT,
    'publication_proof':pin((NORMAL/'PUBLICATION_READBACK.json').read_bytes()),
    'only_bound_top_level_names':list(values),'complete_observer_inverse_exact':True,
    'whole_top_level_functions_identical':19,'original_execution':pin(owner),
    'original_finally':pin(original_raw[-2544:]),'entire_execution_and_finally_byte_identical':True,
    'all_native_budgets_checks_and_stages_preserved':True,'workflow_only_change':'fixed final product commit',
    'workflow_complete_inverse_exact':True,'original_observer':pin(original_raw),'bound_observer':pin(bound.encode()),
    'original_workflow':pin(wf_raw),'bound_workflow':pin(new_wf.encode()),
    'source_diff':pin(source_diff.encode()),'workflow_diff':pin(workflow_diff.encode()),
    'construct_or_export_executed':False,'workflow_activated':False,
    'whole_cold_qualified':False,'whole_native_delivery_qualified':False}
(out/'BOUND_REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({n:pin((out/n).read_bytes()) for n in ('observe_native_construct_export.py','workflow.yml','SOURCE.diff','WORKFLOW.diff','BOUND_REVIEW.json')},sort_keys=True))
