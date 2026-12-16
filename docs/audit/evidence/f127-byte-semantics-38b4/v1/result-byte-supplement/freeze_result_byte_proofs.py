"""Read-only verification and lossless custody of the completed Lean attempts.

No project import, Lean invocation, HIA invocation, or machine-code invocation.
The tar is deduplicated by exact Git blob identity; MANIFEST reconstructs every
original path. Physical observations are preserved as observations, not
restored/inherited inode identities.
"""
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
OUT = ROOT / 'result-byte-checkpoint-001'
TOOLS = Path('/tmp/hia-f127-lean419-002/lean-4.19.0-linux')
SELECTED = {
    'HiaF127Decoder': 'decoder002',
    'HiaF127Machine': 'machine002',
    'HiaF127Lookup': 'lookup001',
    'HiaF127Registers': 'registers001',
    'HiaF127CallBase': 'base002',
    'HiaF127BudgetStore': 'budgetstore001',
    'HiaF127Prefix': 'prefix007',
    'HiaF127Return': 'return002',
    'HiaF127Contract': 'contract002',
    'HiaF127Rejection': 'rejection001',
    'HiaF127Examples': 'examples002',
    'HiaF127LittleEndian': 'littleendian002',
    'HiaF127ByteTrace': 'bytetrace001',
    'HiaF127ByteEffect': 'byteeffect001',
    'HiaF127ByteLoads': 'byteloads002',
    'HiaF127ByteExamples': 'byteexamples002',
    'HiaF127ByteResult': 'byteresult001',
}
ALLOWED_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}


def physical(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def content_pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def read_pin(path):
    before = physical(path)
    data = path.read_bytes()
    after = physical(path)
    assert before == after, ('changed while reading', str(path))
    return data, {**content_pin(data), 'physical': after}


def content_only(pin):
    return {key: pin[key] for key in ('bytes', 'sha256', 'git_blob')}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def parse_axioms(text):
    items = []
    pattern = r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)"
    for name, axioms in re.findall(pattern, text, re.S):
        values = [x.strip() for x in axioms.split(',') if x.strip()]
        assert set(values) <= ALLOWED_AXIOMS, (name, values)
        items.append({'theorem': name, 'axioms': values})
    return items


