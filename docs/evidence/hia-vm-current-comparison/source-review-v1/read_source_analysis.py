"""Read existing Source49 data and exact source syntax without importing product code."""
from pathlib import Path
from hashlib import sha256, sha1
from collections import Counter
import ast
import json
import re
import time
import zipfile

BASE=Path(__file__).resolve().parent
EVIDENCE=BASE.parent/'f26-source49-original-v1'
EXPECTED_ZIP='32de42374d9f610d5036eb555e7a07889ba8a7d397d2900194ddb62bd4a259f7'

def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest(),
            'git_blob':sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def read_json(path):
    return json.loads(path.read_text())

def methods(path):
    result={}
    for cls in ast.parse(path.read_bytes()).body:
        if not isinstance(cls,ast.ClassDef):continue
        current=sorted(n.name for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_'))
        if current:result[cls.name]=current
    return result

def main():
    started=time.monotonic_ns()
    semantic=read_json(EVIDENCE/'semantic-readback.json')
    frozen=read_json(EVIDENCE/'selected/00081.bin')
    actual=read_json(BASE.parent/'f26-core-static-policy-v1/recovered-original-v2/files/source-after.json')
    inventory={row['path']:row for row in actual}
    assert len(inventory)==8602
    assert len(frozen['files'])==130
    assert sha256((EVIDENCE/'selected/00081.bin').read_bytes()).hexdigest()=='f50aa67b43b79f232e3190498e7f4e84002d522262b7ba4980094276fd10825e'
    for name,p in frozen['files'].items():
        assert all(p[k]==inventory[name][k] for k in ('bytes','sha256'))
    rows=[]
    for path in sorted((BASE/'source').rglob('*')):
        if not path.is_file():continue
        name=path.relative_to(BASE/'source').as_posix();observed=pin(path.read_bytes())
        assert all(observed[k]==inventory[name][k] for k in observed),name
        rows.append({'path':name,**observed,'in_original_130_domain':name in frozen['files']})
    assembly=(BASE/'source/examples/hia_bootstrap/slot_operations.hepta').read_text()
    counts=Counter();functions=[];blocks=0;endings=0;terminators=Counter()
    for index,line in enumerate(assembly.splitlines(),1):
        if index==1:
            assert line=='hia-asm.v1 hepta.hia.program.v9 slot_operations';continue
        if line.startswith('fn '):
            m=re.fullmatch(r'fn (f\d+)\(.*\) -> \((.*?)\) effects\(.*\) entry\(.*\)',line)
            assert m,line
            functions.append({'name':m[1],'returns':m[2].split(',')})
        elif line.startswith('block '):blocks+=1
        elif line=='end':endings+=1
        elif re.fullmatch(r'  .+ = ([a-z0-9_.]+)\(.*\)(?: \{.*\})?',line):
            counts[re.fullmatch(r'  .+ = ([a-z0-9_.]+)\(.*\)(?: \{.*\})?',line)[1]]+=1
        elif line.startswith(('  branch ','  jump ','  ret(','  trap(')):
            terminators[line.strip().split('(')[0].split()[0]]+=1
        else:raise ValueError('unrecognized original assembly line '+str(index))
    assert len(functions)==endings==31 and blocks==639
    assert all(f['returns'] in (['u32'],['u64']) for f in functions)
    controller=read_json(EVIDENCE/'selected/00066.bin')
    assert controller['counts']['returned_entries']==12072
    assert controller['admission']['native_mapping'] is False
    zipraw=(EVIDENCE/'original.zip').read_bytes()
    assert sha256(zipraw).hexdigest()==EXPECTED_ZIP
    with zipfile.ZipFile(EVIDENCE/'original.zip') as z:
        candidates=[n for n in z.namelist() if n.endswith('/complete/derived7574-vm/observation/progress.jsonl')]
        assert len(candidates)==1
        progress_raw=z.read(candidates[0])
        progress=[json.loads(line) for line in progress_raw.splitlines()]
        assert len(progress)==7701
        for a,b in zip(progress[0:-1:2],progress[1:-1:2]):
            assert a['id']==b['id'] and a['event']=='started' and b['event']=='stopped'
        assert progress[-1]['event']=='started'
        assert progress[-1]['id']==semantic['derived7574']['one_started_not_stopped']
        profile_names=[n for n in z.namelist() if 'profile' in n or 'timing' in n]
    runtime=(BASE/'source/hepta/hia_program_runtime.py').read_text()
    tree=ast.parse(runtime)
    machine=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_Machine')
    operation=next(n for n in machine.body if isinstance(n,ast.FunctionDef) and n.name=='operation')
    comparison=next(n for n in ast.walk(operation) if isinstance(n,ast.If) and ast.unparse(n.test)=="op.startswith('compare.')")
    lookup=comparison.body[1].value.elts[0]
    assert isinstance(lookup,ast.Subscript) and isinstance(lookup.value,ast.Dict)
    assert [ast.literal_eval(n) for n in lookup.value.keys]==['compare.'+s for s in ('eq','ne','lt','le','gt','ge')]
    assert all(isinstance(n,ast.Compare) and ast.unparse(n.left)=='a' and len(n.comparators)==1 and ast.unparse(n.comparators[0])=='b' for n in lookup.value.values)
    old_ids=[]
    modules=['tests.test_hia_program_runtime_prepared','tests.test_hia_program_runtime_arithmetic',
             'tests.test_hia_program_runtime_dispatch','tests.test_hia_program_runtime_opcode_membership']
    for module in modules:
        name=module.replace('.','/')+'.py'
        path=(BASE/'candidate'/name) if (BASE/'candidate'/name).exists() else BASE/'source'/name
        classes=methods(path)
        if module.endswith('runtime_dispatch'):
            classes['OriginalRuntimeDispatchTests']=methods(BASE/'source/tests/test_hia_program_runtime_prepared.py')['PreparedRuntimeSourceTests']
        for cls in sorted(classes):
            old_ids.extend(module+'.'+cls+'.'+name for name in classes[cls])
    new_ids=['current_comparison_controls.'+cls+'.'+name
             for cls,names in methods(BASE/'controls/test_current_comparison.py').items() for name in names]
    assert len(old_ids)==48 and len(new_ids)==12
    plan={
        'schema':'hepta.vm.comparison.source-controls-plan.v1',
        'execution_status':'NOT_RUN',
        'product_paths':[r['path'] for r in read_json(BASE/'source-candidate.json')['files']]+['tests/test_hia_program_runtime_opcode_membership.py'],
        'independent_observer_path':'controls/test_current_comparison.py',
        'original_source_test_ids':old_ids,'new_current_test_ids':new_ids,
        'total_original_tests':48,'total_new_tests':12,
        'source_control_owner_budget_seconds':60,'source_control_cleanup_seconds':3,
        'original_source49':{
            'workflow_git':'d8c89453f4f81244c5442abefa0b51c0145e7cd8',
            'job':'source','step_name':'Complete Slot operations independent Source controls',
            'script_unchanged':True,'timeout_minutes':30,
            'class':'tests.test_hia_slot_operations_native.SlotOperationsSourceTests',
            'original_methods':3,'groups':[248,7574],
            'original_repetitions_before_candidate':2,'original_child_seconds':180,
            'candidate_child_seconds':1800,'shared_total_including_readback_seconds':1800,
            'cleanup_seconds':5,'capture_version':'deferred-json-snapshots-v3',
            'gc_callbacks_configuration_inputs_world_lifetimes_unchanged':True,
            'four_complete_oracle_public_streams_and_two_complete_vm_streams_required':True,
            'source33_complete_original_gate_still_required':True,
            'not_replaced_by_new_source_controls':True},
        'native_build_or_worker_address_experiment':False,
        'new_product_refs_or_production_changes':False,
        'qualification_claims':{'current_source_controls':False,'source49':False,'performance_benefit':False}}
    report={
        'schema':'hepta.source49.readonly-hotpath-source-analysis.v1',
        'source_base':{'commit':'3e09c2e943706e049a8bfdc65a85aaa705ce9e6b','tree':'a1e9a0546f6a5a4c5932a4d1535f991f50087266'},
        'source_files':rows,'original_130_freeze':pin((EVIDENCE/'selected/00081.bin').read_bytes()),
        'existing_f25_f26_comparison':{'pin':pin((EVIDENCE/'f25-f26-same-source-comparison.json').read_bytes()),
            'complete':read_json(EVIDENCE/'f25-f26-same-source-comparison.json')},
        'original_f26_controller':{'pin':pin((EVIDENCE/'selected/00066.bin').read_bytes()),'complete':controller},
        'original_f26_progress':{'pin':pin(progress_raw),'records':len(progress),'complete_cases':3850,'pending_start':progress[-1],
            'has_per_case_timestamps':any(any(k in r for k in ('elapsed','elapsed_ns','time','time_ns','started_ns')) for r in progress),
            'original_zip':pin(zipraw),'profile_or_timing_members':profile_names},
        'static_program':{'function_count':len(functions),'block_count':blocks,'instruction_count':sum(counts.values()),
            'opcodes':dict(sorted(counts.items())),'comparison_instruction_sites':sum(v for k,v in counts.items() if k.startswith('compare.')),
            'returns':dict(Counter(f['returns'][0] for f in functions)),
            'this_is_static_counts_not_dynamic_execution_counts':True},
        'confirmed_repeated_work':[
            {'location':'tests/hia_slot_operations_observer.py:_VMEntry.__call__',
             'fact':'Every recorded controller call constructs a fresh independent Machine. The completed original248 child records 12072 calls.',
             'not_a_16MiB_allocation':'16MiB is the heap limit; copied ABI buffers are 128+96+192=416 bytes per ordinary call.',
             'optimization_in_this_candidate':False},
            {'location':'hepta/hia_program_runtime.py:_Machine.operation compare branch',
             'fact':'Every reached original compare evaluates six rich comparison expressions and constructs a six-entry dictionary before selecting its result.',
             'candidate':'one selected comparison for exact builtin str/int/int and known opcode; entire old dictionary for every other path',
             'dynamic_time_share_measured':False},
            {'location':'hepta/hia_program_runtime.py:_Machine.invoke return path',
             'fact':'Every return constructs parameter bindings before checking whether a returned type is a loan. All 31 fixed program functions return scalar u32/u64.',
             'candidate_status':'DEFERRED: no code change; preserving custom metadata reads, loan and fault ordering needs separate proof.'}],
        'excluded_stale_or_unproved_hypotheses':[
            'Assembly/verification occurs once per VM child in prepare_backend, not per case or protocol call.',
            'Prepared immutable decode and function block indexes are already retained by prepare_independent_runtime.',
            'RuntimeDispatch and prepared arithmetic factories are not selected by this original Source49 VM entry.',
            'The 64-bit scalar range fast constants already exist; do not propose them as missing.',
            'Derived7574 has no declared per-case explicit collection (empty original witness); GC cost and hardware contention are not established by these data.',
            'No sampled CPU profile or per-case elapsed timestamps were captured in this exact F26 artifact.',
            'Same complete source and Python build with differing wall time does not identify the environmental cause.'],
        'candidate_measured_performance_or_qualification':False,
        'product_or_native_or_original_artifact_code_executed':False,
        'elapsed_ns':time.monotonic_ns()-started}
    for name,value in [('source-controls-plan.json',plan),('readonly-analysis.json',report)]:
        with (BASE/name).open('x') as f:json.dump(value,f,indent=2,sort_keys=True);f.write('\n')
    print(json.dumps({'status':'DATA_SOURCE_REVIEW_COMPLETE','source_files':len(rows),
                      'static_instructions':sum(counts.values()),'comparison_sites':report['static_program']['comparison_instruction_sites'],
                      'controls':len(old_ids)+len(new_ids),'elapsed_ns':report['elapsed_ns']}))


if __name__=='__main__':
    main()
