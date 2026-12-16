"""Prepare the retained six positive calls with the actual frame normal8 images."""
from pathlib import Path
import ast,difflib,hashlib,json,os,stat,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
RETAINED=HERE/'retained'
BUILD=ROOT/'normal-build'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def jb(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def write(name,raw,mode=0o400):
    path=HERE/name;path.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
    with path.open('xb') as stream:stream.write(raw)
    os.chmod(path,mode)
    assert path.read_bytes()==raw
    return {'path':str(path),**pin(raw),'mode':mode}
def snapshot(path):
    s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    raw=path.read_bytes()
    return {'pin':pin(raw),'physical':[getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')]}
def replace(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b,1)
def functions(text):
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}

def main():
    os.umask(0o077);assert not (HERE/'attempt001').exists()
    raw=(RETAINED/'ORIGINALS.zip').read_bytes()
    assert pin(raw)['git_blob']=='8e0a361a519451ad4ca3df34267ae5b1edb9957c' and len(raw)==884595
    oldcfg=json.loads((RETAINED/'INPUTS.json').read_bytes())
    outputs={}
    with zipfile.ZipFile(RETAINED/'ORIGINALS.zip') as z:
        oldprep_raw=z.read('PREPARED_INPUTS.json');oldprep=json.loads(oldprep_raw)
        assert oldprep['passed'] and oldprep['nodes']==258 and oldprep['target_execution_operations']==0
        assert oldprep['source_head']==oldcfg['source_head']=='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'
        for name in ('normal_plan.py','finite_journal_data.py','common.py','retained_decoder_reader.py',
                     'phase_entry.py','process_owner.py','observation_io.py'):
            data=z.read(name)
            assert pin(data)==oldcfg['sources'][name]
            outputs[name]=write(name,data)
        keep=['cold','fast','original_signed_plan','plan','plan_description','sample_hia','sample_policy','sample_result']
        for key in keep:
            row=oldcfg['inputs'][key]
            member='inputs/'+Path(row['path']).name
            data=z.read(member);assert pin(data)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            assert pin(data)=={k:oldprep['outputs'][member][k] for k in ('bytes','sha256','git_blob')}
            outputs[member]=write(member,data)
    current={
      'inputs/BUILD_PHASE.json':BUILD/'attempt001/phase/RESULT.json',
      'inputs/BUILD_OUTER.json':BUILD/'attempt001/RESULT.json',
      'inputs/BUILD_READBACK.json':BUILD/'originals-readback-001/READBACK.json',
      'inputs/original-driver.elf':BUILD/'attempt001/phase/original-driver.elf',
      'inputs/candidate-driver.elf':BUILD/'attempt001/phase/candidate-driver.elf',
    }
    before={str(p):snapshot(p) for p in current.values()}
    for name,path in current.items():outputs[name]=write(name,path.read_bytes(),0o500 if name.endswith('-driver.elf') else 0o400)
    build=json.loads((HERE/'inputs/BUILD_PHASE.json').read_bytes())
    for variant in ('original','candidate'):assert pin((HERE/'inputs'/(variant+'-driver.elf')).read_bytes())==build[variant]['driver']
    assert build['status']=='NORMAL_DRIVER_COMPONENT_BUILD_PASS' and len(build['calls'])==8
    normal=(HERE/'normal_plan.py').read_text()
    tree=ast.parse(normal);cls=ast.get_source_segment(normal,next(n for n in tree.body if isinstance(n,ast.ClassDef)))
    assert pin(cls.encode())==oldprep['normal_plan_class_source']
    # Only the already reviewed Plan class is evaluated as data serialization.
    ns={};exec(compile(normal,'retained-normal-Plan-class','exec'),ns)
    p=ns['Plan']();initial=p.imported('sample')
    for _ in range(128):
        handle=p.slice(initial);p.drop(handle)
    p.drop(initial)
    assert not p.live and p.pack()==(HERE/'inputs/finite.hiacases').read_bytes()
    assert p.describe()==json.loads((HERE/'inputs/finite-plan.json').read_bytes())
    after={str(p):snapshot(p) for p in current.values()};assert before==after
    prep={
      'schema':'hepta.frame-workspace.actual-finite-inputs.v1','passed':True,'native_calls':0,
      'source_head':oldcfg['source_head'],'nodes':258,'repetitions':128,'target_execution_operations':0,
      'outputs':outputs,'result_sample_origin':oldprep['result_sample_origin'],
      'retained_preparation_record':pin(oldprep_raw),'retained_original_capsule':pin(raw),
      'normal_plan_class_source':pin(cls.encode()),'complete_plan_and_description_bytes_retained':True,
      'original_source_files_recovered_as_new_physical_files':True,'old_inode_continuity_claimed':False,
      'actual_new_build_inputs_before':before,'actual_new_build_inputs_after':after,
      'actual_new_build_inputs_bytes_and_physical_identity_unchanged':True,
      'scope':'retained 258-node import/slice/drop plan with actual old and frame-candidate build images',
      'positive_native_domain':'view index 0, frame count 1/header size 0, nonzero copying; no op5, no installed entry',
      'all_guard_and_arbitrary_budget_domains_qualified':False
    }
    write('PREPARED_INPUTS.json',jb(prep))
    old=(RETAINED/'phase.py').read_text()
    changes=[
      ('hepta.private-wide-chunks.positive-journal-phase.v1','hepta.private-frame-workspace.positive-journal-phase.v1'),
      ("inputs_before=before,target_programs_executed=False,installed_entry_executed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,executed_python_code_attested=False)",
       "inputs_before=before,target_programs_executed=False,installed_entry_executed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,executed_python_code_attested=False,budget_equivalence_claimed=False)"),
      ("if readback['status']!='COMPLETE_ORIGINAL_READBACK_PASS' or readback['actual_native_calls']!=8 or readback['native_driver_calls']!=0 or not readback['driver_outputs_inert_mode600']:",
       "if readback['status']!='COMPLETE_NORMAL8_ORIGINALS_READBACK_PASS' or readback['original_observed_native_calls']!=8 or readback['native_calls_in_reader']!=0 or not readback['driver_outputs_remain_mode_0600_unexecuted']:")
    ]
    phase=old
    for a,b in changes:phase=replace(phase,a,b)
    inverse=phase
    for a,b in reversed(changes):inverse=replace(inverse,b,a)
    assert inverse==old
    of,nf=functions(old),functions(phase)
    unchanged=[n for n in of if of[n]==nf[n]]
    assert unchanged==['group_present','send_group','sealed','run_driver']
    tail="    except BaseException as exc:\n        error=exc;result['error']=error_record(exc);result['status']='FAIL'\n"
    assert phase[phase.index(tail):]==old[old.index(tail):]
    execution="        import normal_plan,retained_decoder_reader as decoder\n"
    assert phase[phase.index(execution):]==old[old.index(execution):]
    cfg=json.loads(json.dumps(oldcfg))
    cfg['schema']='hepta.private-frame-workspace.positive-journal-inputs.v1'
    cfg['budget_equivalence_claimed']=False
    for key,row in cfg['inputs'].items():
        path=HERE/('PREPARED_INPUTS.json' if key=='prepared' else 'inputs/'+Path(row['path']).name)
        cfg['inputs'][key]={'path':str(path),**pin(path.read_bytes())}
    cfg['sources']['phase.py']=pin(phase.encode())
    cfgraw=jb(cfg)
    oldob=(RETAINED/'observe.py').read_text()
    node=next(n for n in ast.parse(oldob).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INPUT_PIN' for t in n.targets))
    oldpin=ast.get_source_segment(oldob,node);newpin='INPUT_PIN='+repr(pin(cfgraw))
    ob=replace(oldob,oldpin,newpin)
    ob=replace(ob,'hepta.private-wide-chunks.positive-journal-observation.v1','hepta.private-frame-workspace.positive-journal-observation.v1')
    assert replace(replace(ob,newpin,oldpin),'hepta.private-frame-workspace.positive-journal-observation.v1','hepta.private-wide-chunks.positive-journal-observation.v1')==oldob
    files={}
    for name,data in [('phase.py',phase.encode()),('observe.py',ob.encode()),('INPUTS.json',cfgraw),
      ('PHASE.diff',''.join(difflib.unified_diff(old.splitlines(True),phase.splitlines(True),fromfile='retained-finite-phase.py',tofile='frame-finite-phase.py')).encode()),
      ('OBSERVER.diff',''.join(difflib.unified_diff(oldob.splitlines(True),ob.splitlines(True),fromfile='retained-finite-observer.py',tofile='frame-finite-observer.py')).encode()),
      ('INPUTS.diff',''.join(difflib.unified_diff((RETAINED/'INPUTS.json').read_text().splitlines(True),cfgraw.decode().splitlines(True),fromfile='retained-finite-INPUTS.json',tofile='frame-finite-INPUTS.json')).encode()),
      ('TRANSFORMATIONS.json',jb([{'before':a,'after':b} for a,b in changes]))]:
        files[name]=write(name,data)
    report={
      'schema':'hepta.frame-finite-positive-static.v1','status':'STATIC_PREPARATION_ONLY',
      'native_calls':0,'driver_calls_planned':6,'attempt_created':False,'shared_owner_seconds':180,'cleanup_seconds':3,
      'full_functions_original_bytes':unchanged,'complete_phase_inverse_exact':True,
      'complete_observer_inverse_exact':True,'execution_and_exception_finally_tail_full_bytes_original':True,
      'plan_class_comparator_decoder_and_owner_all_original_bytes':True,
      'retained_plan_nodes':258,'target_execution_operations':0,'installed_entry_execution':False,
      'ordinary_scope':'same three immutable samples and complete258-node import/slice/drop plan; only new actual driver candidate/build bindings',
      'positive_native_domain':prep['positive_native_domain'],
      'budget_equivalence_claimed':False,'whole_cold_qualified':False,'statistical_speedup_claimed':False,
      'input_count':len(cfg['inputs']),'input_total_bytes':sum(v['bytes'] for v in cfg['inputs'].values()),
      'sources':cfg['sources'],'files':files}
    write('STATIC_BINDING.json',jb(report))
    print(json.dumps({'status':report['status'],'input_count':report['input_count'],'bytes':report['input_total_bytes'],'files':files}))
if __name__=='__main__':main()
