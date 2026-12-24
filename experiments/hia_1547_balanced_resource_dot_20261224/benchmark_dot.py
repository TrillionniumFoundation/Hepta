"""Independent Dot same-source admitted resource comparison; no physical gate claim."""
from pathlib import Path
from hashlib import sha1,sha256
from contextlib import ExitStack
import ctypes,_ctypes,json,os,platform,random,statistics,stat,sys,time

# Public reproduction accepts paths to the exact original source-only
# root, admitted cold report, fresh output and verified #1544 helpers.
if len(sys.argv) not in (5,6):
    raise SystemExit("usage: benchmark_dot.py SOURCE_ROOT COLD_REPORT OUTPUT HELPER_ROOT")
ROOT=Path(sys.argv[1]).resolve(strict=True)
COLD=Path(sys.argv[2]).resolve(strict=True)
OUT=Path(sys.argv[3]).resolve()
HELPER_ROOT=Path(sys.argv[4]).resolve(strict=True)
HEAD='602a667de5125103ae3155b8437ac2fd89a03887'
TREE='962612386ae81e0de91d56c3e659bf860b413adc'
CONTRACT='785ccf846a83e1a8dffecdbaca431ba0b2bd7d57a3b6b48a5b258b2067bcaa04'
COLD_SHA='6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7'
NESTED_SHA='f4348a906498e68b452a89091df217d66ef31388192533a5a5c02c8c995f756e'
B3_SHA='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(HELPER_ROOT))
from generate_balanced import source
from check_balanced import shape
from benchmark_exact_native_resource import exact_link,PINS,DESC,EXPORTS
from tools.build_hia_json_preflight import admit_cold_build,current_sources
from tools.qualify_hia_selfhost import invoke
from tools.hia_selfhost_process_owner import run_owned
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols

def sha(raw):return sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git_hash(kind,raw):return sha1(kind+b' '+str(len(raw)).encode()+b'\0'+raw).digest()
def tree_identity():
    def tree(p):
        rows=[];leaves=0
        for item in p.iterdir():
            n=os.fsencode(item.name);m=item.lstat()
            if stat.S_ISDIR(m.st_mode):
                oid,count=tree(item);mode=b'40000';leaves+=count
            elif stat.S_ISREG(m.st_mode):
                oid=git_hash(b'blob',item.read_bytes());mode=b'100755' if m.st_mode & 0o111 else b'100644';leaves+=1
            elif stat.S_ISLNK(m.st_mode):
                oid=git_hash(b'blob',os.fsencode(os.readlink(item)));mode=b'120000';leaves+=1
            else:raise RuntimeError('non ordinary tracked path')
            rows.append((n,mode,oid))
        raw=b''.join(mode+b' '+n+b'\0'+oid for n,mode,oid in sorted(rows,key=lambda row:row[0]+(b'/' if row[1]==b'40000' else b'')))
        return git_hash(b'tree',raw),leaves
    oid,count=tree(ROOT);need(oid.hex()==TREE and count==5263,'exact Git tree identity');return oid.hex(),count

