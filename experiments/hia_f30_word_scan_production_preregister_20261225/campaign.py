"""Preregistered exact original scanner production A/B, separate owner per scope."""
from pathlib import Path
import hashlib,json,sys,time,resource,math,runpy,shutil
P=Path;home=P(__file__).resolve().parent;parent=home.parent
base=P('/workspace/scratch/686d2b155c4e/hia-wave17-recovered');root=base/'historical-source';sys.path.insert(0,str(root))
from tools.qualify_hia_selfhost import compile_stage,invoke
from tools.build_hia_selfhost_keyword_bundle import require_cold
sha=lambda b:hashlib.sha256(b).hexdigest();LIMIT=1<<20
PIN='75159598637331e382ace350e8ce155c5c0c4f1f42832c2deafc132c6915d90d'
def need(x,m):
    if not x:raise ValueError(m)
def dump(p,d):
    with p.open('x') as f:json.dump(d,f,sort_keys=True,indent=2);f.write('\n')
prraw=(home/'preregister.json').read_bytes();need(sha(prraw)==PIN,'frozen preregistration');pr=json.loads(prraw)
def custody():
    b3=base/'recovered-historical-B3.image.bin';cold=base/'2017-cold.json'
    before,raw,report=require_cold(b3,cold)
    need(len(before)==5418 and sha(raw)==pr['historical_B3_sha256'] and sha(report)==pr['historical_cold_sha256'],'exact recovered historical original admission')
    for rows in pr['splits'].values():
        for r in rows:need(sha(P(r['path']).read_bytes())==r['sha256'],'original exact frozen input '+r['id'])
    for images in pr['images'].values():
        for r in images.values():need(sha(P(r['path']).read_bytes())==r['sha256'],'actual exact original/candidate image')
    return before,raw,report
def preflight(out):
    original=custody();out.mkdir()
    h=P('/workspace/scratch/686d2b155c4e/hia-recovered-2036-1225/recovered-raw/actual-inputs/historical-native-vm-observer.py')
    need(sha(h.read_bytes())=='005c6ee7ff6bb86c58d670499c46d24abce89ebf529d2d2f9752682a0b83d6d4','exact published complete-buffer observation helper')
    native=runpy.run_path(str(h))['native'];records=[]
    for profile,images in pr['images'].items():
        image_bytes={s:P(v['path']).read_bytes() for s,v in images.items()}
        for split,cases in pr['splits'].items():
            for i,r in enumerate(cases):
                src=P(r['path']).read_bytes();results=[native(image_bytes[s],src,b'\xa5'*LIMIT,bytes(LIMIT)) for s in ('A','B')]
                need(results[0]==results[1],('same actual full source/output/workspace disagreement',profile,split,r['id']))
                a=results[0];outcome=a[0]
                if r['method']=='compile_stage':need(outcome[0]=='returned' and 0<outcome[1]<=LIMIT,'whole compiler source preflight admission '+r['id'])
                records.append({'profile':profile,'split':split,'position':i,'id':r['id'],'source_sha256':sha(src),
                                'outcome':outcome,'output_sha256':sha(a[1]),'workspace_sha256':sha(a[2]),'all_complete_raw_buffers_equal':True})
    need(len(records)==104,'actual preflight pair count')
    need(custody()==original,'historical exact source/current candidate input custody after')
    dump(out/'preflight.json',{'status':'SCOPED_ACTUAL_COMPLETE_BUFFER_PRECHECK_PASS','preregister_sha256':PIN,'records':records,'native_pairs':len(records),'timing_scored':False})
def cpu_ns():
    a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN)
    return int((a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime)*1e9)
def normalized(r):
    return {k:v for k,v in r.items() if k not in ('artifact_sha256','image_sha256','native_elapsed_ns','wall_elapsed_ns','produced_image')}
