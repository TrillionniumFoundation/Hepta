"""Original-file paired authoring regression, without native execution."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time

ROOT = Path('/tmp/hia-main-native-composition-38b4')
OUT = ROOT / 'discovery-legacy-001'
OUT.mkdir(exist_ok=False)
SOURCES = {'original': ROOT / 'source-legacy-author',
           'candidate': ROOT / 'source-discovery'}
FIXTURE = ROOT / 'discovery-legacy-inputs/verified_build.json'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def snapshot(root):
    rows = {}
    for path in sorted(root.rglob('*')):
        if path.is_file():
            st = path.stat()
            rows[path.relative_to(root).as_posix()] = {
                **pin(path.read_bytes()), 'inode': str(st.st_ino),
                'mtime_ns': str(st.st_mtime_ns), 'ctime_ns': str(st.st_ctime_ns),
                'mode': st.st_mode}
    return rows

CHILD = r'''
from pathlib import Path
import json, sys
source, output, fixture = map(Path, sys.argv[1:])
sys.path.insert(0, str(source))
from tools import generate_hia_cli_discovery_json as author
assert Path(author.__file__).resolve() == source / 'tools/generate_hia_cli_discovery_json.py'
capabilities = json.loads(fixture.read_text())['legacy_capabilities']
for version in (8, 9):
    raw, report = author.generation(capabilities=capabilities, schema_version=version)
    (output / ('v' + str(version) + '.hepta')).write_bytes(raw)
    (output / ('v' + str(version) + '.json')).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'version':version, 'counts':report['counts'],
                      'sha256': report['source_sha256'], 'bytes':len(raw)}), flush=True)
'''

report = {'schema':'hia.discovery.original-file-paired-authoring.v1',
          'native_execution':False, 'product_qualification':False,
          'fixture':pin(FIXTURE.read_bytes()), 'lanes':{}, 'comparisons':[]}
begin = time.monotonic_ns()
for name, root in SOURCES.items():
    folder = OUT / name
    folder.mkdir()
    before = snapshot(root)
    started = time.monotonic_ns()
    row = {'before':before, 'timeout_seconds':60}
    report['lanes'][name] = row
    try:
        result = subprocess.run([sys.executable,'-I','-S','-B','-c',CHILD,
                                 str(root),str(folder),str(FIXTURE)],
                                cwd=root, env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},
                                capture_output=True, timeout=60)
        row['returncode'] = result.returncode
        (folder / 'stdout').write_bytes(result.stdout)
        (folder / 'stderr').write_bytes(result.stderr)
    except BaseException as error:
        row['exception'] = {'type':type(error).__name__, 'message':str(error)}
    finally:
        row['elapsed_ns'] = str(time.monotonic_ns() - started)
        row['after'] = snapshot(root)
        row['source_unchanged'] = row['after'] == before

if all(row.get('returncode') == 0 and row['source_unchanged']
       for row in report['lanes'].values()):
    for version in (8, 9):
        name = 'v' + str(version)
        old = (OUT / 'original' / (name + '.hepta')).read_bytes()
        new = (OUT / 'candidate' / (name + '.hepta')).read_bytes()
        a = json.loads((OUT / 'original' / (name + '.json')).read_text())
        b = json.loads((OUT / 'candidate' / (name + '.json')).read_text())
        a_sources = a.pop('sources'); b_sources = b.pop('sources')
        differences = [x['path'] for x, y in zip(a_sources,b_sources) if x != y]
        comparison = {'schema_version':version, 'original':pin(old), 'candidate':pin(new),
                      'complete_hia_bytes_equal':old == new,
                      'complete_report_except_declared_source_identities_equal':a == b,
                      'source_identity_differences':differences,
                      'both_source_domain_sizes':[len(a_sources),len(b_sources)],
                      'counts':a['counts']}
        comparison['passed'] = (old == new and a == b
            and len(a_sources) == len(b_sources) == 12
            and differences == ['tools/generate_hia_cli_discovery_json.py'])
        report['comparisons'].append(comparison)
report['passed'] = len(report['comparisons']) == 2 and all(x['passed'] for x in report['comparisons'])
report['elapsed_ns'] = str(time.monotonic_ns() - begin)
(OUT / 'RESULT.json').write_text(json.dumps(report,indent=2) + '\n')
print(json.dumps({key:report[key] for key in ('passed','elapsed_ns','comparisons')}))
raise SystemExit(0 if report['passed'] else 1)