def admitted():
    raw=COLD.read_bytes();c=json.loads(raw);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr)
    compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True);cr=compiler.read_bytes()
    members=admit_cold_build(cr,raw)
    cold_dir=COLD.with_suffix('.cold')
    need(np.is_relative_to(cold_dir) and compiler.is_relative_to(cold_dir)
         and sha(raw)==COLD_SHA and sha(nr)==NESTED_SHA==c['nested_report_sha256'] and sha(cr)==B3_SHA
         and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and len(n['checks'])==5157
         and all(v is True for v in n['checks'].values()) and n['source_manifest']==members
         and len(members)==2296 and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3
         and sha((ROOT/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==CONTRACT,
         'fresh exact matching-source admitted cold inputs')
    tree_identity()
    return raw,np,nr,compiler,cr,members

def child():
    raw,np,nr,compiler,cr,members=admitted()
    stage=OUT/'candidate';stage.mkdir(mode=0o700)
    dp=ROOT/'docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json';desc=dp.read_bytes()
    ip=ROOT/'experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta';inc=ip.read_bytes()
    need(sha(desc)==DESC and sha(inc)==PINS['incumbent'],'exact original descriptor and incumbent')
    candidates={'incumbent':inc,**{f'balanced{i}':source(desc,i) for i in (16,8,4)}}
    need(all(sha(v)==PINS[k] for k,v in candidates.items()),'exact source variant pins')
    words=[int.from_bytes(desc[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(desc),8)]
    rows={};linked={}
    for label,src in candidates.items():
        _,expected,proof=shape(src,desc);need(expected==words,'independent exact source shape')
        (stage/(label+'.hepta')).write_bytes(src)
        started=time.perf_counter_ns();rec,output=invoke(stage,label,compiler,src);compile_wall=time.perf_counter_ns()-started
        need(rec['status']=='returned' and rec['source_unchanged'] and rec['artifact_sha256']==sha(cr)
             and rec['forbidden_compiler_modules_loaded']==[] and rec['abi_status']==0,'fresh actual B3 invocation')
        size=rec['core_u32'];need(0<size<=len(output) and output[size:]==b'\xa5'*(len(output)-size),'exact output/tail no refusal')
        t=time.perf_counter_ns();artifact,*rest=exact_link(stage,label,output[:size],sha(cr));link_wall=time.perf_counter_ns()-t
        rows[label]={'source_proof':proof,'native_compile_status':size,'native_compile_elapsed_ns':rec['native_elapsed_ns'],
            'compile_transport_wall_ns':compile_wall,'link_wall_ns':link_wall,
            'native_compile_workspace_header':rec['workspace_header'],'source_unchanged':True,
            'host_codegen_used':False,'artifact':artifact,'actual_native_calls':0}
        linked[label]=rest
        (stage/'progress.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
        print(label,artifact['text_bytes'],rec['native_elapsed_ns'],flush=True)
    invalid=[1070,1071,1<<32,1<<63,(1<<64)-1]
    timing={}
    with ExitStack() as stack:
        loaded={};U=ctypes.c_uint64
        for label,(data,text,va,sy) in linked.items():
            fd,_=_sealed_executable(data);stack.callback(os.close,fd);need(os.pread(fd,len(data)+1,0)==data,'sealed actual object')
            lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
            fs={x:getattr(lib,x) for x in EXPORTS};verify_loaded_symbols(fd,fs)
            for k,f in fs.items():f.argtypes=[U] if k==EXPORTS[2] else [];f.restype=U
            base=ctypes.cast(fs[EXPORTS[2]],ctypes.c_void_p).value-sy[EXPORTS[2]][0]
            need(all(ctypes.cast(fs[k],ctypes.c_void_p).value==base+sy[k][0] for k in fs) and ctypes.string_at(base+va,len(text))==text,'whole actual text')
            need(fs[EXPORTS[0]]()==len(desc) and fs[EXPORTS[1]]()==len(words),'actual native lengths')
            got=[fs[EXPORTS[2]](i) for i in range(len(words))];need(got==words and [fs[EXPORTS[2]](i) for i in invalid]==[0]*5,'actual words and bounds')
            recovered=b''.join(w.to_bytes(8,'little') for w in got)[:len(desc)];need(recovered==desc,'all exact resource bytes')
            rows[label]['actual_native_calls']=len(words)+7;rows[label]['actual_resource_sha256']=sha(recovered)
            loaded[label]=(fs[EXPORTS[2]],fd,data,text,base+va)
        rng=random.Random(816205);rounds=5;count=16384
        valid=[rng.randrange(len(words)) for _ in range(count)]
        mixed=[valid[i] if i%4 else invalid[(i//4)%len(invalid)] for i in range(count)]
        timing_started=time.monotonic_ns();deadline=timing_started+15_000_000_000
        for workload,indices in [('uniform_valid',valid),('quarter_invalid',mixed)]:
            samples={k:[] for k in loaded};expect=0
            for i in indices:expect^=words[i] if i<len(words) else 0
            for f,*_ in loaded.values():
                for i in indices[:1024]:f(i)
            names=list(loaded)
            for round_idx in range(rounds):
                order=names[round_idx%len(names):]+names[:round_idx%len(names)]
                if round_idx%2:order=list(reversed(order))
                for label in order:
                    need(time.monotonic_ns()<deadline,'15 second timing bound')
                    f=loaded[label][0];v=0;start=time.perf_counter_ns();cpu0=time.process_time_ns()
                    for i in indices:v^=f(i)
                    cpu=time.process_time_ns()-cpu0;wall=time.perf_counter_ns()-start
                    need(v==expect and time.monotonic_ns()<deadline,'exact timed checksum/budget')
                    samples[label].append({'round':round_idx,'cpu_ns':cpu,'wall_ns':wall})
            timing[workload]={'calls_per_arm':rounds*count,'calls_per_round':count,'rounds':rounds,
                'input_sequence_sha256':sha(b''.join(i.to_bytes(8,'little') for i in indices)),
                'expected_checksum':str(expect),'arm_samples':samples,
                'summary':{label:{'median_cpu_ns_per_call':statistics.median(x['cpu_ns'] for x in rss)/count,
                                   'median_wall_ns_per_call':statistics.median(x['wall_ns'] for x in rss)/count,
                                   'paired_cpu_speedup_vs_incumbent':statistics.median(samples['incumbent'][i]['cpu_ns']/rss[i]['cpu_ns'] for i in range(rounds)),
                                   'wins_vs_incumbent':sum(samples['incumbent'][i]['cpu_ns']>rss[i]['cpu_ns'] for i in range(rounds))}
                           for label,rss in samples.items()}}
        elapsed=time.monotonic_ns()-timing_started
        need(elapsed<15_000_000_000,'full timed workload budget')
        for label,(f,fd,data,text,address) in loaded.items():
            need(ctypes.string_at(address,len(text))==text and os.pread(fd,len(data)+1,0)==data,'actual exact sealed loaded bytes after timing')
    need(compiler.read_bytes()==cr and COLD.read_bytes()==raw and np.read_bytes()==nr and current_sources()==members
         and dp.read_bytes()==desc and ip.read_bytes()==inc and tree_identity()==(TREE,5263),'complete exact source/build readback')
    result={'schema':'hepta.audit.dot-balanced-resource-native-comparison.v1','status':'ACTUAL_NATIVE_DOT_BOUNDED_COMPARISON_COMPLETE',
            'source_commit':HEAD,'source_tree':TREE,'source_contract_sha256':CONTRACT,'source_member_count':len(members),
            'cold_report_sha256':sha(raw),'nested_report_sha256':sha(nr),'fresh_B3_sha256':sha(cr),'descriptor_sha256':sha(desc),
            'original_cold_budget_seconds':[180,3],'dot_owner_budget_seconds':[60,3],
            'timing_budget_seconds':15,'actual_timing_elapsed_ns':elapsed,'python':sys.version,
            'python_executable_sha256':sha(Path(sys.executable).read_bytes()),'platform':platform.machine(),
            'observations':rows,'timing':timing,'timing_scope':'paired rotated end-to-end host ctypes calls, no universal cycle claim',
            'physical_1544_gate_claimed':False,'production_activated':False,'installed_resource':False,
            'all_machine_refinement_proved_for_alternates':False}
    (stage/'report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'timed_ns':elapsed,'summary':{k:v['summary'] for k,v in timing.items()}},sort_keys=True),flush=True)

def main():
    if len(sys.argv)==6:
        need(sys.argv[5:] == ['child'],'exact child mode');child();return
    admitted();OUT.mkdir(mode=0o700);tmp=OUT/'tmp';tmp.mkdir(mode=0o700)
    env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
    owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),
         str(ROOT),str(COLD),str(OUT),str(HELPER_ROOT),'child'],
        cwd=OUT,env=env,stdout_path=OUT/'stdout.log',stderr_path=OUT/'stderr.log',
        receipt_path=OUT/'owner.json',qualification_seconds=60,cleanup_seconds=3)
    need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0
         and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True
         and owner['cleanup']['observed_echild'] is True and owner['timed_out'] is False,
         'bounded owner must complete; retain failure evidence')
    result=(OUT/'candidate/report.json').read_bytes();x=json.loads(result)
    need(x['status']=='ACTUAL_NATIVE_DOT_BOUNDED_COMPARISON_COMPLETE','actual report')
    admitted()
    print(json.dumps({'status':x['status'],'report_sha256':sha(result),'owner_sha256':sha((OUT/'owner.json').read_bytes()),
                      'actual_correctness_calls':sum(v['actual_native_calls'] for v in x['observations'].values()),
                      'actual_timed_ns':x['actual_timing_elapsed_ns'],'owner_status':owner['status'],
                      'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'timing':{k:v['summary'] for k,v in x['timing'].items()}},sort_keys=True))

if __name__=='__main__':main()
