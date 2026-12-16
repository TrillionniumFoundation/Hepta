"""Exercise only the new audit data reader against retained original bytes."""
from pathlib import Path
import ast
import copy
import gzip
import hashlib
import json
import stat
import time
import zipfile

ROOT = Path(__file__).resolve().parent
OLD = Path('/tmp/runtime-private-header-normal1919-result-49834292719')
ARCHIVE = OLD / 'original.zip'
RESULT = ROOT / 'construct-unbound/PHYSICAL_READER_CONTROLS.json'
assert not RESULT.exists()

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def physical(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_mode, s.st_nlink]

start = time.monotonic_ns()
before_stat = physical(ARCHIVE)
raw = ARCHIVE.read_bytes()
assert pin(raw) == {'bytes': 30009026, 'sha256': '06226bc127ec96b5a2a64c0e74b4e58bc4a730dd7b7a566bdcd5c939a5423b72'}
names = ['RESULT.json', 'SOURCE_BEFORE.json.gz', 'SOURCE_AFTER.json.gz',
         'SOURCE_BEFORE_PHYSICAL.json.gz', 'SOURCE_AFTER_PHYSICAL.json.gz']
with zipfile.ZipFile(ARCHIVE) as z:
    members = {name: z.read(name) for name in names}
original = json.loads(members['RESULT.json'])
first_rows = json.loads(gzip.decompress(members['SOURCE_BEFORE.json.gz']))
last_rows = json.loads(gzip.decompress(members['SOURCE_AFTER.json.gz']))
authority_raw = (OLD / 'AUTHORITY.json').read_bytes()
assert pin(authority_raw) == {'bytes': 115403, 'sha256': '8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35'}
authority = json.loads(authority_raw)
helper = (ROOT / 'check_recorded_physical.py').read_bytes()
assert pin(helper) == {'bytes': 4663, 'sha256': '4facdfa3c539aabe6adbe237f70d7752d2ef6aa8846e222abd5a0a954f7d5df6'}
module = ast.parse(helper)
assert len(module.body) == 1 and isinstance(module.body[0], ast.FunctionDef)
assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(module))
namespace = dict(json=json, gzip=gzip, stat=stat, pin=pin, encoded=encoded, COUNT=11463)
exec(compile(module, '<fixed audit data function>', 'exec'), namespace)
check = namespace['check_original_normal_physical']
positive = check(members, original, first_rows, last_rows, authority)
assert positive['changes'] == 84 and positive['files'] == 11463
controls = [dict(name='actual_retained_complete_physical_maps', outcome='accepted', result=positive)]

def updated_map(copied_members, copied_report, label, value):
    data = encoded(value)
    packed = gzip.compress(data, mtime=0)
    declaration = copied_report['source_' + label]['physical_source']
    copied_members[declaration['path']] = packed
    declaration.update(pin(data))
    declaration['compressed'] = pin(packed)
    declaration['files'] = len(value)

for name in ['missing_complete_map_key', 'outside_output_mtime_change',
             'same_bytes_writer_inode_change', 'writer_captured_identity_change',
             'physical_field_order_change']:
    copied_members, copied_report = dict(members), copy.deepcopy(original)
    first = json.loads(gzip.decompress(members['SOURCE_BEFORE_PHYSICAL.json.gz']))
    last = json.loads(gzip.decompress(members['SOURCE_AFTER_PHYSICAL.json.gz']))
    if name == 'missing_complete_map_key':
        last.pop('.gitattributes')
        updated_map(copied_members, copied_report, 'after', last)
    elif name == 'outside_output_mtime_change':
        path = '.gitattributes'
        assert first[path] == last[path]
        last[path][3] += 1
        updated_map(copied_members, copied_report, 'after', last)
        changes = copied_report['source_after']['physical_source']['changes']
        changes.append(dict(path=path, before=first[path], after=last[path],
                            declared_output_domain=False, declared_same_bytes_write_domain=False,
                            same_bytes_metadata_change_admitted=False))
        changes.sort(key=lambda item: item['path'])
    elif name == 'same_bytes_writer_inode_change':
        path = 'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json'
        last[path][1] += 1
        updated_map(copied_members, copied_report, 'after', last)
        for row in copied_report['source_after']['physical_source']['changes']:
            if row['path'] == path:
                row['after'] = last[path]
                row['same_bytes_metadata_change_admitted'] = False
    elif name == 'writer_captured_identity_change':
        path = original['source'] + '/tools/generate_hia_artifact_page_manifest.py'
        copied_report['captured_inputs_after'][path]['pin']['sha256'] = '0' * 64
    else:
        copied_report['source_after']['physical_source']['fields'][3:5] = ['ctime_ns', 'mtime_ns']
    try:
        check(copied_members, copied_report, first_rows, last_rows, authority)
    except AssertionError:
        controls.append(dict(name=name, outcome='rejected', exception='AssertionError'))
    else:
        raise AssertionError('negative control accepted: ' + name)

assert ARCHIVE.read_bytes() == raw and physical(ARCHIVE) == before_stat
report = dict(schema='hepta.construct-recorded-physical-reader-controls.v1', status='PASS',
              controls=controls, tests=6, skipped=0, elapsed_ns=time.monotonic_ns() - start,
              source_reader=pin(helper), original_archive=pin(raw), original_members={n: pin(v) for n, v in members.items()},
              original_archive_stat_before=before_stat, original_archive_stat_after=physical(ARCHIVE),
              project_imported=False, subprocess_created=False, native_executed=False,
              previous_normal_observation_reclassified=False, fresh_same_head_qualification=False,
              scope='Only the audit reader is exercised; original generation is neither replayed nor transferred.')
RESULT.write_bytes(encoded(report))
print(json.dumps(dict(status=report['status'], tests=6, skipped=0, elapsed_ns=report['elapsed_ns'], path=str(RESULT))))
