"""Compare future actual captures with the independently derived complete domain."""
from pathlib import Path, PurePosixPath
import hashlib,json

ORIGINAL_OUTER_PATH='/workspace/scratch/38b49c2e4241/native-continuation-001/construct-original-001/first-read/observation/RESULT.json'
ORIGINAL_OUTER_PIN={'bytes': 1868832, 'sha256': '44a609ef1d7ea38267130e1c87e27e8d22016a405fe08f71de75b173e8e07c7a', 'git_blob': '409ceb6b9fcdf70426dc47b4c496048fabb29830'}
ACTUAL_RUN_ID=49670329044
ACTUAL_JOB_ID=152992413594
OUTPUT_PATH='/workspace/scratch/38b49c2e4241/native-continuation-001/construct-original-001/CAPTURE_DOMAIN_READBACK.json'
EXPECTED_PATH=Path('/workspace/scratch/38b49c2e4241/native-continuation-001/construct-data-count-unbound-001/CAPTURE_INVENTORY_3M_DERIVATION.json')
EXPECTED_PIN={'bytes':135992,'sha256':'744c5a69c7162696abf8a412d8750f5351925fb1c699cf562edf8bd6f9b96544','git_blob':'15d39cb2a9fa5ec3ed5bdb2454b72bb8e43ead00'}

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

assert all(x is not None for x in (ORIGINAL_OUTER_PATH,ORIGINAL_OUTER_PIN,ACTUAL_RUN_ID,ACTUAL_JOB_ID,OUTPUT_PATH)), 'actual construct capture inputs are UNBOUND'
expected_raw=EXPECTED_PATH.read_bytes()
assert pin(expected_raw)==EXPECTED_PIN
expected=json.loads(expected_raw)
assert expected['current_source_head']=='27cf72205df9af0c740f13c1f54acc078ee2b0df'
assert expected['current_prepared_tree']=='21d6514982d9a055a45e321b7de81a98d41835b2'
raw=Path(ORIGINAL_OUTER_PATH).read_bytes()
assert pin(raw)==ORIGINAL_OUTER_PIN
outer=json.loads(raw)
assert outer['status']=='PASS' and outer['source_head']==expected['current_source_head']
assert outer['source_tree']==expected['current_prepared_tree']
assert outer['environment']['run_id']==str(ACTUAL_RUN_ID) and outer['environment']['run_attempt']=='1'
assert outer['environment']['trigger_head']=='e35fab1803977b55a50be6af0a619645847cc0c0'
assert outer['captured_inputs_before']==outer['captured_inputs_after']
captured=outer['captured_inputs_before']
roots={'SOURCE':'/home/runner/work/Hepta/Hepta/product',
    'AUDIT':'/home/runner/work/Hepta/Hepta/audit',
    'EVIDENCE':'/home/runner/work/_temp/hia-authority-entry-construct-export-%d-1/evidence'%ACTUAL_RUN_ID}
assert outer['source']==roots['SOURCE']
normalized={}
for original,row in captured.items():
    p=PurePosixPath(original)
    matches=[name+'/'+str(p.relative_to(PurePosixPath(root))) for name,root in roots.items()
        if p.is_relative_to(PurePosixPath(root))]
    assert len(matches)==1 and matches[0] not in normalized
    normalized[matches[0]]=row
required=expected['expected_normalized_current_paths']
assert required==sorted(set(required))
assert set(normalized)==set(required),{'missing':sorted(set(required)-set(normalized)),
    'unexpected':sorted(set(normalized)-set(required))}
parts=expected['actual_ordered_parts']
assert len(parts)==5
for i,row in enumerate(parts):
    actual=normalized['EVIDENCE/inputs/public/normal/actions-original.zip.part%02d'%i]
    assert all(actual[k]==row[k] for k in ('bytes','sha256','git_blob'))
whole=normalized['EVIDENCE/inputs/public/normal/actions-original.zip']
assert all(whole[k]==expected['current_normal_zip'][k] for k in ('bytes','sha256','git_blob'))
assert sum(r['bytes'] for r in parts)==whole['bytes']
result={'schema':'hepta.audit.actual-construct-capture-domain-readback.v1',
    'status':'COMPLETE_ACTUAL_CAPTURE_DOMAIN_EQUAL',
    'run_id':ACTUAL_RUN_ID,'job_id':ACTUAL_JOB_ID,'source_head':outer['source_head'],
    'original_outer':pin(raw),'independent_expected_domain':EXPECTED_PIN,
    'captured_input_count':len(required),'actual_part_count':len(parts),
    'actual_complete_key_sets_equal':True,'actual_part_pins_equal_independent_complete_zip_parts':True,
    'actual_captured_before_after_exact':True,'product_executed':False,
    'whole_cold_qualified':False,'whole_native_delivery_qualified':False}
out=Path(OUTPUT_PATH);assert not out.exists()
out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True,indent=2))
