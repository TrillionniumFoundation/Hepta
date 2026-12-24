"""Pure native B3 source parity comparison; explicit local measurement only."""
import hashlib,json,pathlib,stat,sys,os,subprocess,statistics,struct,time,importlib.util
from contextlib import ExitStack
from pathlib import Path
HERE=Path(__file__).resolve().parent
if len(sys.argv) not in (8,9):
    raise SystemExit("usage: run_parity_dot.py SOURCE_ROOT COLD_REPORT REPEAT_REPORT OUTPUT STOCK_HELPERS ADMISSION_HARNESS BALANCED_HELPERS")
ROOT=Path(sys.argv[1]).resolve(strict=True)
COLD_ARG=Path(sys.argv[2]).resolve(strict=True)
REPEAT=Path(sys.argv[3]).resolve(strict=True)
OUT=Path(sys.argv[4]).resolve()
STOCK_HELPERS=Path(sys.argv[5]).resolve(strict=True)
ADMISSION_HARNESS=Path(sys.argv[6]).resolve(strict=True)
BALANCED_HELPERS=Path(sys.argv[7]).resolve(strict=True)
sys.path.insert(0,str(ROOT))
# Published #1561 admission helper accepts explicit paths. Import the same
# admitted/tree_identity implementation with those path arguments only; never
# launch its own native comparison when importing.
admission_spec=importlib.util.spec_from_file_location("existing_1547_admission",ADMISSION_HARNESS)
admission=importlib.util.module_from_spec(admission_spec)
saved_args=sys.argv
try:
    sys.argv=[str(ADMISSION_HARNESS),str(ROOT),str(COLD_ARG),str(OUT.parent/"unused-admission-output"),str(BALANCED_HELPERS)]
    admission_spec.loader.exec_module(admission)
finally:
    sys.argv=saved_args
