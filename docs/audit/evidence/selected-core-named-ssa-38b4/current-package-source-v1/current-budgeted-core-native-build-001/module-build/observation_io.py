"""Pure data custody helpers for one explicit compiler-component observation."""
from pathlib import Path
import hashlib
import json
import os
import stat

MAX_FILE = 64 << 20


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns]


def error_record(error):
    return {"type": type(error).__name__, "message": str(error)}


def parent_identity(path):
    rows = {}
    for parent in path.parents:
        value = parent.lstat()
        if not stat.S_ISDIR(value.st_mode):
            raise ValueError("input parent is not a real directory")
        rows[str(parent)] = [value.st_dev, value.st_ino, value.st_mode,
                            value.st_uid, value.st_gid]
    return rows


def capture(path, maximum=MAX_FILE):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("custody requires an absolute path")
    parents = parent_identity(path)
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_uid not in (0, os.getuid())
            or before.st_mode & 0o022 or not 0 <= before.st_size <= maximum):
        raise ValueError("not an owned bounded single-link ordinary file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        if stamp(os.fstat(fd)) != stamp(before):
            raise ValueError("file changed before open")
        parts, size = [], 0
        while size <= maximum:
            chunk = os.read(fd, min(1 << 16, maximum + 1 - size))
            if not chunk:
                break
            parts.append(chunk)
            size += len(chunk)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    raw = b"".join(parts)
    if (len(raw) != before.st_size or len(raw) > maximum
            or stamp(before) != stamp(after) or stamp(after) != stamp(path.lstat())
            or parents != parent_identity(path)):
        raise ValueError("complete file or parent identity changed during read")
    return raw, {**pin(raw), "mode": stat.S_IMODE(after.st_mode),
                 "physical": stamp(after), "parents": parents}


def require_pin(raw, expected):
    if pin(raw) != {key: expected[key] for key in ("bytes", "sha256", "git_blob")}:
        raise ValueError("complete bytes differ from the fixed input pin")


def save_raw(path, raw):
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)
    reread, observed = capture(path)
    if reread != raw:
        raise ValueError("written evidence failed complete readback")
    return observed


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save_json(path, value):
    return save_raw(path, json_bytes(value))


def parse_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON field")
            result[key] = value
        return result
    def constant(value):
        raise ValueError("non-finite JSON value")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def snapshot_tree(root):
    root = Path(root)
    files, directories, errors = {}, {}, {}
    def walk_error(error):
        errors[str(error.filename)] = error_record(error)
    try:
        first = root.lstat()
        if not stat.S_ISDIR(first.st_mode):
            raise ValueError("source root is not a real directory")
        directories["."] = stamp(first)
    except BaseException as error:
        errors["."] = error_record(error)
        return {"files": files, "directories": directories, "errors": errors}
    for directory, dirs, names in os.walk(root, topdown=True, onerror=walk_error, followlinks=False):
        dirs.sort()
        for name in list(dirs):
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            try:
                value = path.lstat()
                if not stat.S_ISDIR(value.st_mode):
                    raise ValueError("directory entry is not a real directory")
                directories[relative] = stamp(value)
            except BaseException as error:
                errors[relative] = error_record(error)
                dirs.remove(name)
        for name in sorted(names):
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            try:
                _, files[relative] = capture(path)
            except BaseException as error:
                errors[relative] = error_record(error)
    return {"files": dict(sorted(files.items())),
            "directories": dict(sorted(directories.items())), "errors": errors}


def snapshot_paths(paths):
    files, errors = {}, {}
    for value in sorted(set(str(Path(p)) for p in paths)):
        try:
            _, files[value] = capture(Path(value))
        except BaseException as error:
            errors[value] = error_record(error)
    return {"files": files, "errors": errors}


def require_source(snapshot, expected):
    if snapshot["errors"] or set(snapshot["files"]) != set(expected):
        raise ValueError("complete local source closure differs")
    for path, row in expected.items():
        observed = snapshot["files"][path]
        for key in ("bytes", "sha256", "git_blob", "mode"):
            if observed[key] != row[key]:
                raise ValueError("fixed source row differs: " + path)
