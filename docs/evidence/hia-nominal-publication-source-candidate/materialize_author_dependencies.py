"""Materialize exact existing source blobs for unmodified hosted authors only."""
from pathlib import Path
import ast
import hashlib
import json
import shutil

BASE = Path(__file__).resolve().parent
FIXTURE = BASE / 'host-fixture'
ROWS = {r['path']: r for r in json.loads((BASE / 'f23-files.json').read_bytes())}
ROOTS = [BASE / 'before',
    Path('/tmp/runtime-r9-projection-a0c846c577cc-v1/archive-codec-profile-fix-v1/baseline'),
    Path('/tmp/runtime-r9-projection-a0c846c577cc-v1/archive-codec-profile-fix-v1/profile-fixed'),
    Path('/tmp/runtime-r9-projection-a0c846c577cc-v1/f21-core-review/source')]
SEEDS = ['tools/generate_hia_core_edit_templates.py',
         'tools/generate_hia_nominal_transport_adapters.py']

def git(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def checked(path, relative):
    if not path.is_file():
        return None
    raw = path.read_bytes()
    return raw if git(raw) == ROWS[relative]['sha'] else None

def module_path(module):
    name = module.replace('.', '/')
    for path in (name + '.py', name + '/__init__.py'):
        if path in ROWS:
            return path
    return None

def imports(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
        return
    if isinstance(node, ast.Import):
        for alias in node.names:
            found = module_path(alias.name)
            if found:
                yield found
    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        found = module_path(node.module)
        if found:
            yield found
        for alias in node.names:
            found = module_path(node.module + '.' + alias.name)
            if found:
                yield found
    for child in ast.iter_child_nodes(node):
        yield from imports(child)

queue = list(SEEDS)
seen = set()
missing = []
records = []
while queue:
    relative = queue.pop(0)
    if relative in seen:
        continue
    seen.add(relative)
    target = FIXTURE / relative
    raw = checked(target, relative)
    origin = 'already-exact'
    if raw is None:
        for source_root in ROOTS:
            raw = checked(source_root / relative, relative)
            if raw is not None:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                origin = str(source_root / relative)
                break
    if raw is None:
        missing.append(ROWS[relative])
        continue
    assert git(target.read_bytes()) == ROWS[relative]['sha']
    records.append({'path': relative, 'git_blob': git(raw), 'bytes': len(raw),
                    'sha256': hashlib.sha256(raw).hexdigest(), 'origin': origin})
    queue.extend(imports(ast.parse(raw)))
result = {'schema': 'nominal-original-author-import-inventory-v1',
          'source_commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
          'materialized': sorted(records, key=lambda x: x['path']),
          'missing': sorted(missing, key=lambda x: x['path']),
          'complete': not missing}
(BASE / 'author-import-inventory.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'materialized': len(records), 'missing': missing}, indent=2))