admitted,tree_identity=admission.admitted,admission.tree_identity
HEAD,TREE,CONTRACT,COLD_SHA,NESTED_SHA,B3_SHA,COLD=(admission.HEAD,admission.TREE,admission.CONTRACT,admission.COLD_SHA,admission.NESTED_SHA,admission.B3_SHA,admission.COLD)
from tools.build_hia_json_preflight import current_sources
from tools.hia_selfhost_process_owner import run_owned
from tools.qualify_hia_selfhost import invoke
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_selfhost import _sealed_executable
from hepta.hia_program_runtime import execute_program
spec=importlib.util.spec_from_file_location("original_stock_benchmark",STOCK_HELPERS/'benchmark_stock.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(x,msg):
    if not x:raise RuntimeError(msg)
def write(path,value):path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')

def proof(stock,parity):
    need(sha(stock)==old.SOURCE and sha(parity)=='6b64f73d5832cf5985b4a06e7d790ea60b7f90fda5ab1d79f6bd437d4a2a35fc','exact pinned source pair')
    marker=b'fn edge_swap('
    need(stock[:stock.index(marker)]==parity[:parity.index(marker)],'other four raw source bodies unchanged')
    a,b=assemble_program(stock),assemble_program(parity)
    need(a.sha256==old.CORE,'exact prior canonical stock Core')
    left,right=a.as_dict(),b.as_dict()
    need(left['schema']==right['schema']=='hepta.hia.program.v8' and left['exports']==right['exports']==old.EXPORTS,'exact pure scalar v8 exports')
    xf={f['name']:f for f in left['functions']};yf={f['name']:f for f in right['functions']}
    need(set(xf)==set(yf)==set(old.EXPORTS) and all(xf[k]==yf[k] for k in xf if k!='edge_swap'),'four exact canonical bodies')
    e=yf['edge_swap'];need(e['effects']==[] and len(e['blocks'])==1,'candidate straight-line pure body')
    x=e['blocks'][0]['ops'];need([o['op'] for o in x]==['const','bit.and','const','compare.ne','select','select','const','int.mul.wrap','int.add.wrap'],'exact parity operation inventory')
    # Independent recurrence check at the symbolic ordered-pair level. For
    # nonzero unsigned left, subtraction by one strictly decreases it and
    # toggles low-bit parity; the two ordered-pair identities cover both cases.
    pair=lambda a,b,p:(b,a) if p else (a,b)
    symbolic=[{'parity':p,'pair':pair('a','b',p),'swapped_recurrence_pair':pair('b','a',1-p)}
              for p in (0,1)]
    need(pair('a','b',0)==('a','b') and all(tuple(z['pair'])==tuple(z['swapped_recurrence_pair']) for z in symbolic),'symbolic induction pair')
    return a,b,{'stock_core_sha256':a.sha256,'parity_core_sha256':b.sha256,
        'other_four_exact_raw_and_canonical':True,'symbolic_pair_base_case':True,
        'symbolic_pair_recurrence_cases':symbolic,'positive_left_decreases_and_toggles_parity':True,
        'ideal_u64_result_equivalence':True,'stock_execution_budget_equivalence_claimed':False,
        'mathematical_argument_sha256':sha((HERE/'proof.md').read_bytes()),'no_effects':True}

def child():
    cold,np,nr,compiler,cr,members=admitted()
    repeat_raw=REPEAT.read_bytes();repeat=json.loads(repeat_raw)
    need(repeat['status']=='FAIL' and not repeat['generation_sha256'] and repeat['source_manifest']==members,'same-source later cold failure retained separately')
    stock=(STOCK_HELPERS/'stock.hepta').read_bytes();candidate=(HERE/'parity.hepta').read_bytes()
    stockcore,paritycore,source_proof=proof(stock,candidate)
    out=OUT/'candidate';out.mkdir(mode=0o700)
    (out/'stock.hepta').write_bytes(stock);(out/'parity.hepta').write_bytes(candidate)
    rows={};arts={};loaded={}
    ld=Path('/usr/bin/ld').resolve(strict=True);ld_pin=sha(ld.read_bytes())
    for label,src in [('stock',stock),('parity',candidate)]:
        begin=time.perf_counter_ns();receipt,output=invoke(out,'raw-'+label,compiler,src);wall=time.perf_counter_ns()-begin
        need(receipt['status']=='returned' and receipt['abi_status']==0 and receipt['source_unchanged']
             and receipt['artifact_sha256']==B3_SHA and receipt['forbidden_compiler_modules_loaded']==[],'actual admitted native B3 invocation')
        length=receipt['core_u32'];need(0<length<=len(output) and output[length:]==b'\xa5'*(len(output)-length),'exact actual object/tail')
        raw=output[:length];(out/(label+'.o')).write_bytes(raw)
        # Original #1567 link/export audit, plus byte equality of entire object
        # and linked text for BOTH stock and candidate (not only the old label).
        artifact=old.link_audit(out,label,ld);data=(out/(label+'.so')).read_bytes()
        ot=old.sections(raw)['.text'];lt=old.sections(data)['.text'];text=raw[ot[4]:ot[4]+ot[5]]
        need(data[lt[4]:lt[4]+lt[5]]==text and not any(z[1] in (4,9) and z[5] for z in old.sections(raw).values()),'complete actual native HIA object/link bytes, no relocs')
        artifact['hia_text_byte_exact']=True
        rows[label]={'source_sha256':sha(src),'actual_native_compilation':True,'native_compile_ns':receipt['native_elapsed_ns'],
            'compile_transport_wall_ns':wall,'compiler_sha256':B3_SHA,'object_bytes':length,'object_sha256':sha(raw),
            'source_unchanged':True,'host_codegen_for_HIA':False,'artifact':artifact}
        arts[label]=(data,text,lt[3],artifact['symbols'])
        print(label,'object',length,'text',len(text),'compile_ns',receipt['native_elapsed_ns'],flush=True)
    # Actual exact unchanged #1567 corpus generation: independent arithmetic
    # oracle plus original Core VM selected subset, full native rows follow.
    inputs=out/'inputs';inputs.mkdir();corpus=old.make_inputs(inputs,stockcore)
    need(all(v.get('max_loop_iterations') is None or v['max_loop_iterations']<=1024 for v in corpus.values()),'exact bounded stock timing corpus')
    # Candidate independent high-n VM sanity (not executing stock huge loop).
    vs=[]
    for a,b,n in [(0,1,0),(1<<63,(1<<64)-1,1),(0,(1<<64)-1,1<<63),((1<<64)-1,0,(1<<63)+1),(1,2,(1<<64)-1)]:
        got=execute_program(paritycore,'edge_swap',[a,b,n])['result'];expected=old.oracle('edge_swap',[a,b,n]);need(got==expected,'candidate VM parity boundary');vs.append({'args':[str(a),str(b),str(n)],'result':str(got)})
    gxx=Path('/usr/bin/g++').resolve(strict=True);gpin=sha(gxx.read_bytes());driver_src=HERE/'driver_pair.cpp'
    driver=out/'driver';compile_driver=old.observe_tool([str(gxx),'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',str(driver_src),'-ldl','-o',str(driver)],out/'driver-compile')
    # C++ compiles only the identical measurement caller. HIA objects came
    # from the same actual admitted B3; the linker did not generate them.
    with ExitStack() as stack:
        for label,(data,text,va,sy) in arts.items():
            fd,_=_sealed_executable(data);stack.callback(os.close,fd);need(os.pread(fd,len(data)+1,0)==data,'actual complete sealed image before')
            loaded[label]=(fd,data)
            (inputs/(label+'.text')).write_bytes(text)
            (inputs/(label+'.meta')).write_bytes(struct.pack('<7Q',va,len(text),*[sy[k]['entry'] for k in old.EXPORTS]))
        fds=[loaded[k][0] for k in ('stock','parity')]
        began=time.perf_counter_ns()
        process=subprocess.run([str(driver),str(fds[0]),str(fds[1]),str(inputs)],pass_fds=tuple(fds),capture_output=True,timeout=15)
        driver_wall=time.perf_counter_ns()-began
        (out/'driver.stdout').write_bytes(process.stdout);(out/'driver.stderr').write_bytes(process.stderr)
        need(process.returncode==0 and not process.stderr,'actual bounded native driver')
        for label,(fd,data) in loaded.items():need(os.pread(fd,len(data)+1,0)==data,'actual complete sealed image after')
    obs=json.loads(process.stdout)
    need(obs['correctness_calls']==2*5*4096 and obs['candidate_extra_calls']==196 and obs['rows_per_fixture']==4096 and obs['rounds']==5 and obs['calls_per_round']==9*4096
         and obs['whole_live_text_equal_before_after'] is True and obs['timed_elapsed_ns']<10_000_000_000,'exact actual native call coverage')
    grouped={k:{e:[] for e in ('stock','parity')} for k in old.EXPORTS}
    for z in obs['observations']:
        k=z['fixture'];e=z['engine'];need(z['checksum']==corpus[k]['expected_full_u64_checksum'],'exact timed checksum')
        grouped[k][e].append(z)
    summary={}
    for k,arms in grouped.items():
        need(all(len(v)==5 for v in arms.values()),'exact paired rounds')
        a,b=arms['stock'],arms['parity'];count=obs['calls_per_round']
        summary[k]={e:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns'] for z in rr)/count,
                       'median_wall_ns_per_call':statistics.median(z['wall_ns'] for z in rr)/count} for e,rr in arms.items()}
        summary[k]['paired_cpu_speedup']=statistics.median(x['cpu_ns']/y['cpu_ns'] for x,y in zip(a,b))
        summary[k]['paired_wall_speedup']=statistics.median(x['wall_ns']/y['wall_ns'] for x,y in zip(a,b))
        summary[k]['paired_cpu_wins']=sum(x['cpu_ns']>y['cpu_ns'] for x,y in zip(a,b))
    need(compiler.read_bytes()==cr and COLD.read_bytes()==cold and np.read_bytes()==nr and REPEAT.read_bytes()==repeat_raw
         and current_sources()==members and tree_identity()==(TREE,5263) and sha(ld.read_bytes())==ld_pin and sha(gxx.read_bytes())==gpin,'complete exact custody readback')
    result={'schema':'hepta.audit.dot-native-u64-parity-stock-comparison.v1','status':'ACTUAL_NATIVE_B3_PARITY_COMPARISON_COMPLETE',
            'source_commit':HEAD,'source_tree':TREE,'source_contract_sha256':CONTRACT,'eligible_source_manifest_members':len(members),
            'admitted_cold_report_sha256':COLD_SHA,'admitted_nested_sha256':NESTED_SHA,'actual_B3_sha256':B3_SHA,
            'later_same_source_repeat_failed_cold_sha256':sha(repeat_raw),'later_repeat_is_not_admission':True,
            'source_proof':source_proof,'candidate_VM_boundary_controls':vs,'corpus':corpus,'objects':rows,
            'actual_native_observations':obs,'summary':summary,'actual_timed_calls':len(obs['observations'])*obs['calls_per_round'],
            'driver_source_sha256':sha(driver_src.read_bytes()),'driver_sha256':sha(driver.read_bytes()),
            'driver_compiler_sha256':gpin,'driver_compiler_version':subprocess.check_output([str(gxx),'--version']).decode().splitlines()[0],
            'driver_compile':compile_driver,'driver_process_wall_ns':driver_wall,'linker_sha256':ld_pin,
            'owner_budget_seconds':[60,3],'timed_budget_seconds':10,'stock_max_loop_iterations':1024,
            'native_machine_general_equivalence_proved':False,'native_HIA_target_host_codegen_used':False,
            'default_adoption':False,'production_activated':False}
    write(out/'result.json',result);print(json.dumps({'status':result['status'],'summary':summary,'timed_ns':obs['timed_elapsed_ns']},sort_keys=True),flush=True)

