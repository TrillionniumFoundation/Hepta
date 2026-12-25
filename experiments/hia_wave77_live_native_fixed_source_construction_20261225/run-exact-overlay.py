"""Exact isolated W77 source-only donor launcher. Actual only after separate root approval."""
if not __debug__:raise SystemExit('active assertions required')
import hashlib,json,runpy,shutil,subprocess,sys
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent;R2=ROOT/'hia-wave69-live-typed-qualifier-review-r2';FIRST=ROOT/'hia-wave69-live-expression-typed-request-prep'
H=lambda b:hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def pin(p,h):assert p.is_file() and H(p.read_bytes())==h,(p,h)
def preflight():
    raw=(W/'PROPOSED-ACTUAL-PREREG.json').read_bytes();r=json.loads(raw)
    assert r['status']=='SOURCE_ONLY_W77_PROPOSED_NOT_APPROVED_NOT_RUN'
    approved=read(W/'APPROVED-ACTUAL-PREREG.json')
    assert approved['status']=='PARENT_APPROVED_EXACT_W77_LIVE_SOURCE_CONSTRUCTION' and approved['reviewed_prereg_sha256']==H(raw) and approved['actual_one_selected_full_W69_gate_approved']is True
    for n,h in r['files'].items():pin(W/n,h)
    for n,h in r['retained_parent_files'].items():pin(ROOT/n,h)
    assert read(R2/'actual-live/PROCESS.json')['exit']==0
    assert read(R2/'actual-live/output/INDEPENDENT-LIVE-TYPED-READBACK.json')['status']=='PASS_INDEPENDENT_ACTUAL_LIVE_MODE0_MODE2_TYPED_REQUEST'
    assert read(R2/'INDEPENDENT-OLD-ROUTES-READBACK.json')['status'].startswith('PASS')
    old=runpy.run_path(str(R2/'run-exact-review-r2.py'))
    f,p0,owner,base,p,da,db,dc,dd,de,members,redirects,aliases=old['preflight']()
    expected={rel:q['donor_sha256']for rel,q in da.items()}
    for rows in (db,dc,dd,de):expected.update({q['path']:q['donor_sha256']for q in rows})
    assert expected==read(R2/'actual-live/OVERLAY-CUSTODY.json')['all_exact_delta'] and len(members)==3511
    rows=read(W/'DELTA.json')['delta'];assert len(rows)==24
    for x in rows:
        rel=x['path'];pin(W/'delta'/rel,x['donor_sha256'])
        if 'base_sha256'in x:assert expected[rel]==x['base_sha256']
        else:assert rel not in expected and rel not in members
    return old,f,p0,owner,base,p,da,db,dc,dd,de,members,redirects,aliases,expected,rows
def main():
    assert len(sys.argv)==2 and sys.argv[1]=='--actual'
    old,f,p0,owner,base,p,da,db,dc,dd,de,members,redirects,aliases,expected,rows=preflight()
    print('PASS_EXACT_W77_SOURCE_ONLY_CUSTODY_BEFORE_ACTUAL',flush=True)
    lane=W/'actual-live';assert not lane.exists();lane.mkdir()
    overlay=Path('<current-exact-source-overlay>');assert not overlay.exists()
    assert f['stage'](p0,owner,base,overlay,da,db,dc,dd,de,members)==expected
    for x in rows:
        rel=x['path'];dst=overlay/rel
        if 'base_sha256'in x:pin(dst,x['base_sha256'])
        else:assert not dst.exists()
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(W/'delta'/rel,dst);expected[rel]=x['donor_sha256']
    base['verify_members'](overlay,members,expected);base['verify_members'](base['R'],members,{})
    (lane/'OVERLAY-CUSTODY.json').write_text(json.dumps({'source_original_members':len(members),'all_exact_delta':expected,'original_extracted_unchanged':True,'redirects':redirects,'aliases':aliases,'exact_old_W69_R2_parent':True,'source_only_24_delta':True},sort_keys=True,indent=2)+'\n')
    for k in ('home','tmp'):(lane/k).mkdir()
    env={'PATH':'','HOME':str(lane/'home'),'TMPDIR':str(lane/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
    v=f['argv'](p0,owner,base,p,overlay,lane/'output','live');v[4]=str(W/'qualify-live-source-construction.py');assert len(v)==60
    (lane/'EXACT-COMMAND.json').write_text(json.dumps({'argv':v,'env':env,'timeout':480,'approved_control_sha256':H((W/'APPROVED-ACTUAL-PREREG.json').read_bytes())},sort_keys=True,indent=2)+'\n')
    try:
        with (lane/'stdout.log').open('xb')as out,(lane/'stderr.log').open('xb')as err:rc=subprocess.run(v,cwd=lane,env=env,stdout=out,stderr=err,timeout=480).returncode;status='returned'
    except subprocess.TimeoutExpired:rc=None;status='timeout'
    (lane/'PROCESS.json').write_text(json.dumps({'status':status,'exit':rc,'stdout_sha256':H((lane/'stdout.log').read_bytes()),'stderr_sha256':H((lane/'stderr.log').read_bytes())},sort_keys=True,indent=2)+'\n')
    base['verify_members'](overlay,members,expected);base['verify_members'](base['R'],members,{})
    if rc!=0:raise SystemExit(1)
    for script,log in [('readback-existing-author.py','independent-existing-author.log'),('readback-source-construction.py','independent-source-construction.log')]:
        with (lane/log).open('xb')as stream:rc=subprocess.run([v[0],'-I','-S','-B',str(W/script),str(lane/'output')],cwd=lane,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=480).returncode
        if rc!=0:raise SystemExit(1)
if __name__=='__main__':main()
