"""Bounded source/data observation only; no target or native consumers."""
from pathlib import Path
import hashlib, json, os, signal, stat, subprocess, sys, time, traceback

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'source'
OUTPUTS = set()
EVIDENCE_ROOT = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-build-001/attempt001')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def capture(path):
    a = path.lstat()
    if not stat.S_ISREG(a.st_mode) or a.st_nlink != 1 or a.st_size > (16 << 20):
        raise ValueError('nonregular or oversized input: ' + str(path))
    raw = path.read_bytes()
    fields = ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
    before = [getattr(a, k) for k in fields]
    if before != [getattr(path.lstat(), k) for k in fields] or len(raw) != a.st_size:
        raise ValueError('file changed during capture: ' + str(path))
    return {'pin': pin(raw), 'physical': dict(zip(fields, before))}

def snapshot():
    rows, errors = {}, {}
    for path in sorted(SOURCE.rglob('*')):
        if path.is_dir():
            continue
        key = path.relative_to(SOURCE).as_posix()
        try:
            rows[key] = capture(path)
        except BaseException:
            errors[key] = traceback.format_exc()
    return {'files': rows, 'errors': errors}

def snapshot_evidence():
    expected = json.loads((BASE / 'EVIDENCE_INPUTS.json').read_bytes())
    rows, errors = {}, {}
    for relative, declaration in expected.items():
        try:
            actual = capture(EVIDENCE_ROOT / relative)
            if (actual['pin'] != {key: declaration[key] for key in ('bytes','sha256','git_blob')}
                    or stat.S_IMODE(actual['physical']['st_mode']) != declaration['mode']):
                raise ValueError('complete fixed original differs: ' + relative)
            rows[relative] = actual
        except BaseException:
            errors[relative] = traceback.format_exc()
    return {'files': rows, 'errors': errors}


def save(path, value):
    with path.open('xb') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')

def alive(pid):
    try:
        os.killpg(pid, 0)
        return True
    except ProcessLookupError:
        return False

def main():
    mode, attempt = sys.argv[1:]
    if mode != 'controls' or not attempt.isdigit():
        raise ValueError('explicit source-data attempt required')
    out = BASE / (mode + '-attempt' + attempt)
    out.mkdir(mode=0o700)
    before = snapshot()
    save(out / 'SOURCE_BEFORE.json', before)
    evidence_before = snapshot_evidence()
    save(out / 'EVIDENCE_BEFORE.json', evidence_before)
    script = BASE / (mode + '_source.py')
    observed = (Path(__file__).resolve(), script, BASE / 'RETAINED_SOURCE.json',
                BASE / 'EVIDENCE_INPUTS.json', Path(sys.executable).resolve())
    frozen = {p.name: capture(p) for p in observed}
    save(out / 'FROZEN_BEFORE.json', frozen)
    result = {'mode': mode, 'attempt': attempt, 'cap_seconds': 180, 'term_seconds': 3,
              'kill_seconds': 3, 'native_components_run': 0, 'target_executed': False,
              'qualification_scope': 'source/data only; no inherited native qualification',
              'timeout': False, 'exception': None, 'returncode': None, 'success': False}
    process = None
    start = time.monotonic_ns()
    try:
        if before['errors'] or evidence_before['errors']:
            raise ValueError('source capture errors')
        if mode == 'author' and OUTPUTS.intersection(before['files']):
            raise ValueError('new author outputs already exist; preserve previous attempt')
        retained = json.loads((BASE / 'RETAINED_SOURCE.json').read_bytes())
        for row in retained['files']:
            actual = before['files'][row['path']]
            if (any(actual['pin'][k] != row[k] for k in ('bytes','sha256','git_blob'))
                    or stat.S_IMODE(actual['physical']['st_mode']) != row['mode']):
                raise ValueError('retained source changed: ' + row['path'])
        argv = [str(Path(sys.executable).resolve()), '-I', '-S', '-B', str(script), str(SOURCE), str(out)]
        result['argv'] = argv
        env = {'PATH': '/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1', 'LC_ALL': 'C.UTF-8'}
        with (out / 'stdout').open('xb') as stdout, (out / 'stderr').open('xb') as stderr:
            process = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, start_new_session=True)
            result['pid'] = process.pid
            try:
                process.wait(timeout=180)
            except subprocess.TimeoutExpired:
                result['timeout'] = True
            result['group_at_root_wait'] = alive(process.pid)
    except BaseException:
        result['exception'] = traceback.format_exc()
    finally:
        if process is not None:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                if alive(process.pid):
                    os.killpg(process.pid, sig)
                    deadline = time.monotonic() + 3
                    while alive(process.pid) and time.monotonic() < deadline:
                        process.poll()
                        time.sleep(0.01)
            result['returncode'] = process.poll()
            result['root_reaped'] = result['returncode'] is not None
            result['group_absent'] = not alive(process.pid)
            try:
                result['unexpected_wait'] = list(os.waitpid(process.pid, os.WNOHANG))
                result['echild'] = False
            except ChildProcessError:
                result['echild'] = True
        result['elapsed_ns'] = time.monotonic_ns() - start
        evidence_after = snapshot_evidence()
        save(out / 'EVIDENCE_AFTER.json', evidence_after)
        result['evidence_unchanged'] = (evidence_after == evidence_before and not evidence_after['errors'])
        after = snapshot()
        save(out / 'SOURCE_AFTER.json', after)
        after_frozen = {p.name: capture(p) for p in observed}
        save(out / 'FROZEN_AFTER.json', after_frozen)
        changes = sorted(k for k in before['files'].keys() | after['files'].keys()
                         if before['files'].get(k) != after['files'].get(k))
        result['changed_source_paths'] = changes
        result['source_errors'] = after['errors']
        result['frozen_unchanged'] = frozen == after_frozen
        result['source_changes_expected'] = (set(changes) == OUTPUTS if mode == 'author' else not changes)
        for name in ('stdout','stderr'):
            p = out / name
            if p.exists():
                result[name] = capture(p)
        result['success'] = (result['returncode'] == 0 and not result['timeout'] and not result['exception']
            and result.get('root_reaped') and result.get('echild') and result.get('group_absent')
            and not result.get('group_at_root_wait') and not after['errors']
            and result['frozen_unchanged'] and result['source_changes_expected'] and result['evidence_unchanged'])
        save(out / 'RESULT.json', result)
    print(json.dumps({k: result[k] for k in ('success','mode','attempt','returncode','timeout','exception','changed_source_paths')}))
    return 0 if result['success'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
