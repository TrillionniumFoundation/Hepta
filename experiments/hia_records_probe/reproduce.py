"""Reproduce a bounded negative reader result, or audit its recorded CSV offline."""
import argparse,csv,hashlib,json,os,shutil,statistics,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
COMPILER='4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d'
PROBE='c12002a40e645d2b05b6835182d4f55875f97f26c566b669417f62426c415583'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def write(path,raw):
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def check_recorded():
    evidence=json.loads((HERE/'evidence.json').read_bytes())
    raw=(HERE/'pairs.csv').read_bytes();plan_raw=(HERE/'plan.json').read_bytes()
    need(digest(raw)==evidence['paired']['csv_sha256'],'recorded CSV identity')
    need(digest(plan_raw)==evidence['paired']['plan_sha256'],'recorded plan identity')
    plan=json.loads(plan_raw);rows=list(csv.DictReader(raw.decode().splitlines()))
    need(plan['rounds']==8 and plan['timed_invocations']==112 and len(rows)==112,'sample count')
    requests={(r['name'],r['frame']):r for r in evidence['historical_requests']}
    need(len(requests)==7,'seven historical requests')
    order=[]
    for turn in range(8):
        expected_order=['original','candidate'] if turn%2==0 else ['candidate','original']
        need(plan['order_by_round'][turn]==expected_order,'predeclared tool order')
        for name in plan['source_order']:
            for index in sorted(i for n,i in requests if n==name):
                for position,tool in enumerate(expected_order):order.append((turn,name,index,position,tool))
    observed=[(int(r['round']),r['source'],int(r['frame']),int(r['position']),r['tool']) for r in rows]
    need(observed==order,'every timed invocation follows the declared order')
    for row in rows:
        expected=requests[row['source'],int(row['frame'])]
        need(row['input_sha256']==expected['input_sha256'] and row['output_sha256']==expected['output_sha256'],'recorded request/response binding')
        for key in ('wall_ns','user_us','system_us','voluntary','involuntary','minor_faults','major_faults'):
            need(int(row[key])>=0,'negative recorded counter')
    rounds=[]
    for turn in range(8):
        tools={}
        for tool in ('original','candidate'):
            chosen=[r for r in rows if int(r['round'])==turn and r['tool']==tool]
            need(len(chosen)==7,'complete round')
            tools[tool]={key:sum(int(r[key]) for r in chosen) for key in ('wall_ns','user_us','system_us')}
            tools[tool]['cpu_us']=tools[tool]['user_us']+tools[tool]['system_us']
        rounds.append({'round':turn,**tools,
            'cpu_candidate_minus_original_us':tools['candidate']['cpu_us']-tools['original']['cpu_us'],
            'wall_candidate_minus_original_ns':tools['candidate']['wall_ns']-tools['original']['wall_ns']})
    need(rounds==evidence['paired']['rounds'],'recorded aggregate counters')
    result={'status':'RECORDED_112_INVOCATIONS_VERIFIED','cpu_difference_median_us':statistics.median(r['cpu_candidate_minus_original_us'] for r in rounds),
      'wall_difference_median_ns':statistics.median(r['wall_candidate_minus_original_ns'] for r in rounds),
      'candidate_lower_cpu_rounds':sum(r['cpu_candidate_minus_original_us']<0 for r in rounds),
      'candidate_lower_wall_rounds':sum(r['wall_candidate_minus_original_ns']<0 for r in rounds)}
    print(json.dumps(result,sort_keys=True))

def reproduce(args):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'use python3.14 -I -B')
    need(sys.version_info[:3]==(3,14,4) and sys.platform=='linux','original Linux Python 3.14.4 profile')
    frozen=args.frozen.resolve(strict=True);reference=args.reference.resolve(strict=True);compiler=args.compiler.resolve(strict=True)
    output=args.output.resolve()
    need(not output.exists() and not any(output.is_relative_to(p) for p in (frozen,reference,HERE)),'new output outside source trees')
    need(digest(compiler.read_bytes())==COMPILER,'historical compiler identity')
    need(digest((HERE/'probe.py').read_bytes())==PROBE,'exact pinned transformation')
    os.umask(0o077);output.mkdir(mode=0o700)
    (output/'compiler-build').mkdir(mode=0o700);(output/'tmp').mkdir(mode=0o700)
    shutil.copyfile(compiler,output/'compiler-build/lanes-2.elf');(output/'compiler-build/lanes-2.elf').chmod(0o500)
    shutil.copyfile(HERE/'probe.py',output/'group_opcode_probes.py')
    context=output/'context.json';write(context,encoded({'frozen':str(frozen),'reference':str(reference),'output':str(output)}))
    env={k:v for k,v in os.environ.items() if not k.startswith(('HIA_','HEPTA_','GIT_'))}
    env.update(HIA_RECORDS_PROBE_CONTEXT=str(context),TMPDIR=str(output/'tmp'))
    stages=[('build_candidate.py','candidate-build-job-status.json'),('controls.py','native-controls-job-status.json')]
    if args.measure:stages.append(('paired.py','paired-job-status.json'))
    owners=[]
    for script,owner_name in stages:
        start=time.monotonic_ns()
        # Each native command keeps its original 10/15/20/30-second bound.
        # This portable completion record is not a live MCP process owner receipt.
        p=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/script)],cwd=output,env=env,capture_output=True)
        write(output/(script+'.stdout'),p.stdout);write(output/(script+'.stderr'),p.stderr)
        owner={'owner_source':'portable subprocess completion record; not MCP owner proof',
          'state':'succeeded' if p.returncode==0 else 'failed','exit_code':p.returncode,
          'output_complete':True,'output_durable':True,'terminal_publication_confirmed':True,
          'elapsed_ns':time.monotonic_ns()-start,'stdout_sha256':digest(p.stdout),'stderr_sha256':digest(p.stderr)}
        write(output/owner_name,encoded(owner));owners.append(owner)
        need(p.returncode==0 and not p.stderr,'stage failed; original logs retained: '+script)
        print(script,'PASS',flush=True)
    write(output/'portable-completion.json',encoded({'status':'PORTABLE_STAGES_COMPLETE','stages':owners,'measured':args.measure}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-recorded',action='store_true',help='offline CSV and plan verification; no native execution')
    for name in ('frozen','reference','compiler','output'):parser.add_argument('--'+name,type=Path)
    parser.add_argument('--measure',action='store_true',help='also reproduce seven historical frames and the fixed eight paired rounds')
    args=parser.parse_args()
    if args.check_recorded:
        need(not args.measure and all(getattr(args,n) is None for n in ('frozen','reference','compiler','output')),'offline mode takes no native arguments')
        check_recorded();return
    need(all(getattr(args,n) is not None for n in ('frozen','reference','compiler','output')),'frozen, reference, compiler and output are required')
    reproduce(args)

if __name__=='__main__':main()
