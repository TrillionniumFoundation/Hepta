"""Counterbalanced fresh exact child runs; explicit candidate only."""
import argparse,hashlib,json,math,os,resource,statistics,subprocess,sys,time,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def normalized(raw):
    x=json.loads(raw);x.pop('native_elapsed_ns',None);return x
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def build_fixtures(a,out):
    cases=[];provenance={}
    for family in ('names','chain','signed','scalar-casts'):
        for label in ('original','modified'):
            name=family+'-'+label;path=a.classic/'phase-runs'/(name+'.zip')
            receipt=a.classic/('phase-'+name+'.process.json');r=json.loads(receipt.read_bytes())
            need(sha(path.read_bytes())==r['raw_artifacts']['archive_sha256'],'exact original classic heldout archive')
            with zipfile.ZipFile(path) as z:
                linked=[]
                for n in sorted(z.namelist()):
                    if n.endswith('.request.json'):
                        q=json.loads(z.read(n))
                        if q.get('format')=='linked-selfhost':
                            v=json.loads(z.read(n.replace('.request.json','.receipt.json')))
                            if v.get('status')=='returned' and v.get('abi_status')==0:linked.append((n,q))
                need(linked,'exact original heldout successful linked inventory')
                i=len(linked)//2;req,q=linked[i];case=req.removesuffix('.request.json')
                archive_root=Path(json.loads(z.read('HIA_ARCHIVE_MANIFEST.json'))['source_directory']);member=lambda k:Path(q[k]).relative_to(archive_root).as_posix()
                image=z.read(member('image'));source=z.read(member('source'));output=z.read(member('output'));stdout=z.read(case+'.stdout.log');stderr=z.read(case+'.stderr.log')
                cases.append(('linked',case,q,image,source,output,stdout,stderr))
                provenance[case]={'family':family,'label':label,'archive_sha256':sha(path.read_bytes()),'phase_receipt_sha256':sha(receipt.read_bytes()),'original_raw_request_sha256':sha(z.read(req)),'successful_linked_inventory':len(linked),'selected_sorted_middle_index':i}
    jw(out/'heldout-provenance.json',provenance)
    fixtures=[]
    for kind,name,q,image,source,output,stdout,stderr in cases:
        need(sha(image)==q['image_sha256'] and sha(source)==q['source_sha256'],'exact original image/source pins')
        d=out/'fixtures'/name;d.mkdir(parents=True)
        (d/'image.bin').write_bytes(image);(d/'source.bin').write_bytes(source);(d/'expected-output.bin').write_bytes(output);(d/'expected-stdout.log').write_bytes(stdout);(d/'expected-stderr.log').write_bytes(stderr);jw(d/'original-request.json',q)
        fixtures.append({'kind':kind,'name':name,'request':q,'image':d/'image.bin','source':d/'source.bin','expected_output':output,'expected_stdout':normalized(stdout),'expected_stderr':stderr,'image_sha256':sha(image),'source_sha256':sha(source),'expected_output_sha256':sha(output)})
    return fixtures
