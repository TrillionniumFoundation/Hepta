"""Derive capture paths from fixed input domains; do not execute any product."""
from pathlib import Path, PurePosixPath
import ast, hashlib, json

BASE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001')
OUT = BASE / 'construct-data-count-unbound-001'
NORMAL = BASE / 'after-prepare-normal61-original-001'

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def load(path):
    return json.loads(path.read_bytes())

authority_raw=(BASE/'after-prepare-source53-original-001/local-readback/original/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes()
assert pin(authority_raw)['git_blob']=='5d5c3361c2202bfed4e6deb697e62c7bd17efb2d'
authority=json.loads(authority_raw)
assert len(authority['paths'])==1913 and authority['paths']==sorted(set(authority['paths']))
observer_raw=(BASE/'construct-actual-parts-unbound-001/observe_native_construct_export_unbound.py').read_bytes()
assert pin(observer_raw)['git_blob']=='e555ea4d166aa5851f4c946cb84a31e2ce515957'
observer=observer_raw.decode()
tree=ast.parse(observer)
assignments={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body
    if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
    and n.targets[0].id in ('DRIVERS','EXPECTED_PRODUCTS')}
functions={n.name:ast.get_source_segment(observer,n) for n in tree.body if isinstance(n,ast.FunctionDef)}
assert "captured[str(path)] = actual" in functions['retain']
assert "assert actual == captured[str(path)]" in functions['retain']
assert "not path.exists()" in functions['write_input'] and "retain(path, expected)" in functions['write_input']

development_plans={'examples/hia_bootstrap/cold_build_plans/build-plan.json',
    'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
fixed_source={'docs/HIA_NATIVE_SOURCE_AUTHORITY.json','docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'tools/hia_native_cold_preseed.py'}
fixed_evidence={'build/qualification.json','export/qualification.json',
    'inputs/preparation/report.json','inputs/preparation/source-manifest.json',
    'inputs/preparation/source-manifest.hiasxm','inputs/preparation/after-source-pins.json',
    'inputs/preseed-locator/report.json','inputs/public/normal/ARTIFACT_MANIFEST.json',
    'inputs/public/normal/actions-original.zip','inputs/public/preseed-original-report.json'}

def derive(seed, part_count, changed_paths):
    assert set(seed['products'])==set(assignments['EXPECTED_PRODUCTS'])
    roots=[r['name'] for r in seed['initial_roots']]
    assert len(roots)==7 and len(set(roots))==7
    assert len(seed['sources'])==16 and len(seed['products'])==6
    owner_authors=set(seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs'])
    qualification=seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    reference=str(PurePosixPath(qualification['path']).relative_to(PurePosixPath(seed['source'])))
    domains={'authority':set(authority['paths']),'development_plans':development_plans,
        'fixed_source':fixed_source,'preseed_sources':set(seed['sources']),
        'owner_authors':owner_authors,'qualification_author':{reference},
        'original_drivers':set(assignments['DRIVERS']),'actual_changed_sources':set(changed_paths)}
    source=set().union(*domains.values())
    evidence=fixed_evidence|{'inputs/bootstrap/'+name for name in roots}
    evidence|={'inputs/public/products/'+name for name in seed['products']}
    evidence|={'inputs/public/normal/actions-original.zip.part%02d'%i for i in range(part_count)}
    normalized={'SOURCE/'+p for p in source}|{'EVIDENCE/'+p for p in evidence}|{'AUDIT/observe_native_construct_export.py'}
    return normalized, {'source_count':len(source),'evidence_count':len(evidence),'audit_count':1,
        'part_count':part_count,'distinct_total':len(normalized),
        'source_domain_counts':{k:len(v) for k,v in domains.items()},
        'source_paths_beyond_authority':sorted(source-set(authority['paths'])),
        'source_domain_overlap_occurrences':sum(map(len,domains.values()))-len(source),
        'part_paths':sorted(p for p in evidence if '.zip.part' in p)}

old=load(OUT/'OLD_CAPTURE_PATHS.json')
old_seed=json.loads(old['preseed_raw'])
assert pin(old['preseed_raw'].encode())['git_blob']=='9608f79ab0295b5e132d3e87a0257275a8cd5d9e'
assert old['outer_sha']=='a7ae146ed8a02f5567d0bc89c7fc2445595ecfbe'
old_roots={'SOURCE':old['source'],
    'EVIDENCE':'/home/runner/work/_temp/hia-authority-entry-construct-export-49538392332-1/evidence',
    'AUDIT':'/home/runner/work/Hepta/Hepta/audit'}
actual=[]
for p in old['captured_paths']:
    matches=[key+'/'+str(PurePosixPath(p).relative_to(PurePosixPath(root)))
        for key,root in old_roots.items() if PurePosixPath(p).is_relative_to(PurePosixPath(root))]
    assert len(matches)==1,p
    actual.append(matches[0])
assert len(actual)==len(set(actual))
old_parts=sorted(p for p in actual if p.startswith('EVIDENCE/inputs/public/normal/actions-original.zip.part'))
assert old_parts==['EVIDENCE/inputs/public/normal/actions-original.zip.part00',
    'EVIDENCE/inputs/public/normal/actions-original.zip.part01']
expected_old,old_counts=derive(old_seed,len(old_parts),[])
assert expected_old==set(actual),{'missing':sorted(expected_old-set(actual)),'unexpected':sorted(set(actual)-expected_old)}

raw=(NORMAL/'ORIGINAL_ARTIFACT.zip').read_bytes()
assert pin(raw)==dict(bytes=13275428,sha256='8c2ed4b400388619665ca93bf4b1a031c4549d325280916468581a5c399b693d',
    git_blob='37f5a51f49244080229b695944f682227be00e9f')
chunk=3*1024*1024
actual_parts=[raw[i:i+chunk] for i in range(0,len(raw),chunk)]
assert b''.join(actual_parts)==raw and all(0<len(p)<=chunk for p in actual_parts)
current_seed=load(NORMAL/'readback/members/fresh-preseed/report.json')
outer=load(NORMAL/'readback/members/RESULT.json')
prep=load(NORMAL/'readback/members/preparation/report.json')
assert outer['source_head']==prep['base_commit']=='27cf72205df9af0c740f13c1f54acc078ee2b0df'
assert outer['changed_sources']==prep['changed_sources']==prep['changed_development_artifacts']==[]
assert current_seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head']==outer['source_head']
pins=load(NORMAL/'readback/members/preparation/after-source-pins.json')
assert set(pins)==set(authority['paths'])|development_plans and len(pins)==1915
expected_current,current_counts=derive(current_seed,len(actual_parts),outer['changed_sources'])
assert {p for p in expected_old if p.startswith('SOURCE/')}=={p for p in expected_current if p.startswith('SOURCE/')}
result={'schema':'hepta.audit.construct-capture-inventory-derivation.v1','status':'STATIC_DATA_DERIVATION_PASS',
    'observer':pin(observer_raw),'authority':pin(authority_raw),'old_outer_blob':old['outer_sha'],
    'old_preseed':pin(old['preseed_raw'].encode()),'old_actual_path_count':len(actual),
    'old_complete_expected_actual_sets_equal':True,'old_counts':old_counts,'current_counts':current_counts,
    'current_normal_zip':pin(raw),'actual_ordered_parts':[dict(index=i,offset=i*chunk,**pin(p)) for i,p in enumerate(actual_parts)],
    'current_source_head':outer['source_head'],'current_prepared_tree':outer['prepared_tree'],
    'source_changed_paths':outer['changed_sources'],'preparation_changed_paths':prep['changed_sources'],
    'preparation_changed_development_paths':prep['changed_development_artifacts'],
    'capture_duplicate_rule':'One dictionary key per absolute path. A repeated retain must match the complete prior pin and physical identity. write_input refuses an existing path before writing and retaining.',
    'expected_count_origin':'Union of the fixed authority domain, the two development plans, actual seed/author domains, original driver paths, actual changed paths, fixed evidence files, actual roots/products, actual ordered complete ZIP parts, and the sole audit observer.',
    'future_actual_capture_comparison_required':True,
    'current_construct_executed':False,'whole_cold_qualified':False,'whole_native_delivery_qualified':False,
    'expected_normalized_current_paths':sorted(expected_current)}
(OUT/'CAPTURE_INVENTORY_3M_DERIVATION.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='expected_normalized_current_paths'},sort_keys=True,indent=2))
