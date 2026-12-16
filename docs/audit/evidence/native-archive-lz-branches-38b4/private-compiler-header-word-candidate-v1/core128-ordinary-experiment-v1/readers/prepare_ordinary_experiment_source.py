"""Prepare isolated source files only; import no project and execute no component."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import stat

P = Path('/tmp/hia-private-header-core128-001')
OUT = P / 'ordinary-experiment-v1'
OUT.mkdir(mode=0o700)
SOURCE = OUT / 'source'
SOURCE.mkdir(mode=0o700)

def pin(b):
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()}

def write(p, b, mode=0o644):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(b)
    p.chmod(mode)

def wire(v):
    return (json.dumps(v, sort_keys=True, indent=2) + '\n').encode()

config = json.loads((P / 'native-audit-v1/INPUTS.json').read_bytes())
for rel, expected in config['source_files'].items():
    p = Path(config['source_root']) / rel
    b = p.read_bytes()
    assert pin(b) == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob')}
    assert stat.S_IMODE(p.stat().st_mode) == expected['mode']
    write(SOURCE / rel, b, expected['mode'])

base = (P / 'normal-integration-v2/hepta/hia_private_header_core_compiler.py').read_text()
changes = []
def change(a, b):
    global base
    assert base.count(a) == 1, (a, base.count(a))
    base = base.replace(a, b)
    changes.append({'before': a, 'after': b})

change('"""Explicit ordinary compiler component for the private-header two-object build.',
       '"""Isolated experimental compiler component for the actual private-header two-object build.\n\n'
       'This named selector accepts only the finite audit construction schema.\n'
       'It neither registers normal COMPONENT_PRODUCTION nor changes the normal\n'
       'private-header selector. No cold or release qualification is inherited.')
change("PROFILE = 'hia.private-header-core-compiler.v1-linux-x86_64'",
       "PROFILE = 'hia.audit-private-header-core-compiler.v1-linux-x86_64'")
change("SCHEMA = 'hepta.hia.private-header-core-compiler-selection.v1'",
       "SCHEMA = 'hepta.hia.audit-private-header-core-compiler-selection.v1'")
change("report.get('schema') == 'hepta.private-header-module-build-observation.v1'",
       "report.get('schema') == 'hepta.audit.private-header-module-build-observation.v1'\n"
       "             and report.get('observation_domain') == 'isolated-private-header-128-module-experiment'\n"
       "             and report.get('normal_component_production_created') is False\n"
       "             and report.get('normal_128_compiler_publication_created') is False\n"
       "             and report.get('cold_qualification_inherited') is False\n"
       "             and report.get('target_executed') is False")
change("'normal component construction was not completely observed'",
       "'isolated experimental component construction was not completely observed'")
change("'machine_code_refinement_proved': False, 'full_language_self_bootstrap_qualified': False}",
       "'machine_code_refinement_proved': False, 'full_language_self_bootstrap_qualified': False,\n"
       "             'experimental_build_only': True, 'normal_component_production_created': False,\n"
       "             'cold_qualification_inherited': False}")
original = (P / 'normal-integration-v2/hepta/hia_private_header_core_compiler.py').read_text()
back = base
for c in reversed(changes):
    assert back.count(c['after']) == 1
    back = back.replace(c['after'], c['before'])
assert back == original
old_classes = {n.name: ast.get_source_segment(original, n) for n in ast.parse(original).body if isinstance(n, ast.ClassDef)}
new_classes = {n.name: ast.get_source_segment(base, n) for n in ast.parse(base).body if isinstance(n, ast.ClassDef)}
assert new_classes == old_classes
rel = 'hepta/hia_private_header_core_experiment.py'
write(SOURCE / rel, base.encode())
write(OUT / 'CONSUMER.diff', ''.join(difflib.unified_diff(original.splitlines(True), base.splitlines(True),
      fromfile='normal-v2/hepta/hia_private_header_core_compiler.py', tofile=rel)).encode())
write(OUT / 'CONSUMER_REPLACEMENTS.json', wire(changes))
cli_old = (P / 'ordinary-original/prepare_hia_current_budgeted_core_compiler.py').read_text()
cli = cli_old.replace('"""Write an explicit manifest for an already observed current-Core build."""',
                      '"""Write an isolated manifest for the already observed private-header audit build."""')
cli = cli.replace('from hepta.hia_current_budgeted_core_compiler import',
                  'from hepta.hia_private_header_core_experiment import')
assert cli.replace('"""Write an isolated manifest for the already observed private-header audit build."""',
                   '"""Write an explicit manifest for an already observed current-Core build."""').replace(
                   'from hepta.hia_private_header_core_experiment import',
                   'from hepta.hia_current_budgeted_core_compiler import') == cli_old
write(SOURCE / 'tools/prepare_hia_private_header_core_experiment.py', cli.encode())
write(OUT / 'CLI.diff', ''.join(difflib.unified_diff(cli_old.splitlines(True), cli.splitlines(True),
      fromfile='ordinary-original/prepare_hia_current_budgeted_core_compiler.py',
      tofile='tools/prepare_hia_private_header_core_experiment.py')).encode())
files = {str(p.relative_to(SOURCE)): {**pin(p.read_bytes()), 'mode': stat.S_IMODE(p.stat().st_mode)}
         for p in sorted(SOURCE.rglob('*')) if p.is_file()}
assert len(files) == 157
assert {k: files[k] for k in config['source_files']} == config['source_files']
write(OUT / 'SOURCE_FILES.json', wire(files))
review = {'schema': 'hepta.audit.private-header128-ordinary-source-static.v1',
          'retained_source_files': 155, 'source_files': len(files),
          'all_155_prior_files_complete_bytes_and_modes_unchanged': True,
          'normal_selector_changed': False, 'full_inverse': True,
          'entire_classes_unchanged': sorted(old_classes),
          'new_source_files': {k: files[k] for k in files if k not in config['source_files']},
          'source_closure_is_full_repository': False, 'project_imports': 0, 'native_calls': 0}
write(OUT / 'SOURCE_STATIC.json', wire(review))
print(json.dumps(review, sort_keys=True))
