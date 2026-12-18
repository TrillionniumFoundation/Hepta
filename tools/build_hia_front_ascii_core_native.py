"""Build a source-bound Core ASCII scalar candidate from the actual 59+16-call predecessor.

All parent producers and original sources are admitted and retained. Sixteen
new actual entries compile the complete candidate, re-pack its whole frontend,
and compile four complete-function probes. Original 20/10/3 native limits and
256 MiB/8 MiB child limits remain unchanged. This grants no cold qualification.
"""
from __future__ import annotations
import argparse,copy,json,os,resource,signal,struct,time,traceback
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import hia_front_ascii_core as profile
from tools import build_hia_front_ascii_scalar_native as predecessor
from tools.build_hia_front_bulk_strings_native import ActualSeeds,write_new,save,ROOT
from tools.observe_hia_current_front_inline_work import Captures,pin
from tools.generate_hia_worker_config_json import document

WORK,CLEANUP,CALL=240,3,20
SOURCES=('tools/hia_front_ascii_core.py','tools/test_hia_front_ascii_core.py',
         'tools/build_hia_front_ascii_core_native.py','tools/qualify_hia_front_ascii_core_native.py',
         'tools/observe_hia_front_ascii_core_work.py')

def harness(value,role):
    assert role in ('decode','scan')
    if role=='decode':
        body='''def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    selected(s,o,w)
    return 0
def selected(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    return 0
'''
        target='f30'
    else:
        body='''def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    value = selected(s,w)
    if value == 0:
        return 0
    if value == 1:
        return 1
    return 4294967293
def selected(s:readbuf,w:mutbuf) -> u64:
    return 0
'''
        target='f35'
    probe=json.loads(assemble_program(render_assembly(document(body,'private_ascii_probe'))).canonical_bytes)
    fn=probe['functions'][0];found=0
    for block in fn['blocks']:
        for op in block['ops']:
            if op['op']=='call':
                assert op['attrs']=={'function':'f1'};op['attrs']={'function':target};found+=1
    assert found==1
    result=copy.deepcopy(value);old=result['functions'][0]
    assert all(fn[k]==old[k] for k in ('params','returns','effects','entry'))
    result['functions'][0]=fn;raw=render_assembly(result).encode()
    assert json.loads(assemble_program(raw).canonical_bytes)==result
    return raw

