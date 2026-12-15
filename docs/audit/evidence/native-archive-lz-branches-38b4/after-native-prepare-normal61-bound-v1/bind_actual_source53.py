"""Bind unchanged original 61/11 owners to the complete actual 27cf source53 original."""
import ast, difflib, hashlib, json, re, runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DATA=BASE/'after-prepare-source53-original-001'
READ=DATA/'local-readback'
M=runpy.run_path(str(BASE/'bind_normal53_original_data.py'))
require,pin,document,literal=(M[k] for k in ('require','pin','document','literal'))
HEAD='27cf72205df9af0c740f13c1f54acc078ee2b0df'
TREE='21d6514982d9a055a45e321b7de81a98d41835b2'
SOURCE_RUNNER='00ea87114e836b159855179b23bbec88c25e6f24'
SOURCE_RUNNER_TREE='efb5d31d03b96510bbad45f60dbfcafb3fb11e29'
SOURCE_RUN,SOURCE_JOB=49661615011,152961452148
SOURCE={'head':HEAD,'tree':TREE,'files':11344,'bytes':722051693}
BRANCH='audit/hia-after-prepare-source53-fresh-preseed-normal-actions-38b4-v1'
old=(BASE/'observe_native_prepare_source53_unbound.py').read_bytes()
old_workflow=(BASE/'source53_normal_workflow_unbound.yml').read_bytes()
require(pin(old)['git_blob']=='edc95f034e556ec57b60d4e4f9c8ba97940b23b9'
        and pin(old_workflow)['git_blob']=='8f7fcacce16827a1b82e604ec234c2184347cb41','original templates differ')
tree=ast.parse(old)
reader_raw=(READ/'LOCAL_READBACK.json').read_bytes()
result_raw=(READ/'original/RESULT.json').read_bytes()
stderr=(READ/'original/stderr.bin').read_bytes()
proof_raw=(DATA/'PUBLICATION_READBACK.json').read_bytes()
reader,result,proof=map(document,(reader_raw,result_raw,proof_raw))
require(pin(reader_raw)['git_blob']=='19d0163d22a11f679f65a9a3f9c45179469cd7db'
        and reader['schema']=='hepta.audit.local-fixed-source53-original-data-readback.v1'
        and reader['status']=='LOCAL_DATA_READBACK_PASS_WITH_ORIGINAL_SOURCE_GATE_PASS'
        and reader['data_integrity_passed'] is True and reader['original_source_gate_accepted'] is True
        and reader['original_api_bindings_verified'] is True and reader['errors']==[]
        and reader['retained_data_after']['errors']==[] and reader['member_count']==12,
        'actual local source53 readback is not accepted')
require(reader['cloud_reader_environment_asserted'] is False
        and reader['publication_performed_by_reader'] is False,'local data reader scope differs')
for key in ('original_source_gate_reexecuted','project_code_imported','native_executed','vm_executed',
            'worker_executed','native_construct_qualified','whole_cold_qualified','whole_native_delivery_qualified',
            'source_bytes_reread','historical_physical_stamps_reused_as_current','refs_modified'):
    require(reader[key] is False,'data reader has an expanded scope: '+key)
require(reader['local_reader']['git_blob']=='76ecbd22f3be6ba60d85f8e7f60a1efffc3e63d5', 'actual local reader differs')
binding=reader['binding']
require(binding['source']==SOURCE and binding['original']=={
 'run_id':SOURCE_RUN,'run_attempt':1,'job_id':SOURCE_JOB,'runner_head':SOURCE_RUNNER,
 'runner_tree':SOURCE_RUNNER_TREE,'runner_branch':'audit/hia-after-prepare-source53-actions-38b4-v1',
 'conclusion':'success','job_conclusion':'success'},'actual source53 origin differs')
require(tuple(binding['protocol']['files'])==literal(tree,'SOURCE_CONTROL_FILES')
        and tuple(binding['protocol']['selectors'])==literal(tree,'SOURCE_TEST_SELECTORS')
        and binding['protocol']['tests']==53,'original source53 protocol differs')
checks={'original_passed','source_unchanged','runner_unchanged','returncode_zero','no_timeout',
        'process_group_terminal','echild','waitpid_none','exact_53','zero_skips','complete_success_output'}
