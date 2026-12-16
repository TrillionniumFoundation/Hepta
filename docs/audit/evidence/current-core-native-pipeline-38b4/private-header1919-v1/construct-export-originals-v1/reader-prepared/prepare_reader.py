"""Prepare a pure-data reader by exact transformations of the retained reader."""
from pathlib import Path
import ast, difflib, hashlib, json
ROOT=Path(__file__).resolve().parent
old=(ROOT/'RETAINED_READ_ORIGINAL.py').read_text()
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
assert pin(old.encode())['git_blob']=='cc5f11f12cbdde29a685093218ebfbb889b14ca5'
s=old
edits=[]
def replace(before,after,count=1):
    global s
    assert s.count(before)==count,(before,s.count(before),count)
    s=s.replace(before,after)
    edits.append(dict(before=before,after=after,count=count))
replace("ARCHIVE_BYTES = 115882789\nARCHIVE_SHA = 'a51e4b0971068f3c2cc29fd5e12ee71a2ea4cf26a18add988a05470b09e97ed3'",
"""ARCHIVE_BYTES = None
ARCHIVE_SHA = None
ARCHIVE_MEMBERS = None
ARCHIVE_EXPANDED_BYTES = None
ARTIFACT_ID = None
CAPTURE_COUNT = None
TRACE_EXECVEAT_COUNT = None
RUN_ID = 49852873575
JOB_ID = 153616697758
ATTEMPT = 1
SOURCE_COUNT = 11465
SOURCE_BYTES = 727659582
NATIVE_SOURCE_COUNT = 1919
INSTALLED_COUNT = 53
PLAN_NODES = 5049
EXPORTED_SOURCE_BYTES = 352285107""")
for before,after in [
("HEAD = 'da664843dc2673e731a3d3cc0086ca8d3741c4e8'","HEAD = '352d4edc034859c31fc18eb33c47b36e7d79ee65'"),
("TREE = 'a89eff8b570e903c8b35718e50ba819e3678314e'","TREE = '6af70ab8737fd0326fb34ca4b0a5728c84902939'"),
("RUNNER = 'c76226bf0c7384ac78e6195d4760e391e7bb55ff'","RUNNER = '75677f3e5d15143928b7c5696de6fe2a05869e1d'"),
("RUNNER_TREE = '49183cfa041d5ad00ac846e898cb62019f79b31f'","RUNNER_TREE = '694826de6072ea5bf8303e9ea250117fee45ab40'"),
("EVIDENCE = '/home/runner/work/_temp/hia-authority-entry-construct-export-49538392332-1/evidence'",
"EVIDENCE = '/home/runner/work/_temp/hia-private-header1919-construct-export-49852873575-1/evidence'")]:
    replace(before,after)
replace("OUT.mkdir(mode=0o700, exist_ok=False)", """assert all(value is not None for value in (ARCHIVE_BYTES, ARCHIVE_SHA,
    ARCHIVE_MEMBERS, ARCHIVE_EXPANDED_BYTES, ARTIFACT_ID, CAPTURE_COUNT,
    TRACE_EXECVEAT_COUNT)), 'actual original artifact binding is pending; no readback executed'
OUT.mkdir(mode=0o700, exist_ok=False)""")
replace("run_id=49538392332, job_id=152520728057, artifact_id=16882430687,",
"run_id=RUN_ID, job_id=JOB_ID, attempt=ATTEMPT, artifact_id=ARTIFACT_ID,")
replace("assert len(infos) == 2036 and sum(i.file_size for i in infos) == 465199024",
"assert len(infos) == ARCHIVE_MEMBERS and sum(i.file_size for i in infos) == ARCHIVE_EXPANDED_BYTES")
replace("        index = {r['path']:r for r in rows}", """        index = {r['path']:r for r in rows}
        complete_inventory=dict(schema='hepta.audit.original-archive-members.v1',
            run_id=RUN_ID, job_id=JOB_ID, attempt=ATTEMPT, artifact_id=ARTIFACT_ID,
            archive=result['archive'],member_count=len(rows),
            expanded_bytes=sum(r['bytes'] for r in rows),members=rows)
        (OUT/'MANIFEST.json').write_bytes(encoded(complete_inventory))
        result.update(every_zip_member_crc_and_full_sha_git_checked=True,
            member_count=len(rows),expanded_bytes=sum(r['bytes'] for r in rows))""")
