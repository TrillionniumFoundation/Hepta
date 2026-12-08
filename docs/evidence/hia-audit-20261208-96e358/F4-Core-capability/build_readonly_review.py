"""Data-only F4 source/AST review inventory; imports no product code."""
from pathlib import Path
import ast
import hashlib
import json
import tarfile

ROOT = Path('/tmp/hia-F4-core-capability-audit-96e358')
MAP = Path('/tmp/hia-verifier-F4-source12-complete-readback-96e358/complete-v2/original-152/INPUTS-before.json')
HEAD = '017242f1b0464149237165772a1d83fb01fbe3ca'
TREE = 'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
PARENT = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def write(name, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
    with (ROOT / name).open('xb') as stream:
        stream.write(raw)
    return {'path': name, 'bytes': len(raw), 'sha256': digest(raw)}

raw_map = MAP.read_bytes()
assert len(raw_map) == 2755863 and digest(raw_map) == '12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d'
mapping = json.loads(raw_map)
assert mapping['head'] == HEAD and mapping['tree'] == TREE
rows = {row['path']: row for row in mapping['files']}
assert len(rows) == 9324 and sum(row['bytes'] for row in rows.values()) == 600290683
sources = []
for path in sorted((ROOT / 'source').rglob('*')):
    if not path.is_file():
        continue
    name = path.relative_to(ROOT / 'source').as_posix()
    raw = path.read_bytes()
    row = rows[name]
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    assert (len(raw), digest(raw), blob) == (row['bytes'], row['sha256'], row['git_blob']), name
    sources.append({'path': name, 'bytes': len(raw), 'sha256': digest(raw), 'git_blob': blob,
                    'frozen_git_mode': row['git_mode'], 'line_count': len(raw.splitlines()),
                    'immutable_url': f'https://github.com/TrillionniumFoundation/Hepta/blob/{HEAD}/{name}'})

modules = ['tests/test_hia_core_module_graph_native.py', 'tests/test_hia_core_workspace_pipeline.py',
           'tests/test_hia_composite_types_native.py', 'tests/test_hia_program_selfhost.py']
tests = []
for name in modules:
    text = (ROOT / 'source' / name).read_text()
    tree = ast.parse(text)
    methods = []
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for method in cls.body:
            if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith('test_'):
                segment = ast.get_source_segment(text, method).encode()
                methods.append({'id': name[:-3].replace('/', '.') + '.' + cls.name + '.' + method.name,
                                'first_line': method.lineno, 'last_line': method.end_lineno,
                                'method_source_sha256': digest(segment)})
    tests.append({'module': name, 'static_method_definitions': len(methods), 'methods': methods})
assert [row['static_method_definitions'] for row in tests] == [17, 29, 19, 21]

coverage = json.loads((ROOT / 'source/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json').read_bytes())
support = json.loads((ROOT / 'source/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
assert coverage['general_core_opcode_count'] == 54
assert coverage['general_core_opcodes_outside_profile'] == []
assert coverage['claims']['whole_HIA_language_self_hosted'] is False
assert support['claims']['compiler_correctness_formally_proved'] is False
assert next(row for row in support['support'] if row['area'] == 'general_core_checker')['status'] == 'not_implemented'

finding_rows = [
 {'id': 'existing-native-primitive-checker', 'kind': 'implemented_capability',
  'files': ['hepta/hia_core_admission_native.py', 'tools/build_hia_core_workspace_pipeline.py', 'tools/compile_hia_core_workspace.py'],
  'conclusion': 'Native primitive admission and a native primitive workspace-to-ELF pipeline already exist; this review must not describe them as absent.'},
 {'id': 'missing-cross-module-nominal-type-linking', 'kind': 'missing_semantic_implementation',
  'files': ['hepta/hia_core_module_graph_native.py', 'tools/generate_hia_core_workspace_json.py', 'tests/test_hia_core_workspace_pipeline.py'],
  'lines': [[73, 118], [71, 85], [779, 800]],
  'conclusion': 'Current v1 grammar has no type inventory/import/export facts and explicitly refuses nominal input in both host-fact and current native routes.'},
 {'id': 'nominal-identity-before-erasure', 'kind': 'extension_obligation',
  'files': ['hepta/hia_composite_types_native.py', 'hepta/hia_program_composite.py', 'tests/test_hia_composite_types_native.py'],
  'lines': [[113, 145], [1073, 1095], [354, 375]],
  'conclusion': 'Equal flattened layouts do not imply nominal type equality; module-local identity and import aliases must be resolved before lowering.'},
 {'id': 'entry-only-exports-must-survive-nominal-composition', 'kind': 'extension_obligation',
  'files': ['hepta/hia_core_module_graph_native.py', 'hepta/hia_program_composite.py'],
  'lines': [[141, 203], [1216, 1229]],
  'conclusion': 'Workspace entry-only external exports and single-module nominal all-scalar export selection are different contracts; blindly composing them can expose private scalar functions.'},
 {'id': 'name-inventory-is-not-all-signatures', 'kind': 'claim_boundary',
  'files': ['docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json'], 'lines': [[3001, 3003]],
  'conclusion': '54 names form the union of output-format profiles, not all type/signature/result-shape support.'},
 {'id': 'abstract-proofs-are-not-full-implementation-proof', 'kind': 'claim_boundary',
  'files': ['formal/HiaSelectedCore.lean', 'formal/README.md'], 'lines': [[3, 52], [160, 167]],
  'conclusion': 'The existing abstract models do not prove nominal module linking, full checker/compiler/decoder correspondence, FFI, concurrency or hardware.'},
]
review = {
 'schema': 'hepta.audit.f4-general-core-readonly-review.v1',
 'source': {'head': HEAD, 'tree': TREE, 'sole_parent': PARENT, 'full_file_count': 9324,
            'full_source_bytes': 600290683, 'map_bytes': len(raw_map), 'map_sha256': digest(raw_map)},
 'scope': 'READ_ONLY_STATIC_SOURCE_AND_DATA_REVIEW',
 'product_execution_performed': False, 'tests_executed': False, 'Lean_executed': False,
 'performance_or_ABI_experiment_performed': False, 'product_source_modified': False,
 'formal_followon_state': 'HOLD_PENDING_S5_F5',
 'source_files': sources, 'findings': finding_rows,
 'static_original_test_inventory': tests,
 'static_original_method_definition_total': sum(row['static_method_definitions'] for row in tests),
 'static_inventory_is_an_execution_denominator': False,
 'static_inventory_is_all_affected_CI_selectors': False,
 'proposed_first_extension': {
   'status': 'PROPOSAL_NOT_IMPLEMENTED_OR_EXECUTED',
   'scope': 'versioned typed workspace with explicit cross-module non-generic, non-recursive scalar-record identity, type visibility and aliases',
   'preserve_workspace_v1_refusals': True,
   'preserve_existing_compiler_bounds': True,
   'preserve_public_scalar_ABI': True,
   'required_obligations': ['injective module-local type renaming', 'same-declaration alias identity',
       'nominal signature checking before erasure', 'entry-only public export preservation',
       'source-bound native ownership and fail-closed selection', 'final primitive and object checks'],
   'not_automatically_enabled': ['generic types', 'resource-bearing records', 'partial records', 'enums/tasks',
        'module cycles', 'arbitrary foreign interfaces', 'additional machine targets'],
   'does_not_close': ['general_core_checker', 'whole_language_selfhost', 'whole_language_soundness_proved']},
 'existing_contract_claims': {'support': support['claims'], 'coverage': coverage['claims'],
      'opcode_inventory_scope': coverage['input_opcode_inventory_scope']},
 'ledger_recommendations': {name: {'state': 'open_implementation_scope', 'closed_by_this_review': False}
       for name in ('general_core_checker', 'whole_language_selfhost')},
}
write('F4_CORE_CAPABILITY_REVIEW.json', review)
members = [ROOT / 'F4_CORE_CAPABILITY_REVIEW.json', ROOT / 'F4_CORE_CAPABILITY_REVIEW.zh-CN.md',
           ROOT / 'build_readonly_review.py'] + [ROOT / 'source' / row['path'] for row in sources]
inventory = []
for path in members:
    raw = path.read_bytes()
    inventory.append({'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': digest(raw)})
write('REVIEW-MANIFEST.json', {'schema': 'hepta.audit.readonly-review-members.v1', 'members': inventory})
members.append(ROOT / 'REVIEW-MANIFEST.json')
archive = ROOT / 'F4-core-capability-readonly-v1.tar.xz'
with tarfile.open(archive, 'x:xz') as output:
    for path in members:
        output.add(path, arcname=path.relative_to(ROOT).as_posix(), recursive=False)
with tarfile.open(archive, 'r:xz') as data:
    entries = data.getmembers()
    assert all(row.isfile() for row in entries)
    assert len(entries) == len(members) and len({row.name for row in entries}) == len(entries)
    for entry in entries:
        assert data.extractfile(entry).read() == (ROOT / entry.name).read_bytes()
body = archive.read_bytes()
write('ARCHIVE.json', {'path': str(archive), 'bytes': len(body), 'sha256': digest(body),
                      'members': len(members), 'frozen_source_files': len(sources),
                      'original_static_test_methods': 86, 'tests_executed': False})
print(json.dumps({'archive': str(archive), 'bytes': len(body), 'sha256': digest(body),
                  'members': len(members), 'frozen_source_files': len(sources)}))
