"""Read-only observation of exact selected original statement return adaptation."""
from pathlib import Path
import collections,dis,gzip,hashlib,json,runpy,sys,types
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent
R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
PRIOR=ROOT/'hia-wave41-immutable-byte-author-joint-prep/selected19-verify-bytes-exact-raw'
H=lambda b:hashlib.sha256(b).hexdigest()
CANON=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
ORDERED=lambda v:json.dumps(v,separators=(',',':'),ensure_ascii=True).encode('ascii')
PINS={'docs/HIA_SELFHOST_CORE_SUPPORT.json':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb',
'tools/generate_hia_selfhost.py':'9454004c21dff109b6022ac55311613dd88a8714f3bb5de8c06307dd548b404a',
'tools/qualify_hia_original_author_source_envelope_verify_bytes.py':'7222ab71949aa8c04e5dd436ec4a72d54fd21abaf33b7d367f0fe92986472e27',
'hepta/hia_author_statement_action_native.py':'23336460c19c44e38b5c8d73d05aa04a7ae4acdd49354e7eb2806a2f63c85c42',
'hepta/hia_original_author_source_envelope_native.py':'0d42cfa443e2fb79e695b39bc28ef22d3c1bed11e0a73b0e5a9bd4f79bc43111',
'hepta/hia_author_expression_plan_native.py':'dcd8100bed2af806e970913e787617d35f9800b57185f88648b665498e8a5d69'}
PRIOR_REPORT_GZ='cb8ef90b60b34b80b33b6fb7d8bf9d8a2480a66c6c58eea075e1bd3b77d54a86';PRIOR_REPORT='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3';PRIOR_CORE='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
SITES={444:('RETURN',127,24,66),1568:('IF_RETURN_SELECT.then',141,52,126),1732:('IF_RETURN_SELECT.else',141,130,206)}
def static():
    assert sys.version_info[:3]==(3,12,16) and __debug__
    for f,sha in PINS.items():assert H((R/f).read_bytes())==sha,f
    archive,=(ROOT/'hia-wave41-immutable-byte-author-joint-prep/sdist-wheel/sdist').glob('*.tar.gz')
    assert H(archive.read_bytes())=='a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d'
    assert H((PRIOR/'REPORT.json.gz').read_bytes())==PRIOR_REPORT_GZ
    sys.path.insert(0,str(R))
    from tools import generate_hia_selfhost as gen
    from hepta import hia_author_statement_action_native as action_owner
    assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and Path(action_owner.__file__).resolve()==R/'hepta/hia_author_statement_action_native.py'
    owner_code=action_owner.make_statement_action_author_builder.__code__
    clazz=next(x for x in owner_code.co_consts if isinstance(x,types.CodeType) and x.co_name=='ActionBuilder')
    selected=next(x for x in clazz.co_consts if isinstance(x,types.CodeType) and x.co_name=='statements')
    assert H(selected.co_code)=='de4a8f57706f247b40f8be69eb6a70f283d0cc75edbeccbbfc2b2fe2731f0be4'
    ins=list(dis.get_instructions(selected,show_caches=True));m={}
    for offset,(site,lineno,start,end) in SITES.items():
        i=next(j for j,x in enumerate(ins) if x.offset==offset);x=ins[i]
        assert x.opname=='CALL' and (x.positions.lineno,x.positions.col_offset,x.positions.end_col_offset)==(lineno,start,end)
        m[offset]=site;j=i+1
        while j<len(ins) and ins[j].opname=='CACHE':m[ins[j].offset]=site;j+=1
    assert len(m)==12
    return gen,action_owner,selected,m
