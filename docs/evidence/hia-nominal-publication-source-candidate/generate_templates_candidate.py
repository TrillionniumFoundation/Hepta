"""Use unchanged F23 hosted template authors; never run a produced image."""
from pathlib import Path
import hashlib
import json
import sys
import time

BASE = Path(__file__).resolve().parent
FIXTURE = BASE / 'host-fixture'
OUTPUT = BASE / 'template-authoring-v1'
sys.path.insert(0, str(FIXTURE))
from tools import generate_hia_core_edit_templates as core
from tools import generate_hia_nominal_transport_adapters as transport
from tools import build_hia_core_edit as builder
from tools.build_hia_agent_batch_commit import assemble_adapter
from tools.build_hia_sqlite_pager import assemble

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def inventory():
    return {str(p.relative_to(FIXTURE)): identity(p.read_bytes())
            for p in sorted(FIXTURE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}

def render():
    name = 'tools/hia_core_edit_publish_program.S'
    group = builder.STATIC_ADAPTER_ROLES[name][0]
    external = b'.set HIA_NOMINAL_EXTERNAL_OBJECTS,1\n'
    variants = (external, b'.set HIA_VERIFIED_PUBLISH,1\n', b'.set HIA_CONSTRUCTOR_ASSEMBLY,1\n')
    roles = [(name, index, prefix) for index, (name, prefix) in
             enumerate(zip(transport.TRANSPORT_ROLES, variants, strict=True))]
    publication = transport.TRANSPORT_TEMPLATES['publication']
    return {group: core.render(group).encode(),
            publication: transport.render_objects(publication, roles[1:], record_slice=slice(None)).encode()}

OUTPUT.mkdir()
start = time.monotonic_ns()
rows = {r['path']: r for r in json.loads((BASE / 'f23-files.json').read_bytes())}
before_inventory = inventory()
for name, record in before_inventory.items():
    if name not in rows or record['git_blob'] != rows[name]['sha']:
        raise AssertionError('fixture is not exact F23: ' + name)
(OUTPUT / 'source-before.json').write_text(json.dumps(before_inventory, indent=2, sort_keys=True) + '\n')
baseline = render()
for path, raw in baseline.items():
    assert raw == (BASE / 'before' / path).read_bytes(), 'original author does not reproduce F23: ' + path
    target = OUTPUT / 'baseline' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
name = 'tools/hia_core_edit_publish_program.S'
original = (FIXTURE / name).read_bytes()
candidate = (BASE / 'candidate' / name).read_bytes()
assert identity(original)['git_blob'] == 'd79fbab0f441ddecfdac3a2b059972e07232507d'
assert identity(candidate)['git_blob'] == 'cebd1566fc59645cef04344bc123a2be9cc1942f'
objects = {}
for label, raw in (('before', original), ('candidate', candidate)):
    folder = OUTPUT / ('standalone-' + label)
    folder.mkdir()
    stub, symbols, obj_sha = assemble_adapter(folder, name, raw)
    objects[label] = {'text': identity(stub), 'object_sha256': obj_sha, 'symbols': symbols}
    verified = OUTPUT / ('verified-' + label)
    verified.mkdir()
    objects[label]['verified_object'] = identity(assemble(verified, name, b'.set HIA_VERIFIED_PUBLISH,1\n' + raw))
assert objects['before']['text'] == objects['candidate']['text']
assert objects['before']['object_sha256'] == objects['candidate']['object_sha256']
assert objects['before']['symbols'] == objects['candidate']['symbols']
try:
    (FIXTURE / name).write_bytes(candidate)
    during_inventory = inventory()
    changed = [p for p in before_inventory if before_inventory[p] != during_inventory[p]]
    assert changed == [name]
    generated = render()
finally:
    (FIXTURE / name).write_bytes(original)
for path, raw in generated.items():
    target = BASE / 'candidate' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
after_inventory = inventory()
assert before_inventory == after_inventory
(OUTPUT / 'source-during.json').write_text(json.dumps(during_inventory, indent=2, sort_keys=True) + '\n')
(OUTPUT / 'source-after.json').write_text(json.dumps(after_inventory, indent=2, sort_keys=True) + '\n')
report = {'schema': 'nominal-original-template-authoring-v1',
          'source_commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
          'source_tree': '3bec677c931562458f2351f4bb98c9ef02bd0c32',
          'host_fixture_files': len(before_inventory),
          'original_authors_unmodified': True,
          'original_two_templates_whole_bytes_reproduced': True,
          'source_during_changed_paths': changed,
          'source_before_after_whole_identity_equal': True,
          'standalone_complete_object_text_and_symbols_unchanged': True,
          'objects': objects,
          'templates': {p: {'before': identity(baseline[p]), 'candidate': identity(raw)}
                        for p, raw in generated.items()},
          'elapsed_ns': time.monotonic_ns() - start,
          'native_executed': False, 'native_cold_qualified': False,
          'assembly_limits': {'cpu_seconds': 10, 'address_space_bytes': 268435456,
                              'stack_bytes': 8388608, 'file_bytes': 1048576,
                              'command_seconds': 20, 'inspection_command_seconds': 10},
          'passed': True}
(OUTPUT / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'elapsed_ns': report['elapsed_ns'],
                  'template_paths': list(report['templates']), 'native_executed': False}))
