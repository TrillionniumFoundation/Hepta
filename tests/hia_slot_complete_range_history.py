"""Strict full-source history for the explicit complete-range Slot profile.

This projection is solely the retained control domain. Its generator and HIA
program never become the current program or a current qualification receipt.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
from tempfile import TemporaryDirectory
from types import MappingProxyType, ModuleType

SELF = 'tests/hia_slot_complete_range_history.py'
FIXTURE = 'tests/fixtures/hia_slot_complete_range_history_v1.json'
PROFILE = 'hepta.hia.slot-complete-ranges.v1'
FIXTURE_PIN = {'bytes': 104886, 'sha256': '8b4ada1e9b5c3a0613b455a9027c7c51bc185a63f2243ffefad8aaf4f122400a'}
SOURCES = {'examples/hia_bootstrap/slot_operations.hepta': {'current': {'bytes': 151936,
                                                              'sha256': '3128686fdbd04e1fc56631f585838f710dcaf48b5828dd2d6e1dfc81d63de339'},
                                                  'prior': {'bytes': 113306,
                                                            'sha256': 'd67c3102bc84c4cc266ade0106ab418876b70f7d85752908048517c91a4e4ee2'}},
 'tools/generate_hia_slot_operations.py': {'current': {'bytes': 41567,
                                                       'sha256': '0727b0c8412ded10bb34bae13bd22c28c4df0b3417559c663a2d396372996a5b'},
                                           'prior': {'bytes': 34503,
                                                     'sha256': '7c03f943e85748e2d7d4f9adc99eda9962a99ea0cc974649dfb8eebc6e31450c'}}}
AUTHORITIES = {'tests/fixtures/slot_operations_word_memory_v8.json': {'bytes': 1854,
                                                        'sha256': '327179a0ee72a74f13bfeeea32af25c784a4ac7c55b87ce1dc5c64e6e20b9d98'},
 'tests/hia_slot_fixed_word_cases.json': {'bytes': 60570,
                                          'sha256': '82a29e8a20eb3f32f63f35e465a4c2be68f946de8e9b35b9198c8a74d31476d3'},
 'tests/test_hia_slot_fixed_words.py': {'bytes': 28533,
                                        'sha256': '46d77d5da84dda1cdd666701214f46b2e816d638207058478ea183474c641bb7'},
 'tests/test_hia_slot_straight_words.py': {'bytes': 5485,
                                           'sha256': '8d7aec06cc39e5a0bfefc53fd03d71da4c46559030dc9d8ad37fdd5a142efed0'},
 'tests/test_hia_slot_word_memory.py': {'bytes': 11329,
                                        'sha256': 'c207f99439c11e87f880b55b166255ed1fefb2a452dad461f722ca043f1c6692'}}

_SELF_PATH = Path(__file__).resolve()
_SELF_BYTES = _SELF_PATH.read_bytes()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _stamp(info):
    return tuple(getattr(info, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def _capture(path):
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or path.resolve(strict=True) != path):
        raise ValueError('history requires an unaliased physical regular file')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if _stamp(opened) != _stamp(before):
            raise ValueError('history source changed before its descriptor opened')
        raw = stream.read()
        finished = os.fstat(stream.fileno())
    after = path.lstat()
    if _stamp(before) != _stamp(finished) or _stamp(before) != _stamp(after):
        raise ValueError('history source changed while captured')
    return raw, _stamp(after)


def _unchanged(captures):
    if _SELF_PATH.read_bytes() != _SELF_BYTES:
        raise ValueError('executed history reader changed')
    for path, expected in captures.items():
        if _capture(path) != expected:
            raise ValueError('physical current history input changed: ' + str(path))


def _restore(name, current, record):
    if (type(current) is not bytes or type(record) is not dict
            or set(record) != {'prior', 'current', 'splices'}
            or record['prior'] != SOURCES[name]['prior']
            or record['current'] != SOURCES[name]['current']
            or pin(current) != SOURCES[name]['current']
            or type(record['splices']) is not list or not record['splices']):
        raise ValueError('unknown complete Slot source relation')
    before_end = after_end = 0
    for splice in record['splices']:
        if type(splice) is not dict or set(splice) != {
                'prior_start', 'prior_end', 'prior_text',
                'current_start', 'current_end', 'current_text'}:
            raise ValueError('invalid complete-source splice')
        for prefix, last in (('prior', before_end), ('current', after_end)):
            start, end, text = (splice[prefix + suffix] for suffix in ('_start', '_end', '_text'))
            if (type(start) is not int or type(end) is not int or type(text) is not str
                    or not 0 <= last <= start <= end or end - start != len(text.encode())):
                raise ValueError('unordered or inexact complete-source splice')
        before_end, after_end = splice['prior_end'], splice['current_end']
    prior = current
    for splice in reversed(record['splices']):
        start, end = splice['current_start'], splice['current_end']
        if prior[start:end] != splice['current_text'].encode():
            raise ValueError('complete-source inverse differs')
        prior = prior[:start] + splice['prior_text'].encode() + prior[end:]
    if pin(prior) != SOURCES[name]['prior']:
        raise ValueError('complete predecessor identity differs')
    replay = prior
    for splice in reversed(record['splices']):
        start, end = splice['prior_start'], splice['prior_end']
        if replay[start:end] != splice['prior_text'].encode():
            raise ValueError('complete-source forward input differs')
        replay = replay[:start] + splice['current_text'].encode() + replay[end:]
    if replay != current:
        raise ValueError('complete-source forward replay differs')
    return prior


@contextmanager
def source_view(root, inputs=()):
    root = Path(root).resolve(strict=True)
    captures, files, modes = {}, {}, {}
    for name in sorted(set(inputs) | set(SOURCES) | set(AUTHORITIES) | {SELF, FIXTURE}):
        relative = PurePosixPath(name)
        if (type(name) is not str or relative.is_absolute() or '..' in relative.parts
                or str(relative) != name):
            raise ValueError('history input is not a normalized relative path')
        path = root / name
        captured = _capture(path)
        captures[path], files[name], modes[name] = captured, captured[0], stat.S_IMODE(captured[1][2])
    if files[SELF] != _SELF_BYTES or pin(files[FIXTURE]) != FIXTURE_PIN:
        raise ValueError('current complete Slot history authority differs')
    for name, expected in AUTHORITIES.items():
        if pin(files[name]) != expected:
            raise ValueError('retained complete Slot authority differs: ' + name)
    record = json.loads(files[FIXTURE])
    if (type(record) is not dict or set(record) != {'schema', 'profile', 'qualification', 'files'}
            or record['schema'] != 'hepta.hia.slot-complete-range-history.v1'
            or record['profile'] != PROFILE or record['qualification'] is not False
            or type(record['files']) is not dict or set(record['files']) != set(SOURCES)):
        raise ValueError('complete Slot history fixture domain differs')
    prior = {name: _restore(name, files[name], record['files'][name]) for name in SOURCES}
    _unchanged(captures)
    try:
        yield MappingProxyType({'prior': MappingProxyType(prior),
            'current': MappingProxyType({name: files[name] for name in SOURCES}),
            'files': MappingProxyType(files), 'modes': MappingProxyType(modes)})
    finally:
        _unchanged(captures)


@contextmanager
def historical_tree(root, inputs):
    with source_view(root, inputs) as view, TemporaryDirectory(prefix='hia-slot-prior-controls-') as directory:
        stage = Path(directory).resolve()
        expected = {}
        for name, current in view['files'].items():
            raw = view['prior'].get(name, current)
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(view['modes'][name])
            expected[path] = _capture(path)
        inventory = {str(path.relative_to(stage)) for path in stage.rglob('*')}
        try:
            yield stage
        finally:
            if {str(path.relative_to(stage)) for path in stage.rglob('*')} != inventory:
                raise ValueError('retained history projection inventory changed')
            for path, captured in expected.items():
                if _capture(path) != captured:
                    raise ValueError('retained history projection changed')


@contextmanager
def historical_modules(stage):
    """Compile admitted buffers only; restore every import binding on exit."""
    names = ('tools.generate_hia_slot_operations',
             'tests.test_hia_slot_fixed_words', 'tests.test_hia_slot_straight_words',
             'tests.test_hia_slot_word_memory')
    sentinel, saved, selected = object(), [], {}
    try:
        for name in names:
            package_name, attribute = name.rsplit('.', 1)
            package = __import__(package_name, fromlist=[attribute])
            saved.append((name, sys.modules.get(name, sentinel), package, attribute,
                          vars(package).get(attribute, sentinel)))
            module = ModuleType(name)
            path = Path(stage) / (name.replace('.', '/') + '.py')
            raw, _ = _capture(path)
            module.__file__, module.__package__ = str(path), package_name
            sys.modules[name] = module
            setattr(package, attribute, module)
            exec(compile(raw, str(path), 'exec', dont_inherit=True), vars(module))
            selected[name] = module
        yield MappingProxyType(selected)
    finally:
        for name, previous, package, attribute, old_attribute in reversed(saved):
            if previous is sentinel:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous
            if old_attribute is sentinel:
                vars(package).pop(attribute, None)
            else:
                setattr(package, attribute, old_attribute)
