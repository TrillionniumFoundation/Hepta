"""Independent byte and record readback of actual source/from-sdist-installed selected routes."""
import gzip,hashlib,io,json,pathlib,zipfile
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parents[1];R=W/'six-route-proof';OLD=W.parent/'wave18-preview';OUT=W/'joint-readback';OUT.mkdir(exist_ok=False);sha=lambda b:hashlib.sha256(b).hexdigest();j=lambda b:json.loads(b);raw=lambda f:gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes();report=lambda f:j(raw(f));pins=j((W/'joint-source-tree.json').read_bytes());wheel=j((W/'sdist-wheel/REPORT.json').read_bytes());s=R/'source';i=R/'installed';sup=pins['source_support_sha256'];gen=sha((W/'source/tools/generate_hia_selfhost.py').read_bytes())
def delta(a,b):return sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
for mode in ('source','installed'):
 d=R/mode;proc=j((d/'processes.json').read_bytes());assert len(proc)==8 and all(x['exit']==0 for x in proc)
 for q in proc:
  for k,v in q['logs'].items(): assert len((d/(q['label']+'.'+k)).read_bytes())==v['bytes'] and sha((d/(q['label']+'.'+k)).read_bytes())==v['sha256']
for d in (s,i):
 owner=report(d/'pointer/owner.json');assert owner['returncode']==0 and owner['cleanup']['observed_echild'] and not owner['timed_out']
a=report(s/'pointer/observations/report.json');b=report(i/'pointer/observations/report.json');c=report(OLD/'pointer-proof/source/observations/report.json');assert delta(a,b)==['actual_package_mode'];assert delta(a,c)==sorted(['package_exact_members','source_commit','source_members','source_tree','support_sha256','wheel_crc_members','wheel_sha256']);assert a['source_tree']==pins['tree'] and a['support_sha256']==sup and a['wheel_sha256']==wheel['wheel']['sha256'] and a['wheel_crc_members']==632 and a['prior_original_arenas_exact'];pointer={'source_installed_exact_except_origin':True,'prior_exact_except_current_binding_metadata':delta(a,c),'actual_arenas':len(a['arenas']),'actual_native_calls':a['actual_native_calls'],'raw_reports':{k:sha(raw(d/'pointer/observations/report.json')) for k,d in [('source',s),('installed',i)]}}
for d in (s,i):
 for f in (d/'pointer/observations').glob('*.wire'):
  assert f.read_bytes()==(OLD/'pointer-proof'/d.name/'observations'/f.name).read_bytes(),f
outcomes={}
for name,prior,key in [('expression',ROOT/'hia-wave18-preview-expression-proof/source-api.json.gz','current_source_support_sha256'),('join',ROOT/'hia-wave18-join-joint-proof/source-proof.json.gz','source_support_sha256'),('seven',ROOT/'hia-wave18-seven-author-package-sdist/source-proof.json.gz','source_support_sha256')]:
 a=report(s/(name+'.json.gz'));b=report(i/(name+'.json.gz'));c=report(prior);assert delta(a,b)==['actual_package_origin'];assert delta(a,c)==sorted([key,'author_api_sha256']);assert a[key]==sup and a['author_api_sha256']==gen;outcomes[name]={'source_installed_exact_except_origin':True,'prior_exact_except_current_binding_metadata':delta(a,c),'source_raw_sha256':sha(raw(s/(name+'.json.gz'))),'installed_raw_sha256':sha(raw(i/(name+'.json.gz')))}
# Normalize only explicit fixture or generated control path prefixes; all other values remain unchanged.
fixture=ROOT/'hia-diagnostic-v3-recovered-2032/prior-1993/fixtures';oldline=report(OLD/'public/joint-line-ACTUAL-MATRIX.json.gz');oldctl=report(OLD/'public/joint-line-VERSION-CONTROLS.json');line_raw={};linereports={}
for d in (s,i):
 f=d/'line/REPORT.json';b=f.read_bytes();v=b.replace(str(fixture).encode()+b'/',b'fixture://').replace(str(f.parent).encode()+b'/',b'control://');assert b'/workspace/scratch/' not in v and j(v)==oldline;ctl=report(d/'line-controls.json');assert ctl==oldctl;line_raw[d.name]=v;linereports[d.name]={'original_raw_sha256':sha(b),'published_path_normalized_sha256':sha(v),'controls_raw_sha256':sha((d/'line-controls.json').read_bytes())}
