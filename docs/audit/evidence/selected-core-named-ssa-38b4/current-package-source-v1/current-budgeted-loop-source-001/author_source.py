"""Ordinary Python source authors and complete Core admission only."""
import importlib
import json
from pathlib import Path
import runpy
import sys

root, output = (Path(a).resolve() for a in sys.argv[1:])
sys.path.insert(0, str(root))
from hepta.hia_agent_assembly import assemble_program
from hepta import hia_current_budgeted_loop_contract as contract

def save(name, raw):
    with (output / name).open('xb') as stream:
        stream.write(raw)

rows = []
for role in ('frontend', 'object', 'linker'):
    module_name = 'tools.generate_hia_current_budgeted_loop_' + role
    sys.argv = [module_name]
    runpy.run_module(module_name, run_name='__main__')
    module = importlib.import_module(module_name)
    raw = module.SOURCE_PATH.read_bytes()
    complete = assemble_program(raw).as_dict()
    core = contract._wire(complete)
    save(role + '.core.json', core)
    blocks = [b for f in complete['functions'] for b in f['blocks']]
    row = {'role': role, 'source': contract._pin(raw), 'core': contract._pin(core),
           'schema': complete['schema'], 'functions': len(complete['functions']),
           'blocks': len(blocks), 'operations': sum(len(b['ops']) for b in blocks),
           'max_function_blocks': max(len(f['blocks']) for f in complete['functions']),
           'max_parameters': max(len(b['params']) for b in blocks)}
    rows.append(row)
    save(role + '.ADMITTED.json', json.dumps(row, sort_keys=True, indent=2).encode() + b'\n')
    print(json.dumps(row, sort_keys=True), flush=True)

actual = (root / contract.CURRENT_SOURCE['path']).read_bytes()
selected = contract.project_current_compiler_loop_slice(actual)
save('complete-original.core.json', selected.canonical_core)
save('projection.json', selected.projection_bytes)
requests = contract.prepare_current_loop_object_requests(actual, selected.projection_bytes)
save('requests.json', requests)
value = {'status': 'NORMAL_SOURCE_AUTHOR_AND_COMPLETE_CORE_ADMISSION_PASS', 'authors': rows,
         'full_actual_source': contract._pin(actual), 'projection': contract._pin(selected.projection_bytes),
         'requests': contract._pin(requests), 'native_components_run': 0, 'target_executed': False}
save('AUTHOR_RESULT.json', json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')
print(json.dumps({'status': value['status'], 'native_components_run': 0}, sort_keys=True), flush=True)
