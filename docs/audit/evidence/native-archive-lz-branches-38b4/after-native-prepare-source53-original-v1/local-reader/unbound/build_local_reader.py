"""Pure source projection of fixed audit-data helpers; executes no reader/product."""
import ast
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'source53-original-data-unbound-001/read_source53_original.py'
raw=BASE.read_bytes()
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)['git_blob']=='ee723b80bf097a067942f1c242a394e113a8cbf9'
source=raw.decode()
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)]
exclude={'reader_snapshot','download','publish_blob','publish_one'}
selected=[n for n in nodes if n.name not in exclude]
assert len(nodes)==20 and len(selected)==16
header='''"""Read fixed original source53 data locally; no product, network or cloud-reader claim."""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import binascii, gzip, io, json, os, re, stat, time, traceback, zipfile

INPUTS_PIN = None
BINDING = None
OUT = None
START = time.monotonic()
retained = {}
report = {
    "schema": "hepta.audit.local-fixed-source53-original-data-readback.v1",
    "data_integrity_passed": False, "original_source_gate_accepted": None,
    "original_source_gate_reexecuted": False, "project_code_imported": False,
    "native_executed": False, "vm_executed": False, "worker_executed": False,
    "native_construct_qualified": False, "whole_cold_qualified": False,
    "whole_native_delivery_qualified": False, "source_bytes_reread": False,
    "historical_physical_stamps_reused_as_current": False, "refs_modified": False,
    "errors": [],
}

'''
text=header+'\n\n'.join(ast.get_source_segment(source,n) for n in selected)+'\n\n'+(HERE/'local_entry.txt').read_text()
new={n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
for n in selected:
    assert new[n.name]==ast.get_source_segment(source,n)
assert len(new)==17
assert 'urllib' not in text and 'subprocess' not in text and 'GITHUB_ACTIONS' not in text
assert 'INPUTS_PIN = None' in text
out=text.encode()
(HERE/'read_source53_local_unbound.py').write_bytes(out)
report={'schema':'hepta.source53-local-data-reader-static-review.v1','status':'STATIC_LOCAL_DATA_PROJECTION_ONLY',
 'original_reader':pin(raw),'local_reader':pin(out),'original_data_functions_preserved_exactly':[n.name for n in selected],
 'excluded_cloud_transport_functions':sorted(exclude),'original_source_gate_predicates_unchanged':11,
 'all_12_original_members_crc_maps_merkle_rawcommit_runner_owner_checks_retained':True,
 'own_local_main_function':True,'no_network_no_project_import_no_product_execution':True,
 'actual_input_pin_unbound':True,'reader_executed':False,'workflow_activated':False,
 'scope':'The source of 16 original data-only functions is preserved exactly. This is a separately identified local reader; the original cloud entrypoint, cloud environment and publication are not claimed or simulated.'}
(HERE/'STATIC_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'reader':pin(out),'review':pin((HERE/'STATIC_REVIEW.json').read_bytes()),'functions_preserved':16}))
