"""Select and retain one current HIA build coordinator for a complete call.

Only the admitted HIA image executes coordinator policy.  A missing component
does not select a Python implementation.  Explicit Worker selections remain
exclusive; an ordinary installed call can use the package-owned component.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path

from .hia_current_checker_identity import checker_scope
from .hia_current_checker_sources import read_source_record
from .hia_json_preflight_native import (
    MAX_IMAGE_BYTES, _installed_json_image, _unique_manifest_pairs,
)
from .hia_native_build_native import NativeBuild, SOURCE, SCHEMA, SELECTOR

_UNSELECTED = object()
_OWNER = ContextVar('hia_current_native_build_owner', default=_UNSELECTED)
_VIEWS = []
SOURCE_FILES = (
    'hia_native_build_selection.py', 'hia_native_build_native.py',
    'hia_native_build_protocol.py', 'hia_native_build_foreign.py',
    'hia_program_native.py',
)


class NativeBuildUnavailable(RuntimeError):
    pass


@dataclass(frozen=True, eq=False)
class _Admission:
    owner: NativeBuild
    physical: tuple
    source_sha256: str
    image_sha256: str
    mapping: object
    entry: object
    namespace: dict


def _record(path, maximum):
    path = Path(path).absolute()
    record = read_source_record(path)
    if not 0 < len(record[0]) <= maximum:
        raise ValueError('native build input exceeds its original extent')
    return path, record


def _verify(admission):
    owner = admission.owner
    if (type(owner) is not NativeBuild or owner.namespace is not admission.namespace
            or owner._mapping is not admission.mapping or owner._entry is not admission.entry
            or owner.admitted_source_sha256 != admission.source_sha256
            or owner.image_sha256 != admission.image_sha256
            or sha256(owner._mapping[:]).hexdigest() != admission.image_sha256):
        raise ValueError('native build admitted source or actual image changed')
    for path, record in admission.physical:
        if read_source_record(path) != record:
            raise ValueError('native build physical input changed: ' + str(path))


def _view(loaded, namespace):
    if loaded.namespace is namespace:
        return loaded
    for previous, prior_namespace, owner in _VIEWS:
        if previous is loaded and prior_namespace is namespace:
            return owner
    owner = object.__new__(NativeBuild)
    owner.__dict__.update(loaded.__dict__)
    owner._bind_namespace(namespace)
    _VIEWS.append((loaded, namespace, owner))
    if len(_VIEWS) > 3:
        del _VIEWS[0]
    return owner


def _admit(manifest_path, namespace=None, *, package_owner=None):
    if namespace is None:
        from . import hia_program_native
        namespace = vars(hia_program_native)
    if type(namespace) is not dict:
        raise TypeError('native build requires its actual module namespace')
    manifest = _record(manifest_path, 16384)
    raw = manifest[1][0]
    value = json.JSONDecoder(object_pairs_hook=_unique_manifest_pairs).decode(raw.decode('utf-8'))
    if (type(value) is not dict or set(value) != {
            'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
            or value['schema'] != SCHEMA or type(value['image_path']) is not str
            or any(type(value[name]) is not str or len(value[name]) != 64
                   or any(char not in '0123456789abcdef' for char in value[name])
                   for name in ('source_sha256', 'image_sha256', 'compiler_sha256'))):
        raise ValueError('native build manifest identity differs')
    name = value['image_path']
    if (not name or name in ('.', '..') or Path(name).name != name
            or any(ord(char) < 32 for char in name)):
        raise ValueError('native build executable is not a sibling basename')
    source = _record(SOURCE, 8 << 20)
    image = _record(manifest[0].parent / name, MAX_IMAGE_BYTES)
    if (sha256(source[1][0]).hexdigest() != value['source_sha256']
            or sha256(image[1][0]).hexdigest() != value['image_sha256']):
        raise ValueError('native build source or executable identity differs')
    loaded = (package_owner if package_owner is not None else
              _installed_json_image(str(manifest[0]), SOURCE, SCHEMA, NativeBuild))
    if type(loaded) is not NativeBuild:
        raise ValueError('native build selected another factory')
    owner = _view(loaded, namespace)
    admission = _Admission(owner, (manifest, source, image), value['source_sha256'],
                           value['image_sha256'], owner._mapping, owner._entry, namespace)
    _verify(admission)
    return admission


def _selected(namespace):
    captured = _OWNER.get()
    if captured is not _UNSELECTED:
        return captured
    if SELECTOR in os.environ:
        path = os.environ[SELECTOR]
        return _admit(path, namespace) if path else None
    from .hia_default_native import default_native_build_image
    loaded = default_native_build_image()
    if loaded is None:
        return None
    binding = loaded._default_package_binding
    return _admit(binding.selections[SELECTOR], namespace, package_owner=loaded)


def installed_native_build(manifest_path, namespace=None):
    with checker_scope(SOURCE_FILES) as capture:
        admission = _admit(manifest_path, namespace)
        capture.check()
        _verify(admission)
        capture.sources.check()
        return admission.owner


def selected_native_build(namespace=None):
    admission = _selected(namespace)
    return None if admission is None else admission.owner


def active_native_build():
    admission = _OWNER.get()
    return None if admission is _UNSELECTED or admission is None else admission.owner


def captured_checker_owner():
    admission = _OWNER.get()
    return (False, None) if admission is _UNSELECTED else (True, admission)


@contextmanager
def native_build_scope(namespace=None):
    previous = _OWNER.get()
    if previous is not _UNSELECTED:
        yield None if previous is None else previous.owner
        return
    with checker_scope(SOURCE_FILES) as capture:
        admission = _selected(namespace)
        token = _OWNER.set(admission)
        try:
            yield None if admission is None else admission.owner
        finally:
            try:
                # All package callbacks precede the final physical reads.
                capture.check()
                if admission is not None:
                    _verify(admission)
                capture.sources.check()
            finally:
                _OWNER.reset(token)


def require_native_build(owner):
    if owner is None:
        raise NativeBuildUnavailable('the current HIA native-build component is not installed or selected')
    return owner


def native_implementation_identity(namespace=None):
    with native_build_scope(namespace) as selected:
        owner = require_native_build(selected)
        return ('current-native-build-v1\0' + owner.admitted_source_sha256
                + '\0' + owner.image_sha256).encode('ascii')


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
