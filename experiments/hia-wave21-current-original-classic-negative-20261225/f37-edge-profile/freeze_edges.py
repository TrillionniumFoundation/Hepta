"""Freeze measured caller groups before any source replacement; no timing."""
import ast,collections,hashlib,json,sys,zipfile
from fractions import Fraction
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;S=R.parent.parent/'hia-wave21-native-ingress-layout-joint/source';sys.path.insert(0,str(S));import tools.generate_hia_selfhost as g
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
A=ast.parse(g.source_program()).body;counts=collections.Counter();fixture_rows=[];manifest={}
pub=D/'publish';pub.mkdir();zpath=pub/'raw.zip'
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for name in ('names-minimum','names-median','scalar-casts-minimum'):
  d=Path('/tmp')/f'hia-f37-profile-{name}';r=read(d/'result.json');o=read(d/'owner.json')
  assert r['status']=='PASS_EXACT_ORIGINAL_EDGE_COUNT' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
  assert r['f37_calls']==r['complete_extent_count'] and r['out_of_extent_count']==0
  assert h((d/'actual-output.bin').read_bytes())==r['full_output_sha256'] and h((d/'actual-workspace.bin').read_bytes())==r['full_workspace_sha256']
  assert (d/'actual-output.bin').read_bytes()==(R/'actual'/name/'actual-output.bin').read_bytes() and (d/'actual-workspace.bin').read_bytes()==(R/'actual'/name/'actual-workspace.bin').read_bytes()
  counts.update(r['caller_counts']);fixture_rows.append(r)
  for p in sorted(d.iterdir()):
   if p.is_file():key=f'{name}/{p.name}';b=p.read_bytes();z.write(p,key);manifest[key]={'bytes':len(b),'sha256':h(b)}
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None and set(z.namelist())==set(manifest)
 for key,p in manifest.items():b=z.read(key);assert len(b)==p['bytes'] and h(b)==p['sha256']
stats=[]
for i,f in enumerate(A):
 sites=sum(1 for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='get')
 if sites:stats.append({'core':f'f{i}','author':f.name,'sites':sites,'actual_calls':counts[f'f{i}'],'ordinal':i})
assert sum(x['sites'] for x in stats)==249 and sum(counts.values())==10615
rank=sorted(stats,key=lambda x:(-Fraction(x['actual_calls'],x['sites']),x['ordinal']))
selected=[];sites=0;coverage=0
for row in rank:
 if sites+row['sites']>32:break
 selected.append(row);sites+=row['sites'];coverage+=row['actual_calls']
 if coverage*100>=85*sum(counts.values()):break
assert sites==26 and coverage==9267 and coverage*100>=85*sum(counts.values())
for f in fixture_rows:f['selected_calls']=sum(f['caller_counts'].get(x['core'],0) for x in selected)
report={'status':'FROZEN_TARGET_BEFORE_SOURCE_EDIT','selection_rule':'descending exact actual call count / static author get callsites (rational comparison), function ordinal tie; shortest prefix reaching >=85% aggregate measured count within 32 source sites; stop if unreachable','original_source_sha256':'30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35','observed_completed_calls':sum(counts.values()),'selected_callsite_count':sites,'selected_actual_calls':coverage,'unselected_callsite_count':249-sites,'ranked_groups':rank,'selected_groups':selected,'fixture_results':fixture_rows,'raw_archive_sha256':h(zpath.read_bytes()),'raw_archive_bytes':zpath.stat().st_size,'raw_manifest':manifest,'no_native_count_timing_inference':True,'excluded_previous_scalar_casts_median_budget_refusal':True,'original_default_unchanged':True}
j(pub/'frozen-target.json',report);print(report['status'],sites,coverage,report['raw_archive_bytes'],report['raw_archive_sha256'])