replace("        build = obj('build/qualification.json')", """        result['original_outer_status']=outer.get('status')
        result['original_outer_error']=outer.get('error')
        result['original_calls_observed']=outer.get('calls',[])
        build = obj('build/qualification.json')""")
replace("assert index['observation/DRIVER.py']['git_blob']=='9093b3e7390e32f0729b89a249e2f2c643915516'",
"assert index['observation/DRIVER.py']['git_blob']=='567ba123d0462361a67eef999f3a8f386d44dd4d'")
replace("spec['files']==11247 and spec['source_bytes']==704642940",
"spec['files']==SOURCE_COUNT and spec['source_bytes']==SOURCE_BYTES")
replace("len(before)==11247","len(before)==SOURCE_COUNT")
replace("sum(r['bytes'] for r in before)==704642940",
"sum(r['bytes'] for r in before)==SOURCE_BYTES")
replace("        source_index={r['path']:r for r in before}", """        source_index={r['path']:r for r in before}
        physical_maps=[]
        for when in ('BEFORE','AFTER'):
            declaration=outer['source_'+when.lower()]['physical_source']
            assert set(declaration)=={'path','files','bytes','sha256','compressed','fields'}
            assert declaration['path']=='SOURCE_'+when+'_PHYSICAL.json.gz'
            assert declaration['fields']==['dev','ino','bytes','mtime_ns','ctime_ns','mode','uid','nlink']
            packed=raw('observation/'+declaration['path'])
            assert set(declaration['compressed'])=={'bytes','sha256'}
            same_pin(pin(packed),declaration['compressed'])
            data=gzip.decompress(packed)
            same_pin(pin(data),declaration)
            physical=json.loads(data)
            assert encoded(physical)==data
            assert declaration['files']==SOURCE_COUNT and set(physical)==set(source_index)
            for name,stamp in physical.items():
                assert type(stamp) is list and len(stamp)==8 and all(type(v) is int for v in stamp)
                assert stamp[2]==source_index[name]['bytes'] and stamp[-1]==1
                assert stat.S_ISREG(stamp[5]) and stat.S_IMODE(stamp[5])==source_index[name]['actual_mode']
            physical_maps.append(physical)
        assert physical_maps[0]==physical_maps[1]
        result['whole_source_physical_before_after_equal']=True
        result['whole_source_physical_count']=SOURCE_COUNT""")
replace("assert len(captured)==1948","assert len(captured)==CAPTURE_COUNT")
replace("            assert row['physical_stamp'][-1]==1", """            assert set(row)=={'bytes','sha256','git_blob','mode','physical_stamp'}
            assert row['physical_stamp'][-1]==1
            assert row['physical_stamp'][2]==row['bytes']
            assert stat.S_ISREG(row['physical_stamp'][5])
            assert stat.S_IMODE(row['physical_stamp'][5])==row['mode']""")
replace("                same_pin(row,source_index[path[len(SOURCE)+1:]])",
"""                relative=path[len(SOURCE)+1:]
                same_pin(row,source_index[relative])
                assert row['physical_stamp']==physical_maps[0][relative]""")