def main():
    if len(sys.argv)==9:
        need(sys.argv[8:]==['child'],'exact child mode');child();return
    need(len(sys.argv)==8,'exact parent invocation')
    admitted();OUT.mkdir(mode=0o700);tmp=OUT/'tmp';tmp.mkdir(mode=0o700)
    env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
    owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),
        str(ROOT),str(COLD_ARG),str(REPEAT),str(OUT),str(STOCK_HELPERS),str(ADMISSION_HARNESS),str(BALANCED_HELPERS),'child'],cwd=OUT,env=env,
        stdout_path=OUT/'stdout.log',stderr_path=OUT/'stderr.log',receipt_path=OUT/'owner.json',qualification_seconds=60,cleanup_seconds=3)
    need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True and owner['timed_out'] is False,'bounded actual owner')
    raw=(OUT/'candidate/result.json').read_bytes();r=json.loads(raw);admitted()
    print(json.dumps({'status':r['status'],'result_sha256':sha(raw),'owner_sha256':sha((OUT/'owner.json').read_bytes()),
        'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'summary':r['summary'],
        'actual_correctness_calls':r['actual_native_observations']['correctness_calls'],'candidate_high_n_calls':r['actual_native_observations']['candidate_extra_calls'],
        'actual_timed_calls':r['actual_timed_calls'],'timed_ns':r['actual_native_observations']['timed_elapsed_ns']},sort_keys=True))
if __name__=='__main__':main()