def build(parent,output):
    parent=Path(parent).resolve(strict=True);output=Path(output).absolute()
    output.mkdir(mode=0o700,exist_ok=False);products=output/'products';products.mkdir(mode=0o700)
    captures=Captures();seeds=None;began=time.monotonic_ns();primary=None
    report={'schema':'hepta.hia.core-ascii-scalar.native-build.v1','passed':False,'native_calls':0,
            'inherited_actual_parent_calls':75,'work_seconds':WORK,'cleanup_seconds':CLEANUP,
            'whole_cold_qualified':False,'products':{}}
    def deadline(signum,frame):raise TimeoutError('fixed source-bound ASCII component budget/termination')
    previous_alarm=signal.signal(signal.SIGALRM,deadline);previous_term=signal.signal(signal.SIGTERM,deadline)
    signal.setitimer(signal.ITIMER_REAL,WORK)
    try:
        sources={name:pin(captures.read(ROOT/name)) for name in SOURCES}
        built,prior_plan,can_old,can_new=predecessor.admit(parent,captures)
        ancestor=Path(prior_plan['parent'])
        core_raw=captures.read(ROOT/profile.PARENT)
        old=profile.checked_source(core_raw,profile.PARENT_PIN)
        new=profile.compose_from_pair(core_raw,can_old,can_new)
        assert profile.restore_from_pair(new,core_raw,can_old,can_new)==old
        sources[profile.PARENT]=pin(core_raw)
        new_raw=render_assembly(new).encode()
        assert captures.read(ROOT/profile.OUTPUT)==new_raw
        sources[profile.OUTPUT]=pin(new_raw)
        plan={'schema':'hepta.hia.core-ascii-scalar.native-build-plan.v1',
              'parent':str(parent),'parent_report':pin(captures.read(parent/'CONSTRUCTION.json')),
              'parent_original_image':built['products']['parent-assembly.elf'],
              'parent_candidate_image':built['products']['current-assembly.elf'],
              'sources':sources,'current_source':pin(new_raw),'call_seconds':20,
              'child_cpu_seconds':10,'child_address_space_bytes':256<<20,'child_stack_bytes':8<<20,
              'cleanup_seconds':3,'whole_cold_qualified':False}
        save(output/'FROZEN-PLAN.json',plan);report['plan']=pin(captures.read(output/'FROZEN-PLAN.json'))
        seeds=ActualSeeds(ROOT,parent/'construction',output/'construction',captures)
        seeds.profiles['cold-bulk-word']=ancestor/'construction/seed-cold-bulk-word'
        def product(name,raw,execute=False):
            path=write_new(products/name,raw,execute);report['products'][name]=pin(raw);return path
        parts=[captures.read(ancestor/'products'/('parent-part-%02d.flat'%i)) for i in range(10)]
        parts[2]=captures.read(parent/'products/current-part-02.flat')
        product('current-core-admission.hepta',new_raw)
        parts[1]=seeds.compile(new_raw,'cold-bulk-word');product('current-part-01.flat',parts[1])
        inner=struct.pack('<6Q',*(48+sum(map(len,parts[3:3+i])) for i in range(6)))+b''.join(parts[3:9])
        sections=[*parts[:3],inner];packet=b'HIASBA01'+struct.pack('<4Q',*map(len,sections))+b''.join(sections)
        product('current-assembly.elf',seeds.invoke(ancestor/'products/assembly-packer.elf',packet),True)
        product('parent-assembly.elf',captures.read(parent/'products/parent-assembly.elf'),True)
        product('predecessor-assembly.elf',captures.read(parent/'products/current-assembly.elf'),True)
        for variant,value in (('parent',old),('current',new)):
            for role in ('decode','scan'):
                name='harness-'+variant+'-'+role;raw=harness(value,role)
                product(name+'.hepta',raw);product(name+'.flat',seeds.compile(raw,'cold-bulk-word'))
        assert len(seeds.calls)==16
        captures.recheck()
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report['echild']=True
        else:raise AssertionError('unreaped actual producer child')
        report.update(passed=True,native_calls=16)
        return report
    except BaseException:
        primary=traceback.format_exc();report['error']=primary;raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        try:captures.recheck();report['complete_sources_and_producers_rechecked']=True
        except BaseException:
            report['passed']=False;report['recheck_error']=traceback.format_exc()
            if primary is None:raise
        finally:
            if seeds is not None:
                seeds.save();report['native_calls']=len(seeds.calls)
                report['native_entries']=sum('pid' in row for row in seeds.calls)
            report['elapsed_ns']=time.monotonic_ns()-began;save(output/'CONSTRUCTION.json',report)
            captures.close();signal.signal(signal.SIGALRM,previous_alarm);signal.signal(signal.SIGTERM,previous_term)

