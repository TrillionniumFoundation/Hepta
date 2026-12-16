"""Find exact fixed Git sources needed by the registration module imports."""
from pathlib import Path
import ast
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'source'
tree = json.loads((HERE / 'NORMAL_TREE.json').read_bytes())
rows = {r['path']: r for r in tree['tree'] if r['type'] == 'blob'}
for source in (HERE / 'original').rglob('*'):
    if not source.is_file():
        continue
    name = source.relative_to(HERE / 'original').as_posix()
    raw = source.read_bytes()
    if name not in rows or hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != rows[name]['sha']:
        raise ValueError('original fixed source differs: ' + name)
    target = ROOT / name
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(0o644)

def imports(nodes):
    for node in nodes:
        if isinstance(node, ast.Import):
            for item in node.names:
                yield item.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module in ('tools', 'hepta', 'tests'):
                for item in node.names:
                    yield node.module + '.' + item.name
            else:
                yield node.module
        elif isinstance(node, (ast.If, ast.Try)):
            yield from imports(node.body)
            yield from imports(node.orelse)
            if isinstance(node, ast.Try):
                yield from imports(node.finalbody)
                for handler in node.handlers:
                    yield from imports(handler.body)

pending = ['tools/hia_native_budgeted_core_pipeline_native_profile.py',
           'tools/hia_native_budgeted_core_pipeline_package_domain.py',
           'tests/test_hia_native_budgeted_core_pipeline_package_domain.py',
           'tools/build_hia_native_distribution.py',
           'tools/hia_native_release_dependencies.py']
seen = set()
missing = {}
while pending:
    name = pending.pop()
    if name in seen:
        continue
    seen.add(name)
    path = ROOT / name
    if not path.exists():
        if name in rows:
            missing[name] = rows[name]
        continue
    for module in imports(ast.parse(path.read_bytes()).body):
        if module.split('.')[0] not in ('tools', 'hepta', 'tests'):
            continue
        candidate = module.replace('.', '/') + '.py'
        if candidate in rows or (ROOT / candidate).exists():
            pending.append(candidate)
        else:
            candidate = module.replace('.', '/') + '/__init__.py'
            if candidate in rows or (ROOT / candidate).exists():
                pending.append(candidate)
        parts = module.split('.')[:-1]
        for index in range(1, len(parts) + 1):
            init = '/'.join(parts[:index]) + '/__init__.py'
            if init in rows or (ROOT / init).exists():
                pending.append(init)

# Full pinned source bytes are required even when a module is not imported.
for name in ('tools/hia_native_budgeted_core_pipeline_native_profile.py',
             'tools/hia_private_header_core_pipeline_native_profile.py',
             'tools/hia_current_core_pipeline_native_profile.py',
             'tools/hia_current_core_native_profile.py'):
    path = ROOT / name
    if not path.exists():
        continue
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ('INPUT_PINS', 'PARENT_INPUTS') for t in node.targets):
            for item in ast.literal_eval(node.value):
                if not (ROOT / item).exists():
                    missing[item] = rows[item]
    if name.endswith('/hia_current_core_native_profile.py'):
        values = {n.targets[0].id: n.value for n in ast.parse(path.read_bytes()).body
                  if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
        for short, role, size, digest, backend in ast.literal_eval(values['COMPONENTS']):
            item = 'examples/hia_bootstrap/' + role + '.hepta'
            if not (ROOT / item).exists():
                missing[item] = rows[item]

result = {'tree': tree['sha'], 'seen': sorted(seen), 'missing': [missing[k] for k in sorted(missing)]}
(HERE / 'NEEDED.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'seen': len(seen), 'missing': result['missing']}, sort_keys=True))
