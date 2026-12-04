from pathlib import Path
import difflib
import hashlib
import json
import yaml

BASE = Path('/workspace/scratch/a0c846c577cc')
OUT = BASE / 'f22-root'
F21 = '398a5507e1b141028d8df4c5348bc968c4817dc9'
TREE = 'd5d80a0821b2810da429534f9119903db543b58e'

def identity(raw):
    return {'bytes': len(raw), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(), 'sha256': hashlib.sha256(raw).hexdigest()}

def tree_hash(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def emit(node):
        encoded = bytearray()
        for name, value in sorted(node.items(), key=lambda item: (item[0] + ('/' if isinstance(item[1], dict) else '')).encode()):
            mode, sha = ('40000', emit(value)) if isinstance(value, dict) else value
            encoded.extend(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha))
        raw = bytes(encoded)
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return emit(root)

inventory = json.loads((BASE / 'f21-root/actual-authoring/selected/source-after.json').read_text())
assert len(inventory) == 8597 and sum(row['bytes'] for row in inventory) == 563581829
assert tree_hash(inventory) == TREE
old = {row['path']: row for row in inventory}
new = dict(old)
index = json.loads((BASE / 'vm-root/index.json').read_text())
changes = []
for item in index['files']:
    path = item['path']
    before = (BASE / 'vm-root/before' / path).read_bytes()
    after = (BASE / 'vm-root/after' / path).read_bytes()
    assert identity(before) == item['before']
    assert identity(after) == item['after']
    assert all(old[path][key] == value for key, value in identity(before).items())
    target = OUT / 'after' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(after)
    new[path] = {'path': path, 'mode': old[path]['mode'], **identity(after)}
    changes.append({'path': path, 'before': old[path], 'after': new[path], 'reason': 'Previously fully reviewed immutable independent VM metadata optimization; original operation/invoke/tick and original Source48/71 gate assertions preserved.'})

path = '.github/workflows/hia-core.yml'
before = (BASE / 'f21-package/original-hia-core.yml').read_bytes()
assert all(old[path][key] == value for key, value in identity(before).items())
text = before.decode()
needle = '"$RUNNER_TEMP/core-edit/nominal-constructor/hia-nominal-constructor" \\\n'
lines = text.splitlines(keepends=True)
matching = [line for line in lines if needle in line]
assert len(matching) == 1
line = matching[0]
added = line.replace('nominal-constructor/hia-nominal-constructor', 'supplied-proof/hia-safe-core-prove')
after_text = text.replace(line, line + added)
assert after_text.replace(added, '', 1) == text
after = after_text.encode()
old_yaml, new_yaml = yaml.safe_load(text), yaml.safe_load(after_text)
original_runs = []
for name, job in old_yaml['jobs'].items():
    for i, step in enumerate(job.get('steps', [])):
        changed = new_yaml['jobs'][name]['steps'][i]
        if step != changed:
            assert list(k for k in set(step) | set(changed) if step.get(k) != changed.get(k)) == ['run']
            script_added, = [part for part in changed['run'].splitlines(keepends=True) if 'core-edit/supplied-proof/hia-safe-core-prove' in part]
            assert changed['run'].replace(script_added, '', 1) == step['run']
            original_runs.append({'job': name, 'yaml_step': i, 'name': step.get('name'), 'before_sha256': hashlib.sha256(step['run'].encode()).hexdigest(), 'after_sha256': hashlib.sha256(changed['run'].encode()).hexdigest()})
            changed['run'] = step['run']
assert old_yaml == new_yaml and len(original_runs) == 1
target = OUT / 'after' / path
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(after)
new[path] = {'path': path, 'mode': old[path]['mode'], **identity(after)}
changes.append({'path': path, 'before': old[path], 'after': new[path], 'reason': 'Include the already source-built Safe Core proof companion in the original install/repack/reinstall package; original acceptance tests and budgets unchanged.'})
(OUT / 'core-package.patch').write_text(''.join(difflib.unified_diff(text.splitlines(keepends=True), after_text.splitlines(keepends=True), fromfile=path, tofile=path)))

cold = json.loads((BASE / 'f21-package/hia-cold.complete.json').read_text())
native = cold['source_manifest']
assert len(native) == 1897
assert not set(native).intersection(row['path'] for row in changes)
assert all(old[path]['sha256'] == sha for path, sha in native.items())
updated = [new[path] for path in sorted(new)]
after_tree = tree_hash(updated)
(OUT / 'source-before.json').write_text(json.dumps(inventory, sort_keys=True, separators=(',', ':')) + '\n')
(OUT / 'source-after.json').write_text(json.dumps(updated, sort_keys=True, separators=(',', ':')) + '\n')
report = {'schema': 'hepta.hia.frozen-source-integration-review.v1', 'base_commit': F21, 'base_tree': TREE, 'candidate_tree': after_tree, 'changed_files': changes, 'workflow_changes': original_runs, 'workflow_exactly_one_added_install_input': True, 'original_workflow_test_assertions_and_budgets_unchanged': True, 'full_source_files': len(updated), 'full_source_bytes': sum(row['bytes'] for row in updated), 'native_source_manifest_count': len(native), 'native_source_manifest_unchanged': True, 'new_native_or_package_execution': 'NOT_RUN', 'whole_native_stack_qualified': False, 'all_blockers_closed': False}
(OUT / 'root-integration-review.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({key: value for key, value in report.items() if key != 'changed_files'}, sort_keys=True))
print((OUT / 'core-package.patch').read_text())