def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    result = {'schema': 'hepta.audit.f127.result-byte-proof-readback.v1', 'started_ns': time.time_ns(),
              'pure_data_reader': True, 'new_lean_invocations': 0, 'new_native_invocations': 0,
              'passed': False}
    try:
        recovery = json.loads((ROOT / 'SOURCE_RECOVERY.json').read_bytes())
        for item in recovery['recovered']:
            raw, pin = read_pin(ROOT / 'pinned-source' / item['path'])
            assert pin['git_blob'] == item['git_blob'] and pin['sha256'] == item['sha256']
            assert len(raw) == item['size']
        source_pins = {}
        for path in sorted((ROOT / 'source/formal').glob('*.lean')):
            raw, source_pins[path.name] = read_pin(path)
            assert not re.search(rb'^\s*(?:axiom|unsafe)\b|\b(?:sorry|admit|native_decide)\b', raw, re.M)
        for name in ('HiaInitializationPrefix', 'HiaPrivateHeaderWord32'):
            assert (ROOT / 'source/formal' / (name + '.lean')).read_bytes() == \
                   (ROOT / 'pinned-source/formal' / (name + '.lean')).read_bytes()

        imports = {p.name: read_pin(p)[1] for p in sorted((ROOT / 'retained-checked-modules').glob('*.olean'))}
        module_results = {}
        for module, attempt in SELECTED.items():
            folder = ROOT / 'attempts' / attempt
            value = json.loads((folder / 'RESULT.json').read_bytes())
            owner = value['owner']
            assert value['passed'] and owner['returncode'] == 0 and not owner['timed_out']
            assert owner['qualification_seconds'] == 60 and owner['cleanup_seconds'] == 3
            assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
            assert value['hia_or_machine_code_target_executed'] is False
            assert value['source_unchanged'] and value['checked_imports_unchanged']
            name = module + '.lean'
            assert content_only(value['source_before'][name]) == content_only(source_pins[name])
            source, source_pin = read_pin(folder / 'work' / name)
            assert content_only(source_pin) == content_only(source_pins[name])
            output, output_pin = read_pin(folder / 'work' / (module + '.olean'))
            assert content_only(output_pin) == content_only(value['output_module'])
            assert content_only(output_pin) == content_only(imports[module + '.olean'])
            dependencies = re.findall(r'^import\s+(\w+)\s*$', source.decode(), re.M)
            for dependency in dependencies:
                dependency_name = dependency + '.olean'
                assert content_only(value['checked_imports_before'][dependency_name]) == \
                       content_only(imports[dependency_name]), (module, dependency)
            stdout = (folder / 'stdout.txt').read_text()
            stderr = (folder / 'stderr.txt').read_bytes()
            assert not stderr
            axioms = parse_axioms(stdout)
            expected = re.findall(r'^#print axioms\s+(\S+)\s*$', source.decode(), re.M)
            assert [x['theorem'] for x in axioms] == [module + '.' + n for n in expected]
            elapsed = owner['cleanup']['started_ns'] - next(
                e['monotonic_ns'] for e in owner['events'] if e['kind'] == 'qualification_started')
            module_results[module] = {'attempt': attempt, 'source': content_only(source_pin),
                'checked_module': content_only(output_pin), 'direct_imports': dependencies,
                'printed_axioms': axioms, 'qualification_to_cleanup_ns': elapsed,
                'result': content_only(read_pin(folder / 'RESULT.json')[1]),
                'stdout': content_only(read_pin(folder / 'stdout.txt')[1]),
                'owner': content_only(read_pin(folder / 'OWNER.json')[1])}

        source = (ROOT / 'source/formal/HiaF127Decoder.lean').read_text()
        body = re.search(r'def actualBytes : List Nat := \[(.*?)\]', source, re.S).group(1)
        assert re.fullmatch(r'[\s,0-9a-fx]+', body)
        decoded_bytes = bytes(int(x.strip(), 16) for x in body.split(',') if x.strip())
        assert content_pin(decoded_bytes) == {'bytes': 227,
            'git_blob': 'a1c23c521c0db4dfc2c2275d04a728d528c7c845',
            'sha256': '02bf0e8cd03618649a9a68678ba67c6da769401fd48cc54e563b098c732f93ab'}
        artifact_paths = {
            'object0': ('03-object0/output.bin', 'c03bf66abc81dbeaa45799dab67819be80570b82'),
            'object1': ('04-object1/output.bin', '610aeeba371780617eab00a1c581cdc9c4253071'),
            'linked': ('06-inspect/linked-image.elf', '1b3af582ff3ebbfb83db968aae596f0cf7d540e1')}
        artifact_base = Path('/tmp/hia-private-header-core128-001/native-audit-v1/attempt001')
        artifacts = {}
        for role, (path, git_blob) in artifact_paths.items():
            raw, pin = read_pin(artifact_base / path)
            assert pin['git_blob'] == git_blob
            artifacts[role] = {'path': str(artifact_base / path), **pin}
            if role == 'linked': assert raw[718856:719083] == decoded_bytes
            if role == 'object1': assert raw[261208:261435] == decoded_bytes

        checker_before = json.loads((ROOT / 'CHECKER_BYTEBRIDGE_BEFORE.json').read_bytes())
        previous = json.loads((ROOT / 'bytebridge-checkpoint-001/READBACK.json').read_bytes())
        assert previous['passed']
        for name, old in previous['source_before_after'].items():
            assert content_only(source_pins[name]) == content_only(old), name
        assert checker_before == json.loads((ROOT / 'bytebridge-checkpoint-001/CHECKER_AFTER.json').read_bytes())
        checker_after = {name: read_pin(TOOLS / name)[1] for name in sorted(checker_before)}
        save(OUT / 'CHECKER_AFTER.json', checker_after)
        assert checker_before == checker_after
        assert len(checker_after) == 809

        all_attempts = []
        for path in sorted((ROOT / 'attempts').glob('*/RESULT.json')):
            value = json.loads(path.read_bytes())
            all_attempts.append({'attempt': path.parent.name, 'module': value['module'],
                'passed': value['passed'], 'returncode': value.get('owner', {}).get('returncode'),
                'timed_out': value.get('owner', {}).get('timed_out'),
                'result': content_only(read_pin(path)[1])})
        assert all(source_pins[p.name] == read_pin(p)[1] for p in (ROOT / 'source/formal').glob('*.lean'))
        assert all(imports[p.name] == read_pin(p)[1] for p in (ROOT / 'retained-checked-modules').glob('*.olean'))

        result.update({'passed': True, 'selected_modules': module_results,
            'new_module_count': len(module_results),
            'printed_new_theorem_count': sum(len(x['printed_axioms']) for x in module_results.values()),
            'source_before_after': source_pins, 'checked_imports_before_after': imports,
            'actual_byte_pin': content_pin(decoded_bytes), 'native_artifacts_read_only': artifacts,
            'checker_files': len(checker_after), 'checker_bytes': sum(x['bytes'] for x in checker_after.values()),
            'checker_content_and_physical_unchanged': True, 'all_attempts': all_attempts,
            'retained_failure_count': sum(not x['passed'] for x in all_attempts),
            'old_model_sources_unchanged': True,
            'previous_execution_sources_unchanged': True,
            'prior_execution_commit': 'a77ff77718c61baf62ff13882b47b4f24a0c2f8b',
            'new_byte_modules': {k: v for k, v in module_results.items() if k in {
                'HiaF127ByteResult'}},
            'scope': {
                'decoder': 'closed 227-byte/44-instruction subset, six kernel properties',
                'execution': 'explicit integer/eight-byte-window semantics, 41-step success, four UD2 conditions',
                'success_premises': 'EntryReady, nonwrapping separated ranges, eight readable source bytes, argument/probe/return values',
                'memory': 'ten separated stack-word writes and one first-result-word write; second result word preserved',
                'source_bridge': 'actual workspace word view equals existing partial-byte read64; initialization gives masked read32 equality',
                'byte_trace': 'actual little-endian eight-byte stores refine word stores at equal or separated windows; all eleven actual stores and every prefix are covered',
                'actual_loads': 'each memory read at every one of the forty-one successful decoded steps equals read64 of the byte-array prefix replay',
                'byte_preservation': 'all argument bytes, all workspace bytes, and result bytes eight through fifteen are unchanged',
                'concrete_instance': 'byte-initialized nonzero 64-bit input gives low32 result, four zero result bytes, and eight retained A5 bytes',
                'general_zero_extension': 'for every call satisfying the existing successful execution premises, result bytes four through seven are zero and bytes eight through fifteen retain their initial values',
                'overlap_control': 'a mathematical partial-overlap counterexample rejects general overlapping-window equivalence',
                'abi': 'saved RDX debit; final RDX is length-index; final RSP/RBP/return target are exact',
                'not_proved': ['general x86 decoder', 'equivalence at arbitrary partially overlapping observation windows',
                    'hardware page permissions/physical aliasing', 'OS exception delivery',
                    'all compiler/emitter/loader correctness', 'cold/installed/full-language qualification']}})
    except BaseException:
        import traceback
        result['error'] = traceback.format_exc()
    finally:
        result['finished_ns'] = time.time_ns()
        save(OUT / 'READBACK.json', result)
    if not result['passed']:
        print(json.dumps({'passed': False, 'error': result.get('error')}))
        return 1

    # Retain every attempt's complete input files and raw outputs, including FAILs.
    paths = []
    for directory in ('attempts', 'source/formal', 'retained-checked-modules', 'drafts', 'pinned-source', 'inline8724-byte-binding-001'):
        paths += [p for p in (ROOT / directory).rglob('*') if p.is_file()]
    paths += [p for p in ROOT.iterdir() if p.is_file() and
              (p.suffix in ('.py', '.diff') or p.name in ('CHECKER_RECOVERED_BEFORE.json', 'SOURCE_RECOVERY.json',
                'CHECKED_IMPORTS_RECOVERY.json', 'CHECKER_BYTEBRIDGE_BEFORE.json', 'BYTEBRIDGE_SCOPE.md', 'RESULT_BYTE_SCOPE.md'))]
    paths += [OUT / 'READBACK.json', OUT / 'CHECKER_AFTER.json']
    paths = sorted(set(paths))
    manifest = {'schema': 'hepta.audit.content-addressed-originals.v1', 'files': []}
    unique = {}
    for path in paths:
        raw, pin = read_pin(path)
        name = path.relative_to(ROOT).as_posix()
        manifest['files'].append({'path': name, **pin})
        old = unique.setdefault(pin['git_blob'], path)
        if old != path: assert old.read_bytes() == raw
    manifest['paths'] = len(paths)
    manifest['expanded_bytes'] = sum(x['bytes'] for x in manifest['files'])
    manifest['unique_contents'] = len(unique)
    manifest['unique_bytes'] = sum(p.stat().st_size for p in unique.values())
    manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'MANIFEST.json').write_bytes(manifest_raw)
    archive = OUT / 'ORIGINALS.tar.gz'
    with archive.open('xb') as sink, gzip.GzipFile(fileobj=sink, mode='wb', mtime=0, filename='') as zipped:
        with tarfile.open(fileobj=zipped, mode='w|') as tar:
            info = tarfile.TarInfo('MANIFEST.json'); info.size = len(manifest_raw); info.mode = 0o444
            tar.addfile(info, io.BytesIO(manifest_raw))
            for git_blob, path in sorted(unique.items()):
                raw = path.read_bytes(); assert content_pin(raw)['git_blob'] == git_blob
                info = tarfile.TarInfo('objects/' + git_blob); info.size = len(raw); info.mode = 0o444
                tar.addfile(info, io.BytesIO(raw))
    # Full re-read of all archived objects, not only gzip or tar metadata.
    with tarfile.open(archive, 'r:gz') as tar:
        members = tar.getmembers()
        assert len(members) == len(unique) + 1
        assert tar.extractfile('MANIFEST.json').read() == manifest_raw
        for git_blob, path in unique.items():
            raw = tar.extractfile('objects/' + git_blob).read()
            assert content_pin(raw)['git_blob'] == git_blob and raw == path.read_bytes()
    original = archive.read_bytes()
    parts = []
    for i, offset in enumerate(range(0, len(original), 2 * 1024 * 1024)):
        raw = original[offset:offset + 2 * 1024 * 1024]
        ascii_raw = base64.b64encode(raw)
        part = OUT / f'ORIGINALS.part{i:02d}.b64'
        part.write_bytes(ascii_raw)
        parts.append({'path': part.name, 'offset': offset, 'data': content_pin(raw), 'transport': content_pin(ascii_raw)})
    assert b''.join(base64.b64decode((OUT / x['path']).read_bytes(), validate=True) for x in parts) == original
    save(OUT / 'PARTS.json', {'archive': content_pin(original), 'manifest': content_pin(manifest_raw), 'parts': parts,
        'full_archive_reconstruction_verified': True})
    publication = []
    publish_paths = [OUT / 'READBACK.json', OUT / 'CHECKER_AFTER.json', OUT / 'MANIFEST.json', OUT / 'PARTS.json',
                     Path(__file__), ROOT / 'check_module.py', ROOT / 'BYTEBRIDGE_SCOPE.md',
                     ROOT / 'CHECKER_BYTEBRIDGE_BEFORE.json', ROOT / 'BYTELOADS_V2_SOURCE.diff',
                     ROOT / 'BYTEEXAMPLES_V2_SOURCE.diff', ROOT / 'RESULT_BYTE_SCOPE.md',
                     ROOT / 'bind_inline227.py', ROOT / 'RESULT_BYTE_FREEZER.diff']
    publish_paths += sorted((ROOT / 'inline8724-byte-binding-001').glob('*'))
    publish_paths += sorted((ROOT / 'source/formal').glob('*.lean'))
    publish_paths += sorted(OUT.glob('ORIGINALS.part*.b64'))
    for attempt in SELECTED.values():
        publish_paths += [ROOT / 'attempts' / attempt / name for name in ('RESULT.json', 'OWNER.json', 'stdout.txt', 'stderr.txt')]
    for path in sorted(set(publish_paths)):
        raw, pin = read_pin(path)
        raw.decode('utf-8', errors='strict')
        publication.append({'local_path': str(path), 'path': path.relative_to(ROOT).as_posix(), **content_only(pin)})
    save(OUT / 'PUBLICATION.json', {'files': publication, 'complete': True})
    print(json.dumps({'passed': True, 'modules': result['new_module_count'],
        'printed_theorems': result['printed_new_theorem_count'], 'archive': content_pin(original),
        'paths': manifest['paths'], 'unique_contents': len(unique), 'parts': len(parts),
        'publication_files': len(publication), 'retained_failures': result['retained_failure_count']}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