assert line_raw['source']==line_raw['installed'];line={'all_prior_309_rows_and_18_controls_exact_after_only_path_prefix_normalization':True,'native_calls_each':oldline['native_calls'],'original_raw_reports':linereports}
canonical={};prev=ROOT/'hia-wave17-canonical-ast-profile-prep';same_module=set();same_canon=set();legacy={}
for d in (s,i):
 for rt in ('312','314'):
  p=d/('canonical'+rt);q=prev/('actual'+rt);a=report(p/'canonical-receipt.json.gz');b=report(q/'canonical-receipt.json.gz');assert delta(a,b)==['source_support_sha256'] and a['source_support_sha256']==sup;assert raw(p/'canonical-module.json.gz')==raw(q/'canonical-module.json.gz');assert raw(p/'original-legacy-receipts.json.gz')==raw(q/'original-legacy-receipts.json.gz');same_module.add(sha(raw(p/'canonical-module.json.gz')));same_canon.add(sha(raw(p/'canonical-receipt.json.gz')));legacy[(d.name,rt)]=sha(raw(p/'original-legacy-receipts.json.gz'));canonical[d.name+rt]={name:{'gzip_sha256':sha((p/name).read_bytes()),'raw_sha256':sha(raw(p/name))} for name in ('canonical-module.json.gz','canonical-receipt.json.gz','original-legacy-receipts.json.gz')}
assert len(same_module)==len(same_canon)==1 and legacy['source','312']==legacy['installed','312'] and legacy['source','314']==legacy['installed','314'] and legacy['source','312']!=legacy['source','314'];assert len(j(raw(s/'canonical312/canonical-receipt.json.gz'))['canonical_event_ledger'])==4218
# Preserve complete actual raw reports without duplicating identical raw content across profiles. For each input identity, keep original compressed file hash separately; path-redact only known operator paths for receipt/log records.
manifest={};stored={};payload={}
def add(label,p,pub=None):
 original=p.read_bytes();o=raw(p);v=o if pub is None else pub;h=sha(v);key=stored.get(h)
 if key is None:
  key='raw/'+h+'.json.gz' if p.suffix in ('.json','.gz') else 'raw/'+h+'.bin.gz';stored[h]=key;payload[key]=gzip.compress(v,mtime=0)
 manifest[label]={'source_file_bytes':len(original),'source_file_sha256':sha(original),'original_raw_bytes':len(o),'original_raw_sha256':sha(o),'published_raw_bytes':len(v),'published_raw_sha256':h,'archive_member':key,'archive_member_sha256':sha(payload[key])}
for d in (s,i):
 for rel in ('pointer/observations/report.json','pointer/owner.json','expression.json.gz','join.json.gz','line-controls.json','canonical312/summary.json','canonical312/canonical-module.json.gz','canonical312/canonical-receipt.json.gz','canonical312/original-legacy-receipts.json.gz','canonical314/summary.json','canonical314/canonical-module.json.gz','canonical314/canonical-receipt.json.gz','canonical314/original-legacy-receipts.json.gz','seven.json.gz','processes.json'):
  add(d.name+'/'+rel,d/rel)
 add(d.name+'/line/REPORT.json',d/'line/REPORT.json',line_raw[d.name]);p=d/'pointer/owner.json.request.json';add(d.name+'/pointer/owner.json.request.json',p,p.read_bytes().replace(str(ROOT).encode()+b'/',b'qualification://'))
 for p in sorted((d/'pointer/observations').glob('*.wire')):add(d.name+'/pointer/observations/'+p.name,p)
 for p in (*d.glob('*.stdout'),*d.glob('*.stderr'),d/'pointer/stdout.log',d/'pointer/stderr.log'):
  add(d.name+'/'+str(p.relative_to(d)),p,p.read_bytes().replace(str(ROOT).encode()+b'/',b'qualification://'))
index={'scope':'actual_complete_six_route_source_and_same_real_sdist_wheel_installed_reports','members':manifest,'deduplication':'identical published uncompressed bytes only, every original raw and file hash retained','no_reconstructed_receipts':True};index_raw=(json.dumps(index,sort_keys=True,indent=2)+'\n').encode();path=OUT/'JOINT-ROUTES-RAW.zip'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as z:
 for n,b in sorted(payload.items()):z.writestr(n,b)
 z.writestr('MANIFEST.json',index_raw)
with zipfile.ZipFile(path) as z:
 assert z.testzip() is None and len(z.namelist())==len(payload)+1 and z.read('MANIFEST.json')==index_raw
 for label,m in manifest.items():
  b=z.read(m['archive_member']);assert sha(b)==m['archive_member_sha256'];u=gzip.decompress(b);assert sha(u)==m['published_raw_sha256'] and len(u)==m['published_raw_bytes']
summary={'status':'JOINT_ACTUAL_SIX_SOURCE_AND_SAME_SDIST_WHEEL_INSTALLED_ALL_PASS','source_tree':pins['tree'],'source_support_sha256':sup,'wheel_sha256':wheel['wheel']['sha256'],'process_groups_actual':16,'pointer':pointer,**outcomes,'line':line,'canonical':canonical,'all_four_canonical_module_raw_exact':next(iter(same_module)),'all_four_canonical_receipt_raw_exact':next(iter(same_canon)),'original_legacy_314_not_retagged':True,'archive':{'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),'unique_payload_members':len(payload),'actual_readback_entries':len(manifest)},'current_cold_gate_claimed':False,'default_changed':False,'whole_native_delivery':False}
(OUT/'JOINT-ROUTE-READBACK.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k not in ('canonical','pointer','line','expression','join','seven')},indent=2))
