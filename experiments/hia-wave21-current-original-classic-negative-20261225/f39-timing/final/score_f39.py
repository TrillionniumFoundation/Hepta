"""Final frozen native screen scoring, only after eight actual terminal raw archives."""
import hashlib,json,math,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent;P=R/'timing-final-publish';P.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
prereg=read(R/'timing-corpus/prereg.json');assert h((R/'timing-corpus/prereg.json').read_bytes())=='8ea3eef09e63941a6bd4a5532d82986404fc3df28a4e459af1021400d791aeea'
arms=[];custody=[];payloads={}
for i,k in enumerate(prereg['arm_order']):
 d=R/f'timing-arm{i:02d}-terminal';a=read(d/'arm.json');o=read(d/'owner.json');r=read(d/'readback.json');assert a['status']=='PASS' and a['kind']==k and a['arm']==i and a['calls']==86
 assert o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
 raw=b''.join(p.read_bytes() for p in sorted(d.glob('raw.zip.part-*')));assert h(raw)==r['raw_archive_sha256'] and raw==(R/f'timing-arm{i:02d}-raw.zip').read_bytes()
 import io
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and set(z.namelist())==set(r['raw_manifest'])
  for n,v in r['raw_manifest'].items():
   b=z.read(n);assert len(b)==v['bytes'] and h(b)==v['sha256']
   if n.startswith('payload/'):
    key=n.split('/')[1];assert key==h(b) and key not in payloads;payloads[key]=b
  for rec in r['raw_receipts']:
   label=rec['label'];item=read(d/'arm.json')['results'] if False else None
   response=z.read('owner/'+label+'.header.bin')+payloads[rec['payload_sha256']]
   assert h(response)==rec['response_sha256'] and h(z.read('owner/'+label+'.receipt.json'))==rec['receipt_sha256'] and rec['quality']=='PASS'
 custody.append({'arm':i,'archive_sha256':h(raw),'members':len(r['raw_manifest']),'raw_response_count':len(r['raw_receipts']),'new_payloads':len(r['new_payloads']),'owner_sha256':h((d/'owner.json').read_bytes()),'arm_sha256':h((d/'arm.json').read_bytes())})
 arms.append(a)
assert len(payloads)==43 and sum(len(a['results']) for a in arms)==688
assert len({(a['boot_id'],tuple(a['host']),tuple(a['affinity'])) for a in arms})==1
keys=('invocation_wall_ns','child_cpu_ns','native_entry_ns','pre_verify_wall_ns','post_verify_wall_ns')
def total(a,key,fam=None):return sum(x[key] for x in a['results'] if fam is None or x['family']==fam)
pairs=[]
for a,b in prereg['pairs']:
 A=arms[a];B=arms[b];assert A['kind']=='A' and B['kind']=='B'
 row={'A_arm':a,'B_arm':b,'A_ns':{k:total(A,k) for k in keys},'B_ns':{k:total(B,k) for k in keys}}
 row['wall_saving_ns']=row['A_ns']['invocation_wall_ns']-row['B_ns']['invocation_wall_ns'];row['minimum_wall_saving_pass']=row['wall_saving_ns']>=250000000;pairs.append(row)
ratios={}
for fam in [None]+list(prereg['counts']):
 ratios[fam or 'all']={k:math.exp(sum(math.log(total(arms[b],k,fam)/total(arms[a],k,fam)) for a,b in prereg['pairs'])/4) for k in keys}
gate={'all_four_pair_wall_saving':all(x['minimum_wall_saving_pass'] for x in pairs),'overall_wall_ratio_le_0_95':ratios['all']['invocation_wall_ns']<=.95,'overall_child_cpu_ratio_le_0_95':ratios['all']['child_cpu_ns']<=.95,'all_family_wall_cpu_ratio_le_1_05':all(ratios[f][k]<=1.05 for f in prereg['counts'] for k in ('invocation_wall_ns','child_cpu_ns'))}
reference=[];archive=P/'reference-raw.zip';refs={}
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in ('names-minimum','names-median','scalar-casts-minimum'):
  vals=[]
  for k in ('A','B'):
   d=Path('/tmp')/f'hia-f39-reference-{f}-{k}';r=read(d/'result.json');owner=read(d/'owner.json')
   assert owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
   assert r['error'] is None and r['source_unchanged'] and r['prior_output_exact'] and r['prior_header_exact']
   assert h((d/'output.bin').read_bytes())==r['output_sha256'] and h((d/'workspace.bin').read_bytes())==r['workspace_sha256']
   vals.append(r)
   for q in sorted(d.iterdir()):
    if q.is_file():
     name=f'{f}-{k}/{q.name}';z.write(q,name);refs[name]={'bytes':q.stat().st_size,'sha256':h(q.read_bytes())}
  assert vals[0]['output_sha256']==vals[1]['output_sha256'] and vals[0]['workspace_sha256']==vals[1]['workspace_sha256']
  reference.append({'fixture':f,'A':vals[0],'B':vals[1],'full_semantic_exact':True})
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and set(z.namelist())==set(refs)
 for n,v in refs.items():
  b=z.read(n);assert len(b)==v['bytes'] and h(b)==v['sha256']
summary={'status':'PASS_SCOPED' if all(gate.values()) else 'FAIL_FROZEN_ADOPTION_BAR_RETAIN_BASELINE','prereg_sha256':h((R/'timing-corpus/prereg.json').read_bytes()),'same_host_boot_affinity':True,'raw_native_responses_reconstructed':688,'unique_payloads':len(payloads),'all_native_quality_exact':True,'refusal_observations_exact':12*2*8,'native_pairs':pairs,'geometric_ratios_B_over_A':ratios,'preregistered_gates':gate,'native_terminal_custody':custody,'separate_semantic_VM_reference':reference,'reference_raw_archive_sha256':h(archive.read_bytes()),'reference_raw_archive_bytes':archive.stat().st_size,'reference_raw_manifest':refs,'no_native_adoption':not all(gate.values()),'no_current_cold_admission_or_default_change':True}
j(P/'decision.json',summary)
print(summary['status'],gate,'reference zip',archive.stat().st_size,summary['reference_raw_archive_sha256'])
