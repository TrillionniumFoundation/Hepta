"""Exact source history for Store lifecycle installed-module registration.

The registered module remains the physical production source. The old Store
readers receive a separately named, complete predecessor with its original pin.
This module imports no product implementation and grants no execution result.
"""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import stat

SELF = 'tools/hia_store_registration_source_history.py'
SOURCE = 'hepta/hia_store_lifecycle_native.py'
READER = 'tools/hia_current_store_source_history.py'
PRIOR = {'bytes': 22413, 'sha256': 'c800f2d9701698147b4702401908dc37625cdea1ee21d550b5154ea10c9806f1'}
CURRENT = {'bytes': 22611, 'sha256': '88c797c9b0b096f9edd5960b278ef86ffb0abf5fd8b3b8cb1f8d85d58c67c5e8'}
READER_PRIOR = {'bytes': 46483, 'sha256': 'f6966b99d22e847d2d7439dee6ddf935a9748d8e0a9fac350748866875c7520c'}
READER_CURRENT = {'bytes': 48443, 'sha256': '8d667378649fd825414026a5dacff11d001be9e497d6da4b362e15612f1c5426'}
READER_REPLACEMENTS = ((b'    cold_history = None\n    try:\n        selected_take = capture\n', b"    cold_history = None\n    registration_history = None\n    try:\n        selected_take = capture\n        lifecycle = capture(root / 'hepta/hia_store_lifecycle_native.py')\n        if pin(lifecycle) == {\n                'bytes': 22611,\n                'sha256': '88c797c9b0b096f9edd5960b278ef86ffb0abf5fd8b3b8cb1f8d85d58c67c5e8'}:\n            from tools import hia_store_registration_source_history as registration\n            affected, registration_history = registration.prepare(\n                root, affected, take=capture)\n            selected_take = registration_history['prior_take']\n"), (b'            affected, cold_history = cold.prepare(root, affected, take=capture)\n', b'            affected, cold_history = cold.prepare(root, affected, take=selected_take)\n'), (b"        if cold_history is not None:\n            history['evaluation_cold_history'] = cold_history\n", b"        if cold_history is not None:\n            history['evaluation_cold_history'] = cold_history\n        if registration_history is not None:\n            history['store_registration_history'] = registration_history\n            history['review']['store_registration_source_history'] = deepcopy(\n                registration_history['review'])\n"), (b'                cold.verify_unchanged(cold_history)\n    if SELF in saved', b"                cold.verify_unchanged(cold_history)\n            registration_history = window_history.get('store_registration_history')\n            if registration_history is not None:\n                from tools import hia_store_registration_source_history as registration\n                registration.verify_unchanged(registration_history)\n                if (window_history['review'].get('store_registration_source_history')\n                        != registration_history['review']):\n                    raise ValueError('Store registration source review changed')\n    if SELF in saved"), (b'    expected = PHYSICAL_CURRENT if cold_history is not None else WINDOW_PHYSICAL_CURRENT\n', b"    expected = PHYSICAL_CURRENT if cold_history is not None else WINDOW_PHYSICAL_CURRENT\n    registration_history = history['window_history'].get('store_registration_history')\n    if registration_history is not None:\n        from tools import hia_store_registration_source_history as registration\n        registration.verify_unchanged(registration_history)\n        if (pin(registration_history['prior']) != expected[registration.SOURCE]\n                or history['window_history']['review'].get('store_registration_source_history')\n                != registration_history['review']):\n            raise ValueError('current Store registration composition lost its exact predecessor')\n        expected = {**expected, registration.SOURCE: registration.CURRENT}\n"))
TAIL = (b"\n# Retain this module's executing code and source for installed-package admission.\n"
        b"from .hia_loaded_source import register_loaded_module as _register_loaded_source\n"
        b"_register_loaded_source(__name__)\n")


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('Store registration history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def reader_predecessor(raw):
    """Invert only this explicit reader integration before the unchanged relation."""
    if pin(raw) != READER_CURRENT:
        raise ValueError('Store registration reader complete identity differs')
    restored = raw
    for old, new in reversed(READER_REPLACEMENTS):
        if restored.count(new) != 1:
            raise ValueError('Store registration reader splice is not unique')
        restored = restored.replace(new, old, 1)
    if pin(restored) != READER_PRIOR:
        raise ValueError('Store registration reader predecessor differs')
    replay = restored
    for old, new in READER_REPLACEMENTS:
        if replay.count(old) != 1:
            raise ValueError('Store registration reader forward splice is not unique')
        replay = replay.replace(old, new, 1)
    if replay != raw:
        raise ValueError('Store registration reader full forward replay differs')
    return restored


def _predecessor(raw):
    if pin(raw) != CURRENT or not raw.endswith(TAIL):
        raise ValueError('Store lifecycle registration source is unreviewed')
    prior = raw[:-len(TAIL)]
    if pin(prior) != PRIOR or prior + TAIL != raw:
        raise ValueError('Store lifecycle registration complete inverse differs')
    return prior


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _physical(path):
    path = Path(path)
    if not path.is_absolute() or any(p in ('', '.', '..') for p in path.parts[1:]):
        raise ValueError('Store registration history physical path is not canonical')
    descriptors, directories = [], []
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        parent = os.open(path.anchor, flags)
        descriptors.append(parent)
        for part in path.parts[1:-1]:
            child = os.open(part, flags, dir_fd=parent)
            descriptors.append(child)
            directories.append((parent, part, child))
            parent = child
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
                     | os.O_NONBLOCK, dir_fd=parent)
        descriptors.append(fd)
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('Store registration history requires one regular source')
        chunks = []
        while True:
            part = os.read(fd, 1 << 20)
            if not part:
                break
            chunks.append(part)
        raw = b''.join(chunks)
        if (len(raw) != before.st_size or _stamp(os.fstat(fd)) != _stamp(before)
                or _stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False))
                != _stamp(before)):
            raise ValueError('Store registration physical source changed during capture')
        parents = []
        for ancestor, part, child in directories:
            opened = os.fstat(child)
            actual = os.stat(part, dir_fd=ancestor, follow_symlinks=False)
            identity = (opened.st_dev, opened.st_ino, opened.st_mode)
            if identity != (actual.st_dev, actual.st_ino, actual.st_mode):
                raise ValueError('Store registration physical parent changed')
            parents.append(identity)
        return raw, (_stamp(before), tuple(parents))
    except OSError as error:
        raise ValueError('Store registration physical source is unavailable') from error
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE, _EXECUTED_IDENTITY = _physical(_EXECUTED_PATH)


