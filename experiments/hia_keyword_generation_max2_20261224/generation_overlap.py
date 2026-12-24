"""Explicit original keyword generation within-generation max2 only; no default."""
import argparse,hashlib,json,os,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from unittest.mock import patch
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def read(p):return json.loads(p.read_bytes())
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def need(ok,m):
    if not ok:raise ValueError(m)
GENS=('B1','B2','B3','M1','M2','M3')

def selected_components(directory,label,predecessor,sources):
    """Same three exact component calls, max two active, returned source order.
    Scoped original exact admitted sources only in driver. On adverse worker
    error all submitted futures are observed; first source-order error raised;
    no packing. A later independent task may have started before refusal.
    """
    from tools import build_hia_selfhost_keyword_bundle as builder
    def one(k):
        image,receipt=builder.compile_stage(directory,label+'-'+k,predecessor,sources[k])
        raw=image.read_bytes()
        if not 0<len(raw)<=builder.LIMIT:raise ValueError('keyword component exceeds unchanged image limit')
        return image,receipt
    order=tuple(builder.SOURCE_PATHS);results={};failures=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures={k:pool.submit(one,k) for k in order}
        for k in order:
            try:results[k]=futures[k].result()
            except BaseException as error:failures.append((k,error))
    if failures:raise failures[0][1]
    return {k:results[k][0] for k in order},{k:results[k][1] for k in order}

def normalized_receipt(x):
    y=dict(x);y.pop('native_elapsed_ns',None);y.pop('wall_elapsed_ns',None)
    if 'produced_image' in y:y['produced_image']=Path(y['produced_image']).name
    return y
def normalized_request(x):
    y=dict(x)
    for k in ('image','source','output'):
        if k in y:y[k]=Path(y[k]).name
    return y

