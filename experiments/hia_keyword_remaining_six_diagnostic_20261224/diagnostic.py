"""Scoped exact original six missing keyword-module phases; never full gate."""
import argparse,hashlib,json,os,shutil,struct,sys,time,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def read(p):return json.loads(p.read_bytes())
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def need(x,m):
    if not x:raise ValueError(m)
FAMILIES=('multi','keyword','explicit-traps');LABELS=('original','modified')
GENS=('B1','B2','B3','M1','M2','M3')
def preflight(a):
    from tools import qualify_hia_selfhost as legacy
    from tools import qualify_hia_selfhost_keyword_bundle as kw
    from tools.build_hia_selfhost_keyword_bundle import require_cold,frame,inspect_bundle
    from tools.hia_selfhost_references import validate_envelope,BUILDERS
    from tools.hia_selfhost_native_observer import PACKER
    E=a.evidence;before,classic,cold=require_cold(a.compiler,a.cold)
    cold_sha=sha(cold);need(cold_sha=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b','exact current #1953 matching classic cold')
    identity=legacy._phase_manifest_digest(before)
    original=read(a.failed);need(sha(a.failed.read_bytes())=='01f2be3e227d7039fe2e082c224ab9cc665f6a4f1ddabc470fab409feb65d8fd','exact original keyword failure bytes');need(original['status']=='FAIL' and original['source_manifest']==before and original['process_owner']['timed_out'] and original['process_owner']['cleanup']['complete'] and original['qualification_wall_limit_seconds']==180 and original['cleanup_wall_limit_seconds']==3,'exact original keyword timeout, unchanged bounds')
    need(original['cold_report']['sha256']==cold_sha and original['compiler_predecessor']['sha256']==sha(classic),'original predecessor custody')
    index=read(E/'phase-index.json')
    need(index['completed']==32 and index['exceptions']==0 and len(index['phases'])==38,'original 32/38 inventory')
    missing={(r['family'],r['compiler_label']) for r in index['phases'] if r['state']=='pending'}
    need(missing=={(f,l) for f in FAMILIES for l in LABELS},'exact original unadmitted six')
    sources={k:(a.root/v).read_bytes() for k,v in kw.SOURCE_PATHS.items()}
    modified=legacy.mutate_compiler(sources['semantic']);need((E/'modified-selfhost.hepta').read_bytes()==modified,'exact original mutated semantic source')
    gen_rows=[];prev=sha(classic);component_rows={}
    def check_call(stem,receipt,expected_source,expected_predecessor,produced=None):
        request=read(E/(stem+'.request.json'));raw_receipt=read(E/(stem+'.receipt.json'))
        # compile_stage appends image identity to the original receipt.
        need(raw_receipt==receipt,'exact original native receipt '+stem)
        inp=(E/(stem+'.input.bin')).read_bytes();out=(E/(stem+'.output.bin')).read_bytes()
        need(inp==expected_source and sha(inp)==request['source_sha256']==receipt['source_sha256']==receipt['input_sha256'] and sha(out)==receipt['output_sha256'],'raw native source/output '+stem)
        need(receipt['input_bytes']==len(inp) and request['image_sha256']==receipt['image_sha256']==receipt['artifact_sha256']==expected_predecessor,'raw native predecessor '+stem)
        need(receipt['status']=='returned' and receipt['abi_status']==0 and receipt['source_unchanged'] and receipt['forbidden_compiler_modules_loaded']==[],'native original success '+stem)
        if produced is not None:
            need(receipt['produced_bytes']==len(produced)==receipt['core_u32'] and receipt['produced_sha256']==sha(produced) and out[:len(produced)]==produced,'raw emitted image '+stem)
        return {'case':stem,'input_sha256':sha(inp),'output_sha256':sha(out),'receipt_sha256':sha((E/(stem+'.receipt.json')).read_bytes()),'request_sha256':sha((E/(stem+'.request.json')).read_bytes()),'native_elapsed_ns':receipt['native_elapsed_ns'],'wall_elapsed_ns':receipt['wall_elapsed_ns']}
    for label in GENS:
        g=read(E/(label+'.generation.json'));need(g['label']==label and g['predecessor']['sha256']==prev,'exact generation predecessor')
        images={};calls=[]
        for k in kw.SOURCE_PATHS:
            row=g['components'][k];image=(E/(label+'-'+k+'.image.bin')).read_bytes();expected=modified if label.startswith('M') and k=='semantic' else sources[k]
            need(row['sha256']==sha(image) and row['source_sha256']==sha(expected) and row['authored_source_path']==kw.SOURCE_PATHS[k],'component source/image')
            calls.append(check_call(label+'-'+k,row['native_compilation'],expected,prev,image));images[k]=image
        bundle=(E/(label+'-bundle.image.bin')).read_bytes();wire=frame(images['initializer'],images['semantic'])
        need(sha(wire)==g['frame_sha256'] and sha(bundle)==g['bundle']['sha256'] and inspect_bundle(bundle,images['initializer'],images['semantic'])==g['inspection'],'exact native packed bundle composition')
        calls.append(check_call(label+'-bundle',g['native_packing'],wire,sha(images['packer']),bundle))
        gen_rows.append({'label':label,'generation_sha256':sha((E/(label+'.generation.json')).read_bytes()),'bundle_sha256':sha(bundle),'components':{k:sha(v) for k,v in images.items()},'native_calls':calls})
        component_rows[label]=images;prev=sha(bundle)
    for k in kw.SOURCE_PATHS:
        need(len({gen_rows[i]['components'][k] for i in range(3)})==1,'B component recurrence')
        need(gen_rows[3]['components'][k]!=gen_rows[4]['components'][k]==gen_rows[5]['components'][k],'M component recurrence')
    need(len({gen_rows[i]['bundle_sha256'] for i in range(3)})==1 and gen_rows[3]['bundle_sha256']!=gen_rows[4]['bundle_sha256']==gen_rows[5]['bundle_sha256']!=gen_rows[2]['bundle_sha256'],'exact bundle recurrence')
    observer=read(E/'native-observer-build.json');observer_raw=(E/'native-observer.elf').read_bytes()
    obs_ref=read(E/'independent-native-observer-reference.json')
    need(observer['compiler_sha256']==gen_rows[2]['bundle_sha256'] and observer['executable_sha256']==sha(observer_raw)==obs_ref['expected_image_sha256'] and len(observer_raw)==obs_ref['expected_image_bytes'] and observer['independent_reference_before_B0'],'actual independent observer image')
    obs_packer=(E/'native-observer-packer.image.bin').read_bytes()
    obs_calls=[check_call('native-observer-packer',observer['native_compilation'],PACKER.read_bytes(),gen_rows[2]['bundle_sha256'],obs_packer)]
    emission=observer['native_emission']
    obs_calls.append(check_call('native-observer-emit',emission,b'',sha(obs_packer)))
    need((E/'native-observer-emit.output.bin').read_bytes()[:len(observer_raw)]==observer_raw,'exact actual emitted observer bytes')
    reference_files={**legacy.PHASE_REFERENCE_FILES,'names':'independent-keyword-names-oracle-reference.json','core':'independent-core-reference.json'}
    need(set(reference_files)==set(BUILDERS),'exact independent reference inventory')
    refs={}
    for family,name in reference_files.items():
        q=E/('reference-'+family+'.worker.json');v=read(q);payload=validate_envelope(v,family,identity,'keyword-modules-v1')
        p=E/name;need(read(p)==payload,'original independent payload '+family)
        refs[family]={'envelope_sha256':sha(q.read_bytes()),'payload_file_sha256':sha(p.read_bytes()),'payload_value_sha256':v['reference_sha256'],'wall_elapsed_ns':v['wall_elapsed_ns'],'worker_pid':v['worker_pid']}
    start=read(E/'process-owner.json.request.json')['started_ns']
    old=[]
    for row in index['phases']:
        f,l=row['family'],row['compiler_label'];stem=E/('phase-'+f+'-'+l)
        act=read(stem.with_suffix('.activity.json'));need(act['source_manifest_sha256']==identity and act['diagnostic_only'] and not act['qualification_authority'],'original activity source pin')
        events={e['stage']:e['monotonic_ns'] for e in act['events']};need(len(events)==len(act['events']),'original activity event uniqueness')
        entry={'family':f,'label':l,'state':row['state'],'events_from_outer_start_ns':{k:v-start for k,v in events.items()},'activity_sha256':sha(stem.with_suffix('.activity.json').read_bytes())}
        if row['state']=='completed':
            report_path=stem.with_suffix('.json');receipt_path=stem.with_suffix('.process.json');report=read(report_path);receipt=read(receipt_path)
            need(report['status']=='PASS' and receipt['report_sha256']==sha(report_path.read_bytes()) and receipt['source_manifest_sha256']==identity and act['raw_archive_completed'],'original completed phase identity')
            entry.update(report_sha256=sha(report_path.read_bytes()),receipt_sha256=sha(receipt_path.read_bytes()),worker_wall_ns=receipt['wall_elapsed_ns'],phase_body_ns=report['elapsed_ns'],archive_sha256=receipt['raw_artifacts']['archive_sha256'])
        old.append(entry)
    need(all(x['state']=='pending' and set(x['events_from_outer_start_ns'])==({'scheduled','worker_started','child_started'} if x['family']=='multi' else {'scheduled'}) for x in old if (x['family'],x['label']) in missing),'exact original missing phase activity truth')
    files=['native-observer.elf','modified-selfhost.hepta']+[f'{g}-{k}.image.bin' for g in ('B3','M3') for k in (*kw.SOURCE_PATHS,'bundle')]+[reference_files[f] for f in FAMILIES]
    selected={name:{'sha256':sha((E/name).read_bytes()),'bytes':(E/name).stat().st_size,'mode':(E/name).stat().st_mode&0o777} for name in files}
    return {'source_manifest_sha256':identity,'source_count':len(before),'classic_cold_sha256':cold_sha,'original_failed_keyword_sha256':sha(a.failed.read_bytes()),'original_gate_status':'FAIL','old_index_sha256':sha((E/'phase-index.json').read_bytes()),'original_owner_start_ns':start,'generation_records':gen_rows,'observer_records':obs_calls,'reference_records':refs,'old_phase_activity':old,'selected_inputs':selected},before
def child(a):
    from tools import qualify_hia_selfhost as legacy
    from tools import qualify_hia_selfhost_keyword_bundle as kw
    from tools.hia_evidence_archive import verify_archive
    pre,before=preflight(a);D=a.output/'candidate';D.mkdir(mode=0o700)
    jw(D/'preflight.json',pre)
    for name,info in pre['selected_inputs'].items():
        p=D/name;shutil.copyfile(a.evidence/name,p);p.chmod(info['mode']);need(sha(p.read_bytes())==info['sha256'],'exact copied phase input '+name)
    compilers=[(l,D/(g+'-bundle.image.bin'),{k:kw.pin(D/(g+'-'+k+'.image.bin')) for k in kw.SOURCE_PATHS}) for l,g in zip(LABELS,('B3','M3'))]
    start=time.monotonic_ns()
    with legacy._PhaseArchivePool() as archives:
        with ThreadPoolExecutor(max_workers=legacy.QUALIFICATION_WORKERS) as pool:
            scheduled=[(f,l,kw._submit_family(pool,D,f,l,image,before,pins,archives)) for f in FAMILIES for l,image,pins in compilers]
            results=legacy._collect_qualification_phases(D,scheduled)
    finish=time.monotonic_ns();need(len(results)==6,'only exact scoped six family results')
    rows=[];checks=set()
    for report,receipt in results:
        f,l=report['family'],report['compiler_label'];stem=D/('phase-'+f+'-'+l)
        need(report['status']=='PASS' and all(type(v) is bool and v for v in report['checks'].values()) and not(set(report['checks'])&checks),'actual scoped family checks')
        checks.update(report['checks'])
        request=read(stem.with_suffix('.request.json'));act=read(stem.with_suffix('.activity.json'))
        if f=='multi':
            oldreq=read((a.evidence/('phase-'+f+'-'+l)).with_suffix('.request.json'))
            need({k:v['sha256'] for k,v in oldreq['inputs'].items()}=={k:v['sha256'] for k,v in request['inputs'].items()},'same actual old partially started multi input pins')
        for k,v in request['inputs'].items():need(sha(Path(v['path']).read_bytes())==v['sha256'],'fresh exact request input')
        arc=Path(receipt['raw_artifacts']['archive']);archive_manifest=verify_archive(arc)
        need(sha(arc.read_bytes())==receipt['raw_artifacts']['archive_sha256'] and sha(enc(archive_manifest))==receipt['raw_artifacts']['manifest_sha256'],'fresh complete lossless archive independent readback')
        # Count actual native receipt files once, not duplicated report observations.
        native=[]
        with zipfile.ZipFile(arc) as z:
            for name in archive_manifest['files']:
                if name.endswith('.receipt.json'):
                    v=json.loads(z.read(name))
                    if type(v.get('native_elapsed_ns')) is int:
                        native.append({'name':name,'native_elapsed_ns':v['native_elapsed_ns'],'wall_elapsed_ns':v.get('wall_elapsed_ns',0)})
        ev={e['stage']:e['monotonic_ns'] for e in act['events']};need(act['raw_archive_completed'] and act['phase_child_exit_observed'],'actual fresh terminal activity')
        rows.append({'family':f,'label':l,'checks':len(report['checks']),'report_sha256':sha(stem.with_suffix('.json').read_bytes()),'request_sha256':sha(stem.with_suffix('.request.json').read_bytes()),'receipt_sha256':sha(stem.with_suffix('.process.json').read_bytes()),'activity_sha256':sha(stem.with_suffix('.activity.json').read_bytes()),'inputs':{k:v['sha256'] for k,v in request['inputs'].items()},'worker_wall_ns':receipt['wall_elapsed_ns'],'phase_body_ns':report['elapsed_ns'],'archive_wait_ns':ev['archive_started']-ev['archive_wait'],'archive_wall_ns':ev['archive_complete']-ev['archive_started'],'direct_receipt_count':len(native),'direct_native_elapsed_ns':sum(x['native_elapsed_ns'] for x in native),'direct_receipt_wall_ns':sum(x['wall_elapsed_ns'] for x in native),'archive_sha256':sha(arc.read_bytes()),'archive_manifest_sha256':sha(enc(archive_manifest)),'archive_files':len(archive_manifest['files']),'archive_raw_bytes':archive_manifest['unpacked_bytes'],'archive_packed_bytes':arc.stat().st_size,'native_receipts':native})
    after,_=preflight(a);need(after==pre,'original evidence and current source custody unchanged during scoped workers')
    jw(D/'result.json',{'status':'SCOPED_ORIGINAL_KEYWORD_REMAINING_SIX_PASS','authority':'DENY_ALL','original_full_keyword_status':'FAIL','full_keyword_qualified':False,'original_source_and_input_custody_unchanged':True,'scoped_phase_count':len(rows),'scoped_checks':len(checks),'scoped_elapsed_ns':finish-start,'worker_cap':legacy.QUALIFICATION_WORKERS,'original_archive_lane_preserved':True,'preflight_sha256':sha((D/'preflight.json').read_bytes()),'rows':rows})
def main():
    p=argparse.ArgumentParser()
    for k in ('root','compiler','cold','failed','evidence','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('root','compiler','cold','failed','evidence','output'):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    preflight(a)
    a.output.mkdir(mode=0o700);home=a.output/'home';tmp=a.output/'tmp';home.mkdir(mode=0o700);tmp.mkdir(mode=0o700)
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','compiler','cold','failed','evidence','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    owner=run_owned(cmd,cwd=home,env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    result=a.output/'candidate/result.json';ok=owner.get('status')=='OWNED_PROCESS_COMPLETED' and owner.get('returncode')==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and result.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_ORIGINAL_KEYWORD_REMAINING_SIX_PASS' if ok else 'REFUSED_OR_INCOMPLETE','original_full_keyword_status':'FAIL','owner':owner,'result_sha256':sha(result.read_bytes()) if result.is_file() else None,'authority':'DENY_ALL','full_keyword_qualified':False})
    need(ok,'scoped original remaining phases failed; preserve first result')
if __name__=='__main__':main()