def child(a):
    q=json.loads((a.correctness/'qualification.json').read_bytes());r=(a.correctness/'candidate/qualification.json').read_bytes();x=json.loads(r)
    need(q['status']=='SCOPED_EXACT_CHILD_PATH_CORRECTNESS_PASS' and q['report_sha256']==sha(r) and x['original_sha256']==sha(a.original.read_bytes()) and x['candidate_sha256']==sha(a.candidate.read_bytes()) and x['exact_non_path_AST'],'exact prior bounded correctness')
    v=json.loads((a.observation/'qualification.json').read_bytes());need(v['status']=='EXACT_VALID_COMPILER_OBSERVATION_ORIGINAL_CANDIDATE_PASS','exact prior valid original workspace observation')
    out=a.output/'candidate';out.mkdir();fixtures=build_fixtures(a,out)
    pairs=[];arms=[]
    def one(f,side,pair):
        d=out/'arms'/f'{pair:03d}-{side}';d.mkdir(parents=True)
        request={**f['request'],'image':str(f['image']),'source':str(f['source']),'output':str(d/'output.bin')}
        path=d/'request.json';jw(path,request)
        tool=a.original if side=='old' else a.candidate
        command=[sys.executable,'-I','-S','-B',str(tool),str(path)]
        load=list(os.getloadavg());cpu_before=cpu();t=time.monotonic_ns()
        p=subprocess.run(command,cwd=d,capture_output=True,timeout=20)
        elapsed=time.monotonic_ns()-t;cost=cpu()-cpu_before
        (d/'stdout.log').write_bytes(p.stdout);(d/'stderr.log').write_bytes(p.stderr)
        actual=(d/'output.bin').read_bytes()
        need(p.returncode==0 and p.stderr==f['expected_stderr'] and normalized(p.stdout)==f['expected_stdout'] and actual==f['expected_output'],'actual exact fresh original/candidate native output/receipt')
        need(sha(f['image'].read_bytes())==f['image_sha256'] and sha(f['source'].read_bytes())==f['source_sha256'],'actual immutable input after every child')
        receipt=json.loads(p.stdout)
        row={'fixture':f['name'],'kind':f['kind'],'pair':pair,'side':side,'process_wall_ns':elapsed,'process_CPU_seconds':cost,'native_elapsed_ns':receipt['native_elapsed_ns'],'output_sha256':sha(actual),'request_sha256':sha(path.read_bytes()),'stdout_sha256':sha(p.stdout),'host_load_before':load,'host_load_after':list(os.getloadavg()),'affinity':sorted(os.sched_getaffinity(0)),'child_source_sha256':sha(tool.read_bytes())}
        arms.append(row);return row
    linked=[f for f in fixtures if f['kind']=='linked'];pair=0
    # Independent heldout families and both original/modified labels.
    # Rotate their order each repeat; each fixture has four AB and four BA.
    for rep in range(8):
        for j in range(8):
            i=(j+rep)%8;f=linked[i];order=('old','new') if (i+rep)%2==0 else ('new','old')
            result={side:one(f,side,pair) for side in order};old,new=result['old'],result['new']
            pairs.append({'kind':f['kind'],'fixture':f['name'],'pair':pair,'order':order,'wall_ratio':new['process_wall_ns']/old['process_wall_ns'],'CPU_ratio':new['process_CPU_seconds']/old['process_CPU_seconds'],'wall_saved_ns':old['process_wall_ns']-new['process_wall_ns'],'CPU_saved_seconds':old['process_CPU_seconds']-new['process_CPU_seconds']});pair+=1
    for f in fixtures:
        if f['kind']=='linked':continue
        for rep in range(8):
            order=('old','new') if rep%2==0 else ('new','old');r={side:one(f,side,pair) for side in order};old,new=r['old'],r['new']
            pairs.append({'kind':f['kind'],'fixture':f['name'],'pair':pair,'order':order,'wall_ratio':new['process_wall_ns']/old['process_wall_ns'],'CPU_ratio':new['process_CPU_seconds']/old['process_CPU_seconds'],'wall_saved_ns':old['process_wall_ns']-new['process_wall_ns'],'CPU_saved_seconds':old['process_CPU_seconds']-new['process_CPU_seconds']});pair+=1
    groups={}
    for kind in ('linked',):
        p=[x for x in pairs if x['kind']==kind]
        groups[kind]={'pairs':len(p),'CPU_geomean':math.prod(x['CPU_ratio'] for x in p)**(1/len(p)),'wall_geomean':math.prod(x['wall_ratio'] for x in p)**(1/len(p)),'CPU_wins':sum(x['CPU_ratio']<1 for x in p),'wall_wins':sum(x['wall_ratio']<1 for x in p),'median_CPU_saved_seconds':statistics.median(x['CPU_saved_seconds'] for x in p),'median_wall_saved_ns':statistics.median(x['wall_saved_ns'] for x in p)}
    g=groups['linked']
    robust=(g['CPU_geomean']<=.93 and g['wall_geomean']<=.95 and g['CPU_wins']>=52 and g['wall_wins']>=48 and g['median_CPU_saved_seconds']>=.005 and g['median_wall_saved_ns']>=5_000_000)
    jw(out/'report.json',{'status':'SCOPED_EXACT_FRESH_CHILD_HELDOUT_BENCHMARK_PASS','authority':'DENY_ALL','full_cold_qualified':False,'default_changed':False,'predeclared_primary_linked_bar':'CPU geom<=.93, wall geom<=.95, CPU wins>=52/64 and wall wins>=48/64, both median savings>=5ms','scoped_robust_positive':robust,'groups':groups,'pairs':pairs,'arms':arms,'actual_fresh_children':len(arms),'all_output_and_semantic_receipts_exact':True,'scope':'independent exact classic names/chain/signed/casts heldout linked child cases, separate first result, no full qualification or outer phase prediction'})
def main():
    p=argparse.ArgumentParser()
    for k in ('root','original','candidate','fresh','classic','correctness','observation','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('root','original','candidate','fresh','classic','correctness','observation','output'):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.root))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir()
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','original','candidate','fresh','classic','correctness','observation','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    p=a.output/'candidate/report.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and p.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_EXACT_FRESH_CHILD_HELDOUT_BENCHMARK_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(p.read_bytes()) if p.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'bounded exact candidate benchmark refused; preserve initial outcome')
if __name__=='__main__':main()