def campaign(profile,split,out):
    original=custody()
    need(profile in pr['profiles'] and split in pr['splits'],'registered profile and split')
    pre=home/'preflight/candidate/preflight.json';report=json.loads(pre.read_bytes())
    need(report['status']=='SCOPED_ACTUAL_COMPLETE_BUFFER_PRECHECK_PASS' and report['preregister_sha256']==PIN and report['native_pairs']==104,'actual exact preflight required')
    expected={r['position']:r for r in report['records'] if (r['profile'],r['split'])==(profile,split)}
    need(len(expected)==26,'complete actual independent preflight scope')
    # All raw kept in durable scratch; conservative raw estimate <256 MiB
    # per 8-arm campaign, insist on actual 512 MiB headroom before any timing.
    need(shutil.disk_usage(out.parent).free>=512<<20,'durable resource refusal before campaign')
    out.mkdir();records=[];base_norm=None;base_paths=None
    cases=pr['splits'][split]
    for index,side in enumerate(pr['sequence']):
        arm=out/f'arm-{index:02d}';arm.mkdir();image=P(pr['images'][profile][side]['path']);observed=[]
        startcpu=cpu_ns();start=time.monotonic_ns()
        for i,r in enumerate(cases):
            src=P(r['path']).read_bytes();label=f'case-{i:02d}'
            if r['method']=='compile_stage':_,receipt=compile_stage(arm,label,image,src)
            else:receipt,_=invoke(arm,label,image,src)
            observed.append(receipt)
        wall=time.monotonic_ns()-start;cpu=cpu_ns()-startcpu
        # No archive/readback cost included in the timed calls. Keep all raw
        # original files on durable scratch until separate exact archive.
        for i,(r,c) in enumerate(zip(observed,cases,strict=True)):
            e=expected[i];need(r.get('input_sha256')==c['sha256']==e['source_sha256']
                 and r.get('artifact_sha256')==pr['images'][profile][side]['sha256'],'original input/artifact receipt custody')
            o=arm/f'case-{i:02d}.output.bin'
            if e['outcome'][0]=='returned':
                need(r.get('status')=='returned' and r.get('source_unchanged') is True and r.get('forbidden_compiler_modules_loaded')==[]
                     and r.get('core_u32')==e['outcome'][1] and o.is_file() and sha(o.read_bytes())==e['output_sha256'],'actual expected complete original output/status bytes')
            else:
                need(r.get('status')=='child_failed' and r.get('returncode')==-4 and not o.exists(),'actual expected original bounds trap')
        norm=[normalized(r) for r in observed];paths={p.name:p for p in arm.iterdir() if p.name.endswith(('.input.bin','.output.bin','.image.bin'))}
        if base_norm is None:base_norm=norm;base_paths=paths
        else:
            need(norm==base_norm,'actual original full non-timing semantic receipts differ')
            need(set(paths)==set(base_paths),'actual original raw file inventory differs')
            for name,p in paths.items():need(p.read_bytes()==base_paths[name].read_bytes(),'actual full raw output/input/image bytes differ '+name)
        row={'index':index,'side':side,'wall_ns':wall,'cpu_ns':cpu,
             'sum_native_elapsed_ns':sum(r.get('native_elapsed_ns',0) for r in observed),
             'semantic_receipt_sha256':sha(json.dumps(norm,sort_keys=True,separators=(',',':')).encode()),
             'original_calls':len(observed),'all_complete_output_bytes_equal_to_preflight_and_baseline':True}
        dump(arm/'arm.json',row);records.append(row)
        print('actual arm complete',profile,split,index,side,flush=True)
    need(custody()==original,'historical exact source/B3/artifact custody after campaign')
    pairs=[]
    for a,b in pr['baseline_candidate_pair_indices']:
        x,y=records[a],records[b];need(x['side']=='A' and y['side']=='B','exact paired identity')
        pairs.append({'baseline_arm':a,'candidate_arm':b,'wall_saving_ns':x['wall_ns']-y['wall_ns'],'cpu_ratio':y['cpu_ns']/x['cpu_ns'],'wall_ratio':y['wall_ns']/x['wall_ns']})
    g_cpu=math.prod(x['cpu_ratio'] for x in pairs)**.25;g_wall=math.prod(x['wall_ratio'] for x in pairs)**.25
    ok=all(x['wall_saving_ns']>=1000000000 for x in pairs) and g_cpu<=.95 and g_wall<=.95
    dump(out/'campaign.json',{'status':'SCOPED_MATERIAL_PASS' if ok else 'SCOPED_MATERIAL_THRESHOLD_FAIL','profile':profile,'split':split,
         'preregister_sha256':PIN,'actual_preflight_sha256':sha(pre.read_bytes()),'arms':records,'pairs':pairs,
         'geometric_cpu_ratio':g_cpu,'geometric_wall_ratio':g_wall,'all_exact_actual_semantics':True,'no_current_cold_claim':True,'default_unchanged':True,'runtime_authority':False})
if __name__=='__main__':
    op=sys.argv[1]
    if op=='preflight':preflight(P(sys.argv[2]))
    elif op=='campaign':campaign(sys.argv[2],sys.argv[3],P(sys.argv[4]))
    else:raise ValueError('exact registered scope')
