"""Exact source-only predecessors for the streaming publisher and D5 entry.

Physical captures always contain the complete current files. These two fixed
relations grant no current product, native compiler, or whole-release claim.
"""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import stat

SOURCE = 'tools/hia_publication_stream_source_history.py'
PUBLICATION = 'hepta/artifact_publication_native.py'
ENTRY = 'tests/test_hia_artifact_delivery.py'
CURRENT = {
    PUBLICATION: (17330, 'd6584803c0a1fe7acb09b56ac2acc7e8c33d67d2ea47e344dc3bd40d524679a5'),
    ENTRY: (13304, '2eaa3bbc1836fbb2fc88d5b69e255fa84ab1820375d698440aa814f6859b0944'),
}
PRIOR = {
    PUBLICATION: (17325, 'd3f888c297f65a9f892700729a146350d59dbc476eea7e1b1d296bf4e7fcf64a'),
    ENTRY: (13064, '11865a8a64addd4a4bbc71674572945f7150ea6d9274209489f30f5fc65d4cba'),
}
ENTRY_HOOK = (
    b'\n# Retain the original D5 source-data domain without changing its test methods.\n'
    b'from tests.hia_artifact_delivery_source_fixture import install as _install_d5_source_fixture\n'
    b'_install_d5_source_fixture(ArtifactDeliverySourceTests, globals())\n'
)
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('publication history needs complete immutable bytes')
    return len(raw), sha256(raw).hexdigest()


def _name(name):
    if type(name) is not str:
        raise ValueError('publication source name is not a string')
    path = PurePosixPath(name)
    if (path.is_absolute() or str(path) != name or not path.parts
            or any(part in ('', '.', '..') for part in path.parts)
            or '\\' in name or '\0' in name):
        raise ValueError('publication source name escaped its root')
    return name


def physical(root, name):
    name = _name(name); path = root / name
    cursor = path
    while cursor != root:
        if stat.S_ISLNK(cursor.lstat().st_mode):
            raise ValueError('publication source uses a redirected path: ' + name)
        cursor = cursor.parent
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('publication source is not one regular file: ' + name)
    raw = path.read_bytes(); after = path.lstat()
    def stamp(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mode,
                info.st_nlink, info.st_mtime_ns, info.st_ctime_ns)
    if stamp(before) != stamp(after) or len(raw) != before.st_size:
        raise ValueError('publication source changed during its physical read: ' + name)
    return raw, stat.S_IMODE(before.st_mode)


def predecessor(name, raw):
    """Verify both complete domains and replay the exact forward transform."""
    if name not in CURRENT:
        raise ValueError('publication history source is undeclared')
    actual = pin(raw)
    if actual == PRIOR[name]:
        return raw
    if actual != CURRENT[name]:
        raise ValueError('publication history source is unknown or truncated: ' + name)
    if name == PUBLICATION:
        before = b"    'examples/hia_bootstrap/sha256_stream.hepta',\n"
        after = b"    'examples/hia_bootstrap/cold_sha256_stream.hepta',\n"
        if raw.count(after) != 1:
            raise ValueError('publisher source tuple site differs')
        prior = raw.replace(after, before)
        replay = prior.replace(before, after) if prior.count(before) == 1 else None
    else:
        if not raw.endswith(ENTRY_HOOK) or raw.count(ENTRY_HOOK) != 1:
            raise ValueError('D5 original class fixture site differs')
        prior = raw[:-len(ENTRY_HOOK)]
        replay = prior + ENTRY_HOOK
    if pin(prior) != PRIOR[name] or replay != raw:
        raise ValueError('publication complete inverse or forward replay differs: ' + name)
    return prior


class Snapshot:
    """Capture actual files, then reread them after every caller callback."""
    def __init__(self, root, take=Path.read_bytes):
        self.root = Path(root).absolute()
        if (self.root.resolve(strict=True) != self.root or not self.root.is_dir()
                or not callable(take)):
            raise ValueError('publication history requires an explicit physical root')
        self.take = take
        self.captured = {}
        self._initial = {}
        self.prior = {}
        self._prior = {}
        if (self.read(SOURCE) != _EXECUTED_SOURCE
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
            raise ValueError('publication history executing reader differs from the root')

    def read(self, name):
        name = _name(name)
        raw = self.take(self.root / name)
        pin(raw)
        actual = physical(self.root, name)
        if raw != actual[0]:
            raise ValueError('publication capture differs from its physical root: ' + name)
        previous = self._initial.setdefault(name, actual)
        if previous != actual or (name in self.captured and self.captured[name] != raw):
            raise ValueError('publication physical source changed: ' + name)
        self.captured[name] = raw
        return raw

    def project(self, name, raw):
        if self.read(name) != raw:
            raise ValueError('publication argument is not its actual physical capture')
        prior = predecessor(name, raw)
        if self.prior != self._prior:
            raise ValueError('publication predecessor view was rewritten')
        if name in self.prior and self.prior[name] != prior:
            raise ValueError('publication predecessor changed between reads')
        self.prior[name] = prior
        self._prior = dict(self.prior)
        self.verify()
        return prior

    def verify(self):
        if (self.prior != self._prior
                or self.captured != {n: row[0] for n, row in self._initial.items()}
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
            raise ValueError('publication historical custody was rewritten')
        held = dict(self._initial)
        for name in held:
            self.read(name)
        if self._initial != held:
            raise ValueError('publication terminal callback changed the captured domain')
        self.verify_physical()

    def verify_physical(self):
        if (self.prior != self._prior
                or self.captured != {n: row[0] for n, row in self._initial.items()}):
            raise ValueError('publication terminal custody was rewritten')
        # This complete pass invokes no supplied callback. A callback on the
        # last file therefore cannot alter an earlier source after its check.
        for name, expected in self._initial.items():
            if physical(self.root, name) != expected:
                raise ValueError('publication source changed after the last callback: ' + name)
        if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
            raise ValueError('publication executing reader changed at terminal')

    def review(self):
        return {
            'scope': 'EXPLICIT_PUBLICATION_AND_D5_SOURCE_DATA_ONLY',
            'complete_physical_sources': {n: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                'mode': mode} for n, (raw, mode) in sorted(self._initial.items())},
            'complete_predecessors': {n: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                for n, raw in sorted(self._prior.items())},
            'physical_capture_rewritten': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