def _name(root, path):
    path = Path(path)
    try:
        name = path.relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError('Store registration prior read escaped its root') from error
    if name in ('', '.') or any(p in ('', '.', '..', '.git') for p in name.split('/')):
        raise ValueError('Store registration prior read is not canonical')
    return name


def prepare(root, captured, *, take=Path.read_bytes):
    root = Path(root).absolute()
    if type(captured) is not dict or not captured:
        raise ValueError('Store registration history requires supplied source bytes')
    for name, raw in captured.items():
        if type(name) is not str or _name(root, root / name) != name:
            raise ValueError('Store registration input name is not canonical')
        pin(raw)
    captures, identities = {}, {}

    def capture(name):
        path = root / name
        observed, identity = _physical(path)
        raw = take(path)
        if raw != observed or _physical(path) != (observed, identity):
            raise ValueError('Store registration supplied take is not physical')
        if name in captures and (captures[name] != raw or identities[name] != identity):
            raise ValueError('Store registration physical input changed between reads')
        captures[name], identities[name] = raw, identity
        return raw

    if capture(SELF) != _EXECUTED_SOURCE:
        raise ValueError('Store registration selected reader is not its executing source')
    raw = capture(SOURCE)
    if SOURCE in captured and captured[SOURCE] != raw:
        raise ValueError('Store registration argument is not its physical source')
    prior = _predecessor(raw)
    review = {
        'schema': 'hepta.hia.store-registration-source-history.v1',
        'physical_source': {'path': SOURCE, **pin(raw)},
        'explicit_prior_source': {'path': SOURCE, **pin(prior)},
        'source_reader': {'path': SELF, **pin(captures[SELF])},
        'registration_tail_bytes': len(TAIL),
        'complete_inverse_verified': True,
        'complete_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'prior_projection_is_physical_source': False,
        'current_product_execution_qualified': False,
    }
    history = {'root': root, 'take': take, 'captures': captures, 'identities': identities,
               'prior': prior, 'review': review, '_captures': dict(captures),
               '_identities': dict(identities), '_review': deepcopy(review)}

    def prior_take(path):
        name = _name(root, path)
        if history['prior'] != prior or history['captures'] != history['_captures']:
            raise ValueError('Store registration prior data or physical capture changed')
        if name == SOURCE:
            if capture(SOURCE) != raw:
                raise ValueError('Store registration source changed before prior consumer')
            return prior
        if name == SELF:
            return capture(SELF)
        return take(path)

    history['prior_take'] = prior_take
    verify_unchanged(history)
    return {name: prior if name == SOURCE else raw for name, raw in captured.items()}, history


def verify_unchanged(history):
    if (_physical(_EXECUTED_PATH) != (_EXECUTED_SOURCE, _EXECUTED_IDENTITY)
            or history['captures'] != history['_captures']
            or history['identities'] != history['_identities']
            or history['review'] != history['_review']
            or pin(history['prior']) != PRIOR
            or history['prior'] + TAIL != history['_captures'][SOURCE]):
        raise ValueError('Store registration source custody changed')
    for name, raw in history['_captures'].items():
        path = history['root'] / name
        expected = (raw, history['_identities'][name])
        if (_physical(path) != expected or history['take'](path) != raw
                or _physical(path) != expected):
            raise ValueError('Store registration physical source changed at terminal')
