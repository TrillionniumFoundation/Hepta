"""Copy three fixed public source files and apply one explicit selector branch."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

base = Path('/tmp/runtime-private-header-pipeline1919-001/source')
out = Path('/tmp/hia-private-header-pipeline-package-domain-001')
expected = {
    'MANIFEST.in': (255286, 'ad47870795b764f6c2c274a36765efd169e654b3'),
    'tools/hia_selfhost_contract.py': (451270, 'aeb81ea7a12fd85c24f8df45e5835f6b2aecbf14'),
    'tools/hia_build_profile_current_package.py': (20050, '2c78aecc06f76e7fa89206d2610c1d7f60bb3bea'),
}
names = ('tools/hia_private_header_core_pipeline_package_domain.py',
         'tests/test_hia_private_header_core_pipeline_package_domain.py',
         'docs/HIA_PRIVATE_HEADER_CORE_PIPELINE_PACKAGE_DOMAIN.md')
result = []
for name, (size, git) in expected.items():
    raw = (base / name).read_bytes()
    assert len(raw) == size and hashlib.sha1(b'blob ' + str(size).encode() + b'\0' + raw).hexdigest() == git
    if name == 'MANIFEST.in':
        anchor = 'include docs/HIA_CURRENT_CORE_PIPELINE_PACKAGE_DOMAIN.md\n'
        added = ''.join('include ' + p + '\n' for p in names)
        a, b = anchor, anchor + added
    elif name == 'tools/hia_selfhost_contract.py':
        anchor = "    'docs/HIA_CURRENT_CORE_PIPELINE_PACKAGE_DOMAIN.md',\n"
        added = ''.join('    ' + repr(p) + ',\n' for p in names)
        a, b = anchor, anchor + added
    else:
        assert raw.count(b'\nPROFILE_PIN = None\n') == 1
        a = "            if source_profile == 'current-core-native-pipeline-v1':\n"
        b = "            if source_profile == 'private-header-core-native-pipeline-v1':\n                from tools.hia_private_header_core_pipeline_package_domain import checked_catalogs\n            elif source_profile == 'current-core-native-pipeline-v1':\n"
    text = raw.decode()
    assert text.count(a) == 1 and b not in text
    changed = text.replace(a, b, 1)
    assert changed.replace(b, a, 1).encode() == raw
    if name.endswith('.py'):
        ast.parse(changed)
    for root, content in ((out / 'review' / 'retained', raw), (out / 'source', changed.encode())):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    result.append({'path': name, 'before': {'bytes': size, 'git_blob': git},
                   'edits': [{'before': a, 'after': b, 'count': 1}],
                   'complete_inverse': True})
    (out / 'review' / (Path(name).name + '.diff')).write_text(''.join(difflib.unified_diff(
        text.splitlines(True), changed.splitlines(True), fromfile='a/' + name, tofile='b/' + name)))
(out / 'review' / 'REGISTRATION_EDITS.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'changed_files': len(result), 'new_registered_paths': list(names),
                  'project_imported': False, 'source_only': True}))
