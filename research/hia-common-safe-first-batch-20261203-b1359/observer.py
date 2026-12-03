"""Compile the complete original safe release batch without changing its recipe."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
import time

ROOT = Path('/workspace/scratch/b1359c98bba6/hepta-decoder')
OUT = Path('/workspace/scratch/b1359c98bba6/safe-first-batch-native-v2')
COMMIT = '91bb753d88420e29250000c80e75b2e45da6d7c4'
COMPILER = Path('/workspace/scratch/b1359c98bba6/selfhost-d9-failure/cold-B3-original.flat')
sys.path.insert(0, str(ROOT))
from tools.build_hia_safe_core_binder import PARTS, MACHINE_PARTS, OBSERVATION_PARTS, OBLIGATION_PARTS
from tools.build_hia_supplied_safe_core_proof import HASH_SOURCE
from tools.generate_hia_safe_core_binder_packer import PACKER, PROOF_PACKER
from tools.generate_hia_supplied_safe_core_proof import SOURCE_PATH
from tools.generate_hia_supplied_safe_core_proof_packer import PACKER as FINAL_PACKER
from tools.generate_hia_release_safe_recipe import build_recipe, RESOURCE
from tools.qualify_hia_selfhost import compile_stage


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def frozen(name):
    raw = (ROOT / name).read_bytes()
    expected = subprocess.check_output(['git', '--no-replace-objects', '-C', str(ROOT),
                                        'show', COMMIT + ':' + name])
    assert raw == expected, name
    return raw


OUT.mkdir(mode=0o700)
compiler_raw = COMPILER.read_bytes()
assert pin(compiler_raw) == {'bytes': 641344, 'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}
groups = [('core_admission.hepta', 'core_proof_subject.hepta')]
groups.extend(tuple(Path(path).name for path in group.values())
              for group in (PARTS, MACHINE_PARTS, OBSERVATION_PARTS, OBLIGATION_PARTS))
packers = ('core_proof_subject_cli_packer.hepta', *(Path(PACKER).name for _ in range(3)), Path(PROOF_PACKER).name)
outer = (Path(SOURCE_PATH).name, Path(HASH_SOURCE).name)
names = sorted({*packers, *outer, Path(FINAL_PACKER).name, *(name for group in groups for name in group)})
assert len(names) == 18
recipe = frozen(RESOURCE)
assert build_recipe().binary() == recipe
sources = {name: frozen('examples/hia_bootstrap/' + name) for name in names}
dependencies = {name: pin(frozen(name)) for name in (
    'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py',
    'tools/generate_hia_release_safe_recipe.py', 'tools/hia_selfhost_limits.py')}
report = {'schema': 'hepta.safe-release-complete-source-batch-diagnostic.v1',
    'source_commit': COMMIT, 'original_recipe': pin(recipe), 'compiler': pin(compiler_raw),
    'original_stage_budgets_unchanged': True, 'dependencies': dependencies,
    'source_names': names, 'cases': [], 'whole_release_qualified': False,
    'native_safe_proof_link_and_install_qualified': False}
began = time.monotonic_ns()
for name, raw in sources.items():
    directory = OUT / name.removesuffix('.hepta')
    directory.mkdir(mode=0o700)
    started = time.monotonic_ns()
    row = {'name': name, 'source': pin(raw), 'function_count': raw.count(b'\nfn ')}
    try:
        image, receipt = compile_stage(directory, 'native-source', COMPILER, raw)
        assert receipt.get('source_unchanged') is True
        assert receipt.get('forbidden_compiler_modules_loaded') == []
        row.update(passed=True, image=pin(image.read_bytes()), native_elapsed_ns=receipt['native_elapsed_ns'],
                   limits=receipt['limits'], core_u32=receipt['core_u32'])
    except BaseException as error:
        row.update(passed=False, error=type(error).__name__ + ': ' + str(error))
    row['elapsed_ns'] = time.monotonic_ns() - started
    report['cases'].append(row)
    (OUT / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(row), flush=True)
assert {name: frozen('examples/hia_bootstrap/' + name) for name in names} == sources
assert COMPILER.read_bytes() == compiler_raw and frozen(RESOURCE) == recipe
assert {name: pin(frozen(name)) for name in dependencies} == dependencies
report.update(passed=all(row['passed'] for row in report['cases']),
    elapsed_ns=time.monotonic_ns()-began, terminal_sources_compiler_recipe_unchanged=True)
(OUT / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'complete_batch_passed':report['passed'], 'cases':len(report['cases']),
                  'elapsed_ns':report['elapsed_ns']}), flush=True)
raise SystemExit(0 if report['passed'] else 1)
