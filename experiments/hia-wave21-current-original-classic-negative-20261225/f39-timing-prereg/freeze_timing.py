"""Freeze compiler corpus by source size, never observed timings; no execution."""
import hashlib,io,json,tarfile,zipfile,sys
from pathlib import Path
R=Path(__file__).resolve().parent; D=R/'timing-corpus';D.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
P=R.parent/'wave21-current-cold/wave21-actual-complete.tar.gz'
order=('chain','exports','explicit-traps','names','scalar-casts','signed')
rows=[]; counts={}
with tarfile.open(P) as t:
 for family in order:
  m=t.getmember('classic.cold/qualification.evidence/phase-runs/'+family+'-original.zip');raw=t.extractfile(m).read()
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   names=set(z.namelist()); candidates={}
   for n in sorted(names):
    if not n.endswith('.receipt.json'):continue
    stem=n[:-len('.receipt.json')]
    r=json.loads(z.read(n))
    if r.get('artifact_sha256')!='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' or r.get('format')!='flat-x86-64' or r.get('status')!='returned':continue
    if not all(stem+s in names for s in ('.input.bin','.output.bin','.request.json')):continue
    q=json.loads(z.read(stem+'.request.json'));c=q['capacity'];w=q['workspace_size']
    if type(r['core_u32']) is not int or r['abi_status']!=0 or r['result_u64']!=r['core_u32']:continue
    src=z.read(stem+'.input.bin');out=z.read(stem+'.output.bin')
    assert h(src)==r['source_sha256']==q['source_sha256'] and h(out)==r['output_sha256'] and len(out)==c and len(src)==r['input_bytes']
    key=(h(src),c,w,q['workspace_fill'])
    candidates.setdefault(key,(len(src),stem,r,q))
   good=sorted(x for x in candidates.values() if 0<x[2]['core_u32']<=x[3]['capacity'])
   refused=sorted(x for x in candidates.values() if not 0<x[2]['core_u32']<=x[3]['capacity'])
   assert len(good)>=5
   selected=[good[(len(good)-1)*i//4] for i in range(5)];selected+=([refused[0],refused[-1]] if len(refused)>=2 else refused)
   counts[family]={'eligible_positive':len(good),'eligible_refusal':len(refused),'selected':len(selected),'phase_zip_sha256':h(raw)}
   for size,stem,r,q in selected:
    label=f'{family}-{len(rows):03d}'
    files={}
    for suffix in ('.input.bin','.output.bin','.request.json','.receipt.json'):
     b=z.read(stem+suffix); p=D/(label+suffix);p.write_bytes(b);files[suffix]={'bytes':len(b),'sha256':h(b)}
    rows.append({'label':label,'family':family,'original_member':stem,'files':files,'status_u64':r['result_u64'],'capacity':q['capacity'],'workspace_size':q['workspace_size'],'fill':q['workspace_fill'],'refused':not 0<r['core_u32']<=q['capacity']})
prereg={'status':'FROZEN_NOT_EXECUTED','scope':'explicit native classic compiler source candidate; no cold/installed/default adoption','selection':'all unique original B3 input SHA/capacity/workspace/fill; min/Q25/median/Q75/max successful source sizes (lex tie); first/last refusal source size if present; no scoring-based selection','source_archive_sha256':h(P.read_bytes()),'counts':counts,'cases':rows,'arm_order':['A','B','B','A','B','A','A','B'],'pairs':[[0,1],[3,2],[5,4],[6,7]],'repeat_each_arm':2,'original_owner_limits':{'qualification_seconds':180,'cleanup_seconds':3,'native_child_seconds':20,'native_cpu_seconds':10,'address_bytes':268435456},'image_A_sha256':'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','image_B_sha256':'1c06c5fd660b3e51abcf55cf51b172e7a39ae10a6e401add42ca54ca53819fbc','observer_sha256':'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30','quality':'all exact original status/input/output/header, candidate complete workspace/output/raw semantic payload equal paired baseline; raw native elapsed observation is retained but excluded from semantic equality; refusals exact output/header/status; host verifier check not timed within native child','adoption_bar':'ALL FOUR same-boot/host pairs have >=0.25 seconds aggregate native invocation wall saving; geometric paired ratios of wall and child CPU <=0.95; each family geomean native invocation wall and child CPU <=1.05; all exact quality; no pool or retries, any missing arm or boot change invalid, no default on PASS','native_entry_observation_separate':True,'host_verification_time_separate':True,'independent_vm_reference_cost':'separate original exact bounded semantic VM/reference on three previously complete fixtures, no change to 10M step budget, no credit from f39 materiality median scalar-casts refusal; not part of native speed bar','artifact_policy':'exact immutable source/image/input custody, before each arm prelaunch record remote, actual terminal raw semantic payload deduplicated only identical hashes plus exact 24-byte response headers and receipts, every terminal remote before next; environmental discontinuity inconclusive, no rerun'}
(D/'prereg.json').write_text(json.dumps(prereg,sort_keys=True,indent=2)+'\n')
zip_path=R/'timing-frozen-inputs.zip'
with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(D.iterdir()):z.write(p,p.name)
with zipfile.ZipFile(zip_path) as z:
 assert z.testzip() is None
 for p in D.iterdir():assert z.read(p.name)==p.read_bytes()
print(counts, 'cases',len(rows),'prereg',h((D/'prereg.json').read_bytes()),'zip',zip_path.stat().st_size,h(zip_path.read_bytes()))