require(set(reader['original_gate_checks'])==checks and all(v is True for v in reader['original_gate_checks'].values()),
        'not all original source53 success predicates passed')
require(result['schema']=='hepta.audit.current1913-authority-entry-actions-source-controls.v1'
        and result['passed'] is True and result['source_only'] is True
        and result['source_unchanged'] is result['runner_unchanged'] is True
        and result['source_head']==HEAD and result['source_tree']==TREE
        and result['source_count']==11344 and result['source_bytes']==722051693
        and result['expected_tests']==53 and result['test_seconds']==180
        and result['cleanup_seconds']==result['cleanup_escalation_seconds']==3,
        'actual source53 result or owner budget differs')
terminal={'passed':True,'returncode':0,'tests':53,'skipped':0,'timeout':False,
          'group_terminal':True,'echild':True,'waitpid':None}
require(binding['original_terminal']==terminal
        and all(result['test'][k]==v and type(result['test'][k]) is type(v) for k,v in terminal.items() if k!='passed'),
        'actual original terminal differs')
require(result['test']['stderr']==binding['stderr']=={k:pin(stderr)[k] for k in ('bytes','sha256')}
        and re.findall(rb'Ran (\d+) tests? in',stderr)==[b'53'] and re.search(rb'\nOK\n?$',stderr)
        and not re.search(rb'skipped=[1-9][0-9]*',stderr),'original complete stderr differs')
require(result['source_before']==result['source_after'] and result['runner_before']==result['runner_after']
        and result['runner_before']['head']==SOURCE_RUNNER and result['runner_before']['tree']==SOURCE_RUNNER_TREE,
        'original physical source or runner snapshots differ')
require(tuple(result['all_test_selectors'])==literal(tree,'SOURCE_TEST_SELECTORS')
        and result['environment']['trigger_head']==SOURCE_RUNNER
        and str(result['environment']['run_id'])==str(SOURCE_RUN)
        and str(result['environment']['run_attempt'])=='1','original source environment differs')
require(binding['pending']==[] and binding['contract']['git_blob']=='2fa1194ce6553599acf497cb2a426aa2dbf67139'
        and result['pending_native_contract']['changed_actual_inputs']==[],'actual coherent native relation differs')
require(proof['schema']=='hepta.source53-local-data-complete-publication.v1'
        and proof['status']=='COMPLETE_FIXED_DATA_PUBLICATION' and proof['errors']==[]
        and proof['source_head']==HEAD and proof['original_run']==SOURCE_RUN and proof['original_job']==SOURCE_JOB
        and proof['readback_blob']==pin(reader_raw)['git_blob']
        and proof['commit']=='1db154160c64e5050afbff53d081eb55c2e5bfde','complete original publication differs')
transport=proof['records']
require({n[len('original/'):] for n in transport if n.startswith('original/')}==set(literal(tree,'SOURCE_CONTROL_FILES')),
        'complete original published inventory differs')
for name in literal(tree,'SOURCE_CONTROL_FILES'):
    row=transport['original/'+name]
    require(row['complete_git_readback'] is True and row['created_sha_exact'] is True
            and {k:row[k] for k in ('bytes','sha256','git_blob')}==pin((READ/'original'/name).read_bytes()),
            'complete original published bytes differ: '+name)
ziprow=transport['ORIGINAL_ARTIFACT.zip']
require(ziprow['complete_git_readback'] is True and ziprow['created_sha_exact'] is True
        and {k:ziprow[k] for k in ('bytes','sha256','git_blob')}==pin((READ/'ORIGINAL_ARTIFACT.zip').read_bytes()),
        'complete published original ZIP differs')
declaration={'commit':proof['commit'],'path':proof['prefix']+'ORIGINAL_ARTIFACT.zip',
             **{k:ziprow[k] for k in ('bytes','sha256','git_blob')}}
values={'HEAD':HEAD,'TREE':TREE,'SOURCE_COUNT':11344,'SOURCE_BYTES':722051693,
        'SOURCE_CONTROL_HEAD':SOURCE_RUNNER,'SOURCE_CONTROL_TREE':SOURCE_RUNNER_TREE,
        'SOURCE_CONTROL_RUN':SOURCE_RUN,'SOURCE_CONTROL_JOB':SOURCE_JOB}
