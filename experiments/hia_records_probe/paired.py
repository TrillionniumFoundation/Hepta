"""Historical reader frames, then a fixed eight-round two-image exploration."""
import csv,hashlib,json,os,platform,resource,runpy,shutil,signal,stat,statistics,struct,subprocess,sys,time
from pathlib import Path
os.umask(0o077)
CONTEXT=json.loads(Path(os.environ['HIA_RECORDS_PROBE_CONTEXT']).read_bytes())
BASE=Path(CONTEXT['output'])
REF=Path(CONTEXT['reference'])
BUILD=BASE/'candidate-build'
OUT=BASE/'frozen-inputs-and-pairs'
assert not OUT.exists()
OUT.mkdir(mode=0o700)
(OUT/'frames').mkdir(mode=0o700);(OUT/'bin').mkdir(mode=0o700)
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
assert sys.version_info[:3]==(3,14,4) and platform.machine()=='x86_64' and sys.platform=='linux'
NAMES=('agent_response_schema','mcp_input_diagnostic','mcp_service_setup')
PLAN={'schema':'audit.reader-pair-plan.v1','source_order':list(NAMES),'expected_frames':7,
      'rounds':8,'timed_invocations':112,'warmup_passes':1,'warmup_invocations':14,
      'order_by_round':[['original','candidate'] if i%2==0 else ['candidate','original'] for i in range(8)],
      'affinity':[3,6],'cpu_metric':'RUSAGE_CHILDREN user_us + system_us; original flow.delta rounding',
      'wall_metric':'perf_counter_ns around subprocess.run; original flow.trace window',
      'per_timed_call_limit_seconds':15,'historical_multilanguage_benchmark':False}
(OUT/'plan.json').write_text(json.dumps(PLAN,sort_keys=True,indent=2)+'\n')
functional={'schema':'audit.reader-historical-frames.v1','status':'HOLD','requests':[],'commands':[]}
report={'schema':'audit.reader-limited-paired-exploration.v1','status':'HOLD','plan':PLAN,
        'cpu_gap_closed':False,'release_qualified':False,'multilanguage_benchmark_run':False}