def preflight(a):
    from tools import qualify_hia_selfhost_keyword_bundle as kw
    from tools.build_hia_selfhost_keyword_bundle import require_cold
    before,compiler,cold=require_cold(a.compiler,a.cold)
    old=read(a.prior)
    need(sha(cold)==old['classic_cold_sha256']=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b','exact current #1953 original cold')
    need(kw.legacy._phase_manifest_digest(before)==old['source_manifest_sha256'],'prior exact keyword generation source identity')
    need([g['label'] for g in old['generation_records']]==list(GENS),'exact prior six generations')
    sources={k:(a.root/v).read_bytes() for k,v in kw.SOURCE_PATHS.items()}
    modified={**sources,'semantic':kw.legacy.mutate_compiler(sources['semantic'])}
    for g in old['generation_records']:
        expected=modified if g['label'].startswith('M') else sources
        for k,c in zip(kw.SOURCE_PATHS,g['native_calls'][:3],strict=True):
            need(c['input_sha256']==sha(expected[k]),'prior exact original source bytes')
    return before,compiler,cold,sources,modified,old

def arm(a):
    sys.path.insert(0,str(a.root))
    from tools import qualify_hia_selfhost_keyword_bundle as kw
    from tools import build_hia_selfhost_keyword_bundle as builder
    from tools.hia_evidence_archive import OWNER,archive_completed_stage,verify_archive
    import secrets
    pre_started=time.monotonic_ns();before,compiler,cold,sources,modified,old=preflight(a)
    inventory=kw.generate(check=True)
    preflight_ns=time.monotonic_ns()-pre_started
    need(kw.legacy.NATIVE_OBSERVER is None,'original pre-observer generation transport')
    d=a.output/'stage';d.mkdir();token=secrets.token_hex(32);(d/OWNER).write_text(token)
    events=[];lock=Lock();active=0;peak=0;original_compile=builder.compile_stage
    def tracked(*args,**kwargs):
        nonlocal active,peak
        label=args[1];started=time.monotonic_ns()
        with lock:active+=1;peak=max(peak,active);events.append({'label':label,'event':'enter','time_ns':started,'active':active})
        try:return original_compile(*args,**kwargs)
        finally:
            with lock:active-=1;events.append({'label':label,'event':'exit','time_ns':time.monotonic_ns(),'active':active})
    previous=a.compiler;rows=[];started=time.monotonic_ns()
    with patch.object(builder,'compile_stage',tracked):
        with patch.object(kw,'compile_components',selected_components if a.side=='parallel' else kw.compile_components):
            for prior in old['generation_records']:
                label=prior['label'];expected=modified if label.startswith('M') else sources
                need(kw.legacy.NATIVE_OBSERVER is None,'original transport unchanged')
                predecessor_raw=previous.read_bytes()
                t=time.monotonic_ns();images,bundle,g=kw.generation(d,label,previous,expected);elapsed=time.monotonic_ns()-t
                need(previous.read_bytes()==predecessor_raw and g['predecessor']['sha256']==sha(predecessor_raw),'immutable predecessor unchanged after entire generation')
                need(g['bundle']['sha256']==prior['bundle_sha256'] and {k:v['sha256'] for k,v in g['components'].items()}==prior['components'],'actual generation exact prior image identities')
                calls=[]
                for c in prior['native_calls']:
                    name=c['case'];input_raw=(d/(name+'.input.bin')).read_bytes();output_raw=(d/(name+'.output.bin')).read_bytes()
                    need(sha(input_raw)==c['input_sha256'] and sha(output_raw)==c['output_sha256'],'exact prior actual full source/output bytes '+name)
                    rr=read(d/(name+'.receipt.json'));rq=read(d/(name+'.request.json'))
                    calls.append({'case':name,'input_sha256':sha(input_raw),'output_sha256':sha(output_raw),'receipt':normalized_receipt(rr),'request':normalized_request(rq),'native_elapsed_ns':rr['native_elapsed_ns'],'receipt_wall_ns':rr['wall_elapsed_ns']})
                rows.append({'label':label,'elapsed_ns':elapsed,'predecessor_sha256':sha(predecessor_raw),'bundle_sha256':g['bundle']['sha256'],'components':prior['components'],'frame_sha256':g['frame_sha256'],'inspection':g['inspection'],'calls':calls})
                previous=bundle
    elapsed=time.monotonic_ns()-started
    need(active==0 and peak==(2 if a.side=='parallel' else 1),'original bounded exact active component count')
    for label in GENS:
        exits={x['label']:x['time_ns'] for x in events if x['event']=='exit' and x['label'].startswith(label+'-')}
        pack=next(x['time_ns'] for x in events if x['event']=='enter' and x['label']==label+'-bundle')
        need(all(exits[label+'-'+k]<=pack for k in kw.SOURCE_PATHS),'original pack only after all component joins')
        # Stage's successor starts only after previous pack has exited.
        index=GENS.index(label)
        if index:
            prev=GENS[index-1]+'-bundle';prev_exit=next(x['time_ns'] for x in events if x['event']=='exit' and x['label']==prev)
            need(all(x['time_ns']>=prev_exit for x in events if x['event']=='enter' and x['label'].startswith(label+'-')),'strict original generation chain order')
    after,compiler2,cold2,_,_,_=preflight(a)
    need(after==before and compiler2==compiler and cold2==cold,'original current source/cold/predecessor retained')
    semantic=[{k:v for k,v in r.items() if k not in ('elapsed_ns','calls')}|{'calls':[{k:v for k,v in c.items() if k not in ('native_elapsed_ns','receipt_wall_ns')} for c in r['calls']]} for r in rows]
    raw=archive_completed_stage(d,token);arc=Path(raw['archive']);m=verify_archive(arc)
    need(sha(arc.read_bytes())==raw['archive_sha256'] and sha(enc(m))==raw['manifest_sha256'],'actual fresh arm lossless raw archive')
    jw(a.output/'result.json',{'status':'SCOPED_EXACT_SIX_KEYWORD_GENERATIONS_PASS','side':a.side,'generation_elapsed_ns':sum(r['elapsed_ns'] for r in rows),'arm_validation_and_generation_elapsed_ns':elapsed,'preflight_ns':preflight_ns,'max_active_native_component_calls':peak,'strict_generation_chain':True,'original_pack_after_join':True,'semantic_sha256':sha(enc(semantic)),'semantic':semantic,'generation_rows':rows,'activity':events,'archive':raw,'source_manifest_sha256':kw.legacy._phase_manifest_digest(before),'authority':'DENY_ALL','default_changed':False})

def child(a):
    out=a.output/'candidate';out.mkdir();rows=[];semantic=None
    # Explicitly scope all eight fresh arms; no full keyword qualification or
    # cross-arm code/image reuse. Each arm starts from the same admitted B3.
    for i,side in enumerate(('serial','parallel','parallel','serial','parallel','serial','serial','parallel')):
        d=out/f'{i}-{side}';d.mkdir()
        cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--arm','--side',side]
        for key in ('root','compiler','cold','prior'):cmd.extend(['--'+key,str(getattr(a,key))])
        cmd.extend(['--output',str(d)])
        q=subprocess.run(cmd,cwd=d,capture_output=True);(d/'stdout.log').write_bytes(q.stdout);(d/'stderr.log').write_bytes(q.stderr)
        need(q.returncode==0,'actual original generation arm refused; preserve')
        r=read(d/'result.json');need(r['status']=='SCOPED_EXACT_SIX_KEYWORD_GENERATIONS_PASS','exact original generation arm')
        if semantic is None:semantic=r['semantic_sha256']
        else:need(semantic==r['semantic_sha256'],'actual original/candidate all non-timing native receipts/requests equal')
        rows.append({'arm':i,'side':side,'generation_elapsed_ns':r['generation_elapsed_ns'],'preflight_ns':r['preflight_ns'],'semantic_sha256':semantic,'result_sha256':sha((d/'result.json').read_bytes()),'archive_sha256':r['archive']['archive_sha256']})
    pairs=[]
    for i,j in ((0,1),(3,2),(5,4),(6,7)):
        old,new=rows[i],rows[j];pairs.append({'serial_arm':i,'parallel_arm':j,'saved_ns':old['generation_elapsed_ns']-new['generation_elapsed_ns'],'ratio':new['generation_elapsed_ns']/old['generation_elapsed_ns']})
    positive=all(x['saved_ns']>=1_000_000_000 for x in pairs)
    jw(out/'result.json',{'status':'SCOPED_EXACT_KEYWORD_GENERATION_OVERLAP_BENCHMARK_PASS','rows':rows,'pairs':pairs,'predeclared':'all four paired sums of six original generation-call wall durations save >=1s; scoped comparator/archive time separate; exact semantic raw output equality','scoped_robust_positive':positive,'original_full_keyword_qualified':False,'default_changed':False,'authority':'DENY_ALL'})

def main():
    p=argparse.ArgumentParser()
    for k in ('root','compiler','cold','prior','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--arm',action='store_true');p.add_argument('--child',action='store_true');p.add_argument('--side',choices=('serial','parallel'));a=p.parse_args()
    for k in ('root','compiler','cold','prior','output'):setattr(a,k,getattr(a,k).resolve())
    if a.arm:arm(a);return
    if a.child:child(a);return
    sys.path.insert(0,str(a.root))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir()
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','compiler','cold','prior','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    q=a.output/'candidate/result.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and q.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_EXACT_KEYWORD_GENERATION_OVERLAP_BENCHMARK_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(q.read_bytes()) if q.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'bounded six-generation experiment refused; retain original first result')
if __name__=='__main__':main()
