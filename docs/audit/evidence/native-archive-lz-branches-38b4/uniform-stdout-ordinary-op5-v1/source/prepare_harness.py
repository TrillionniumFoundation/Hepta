"""Freeze one ordinary positive op5 component observation without executing it."""
from pathlib import Path
import ast,difflib,hashlib,json,os
HERE=Path(__file__).resolve().parent
BASE=HERE.parent.parent/'journal-pair'
BUILD=HERE.parent/'normal-build'

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def jb(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def write(name,raw,mode=0o600):
    p=HERE/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    os.chmod(p,mode);assert p.read_bytes()==raw
    return pin(raw)

def replace(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after,1)

def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}

def main():
    assert not (HERE/'attempt001').exists()
    original=(BASE/'phase.py').read_text();assert pin(original.encode())['git_blob']=='201cac45acf20c1418423628a2acd4d2f6fa9c4a'
    retained_main=functions(original)['main']
    run_changes=[
        ('def run_driver(label,image,plan,sample,fast,cold,deadline,output,result):','def run_driver(label,image,plan,target,packet,fast,cold,deadline,output,result):'),
        ('historical_descendant_inventory_complete=False,plan=pin(plan),sample=pin(sample),plan_nodes=258,\n        target_execution_operations=0,installed_entry_executed=False)',
         'historical_descendant_inventory_complete=False,plan=pin(plan),target=pin(target),packet=pin(packet),plan_nodes=67,\n        target_execution_operations_planned=32,per_target_seconds=20,installed_entry_executed=False)'),
        ("for alias,raw in (('fast',fast),('cold',cold),('sample',sample)):","for alias,raw in (('fast',fast),('cold',cold),('target',target),('request',packet)):"),
        ("words=[int.from_bytes(b'HIAQDR01','little'),os.getpid(),deadline,directory,imports[0][1],imports[1][1],plan_fd,journal_fd,3,len(plan),258]",
         "words=[int.from_bytes(b'HIAQDR01','little'),os.getpid(),deadline,directory,imports[0][1],imports[1][1],plan_fd,journal_fd,4,len(plan),67]"),
        ('assert len(request)==704','assert len(request)==896'),
        ("        save_json(folder/'CALL_STARTED.json',row)","        row['inherited_fd_values']=list(fds)\n        save_json(folder/'CALL_STARTED.json',row)"),
        ('            native_started=time.monotonic_ns()','            native_started=time.monotonic_ns();row["native_started_ns"]=native_started'),
        ("            row['native_elapsed_ns']=time.monotonic_ns()-native_started", "            row['native_finished_ns']=time.monotonic_ns()\n            row['native_elapsed_ns']=row['native_finished_ns']-native_started"),
        ("tuple([int.from_bytes(b'HIAQOK01','little'),258,len(plan),len(physical)])", "tuple([int.from_bytes(b'HIAQOK01','little'),67,len(plan),len(physical)])")]
    phase=original
    for before,after in run_changes:phase=replace(phase,before,after)
    new_main='''def main():
    if len(sys.argv)!=4:raise ValueError('complete parent bindings required')
    output=Path(sys.argv[1]);owner_request=Path(sys.argv[3]);raw,_=capture(HERE/'INPUTS.json')
    if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise ValueError('parent-bound full config differs')
    config=json.loads(raw)
    if (config['native_calls'],config['qualification_seconds'],config['cleanup_seconds'],config['nodes'],config['repetitions'],config['per_target_seconds'])!=(6,180,3,67,32,20):raise ValueError('ordinary positive component scope differs')
    output.mkdir(mode=0o700);(output/'calls').mkdir(mode=0o700)
    paths=[HERE/'INPUTS.json',owner_request]+[HERE/n for n in config['sources']]
    inputs={k:Path(v['path']) for k,v in config['inputs'].items()};paths.extend(inputs.values())
    before=snapshot_paths(paths);save_json(output/'INPUTS_BEFORE.json',before)
    result=dict(schema='hepta.private-uniform-stdout.ordinary-op5-phase.v1',status='STARTED',source_head=config['source_head'],calls=[],pairs=[],
        inputs_before=before,normal_target_calls_planned=192,normal_target_calls_verified=0,installed_entry_executed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,executed_python_code_attested=False)
    error=None;started=time.monotonic_ns()
    try:
        if before['errors']:raise ValueError('complete finite component input capture failed')
        for name,p in config['sources'].items():
            data,_=capture(HERE/name);require_pin(data,p)
        data={}
        for name,p in inputs.items():data[name],_=capture(p);require_pin(data[name],config['inputs'][name])
        request_raw,_=capture(owner_request);request=json.loads(request_raw)
        expected_command=[sys.executable,'-I','-S','-B',str(HERE/'phase_entry.py'),str(output),sys.argv[2],str(owner_request)]
        if request['command']!=expected_command or request['cwd']!=str(HERE) or request['qualification_seconds']!=180 or request['cleanup_seconds']!=3 or request['deadline_ns']-request['started_ns']!=180_000_000_000:
            raise ValueError('actual original owner request differs')
        if request['implementation_sha256']!=config['sources']['process_owner.py']['sha256'] or owner_request!=output.parent/'owner.json.request.json':raise ValueError('owner source/path differs')
        deadline=request['deadline_ns'];result['actual_owner_request']=pin(request_raw);result['actual_owner_deadline_ns']=deadline
        prep=json.loads(data['prepared']);build=json.loads(data['build_phase']);outer=json.loads(data['build_outer']);readback=json.loads(data['build_readback'])
        roots=json.loads(data['root_provenance']);controls=json.loads(data['result_relation_controls'])
        if (prep['status']!='ACTUAL_NORMAL_OP5_DATA_PREPARATION_PASS' or not prep['passed'] or prep['native_calls']!=0
                or prep['source_head']!=config['source_head'] or (prep['nodes'],prep['target_execution_operations'],prep['repetitions'])!=(67,32,32)
                or not prep['all_first_300_header_and_input_bytes_verified'] or not prep['original_imported_images_full_bytes_equal_actual_base']):raise ValueError('actual original op5 input provenance differs')
        for name,row in prep['outputs'].items():
            body,_=capture(HERE/name);require_pin(body,row)
        if not roots['passed'] or roots['native_calls']!=0 or roots['source_head']!=config['source_head']:raise ValueError('actual normal root provenance differs')
        for name in ('fast','cold'):require_pin(data[name],roots['outputs']['inputs/'+name+'.elf'])
        if (controls['status']!='DATA_RELATION_CONTROLS_PASS' or controls['native_calls']!=0 or controls['positive_controls']!=6
                or controls['mutation_rejections']!=36 or not controls['synthetic_context'] or controls['relation']!=config['sources']['op5_journal_data.py']):raise ValueError('data relation controls differ')
        if build['status']!='NORMAL_DRIVER_COMPONENT_BUILD_PASS' or len(build['calls'])!=8 or not build['original_core_project_flat_packet_driver_full_bytes_equal'] or not build['complete_input_bytes_and_physical_identity_unchanged'] or build['driver_executed']:
            raise ValueError('actual ordinary normal build does not qualify its images')
        if outer['status']!='NORMAL_DRIVER_COMPONENT_BUILD_PASS' or not outer['complete_input_bytes_and_physical_identity_unchanged'] or outer['native_driver_execution']:
            raise ValueError('actual original normal build owner failed')
        if (readback['status']!='COMPLETE_ORIGINAL_READBACK_PASS' or readback['native_calls_observed']!=8 or readback['driver_calls']!=0
                or not readback['driver_outputs_remain_mode0600'] or readback['outer']!=pin(data['build_outer']) or readback['phase']!=pin(data['build_phase'])):
            raise ValueError('complete original normal build readback differs')
        if build['source_head']!=config['source_head'] or readback['source_head']!=config['source_head']:raise ValueError('normal source differs')
        for variant in ('original','candidate'):
            if pin(data[variant+'_driver'])!=build[variant]['driver'] or pin(data[variant+'_driver'])!=readback['serialization_and_products'][variant]['driver']:raise ValueError('actual normal driver producer image differs')
        import normal_plan,retained_decoder_reader as decoder
        from op5_journal_data import compare_journal
        p=normal_plan.Plan();image=p.imported('target');source=p.imported('request')
        for _ in range(32):r=p.run(image,source,seconds=20,shared=0,owned=False,argv=('child',));p.drop(r)
        p.drop(image,source)
        if p.pack()!=data['plan'] or p.live:raise ValueError('retained complete normal Plan class/bytes differ')
        expected_ops=[n['op'] for n in decoder.plan(data['plan'])]
        if set(expected_ops)!={1,5,11} or expected_ops.count(1)!=2 or expected_ops.count(5)!=32 or expected_ops.count(11)!=33:raise ValueError('ordinary positive plan operations differ')
        if [r['original_node_index'] for r in prep['records']]!=[28,78,299]:raise ValueError('selected actual original node inventory differs')
        for original in prep['records']:
            index=original['original_node_index'];packet=data['node'+str(index)+'_request'];golden=data['node'+str(index)+'_golden'];target=data['target_observer']
            if pin(packet)!=original['request'] or pin(golden)!=original['golden_result'] or pin(target)!=original['image'] or pin(data['compiler'])!=original['compiler']:raise ValueError('complete actual compiler request/result binding differs')
            frame=struct.unpack_from('<7Q',packet)
            if [str(x) for x in frame]!=original['frame_words'] or packet[56:56+frame[1]]!=data['compiler'] or pin(packet[56+frame[1]:])!=original['source']:raise ValueError('complete embedded actual compiler/source differs')
            if (frame[3],frame[4],frame[5],frame[6])!=(1048576,1048576,0,(1<<64)-1) or original['owned'] or original['shared']!=0 or original['per_target_seconds']!=20:raise ValueError('unchanged positive observer frame scope differs')
            pair=[]
            for variant in ('original','candidate'):
                label='%02d-node%d-%s'%(len(result['calls'])+1,index,variant)
                row=run_driver(label,inputs[variant+'_driver'],data['plan'],target,packet,data['fast'],data['cold'],deadline,output,result)
                physical,_=capture(output/'calls'/label/'evidence.hiaqj')
                comparison=compare_journal(physical,data['plan'],target,packet,golden,row,decoder)
                save_json(output/'calls'/label/'LOGICAL_COMPARISON.json',comparison)
                if (variant=='original' and comparison['largest_raw_chunk']>16384) or (variant=='candidate' and comparison['wide_chunks']==0):raise ValueError('actual original/narrow stdout domain was not observed')
                row['logical_comparison']=comparison;pair.append(row);result['normal_target_calls_verified']+=comparison['normal_op5_records']
                save_json(output/('AFTER_CALL_%02d.json'%len(result['calls'])),dict(calls_completed=len(result['calls']),normal_target_calls_verified=result['normal_target_calls_verified'],last_label=label,status='CALL_AND_COMPLETE_RESULT_RELATIONS_PASS'))
            if pair[0]['logical_comparison']['logical_bytes']!=pair[1]['logical_comparison']['logical_bytes']:raise ValueError('pair logical byte counts differ')
            result['pairs'].append(dict(original_node=index,request=pin(packet),golden_result=pin(golden),labels=[r['label'] for r in pair],
                every_static_byte_and_every_defined_dynamic_field_verified=True,raw_logical_stream_equality_claimed=False,
                original_native_ns=pair[0]['native_elapsed_ns'],candidate_native_ns=pair[1]['native_elapsed_ns'],original_physical_bytes=pair[0]['evidence.hiaqj']['bytes'],candidate_physical_bytes=pair[1]['evidence.hiaqj']['bytes'],
                original_compiler_elapsed_ns=sum(r['native_elapsed_ns'] for r in pair[0]['logical_comparison']['op5_rows']),candidate_compiler_elapsed_ns=sum(r['native_elapsed_ns'] for r in pair[1]['logical_comparison']['op5_rows']),
                original_child_elapsed_ns=sum(r['subprocess_elapsed_ns'] for r in pair[0]['logical_comparison']['op5_rows']),candidate_child_elapsed_ns=sum(r['subprocess_elapsed_ns'] for r in pair[1]['logical_comparison']['op5_rows']),
                candidate_exact_uniform_stdout_wide_chunks=pair[1]['logical_comparison']['wide_chunks'],
                measurement_scope='One fixed sequential component pair with 32 ordinary positive compiler calls per driver. Includes final sync and independent physical SHA reread; no statistical or whole cold speedup claim.'))
        if len(result['calls'])!=6 or len(result['pairs'])!=3 or result['normal_target_calls_verified']!=192:raise ValueError('complete ordinary positive call inventory differs')
        result['status']='ORDINARY_OP5_JOURNAL_PAIR_PASS'
    except BaseException as exc:
        error=exc;result['error']=error_record(exc);result['status']='FAIL'
    finally:
        after=snapshot_paths(paths);save_json(output/'INPUTS_AFTER.json',after);result['inputs_after']=after
        result['complete_frozen_input_bytes_and_physical_identity_unchanged']=before==after
        if before!=after:result['status']='FAIL'
        result['wall_ns']=time.monotonic_ns()-started;save_json(output/'RESULT.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','wall_ns','error')}))
    if error is not None:raise error
    if result['status']!='ORDINARY_OP5_JOURNAL_PAIR_PASS':raise RuntimeError('ordinary positive journal comparison failed')'''
    phase=replace(phase,retained_main,new_main)
    phase=replace(phase,'Six ordinary finite journal driver calls; compare every logical record byte.','Six ordinary positive op5 driver calls; compare full static bytes and protocol observations.')
    inverse=replace(phase,new_main,retained_main)
    inverse=replace(inverse,'Six ordinary positive op5 driver calls; compare full static bytes and protocol observations.','Six ordinary finite journal driver calls; compare every logical record byte.')
    for before,after in reversed(run_changes):inverse=replace(inverse,after,before)
    assert inverse==original
    oldf,newf=functions(original),functions(phase)
    assert all(oldf[n]==newf[n] for n in ('group_present','send_group','sealed'))
    oldrun=oldf['run_driver'];newrun=newf['run_driver'];token='    except BaseException as exc:\n        error=exc;row[\'error\']=error_record(exc)'
    assert oldrun[oldrun.index(token):]==newrun[newrun.index(token):]
    for name in ('phase_entry.py','process_owner.py','observation_io.py'):write(name,(BASE/name).read_bytes())
    oldob=(BASE/'observe.py').read_text();write('RETAINED_OBSERVER.py.txt',oldob.encode());write('RETAINED_PHASE.py.txt',original.encode())
    write('phase.py',phase.encode())
    for variant in ('original','candidate'):
        source=BUILD/'attempt001/phase'/(variant+'-driver.elf')
        assert source.stat().st_mode&0o777==0o600
        write('inputs/'+variant+'-driver.elf',source.read_bytes(),0o500)
    inputs={
        'prepared':HERE/'PREPARED_INPUTS.json','plan':HERE/'plan.hiacases','result_relation_controls':HERE/'RESULT_RELATION_CONTROLS.json',
        'build_outer':BUILD/'attempt001/RESULT.json','build_phase':BUILD/'attempt001/phase/RESULT.json','build_readback':BUILD/'NORMAL_BUILD_READBACK.json',
        'root_provenance':BASE/'PREPARED_INPUTS.json','fast':BASE/'inputs/fast.elf','cold':BASE/'inputs/cold.elf',
        'original_driver':HERE/'inputs/original-driver.elf','candidate_driver':HERE/'inputs/candidate-driver.elf',
        'target_observer':HERE/'inputs/observer.elf','compiler':HERE/'inputs/compiler.flat'}
    for index in (28,78,299):
        inputs['node'+str(index)+'_request']=HERE/f'inputs/node{index}-request.bin'
        inputs['node'+str(index)+'_golden']=HERE/f'inputs/node{index}-golden-result.bin'
    sources=('phase.py','phase_entry.py','process_owner.py','observation_io.py','normal_plan.py','retained_decoder_reader.py','common.py','op5_journal_data.py')
    cfg=dict(schema='hepta.private-uniform-stdout.ordinary-op5-inputs.v1',source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',source_tree='d505ded60ec6f80c10c2bd14a02e9a897db3c640',
        native_calls=6,nodes=67,repetitions=32,normal_target_calls=192,per_target_seconds=20,qualification_seconds=180,cleanup_seconds=3,
        installed_entry_execution=False,whole_cold_qualification=False,scope='Three exact prior successful ordinary HIAOBS02 requests. Full static result bytes and every defined dynamic protocol field are checked; 32 calls per fixed driver plan share the original owner deadline.',
        sources={n:pin((HERE/n).read_bytes()) for n in sources},inputs={n:dict(path=str(p),**pin(p.read_bytes())) for n,p in inputs.items()})
    cfgraw=jb(cfg);write('INPUTS.json',cfgraw)
    assign=next(n for n in ast.parse(oldob).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INPUT_PIN' for t in n.targets))
    oldpin=ast.get_source_segment(oldob,assign);newpin='INPUT_PIN='+repr(pin(cfgraw));observer=replace(oldob,oldpin,newpin)
    obchanges=[('hepta.private-wide-chunks.positive-journal-observation.v1','hepta.private-uniform-stdout.ordinary-op5-observation.v1'),
        ('target_programs_executed=False','normal_target_calls_planned=192'),('FINITE_JOURNAL_PAIR_PASS','ORDINARY_OP5_JOURNAL_PAIR_PASS')]
    for before,after in obchanges:
        assert before in observer;observer=observer.replace(before,after)
    obinverse=observer
    for before,after in reversed(obchanges):obinverse=obinverse.replace(after,before)
    assert replace(obinverse,newpin,oldpin)==oldob
    write('observe.py',observer.encode())
    write('SOURCE.diff',''.join(difflib.unified_diff(original.splitlines(True),phase.splitlines(True),fromfile='retained-generic-phase.py',tofile='ordinary-positive-op5-phase.py')).encode())
    write('OBSERVER.diff',''.join(difflib.unified_diff(oldob.splitlines(True),observer.splitlines(True),fromfile='retained-generic-observer.py',tofile='ordinary-positive-op5-observer.py')).encode())
    for name in ('process_owner.py','observation_io.py','phase_entry.py'):assert (HERE/name).read_bytes()==(BASE/name).read_bytes()
    report=dict(schema='hepta.uniform-stdout-ordinary-op5-static-review.v1',status='STATIC_PREPARATION_ONLY',product_calls=0,attempt_created=False,
        complete_phase_inverse=True,complete_observer_inverse=True,whole_functions_original_bytes=['group_present','send_group','sealed'],run_driver_except_finally_original_bytes=True,
        original_owner_full_bytes_unchanged=True,io_full_bytes_unchanged=True,phase_entry_full_bytes_unchanged=True,
        input_count=len(inputs),input_bytes=sum(v['bytes'] for v in cfg['inputs'].values()),native_driver_calls_planned=6,ordinary_positive_target_calls_planned=192,
        target_seconds=20,qualification_seconds=180,cleanup_seconds=3,same_single_owner_deadline=True,normal_plan_nodes=67,
        source_head=cfg['source_head'],no_installed_entry=True,no_negative_or_fault_target_requests=True,old_generic_pair_qualification_transferred=False,
        full_static_bytes_and_explicit_dynamic_protocol_validation=True,whole_cold_qualification=False,statistical_speedup_claimed=False,
        files={n:pin((HERE/n).read_bytes()) for n in ('phase.py','observe.py','INPUTS.json','SOURCE.diff','OBSERVER.diff','op5_journal_data.py','RESULT_RELATION_CONTROLS.json')},
        original_phase=pin(original.encode()),original_observer=pin(oldob.encode()),sources=cfg['sources'])
    write('STATIC.json',jb(report))
    print(json.dumps(dict(status=report['status'],files=report['files'],static=pin((HERE/'STATIC.json').read_bytes()),inputs=report['input_count'],input_bytes=report['input_bytes'])))

if __name__=='__main__':main()
