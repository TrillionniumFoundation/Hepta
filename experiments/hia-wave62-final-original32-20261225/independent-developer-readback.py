from pathlib import Path
import hashlib,json,gzip,zipfile
W=Path(__file__).resolve().parents[1]; D=W/'developer-routes'; O=W/'developer-publication'; R=Path('<extracted>/hia_core-0.3.0'); I=W/'sdist-wheel/installed'
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda b:json.loads(b)
pack=lambda v:(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
meta=lambda b:{'sha256':H(b),'bytes':len(b)}
read=lambda p:J(p.read_bytes())
labels=['canonical-312','canonical-314','seven','ingress-312','ingress-314','eight','branch','compose13','compose14','statement15','residual15','combined16','operation17','envelope18','envelope19']
support='18de382b0be8a83cf41228b91f41576b79530c3ab758bba1395ab64ed1b17660'
tree=read(W/'FROZEN-SOURCE-TREE.json'); assert tree['tree']=='c714fa07a60b70635bb0bc85c89248d2e9fc7193' and tree['source_support_sha256']==support
wr=read(W/'sdist-wheel/REPORT.json'); sr=read(W/'sdist-wheel/SDIST-READBACK.json'); ref=read(W/'sdist-wheel/FULL-VALIDATOR-REFUSAL.json')
assert wr['all_205_resources'] and wr['all_45_direct_data'] and wr['source_pins']==5570 and wr['wheel_members']==687 and sr['regular']==3524 and sr['source_support_present_count']==2367 and sr['source_support_missing_count']==3203 and ref['partial_source_admitted'] is False
assert H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==support
def digest_raw(p):
 h=hashlib.sha256();n=0;tail=b''
 with gzip.open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1<<20),b''):
   h.update(chunk);n+=len(chunk);assert b'/workspace/scratch/' not in tail+chunk and b'<extracted>/' not in tail+chunk;tail=chunk[-64:]
 return {'raw_sha256':h.hexdigest(),'raw_bytes':n}
def exact_raw(x,y):
 with gzip.open(x,'rb') as a,gzip.open(y,'rb') as b:
  while True:
   p,q=a.read(1<<20),b.read(1<<20)
   if p!=q:return False
   if not p:return True
origins={}
for mode,p in [('source',R),('installed',I)]:
 d=D/mode; rec=read(d/'processes.json')
 assert [x['label'] for x in rec]==labels and all(x['exit']==0 for x in rec)
 for x in rec:
  for k,v in x['logs'].items():assert meta((d/(x['label']+'.'+k)).read_bytes())==v
 for l in ['ingress-312','ingress-314','compose13','statement15','combined16','envelope18','envelope19']:
  rt=read(d/l/'runtime.json');assert Path(rt['actual_generator_origin'])==R/'tools/generate_hia_selfhost.py'
  assert Path(rt['actual_package_origin'])==p/({'compose13':'hepta/hia_original_author_source_layout_native.py','statement15':'hepta/hia_original_author_source_statement_action_native.py','combined16':'hepta/hia_original_author_source_statement_residual_native.py','envelope18':'hepta/hia_original_author_source_envelope_native.py','envelope19':'hepta/hia_original_author_source_envelope_native.py'}.get(l,'hepta/hia_original_author_source_native.py'))
  gz=(d/l/'REPORT.json.gz').read_bytes();assert H(gz)==rt['compressed_sha256'] and digest_raw(d/l/'REPORT.json.gz')['raw_sha256']==rt['raw_sha256']
 for l in ['canonical-312','canonical-314','seven']:
  obs=read(d/(l+'-observer.json'));assert obs['actual_package_origin']==('source' if mode=='source' else 'isolated-installed') and obs['declared_full_support_sha256']==support and obs['actual_present_exact']==2367 and obs['actual_missing_full_source_members']==3203 and obs['full_source_admitted'] is False
  for x in obs['actual_imported_modules_exact']:
   q=(p if x['module'].split('.')[0]=='hepta' else R)/x['relative_path'];assert q.is_dir() if x['origin_kind']=='exact_namespace' else H(q.read_bytes())==x['sha256']
  for k,v in obs['actual_report_hashes'].items():
   f=d/'seven.json.gz' if l=='seven' else d/l/k;b=f.read_bytes();assert H(b)==v['gzip_sha256'] and H(gzip.decompress(b))==v['raw_sha256']
 origins[mode]={'canonical_and_seven_observed_import_paths_exact':True,'ingress_13_statement15_combined16_envelope18_19_runtime_origins_exact':True,'branch_and_eight_explicit_origin':True,'compose14_residual15_operation17_command_bound_no_raw_origin_field':True,'operation17_direct_qualifier_checks_all_import_origins':True}
