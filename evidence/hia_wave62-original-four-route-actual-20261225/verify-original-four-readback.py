"""Independent actual original four source/same-wheel route evidence readback."""
import gzip,hashlib,json,pathlib,zipfile
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;R=W/'original-four-proof';OLD=ROOT/'hia-wave57-original-four-route-proof-prep';JROOT=ROOT/'hia-wave62-native-author-tape-package-union';SOURCE=P('<temp>/W62/source');OUT=W/'original-four-readback';OUT.mkdir(exist_ok=False);sha=lambda b:hashlib.sha256(b).hexdigest();j=lambda b:json.loads(b);raw=lambda f:gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes();report=lambda f:j(raw(f));pins=j((JROOT/'FROZEN-SOURCE-TREE.json').read_bytes());wheel=j((JROOT/'sdist-wheel/REPORT.json').read_bytes());s=R/'source';i=R/'installed';sup=pins['source_support_sha256'];BIND=j((W/'FROZEN-BINDINGS.json').read_bytes());gen=sha((SOURCE/'tools/generate_hia_selfhost.py').read_bytes())
assert gen==BIND['current_author_api_sha256'] and pins['tree']==BIND['source_tree'] and sup==BIND['source_support_sha256']
def delta(a,b):return sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
for mode in ('source','installed'):
 d=R/mode;proc=j((d/'processes.json').read_bytes());assert len(proc)==5 and all(x['exit']==0 for x in proc)
 for q in proc:
  for k,v in q['logs'].items():assert len((d/(q['label']+'.'+k)).read_bytes())==v['bytes'] and sha((d/(q['label']+'.'+k)).read_bytes())==v['sha256']
# Independently bind exact old and current wheel physical rosters; count excludes the same 5 dist-info members.
def package_roster(jroot,expected_crc,expected_package):
    f=next((jroot/'sdist-wheel/wheels').glob('*.whl'));r=j((jroot/'sdist-wheel/REPORT.json').read_bytes())
    assert sha(f.read_bytes())==r['wheel']['sha256'] and r['wheel_members']==expected_crc
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None and len(z.namelist())==expected_crc and len(set(z.namelist()))==expected_crc
        package={n for n in z.namelist() if n.startswith('hepta/')}
        others=set(z.namelist())-package
    assert len(package)==expected_package
    return package,others
