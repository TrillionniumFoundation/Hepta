"""Freeze every new proof attempt and copied input as complete inert bytes."""
from pathlib import Path
import base64
import gzip
import hashlib
import io
import json
import re
import tarfile
import time

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'platform-f127-formal-001'
PRIOR = ROOT.parent / 'platform-emitter-semantics-001'
OUT = ROOT / 'checkpoint001'
SELECTED = {'HiaEmitterWordStoreSource': 'source001', 'HiaEmitterWordStore': 'wordstore002',
            'HiaEmitterWordStorePrefix': 'prefix001'}
KEYS = ('bytes', 'sha256', 'git_blob')


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def physical(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def check_pin(body, row):
    assert pin(body) == {key: row[key] for key in KEYS}


def dependencies(stdout):
    pattern = re.compile(r"'([^']+)' (?:depends on axioms: \[([^]]*)\]|does not depend on any axioms)\n?")
    cursor, rows = 0, []
    for match in pattern.finditer(stdout):
        assert not stdout[cursor:match.start()].strip()
        axioms = [name.strip() for name in (match[2] or '').split(',') if name.strip()]
        assert set(axioms) <= {'propext', 'Classical.choice', 'Quot.sound'}
        rows.append({'theorem': match[1], 'axioms': axioms})
        cursor = match.end()
    assert not stdout[cursor:].strip()
    return rows


def main():
    started = time.monotonic_ns()
    OUT.mkdir(mode=0o700, exist_ok=False)
    baseline = json.loads((PRIOR / 'CHECKER_AFTER.json').read_bytes())
    assert len(baseline) == 809 and sum(row['bytes'] for row in baseline.values()) == 1112172193
    mapped = {}
    attempts, printed = [], []
    for folder in sorted((ROOT / 'attempts').iterdir()):
        result = json.loads((folder / 'RESULT.json').read_bytes())
        raw_owner = (folder / 'OWNER.json').read_bytes()
        owner = json.loads(raw_owner)
        decorated = result['owner']
        assert set(decorated) == set(owner) | {'receipt_sha256', 'supervisor_returncode'}
        assert {key: decorated[key] for key in owner} == owner
        assert decorated['receipt_sha256'] == hashlib.sha256(raw_owner).hexdigest()
        assert decorated['supervisor_returncode'] == owner['returncode']
        assert result['budget_seconds'] == owner['qualification_seconds'] == 60
        assert result['cleanup_seconds'] == owner['cleanup_seconds'] == 3
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
        assert owner['cleanup']['leader_reaped'] and not owner['timed_out']
        assert result['actual_working_inputs_observed_before'] and not result['hia_or_native_target_executed']
        for key in ('source', 'checked_imports', 'owner_source', 'runner'):
            assert result[key + '_before'] == result[key + '_after']
        for key in ('checker_before_after_equal', 'working_inputs_before_after_equal', 'source_unchanged',
                    'checked_imports_unchanged', 'owner_source_unchanged', 'runner_unchanged'):
            assert result[key]
        for moment in ('BEFORE', 'AFTER'):
            assert json.loads((folder / ('CHECKER_' + moment + '.json')).read_bytes()) == baseline
        copied = json.loads((folder / 'WORK_INPUTS_BEFORE.json').read_bytes())
        assert copied == json.loads((folder / 'WORK_INPUTS_AFTER.json').read_bytes())
        work = Path(result['work_directory'])
        expected = set(result['source_before']) | set(result['checked_imports_before'])
        assert set(copied) == expected
        for name, row in {**result['source_before'], **result['checked_imports_before']}.items():
            f = work / name
            check_pin(f.read_bytes(), row)
            check_pin(f.read_bytes(), copied[name])
            assert physical(f) == copied[name]['physical']
        if 'output_module' in result:
            name = result['module'] + '.olean'
            check_pin((work / name).read_bytes(), result['output_module'])
            assert physical(work / name) == result['output_module']['physical']
            expected.add(name)
        assert {f.name for f in work.iterdir()} == expected
        for f in sorted(work.iterdir()):
            mapped['attempts/' + folder.name + '/work/' + f.name] = f
        selected = SELECTED.get(result['module']) == folder.name
        records = []
        if selected:
            assert result['passed'] and owner['returncode'] == 0 and not result['excluded_axioms_present']
            assert not (folder / 'stderr.txt').read_bytes()
            actual_source = (work / (result['module'] + '.lean')).read_bytes()
            assert actual_source == (ROOT / 'source/formal' / (result['module'] + '.lean')).read_bytes()
            assert not re.search(r'^\s*(?:axiom\s|unsafe\s|sorry\b|admit\b)', actual_source.decode(), re.M)
            records = dependencies((folder / 'stdout.txt').read_text())
            expected_names = ['HiaEmitterPrimitives.' + name for name in
                              re.findall(r'^#print axioms (\w+)$', actual_source.decode(), re.M)]
            assert [row['theorem'] for row in records] == expected_names
            for row in records:
                printed.append({'module': result['module'], **row})
            assert (ROOT / 'retained-checked-modules' / (result['module'] + '.olean')).read_bytes() == (
                work / (result['module'] + '.olean')).read_bytes()
        else:
            assert not result['passed'] and owner['returncode'] != 0
        events = {event['kind']: event for event in owner['events']}
        attempts.append({'attempt': folder.name, 'module': result['module'], 'selected': selected,
                         'passed': result['passed'], 'returncode': owner['returncode'],
                         'actual_working_inputs_observed_before_and_after': True,
                         'qualified_elapsed_ns': events['qualification_exit_observed']['monotonic_ns'] -
                                                 events['qualification_started']['monotonic_ns'],
                         'cleanup_elapsed_ns': owner['cleanup']['elapsed_ns'],
                         'source': pin((work / (result['module'] + '.lean')).read_bytes()),
                         'printed_dependencies': records})
        checked_source = folder / 'checked-source' / (result['module'] + '.lean')
        checked_source.parent.mkdir(exist_ok=True)
        assert not checked_source.exists()
        checked_source.write_bytes((work / (result['module'] + '.lean')).read_bytes())
    assert len(attempts) == 4 and sum(row['selected'] for row in attempts) == 3
    assert sum(not row['passed'] for row in attempts) == 1 and len(printed) == 18
    binding = json.loads((ROOT / 'SOURCE_BINDING.json').read_bytes())
    assert binding['passed'] and binding['before'] == binding['after']
    assert binding['parent_commit'] == '352d4edc034859c31fc18eb33c47b36e7d79ee65'
    assert binding['candidate_commit'] == '24fecafeee44f6ab6af1826b016d9765e94792fc'
    check_pin((ROOT / 'source/formal/HiaEmitterWordStoreSource.lean').read_bytes(), binding['generated_lean'])
    for row in binding['source_files']:
        check_pin((ROOT / 'inputs' / row['revision'] / row['path']).read_bytes(), row)
    old_manifest_path = PRIOR / 'checkpoint002/MANIFEST.json'
    old_manifest = json.loads(old_manifest_path.read_bytes())
    old_rows = {row['path']: row for row in old_manifest['files']}
    for label, directory, prefix in (('base', BASE, 'prior/'), ('emitter38', PRIOR, '')):
        for subdirectory in ('source/formal', 'retained-checked-modules'):
            for f in sorted((directory / subdirectory).glob('*')):
                if f.is_file():
                    relative = f.relative_to(directory).as_posix()
                    check_pin(f.read_bytes(), old_rows[prefix + relative])
                    mapped['dependencies/' + label + '/' + relative] = f
    for f in sorted((BASE / 'pinned-source').rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts:
            relative = f.relative_to(BASE).as_posix()
            check_pin(f.read_bytes(), old_rows['prior/' + relative])
            mapped['dependencies/base/' + relative] = f
    for name in ('extract_byte_primitives.py', 'PUBLIC_RECEIPT.json', 'verify_public_emitter.py'):
        mapped['dependencies/emitter38/' + name] = PRIOR / name
    mapped['dependencies/emitter38/checkpoint002/MANIFEST.json'] = old_manifest_path
    for f in sorted(ROOT.rglob('*')):
        if f.is_file() and OUT not in f.parents and '__pycache__' not in f.parts:
            mapped[f.relative_to(ROOT).as_posix()] = f
    physical_before = {name: physical(f) for name, f in mapped.items()}
    rows, objects = [], {}
    for name, f in mapped.items():
        body = f.read_bytes()
        identity = pin(body)
        if identity['git_blob'] in objects:
            assert objects[identity['git_blob']] == body
        objects[identity['git_blob']] = body
        rows.append({'path': name, 'original_local_path': str(f), **identity,
                     'mode': physical(f)[2] & 0o777, 'physical': physical(f)})
    manifest = {'schema': 'hepta.emit-word-store.complete-originals.v1',
                'files': sorted(rows, key=lambda row: row['path']), 'paths': len(rows),
                'expanded_bytes': sum(row['bytes'] for row in rows), 'unique_contents': len(objects),
                'unique_bytes': sum(map(len, objects.values())),
                'physical_stamps_are_current_observations': True,
                'historical_working_copy_stamps_preserved_in_original_records': True}
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'MANIFEST.json').write_bytes(manifest_bytes)
    archive_path = OUT / 'ORIGINALS.tar.gz'
    with archive_path.open('xb') as stream, gzip.GzipFile(filename='', mode='wb', fileobj=stream,
                                                       mtime=0, compresslevel=6) as gz:
        with tarfile.open(fileobj=gz, mode='w') as tar:
            for name, body in [('MANIFEST.json', manifest_bytes)] + [('objects/' + sha, objects[sha]) for sha in sorted(objects)]:
                entry = tarfile.TarInfo(name)
                entry.size, entry.mode, entry.mtime = len(body), 0o600, 0
                tar.addfile(entry, io.BytesIO(body))
    archive = archive_path.read_bytes()
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        expected_names = {'MANIFEST.json'} | {'objects/' + sha for sha in objects}
        assert len(tar.getmembers()) == len(expected_names)
        assert {entry.name for entry in tar.getmembers()} == expected_names
        assert tar.extractfile('MANIFEST.json').read() == manifest_bytes
        for sha, body in objects.items():
            entry = tar.getmember('objects/' + sha)
            assert entry.isfile() and entry.mode == 0o600 and entry.mtime == 0
            assert tar.extractfile(entry).read() == body
    parts = []
    for number, offset in enumerate(range(0, len(archive), 524288)):
        data = base64.b64encode(archive[offset:offset + 524288])
        name = 'ORIGINALS.part%02d.b64' % number
        (OUT / name).write_bytes(data)
        parts.append({'path': name, **pin(data)})
    assert b''.join(base64.b64decode((OUT / row['path']).read_bytes(), validate=True) for row in parts) == archive
    physical_after = {name: physical(f) for name, f in mapped.items()}
    assert physical_before == physical_after
    part_record = {'schema': 'hepta.emit-word-store.original-parts.v1', 'archive': pin(archive),
                   'manifest': pin(manifest_bytes), 'parts': parts}
    (OUT / 'PARTS.json').write_text(json.dumps(part_record, indent=2, sort_keys=True) + '\n')
    result = {'schema': 'hepta.emit-word-store.original-custody.v1', 'passed': True,
              'source_parent': binding['parent_commit'], 'source_candidate': binding['candidate_commit'],
              'attempts': attempts, 'new_lean_calls': 4, 'selected_modules': 3, 'retained_failures': 1,
              'printed_theorems': 18, 'dependencies': printed,
              'all_actual_copied_inputs_observed_before_and_after': True,
              'historical_38_copied_input_boundary_reclassified': False,
              'checker_files_per_call': 809, 'checker_bytes_per_call': 1112172193,
              'paths': manifest['paths'], 'expanded_bytes': manifest['expanded_bytes'],
              'unique_contents': manifest['unique_contents'], 'unique_bytes': manifest['unique_bytes'],
              'archive': pin(archive), 'archive_members': len(objects) + 1,
              'physical_before': physical_before, 'physical_after': physical_after,
              'root38_full_physical_graph_duplicated': False,
              'old_math_calls_repeated': False, 'new_hia_or_native_calls': 0,
              'final_memory_equivalence_under_stated_source_model': True,
              'concurrent_atomicity_or_intermediate_visibility_proved': False,
              'full_compiler_refinement_proved': False, 'cold_or_installed_qualification_granted': False,
              'elapsed_ns': time.monotonic_ns() - started}
    (OUT / 'READBACK.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: value for key, value in result.items()
                     if key not in {'attempts', 'dependencies', 'physical_before', 'physical_after'}}, indent=2))


if __name__ == '__main__':
    main()