replacements=[('\n'+k+' = None\n','\n'+k+' = '+repr(v)+'\n') for k,v in values.items()]
replacements += [("'source_control': None","'source_control': "+repr(declaration)),
                 ("RUNNER_BRANCH = 'audit/hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1'",
                  'RUNNER_BRANCH = '+repr(BRANCH))]
source=old.decode(); updated=source
for before,after in replacements:
    require(updated.count(before)==1,'normal binding is not unique'); updated=updated.replace(before,after,1)
inverse=updated
for before,after in reversed(replacements):
    require(inverse.count(after)==1,'normal inverse is not unique'); inverse=inverse.replace(after,before,1)
require(inverse==source,'complete normal observer inverse differs')
func=lambda s:{n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
require(func(source)==func(updated) and len(func(source))==20,'whole original normal functions differ')
marker=b'    begin, timed = time.monotonic(), False\n'
owners=[old[m.start():m.start()+1347] for m in re.finditer(re.escape(marker),old)]
new_owners=[updated.encode()[m.start():m.start()+1347] for m in re.finditer(re.escape(marker),updated.encode())]
require(len(owners)==2 and owners==new_owners and owners[0]==owners[1]
        and pin(owners[0])['sha256']=='70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259',
        'two original owner blocks differ')
require(old[-5398:]==updated.encode()[-5398:]
        and pin(old[-5398:])['sha256']=='a1c77062cc597a1d38a166474e58263ebf8c55bb2cbf838b569c1cb6848416c9',
        'original complete finally differs')
wf=old_workflow.decode(); old_label='hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1'
new_label=BRANCH.removeprefix('audit/')
require(wf.count('UNBOUND_FINAL_PRODUCT_COMMIT')==1 and wf.count(old_label)==2,'workflow slots differ')
new_wf=wf.replace('UNBOUND_FINAL_PRODUCT_COMMIT',HEAD).replace(old_label,new_label)
require(new_wf.replace(HEAD,'UNBOUND_FINAL_PRODUCT_COMMIT').replace(new_label,old_label)==wf,'workflow inverse differs')
outputs={'observe_native_prepare.py':updated.encode(),'hia-fresh-preseed-normal.yml':new_wf.encode(),
 'SOURCE.diff':''.join(difflib.unified_diff(source.splitlines(True),updated.splitlines(True),fromfile='unbound/observer.py',tofile='bound/observer.py')).encode(),
 'WORKFLOW.diff':''.join(difflib.unified_diff(wf.splitlines(True),new_wf.splitlines(True),fromfile='unbound/workflow.yml',tofile='bound/workflow.yml')).encode()}
review={'schema':'hia.after-prepare-actual-source53-normal-61-11-binding-review.v1','status':'BOUND_NOT_ACTIVATED',
 'source':SOURCE,'source53_run':SOURCE_RUN,'source53_job':SOURCE_JOB,'source53_local_reader':pin(reader_raw),
 'source53_publication':pin(proof_raw),'original_source53_zip':declaration,'runner_branch':BRANCH,
 'actual_input_bindings':9,'runner_branch_changed_separately':True,'complete_inverse_equal':True,
 'whole_original_functions_equal':20,'owner_copies':2,'owner':pin(owners[0]),'finally':pin(old[-5398:]),
 'native_preseed_calls':61,'native_seed_sources':16,'native_seed_products':6,'normal_prepare_calls':11,
 'original_600_3_3_owners_and_30_120_internal_limits_unchanged':True,
 'native_executed_by_binder':False,'source_gate_reexecuted':False,'workflow_activated':False,
 'native_construct_qualified':False,'whole_cold_qualified':False,
 'runner_files':{n:pin(v) for n,v in outputs.items() if not n.endswith('.diff')}}
outputs['BINDING_REVIEW.json']=(json.dumps(review,indent=2,sort_keys=True)+'\n').encode()
out=HERE/'bound'; require(not out.exists(),'unique bound normal output exists'); out.mkdir(mode=0o700)
for n,b in outputs.items(): (out/n).write_bytes(b)
print(json.dumps({n:pin(b) for n,b in outputs.items()},sort_keys=True))