def admit(output,captures):
    output=Path(output).resolve(strict=True);captures.tree(output)
    plan_raw=captures.read(output/'FROZEN-PLAN.json');plan=json.loads(plan_raw)
    built=json.loads(captures.read(output/'CONSTRUCTION.json'))
    assert built['schema']=='hepta.hia.core-ascii-scalar.native-build.v1' and built['passed'] is True
    assert built['native_calls']==built['native_entries']==16 and built['inherited_actual_parent_calls']==75
    assert built['echild'] is True and built['complete_sources_and_producers_rechecked'] is True
    assert built['work_seconds']==240 and built['cleanup_seconds']==3 and built['plan']==pin(plan_raw)
    assert plan['schema']=='hepta.hia.core-ascii-scalar.native-build-plan.v1'
    assert plan['call_seconds']==20 and plan['cleanup_seconds']==3 and plan['child_cpu_seconds']==10
    assert plan['child_address_space_bytes']==256<<20 and plan['child_stack_bytes']==8<<20
    assert built['whole_cold_qualified'] is plan['whole_cold_qualified'] is False
    for name,wanted in plan['sources'].items():assert pin(captures.read(ROOT/name))==wanted,name
    assert set(plan['sources'])==set(SOURCES)|{profile.OUTPUT,profile.PARENT}
    parent=Path(plan['parent']);prior,prior_plan,can_old,can_new=predecessor.admit(parent,captures)
    ancestor=Path(prior_plan['parent'])
    core_raw=captures.read(ROOT/profile.PARENT)
    old=profile.checked_source(core_raw,profile.PARENT_PIN)
    assert pin(captures.read(parent/'CONSTRUCTION.json'))==plan['parent_report']
    assert plan['parent_original_image']==prior['products']['parent-assembly.elf']
    assert plan['parent_candidate_image']==prior['products']['current-assembly.elf']
    for name,wanted in built['products'].items():assert pin(captures.read(output/'products'/name))==wanted,name
    assert captures.read(output/'products/parent-assembly.elf')==captures.read(parent/'products/parent-assembly.elf')
    assert captures.read(output/'products/predecessor-assembly.elf')==captures.read(parent/'products/current-assembly.elf')
    calls=json.loads(captures.read(output/'construction/construction.json'))['calls'];pids=set();raw_calls=[]
    assert len(calls)==16
    for index,row in enumerate(calls):
        assert row['call']==index and row['returncode']==0 and row['child_reaped'] is True and row['sealed_image'] is True
        assert row['call_work_seconds']==20 and row['child_cpu_seconds']==10 and row['cleanup_seconds']==3
        assert row['child_address_space_bytes']==256<<20 and row['child_stack_bytes']==8<<20
        assert row['pid'] not in pids;pids.add(row['pid'])
        tool=Path(row['tool']);assert tool.is_relative_to(output) or tool.is_relative_to(parent) or tool.is_relative_to(ancestor)
        assert pin(captures.read(tool))==row['tool_image']
        buffers={}
        for suffix in ('input','stdout','stderr'):
            raw=captures.read(output/'construction'/(row['prefix']+'.'+suffix))
            assert pin(raw)==row[suffix]
            if suffix=='stderr':assert not raw
            buffers[suffix]=raw
        raw_calls.append((tool,buffers))
    new=profile.compose_from_pair(core_raw,can_old,can_new)
    assert render_assembly(new).encode()==captures.read(output/'products/current-core-admission.hepta')
    for variant,value in (('parent',old),('current',new)):
        for role in ('decode','scan'):
            assert captures.read(output/'products'/('harness-'+variant+'-'+role+'.hepta'))==harness(value,role)
    # Bind each actual source, full canonical/projected intermediate and
    # machine output to its exact producer role. Rehashed metadata alone is
    # insufficient to substitute a different producer input or final image.
    def compiled(at,source,flat):
        assembly,projector,backend=raw_calls[at:at+3]
        assert assembly[0]==output/'construction/hia-seed-assembly'
        assert projector[0]==output/'construction/hia-seed-projector'
        assert backend[0]==ancestor/'construction/seed-cold-bulk-word'
        assert assembly[1]['input']==source
        assert projector[1]['input']==b'['+assembly[1]['stdout']+b',"f0",1]'
        assert backend[1]['input']==projector[1]['stdout'] and backend[1]['stdout']==flat
    compiled(0,render_assembly(new).encode(),captures.read(output/'products/current-part-01.flat'))
    parts=[captures.read(ancestor/'products'/('parent-part-%02d.flat'%i)) for i in range(10)]
    parts[2]=captures.read(parent/'products/current-part-02.flat')
    parts[1]=captures.read(output/'products/current-part-01.flat')
    inner=struct.pack('<6Q',*(48+sum(map(len,parts[3:3+i])) for i in range(6)))+b''.join(parts[3:9])
    sections=[*parts[:3],inner]
    packet=b'HIASBA01'+struct.pack('<4Q',*map(len,sections))+b''.join(sections)
    assert raw_calls[3][0]==ancestor/'products/assembly-packer.elf' and raw_calls[3][1]['input']==packet
    assert raw_calls[3][1]['stdout']==captures.read(output/'products/current-assembly.elf')
    for index,(variant,role) in enumerate((('parent','decode'),('parent','scan'),('current','decode'),('current','scan'))):
        stem='harness-'+variant+'-'+role
        compiled(4+index*3,captures.read(output/'products'/(stem+'.hepta')),captures.read(output/'products'/(stem+'.flat')))
    captures.recheck()
    return built,plan,old,new

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parent',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    print(json.dumps(build(a.parent,a.output),sort_keys=True),flush=True)
