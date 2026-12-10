"""Bind the actual COMMON native producer without transferring qualification.

All complete B package-reader functions are retained in a private namespace.
The predecessor is the complete pending C package, including its historical B
inverse. Only registration selection and the public result key change; the
current physical native bytes are checked against their own actual producer.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

from tools import hia_typed_native_package_successor as original
from tools import hia_common_operator_package_successor as previous
from tools import hia_common_native_contract_production as production

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_common_native_package_successor.py'
AUTHOR = 'tools/generate_hia_common_native_package_successor.py'
TEST = 'tests/test_hia_common_native_package_successor.py'
PROFILE = 'tests/fixtures/hia_common_native_package_source_successor_v1.json'
EVIDENCE = 'docs/hia_common_native_package_evidence/native-contract-production.json.gz'
PROFILE_PIN = {'bytes': 662509, 'sha256': 'a5911603ce7d8036fda6726952ab5b1d7f33d993ca487e0d63f9adead919b52a'}
ORIGINAL_PIN = (11541, 'a66bfdff62189783010acb622114bd9f681dcc3d04bd8a5ac7f3160e7fab7e51')
BASE_COMMIT = production.SOURCE_HEAD
SCHEMA = 'hepta.hia.common-native-package-source-successor.v1'
STATUS = original.STATUS
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
QUALIFIER = original.QUALIFIER
NATIVE_OUTPUTS = production.NATIVE_OUTPUTS
RELATION_PATHS = tuple(sorted((*REGISTRATION, *NATIVE_OUTPUTS, QUALIFIER)))
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, production.SELF, EVIDENCE)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def selected_program(raw):
    require(production.current.pin(raw) == ORIGINAL_PIN,
            'complete original native package reader differs')
    names = ('compose_registration', 'retained_reader', 'decode_production',
             'profile', 'require_current_native_production', 'extend_caller_profile')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name in names]
    require(tuple(node.name for node in nodes) == names,
            'complete original native package function inventory differs')
    initial = ast.Module(body=nodes, type_ignores=[])
    edits = (
        (b'from tools import hia_typed_borrowed_package_successor as audit_successor',
         b'from tools import hia_common_operator_package_successor as audit_successor', 1),
        (b'from tools import hia_typed_native_package_successor as audit_successor',
         b'from tools import hia_common_native_package_successor as audit_successor', 1),
        ('typed_native_package_successor', 'common_native_package_successor', 1),
    )
    replace = production.current.SERVICE.replace_constants
    selected = replace(initial, edits)
    restored = replace(selected, tuple((after, before, count)
                                       for before, after, count in reversed(edits)))
    require(ast.dump(restored, include_attributes=False) == ast.dump(initial, include_attributes=False),
            'complete original native package inverse differs')
    return selected


def functions():
    raw = Path(original.__file__).read_bytes()
    selected = selected_program(raw)
    scope = dict(vars(original))
    names = ('ROOT', 'SELF', 'AUTHOR', 'TEST', 'PROFILE', 'EVIDENCE', 'PROFILE_PIN',
        'BASE_COMMIT', 'SCHEMA', 'STATUS', 'REGISTRATION', 'MANIFEST', 'INVENTORY',
        'CALLER', 'ASSEMBLY', 'CONTRACT', 'AUTHORITY', 'COLD_FILES', 'AGENT_CONTRACT',
        'QUALIFIER', 'NATIVE_OUTPUTS', 'RELATION_PATHS', 'ADDITIONAL_SUPPORT',
        'CHECKOUT_ONLY', 'EXECUTED_SOURCE', 'previous', 'production')
    scope.update({name: globals()[name] for name in names})
    exec(compile(ast.fix_missing_locations(selected), '<common-complete-native-package-reader>', 'exec'), scope)
    require(Path(original.__file__).read_bytes() == raw,
            'original native package reader changed during selection')
    return scope


def compose_registration(retained):
    return functions()['compose_registration'](retained)


def retained_reader(read, selected):
    return functions()['retained_reader'](read, selected)


def decode_production(raw):
    return functions()['decode_production'](raw)


def profile(read):
    return functions()['profile'](read)


def require_current_native_production(read):
    return functions()['require_current_native_production'](read)


def extend_caller_profile(base, read, extend_previous):
    return functions()['extend_caller_profile'](base, read, extend_previous)
