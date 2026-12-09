"""Independent admitted-descriptor controls for the frozen R17 staging patch."""
from hashlib import sha256
import errno
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path('<audit-worktree>')
sys.path.insert(0, str(ROOT))
from tools import build_hia_native_distribution as native
from tools import hia_native_sdist as staging

EXPECTED = {
    'tools/hia_native_sdist.py': '221424d724f42460a5f71359d46bb798c1e277e7b296306d40db037a90b6b103',
    'tests/test_hia_sdist_input_capture.py': 'bda237afbbb57ad896d5e0ba19c15d810845bbaf3ece4601fb068720ff20a0da',
}


def pins():
    result = {}
    for name, digest in EXPECTED.items():
        raw = (ROOT / name).read_bytes()
        assert sha256(raw).hexdigest() == digest
        result[name] = dict(bytes=len(raw), sha256=digest)
    return result


class ReadCut:
    def __init__(self, stream, action):
        self.stream, self.action = stream, action

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def fileno(self):
        return self.stream.fileno()

    def read(self, size=-1):
        if self.action is not None:
            action, self.action = self.action, None
            action()
        return self.stream.read(size)


def one(kind):
    with tempfile.TemporaryDirectory(prefix='hia-independent-staging-') as directory:
        base = Path(directory)
        source, target = base / 'source', base / 'target'
        source.mkdir()
        target.mkdir()
        raw, name = b'identical bytes exercise stamp checks\n', 'input.bin'
        (source / name).write_bytes(raw)
        destination = target / name
        destination.write_bytes(raw)
        before = destination.stat()
        old_fdopen, opened, fired = native.os.fdopen, [], []

        def mutate():
            fired.append(True)
            if kind == 'same_inode_same_bytes_restore_mtime':
                destination.write_bytes(raw)
                os.utime(destination, ns=(before.st_atime_ns, before.st_mtime_ns))
                after = destination.stat()
                assert (before.st_ino, before.st_size, before.st_mode, before.st_mtime_ns) == (
                    after.st_ino, after.st_size, after.st_mode, after.st_mtime_ns)
            elif kind == 'new_inode_same_bytes':
                destination.rename(base / 'retained')
                destination.write_bytes(raw)
                assert destination.stat().st_ino != before.st_ino
            elif kind == 'read_eio':
                raise OSError(errno.EIO, 'independent staging read failure')
            else:
                raise AssertionError(kind)

        def fdopen(fd, *args, **kwargs):
            stream = old_fdopen(fd, *args, **kwargs)
            if os.readlink('/proc/self/fd/' + str(fd)) == str(destination):
                opened.append(fd)
                if len(opened) == 2:
                    return ReadCut(stream, mutate)
            return stream

        count_before = len(list(Path('/proc/self/fd').iterdir()))
        refusal = None
        with patch.object(staging, 'REQUIRED', (name,)), patch.object(native.os, 'fdopen', side_effect=fdopen):
            try:
                staging.stage_frontend_sources(target, source)
            except (ValueError, OSError) as error:
                refusal = dict(type=type(error).__name__, message=str(error))
        assert fired == [True] and len(opened) == 2 and refusal is not None
        assert (source / name).read_bytes() == raw
        assert destination.read_bytes() == raw
        assert len(list(Path('/proc/self/fd').iterdir())) == count_before
        for fd in set(opened):
            try:
                os.fstat(fd)
            except OSError as error:
                assert error.errno == errno.EBADF
            else:
                raise AssertionError('staging input descriptor leaked')
        return dict(case=kind, refused=refusal, actual_second_target_descriptor_admitted=True,
                    same_file_bytes_preserved=True, all_opened_descriptors_closed=True)


before = pins()
cases = [one(kind) for kind in ('same_inode_same_bytes_restore_mtime', 'new_inode_same_bytes', 'read_eio')]
after = pins()
assert before == after
report = dict(schema='hia.audit.source-staging-late-read-independent-controls.v1', passed=True,
              source_before=before, source_after=after, cases=cases,
              native_qualification_claimed=False, preceding_contract_reader_chain_claimed_fixed=False)
path = Path('<audit-workspace>/audit-evidence/verifier/source-contract-capture/staging-late-read-review.json')
with path.open('x') as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps(report, sort_keys=True))