old_package,old_other=package_roster(ROOT/'hia-wave57-residual-plan-compatibility-joint',679,674)
new_package,new_other=package_roster(JROOT,687,682)
assert old_other==new_other=={'hia_core-0.3.0.dist-info/'+n for n in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD')}
assert old_package<new_package and new_package-old_package==set(wheel['actual_wheel_additions'])=={'hepta/'+n for n in ('hia_original_author_module_tape.hepta','hia_original_author_module_tape_frame.py','hia_original_author_module_tape_native.py','hia_original_author_root_tape.hepta','hia_original_author_root_tape_native.py','hia_original_author_span_tape.hepta','hia_original_author_span_tape_frame.py','hia_original_author_span_tape_native.py')}
for d in (s,i):
 owner=report(d/'pointer/owner.json');assert owner['returncode']==0 and owner['cleanup']['observed_echild'] and not owner['timed_out']
a=report(s/'pointer/observations/report.json');b=report(i/'pointer/observations/report.json');c=report(OLD/'original-four-proof/source/pointer/observations/report.json');assert delta(a,b)==['actual_package_mode'];assert delta(a,c)==sorted(['source_commit','source_tree','support_sha256','wheel_sha256','wheel_crc_members','source_members','package_exact_members']);assert a['source_tree']==pins['tree'] and a['support_sha256']==sup and a['wheel_sha256']==wheel['wheel']['sha256'] and a['wheel_crc_members']==687 and a['source_members']==5571 and c['source_members']==5558 and c['wheel_crc_members']==679 and c['package_exact_members']==674 and a['package_exact_members']==682 and a['prior_original_arenas_exact'];pointer={'source_installed_exact_except_origin':True,'prior_exact_except_current_binding_metadata':delta(a,c),'actual_arenas':len(a['arenas']),'actual_native_calls':a['actual_native_calls'],'raw_reports':{k:sha(raw(d/'pointer/observations/report.json')) for k,d in [('source',s),('installed',i)]}}
for d in (s,i):
 for f in (d/'pointer/observations').glob('*.wire'):assert f.read_bytes()==(OLD/'original-four-proof'/d.name/'pointer/observations'/f.name).read_bytes(),f
outcomes={}
for name,key in [('expression','current_source_support_sha256'),('join','source_support_sha256')]:
 a=report(s/(name+'.json.gz'));b=report(i/(name+'.json.gz'));c=report(OLD/'original-four-proof/source'/(name+'.json.gz'));assert delta(a,b)==['actual_package_origin'];assert delta(a,c)==sorted([key,'author_api_sha256']);assert a[key]==sup and a['author_api_sha256']==gen and c['author_api_sha256']==BIND['prior_W57_author_api_sha256'];outcomes[name]={'source_installed_exact_except_origin':True,'prior_exact_except_current_binding_metadata':delta(a,c),'source_raw_sha256':sha(raw(s/(name+'.json.gz'))),'installed_raw_sha256':sha(raw(i/(name+'.json.gz')))}
fixture=ROOT/'hia-diagnostic-v3-recovered-2032/prior-1993/fixtures';oldpath=OLD/'original-four-proof/source/line/REPORT.json';oldnormal=oldpath.read_bytes().replace(str(fixture).encode()+b'/',b'fixture://').replace(str(oldpath.parent).encode()+b'/',b'control://');oldline=j(oldnormal);oldctl=report(OLD/'original-four-proof/source/line-controls.json');line_raw={};linereports={}
for d in (s,i):
 f=d/'line/REPORT.json';b=f.read_bytes();v=b.replace(str(fixture).encode()+b'/',b'fixture://').replace(str(f.parent).encode()+b'/',b'control://');assert b'/workspace/scratch/' not in v and j(v)==oldline;assert report(d/'line-controls.json')==oldctl;line_raw[d.name]=v;linereports[d.name]={'original_raw_sha256':sha(b),'published_path_normalized_sha256':sha(v),'controls_raw_sha256':sha((d/'line-controls.json').read_bytes())}
assert line_raw['source']==line_raw['installed'];line={'all_prior_309_rows_and_18_controls_exact_after_only_path_prefix_normalization':True,'native_calls_each':oldline['native_calls'],'original_raw_reports':linereports}
manifest={};stored={};payload={}
def add(label,p,pub=None):
 original=p.read_bytes();o=raw(p);v=o if pub is None else pub;h=sha(v);key=stored.get(h)
 if key is None:
  key='raw/'+h+'.json.gz' if p.suffix in ('.json','.gz') else 'raw/'+h+'.bin.gz';stored[h]=key;payload[key]=gzip.compress(v,mtime=0)
 manifest[label]={'source_file_bytes':len(original),'source_file_sha256':sha(original),'original_raw_bytes':len(o),'original_raw_sha256':sha(o),'published_raw_bytes':len(v),'published_raw_sha256':h,'archive_member':key,'archive_member_sha256':sha(payload[key])}
for d in (s,i):
 for rel in ('pointer/observations/report.json','pointer/owner.json','expression.json.gz','join.json.gz','line-controls.json','processes.json'):add(d.name+'/'+rel,d/rel)
 add(d.name+'/line/REPORT.json',d/'line/REPORT.json',line_raw[d.name]);p=d/'pointer/owner.json.request.json';add(d.name+'/pointer/owner.json.request.json',p,p.read_bytes().replace(str(ROOT).encode()+b'/',b'qualification://'))
 for p in sorted((d/'pointer/observations').glob('*.wire')):add(d.name+'/pointer/observations/'+p.name,p)
 for p in (*d.glob('*.stdout'),*d.glob('*.stderr'),d/'pointer/stdout.log',d/'pointer/stderr.log'):add(d.name+'/'+str(p.relative_to(d)),p,p.read_bytes().replace(str(ROOT).encode()+b'/',b'qualification://'))
index={'scope':'actual_original_four_source_and_same_real_sdist_wheel_installed_reports','members':manifest,'deduplication':'identical published uncompressed bytes only, each original raw/file hash retained','no_reconstructed_receipts':True};index_raw=json.dumps(index,sort_keys=True,indent=2).encode();path=OUT/'ORIGINAL-FOUR-RAW.zip'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as z:
 for n,b in sorted(payload.items()):z.writestr(n,b)
 z.writestr('MANIFEST.json',index_raw)
with zipfile.ZipFile(path) as z:
 assert z.testzip() is None and len(z.namelist())==len(payload)+1
 for label,m in manifest.items():
  b=z.read(m['archive_member']);assert sha(b)==m['archive_member_sha256'];v=gzip.decompress(b);assert sha(v)==m['published_raw_sha256'] and len(v)==m['published_raw_bytes']
summary={'status':'WAVE62_ORIGINAL_FOUR_SOURCE_AND_SAME_SDIST_WHEEL_INSTALLED_ALL_PASS','source_tree':pins['tree'],'source_support_sha256':sup,'wheel_sha256':wheel['wheel']['sha256'],'actual_process_groups':10,'actual_wheel_crc_members':687,'prior_wave57_direct_actual_reference':True,'pointer':pointer,**outcomes,'line':line,'archive':{'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),'unique_payload_members':len(payload),'actual_readback_entries':len(manifest)},'current_cold_gate_claimed':False,'default_changed':False,'whole_native_delivery':False};(OUT/'ORIGINAL-FOUR-READBACK.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True,indent=2))
