"""Bind future captured-data count explicitly; leave all native success predicates unchanged."""
import ast, difflib, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
raw=(HERE.parent/'construct-data-unbound-001/after/read_original_unbound.py').read_bytes()
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)['git_blob']=='dab2480ce5f8db205318cb967f0db19adda9d874'
old=raw.decode()
changes=[('NATIVE_SOURCE_BYTES = None\n','NATIVE_SOURCE_BYTES = None\nCAPTURED_INPUT_COUNT = None\n'),
 ('SOURCE_BYTES, NATIVE_SOURCE_BYTES, OBSERVER_BLOB,\n','SOURCE_BYTES, NATIVE_SOURCE_BYTES, CAPTURED_INPUT_COUNT, OBSERVER_BLOB,\n'),
 ('assert len(captured)==1948','assert len(captured)==CAPTURED_INPUT_COUNT'),
 ("physical_scope=f'All 1948 explicitly captured inputs", "physical_scope=f'All {CAPTURED_INPUT_COUNT} explicitly captured inputs")]
new=old
for a,b in changes:
    assert new.count(a)==1
    new=new.replace(a,b,1)
restored=new
for a,b in reversed(changes):
    assert restored.count(b)==1
    restored=restored.replace(b,a,1)
assert restored==old
functions=lambda s:[(n.name,ast.get_source_segment(s,n)) for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef)]
assert functions(old)==functions(new) and len(functions(old))==10
for required in ("build['execveat']==875", "==4751", "build['installed_count']==48", "w[6:8] == (180, 3000000000)"):
    assert required in old and required in new
diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='original-unbound/read_original.py',tofile='captured-count-unbound/read_original.py'))
(HERE/'read_original_unbound.py').write_text(new)
(HERE/'SOURCE.diff').write_text(diff)
report={'schema':'hepta.construct-data-captured-count-unbound-static.v1','status':'UNBOUND_DATA_COUNT_ONLY',
 'original':pin(raw),'successor':pin(new.encode()),'diff':pin(diff.encode()),
 'new_captured_input_count':None,'unbound_rejected_before_any_data_read_or_output_creation':True,
 'whole_functions_including_nested_unchanged':10,'complete_inverse_equal':True,
 'original_875_execveat_4751_nodes_7_stages_48_products_1913_sources_180_3_owner_predicates_unchanged':True,
 'capture_before_after_exact_full_map_and_each_physical_row_match_still_required':True,
 'actual_count_requires_complete_original_captured_inventory_and_transport_relation':True,
 'no_artifact_or_count_was_guessed':True,'reader_or_product_executed':False,
 'native_qualification_granted':False}
(HERE/'STATIC_REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'reader':pin(new.encode()),'review':pin((HERE/'STATIC_REVIEW.json').read_bytes()),'diff':pin(diff.encode())}))