pairs={};gz_meta={};allowed={'branch/REPORT.json.gz','eight/eight.json.gz','seven.json.gz'}
for x in sorted((D/'source').rglob('*.gz')):
 n=x.relative_to(D/'source').as_posix();y=D/'installed'/n
 if n in allowed:
  a,b=gzip.decompress(x.read_bytes()),gzip.decompress(y.read_bytes());ja,jb=J(a),J(b);assert ja.pop('actual_package_origin')=='source' and jb.pop('actual_package_origin')=='isolated-installed' and ja==jb
  eq=False
 else:
  assert exact_raw(x,y),n;eq=True
 ma,mb=digest_raw(x),digest_raw(y)
 pairs[n]={'source_raw_sha256':ma['raw_sha256'],'installed_raw_sha256':mb['raw_sha256'],'raw_exact':eq,'only_difference':'actual_package_origin' if n in allowed else None}
 for file,raw in [(x,ma),(y,mb)]:gz_meta[file.relative_to(W).as_posix()]=raw
assert len(pairs)==22
assert pairs['canonical-312/canonical-module.json.gz']['source_raw_sha256']==pairs['canonical-314/canonical-module.json.gz']['source_raw_sha256']=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6'
assert pairs['canonical-312/canonical-receipt.json.gz']['source_raw_sha256']==pairs['canonical-314/canonical-receipt.json.gz']['source_raw_sha256']
assert pairs['canonical-312/original-legacy-receipts.json.gz']['source_raw_sha256']=='ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83'
assert pairs['canonical-314/original-legacy-receipts.json.gz']['source_raw_sha256']=='d40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89'
refs={'compose13/REPORT.json.gz':W.parent/'hia-wave25-original-author-layout-compose-prep/actual-overlay312/REPORT.json.gz','compose14/REPORT.json.gz':W.parent/'hia-author-inline-branch-prep/compose14-proof/REPORT.json.gz','ingress-312/REPORT.json.gz':W.parent/'hia-wave24-original-author-package-prep/actual-corrected-source312/REPORT.json.gz','ingress-314/REPORT.json.gz':W.parent/'hia-wave24-original-author-package-prep/actual-corrected-source314/REPORT.json.gz'}
refs.update({'statement15/REPORT.json.gz':W.parent/'hia-wave28-native-statement-live-compose-prep/actual-overlay312/REPORT.json.gz','residual15/REPORT.json.gz':W.parent/'hia-author-residual-expression-classifier-prep/live-proof/REPORT.json.gz','combined16/REPORT.json.gz':W.parent/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz'})
refs.update({'operation17/REPORT.json.gz':W.parent/'hia-author-memo-operation-materializer-prep/live-proof/REPORT.json.gz','envelope18/REPORT.json.gz':W.parent/'hia-wave34-native-envelope-live-compose-prep/actual-overlay18/REPORT.json.gz','envelope19/REPORT.json.gz':W.parent/'hia-wave34-native-envelope-live-compose-prep/actual-overlay19/REPORT.json.gz','envelope18/ACTUAL-SELECTED-RAW-CORE.json.gz':W.parent/'hia-wave34-native-envelope-live-compose-prep/actual-overlay18/ACTUAL-SELECTED-RAW-CORE.json.gz','envelope19/ACTUAL-SELECTED-RAW-CORE.json.gz':W.parent/'hia-wave34-native-envelope-live-compose-prep/actual-overlay19/ACTUAL-SELECTED-RAW-CORE.json.gz'})
for n,p in refs.items():assert digest_raw(p)['raw_sha256']==pairs[n]['source_raw_sha256'],n
assert pairs['operation17/REPORT.json.gz']['source_raw_sha256']=='79fdfa682dd5af2a4099adbdb2b2ff4bfeb5545c12264682c9be36974fb9a7a7'
assert pairs['envelope18/REPORT.json.gz']['source_raw_sha256']=='0c42646d4e144b743c73f885912dba4e11eee56932e295de47b6c45106377457'
assert pairs['envelope19/REPORT.json.gz']['source_raw_sha256']=='862c65994592a86777ef2fdca9813eff769b90185fef284c2af6b7f2dc359b70'
assert pairs['envelope18/ACTUAL-SELECTED-RAW-CORE.json.gz']['source_raw_sha256']==pairs['envelope19/ACTUAL-SELECTED-RAW-CORE.json.gz']['source_raw_sha256']=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'

prior=W.parent/'hia-wave33-operation-envelope-joint/developer-routes'
prior_pair_changes={}
for mode in ('source','installed'):
 for n in pairs:
  old=prior/mode/n
  assert old.is_file(),old
  a,b=gzip.decompress(old.read_bytes()),gzip.decompress((D/mode/n).read_bytes())
  if a==b:prior_pair_changes[mode+'/'+n]=[];continue
  ja,jb=J(a),J(b);assert isinstance(ja,dict) and isinstance(jb,dict)
  changes={k for k in set(ja)|set(jb) if ja.get(k)!=jb.get(k)}
  expected={'source_support_sha256'} if n.endswith('canonical-receipt.json.gz') else {'source_support_sha256','author_api_sha256'} if n in allowed else set()
  assert changes==expected,(mode,n,changes,expected)
  assert jb['source_support_sha256']==support
  if 'author_api_sha256' in changes:assert jb['author_api_sha256']=='4e2d0fdfe48669922d96fb182d82e0971f3c22688f67053bf5e3eba1149cf764'
  prior_pair_changes[mode+'/'+n]=sorted(changes)
prior57=W.parent/'hia-wave57-residual-plan-compatibility-joint'
prior57_pair_changes={}
for mode in ('source','installed'):
 for n in pairs:
  old=(prior57/'module-proof-prep'/('targeted-'+mode+'-first')/n) if n.startswith('residual15/') else prior57/'developer-routes'/mode/n
  assert old.is_file(),old
  a,b=gzip.decompress(old.read_bytes()),gzip.decompress((D/mode/n).read_bytes())
  if a==b:prior57_pair_changes[mode+'/'+n]=[];continue
  ja,jb=J(a),J(b);assert isinstance(ja,dict) and isinstance(jb,dict)
  changes={k for k in set(ja)|set(jb) if ja.get(k)!=jb.get(k)}
  expected={'source_support_sha256'} if n.endswith('canonical-receipt.json.gz') else {'source_support_sha256','author_api_sha256'} if n in allowed else set()
  assert changes==expected,(mode,n,changes,expected)
  assert ja['source_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380' and jb['source_support_sha256']==support
  if 'author_api_sha256' in changes:assert ja['author_api_sha256']=='adde843b4fc56cfbfea99df5fc032e22d00b22689066898f8d6aa83a0c60524c' and jb['author_api_sha256']=='4e2d0fdfe48669922d96fb182d82e0971f3c22688f67053bf5e3eba1149cf764'
  prior57_pair_changes[mode+'/'+n]=sorted(changes)
br=read(D/'source/branch/SUMMARY.json');assert br['actual_native_branch_arm_calls']==1360 and br['actual_prior_layout_calls']==19924 and br['actual_total_layout_calls']==21284
c=read(D/'source/compose14/SUMMARY.json');assert c['actual_branch_calls']==1360 and c['actual_layout_calls']==19924 and c['actual_total_layout_calls']==21284
provenance={'status':'ACTUAL_WAVE62_30_DEVELOPER_ROUTES_INDEPENDENT_READBACK_PASS','source_tree':tree,'actual_sdist':wr['sdist'],'actual_wheel':wr['wheel'],'actual_processes':30,'preserved_negative_preflights':0,'prior_wave33_metadata_only_changes':prior_pair_changes,'prior_wave57_metadata_only_changes':prior57_pair_changes,'selection_origin_observations':origins,'actual_source_installed_raw_pairs':pairs,'prior_exact_raw_reports':{n:pairs[n]['source_raw_sha256'] for n in refs},'actual_original_full_validator_refusal':ref,'whole_native_delivery':False,'current_cold_admission':False,'default_changed':False,'actual_installed_branch_route':'direct unchanged current qualifier; corrected import order in current source, no preloader'}
O.mkdir(exist_ok=True);(O/'READBACK.json').write_bytes(pack(provenance))
files=sorted([p for p in D.rglob('*') if p.is_file() and not p.is_symlink() and 'home' not in p.relative_to(D).parts and 'tmp' not in p.relative_to(D).parts]+list(W.glob('developer-*.log'))+[W/'prep'/n for n in ['observe_wave62_sdist.py','run-wave62-developer-routes.py','independent-developer-readback.py','PRIOR-IMMUTABLE-MANIFESTS.json']]+[W/'sdist-wheel'/n for n in ['FULL-VALIDATOR-REFUSAL.json','EXTRACTED-READBACK.json']]+[W/'FROZEN-SOURCE-TREE.json',O/'READBACK.json'])
remote_pins=read(W/'prep/PRIOR-IMMUTABLE-MANIFESTS.json');assert all(x['match'] for x in remote_pins)
known={}
for x in remote_pins:
 p=W.parent/x['local'];assert H(p.read_bytes())==x['localSHA'];m=read(p)
 base={k:x[k] for k in ('pr','ref','path','remote_git_blob','localSHA')}
 if x['pr'] in (2196,2211):
  arc=p.parent/'archive.zip';assert meta(arc.read_bytes())==m['archive']
  with zipfile.ZipFile(arc) as z:
   for r in m['members']:
    if not r['path'].startswith('payloads/'):continue
    data=z.read(r['path']);assert meta(data)=={k:r[k] for k in ('bytes','sha256')}
    known[H(data)]={**base,'archive_sha256':m['archive']['sha256'],'archive_member':r['path'],'metadata':meta(data)}
 else:
  donors={
   2205:[('actual-overlay312/REPORT.json.gz',refs['statement15/REPORT.json.gz'])],
   2208:[('REPORT.json.gz',refs['residual15/REPORT.json.gz'])],
   2210:[('actual-corrected-overlay312/REPORT.json.gz',refs['combined16/REPORT.json.gz'])],
   2219:[('REPORT.json.gz',refs['operation17/REPORT.json.gz'])],
   2236:[('actual-overlay'+v+'/'+n,refs['envelope'+v+'/'+n]) for v in ('18','19') for n in ('REPORT.json.gz','ACTUAL-SELECTED-RAW-CORE.json.gz')]}
  for n,donor in donors[x['pr']]:
   r=m if x['pr'] in (2208,2219) else next(r for r in m['artifacts'] if r['original_path']==n)
   b=donor.read_bytes();offset=0
   for row in r['parts']:
    part=row.get('path',row.get('name'));data=b[offset:offset+row['bytes']];offset+=len(data)
    assert meta(data)=={k:row[k] for k in ('bytes','sha256')}
    if (p.parent/part).is_file():assert (p.parent/part).read_bytes()==data
   assert offset==len(b)==r.get('bytes',len(b)) and H(b)==r.get('sha256',r.get('report_gzip_sha256'))
   known[H(b)]={**base,'artifact_name':n,'parts':r['parts'],'metadata':meta(b)}
# W33 prior archive verified from exact remote #2239 metadata.
p=W.parent/'hia-wave33-operation-envelope-joint/developer-publication/ARCHIVE-MANIFEST.json'
assert H(p.read_bytes())=='9fce1269b594622fe26c2dc5be7745d677bc75ca2fe67eeb07098008c39c79f8'
m=read(p);arc=p.parent/'archive.zip';assert meta(arc.read_bytes())==m['archive']
with zipfile.ZipFile(arc) as z:
 for row in m['members']:
  if not row['path'].startswith('payloads/'):continue
  data=z.read(row['path']);assert meta(data)=={k:row[k] for k in ('bytes','sha256')}
  known[H(data)]={'pr':2239,'ref':'edc84a26417d0dc3fe45be78fdb2ba20b70776b0','path':'experiments/hia-wave33-combined19-author-delivery-20261225/developer-30/ARCHIVE-MANIFEST.json','remote_git_blob':'0a5d817c2092136c5c5c6ba91d012d3b487c6cfe','localSHA':H(p.read_bytes()),'archive_sha256':m['archive']['sha256'],'archive_member':row['path'],'metadata':meta(data)}
# W57 actual original 30 prior outputs exact immutable archive.
p=W.parent/'hia-wave57-residual-plan-compatibility-joint/developer-publication/ARCHIVE-MANIFEST.json'
assert H(p.read_bytes())=='f383a2c643fadea00dd0413d7d8d94bd5f2ea42d99360d02549c67ce7a63f2ff'
m=read(p);arc=p.parent/'archive.zip';assert meta(arc.read_bytes())==m['archive']
with zipfile.ZipFile(arc) as z:
 for row in m['members']:
  if not row['path'].startswith('payloads/'):continue
  data=z.read(row['path']);assert meta(data)=={k:row[k] for k in ('bytes','sha256')}
  known[H(data)]={'pr':2283,'ref':'4258c09e79127ec950d24f3e526e9ee47e5881fa','path':'experiments/hia-wave57-legacy-regression-20261225/ARCHIVE-MANIFEST.json','remote_git_blob':'b119a66e7bcfe1de6268219b424253d526a24da1','localSHA':H(p.read_bytes()),'archive_sha256':m['archive']['sha256'],'archive_member':row['path'],'metadata':meta(data)}
mapping={}; members={};prefix=str(W.parent).encode()+b'/'; replacement=b'<workspace>/'
for f in files:
 n=f.relative_to(W).as_posix(); b=f.read_bytes(); row={'original':meta(b)}
 if n in gz_meta:
  row.update(gz_meta[n]);published=b
  if H(b) in known:
   row['immutable_prior_payload']=known[H(b)];row['published']=meta(b);mapping[n]=row;continue
  m='payloads/'+H(b)+'.json.gz'
 else:
  m='named/'+n; published=b.replace(prefix,replacement).replace(b'<extracted>/',b'<extracted>/')
  if published!=b:row['redaction']=[{'prefix_sha256':H(old),'replacement':new.decode(),'replacements':b.count(old)} for old,new in [(prefix,replacement),(b'<extracted>/',b'<extracted>/')] if old in b]
  assert prefix not in published,(n,'actual workspace prefix remains')
 row['member']=m;row['published']=meta(published);mapping[n]=row
 if m in members:assert members[m]==published
 else:members[m]=published
pubprov=pack(provenance).replace(prefix,replacement).replace(b'<extracted>/',b'<extracted>/');members['PROVENANCE.json']=pubprov;members['ACTUAL-PATH-MAPPING.json']=pack(mapping)
arc=O/'archive.zip'
with zipfile.ZipFile(arc,'w') as z:
 for n,b in sorted(members.items()):
  info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED if n.startswith('payloads/') else zipfile.ZIP_DEFLATED;z.writestr(info,b)
with zipfile.ZipFile(arc) as z:
 assert z.testzip() is None and set(z.namelist())==set(members)
 for n,b in members.items():assert z.read(n)==b
parts=[];raw=arc.read_bytes()
for k,i in enumerate(range(0,len(raw),400000)):
 f=O/('archive.zip.part%03d'%k);b=raw[i:i+400000];f.write_bytes(b);parts.append({'path':f.name,**meta(b)})
manifest={'archive':meta(raw),'archive_member_count':len(members),'members':[{'path':n,**meta(b)}for n,b in sorted(members.items())],'parts':parts,'actual_named_paths':len(mapping),'actual_gzip_paths':len(gz_meta),'unique_actual_gzip_payloads':sum(n.startswith('payloads/') for n in members),'immutable_prior_gzip_paths':sum('immutable_prior_payload' in r for r in mapping.values()),'actual_redacted_text_paths':sum('redaction' in r for r in mapping.values())}
(O/'ARCHIVE-MANIFEST.json').write_bytes(pack(manifest))
(O/'README.md').write_text(f'# Wave62 actual 30 developer routes\n\nExact source tree c714fa07a60b70635bb0bc85c89248d2e9fc7193, support {support}. Actual original sdist-derived wheel; fifteen source and fifteen installed routes exit0, direct installed branch and operation17 import custody. All 44 actual gzip files are byte-exact, including {manifest["immutable_prior_gzip_paths"]} paths referenced by immutable earlier remote evidence and {manifest["unique_actual_gzip_payloads"]} unique newly published gzip payloads. Nineteen source/installed pairs are exact, three differ only in explicit origin metadata. All named paths, original/raw hashes and deterministic workspace-prefix-only redactions are recorded in ACTUAL-PATH-MAPPING.json. The independent full-source validator refused partial sdist. No current cold, whole-native, or default claim. Concatenate numbered parts and verify archive SHA {manifest["archive"]["sha256"]} before opening.\n')
print(json.dumps({k:v for k,v in manifest.items() if k not in ('members','parts')}|{'part_count':len(parts)}),flush=True)
