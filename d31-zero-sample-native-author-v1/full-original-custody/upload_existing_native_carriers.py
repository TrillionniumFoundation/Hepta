"""Upload only exact already-created native evidence carriers; never execute an artifact or change a ref."""
import base64, hashlib, json, os, stat, subprocess, time, traceback
from pathlib import Path

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-d31-cold-zero-sample-source-a0c846c577cc-v1')
INPUT = BASE / 'source-authoring-export-v1'
OUT = BASE / 'native-carrier-git-v1'
REPO = 'TrillionniumFoundation/Hepta'
EXPECTED_REPORT = {'bytes': 83881, 'git_blob': '4143c955b3f98bb994ec958a173035d01c9243ee', 'sha256': '7c964b96ad628f67d92e35686b69e22a72d9b0ccd05f912839b3108b0a1ca9a8'}

def pin(data):
    return {'bytes': len(data), 'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(), 'sha256': hashlib.sha256(data).hexdigest()}

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def physical(path):
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        b = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read()
        c = os.fstat(fd)
    finally:
        os.close(fd)
    assert stamp(a) == stamp(b) == stamp(c) == stamp(path.lstat()) and len(raw) == a.st_size
    return raw

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def save(name, value):
    raw = value if isinstance(value, bytes) else wire(value)
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        assert f.write(raw) == len(raw)
    assert physical(path) == raw
    return {'path': name, **pin(raw)}

def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    started = time.monotonic_ns()
    deadline = time.monotonic() + 160
    result = {'schema': 'hepta.d31.zero-sample.native-carrier-git-upload.v1', 'passed': False, 'native_or_tests_executed': False, 'git_refs_changed': False, 'full_fresh_carrier_readback_pending': True, 'carriers': []}
    try:
        report_raw = physical(INPUT / 'report.json')
        assert pin(report_raw) == EXPECTED_REPORT
        report = json.loads(report_raw)
        assert report['passed'] and report['original_raw_members'] == 266 and report['original_raw_bytes'] == 53434891
        assert len(report['carriers']) == 18 and not report['native_executed']
        save('source-report.json', report_raw)
        save('uploader.py', Path(__file__).read_bytes())
        rows = []
        whole = hashlib.sha256()
        total = 0
        for number, row in enumerate(report['carriers']):
            assert row['number'] == number and row['offset'] == total
            path = Path(row['carrier']['path'])
            assert path == INPUT / ('carrier-%04d.b64' % number)
            raw = physical(path)
            assert pin(raw) == {k: row['carrier'][k] for k in ('bytes', 'git_blob', 'sha256')}
            assert raw.endswith(b'\n') and raw.count(b'\n') == 1
            decoded = base64.b64decode(raw[:-1], validate=True)
            assert pin(decoded) == row['decoded'] and len(decoded) <= 524288
            total += len(decoded)
            whole.update(decoded)
            rows.append((row, raw))
        assert total == report['archive']['bytes'] == 9046025
        assert whole.hexdigest() == report['archive']['sha256'] == '3a24b80464eafd439c2e70b0e410f17a208ce980161b91d4704923454ebd0c5d'
        for row, raw in rows:
            body = wire({'encoding': 'utf-8', 'content': raw.decode('ascii')})
            save('calls/%02d.request.json' % row['number'], body)
            argv = ['/usr/bin/gh', 'api', '--method', 'POST', 'repos/' + REPO + '/git/blobs', '--input', '-']
            remaining = deadline - time.monotonic()
            assert remaining > 1
            call_start = time.monotonic_ns()
            proc = subprocess.run(argv, input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(30, remaining), check=False)
            stdout = save('calls/%02d.stdout' % row['number'], proc.stdout)
            stderr = save('calls/%02d.stderr' % row['number'], proc.stderr)
            call = {'number': row['number'], 'argv': argv, 'request': pin(body), 'stdout': stdout, 'stderr': stderr, 'returncode': proc.returncode, 'elapsed_ns': time.monotonic_ns() - call_start}
            save('calls/%02d.result.json' % row['number'], call)
            result['carriers'].append({'original': row, 'call': call})
            assert proc.returncode == 0, ('normal-gh-create-blob', row['number'], proc.returncode)
            response = json.loads(proc.stdout)
            assert response['sha'] == row['carrier']['git_blob']
            assert physical(Path(row['carrier']['path'])) == raw
        assert physical(INPUT / 'report.json') == report_raw
        result.update(passed=True, archive=report['archive'], original_members=266, original_raw_bytes=53434891, source_report=EXPECTED_REPORT)
    except BaseException:
        result['error'] = traceback.format_exc()
        raise
    finally:
        result['elapsed_ns'] = time.monotonic_ns() - started
        record = save('report.json', result)
        print(json.dumps({'passed': result['passed'], 'created_carriers': len(result['carriers']), 'report': record, 'native_or_tests_executed': False, 'git_refs_changed': False}, sort_keys=True), flush=True)

if __name__ == '__main__':
    main()
