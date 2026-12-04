"""Independently inspect the full F24 authoring data and source; no native execution."""
from pathlib import Path
import ast
import base64
import hashlib
import json
import re
import zlib

BASE = Path(__file__).resolve().parent
SRC = BASE.parent / 'nominal-publication-f24-authoring-v1/review-v2'
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
def read(name):
    return (SRC / name).read_bytes()
def patch(source, delta):
    original = source.splitlines(keepends=True)
    lines = delta.splitlines(keepends=True)
    result = []
    consumed = 0
    position = 0
    hunks = 0
    while position < len(lines):
        line = lines[position]
        if not line.startswith('@@ '):
            assert line.startswith(('--- ', '+++ '))
            position += 1
            continue
        match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
        assert match
        start = int(match.group(1)) - 1
        old_count = int(match.group(2) or 1)
        new_count = int(match.group(4) or 1)
        assert start >= consumed
        result += original[consumed:start]
        consumed = start
        position += 1
        removed = added = 0
        while position < len(lines) and not lines[position].startswith('@@ '):
            line = lines[position]
            assert line[:1] in (' ', '-', '+')
            if line[:1] in (' ', '-'):
                assert consumed < len(original) and original[consumed] == line[1:]
                consumed += 1
                removed += 1
            if line[:1] in (' ', '+'):
                result.append(line[1:])
                added += 1
            position += 1
        assert (removed, added) == (old_count, new_count)
        hunks += 1
    result += original[consumed:]
    return ''.join(result), hunks

author = read('native_source_author.py')
assert pin(author)['git_blob'] == 'b1136b88d2966884d48cbfb4ff4a121671ba01da'
original = (BASE / 'original_author.py').read_bytes()
assert pin(original)['git_blob'] == '4e81d8601efec121a6f4b861a58f5768cb357a69'
forward, forward_count = patch(original.decode(), read('author-forward.diff').decode())
inverse, inverse_count = patch(author.decode(), read('author-inverse.diff').decode())
assert forward.encode() == author and inverse.encode() == original
before_ast, after_ast = ast.parse(original), ast.parse(author)
before_functions = {node.name: ast.get_source_segment(original.decode(), node) for node in ast.walk(before_ast) if isinstance(node, ast.FunctionDef)}
after_functions = {node.name: ast.get_source_segment(author.decode(), node) for node in ast.walk(after_ast) if isinstance(node, ast.FunctionDef)}
for name in ('pin', 'save', 'physical', 'git', 'inventory', 'module'):
    segment = after_functions[name].replace('NOMINAL_SOURCE_AUTHORING_STAGE', 'ARCHIVE_FORWARD_AUTHORING_STAGE')
    assert segment == before_functions[name], name
module_calls = [node for node in ast.walk(after_ast) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'module']
assert [(ast.literal_eval(call.args[0]), ast.literal_eval(call.args[1]), ast.literal_eval(call.args[3]) if len(call.args) == 4 else 60) for call in module_calls] == [
    ('nominal-source-controls', 'unittest', 60),
    ('native-preseed', 'tools.hia_native_cold_preseed', 180),
    ('native-source-prepare', 'tools.hia_native_cold_prepare', 180)]
request = json.loads(read('REQUEST.json'))
assert request['candidate_author'] == pin(author)
assert request['execution_status'] == 'NOT_RUN'
assert request['original_native_invocation_seconds'] == 30 and request['original_prepare_calls'] == 9
assert all(stage['cleanup_seconds'] == 3 for stage in request['stages'])
carrier_raw = read('payload-carrier.json')
assert pin(carrier_raw) == request['payload_carrier']
carrier = json.loads(carrier_raw)
compressed = base64.b64decode(carrier['base64'], validate=True)
assert pin(compressed) == carrier['compressed'] == request['payload_compressed']
decoder = zlib.decompressobj(31)
raw = decoder.decompress(compressed, carrier['payload']['bytes'] + 1)
assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
assert pin(raw) == carrier['payload'] == request['payload_decoded']
payload = json.loads(raw)
expected = {row['path']: row for row in json.loads((BASE / 'expected-files.json').read_bytes())['files']}
assert len(expected) == 9
overlay = {row['path']: row for row in payload['overlays']}
assert len(overlay) == len(payload['overlays']) == 8
assert set(overlay) == set(expected) - {'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
comparison = payload['expected_contract_comparison_only']
assert comparison['write_to_source_permitted'] is False
all_rows = dict(overlay)
all_rows[comparison['path']] = comparison
for name, row in all_rows.items():
    assert row['before'] == expected[name]['before']
    assert row['candidate'] == expected[name]['candidate']
    assert pin(row['content'].encode()) == expected[name]['candidate']
before_rows = json.loads((BASE.parent / 'f23-root/source-after.json').read_bytes())
before = {row['path']: row for row in before_rows}
assert len(before) == 8599 and sum(row['bytes'] for row in before.values()) == 563683947
for name, row in expected.items():
    if row['before'] is None:
        assert name not in before
    else:
        assert {key: before[name][key] for key in ('bytes', 'sha256', 'git_blob')} == row['before']
after = dict(before)
for name, row in all_rows.items():
    after[name] = dict(row['candidate'], path=name, mode='100644')
assert len(after) == 8600 and sum(row['bytes'] for row in after.values()) == 563788399
def tree(rows):
    root = {}
    for row in rows:
        pieces = row['path'].split('/')
        node = root
        for part in pieces[:-1]:
            node = node.setdefault(part, {})
        assert pieces[-1] not in node
        node[pieces[-1]] = (row['mode'], row['git_blob'])
    def emit(node):
        raw = bytearray()
        for name, value in sorted(node.items(), key=lambda item: (item[0] + ('/' if isinstance(item[1], dict) else '')).encode()):
            mode, oid = ('40000', emit(value)) if isinstance(value, dict) else value
            raw.extend(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return emit(root)
assert tree(before.values()) == '3bec677c931562458f2351f4bb98c9ef02bd0c32'
assert tree(after.values()) == request['projected_after_tree_comparison_only'] == '2de877afbc69f2f5dd81028499aec3d63f68014c'
native = json.loads((BASE.parent / 'f23-root/native-source-after.json').read_bytes())
assert len(native) == 1897
assert len(set(native) & set(overlay)) == 5
result = {'schema': 'hepta.f24.root-complete-authoring-source-review.v1',
          'passed': True, 'author': pin(author), 'request': pin(read('REQUEST.json')),
          'carrier': pin(carrier_raw), 'payload': pin(raw),
          'complete_original_author_forward_inverse': True,
          'forward_hunks': forward_count, 'inverse_hunks': inverse_count,
          'six_original_functions_retained_with_only_progress_label_change': True,
          'all_nine_candidate_files_full_bytes_pinned': True,
          'contract_comparison_not_overlaid': True, 'native_source_count': 1897,
          'changed_native_input_count_before_contract': 5,
          'before_files': len(before), 'after_files': len(after), 'after_bytes': 563788399,
          'before_tree': tree(before.values()), 'projected_after_tree': tree(after.values()),
          'original_module_budgets': [60, 180, 180], 'cleanup_seconds_each': 3,
          'native_execution_started_by_review': False,
          'native_and_installed_qualification_granted': False,
          'host_tmpdir_scope_explicit': request['tmpdir_scope']}
(BASE / 'root-review.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))
