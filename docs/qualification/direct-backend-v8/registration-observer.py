import ast,hashlib,importlib.util,json,pathlib,sys,time
cfg=json.loads(sys.stdin.read()); root=pathlib.Path(cfg['source']); report={'schema':'hepta.direct-v8.registration-controls.v1','status':'RUNNING','files':[],'controls':[]}; started=time.monotonic()
try:
    for name,content in cfg['files'].items():
        p=root/name; p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x') as stream: stream.write(content)
        raw=p.read_bytes()
        report['files'].append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()})
        if p.suffix=='.py': ast.parse(raw,filename=str(p))
    spec=importlib.util.spec_from_file_location('matched_isa_v8_registration',root/'tools/benchmark_hia_matched_isa_v8.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    p=m.protocol(); cases=m.inventory(p)
    from collections import Counter
    assert Counter(row['arm'] for row in cases)=={arm:138 for arm in p['arms']}
    assert len(cases)==828 and p['samples']==828*21
    positions={arm:Counter() for arm in p['arms']}
    for i in range(138):
        batch=cases[i*6:i*6+6]
        assert len({tuple(sorted((k,v) for k,v in row.items() if k!='arm')) for row in batch})==1
        assert {row['arm'] for row in batch}==set(p['arms'])
        for position,row in enumerate(batch): positions[row['arm']][position]+=1
    assert all(set(count.values())=={23} and len(count)==6 for count in positions.values())
    report['controls'].append({'name':'complete_828_cells_and_all_six_arm_positions','passed':True})
    bad=dict(p,cases=827)
    # The parser, not this inventory helper, owns the immutable denominator.
    original=root/m.PROTOCOL; data=original.read_bytes()
    try:
        original.write_text(json.dumps(bad))
        try: m.protocol()
        except ValueError: pass
        else: raise AssertionError('changed denominator admitted')
    finally: original.write_bytes(data)
    report['controls'].append({'name':'changed_protocol_denominator_rejected','passed':True})
    layout={'record':'layout','schema':'hia.kernel-layout.phase0.v1','arena_allocated_before_dlopen':True,'validation_only':True,'mode':'copy','length':17,'gap':131136,'address_order':'src-high','arena_bytes':262144,'page_bytes':4096,'relative_offsets':[1,16],'arena_base':1048576,'lower_base':1052672,'upper_base':1183808,'source_base':1183808,'destination_base':1052672,'destination_minus_source':-131136,'source_mod64':0,'destination_mod64':0,'source_mod4096':64,'destination_mod4096':0}
    case={'mode':'copy','length':17,'gap':131136,'address_order':'src-high'}
    m.validate_untimed_layout(case,layout)
    for key,value in [('destination_minus_source',131136),('source_mod4096',0),('validation_only',False),('upper_base',1183744)]:
        try: m.validate_untimed_layout(case,dict(layout,**{key:value}))
        except ValueError: pass
        else: raise AssertionError('wrong actual layout admitted: '+key)
    report['controls'].append({'name':'wrong_layout_and_timing_receipt_rejected','passed':True})
    for row in report['files']:
        assert hashlib.sha256((root/row['path']).read_bytes()).hexdigest()==row['sha256']
    report.update(status='PASS',prospective_cases=828,prospective_samples=17388,performance_samples_executed=0)
except BaseException as error: report.update(status='FAIL',error={'type':type(error).__name__,'message':str(error)})
finally:
    report['elapsed_seconds']=time.monotonic()-started
    target=pathlib.Path(cfg['report'])
    with target.open('x') as stream: stream.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report['status']=='PASS' else 1)