replace("assert build['source_count']==exported['current_source_count']==1913",
"assert build['source_count']==exported['current_source_count']==NATIVE_SOURCE_COUNT")
replace("assert build['installed_count']==48 and len(build['installed'])==48",
"assert build['installed_count']==INSTALLED_COUNT and len(build['installed'])==INSTALLED_COUNT")
replace("        sources=obj('inputs/preparation/source-manifest.json')", """        assert prep['passed'] is True and prep['base_commit']==HEAD and prep['source']==SOURCE
        assert prep['changed_sources']==[] and prep['changed_development_artifacts']==[]
        assert prep['source_count']==NATIVE_SOURCE_COUNT and prep['phase_count']==60
        assert prep['private_header_profile']=='private-header-core-native-pipeline-v1'
        assert prep['core_pipeline_profile']=='current-core-native-pipeline-v1'
        assert prep['core_component_profile']=='current-budgeted-core-components-v1'
        assert prep['reference_vm_profile']=='current-guarded-word-v1'
        assert prep['ndu_construction_profile']=='current-base-ndu-v1'
        assert prep['qualification_factory_profile']=='current-word-factory-v1'
        assert prep['source_phase_recipe_profile']=='current-source-length-frame-v1'
        assert prep['plan_regeneration_twice_exact'] is True
        assert len(prep['calls'])==11 and all(c['returncode']==0 for c in prep['calls'])
        original_seed_raw=raw('inputs/public/preseed-original-report.json')
        original_seed=json.loads(original_seed_raw)
        assert encoded(original_seed)==original_seed_raw and original_seed['passed'] is True
        assert original_seed['source']==SOURCE and len(original_seed['invocations'])==61
        assert all(c['returncode']==0 for c in original_seed['invocations'])
        assert original_seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head']==HEAD
        same_pin(pin(original_seed_raw),{'bytes':67557,
            'sha256':'4a275ac6fdcacaf82e516741b897c329871b276eeecf02d4869688662647794a',
            'git_blob':'ce8e81a07a9d1f0406f0addc3f20b584cb965e48'})
        same_pin(index['inputs/preparation/report.json'],{'bytes':40204,
            'sha256':'b910668455c7b2ec802364e9abfcdf83b816cb28dd2800bdcfaf81b5d597cea5',
            'git_blob':'87913e3a4474650b22a2265d3e31fb4b7648d025'})
        same_pin(index['inputs/public/normal/actions-original.zip'],{'bytes':9719587,
            'sha256':'deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb',
            'git_blob':'d07e538e7b7241fce2a5911678af10631e4f760f'})
        projected=obj('inputs/preseed-locator/report.json')
        restored=json.loads(encoded(projected))
        projection=outer['preseed_locator_projection']
        assert projection['classification']=='INPUT_LOCATIONS_ONLY_NOT_A_NEW_PRESEED_RESULT'
        assert projection['full_raw_inverse_exact'] is True
        assert projection['all_non_path_values_unchanged'] is True
        changes=projection['changes']
        expected_paths=[['products',n,'path'] for n in sorted(original_seed['products']) if n!='hia-source-contract']
        expected_paths += [['initial_roots',i,'path'] for i in range(7)]
        assert len(changes)==12 and [c['field'] for c in changes]==expected_paths
        for change in changes:
            target=restored
            for key in change['field'][:-1]: target=target[key]
            assert target[change['field'][-1]]==change['after']
            assert change['after'].startswith(EVIDENCE+'/inputs/')
            target[change['field'][-1]]=change['before']
        assert encoded(restored)==original_seed_raw
        same_pin(pin(original_seed_raw),projection['original'])
        same_pin(pin(raw('inputs/preseed-locator/report.json')),projection['derived'])
        checked=outer['fresh_preseed_original_checked']
        assert checked['run_id']==49846639333 and checked['job_id']==153594356112
        assert checked['native_calls']==61 and checked['current_sources']==16
        assert checked['rerun'] is False
        sources=obj('inputs/preparation/source-manifest.json')""")
