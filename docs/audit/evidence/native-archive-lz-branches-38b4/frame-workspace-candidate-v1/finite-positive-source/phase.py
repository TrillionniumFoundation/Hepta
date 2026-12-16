"""Six ordinary finite journal driver calls; compare every logical record byte."""
from pathlib import Path
import fcntl,hashlib,json,os,signal,struct,subprocess,sys,time
from observation_io import capture,error_record,pin,require_pin,save_json,save_raw,snapshot_paths
HERE=Path(__file__).resolve().parent

def group_present(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def send_group(pid, sig):
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass

def sealed(name,raw):
    fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
    try:
        at=0
        while at<len(raw):
            count=os.write(fd,raw[at:]);assert count>0;at+=count
        assert os.fstat(fd).st_size==len(raw)
        os.lseek(fd,0,os.SEEK_SET);fcntl.fcntl(fd,1033,15)
        assert fcntl.fcntl(fd,1034)==15
        return fd
    except BaseException:
        os.close(fd);raise

def run_driver(label,image,plan,sample,fast,cold,deadline,output,result):
    folder=output/'calls'/label;folder.mkdir(mode=0o700)
    fds=[];proc=None;error=None;started=time.monotonic_ns()
    image_raw,image_before=capture(image)
    if not image_raw.startswith(b'\x7fELF') or image_before['mode']!=0o500:raise ValueError('fixed normal driver image differs')
    row=dict(label=label,image_path=str(image),image_before=image_before,argv=[str(image)],global_deadline_ns=deadline,
        qualification_seconds=180,cleanup_seconds=3,timed_out=False,returncode=None,root_reaped=False,
        historical_descendant_inventory_complete=False,plan=pin(plan),sample=pin(sample),plan_nodes=258,
        target_execution_operations=0,installed_entry_executed=False)
    result['calls'].append(row)
    try:
        directory=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC);fds.append(directory)
        imports=[]
        for alias,raw in (('fast',fast),('cold',cold),('sample',sample)):
            fd=sealed(alias,raw);fds.append(fd);imports.append((alias,fd,raw))
        plan_fd=sealed('plan',plan);fds.append(plan_fd)
        journal=folder/'evidence.hiaqj';journal_fd=os.open(journal,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_CLOEXEC,0o600);fds.append(journal_fd)
        words=[int.from_bytes(b'HIAQDR01','little'),os.getpid(),deadline,directory,imports[0][1],imports[1][1],plan_fd,journal_fd,3,len(plan),258]
        request=struct.pack('<11Q',*words)+hashlib.sha256(plan).digest()+bytes(8)
        for alias,fd,raw in imports:
            request+=struct.pack('<4Q',fd,len(raw),len(alias),0)+hashlib.sha256(raw).digest()+alias.encode('ascii').ljust(128,b'\0')
        assert len(request)==704
        save_raw(folder/'stdin.bin',request)
        request_fd=sealed('request',request);fds.append(request_fd)
        row['request']=pin(request);row['request_words']=words
        row['imports']=[dict(alias=a,fd=fd,source=pin(raw),seals=fcntl.fcntl(fd,1034)) for a,fd,raw in imports]
        save_json(folder/'CALL_STARTED.json',row)
        remaining=(deadline-time.monotonic_ns())/1e9
        if not 0<remaining<=180:raise TimeoutError('shared original owner deadline already exhausted')
        with (folder/'stdout.bin').open('xb') as out,(folder/'stderr.bin').open('xb') as err:
            native_started=time.monotonic_ns()
            proc=subprocess.Popen([str(image)],stdin=request_fd,stdout=out,stderr=err,cwd=folder,
                pass_fds=tuple(fds),close_fds=True,start_new_session=True,env={'PATH':'','LANG':'C','LC_ALL':'C'})
            row['pid']=proc.pid
            try:
                proc.wait(timeout=max(0.001,(deadline-time.monotonic_ns())/1e9))
            except subprocess.TimeoutExpired:
                row['timed_out']=True;send_group(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    send_group(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
            row['native_elapsed_ns']=time.monotonic_ns()-native_started
            row['returncode']=proc.returncode;row['root_reaped']=proc.returncode is not None
            row['group_present_after_wait']=group_present(proc.pid)
            if row['group_present_after_wait']:raise RuntimeError('unexpected remaining ordinary driver group')
            if row['timed_out'] or proc.returncode!=0:raise RuntimeError('ordinary finite driver call failed')
        stdout,_=capture(folder/'stdout.bin');stderr,_=capture(folder/'stderr.bin');physical,physical_state=capture(journal)
        if stderr or len(stdout)!=64 or stdout[:8]!=b'HIAQOK01':raise ValueError('complete normal receipt differs')
        if struct.unpack_from('<4Q',stdout)!=tuple([int.from_bytes(b'HIAQOK01','little'),258,len(plan),len(physical)]):raise ValueError('normal receipt complete header differs')
        if stdout[32:]!=hashlib.sha256(physical).digest():raise ValueError('independent complete physical journal SHA differs')
        if physical_state['mode']!=0o600:raise ValueError('ordinary journal mode differs')
        row['complete_receipt_header_and_physical_sha_checked']=True
    except BaseException as exc:
        error=exc;row['error']=error_record(exc)
    finally:
        errors={}
        if proc is not None:
            try:
                if proc.poll() is None:send_group(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
                row['returncode']=proc.returncode;row['root_reaped']=proc.returncode is not None
                row['group_present_after_cleanup']=group_present(proc.pid)
                if row['group_present_after_cleanup']:
                    send_group(proc.pid,signal.SIGKILL);raise RuntimeError('ordinary driver group remained')
            except BaseException as exc:errors['cleanup']=error_record(exc)
        for fd in reversed(fds):
            try:os.close(fd)
            except BaseException as exc:errors['fd_'+str(fd)]=error_record(exc)
        for name in ('stdin.bin','stdout.bin','stderr.bin','evidence.hiaqj'):
            try:
                raw,observed=capture(folder/name);row[name]=pin(raw);row[name+'_observed']=observed
            except BaseException as exc:errors[name]=error_record(exc)
        try:
            _,after=capture(image);row['image_after']=after;row['image_unchanged']=after==image_before
            if after!=image_before:raise ValueError('fixed driver image changed')
        except BaseException as exc:errors['image']=error_record(exc)
        row['observation_errors']=errors;row['wall_ns']=time.monotonic_ns()-started;save_json(folder/'RESULT.json',row)
    if error is not None:raise error
    if row['observation_errors'] or not row.get('image_unchanged'):raise RuntimeError('ordinary finite call observation failed')
    return row

def main():
    if len(sys.argv)!=4:raise ValueError('complete parent bindings required')
    output=Path(sys.argv[1]);owner_request=Path(sys.argv[3]);raw,_=capture(HERE/'INPUTS.json')
    if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise ValueError('parent-bound full config differs')
    config=json.loads(raw)
    if (config['native_calls'],config['qualification_seconds'],config['cleanup_seconds'],config['nodes'],config['repetitions'])!=(6,180,3,258,128):raise ValueError('finite component scope differs')
    output.mkdir(mode=0o700);(output/'calls').mkdir(mode=0o700)
    paths=[HERE/'INPUTS.json',owner_request]+[HERE/n for n in config['sources']]
    inputs={k:Path(v['path']) for k,v in config['inputs'].items()};paths.extend(inputs.values())
    before=snapshot_paths(paths);save_json(output/'INPUTS_BEFORE.json',before)
    result=dict(schema='hepta.private-frame-workspace.positive-journal-phase.v1',status='STARTED',source_head=config['source_head'],calls=[],pairs=[],
        inputs_before=before,target_programs_executed=False,installed_entry_executed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,executed_python_code_attested=False,budget_equivalence_claimed=False)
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
        if not prep['passed'] or prep['native_calls']!=0 or prep['source_head']!=config['source_head'] or prep['nodes']!=258 or prep['target_execution_operations']!=0:raise ValueError('actual prepared data provenance differs')
        for name,row in prep['outputs'].items():
            p=HERE/name;body,_=capture(p);require_pin(body,row)
        if build['status']!='NORMAL_DRIVER_COMPONENT_BUILD_PASS' or len(build['calls'])!=8 or not build['original_core_project_flat_packet_driver_full_bytes_equal'] or not build['complete_input_bytes_and_physical_identity_unchanged'] or build['driver_executed']:
            raise ValueError('actual ordinary normal build does not qualify its images')
        if outer['status']!='NORMAL_DRIVER_COMPONENT_BUILD_PASS' or not outer['complete_input_bytes_and_physical_identity_unchanged'] or outer['native_driver_execution']:
            raise ValueError('actual original normal build owner failed')
        if readback['status']!='COMPLETE_NORMAL8_ORIGINALS_READBACK_PASS' or readback['original_observed_native_calls']!=8 or readback['native_calls_in_reader']!=0 or not readback['driver_outputs_remain_mode_0600_unexecuted']:
            raise ValueError('complete original normal build readback differs')
        if build['source_head']!=config['source_head'] or readback['source_head']!=config['source_head']:raise ValueError('normal source differs')
        for variant in ('original','candidate'):
            if pin(data[variant+'_driver'])!=build[variant]['driver']:raise ValueError('actual normal driver producer image differs')
        import normal_plan,retained_decoder_reader as decoder
        from finite_journal_data import compare_journal
        p=normal_plan.Plan();initial=p.imported('sample')
        for _ in range(128):handle=p.slice(initial);p.drop(handle)
        p.drop(initial)
        if p.pack()!=data['plan'] or p.live:raise ValueError('retained complete normal Plan class/bytes differ')
        expected_ops=[n['op'] for n in decoder.plan(data['plan'])]
        if set(expected_ops)!={1,3,11} or expected_ops.count(1)!=1 or expected_ops.count(3)!=128 or expected_ops.count(11)!=129:raise ValueError('finite normal plan operations differ')
        for group in ('policy','hia','result'):
            sample=data['sample_'+group];pair=[]
            for variant in ('original','candidate'):
                label='%02d-%s-%s'%(len(result['calls'])+1,group,variant)
                row=run_driver(label,inputs[variant+'_driver'],data['plan'],sample,data['fast'],data['cold'],deadline,output,result)
                physical,_=capture(output/'calls'/label/'evidence.hiaqj')
                comparison=compare_journal(physical,data['plan'],sample,decoder)
                save_json(output/'calls'/label/'LOGICAL_COMPARISON.json',comparison)
                row['logical_comparison']=comparison;pair.append(row)
                save_json(output/('AFTER_CALL_%02d.json'%len(result['calls'])),dict(calls_completed=len(result['calls']),last_label=label,status='CALL_AND_COMPLETE_LOGICAL_COMPARISON_PASS'))
            if pair[0]['logical_comparison']['logical_bytes']!=pair[1]['logical_comparison']['logical_bytes'] or pair[0]['logical_comparison']['logical_sha256']!=pair[1]['logical_comparison']['logical_sha256']:raise ValueError('pair full logical streams differ')
            result['pairs'].append(dict(sample=group,sample_pin=pin(sample),labels=[r['label'] for r in pair],complete_logical_records_byte_equal=True,
                original_native_ns=pair[0]['native_elapsed_ns'],candidate_native_ns=pair[1]['native_elapsed_ns'],original_physical_bytes=pair[0]['evidence.hiaqj']['bytes'],candidate_physical_bytes=pair[1]['evidence.hiaqj']['bytes'],
                measurement_scope='One sequential component pair; includes driver final sync and independent physical SHA reread, with no full cold or statistical speedup claim.'))
        if len(result['calls'])!=6 or len(result['pairs'])!=3:raise ValueError('complete finite call inventory differs')
        result['status']='FINITE_JOURNAL_PAIR_PASS'
    except BaseException as exc:
        error=exc;result['error']=error_record(exc);result['status']='FAIL'
    finally:
        after=snapshot_paths(paths);save_json(output/'INPUTS_AFTER.json',after);result['inputs_after']=after
        result['complete_frozen_input_bytes_and_physical_identity_unchanged']=before==after
        if before!=after:result['status']='FAIL'
        result['wall_ns']=time.monotonic_ns()-started;save_json(output/'RESULT.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','wall_ns','error')}))
    if error is not None:raise error
    if result['status']!='FINITE_JOURNAL_PAIR_PASS':raise RuntimeError('finite normal journal comparison failed')

if __name__=='__main__':main()