def digest(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(path,expected):
    raw=path.read_bytes();need(digest(raw)==expected,'identity '+str(path));return raw
def save(name,obj):(OUT/name).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
def source_check(label):
    raw=pin(BUILD/'reference-before-manifest.json','f3eae0317c7a1a81d37f45737f7251997324e4164726dd0ed84fc4941d3ead3d')
    rows=json.loads(raw)
    for row in rows:
        p=REF/row['path'];st=p.lstat()
        need(stat.S_ISREG(st.st_mode) and not st.st_mode&0o022 and bool(st.st_mode&0o100)==(row['mode']=='100755'),'source mode '+row['path'])
        need(digest(p.read_bytes())==row['sha256'],'source bytes '+row['path'])
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
    for name,args,expected in [('head',['rev-parse','HEAD','HEAD^{tree}'],b'bc2d9beef63b957dff2ad3ebc0f4997cb814fb85\na6d3670d17b02ac176bd4a8715d98108ca2563a1\n'),('clean',['status','--porcelain=v1','--untracked-files=all'],b'')]:
        p=subprocess.run(['git','-C',str(REF),*args],env=env,capture_output=True,timeout=30)
        (OUT/(label+'-'+name+'.stdout')).write_bytes(p.stdout);(OUT/(label+'-'+name+'.stderr')).write_bytes(p.stderr)
        need(p.returncode==0 and not p.stderr and p.stdout==expected,'source '+label+' '+name)
    return {'head':'bc2d9beef63b957dff2ad3ebc0f4997cb814fb85','tree':'a6d3670d17b02ac176bd4a8715d98108ca2563a1','files':len(rows),'manifest_sha256':digest(raw)}
def invoke(label,path,raw,timeout):
    start=time.monotonic_ns();timed=False
    p=subprocess.Popen([path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
      cwd=path.parent,env={'PATH':'','LANG':'C'},start_new_session=True)
    try:out,err=p.communicate(input=raw,timeout=timeout)
    except subprocess.TimeoutExpired:
        timed=True;os.killpg(p.pid,signal.SIGKILL);out,err=p.communicate(timeout=3)
    for ext,data in [('input',raw),('stdout',out),('stderr',err)]:
        (OUT/'frames'/(label+'.'+ext)).write_bytes(data)
    row={'label':label,'returncode':p.returncode,'timed_out':timed,'timeout_seconds':timeout,
      'elapsed_ns':time.monotonic_ns()-start,'input_bytes':len(raw),'input_sha256':digest(raw),
      'stdout_bytes':len(out),'stdout_sha256':digest(out),'stderr_bytes':len(err)}
    functional['commands'].append(row);save('functional-result.json',functional)
    need(not timed and p.returncode==0 and not err,'native command '+label)
    return out
PINS={
 'experiments/hia_records_matched/matched.json':'da4f4b78fb2afa8fac3d6dea7fc454adcf5828acddaa749a1cef48591c3513e6',
 'experiments/hia_workspace_frontend/producer.py':'564bcd3a18a7027b6022ac3ac237eaf7c058035304a0e27318c5dc6ee38b8685',
 'experiments/hia_partition_next/fused.hepta':'f0af5e6eeb6b7c4aa3ab3cc2b2bb004346884e695c2b9d4db3efc5ea5ed6e38e',
 'experiments/hia_records_flow/flow.py':'d8da4d522c8fa682d1dec363db98e84a2c0da7c808ca5b771ba42285f6dde5c1',
 'experiments/hia_partition_compare/measure.py':'2f4a82af3f2703172df6751327d59a0a6603432adffe89d9ae0b0247d516ab63'}
IMAGES={'original':'5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5',
        'candidate':'c73034788910a77fc5e218c320b32b7cb9166ead47368a6effadb99202dc6568'}
original_affinity=None
original_alarm=None
try:
    started=time.monotonic_ns()
    controls=json.loads((BASE/'native-controls/result.json').read_bytes())
    owner=json.loads((BASE/'native-controls-job-status.json').read_bytes())
    need(controls['status']=='ORIGINAL_20051_READER_CONTROLS_PASS' and not controls.get('error') and controls['completed_cases']==20051 and controls['invocations']==40102,'complete original controls')
    need(owner['state']=='succeeded' and owner['exit_code']==0 and owner['output_complete'] and owner['output_durable'] and owner['terminal_publication_confirmed'],'controls owner')
    report['controls_owner']=owner;report['controls_report_sha256']=digest((BASE/'native-controls/result.json').read_bytes())
    functional['source_before']=source_check('functional-before')
    for name,value in PINS.items():pin(REF/name,value)
    manifest=json.loads((REF/'experiments/hia_records_matched/matched.json').read_bytes())
    producer=runpy.run_path(str(REF/'experiments/hia_workspace_frontend/producer.py'))
    flow=runpy.run_path(str(REF/'experiments/hia_records_flow/flow.py'))
    measure=runpy.run_path(str(REF/'experiments/hia_partition_compare/measure.py'))
    need(measure['ENV']=={'PATH':'','LANG':'C'},'original environment')
    compiler=BASE/'compiler-build/lanes-2.elf'
    pin(compiler,'4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d')
    planner_raw=invoke('planner-compile',compiler,(REF/'experiments/hia_partition_next/fused.hepta').read_bytes(),30)
    need(digest(planner_raw)==manifest['images']['plan_fused']['sha256']=='47eeb1653a9bb507efd0ec5679aaaf446deafecb2b952c092dcdccea7ffa1d16' and len(planner_raw)==44381,'original planner bytes')
    planner=OUT/'bin/planner';planner.write_bytes(planner_raw);planner.chmod(0o500)
    paths={}
    for name,source in [('original',BASE/'compiler-build/baseline-types.elf'),('candidate',BUILD/'candidate-types.elf')]:
        path=OUT/'bin'/name;path.write_bytes(pin(source,IMAGES[name]));path.chmod(0o500);paths[name]=path
    frames=[];source_rows=[]
    for name in NAMES:
        row=next(r for r in manifest['inventory'] if r['name']==name)
        raw=pin(REF/'examples/hia_bootstrap'/(name+'.hepta'),row['source'])
        need(len(raw)==row['bytes'],'original source length')
        request=b'\x04'+raw;reference_plan=row['requests'][0]
        need(reference_plan[0]==0 and len(request)==reference_plan[1] and digest(request)==reference_plan[3],'original planner input')
        plan=invoke(name+'-plan',planner,request,20)
        need(len(plan)==reference_plan[2] and digest(plan)==reference_plan[4],'original plan output')
        slices=list(producer['slices'](raw,plan));expected=[r for r in row['requests'] if r[0]==1]
        need(len(slices)==len(expected),'reader frame count')
        for index,((start,stop,frame),ref) in enumerate(zip(slices,expected)):
            need(len(frame)==ref[1] and digest(frame)==ref[3],'historical reader frame')
            replies=[]
            for tool in ('original','candidate'):
                reply=invoke(name+'-'+str(index)+'-'+tool,paths[tool],frame,20)
                need(len(reply)==ref[2] and digest(reply)==ref[4],'historical reader reply')
                replies.append(reply)
            need(replies[0]==replies[1],'whole reader agreement')
            frames.append((name,index,frame,replies[0]))
            functional['requests'].append({'name':name,'frame':index,'function_start':start,'function_stop':stop,
              'input_bytes':len(frame),'input_sha256':digest(frame),'output_bytes':len(replies[0]),'output_sha256':digest(replies[0])})
        source_rows.append({'name':name,'bytes':len(raw),'sha256':digest(raw),'reader_frames':len(slices)})
    need(len(frames)==7,'fixed seven frames')
    functional['sources']=source_rows;functional['source_after']=source_check('functional-after')
    need(functional['source_after']==functional['source_before'],'functional source changed')
    for name,value in PINS.items():pin(REF/name,value)
    for name,path in paths.items():pin(path,IMAGES[name])
    functional['elapsed_ns']=time.monotonic_ns()-started
    functional['status']='THREE_FROZEN_SOURCES_SEVEN_READER_FRAMES_PASS'
    save('functional-result.json',functional)
    print(json.dumps({'functional_status':functional['status'],'reader_frames':len(frames),'elapsed_ns':functional['elapsed_ns']}),flush=True)
    cpu=next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name'))
    need(cpu==manifest['cpu'],'same recorded CPU model')
    original_affinity=os.sched_getaffinity(0);pair=set(PLAN['affinity'])
    need(len(pair)==2 and pair<original_affinity,'original two-core affinity available')
    siblings=[Path('/sys/devices/system/cpu/cpu'+str(k)+'/topology/thread_siblings_list').read_text().strip() for k in sorted(pair)]
    need(siblings==manifest['siblings']==['3,19','6,22'] and siblings[0]!=siblings[1],'original separate physical cores')
    envinfo={'cpu':cpu,'architecture':platform.machine(),'kernel':platform.release(),
      'python':sys.version,'affinity_initial':sorted(original_affinity),'affinity_measured':sorted(pair),
      'siblings':siblings,'load_before':os.getloadavg(),'governors':{}}
    for k in sorted(pair):
        p=Path('/sys/devices/system/cpu/cpu'+str(k)+'/cpufreq/scaling_governor')
        envinfo['governors'][str(k)]=p.read_text().strip() if p.exists() else None
    report.update(environment=envinfo,images=IMAGES,sources=source_rows,
      functional_result_sha256=digest((OUT/'functional-result.json').read_bytes()),
      source_before=functional['source_after'],plan_sha256=digest((OUT/'plan.json').read_bytes()),
      measurement_implementation={'flow_sha256':PINS['experiments/hia_records_flow/flow.py'],
        'measure_sha256':PINS['experiments/hia_partition_compare/measure.py'],
        'counters':'original flow.delta called directly','window':'same flow.trace send body; two copied exact ELF images share one cwd'})
    save('exploration-result.json',report)
    original_alarm=signal.signal(signal.SIGALRM,measure['time_limit'])
    os.sched_setaffinity(0,pair)
    def measured(path,data,expected):
        # The timed window and rusage ordering match pinned flow.trace/send.
        signal.setitimer(signal.ITIMER_REAL,15)
        try:
            a=resource.getrusage(resource.RUSAGE_CHILDREN)
            start=time.perf_counter_ns()
            result=subprocess.run([path],input=data,capture_output=True,env=measure['ENV'],cwd=path.parent)
            elapsed=time.perf_counter_ns()-start
            b=resource.getrusage(resource.RUSAGE_CHILDREN)
        finally:signal.setitimer(signal.ITIMER_REAL,0)
        if result.returncode!=0 or result.stderr or result.stdout!=expected or not 0<len(result.stdout)<=1048576:
            (OUT/'failed-measure.stdout').write_bytes(result.stdout);(OUT/'failed-measure.stderr').write_bytes(result.stderr)
            raise ValueError('measured response bytes or status')
        return flow['delta'](elapsed,a,b)
    for name,index,data,expected in frames:
        for tool in ('original','candidate'):measured(paths[tool],data,expected)
    rows=[]
    columns=('round','source','frame','position','tool','wall_ns','user_us','system_us',
      'voluntary','involuntary','minor_faults','major_faults','input_sha256','output_sha256')
    with (OUT/'pairs.csv').open('x',newline='') as fp:
        writer=csv.writer(fp,lineterminator='\n');writer.writerow(columns)
        for turn,order in enumerate(PLAN['order_by_round']):
            for name,index,data,expected in frames:
                input_sha,output_sha=digest(data),digest(expected)
                for position,tool in enumerate(order):
                    counters=measured(paths[tool],data,expected)
                    row=(turn,name,index,position,tool,*counters,input_sha,output_sha)
                    rows.append(dict(zip(columns,row)));writer.writerow(row)
            fp.flush();print(json.dumps({'completed_pair_round':turn+1,'timed_invocations':len(rows)}),flush=True)
    need(len(rows)==112,'fixed invocation count')
    report['environment']['load_after']=os.getloadavg()
    os.sched_setaffinity(0,original_affinity)
    signal.signal(signal.SIGALRM,original_alarm);original_alarm=None
    aggregates=[]
    for turn in range(8):
        tools={}
        for tool in ('original','candidate'):
            selected=[r for r in rows if r['round']==turn and r['tool']==tool]
            need(len(selected)==7,'complete paired round')
            tools[tool]={'wall_ns':sum(r['wall_ns'] for r in selected),
              'user_us':sum(r['user_us'] for r in selected),'system_us':sum(r['system_us'] for r in selected)}
            tools[tool]['cpu_us']=tools[tool]['user_us']+tools[tool]['system_us']
        aggregates.append({'round':turn,**tools,
          'cpu_candidate_minus_original_us':tools['candidate']['cpu_us']-tools['original']['cpu_us'],
          'wall_candidate_minus_original_ns':tools['candidate']['wall_ns']-tools['original']['wall_ns']})
    report['paired_rounds']=aggregates
    report['summary']={'rounds':8,'frames_per_tool_per_round':7,'timed_invocations':112,
      'cpu_difference_median_us':statistics.median(r['cpu_candidate_minus_original_us'] for r in aggregates),
      'wall_difference_median_ns':statistics.median(r['wall_candidate_minus_original_ns'] for r in aggregates),
      'candidate_lower_cpu_rounds':sum(r['cpu_candidate_minus_original_us']<0 for r in aggregates),
      'candidate_lower_wall_rounds':sum(r['wall_candidate_minus_original_ns']<0 for r in aggregates)}
    report['source_after']=source_check('exploration-after')
    need(report['source_before']==report['source_after'],'measured source changed')
    for name,value in PINS.items():pin(REF/name,value)
    for name,path in paths.items():pin(path,IMAGES[name])
    pin(compiler,'4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d')
    report['csv']={'bytes':(OUT/'pairs.csv').stat().st_size,'sha256':digest((OUT/'pairs.csv').read_bytes())}
    report['status']='FIXED_EIGHT_ROUND_PAIRED_EXPLORATION_COMPLETE'
except BaseException as error:
    report['status']='HOLD';report['error']=type(error).__name__+': '+str(error)
    if functional['status']!='THREE_FROZEN_SOURCES_SEVEN_READER_FRAMES_PASS':
        functional['status']='HOLD';functional['error']=report['error'];save('functional-result.json',functional)
    raise
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    if original_affinity is not None:os.sched_setaffinity(0,original_affinity)
    if original_alarm is not None:signal.signal(signal.SIGALRM,original_alarm)
    save('exploration-result.json',report);print(json.dumps(report,sort_keys=True),flush=True)