for before,after in [
("len(sources)==1913","len(sources)==NATIVE_SOURCE_COUNT"),
("len(source_rows)==1913","len(source_rows)==NATIVE_SOURCE_COUNT"),
("exported['source_bytes']==350591078","exported['source_bytes']==EXPORTED_SOURCE_BYTES"),
("'08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c'",
"'8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35'"),
("len(contract_sources)==1912","len(contract_sources)==NATIVE_SOURCE_COUNT-1"),
("len(tool_rows)==48","len(tool_rows)==INSTALLED_COUNT"),
("header==(1,7,1913,48,","header==(1,7,NATIVE_SOURCE_COUNT,INSTALLED_COUNT,"),
("==4751","==PLAN_NODES"),
("text.count('execveat(')==build['execveat']==875","text.count('execveat(')==build['execveat']==TRACE_EXECVEAT_COUNT"),
("struct.pack('<3Q',mode,1913,len(dirs))","struct.pack('<3Q',mode,NATIVE_SOURCE_COUNT,len(dirs))"),
("run_id=49538392332,\n            artifact_id=16882430687,","run_id=RUN_ID,\n            artifact_id=ARTIFACT_ID,"),
("source_files=len(before),source_bytes=704642940,","source_files=len(before),source_bytes=SOURCE_BYTES,"),
("physical_scope='All 1948 explicitly captured inputs have complete original physical stamps; all 11247 source records retain bytes/mode/Git, not an invented full physical snapshot.',",
"physical_scope='All tracked source records and separately captured inputs retain original complete physical snapshots; both full source maps and both physical maps are compared. No current-host physical identity is inferred.',"),
("stage_count=7,stage_nodes=4751,installed_products=48,exported_sources=1913,\n            exported_bytes=350591078,export_modes=[0,1],native_contract_sources=1912,",
"stage_count=7,stage_nodes=PLAN_NODES,installed_products=INSTALLED_COUNT,exported_sources=NATIVE_SOURCE_COUNT,\n            exported_bytes=EXPORTED_SOURCE_BYTES,export_modes=[0,1],native_contract_sources=NATIVE_SOURCE_COUNT-1,"),
("    result['status']='FAIL';result['error']=traceback.format_exc()",
"    result['status']='FAIL';result['error']=traceback.format_exc()\n    result['original_failure_preserved']=result.get('original_outer_status')=='FAIL'")
]:
    replace(before,after)
ast.parse(s)
inverse=s
for row in reversed(edits):
    assert inverse.count(row['after'])==row['count'],row
    inverse=inverse.replace(row['after'],row['before'])
assert inverse==old
def functions(text):
    lines=text.splitlines(keepends=True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
assert functions(old)==functions(s)
allowed={'pathlib','gzip','hashlib','json','stat','struct','time','traceback','zipfile'}
for n in ast.walk(ast.parse(s)):
    if isinstance(n,(ast.Import,ast.ImportFrom)):
        names=[n.module] if isinstance(n,ast.ImportFrom) else [a.name for a in n.names]
        assert all(name in allowed for name in names),names
(ROOT/'read_original_unbound.py').write_text(s)
(ROOT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),
    fromfile='retained/cc5f11f12cbdde29a685093218ebfbb889b14ca5.py',
    tofile='current1919/read_original_unbound.py')))
(ROOT/'EDITS.json').write_text(json.dumps(edits,sort_keys=True,indent=2)+'\n')
review=dict(status='SOURCE_ONLY_UNBOUND',retained=pin(old.encode()),candidate=pin(s.encode()),
    full_inverse_exact=True,retained_functions_unchanged=sorted(functions(old)),
    all_imports_standard_library=True,product_imported=False,product_executed=False,
    reader_executed=False,artifact_bindings_pending=True,old_originals_reclassified=False,
    expected_source=dict(head='352d4edc034859c31fc18eb33c47b36e7d79ee65',
        tree='6af70ab8737fd0326fb34ca4b0a5728c84902939',files=11465,bytes=727659582),
    actual_run=dict(run_id=49852873575,job_id=153616697758,attempt=1),
    controls_added=['original complete inventory before semantic admission',
        'all-source physical before/after comparison','same-HEAD preparation and root helper',
        'original fresh report/archive full identity','exact 12-path preseed projection inverse'],
    qualification_claims=dict(whole_cold=False,whole_native_delivery=False,installed=False))
(ROOT/'STATIC.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps(review,sort_keys=True,indent=2))
