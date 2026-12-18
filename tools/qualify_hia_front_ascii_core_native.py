"""Execute every actual scanner/decoder case against the original Core VM."""
from __future__ import annotations
import argparse,hashlib,json,os,resource,signal,struct,time,traceback
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program import verify_program
from tools.build_hia_front_ascii_core_native import admit,save
from tools.observe_hia_current_front_inline_work import Captures,pin
from tools.qualify_hia_front_inline_reads_native import memory_call,mapping,RETURN_CANARY
from tools.test_hia_front_ascii_core import cases,run
WORK,CLEANUP=240,3

def qualify(construction,output):
    construction=Path(construction).resolve(strict=True);output=Path(output).absolute()
    output.mkdir(mode=0o700,exist_ok=False);captures=Captures();start=time.monotonic_ns()
    report={'schema':'hepta.hia.core-ascii-scalar.native-controls.v1','passed':False,'native_calls':0,'cases':0,
            'counts':{'returned':0,'bounds':0},'work_seconds':WORK,'cleanup_seconds':CLEANUP,'whole_cold_qualified':False}
    primary=None;records=allocations=None
    def deadline(signum,frame):raise TimeoutError('fixed actual ASCII-control work/termination bound')
    previous_alarm=signal.signal(signal.SIGALRM,deadline);previous_term=signal.signal(signal.SIGTERM,deadline)
    signal.setitimer(signal.ITIMER_REAL,WORK)
    try:
        report['observer']=pin(captures.read(Path(__file__)))
        built,plan,old,new=admit(construction,captures)
        report['producer']=pin(captures.read(construction/'CONSTRUCTION.json'))
        checked=verify_program(old);images={};raws={}
        for variant in ('parent','current'):
            for role in ('decode','scan'):
                name='harness-'+variant+'-'+role
                raw=captures.read(construction/'products'/(name+'.flat'))
                raws[name]=raw;images[name]=NativeHiaJsonImage(raw,hashlib.sha256(raw).hexdigest())
        report['mapping_before']={n:mapping(images[n],raw) for n,raw in raws.items()}
        rows=cases();assert len(rows)==652
        records=(output/'observations.jsonl').open('x',buffering=1);allocations=(output/'allocations.bin').open('xb')
        children=set()
        for index,(role,s,o,w) in enumerate(rows):
            assert len(s)<=112 and len(o)<=128 and len(w)<=184
            before=bytearray(b'\x93'*512);before[16:16+len(s)]=s;before[128:128+len(o)]=o;before[320:320+len(w)]=w
            struct.pack_into('<Q',before,504,RETURN_CANARY)
            views=(16,128,320,len(s),len(o),len(w));row={'before':bytes(before),'views':views}
            result,trap,ss,oo,ww=run(checked,role,s,o,w)
            wanted=bytearray(before);wanted[16:16+len(ss)]=ss;wanted[128:128+len(oo)]=oo;wanted[320:320+len(ww)]=ww
            if trap is None:
                assert result in ([0],[1]);struct.pack_into('<Q',wanted,504,result[0])
            else:assert trap=='bounds'
            comparison=[]
            for variant in ('parent','current'):
                name='harness-'+variant+'-'+role;status,after,pid=memory_call(images[name],raws[name],row)
                assert pid not in children;children.add(pid)
                assert after==bytes(wanted),(index,role,variant,'complete original allocation differs')
                if trap is None:assert status==0
                else:assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL
                at=allocations.tell();raw=struct.pack('<10Q',index,0 if variant=='parent' else 1,*views,status,0)+bytes(before)+after
                allocations.write(raw)
                item={'case':index,'role':role,'variant':variant,'pid':pid,'wait_status':status,'reaped':True,
                      'views':views,'before':pin(bytes(before)),'after':pin(after),'expected_allocation':pin(bytes(wanted)),
                      'result':result,'trap':trap,'raw_offset':at,'raw_bytes':len(raw),
                      'child_cpu_seconds':10,'child_alarm_seconds':5,'child_address_space_bytes':256<<20,
                      'child_stack_bytes':8<<20,'cleanup_seconds':3}
                records.write(json.dumps(item,sort_keys=True,separators=(',',':'))+'\n')
                comparison.append((status,after));report['native_calls']+=1
            assert comparison[0]==comparison[1]
            report['cases']+=1;report['counts']['bounds' if trap else 'returned']+=1
            if report['cases']%100==0:
                save(output/'QUALIFICATION.json',report);print('CORE_ASCII_SCALAR_NATIVE_CASES',report['cases'],flush=True)
        assert report['cases']==652 and report['native_calls']==len(children)==1304
        report['mapping_after']={n:mapping(images[n],raw) for n,raw in raws.items()}
        assert report['mapping_after']==report['mapping_before'];captures.recheck()
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report['echild']=True
        else:raise AssertionError('unreaped actual scanner child')
        report['passed']=True;return report
    except BaseException:
        primary=traceback.format_exc();report['error']=primary;raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        try:captures.recheck();report['complete_actual_sources_and_producers_rechecked']=True
        except BaseException:
            report['passed']=False;report['recheck_error']=traceback.format_exc()
            if primary is None:raise
        finally:
            for stream in (records,allocations):
                if stream is not None:stream.close()
            for name in ('observations.jsonl','allocations.bin'):
                p=output/name
                if p.exists():report[name]=pin(p.read_bytes())
            report['elapsed_ns']=time.monotonic_ns()-start;save(output/'QUALIFICATION.json',report);captures.close()
            signal.signal(signal.SIGALRM,previous_alarm);signal.signal(signal.SIGTERM,previous_term)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--construction',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    print(json.dumps(qualify(a.construction,a.output),sort_keys=True),flush=True)
