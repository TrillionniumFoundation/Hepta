"""Bind this public/typed producer without reusing historical qualification.

The complete original package reader and its terminal source readbacks remain
mandatory. The current physical view has its own 1934-source native production;
the pending source package and all CP predecessors retain their exact inverses.
"""
from __future__ import annotations

import ast
from pathlib import Path

from tools import hia_common_native_package_successor as original
from tools import hia_public_typed_native_package_successor as previous
from tools import hia_public_typed_native_contract_production as production
from tools import hia_public_typed_source_profile as domain

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_typed_produced_package_successor.py'
AUTHOR = 'tools/generate_hia_public_typed_produced_package_successor.py'
TEST = 'tests/test_hia_public_typed_produced_package_successor.py'
PROFILE = 'tests/fixtures/hia_public_typed_produced_package_source_successor_v1.json'
EVIDENCE = 'docs/hia_public_typed_native_package_evidence/native-contract-production.json.gz'
PROFILE_PIN = {'bytes': 945406, 'sha256': 'a52f865549d79d6021fcae860d716e31b255eeb02e81682cb6bee6f0fba1849f'}
ORIGINAL_PIN = (5002, 'ffdbb449cf9e9d89568957b1b35f8a3b7fc7b023d231b4653e04a27a81cefe23')
BASE_COMMIT = production.SOURCE_HEAD
SCHEMA = 'hepta.hia.public-typed-produced-package-source-successor.v1'
STATUS = original.STATUS
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
QUALIFIER = original.QUALIFIER
NATIVE_OUTPUTS = production.NATIVE_OUTPUTS
# The selector was admitted while unbound in the pending package. Its complete
# source is inverted when actual production freezes its commit, tree and output
# inventory; registering the same support path twice would be incorrect.
RELATION_PATHS = tuple(sorted((*REGISTRATION, *NATIVE_OUTPUTS, QUALIFIER, production.SELF)))
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, EVIDENCE)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def selected_program(raw):
    require(domain.pin(raw) == ORIGINAL_PIN and raw == original.EXECUTED_SOURCE,
            'complete original COMMON native package reader differs')
    initial = original.selected_program(Path(original.original.__file__).read_bytes())
    edits = (
        (b'from tools import hia_common_operator_package_successor as audit_successor',
         b'from tools import hia_public_typed_native_package_successor as audit_successor', 1),
        (b'from tools import hia_common_native_package_successor as audit_successor',
         b'from tools import hia_public_typed_produced_package_successor as audit_successor', 1),
        ('common_native_package_successor', 'public_typed_produced_package_successor', 1),
        ('native package changed the admitted 1924/1923 domains',
         'native package changed the admitted 1934/1933 domains', 1),
        (1924, domain.SOURCE_COUNT, 1),
        (1923, domain.SOURCE_COUNT - 1, 1),
    )
    replace = domain.SERVICE.replace_constants
    selected = replace(initial, edits)
    restored = replace(selected, tuple((after, before, count)
                                       for before, after, count in reversed(edits)))
    require(ast.dump(restored, include_attributes=False)
            == ast.dump(initial, include_attributes=False),
            'complete original native package AST inverse differs')
    return selected


def functions():
    raw = Path(original.__file__).read_bytes()
    selected = selected_program(raw)
    scope = original.functions()
    names = ('ROOT', 'SELF', 'AUTHOR', 'TEST', 'PROFILE', 'EVIDENCE', 'PROFILE_PIN',
        'BASE_COMMIT', 'SCHEMA', 'STATUS', 'REGISTRATION', 'MANIFEST', 'INVENTORY',
        'CALLER', 'ASSEMBLY', 'CONTRACT', 'AUTHORITY', 'COLD_FILES', 'AGENT_CONTRACT',
        'QUALIFIER', 'NATIVE_OUTPUTS', 'RELATION_PATHS', 'ADDITIONAL_SUPPORT',
        'CHECKOUT_ONLY', 'EXECUTED_SOURCE', 'previous', 'production')
    scope.update({name: globals()[name] for name in names})
    exec(compile(ast.fix_missing_locations(selected),
                 '<public-typed-complete-produced-package-reader>', 'exec'), scope)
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
