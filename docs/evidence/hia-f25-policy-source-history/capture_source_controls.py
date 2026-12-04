"""Capture the original source controls and the missing-history counterexample."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'source'
OUT = BASE / 'source-controls-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(path, value):
    with path.open('xb') as stream:
        stream.write((json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


OUT.mkdir(mode=0o700, exist_ok=False)
owner_path = BASE.parent / 'nominal-publication-f24-authoring-v1/reference-inputs/hia_selfhost_process_owner.py'
assert pin(owner_path.read_bytes())['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
spec = importlib.util.spec_from_file_location('original_process_owner', owner_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

files = {str(path.relative_to(SOURCE)): pin(path.read_bytes())
         for path in SOURCE.rglob('*') if path.is_file()}
save(OUT / 'candidate-source-before.json', files)
baseline = OUT / 'baseline-source'
shutil.copytree(SOURCE, baseline)
generator = 'tools/generate_hia_cold_toolchain_build.py'
(baseline / generator).write_bytes((BASE / 'before' / generator).read_bytes())
assert pin((baseline / generator).read_bytes())['git_blob'] == 'c3df44a2d3cab50bdb23c586ec7ee2b1000e33ac'

results = {}
environment = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
               'PYTHONDONTWRITEBYTECODE': '1'}
for label, root, methods, expected in (
        ('missing-history-counterexample', baseline,
         ['tests.test_hia_cold_construction_front.ColdConstructionFrontTests.test_two_historical_frontends_bind_complete_separate_source_lanes'], 1),
        ('original-seven-plus-three-controls', SOURCE, ['tests.test_hia_cold_construction_front'], 0)):
    directory = OUT / label
    directory.mkdir(mode=0o700)
    command = [sys.executable, '-B', '-m', 'unittest', '-v', *methods]
    started = time.monotonic_ns()
    result = module.run_owned(command, cwd=str(root), env=environment,
                             stdout_path=directory / 'test.stdout', stderr_path=directory / 'test.stderr',
                             receipt_path=directory / 'owner.json', qualification_seconds=60, cleanup_seconds=3)
    result['outer_observed_elapsed_ns'] = time.monotonic_ns() - started
    result['expected_returncode'] = expected
    assert result['returncode'] == expected and not result['timed_out']
    assert result['cleanup']['complete']
    stderr = (directory / 'test.stderr').read_text()
    if expected:
        assert 'FAILED (failures=1)' in stderr and 'core_edit/publication_policy' in stderr
        assert 'ERROR' not in stderr and 'Ran 1 test' in stderr
    else:
        assert 'Ran 10 tests' in stderr and stderr.rstrip().endswith('OK')
        assert 'FAIL' not in stderr and 'ERROR' not in stderr
    result['streams'] = {name: pin((directory / name).read_bytes()) for name in ('test.stdout', 'test.stderr')}
    save(directory / 'result.json', result)
    results[label] = result

plan_program = '''from pathlib import Path
from hashlib import sha256
import json,sys
from tools.generate_hia_cold_toolchain_build import Build, ROOT, stage_semantic
b=Build(ROOT);stage_semantic(b);s=b.stages[0];raw=s.p.pack()
Path(sys.argv[1]).write_bytes(raw)
Path(sys.argv[2]).write_text(json.dumps({'nodes':len(s.p.nodes),'bindings':s.bindings,'publications':b.publications,'plan_bytes':len(raw),'sha256':sha256(raw).hexdigest(),'description':s.p.describe()},indent=2)+'\\n')
'''
for label, root in (('before', baseline), ('after', SOURCE)):
    raw_path = OUT / (label + '-semantic-roots.hiacases')
    report_path = OUT / (label + '-semantic-roots.json')
    command = [sys.executable, '-B', '-c', plan_program, str(raw_path), str(report_path)]
    child = subprocess.run(command, cwd=root, env=environment, capture_output=True, timeout=60)
    (OUT / (label + '-plan.stdout')).write_bytes(child.stdout)
    (OUT / (label + '-plan.stderr')).write_bytes(child.stderr)
    assert child.returncode == 0 and not child.stdout and not child.stderr
before_plan = (OUT / 'before-semantic-roots.hiacases').read_bytes()
after_plan = (OUT / 'after-semantic-roots.hiacases').read_bytes()
original_plan = BASE.parent / 'f24-root/original-failures/original-source/examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases'
assert before_plan == original_plan.read_bytes()
assert pin(before_plan)['git_blob'] == 'c2153e989bd3b5342975ab9c820ff0b2ac346903'
before_description = json.loads((OUT / 'before-semantic-roots.json').read_bytes())
after_description = json.loads((OUT / 'after-semantic-roots.json').read_bytes())
assert before_description['bindings'] == after_description['bindings']
assert before_description['publications'] == after_description['publications']
for report in (before_description, after_description):
    assert all(row['args'][2:] == [20, 0, 0] for row in report['description'] if row['operation'] == 5)
assert {str(path.relative_to(SOURCE)): pin(path.read_bytes()) for path in SOURCE.rglob('*') if path.is_file()} == files
summary = {'schema': 'hepta.hia.policy-source-history-controls.v1', 'results': results,
           'before_plan': pin(before_plan), 'after_plan': pin(after_plan),
           'before_nodes': before_description['nodes'], 'after_nodes': after_description['nodes'],
           'construction_bindings_and_publications_identical': True,
           'all_original_per_call_deadlines_unchanged': True,
           'candidate_source_before_after_equal': True,
           'native_execution': False, 'whole_cold_qualified': False,
           'source_fixture_is_complete_git_checkout': False}
save(OUT / 'report.json', summary)
print(json.dumps({key: value for key, value in summary.items() if key != 'results'}, indent=2))
