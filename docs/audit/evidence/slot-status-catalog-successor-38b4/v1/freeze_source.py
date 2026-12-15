"""Byte/AST inventory of owned candidate; imports no product code."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
BEFORE, AFTER = ROOT / 'before', ROOT / 'after'
OUT = ROOT / 'source-review-v1'
OUT.mkdir(exist_ok=True)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def body(raw, name, classname=None):
    tree = ast.parse(raw)
    nodes = tree.body if classname is None else next(n.body for n in tree.body if isinstance(n, ast.ClassDef) and n.name == classname)
    node = next(n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    return ast.get_source_segment(raw.decode(), node).encode()


def static_string(file, name):
    tree = ast.parse((ROOT / file).read_bytes())
    row = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    return ast.literal_eval(row.value)


old_service = (BEFORE / 'hepta/hepta/hia_agent_service.py').read_bytes()
new_service = (AFTER / 'hepta/hepta/hia_agent_service.py').read_bytes()
unchanged = ('_hia_adopt', '_hia_rollback', '_conditional_slot', '_reference_slot_conditional',
             'inspect_slot', '_slot_snapshot', '_reference_slot_snapshot')
for name in unchanged:
    assert body(old_service, name, 'HIAAgentService') == body(new_service, name, 'HIAAgentService'), name
new = ast.parse(new_service)
cls = next(n for n in new.body if isinstance(n, ast.ClassDef) and n.name == 'HIAAgentService')
added = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ('_hia_slot_status','_replay_slot_status')]
assert len(added) == 2
inverse = new_service.decode()
for node in added:
    lines = inverse.splitlines(keepends=True)
    # Locate exact original segment, including its existing four-space indent.
    text = ''.join(new_service.decode().splitlines(keepends=True)[node.lineno-1:node.end_lineno])
    assert inverse.count(text) == 1
    inverse = inverse.replace(text + '\n', '', 1)
inverse = inverse.replace('            key_field = "observation_id" if tool == "hia_slot_status" else "request_key"\n'
    '            candidate_key = arguments.get(key_field) if type(arguments) is dict else None\n',
    '            candidate_key = arguments.get("request_key") if type(arguments) is dict else None\n')
inverse = inverse.replace('                            if tool == "hia_slot_status":\n'
    '                                return self._replay_slot_status(cached, arguments)\n', '')
assert inverse.encode() == old_service

old_journal = (BEFORE / 'hepta/hepta/hia_agent_journal_native.py').read_text()
new_journal = (AFTER / 'hepta/hepta/hia_agent_journal_native.py').read_text()
journal_inverse = new_journal.replace("'hia_rollback', 'hia_slot_status', 'hia_resource_read'", "'hia_rollback', 'hia_resource_read'")
journal_inverse = journal_inverse.replace('or word(16) > 13 or word(24)', 'or word(16) > 12 or word(24)')
journal_inverse = journal_inverse.replace('                        if tool == "hia_slot_status":\n'
    '                            return service._replay_slot_status(cached, arguments)\n', '')
assert journal_inverse == old_journal

old_author = (BEFORE / 'hepta/tools/generate_hia_agent_journal.py').read_text()
new_author = (AFTER / 'hepta/tools/generate_hia_agent_journal.py').read_text()
inverse = new_author.replace("'hia_rollback', 'hia_slot_status', 'hia_resource_read'", "'hia_rollback', 'hia_resource_read'")
inverse = inverse.replace('        if role < 1 or role > 12:\n', '        if role < 1 or role > 11:\n')
inverse = inverse.replace('    if code == 13:\n        put(w, p + 8, 7)\n', '    if code == 12:\n        put(w, p + 8, 7)\n')
inverse = inverse.replace('    key_field = 3\n    if code == 12:\n        key_field = 9\n    key = field(w, arguments, key_field)\n', '    key = field(w, arguments, 3)\n')
inverse = inverse.replace("'selfhost_execution_backend', 'observation_id')),", "'selfhost_execution_backend')),")
assert inverse == old_author

slot_tool = static_string('build_candidate.py', 'SLOT_TOOL')
controls = static_string('bind_catalog_sources.py', 'CONTROLS')
for name in ('generate_hia_agent_native_contract_c703.py', 'generate_hia_agent_native_contract_extended.py'):
    before = (BEFORE / 'hepta/tools' / name).read_text()
    after = (AFTER / 'hepta/tools' / name).read_text()
    after = after.replace(slot_tool, '', 1).replace(controls, '', 1)
    after = after.replace("    'hia_slot_status': {'catalog_sha256': 'd' * 64, 'observation_id': 'fixture:observation',\n"
                          "                        'target_slot': 'fixture:slot'},\n", '', 1)
    assert after == before, name

catalog_equality = {}
for old_name, new_name, profile in (
    ('hia_tool_catalog.json','hia_tool_catalog.json','agent-extended-v1'),
    ('hia_tool_catalog_c703_native_v1.json','hia_tool_catalog_c703_native_v1.json','native-c703-v1')):
    old = (BEFORE / 'runtime/src/mcp' / old_name).read_bytes()
    new = (AFTER / 'runtime/src/mcp' / new_name).read_bytes()
    decoded = json.loads(new); assert len(decoded['tools']) == 12
    assert decoded['tools'].pop()['name'] == 'hia_slot_status'
    restored = (json.dumps(decoded, ensure_ascii=False, indent=2) + '\n').encode()
    assert restored == old
    catalog_equality[profile] = {'old': pin(old), 'new': pin(new), 'full_inverse_exact': True}

for p in AFTER.rglob('*.py'):
    ast.parse(p.read_bytes(), filename=str(p))
old_provider = (BEFORE / 'runtime/src/mcp/hia_provider.rs').read_text()
new_provider = (AFTER / 'runtime/src/mcp/hia_provider.rs').read_text()
same_rust = []
for start, end in (
    ('fn process_params(', 'pub(crate) fn mutation_owner_key('),
    ('fn validate_report_with_contract(', 'fn operation('),
    ('async fn observe_frozen(', 'async fn execute_selected('),
):
    assert old_provider[old_provider.index(start):old_provider.index(end)] == new_provider[new_provider.index(start):new_provider.index(end)]
    same_rust.append(start)
old_mutation = old_provider[old_provider.index('pub(crate) fn mutation_owner_key('):old_provider.index('\nimpl PreparedRequest')]
new_mutation = new_provider[new_provider.index('pub(crate) fn mutation_owner_key('):new_provider.index('/// An observation is a durable request')]
assert old_mutation.rstrip() == new_mutation.rstrip()
same_rust.append('pub(crate) fn mutation_owner_key(')

changes = []
all_diff, code_diff = [], []
for p in sorted(AFTER.rglob('*')):
    if not p.is_file(): continue
    rel = p.relative_to(AFTER).as_posix(); raw = p.read_bytes()
    prior = BEFORE / rel
    before = prior.read_bytes() if prior.exists() else b''
    if raw == before: continue
    if p.suffix in ('.py','.rs','.md'):
        category = 'source_or_tests'
    else:
        category = 'generated_or_retained_data'
    patch = ''.join(difflib.unified_diff(before.decode().splitlines(keepends=True), raw.decode().splitlines(keepends=True),
        fromfile='a/' + rel if prior.exists() else '/dev/null', tofile='b/' + rel))
    patch_name = rel.replace('/', '__') + '.diff'
    (OUT / patch_name).write_text(patch)
    changes.append({'path': rel, 'category': category,
                    'before': pin(before) if prior.exists() else None, 'after': pin(raw),
                    'diff': patch_name, 'diff_pin': pin(patch.encode())})
    all_diff.append(patch)
    if category == 'source_or_tests': code_diff.append(patch)
(OUT / 'SOURCE.diff').write_text(''.join(all_diff))
(OUT / 'SOURCE_CODE.diff').write_text(''.join(code_diff))
result = {'schema': 'hia.slot-observation.source-review.v1', 'status':'STATIC_INVERSE_PASS',
    'baselines': json.loads((ROOT / 'INPUTS.json').read_bytes()),
    'changes': changes, 'service_complete_inverse': True,
    'unchanged_slot_and_cas_methods': list(unchanged),
    'native_journal_bridge_complete_inverse': True, 'native_journal_author_complete_inverse': True,
    'catalog_author_complete_inverse': True, 'catalog_full_byte_inverses': catalog_equality,
    'unchanged_rust_bodies': same_rust,
    'rust_controls_added': 7, 'rust_controls_executed': False, 'rust_compilation': False,
    'rust_format': 'PENDING_NO_LOCAL_RUST_TOOLCHAIN',
    'native_hia_generation': False, 'native_execution': False, 'installed_fixture_execution': False,
    'qualification_transferred': False}
(OUT / 'STATIC.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'status':result['status'], 'changed_paths':len(changes),
    'hepta_changed':sum(x['path'].startswith('hepta/') for x in changes),
    'runtime_changed':sum(x['path'].startswith('runtime/') for x in changes),
    'code_diff':pin(''.join(code_diff).encode()), 'full_diff':pin(''.join(all_diff).encode()),
    'static':pin((OUT/'STATIC.json').read_bytes())}, indent=2))
