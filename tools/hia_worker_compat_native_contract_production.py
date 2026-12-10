"""Bind the repaired worker generation to its own observed native producer.

The complete COMMON reader and all earlier source/custody inverses remain
unchanged. Only this run's fixed Git identity, schema and one native output
enter the private namespace. Earlier C provenance remains a separate record.
"""
from __future__ import annotations

import ast
from pathlib import Path
from tools import hia_common_native_contract_production as original

SELF = 'tools/hia_worker_compat_native_contract_production.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (7581, '2252a72b9997f929e6ecdb2f1f0d290d4b851a5c19bb59dbd3edc6206a9e8eeb')
SOURCE_HEAD = '03efa02d90346b33f30278133a77e9a09b89de09'
SOURCE_TREE = 'ff21f014146d1ee752661063073c329799c1d970'
SCHEMA = 'hepta.hia.worker-compat-native-contract-production.v1'
NATIVE_OUTPUTS = ('docs/HIA_SELFHOST_CORE_SUPPORT.json',)
current = original.current
CONTRACT, PLANS, STAGES, CALLS = original.CONTRACT, original.PLANS, original.STAGES, original.CALLS
PUBLIC_FILES, EMPTY = original.PUBLIC_FILES, original.EMPTY
require, pin, canonical = original.require, original.pin, original.canonical
unique, content, relative, blob = original.unique, original.content, original.relative, original.blob
manifest, producer_packet = original.manifest, original.producer_packet
owner_request, validate_owner = original.owner_request, original.validate_owner
validate_common_record = original.validate_common_record


def selected_program(raw):
    require(current.pin(raw) == ORIGINAL_PIN and raw == original.EXECUTED_SOURCE,
            'complete COMMON production reader differs')
    return original.selected_program(Path(original.original.__file__).read_bytes())


def functions():
    raw = Path(original.__file__).read_bytes()
    selected = selected_program(raw)
    scope = original.functions()
    require((scope['SOURCE_HEAD'], scope['SOURCE_TREE'], scope['SCHEMA'], scope['NATIVE_OUTPUTS'])
        == (original.SOURCE_HEAD, original.SOURCE_TREE, original.SCHEMA, original.NATIVE_OUTPUTS),
        'complete COMMON production namespace differs')
    scope.update(SOURCE_HEAD=SOURCE_HEAD, SOURCE_TREE=SOURCE_TREE,
                 SCHEMA=SCHEMA, NATIVE_OUTPUTS=NATIVE_OUTPUTS)
    exec(compile(ast.fix_missing_locations(selected),
                 '<worker-compat-complete-production-reader>', 'exec'), scope)
    require(Path(original.__file__).read_bytes() == raw,
            'COMMON production reader changed during selection')
    return scope


def git_source(objects, name):
    return functions()['git_source'](objects, name)


def validate(value, read, before_read, pending_profile):
    raw = Path(original.__file__).read_bytes()
    result = functions()['validate'](value, read, before_read, pending_profile)
    require(Path(original.__file__).read_bytes() == raw,
            'COMMON production reader changed during validation')
    return result
