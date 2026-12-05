"""Exact source/data helpers for one original D32 cold; no product changes."""
from pathlib import Path
import hashlib,json,os,stat,subprocess
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d32-original-cold-a0c846c577cc-v1')
REFERENCE=Path('/home/alex/HeptaRuntimeTasks/hia-d31-cold-zero-sample-source-a0c846c577cc-v1/reference')
VENV=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/original393-venv-v1/venv/bin')
HEAD='495810ff84ad91b2dd5547251274af2658d09f05'
TREE='302b7f66a1740a73e1bac4835ad0c34850a94502'
REFERENCE_HEAD='2d0cf5335de666620396eb809aad4d53b8ec7c19'
REFERENCE_TREE='fbca5969443f4f604ac7cb530631b6aa5b6895a4'
STAMP_FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
GIT_ENV={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def object_id(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def write_new(path, raw):
    assert path.is_relative_to(BASE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert path.read_bytes() == raw


def save_new(path, value):
    write_new(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def physical(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(before.st_size + 1)
        after = os.fstat(fd)
        stamp = lambda st: tuple(getattr(st, key) for key in STAMP_FIELDS)
        assert len(raw) == before.st_size and stamp(before) == stamp(after) == stamp(path.lstat()), str(path)
        return raw, stamp(before)
    finally:
        os.close(fd)


def git(root, *args, data=None, timeout=60):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(root), *args],
                                   env=GIT_ENV, input=data, timeout=timeout)


def check_files(root, rows):
    stamps = []
    for row in rows:
        raw, stamp = physical(root / row['path'])
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}, row['path']
        assert stat.S_IMODE(stamp[2]) == {'100644': 0o644, '100755': 0o755}[row['mode']], row['path']
        stamps.append({'path': row['path'], 'stamp': stamp})
    return stamps


def clean(root, head, tree):
    assert git(root, 'rev-parse', 'HEAD').decode().strip() == head
    assert git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == tree
    assert git(root, 'status', '--porcelain', '--untracked-files=all').strip() == b''


def trees(rows):
    top = {}
    for row in rows:
        parts = row['path'].split('/')
        assert parts and all(part not in ('', '.', '..') for part in parts)
        assert row['mode'] in ('100644', '100755')
        node = top
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = row['mode'], row['git_blob']
    objects = {}
    def encode(node):
        entries = []
        for name, value in node.items():
            mode, oid = ('40000', encode(value)) if isinstance(value, dict) else value
            entries.append((name.encode() + (b'/' if mode == '40000' else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        raw = b''.join(value for _, value in sorted(entries))
        oid = object_id('tree', raw)
        assert oid not in objects or objects[oid] == raw
        objects[oid] = raw
        return oid
    return encode(top), objects


