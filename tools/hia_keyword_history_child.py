"""Run original keyword tests on one complete, physical historical input tree."""
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import unittest


def require(value, message):
    if not value:
        raise ValueError(message)


def read(root, name):
    relative = PurePosixPath(name)
    require(str(relative) == name and not relative.is_absolute()
            and not any(part in ('..', '.git') for part in relative.parts),
            'historical keyword custody path is outside its root')
    target = Path(root) / name
    require(target.is_absolute(), 'historical keyword source path must be absolute')
    directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    file_fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                   'st_size', 'st_mtime_ns', 'st_ctime_ns')
    directory_fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid')
    try:
        parents = [tuple(getattr(os.fstat(directory), key) for key in directory_fields)]
        for part in target.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
            info = os.fstat(directory)
            parents.append(tuple(getattr(info, key) for key in directory_fields))
        leaf = os.open(target.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        before = os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o644
                and before.st_nlink == 1 and before.st_uid == os.getuid()
                and before.st_size <= 8 << 20, 'historical keyword input physical identity differs')
        chunks, count = [], 0
        while True:
            block = os.read(leaf, 65536)
            if not block:
                break
            count += len(block)
            require(count <= before.st_size, 'historical keyword source grew during capture')
            chunks.append(block)
        raw = b''.join(chunks)
        row = tuple(getattr(before, key) for key in file_fields)
        require(len(raw) == before.st_size
                and row == tuple(getattr(os.fstat(leaf), key) for key in file_fields),
                'historical keyword source changed during descriptor capture')
        return raw, (tuple(parents), row)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


def inventory(root):
    result = {}
    for path in Path(root).rglob('*'):
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode),
                'historical physical input tree has a redirected or special member')
        result[path.relative_to(root).as_posix()] = 'directory' if stat.S_ISDIR(info.st_mode) else 'file'
    return result


def main():
    request = json.loads(Path(sys.argv[1]).read_bytes())
    if request.get('schema') != 'hepta.hia.keyword-source-history-request.v1':
        raise ValueError('unknown historical keyword request')
    root = Path(request['root']).resolve(strict=True)
    expected = request['inputs']
    before = {}
    for name, identity in expected.items():
        path = root / name
        captured = read(root, name)
        raw = captured[0]
        if path.is_symlink() or {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} != identity:
            raise ValueError('historical keyword input changed before test loading')
        before[name] = captured
    actual = inventory(root)
    expected_members = {name: 'file' for name in expected}
    for name in expected:
        for parent in Path(name).parents:
            if str(parent) != '.':
                expected_members[str(parent)] = 'directory'
    if actual != expected_members:
        raise ValueError('complete historical keyword physical inventory differs')
    opened = set()

    def audit(event, args):
        if event != 'open' or not args or not isinstance(args[0], str):
            return
        # Descriptor traversal opens directory components relative to a dir_fd;
        # the audit event does not expose that descriptor. They are bound by
        # read()'s complete parent identities, not by cwd-based source names.
        if len(args) > 2 and type(args[2]) is int and args[2] & os.O_DIRECTORY:
            return
        try:
            name = Path(args[0]).absolute().relative_to(root).as_posix()
        except ValueError:
            return
        if '__pycache__' in Path(name).parts and not (root / name).exists():
            return
        if name not in expected:
            raise ValueError('unregistered historical keyword source read: ' + name)
        opened.add(name)

    sys.addaudithook(audit)
    sys.path.insert(0, str(root))
    compiler = request.get('compiler')
    if compiler is not None:
        compiler_path = Path(compiler['path']).resolve(strict=True)
        compiler_raw = compiler_path.read_bytes()
        if sha256(compiler_raw).hexdigest() != compiler['sha256']:
            raise ValueError('historical test supplied native compiler differs')
        os.environ['HEPTA_HIA_KEYWORD_DELIVERY_BOOTSTRAP'] = str(compiler_path)
        os.environ['HEPTA_HIA_KEYWORD_DELIVERY_EVIDENCE'] = request['delivery_output']
    suite = unittest.defaultTestLoader.loadTestsFromNames(request['ordered_ids'])

    def leaves(item):
        if isinstance(item, unittest.TestSuite):
            return [test for child in item for test in leaves(child)]
        return [item]

    loaded = [test.id() for test in leaves(suite)]
    if loaded != request['ordered_ids']:
        raise ValueError('historical keyword test IDs did not load exactly')
    class Result(unittest.TextTestResult):
        def __init__(self, *args):
            super().__init__(*args)
            self.started, self.stopped = [], []
        def startTest(self, test):
            self.started.append(test.id())
            super().startTest(test)
        def stopTest(self, test):
            self.stopped.append(test.id())
            super().stopTest(test)
    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    if inventory(root) != actual or any(read(root, name) != row for name, row in before.items()):
        raise ValueError('historical keyword source changed during original tests')
    if compiler is not None and compiler_path.read_bytes() != compiler_raw:
        raise ValueError('supplied native compiler changed during original tests')
    report = {'schema': 'hepta.hia.keyword-source-history-child.v1',
              'loaded': loaded, 'started': result.started, 'stopped': result.stopped,
              'run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
              'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
              'unexpected_successes': len(result.unexpectedSuccesses), 'opened_sources': sorted(opened),
              'original_tests_executed_without_rewriting': True,
              'historical_qualification_transferred': False,
              'current_native_keyword_profile_qualified': False,
              'whole_native_delivery_qualified': False}
    passed = (result.wasSuccessful() and result.testsRun == len(loaded)
              and result.started == loaded and result.stopped == loaded
              and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses)
    report['passed'] = passed
    Path(request['output']).write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
