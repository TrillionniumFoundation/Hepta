"""Independent source relation over complete ordinary data; no project imports."""
import json

def verify_inline(parent_raw, current_raw, projection_raw, requests_raw):
    parent, current, plan, requests = map(json.loads,
        (parent_raw, current_raw, projection_raw, requests_raw))
    assert len(parent['functions']) == len(current['functions']) == 128
    assert {k:v for k,v in parent.items() if k != 'functions'} == {
        k:v for k,v in current.items() if k != 'functions'}
    inverse = json.loads(current_raw)
    edits = []
    for fi, (old, new) in enumerate(zip(parent['functions'], current['functions'], strict=True)):
        assert {k:v for k,v in old.items() if k != 'blocks'} == {
            k:v for k,v in new.items() if k != 'blocks'}
        assert len(old['blocks']) == len(new['blocks'])
        occupied = {p['name'] for b in old['blocks'] for p in
            [*b['params'], *(out for op in b['ops'] for out in op['out'])]}
        for bi, (ob, nb) in enumerate(zip(old['blocks'], new['blocks'], strict=True)):
            assert {k:v for k,v in ob.items() if k != 'ops'} == {
                k:v for k,v in nb.items() if k != 'ops'}
            at, restored = 0, []
            for oi, operation in enumerate(ob['ops']):
                if operation['op'] == 'call' and operation['attrs'] == {'function':'f127'}:
                    selected = nb['ops'][at:at+4]
                    assert len(selected) == 4
                    names = [selected[i]['out'][0]['name'] for i in range(3)]
                    assert len(set(names)) == 3 and not occupied.intersection(names)
                    occupied.update(names)
                    expected = [
                        {'op':'int.cast','args':[operation['args'][1]],'attrs':{'mode':'wrap'},
                         'out':[{'name':names[0],'type':'usize'}]},
                        {'op':'buffer.load.u64.le','args':[operation['args'][0],names[0]],'attrs':{},
                         'out':[{'name':names[1],'type':'u64'}]},
                        {'op':'const','args':[],'attrs':{'value':4294967295},
                         'out':[{'name':names[2],'type':'u64'}]},
                        {'op':'bit.and','args':[names[1],names[2]],'attrs':{},'out':operation['out']},
                    ]
                    assert selected == expected
                    edits.append({'function':old['name'],'block':ob['id'],
                        'old_index':oi,'new_index':at,'original':operation,'replacement':selected})
                    at += 4
                else:
                    assert nb['ops'][at] == operation
                    at += 1
                restored.append(operation)
            assert at == len(nb['ops'])
            inverse['functions'][fi]['blocks'][bi]['ops'] = restored
    assert inverse == parent
    assert json.dumps(inverse,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode() == parent_raw
    assert len(edits) == 179 and current['functions'][127] == parent['functions'][127]
    assert not [op for f in current['functions'] for b in f['blocks'] for op in b['ops']
                if op['op'] == 'call' and op['attrs'].get('function') == 'f127']
    operations = sum(len(b['ops']) for f in current['functions'] for b in f['blocks'])
    assert operations == 8724
    assert [m['operations'] for m in plan['modules']] == [4917,3807]
    assert [len(m['json_input']['core']['functions']) for m in requests['module_requests']] == [64,64]
    assert [len(m['json_input']['imports']) for m in requests['module_requests']] == [52,0]
    assert sorted(i for m in requests['module_requests'] for i in m['source_function_indices']) == list(range(128))
    assert plan['whole_program_coverage'] and not plan['omitted_function_indices']
    assert requests['whole_core_admitted'] and requests['all_source_functions_projected_once']
    assert not requests['object_emitted'] and not requests['native_abi_qualified']
    return {'status':'COMPLETE_INLINE_SOURCE_RELATION_PASS','functions':128,
        'operations':operations,'module_operations':[4917,3807],'module_imports':[52,0],
        'expanded_calls':len(edits),'new_ssa_values':3*len(edits),'helper_retained':True,
        'whole_predecessor_restored':True,'all_unrelated_core_equal':True,
        'finite_budget_equivalence_claimed':False,'stack_frame_equivalence_claimed':False,
        'native_executed':False,'edits':edits}
