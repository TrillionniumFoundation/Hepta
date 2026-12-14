"""Admit three complete source successors for the current shared-stage route.

Every predecessor byte and AST is retained. The only selections are the explicit
shared-stage entry and the inverse layers needed by the original release tests.
This source relation grants no native, cold, release or retirement qualification.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as compiler

SELF = 'tools/hia_current_continuation_shared_source.py'
PROFILE = 'tests/fixtures/hia_current_continuation_shared_source_v1.json'
PROFILE_PIN = {'bytes': 89662, 'sha256': '78112554a9447c563df3549131fbd27116de22751acfca0fa2d5d00cc7592941'}
PROFILE_NAME = 'current-shared-stage-continuation-v1'
BASE = '533563a0e8906a9d329d1a602154eecf41d2ccfa'
PATHS = (
    'tools/hia_native_continuation_idempotent_author.py',
    'tests/test_hia_native_continuation_idempotent_author.py',
    'tests/test_hia_current_release_toolchain_binding.py',
)
EXECUTED_SOURCE = Path(__file__).read_bytes()
FALSE_CLAIMS = ('historical_qualification_transferred', 'whole_cold_qualified',
                'whole_release_qualified', 'whole_native_delivery_qualified',
                'whole_program_retirement', 'native_execution_claimed')


def require(value, message):
    if not value:
        raise ValueError('current continuation source: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete profile declaration required')
    return result


def dump(node):
    return ast.dump(node, include_attributes=False)


def _statements(tree, before, after, count):
    before, after = ast.parse(before).body, ast.parse(after).body
    require(before and after, 'complete nonempty statement selections required')
    matches = []
    for owner in ast.walk(tree):
        for _, values in ast.iter_fields(owner):
            if type(values) is list:
                for index, node in enumerate(values):
                    if isinstance(node, ast.stmt) and dump(node) == dump(before[0]):
                        require([dump(item) for item in values[index:index + len(before)]]
                                == [dump(item) for item in before],
                                'whole selected statement sequence differs')
                        matches.append((values, index))
    require(len(matches) == count, 'complete statement selection count differs')
    for values, index in reversed(matches):
        values[index:index + len(before)] = deepcopy(after)


def _expression(tree, before, after, count):
    before, after = (ast.parse(value, mode='eval').body for value in (before, after))

    class Select(ast.NodeTransformer):
        matched = 0

        def generic_visit(self, node):
            if dump(node) == dump(before):
                self.matched += 1
                return deepcopy(after)
            return super().generic_visit(node)

    selected = Select()
    selected.visit(tree)
    require(selected.matched == count, 'complete expression selection count differs')


def ast_transform(tree, edits, *, reverse=False):
    selected = deepcopy(tree)
    left, right = ('after', 'before') if reverse else ('before', 'after')
    for edit in reversed(edits) if reverse else edits:
        require(set(edit) == {'kind', 'before', 'after', 'count'} and edit['count'] == 1,
                'one explicitly typed source selection required')
        require(edit['kind'] in ('statements', 'expression'), 'unknown AST selection')
        function = _statements if edit['kind'] == 'statements' else _expression
        function(selected, edit[left], edit[right], edit['count'])
    return ast.fix_missing_locations(selected)


def _bytes(raw, row, *, reverse=False):
    left, right = ('after', 'before') if reverse else ('before', 'after')
    require(pin(raw) == row[left], 'complete source endpoint differs')
    result = raw
    for edit in reversed(row['byte_edits']) if reverse else row['byte_edits']:
        require(set(edit) == {'before', 'after', 'count'} and edit['count'] == 1,
                'one complete byte selection required')
        old, new = edit[left].encode(), edit[right].encode()
        require(old and new and result.count(old) == edit['count'],
                'complete byte selection count differs')
        result = result.replace(old, new)
    require(pin(result) == row[right], 'whole transformed source differs')
    return result


def checked_relation(path, row):
    require(path in PATHS and row['path'] == path, 'unregistered complete source domain')
    before, after = row['before_source'].encode(), row['after_source'].encode()
    require(pin(before) == row['before'] and pin(after) == row['after']
        and sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest()
            == row['git_before_blob'], 'complete retained source differs')
    require(_bytes(before, row) == after and _bytes(after, row, reverse=True) == before,
            'complete byte inverse or forward replay differs')
    old, new = ast.parse(before), ast.parse(after)
    require(dump(ast_transform(old, row['ast_edits'])) == dump(new)
        and dump(ast_transform(new, row['ast_edits'], reverse=True)) == dump(old),
        'whole original AST inverse or forward replay differs')
    assertions = lambda tree: [dump(node) for node in ast.walk(tree)
        if isinstance(node, ast.Assert) or (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and node.func.attr.startswith('assert'))]
    tests = lambda tree: [node.name for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')]
    require(assertions(old) == assertions(new) and tests(old) == tests(new) == row['test_methods'],
            'an original assertion or test method changed')
    require(pin(dump(old).encode()) == row['before_ast']
        and pin(dump(new).encode()) == row['after_ast'], 'complete AST identity differs')
    return before, after


def load_profile(root=ROOT):
    root = Path(root)
    require(root.absolute() == ROOT == root.resolve(strict=True),
            'complete executing physical source checkout required')
    own = compiler._read(root / SELF)[0]
    require(own == EXECUTED_SOURCE and PROFILE_PIN is not None,
            'source reader changed or has no explicit frozen profile')
    compiler._verify_module(sys.modules[__name__], own)
    raw = compiler._read(root / PROFILE)[0]
    require(pin(raw) == PROFILE_PIN, 'complete explicit source profile differs')
    profile = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(profile) == raw
        and profile['schema'] == 'hepta.hia.current-continuation-shared-source.v1'
        and profile['profile'] == PROFILE_NAME and profile['base_commit'] == BASE
        and profile['reader_template'] == pin(template(own))
        and set(profile['relations']) == set(PATHS)
        and profile['source_binding_only'] is True
        and profile['original_release_identity_count'] == 61
        and profile['original_release_test_methods'] == 8
        and profile['metadata_binding_module'] == 'tools.hia_current_public_proof_binding'
        and all(profile[key] is False for key in FALSE_CLAIMS),
        'complete source profile, original controls or qualification scope differs')
    for path, row in profile['relations'].items():
        checked_relation(path, row)
    return profile


def predecessor(path, raw, *, profile=None):
    profile = load_profile() if profile is None else profile
    require(path in PATHS, 'unregistered complete source domain')
    row = profile['relations'][path]
    before, after = checked_relation(path, row)
    require(raw == after and _bytes(raw, row, reverse=True) == before,
            'complete current source differs')
    return before


def verify(root=ROOT):
    profile = load_profile(root)
    captured = {name: compiler._read(ROOT / name) for name in (SELF, PROFILE, *PATHS)}
    for path in PATHS:
        predecessor(path, captured[path][0], profile=profile)
    require(all(compiler._read(ROOT / name) == row for name, row in captured.items()),
            'complete input changed during source verification')
    return {'schema': 'hepta.hia.current-continuation-shared-source-check.v1',
        'profile': PROFILE_NAME, 'source_paths': len(PATHS),
        'complete_byte_and_ast_inverses_verified': True,
        'original_assertions_and_test_methods_preserved': True,
        'original_release_identity_count': 61, 'source_binding_only': True,
        **{name: False for name in FALSE_CLAIMS}}


if __name__ == '__main__':
    from tools import hia_current_continuation_shared_source as executing
    print(json.dumps(executing.verify(), sort_keys=True))
