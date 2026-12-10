"""Qualify the native retirement stage catalog with retained and current inputs.

The observer compiles the actual current HIA planner through the native source
builder. It retains the original seven native test methods and their explicit
10-stage input take, then checks that the larger current catalog does not widen the original domain.
The current 36-stage release-owner consumer remains a separate pending gate.
No source contract, cold, installed or delivery qualification is conferred.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
os.umask(0o022)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--seed', type=Path, required=True)
    parser.add_argument('--seed-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    if root != ROOT:
        raise ValueError('observer must run from its exact physical source checkout')
    output = args.output.resolve()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    sys.path.insert(0, str(root))
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    if head != args.head:
        raise ValueError('source head differs')
    tracked = subprocess.check_output(['git', '-C', str(root), 'diff', '--name-only', 'HEAD'], text=True)
    if tracked:
        raise ValueError('tracked source changes are not a declared component input: ' + tracked)
    authority_path = root / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
    authority = authority_path.read_bytes()
    names = json.loads(authority)['paths']
    if len(names) != 1876 or names != sorted(set(names)):
        raise ValueError('this explicit retirement component expects its 1876-file source domain')
    def snapshot():
        rows = {}
        for name in names:
            p = root / name
            before = p.lstat()
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or p.is_symlink():
                raise ValueError('native source is redirected: ' + name)
            raw = p.read_bytes()
            after = p.lstat()
            identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
                                  s.st_mtime_ns, s.st_ctime_ns)
            if identity(before) != identity(after):
                raise ValueError('native source changed while reading: ' + name)
            rows[name] = {'pin': pin(raw), 'identity': identity(after)}
        return rows
    initial = snapshot()
    seed = args.seed.resolve(strict=True)
    seed_raw = seed.read_bytes()
    if pin(seed_raw)['sha256'] != args.seed_sha256 or not seed_raw.startswith(b'\x7fELF'):
        raise ValueError('actual native source builder identity differs')
    calls = []
    def native(label, program, operation, data, timeout=30, refused=False):
        directory = output / ('call-%03d-%s' % (len(calls) + 1, label))
        directory.mkdir()
        (directory / 'stdin.bin').write_bytes(data)
        started = time.monotonic()
        p = subprocess.run([str(program), operation], input=data, capture_output=True,
                           env={'PATH': ''}, timeout=timeout)
        elapsed = time.monotonic() - started
        (directory / 'stdout.bin').write_bytes(p.stdout)
        (directory / 'stderr.bin').write_bytes(p.stderr)
        row = {'label': label, 'program': str(program), 'operation': operation,
               'input': pin(data), 'stdout': pin(p.stdout), 'stderr': pin(p.stderr),
               'returncode': p.returncode, 'seconds': elapsed, 'refusal_expected': refused,
               'timeout_seconds': timeout}
        calls.append(row)
        (directory / 'observation.json').write_bytes(canonical(row))
        if p.stderr or (p.returncode == 0) == refused or (refused and p.stdout):
            raise ValueError('native observation differs: ' + label)
        return p.stdout

    from tools.build_hia_source_build import _named_source_request, _compiled_sources
    boot = root / 'examples/hia_bootstrap'
    sources = {
        'source_build_policy.hepta': (boot / 'source_release_stage_plan.hepta').read_bytes(),
        'source_build_packer.hepta': (boot / 'source_build_packer.hepta').read_bytes(),
        'selfhost.hepta': (boot / 'selfhost.hepta').read_bytes(),
    }
    compiled = native('planner-compile', seed, 'sources', _named_source_request(sources), 180)
    images = _compiled_sources(compiled, sources)
    if any(not image or len(image) > 1048576 for image in images.values()):
        raise ValueError('original one-MiB image bound differs')
    planner_raw = native('planner-pack', seed, 'pack', compiled, 180)
    if not planner_raw.startswith(b'\x7fELF'):
        raise ValueError('native planner did not produce an ELF')
    planner = output / 'hia-release-stage-plan'
    planner.write_bytes(planner_raw)
    planner.chmod(0o500)

    os.environ['HIA_TEST_RELEASE_STAGE_PLANNER'] = str(planner)
    os.environ['HIA_TEST_NATIVE_SOURCE_SEED'] = str(seed)
    from tests import test_hia_release_stage_plan as original
    from tools.hia_release_stage_source_history import original_stage_inputs, PRIOR_TAKE
    captured_log = io.StringIO()
    suite = unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(original.ReleaseStageNativeTests))
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(original.ReleaseStageConsumerTests))
    with original_stage_inputs(root, original, prior_take=PRIOR_TAKE) as old_record:
        result = unittest.TextTestRunner(stream=captured_log, verbosity=2).run(suite)
    (output / 'retained-seven-tests.txt').write_text(captured_log.getvalue())
    (output / 'retained-take.json').write_bytes(canonical(old_record))
    if result.testsRun != 7 or result.skipped or not result.wasSuccessful():
        raise ValueError('the seven unchanged native stage methods did not pass: ' +
                         captured_log.getvalue())

    table_path = boot / 'release_stage_sources.tsv'
    table = table_path.read_bytes()
    document = json.loads((root / 'docs/HIA_CORE_NATIVE_RETIREMENT.json').read_bytes())
    previous = document['original_source_table']['utf8'].encode()
    if pin(previous) != {k: document['original_source_table'][k] for k in ('bytes', 'sha256')}:
        raise ValueError('complete original 37-stage table differs')
    old_lines, lines = previous.splitlines(), table.splitlines()
    kept = [line for line in lines[1:] if int(line.split(b'\t')[1]) <= 26]
    if b'\n'.join([old_lines[0], *kept]) + b'\n' != previous:
        # The previous table also contains extensions; preserve its complete
        # original 1..26 rows without deleting its separately retained tail.
        old_kept = [line for line in old_lines[1:] if int(line.split(b'\t')[1]) <= 26]
        if kept != old_kept:
            raise ValueError('one of the complete old 1..26 groups changed')
    if lines[0] != b'stage\t36\t152':
        raise ValueError('physical current stage header differs')
    # The retained planner is explicitly bounded to 16 stages and 128
    # publications. The current release owner consumes its registered DAGs;
    # this historical planner must refuse the larger current catalog.
    native('retained-refuses-current-catalog', planner, 'build', table, refused=True)
    framed = b'HIASTG01' + table[len(b'stage'):]
    if framed[len(b'HIASTG01'):] != table[len(b'stage'):]:
        raise ValueError('fixed request framing changed a catalog record')
    native('retained-refuses-current-framed-catalog', planner, 'build', framed, refused=True)

    from tools.generate_hia_release_extension_catalog import generated_table
    from tools.hia_native_release_dependencies import release_dependencies
    generated, catalog = generated_table(root)
    closure = release_dependencies(root)
    if generated != table or catalog['stages'] != 36 or closure['publication_count'] != 152:
        raise ValueError('complete registered stage declaration differs')
    if not set(closure['required_sources']) <= set(names):
        raise ValueError('release captures a source outside the physical current native domain')
    retired = {row['path'] for row in document['deleted_native_sources']}
    if retired.intersection(closure['required_sources']) or any((root / name).exists() for name in retired):
        raise ValueError('retired source remains physical or in a release capture')
    if seed.read_bytes() != seed_raw or authority_path.read_bytes() != authority or snapshot() != initial:
        raise ValueError('native component input changed at terminal readback')
    report = {
        'schema': 'hepta.hia.native-retirement-stage-component.v1',
        'status': 'PASS_RETAINED_CONTROLS_CURRENT_CONSUMER_PENDING', 'source_head': head,
        'source_tree': subprocess.check_output(
            ['git', '-C', str(root), 'rev-parse', 'HEAD^{tree}'], text=True).strip(),
        'scope': 'seven unchanged native methods and original planner bounds; current 36-stage catalog authoring is separate from pending actual release-owner consumption',
        'observer': pin(Path(__file__).read_bytes()),
        'native_source_count': len(names),
        'complete_current_native_source_pins_sha256': pin(canonical(
            {name: row['pin'] for name, row in initial.items()}))['sha256'],
        'seed': {'path': str(seed), **pin(seed_raw)},
        'planner': {'path': str(planner), **pin(planner_raw)},
        'compiled_images': {name: pin(raw) for name, raw in images.items()},
        'retained_original_methods_run': result.testsRun,
        'retained_take': pin((output / 'retained-take.json').read_bytes()),
        'current_catalog': pin(table), 'current_framed_catalog': pin(framed),
        'retained_original_bounds': {'stages': 16, 'publications': 128, 'input_bytes': 262144},
        'current_catalog_refused_by_retained_planner': True,
        'actual_current_release_owner_consumption_qualified': False,
        'source_initial_terminal_identical': True,
        'catalog': catalog, 'release_required_source_count': len(closure['required_sources']),
        'calls': calls, 'successor_source_contract_generated': False,
        'whole_cold_qualified': False, 'installed_qualified': False,
    }
    (output / 'REPORT.json').write_bytes(canonical(report))
    print(json.dumps({'status': report['status'], 'report': str(output / 'REPORT.json'),
                      **pin((output / 'REPORT.json').read_bytes()),
                      'retained_native_methods': result.testsRun,
                      'current_native_calls': len(calls), 'stages': 36, 'publications': 152},
                     sort_keys=True))

if __name__ == '__main__':
    main()
