"""Mechanical loader for the explicitly selected native record host profile.

The profile retains the current verifier, decoder and runtime providers. Only
the VerifiedProgram record methods are replaced by the compiled HIA owner.
There is no environment selector or old-record fallback in an installed profile.
"""
from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys
import sysconfig

SCHEMA = 'hepta.native-record-host-binding-profile.v1'
PROFILE_PATH = '_data/native/record-host-binding/profile.json'


def _pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate profile key')
        result[key] = value
    return result


def _member(root, name):
    path = PurePosixPath(name)
    if (not name.startswith('hepta/') or path.is_absolute() or '..' in path.parts
            or '\\' in name or path.as_posix() != name):
        raise ValueError('invalid installed host-binding member')
    actual = root.parent / path
    if actual.is_symlink() or not actual.resolve(strict=True).is_relative_to(root):
        raise ValueError('installed host-binding member escaped its package')
    return actual


def bind_record(namespace, builtins):
    """Load one fresh module state and bind the real public module globals."""
    root = Path(__file__).resolve().parent
    try:
        raw = (root / PROFILE_PATH).read_bytes()
        if len(raw) > 8 << 20:
            raise ValueError('host-binding profile exceeds its byte limit')
        profile = json.loads(raw, object_pairs_hook=_pairs)
        if (type(profile) is not dict or profile.get('schema') != SCHEMA
                or profile.get('scope') != 'NATIVE_RECORD_WITH_RETAINED_HOST_PROVIDERS'
                or profile.get('whole_native_delivery_qualified') is not False
                or profile.get('default_command_distribution_modified') is not False
                or profile.get('original_reference_distribution_modified') is not False):
            raise ValueError('unsupported host-binding profile')
        runtime = profile['runtime']
        shared_name, shared_directory = (sysconfig.get_config_var(name) for name in ('LDLIBRARY', 'LIBDIR'))
        shared = Path(shared_directory) / shared_name if shared_name and shared_directory else None
        if (sys.implementation.name != 'cpython' or sys.version != runtime['version']
                or sysconfig.get_config_var('SOABI') != runtime['soabi']
                or _pin(Path(sys.executable).resolve().read_bytes()) != runtime['executable']
                or shared is None or _pin(shared.resolve(strict=True).read_bytes()) != runtime['shared_library']
                or _pin(Path(dataclasses.__file__).resolve().read_bytes()) != runtime['dataclasses']):
            raise ValueError('actual host runtime differs from the compiled profile')
        for name, expected in profile['installed_providers'].items():
            if _pin(_member(root, name).read_bytes()) != expected:
                raise ValueError('installed host provider differs: ' + name)
        binary = profile['artifacts']['extension']
        expected_name = 'hepta/_hia_verified_record_mechanical' + sysconfig.get_config_var('EXT_SUFFIX')
        if binary['name'] != expected_name:
            raise ValueError('host-binding extension ABI name differs')
        extension = _member(root, binary['name'])
        if _pin(extension.read_bytes()) != binary['pin']:
            raise ValueError('installed native record extension differs')
        source = profile['artifacts']['source']
        image = profile['artifacts']['image']
        if (_pin(_member(root, source['name']).read_bytes()) != source['pin']
                or _pin(_member(root, image['name']).read_bytes()) != image['pin']):
            raise ValueError('installed native record source/image differs')
        if (type(namespace) is not dict or namespace.get('__name__') != 'hepta.hia_program'
                or Path(namespace['__file__']).resolve() != root / 'hia_program.py'):
            raise ValueError('host binding requires the physical public module')
        spec = importlib.util.spec_from_file_location('hepta._hia_verified_record_mechanical', extension)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.build_profile() != runtime['compiled_profile']:
            raise ValueError('compiled primitive profile differs from its receipt')
        if _pin(module.policy_image()) != image['pin']:
            raise ValueError('embedded HIA policy differs from its receipt')
        module.bind_payload_globals(namespace, builtins)
        return module
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise ImportError('native record host binding refused: ' + str(error)) from error
