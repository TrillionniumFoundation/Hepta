"""Apply only additive native pointer/span package source on a verified projection."""
from pathlib import Path
import sys,shutil,hashlib
root=Path(sys.argv[1]);local=Path(__file__).parent
old=root/'hepta/hia_json_source_positions_native.py'
if hashlib.sha256(old.read_bytes()).hexdigest()!='9fcd1f6e68cf14b4c6ea25ec06292807d7663f6a35958cce2d73ef74cc6e767d':
    raise ValueError('exact original position source owner required')
for folder in ('hepta','tools','tests','docs'):
    for path in (local/folder).rglob('*'):
        if path.is_file():
            target=root/path.relative_to(local)
            if target.exists():raise ValueError('new pointer/span source already exists: '+str(target))
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
def one(path,old,new):
    target=root/path;raw=target.read_text()
    if raw.count(old)!=1:raise ValueError('source patch anchor mismatch '+str(path))
    target.write_text(raw.replace(old,new,1))
one('pyproject.toml','"_json_graph/json-graph-records.hepta"','"_json_graph/json-graph-records.hepta", "_json_pointer_span/json-pointer-span.hepta"')
with (root/'MANIFEST.in').open('a') as f:
    for name in ('hepta/_json_pointer_span/json-pointer-span.hepta','hepta/hia_json_pointer_span_native.py','tools/generate_hia_json_pointer_span.py','tests/test_hia_json_pointer_span_explicit.py','docs/HIA_EXPLICIT_NATIVE_JSON_POINTER_SPAN.md'):
        f.write('include '+name+'\n')
one('tools/hia_selfhost_contract.py',"    'hepta/_json_graph/json-graph-records.hepta',","    'hepta/_json_graph/json-graph-records.hepta',\n    'hepta/_json_pointer_span/json-pointer-span.hepta',\n    'tools/generate_hia_json_pointer_span.py',\n    'tests/test_hia_json_pointer_span_explicit.py',\n    'docs/HIA_EXPLICIT_NATIVE_JSON_POINTER_SPAN.md',")
one('tools/hia_selfhost_contract.py',"        'native_local_json_graph_records_v1': {","""        'native_local_json_pointer_span_v1': {
            'source': 'hepta/_json_pointer_span/json-pointer-span.hepta',
            'manifest_schema': 'hepta.hia.json-pointer-span-development.v1',
            'selection': 'separate explicit standalone validated arena pointer/span developer API',
            'native_owners': ['bounded legacy JSON pointer validation and exact escape decoding',
                              'ordered arena child and array index selection',
                              'value/key byte span selection and key refusal',
                              'strict UTF-8 coordinate batch with original CR/LF semantics'],
            'retained_host_owners': ['original complete arena and value validation/materialization',
                                     'mechanical pointer/endpoint field transport and endpoint ordering',
                                     'final result dictionaries'],
            'original_legacy_escape_anomaly_preserved': True,
            'raw_pointer_transport_complete_arena_admission': False,
            'maximum_pointer_codepoints': 4096, 'maximum_pointer_depth': 64,
            'maximum_coordinate_points': 524288, 'input_wire_bytes': 8388608,
            'original_worker_registry_changed': False,
            'original_position_owner_changed': False,
            'default_selection_changed': False,
            'current_cold_qualification_inherited': False,
            'whole_delivery_qualified': False,
            'required_test_modules': ['tests.test_hia_json_pointer_span_explicit'],
        },
        'native_local_json_graph_records_v1': {""")