def inspect_only():
    gen,action_owner,selected,m=static()
    out={'status':'SOURCE_ONLY_EXACT_CALLSITES_STATIC_NO_NATIVE_EXECUTION','source_pins':PINS,'selected_statements_bytecode_sha256':H(selected.co_code),'cast_bytecode_sha256':H(gen.Builder.cast.__code__.co_code),'callsite_offset_map':m,'base_sdist_sha256':'a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d','prior_full_report_gzip_sha256':PRIOR_REPORT_GZ,'original_qualifier_unchanged':True,'planned_wrapped_method':'Builder.cast only','native_executed':False}
    (W/'SOURCE-DESIGN.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
def actual():
    gen,action_owner,selected,sites=static()
    original_cast=gen.Builder.cast;rows=[]
    def observe(self,x,t):
        caller=sys._getframe(1)
        # No inspection of any other call, including native expr conversions
        # (direct self.op) and ordinary hosted reference invocation.
        if caller.f_code is not selected:
            return original_cast(self,x,t)
        # Only the exact three selected statement adaptation CALL instruction
        # extents qualify, including CPython inline cache offsets.
        at=caller.f_lasti;assert at in sites,(at,caller.f_code.co_name)
        site=sites[at];loc=caller.f_locals
        assert loc['self'] is self and t==self.returns and type(x) is tuple and len(x)==2
        owner=loc['owner'];stmt=loc['s'];plan=loc['plan'];f,i=owner.binding.stmt_refs[id(stmt)]
        action='RETURN' if site=='RETURN' else 'IF_RETURN_SELECT'
        assert loc['a']==plan['action']==action and loc['f']==f==self.node.name and plan['statement']==i
        action_row=owner.records[-1]
        assert (action_row['function'],action_row['statement'],action_row['action'],action_row['mode'])==(f,i,action,1)
        assert H(bytes.fromhex(action_row['actual_output_hex']))==action_row['actual_output_sha256']
        arm=i if site=='RETURN' else plan['arm' if site.endswith('.then') else 'other']
        arm_node=owner.binding.stmt(f,arm)
        assert owner.binding.stmt_refs[id(arm_node)]==(f,arm) and (site!='RETURN' or arm_node is stmt)
        condition=None if site=='RETURN' else list(loc['condition'])
        if condition is not None:assert len(condition)==2 and condition[1]=='bool'
        block=self.block;bid=block['id'];before=len(block['ops']);serial_before=self.serial
        # Exact original method call once. Observe only its before/after state.
        result=original_cast(self,x,t)
        assert self.block is block and block['id']==bid and len(block['ops'])-before in (0,1) and type(result) is tuple and len(result)==2 and result[1]==t
        delta=json.loads(ORDERED(block['ops'][before:]))
        if x[1]==t:
            category='identity';assert result is x and not delta and self.serial==serial_before
        elif delta:
            category='emitted-cast';assert delta==[{'op':'int.cast','args':[x[0]],'out':[{'name':result[0],'type':t}],'attrs':{'mode':'wrap'}}]
        else:
            category='reused-cast-result';assert result[1]==t and result!=x
        rows.append({'function':f,'core_function':self.names[f],'statement':i,'adapted_return_statement':arm,'action':action,'site':site,'caller_bytecode_offset':at,'action_packet_sha256':action_row['packet_sha256'],'action_output_sha256':action_row['actual_output_sha256'],'block':bid,'pre_slot_type':list(x),'target_type':t,'post_slot_type':list(result),'condition_slot_type':condition,'before_op_count':before,'after_op_count':len(block['ops']),'serial_before':serial_before,'serial_after':self.serial,'actual_operation_delta':delta,'category':category,'original_returned_same_object':result is x})
        return result
    D=W/'actual-observation';D.mkdir(exist_ok=False);O=D/'unchanged-qualifier-output'
    S=ROOT/'hia-wave17-author-helper-selections';M=S/'selection-map.json';J=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json';LM=ROOT/'hia-author-layout-planner-prep/selection/manifest.json';MAP5=ROOT/'hia-wave24-original-author-package-prep/selection-map.json'
    SA=ROOT/'hia-wave28-native-statement-live-compose-prep/selection/manifest.json';RA=ROOT/'hia-author-residual-expression-classifier-prep/selection/manifest.json'
    OPR=ROOT/'hia-author-memo-operation-materializer-prep';OPMAN=OPR/'selection/manifest.json';PRIOR16=ROOT/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz';PRIOR17=OPR/'live-proof/REPORT.json.gz'
    ENV=ROOT/'hia-wave34-native-envelope-live-compose-prep';ENVMAN=ENV/'selection/manifest.json';ENVLEAF=ROOT/'hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz'
    OPJ=ROOT/'hia-author-operation-json-fragment-prep';OPJMAN=OPJ/'selection/manifest.json';OPJROWS=OPJ/'proof/ROWS.json.gz';OPJBYTES=OPJ/'proof/OP-ROWS.bin.gz'
    Q=R/'tools/qualify_hia_original_author_source_envelope_verify_bytes.py'
    args=[Q,R,R,MAP5,M,J,LM,SA,RA,OPMAN,ENVMAN,OPJMAN,PRIOR16,PRIOR17,ENVLEAF,OPJROWS,OPJBYTES,O,'19']
    saved=sys.argv;sys.argv=list(map(str,args))
    try:
        with patch.object(gen.Builder,'cast',observe):g=runpy.run_path(str(Q),run_name='__main__')
    except BaseException as exc:
        partial=CANON(rows);(D/'FIRST-PARTIAL-CAPTURE.json.gz').write_bytes(gzip.compress(partial,mtime=0))
        (D/'FIRST-QUALIFIER-FAILURE.json').write_text(json.dumps({'status':'FIRST_ACTUAL_QUALIFIER_REFUSAL_RETAINED','observations':len(rows),'partial_capture_sha256':H(partial),'error_type':type(exc).__name__},sort_keys=True,indent=2)+'\n')
        raise
    finally:sys.argv=saved
    # Preserve first observations before attempting any aggregate reconciliation.
    captured=CANON(rows);(D/'CAPTURE.json.gz').write_bytes(gzip.compress(captured,mtime=0))
    assert gen.Builder.cast is original_cast
    assert (O/'REPORT.json.gz').read_bytes()==(PRIOR/'REPORT.json.gz').read_bytes()
    assert H(gzip.decompress((O/'REPORT.json.gz').read_bytes()))==PRIOR_REPORT
    assert (O/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()==(PRIOR/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
    assert H(gzip.decompress((O/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()))==PRIOR_CORE
    # The original unchanged qualifier itself asserts all prior selected native
    # receipts, final folded Core, assembly and 18 refusal/host fallback controls.
    report=g['report'];raw=json.loads(g['selected']);assert raw==g['raw'];names=g['names']
    assert report['original_final_core_sha256']=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and report['original_final_author_sha256']=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
    assert report['selected_immutable_byte_verifier']['original_calls']=={'_bounded_detached_snapshot':0,'_primitive_structure':1,'_structure':1,'_verify_function':126} and len(report['negative_pins'])==18 and report['hosted_fallback_sentinel_calls']==[]
    # Expected call sites independently derived from actual exact native action
    # receipt, not from cast outputs. RETURN one, IF_RETURN_SELECT two.
    expected=[]
    for ar in report['actual_statement_action_receipt']['records']:
        if ar['mode']!=1 or ar['action'] not in ('RETURN','IF_RETURN_SELECT'):continue
        for s in (['RETURN'] if ar['action']=='RETURN' else ['IF_RETURN_SELECT.then','IF_RETURN_SELECT.else']):
            expected.append((ar['function'],ar['statement'],s,ar['packet_sha256'],ar['actual_output_sha256']))
    assert [(r['function'],r['statement'],r['site'],r['action_packet_sha256'],r['action_output_sha256']) for r in rows]==expected
    assert len(expected)==412
    blocks={(f['name'],b['id']):b for f in raw['functions'] for b in f['blocks']}
    raw_casts={};raw_types={}
    for f in raw['functions']:
        ty={x['name']:x['type'] for x in f['params']}
        for b in f['blocks']:
            for p in b['params']:ty[p['name']]=p['type']
            for op in b['ops']:
                for out in op['out']:ty[out['name']]=out['type']
        raw_types[f['name']]=ty
        for b in f['blocks']:
            for i,o in enumerate(b['ops']):
                if o['op']=='int.cast':raw_casts[(f['name'],b['id'],i)]=(ty[o['args'][0]],o['out'][0]['type'],o)
    prior_return_casts={c for c,(a,b,o) in raw_casts.items() if (a,b)==('u64','u32')};assert len(prior_return_casts)==9 and all(x[0]=='f0' for x in prior_return_casts)
    # Native expression planner owns conversion decisions separately; none
    # target u32, and its 397 requests include five reused operation rows.
    plan_types=collections.Counter()
    for e in report['actual_legacy_seven']['expression_receipt']['events']:
        op,t,post,casts=e['plan']
        for arg,dest in zip(e['arg_ids_types'],casts,strict=True):
            if dest is not None:plan_types[(arg[1],dest)]+=1
        if post is not None:plan_types[(t,post)]+=1
    assert sum(plan_types.values())==397 and ('u64','u32') not in plan_types
    raw_nonreturn=collections.Counter((a,b) for a,b,o in raw_casts.values() if (a,b)!=('u64','u32'))
    assert sum(raw_nonreturn.values())==392 and all(raw_nonreturn[k]<=v for k,v in plan_types.items())
    native_rows=collections.defaultdict(list)
    for n in report['actual_operation_json_receipt']['records']:
        if n['output_bytes']:native_rows[(n['function'],n['block'])].append(n)
    assert sum(map(len,native_rows.values()))==8227
    visits=collections.defaultdict(list);emitted=set();joined=[]
    for r in rows:
        f=r['core_function'];bid=r['block'];block=blocks[(f,bid)];assert names[r['function']]==f
        assert raw_types[f][r['pre_slot_type'][0]]==r['pre_slot_type'][1] and raw_types[f][r['post_slot_type'][0]]==r['post_slot_type'][1]
        if r['category']=='emitted-cast':
            coord=(f,bid,r['before_op_count']);assert coord in raw_casts and coord not in emitted
            a,b,op=raw_casts[coord];assert (a,b)==(r['pre_slot_type'][1],r['target_type']) and op==r['actual_operation_delta'][0]
            n=native_rows[(r['function'],bid)][coord[2]];byte=ORDERED(op);assert n['output_bytes']==len(byte) and n['actual_output_sha256']==H(byte)
            emitted.add(coord);joined.append({'core_function':f,'function':r['function'],'statement':r['statement'],'block':bid,'operation_ordinal':coord[2],'actual_op_row_sha256':H(byte),'prior_native_operation_json_record_sha256':n['actual_output_sha256'],'prior_native_operation_record_sha256':n['prior_actual_record_sha256'],'prior_memo_ordinal':n['memo_ordinal']})
        visits[(r['function'],r['statement'])].append(r)
        if r['site']=='RETURN':assert block['term']=={'op':'ret','values':[r['post_slot_type'][0]]}
    for pair in visits.values():
        if pair[0]['action']=='RETURN':assert len(pair)==1
        else:
            a,b=pair;assert (a['site'],b['site'])==('IF_RETURN_SELECT.then','IF_RETURN_SELECT.else') and a['block']==b['block'] and a['condition_slot_type']==b['condition_slot_type']
            block=blocks[(a['core_function'],a['block'])];ret=block['term']['values'][0];selects=[o for o in block['ops'] if o['out']==[{'name':ret,'type':a['target_type']}]]
            assert block['term']['op']=='ret' and len(selects)==1 and selects[0]['op']=='select' and selects[0]['args']==[a['condition_slot_type'][0],a['post_slot_type'][0],b['post_slot_type'][0]]
    assert emitted==prior_return_casts
    counts=collections.Counter(r['category'] for r in rows)
    assert counts=={'identity':403,'emitted-cast':9}
    out={'status':'ACTUAL_SELECTED_RETURN_CAST_OBSERVATION_EXACT_NO_SEMANTIC_CHANGE','patched_method':'Builder.cast delegation only; exact selected action callsites filtered','actual_selected_calls':len(rows),'actual_statement_visits':len(visits),'actual_action_call_counts':dict(collections.Counter(r['site'] for r in rows)),'categories':dict(counts),'nine_actual_emitted_casts_equal_independent_prior_raw_coordinate_set':True,'actual_emitted_prior_native_op_receipt_join':joined,'native_expression_plan_requests':sum(plan_types.values()),'other_native_expression_emitted_cast_rows':sum(raw_nonreturn.values()),'full_original_qualifier_report_gzip_byte_exact':True,'full_original_report_raw_sha256':PRIOR_REPORT,'actual_selected_raw_core_sha256':PRIOR_CORE,'actual_final_core_sha256':report['original_final_core_sha256'],'actual_final_assembly_sha256':report['original_final_author_sha256'],'selected_immutable_verifier_receipt':report['selected_immutable_byte_verifier'],'all_original_refusal_and_no_fallback_controls_exact':True,'capture_raw_sha256':H(captured),'default_changed':False,'runtime_execution':False,'matching_current_cold':False,'native_return_cast_owner_implemented':False}
    (D/'REPORT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
    assert len(sys.argv)==2 and sys.argv[1] in ('--inspect-source-only','--actual-once')
    inspect_only() if sys.argv[1]=='--inspect-source-only' else actual()
