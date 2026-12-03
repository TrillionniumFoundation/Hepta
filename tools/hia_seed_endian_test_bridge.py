"""Narrow source projections for two preserved historical inverse tests.

The original complete test files, including their methods and assertions, are
pinned below.  Only the named inverse method receives a local globals copy.
First and last, the physical checked-in HIA must equal the complete combined
author output.  The sole projected file is that exact endian source.  All
other paths, tests, native qualifiers and production authors remain actual.
"""
import ast
import functools
from hashlib import sha256
from pathlib import Path, PurePosixPath
import stat
from types import FunctionType, SimpleNamespace

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.hia_seed_endian_composition import composition_program, inverse_outputs

ENTRY = 'seed_cold_endian_shift_backend'
SOURCE = PurePosixPath('examples/hia_bootstrap/' + ENTRY + '.hepta')
ORIGINALS = {
    'direct-edge': ('DirectEdgeTests',
                    'test_checked_in_profiles_and_complete_original_inverse',
                    'test_hia_seed_direct_edges.py',
                    '4533211f6adc2f3df1f0397476928cf0e05140e91f0ca623d9b72d3f1874a3f0',
                    '9ce7a54fbb87a11e8f947c7bf69d0ccf2b6828285f559194616f341ad384c62d'),
    'private-literal': ('PrivateLiteralTests',
                        'test_complete_original_inverse_and_checked_in_author_output',
                        'test_hia_seed_private_literals.py',
                        'fbe10d444a6a47feed4dcae67feb0cb16156a04f205d931253577895e849206f',
                        '62a5af687aa6619ae9adc7a05969e916007a17ee0c2332eb0456759cccf05b2c'),
}


def binding_source(class_name, profile):
    return (
        '# Authenticate the actual composition before this historical inverse.\n'
        'from tools.hia_seed_endian_test_bridge import bind_original_inverse\n'
        f'bind_original_inverse({class_name}, {profile!r})\n\n\n'
    )


def _original_file(method, profile):
    class_name, method_name, filename, file_pin, method_pin = ORIGINALS[profile]
    path = Path(method.__code__.co_filename)
    if path.name != filename or method.__qualname__ != class_name + '.' + method_name:
        raise ValueError('undeclared historical endian inverse caller')
    raw = path.read_text(encoding='utf-8')
    binding = binding_source(class_name, profile)
    if raw.count(binding) != 1:
        raise ValueError('historical endian inverse binding differs')
    original = raw.replace(binding, '', 1)
    if sha256(original.encode()).hexdigest() != file_pin:
        raise ValueError('complete original endian test source differs')
    tree = ast.parse(original)
    classes = [node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == class_name]
    methods = [node for cls in classes for node in cls.body
               if isinstance(node, ast.FunctionDef) and node.name == method_name]
    if len(classes) != 1 or len(methods) != 1:
        raise ValueError('original endian inverse method inventory differs')
    segment = ast.get_source_segment(original, methods[0])
    if sha256(segment.encode()).hexdigest() != method_pin:
        raise ValueError('original endian inverse method source differs')


def _render(source):
    return render_assembly(document(source, ENTRY)).encode()


def _actual(root, expected):
    path = root / str(SOURCE)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('combined endian artifact must be a regular single-link file')
    raw = path.read_bytes()
    if raw != expected:
        raise ValueError('actual checked-in endian artifact differs from composition')
    return raw


class _ProjectedPath:
    """A per-invocation view; only one exact path has a proved source inverse."""
    def __init__(self, root, actual, projection, parts=(), reads=None):
        self.root, self.actual, self.projection = root, actual, projection
        self.parts = parts
        self.reads = [] if reads is None else reads

    def __truediv__(self, item):
        path = PurePosixPath(item)
        if path.is_absolute() or any(part in ('.', '..') for part in path.parts):
            raise ValueError('historical endian projection path escapes its scope')
        return _ProjectedPath(self.root, self.actual, self.projection,
                              self.parts + path.parts, self.reads)

    def read_bytes(self):
        relative = PurePosixPath(*self.parts)
        if relative == SOURCE:
            _actual(self.root, self.actual)
            self.reads.append(str(relative))
            return self.projection
        return (self.root / str(relative)).read_bytes()


def bind_original_inverse(case, profile):
    if profile not in ORIGINALS or case.__name__ != ORIGINALS[profile][0]:
        raise ValueError('unknown historical endian inverse binding')
    method_name = ORIGINALS[profile][1]
    original = getattr(case, method_name)
    if hasattr(original, '__wrapped__'):
        raise ValueError('historical endian inverse is already bound')
    _original_file(original, profile)

    @functools.wraps(original)
    def checked(self, *args, **kwargs):
        _original_file(original, profile)
        parent = author.word_read_program()
        current = author.program()
        if current != composition_program(parent):
            raise ValueError('production endian author differs from complete composition')
        projections = inverse_outputs(parent, current)
        actual = _render(current)
        root = Path(original.__globals__['ROOT'])
        _actual(root, actual)
        view = _ProjectedPath(root, actual, _render(projections[profile]))
        scope = dict(original.__globals__)
        scope['ROOT'] = view
        if profile == 'direct-edge':
            scope['endian_parent'] = lambda: projections['parent']
            scope['endian'] = lambda: projections['direct-edge']
        else:
            scope['author'] = SimpleNamespace(
                word_read_program=lambda: projections['parent'],
                program=lambda: projections['private-literal'])
        retained = FunctionType(original.__code__, scope, original.__name__,
                                original.__defaults__, original.__closure__)
        retained.__kwdefaults__ = original.__kwdefaults__
        try:
            result = retained(self, *args, **kwargs)
            if view.reads != [str(SOURCE)]:
                raise ValueError('historical endian inverse did not read its one declared projection')
            return result
        finally:
            _actual(root, actual)
            if author.word_read_program() != parent or author.program() != current:
                raise ValueError('endian source author changed during historical inverse')
            _original_file(original, profile)

    setattr(case, method_name, checked)
