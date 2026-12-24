"""Apply additive graph package changes on an isolated exact candidate projection."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);local=Path(__file__).parent
for folder in ('hepta','tools','tests'):
    for path in (local/folder).rglob('*'):
        if path.is_file():
            target=root/path.relative_to(local)
            if target.exists():raise ValueError('new graph file already exists: '+str(target))
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)

def one(path,old,new):
    target=root/path;raw=target.read_text()
    if raw.count(old)!=1:raise ValueError('source patch anchor mismatch '+str(path))
    target.write_text(raw.replace(old,new,1))
one('hepta/hia_local_pure_pretty_cli.py','            raw=_compact_graph_wire(document)','            from .hia_local_pure_graph_cli import selected_graph_wire\n            raw=selected_graph_wire(self,document)\n            if raw is None:raw=_compact_graph_wire(document)')
one('pyproject.toml','"_json_pretty/json-pretty.hepta"','"_json_pretty/json-pretty.hepta", "_json_graph/json-graph-records.hepta"')
with (root/'MANIFEST.in').open('a') as f:
    for path in ('hepta/_json_graph/json-graph-records.hepta','hepta/hia_json_graph_native.py','hepta/hia_local_pure_graph_cli.py','tools/generate_hia_json_graph_records.py','tests/test_hia_local_pure_graph_cli.py'):f.write('include '+path+'\n')
one('tools/hia_selfhost_contract.py',"    'hepta/_json_pretty/json-pretty.hepta',","    'hepta/_json_pretty/json-pretty.hepta',\n    'hepta/_json_graph/json-graph-records.hepta',\n    'tools/generate_hia_json_graph_records.py',\n    'tests/test_hia_local_pure_graph_cli.py',")
one('tools/hia_selfhost_contract.py',"        'native_local_json_pretty_transport_v1': {","""        'native_local_json_graph_records_v1': {
            'source': 'hepta/_json_graph/json-graph-records.hepta',
            'manifest_schema': 'hepta.hia.json-graph-records-development.v1',
            'selection': 'separate explicit one-command readonly local pretty CLI graph scope',
            'native_owners': ['neutral record structure and UTF-8 validation',
                              'string quoting and escaping', 'binary integer magnitude decimal conversion',
                              'two-pass compact JSON structure and byte generation'],
            'retained_host_owners': ['exact builtin object traversal and field transfer',
                                     'UTF-8 and binary integer magnitude transport',
                                     'enriched diagnostic materialization'],
            'original_native_canonical_and_pretty_owners_retained': True,
            'raw_record_duplicate_key_admission': False,
            'input_bytes': 8388608, 'output_bytes': 8388608, 'depth': 128,
            'integer_magnitude_bits': 4096, 'max_value_nodes': 1048576,
            'original_worker_registry_changed': False,
            'prior_wrapper_default_behavior_changed': False,
            'default_selection_changed': False,
            'current_cold_qualification_inherited': False,
            'whole_delivery_qualified': False,
        },
        'native_local_json_pretty_transport_v1': {""")
