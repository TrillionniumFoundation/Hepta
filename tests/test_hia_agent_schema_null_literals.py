"""Compare generated HIA null/boolean/string decisions with complete schemas."""
from hashlib import sha256
import json
import struct
import unittest

from jsonschema import Draft202012Validator

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_agent_contract import validate
from hepta.hia_agent_store import AgentRejected
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_agent_schema import Catalog, document


LITERALS = (
    {'const': None}, {'enum': [None]}, {'enum': [None, False, 'alpha']},
    {'enum': [None, True, 'alpha']}, {'enum': [False, True]},
    {'type': 'null', 'enum': [None, 'alpha']},
    {'type': 'string', 'enum': [None, 'alpha']},
    {'type': 'boolean', 'enum': [None, True]},
    {'const': False}, {'const': True}, {'const': 'alpha'},
    {'enum': ['alpha', 'beta']}, {'type': 'string', 'const': None},
    {'oneOf': [{'const': None}, {'enum': [None, False]}]},
)
VALUES = (None, False, True, 0, 1, 0.0, 1.0, '', 'null', 'false', 'alpha',
          'beta', [], {}, [None], {'value': None})
UNIQUE = {'type': 'array', 'items': {'enum': [None, False, True, 'alpha', 'beta']},
          'uniqueItems': True, 'maxItems': 8}
OPTIONAL = {'type': 'object', 'properties': {'value': {'const': None}},
            'additionalProperties': False}
REQUIRED = {**OPTIONAL, 'required': ['value']}
SCHEMAS = (*LITERALS, UNIQUE, OPTIONAL, REQUIRED)
CATALOG = json.dumps({'tools': [{'name': 'literal_' + str(index), 'inputSchema': schema}
                              for index, schema in enumerate(SCHEMAS)]},
                     separators=(',', ':'), sort_keys=True).encode()


def semantic_cases():
    cases = [(role, value) for role in range(1, len(LITERALS) + 1) for value in VALUES]
    role = len(LITERALS) + 1
    arrays = ([], [None], [False], [True], [None, False, True, 'alpha', 'beta'],
              [None, None], [False, False], [True, True], ['alpha', 'alpha'],
              [None, False], [False, True], [None, 0], [False, 0], [True, 1],
              [None, 'null'], [None, False, 'alpha', None], [[], None], [{}, False])
    cases.extend((role, value) for value in arrays)
    for role in (len(LITERALS) + 2, len(LITERALS) + 3):
        cases.extend((role, value) for value in ({}, {'value': None}, {'value': False},
                     {'value': 0}, {'value': ''}, {'value': 'null'}, {'other': None}, None))
    return cases


def observed(checked, raw, digest, role):
    arena_size, parser_size = arena_sizes(len(raw), 262144, 128)
    arena = bytearray(max(128, arena_size) + 8192)
    struct.pack_into('<Q64s', arena, 0, role, digest.encode('ascii'))
    owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(parser_size)), _Owner(-3, arena))
    machine = _Machine(checked, 10000000, 16 << 20, None, 128)
    result = machine.invoke(checked.as_dict()['functions'][0], [
        _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
    if bytes(owners[0].data) != raw:
        raise AssertionError('schema execution changed the complete input')
    return result


class AgentSchemaNullLiteralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program(render_assembly(document(CATALOG)).encode())
        cls.catalog_digest = sha256(CATALOG).hexdigest()

    def test_complete_literal_schemas_match_both_reference_oracles(self):
        for role, value in semantic_cases():
            schema = SCHEMAS[role - 1]
            with self.subTest(role=role, value=value):
                expected = Draft202012Validator(schema).is_valid(value)
                try:
                    validate(value, schema)
                except AgentRejected:
                    hosted = False
                else:
                    hosted = True
                self.assertEqual(hosted, expected)
                raw = json.dumps(value, separators=(',', ':'), sort_keys=True).encode()
                result = observed(self.checked, raw, self.catalog_digest, role)
                self.assertIn(result, (0, 1))
                self.assertEqual(result == 0, expected)

    def test_standalone_null_rules_need_no_string_symbol_or_property_table(self):
        for schema in ({'const': None}, {'enum': [None]}, {'enum': [None, False, True]}):
            raw_catalog = json.dumps({'tools': [{'name': 'null_only', 'inputSchema': schema}]}).encode()
            checked = assemble_program(render_assembly(document(raw_catalog)).encode())
            digest = sha256(raw_catalog).hexdigest()
            for value in (None, False, True, 0, 1, '', 'null', [], {}):
                with self.subTest(schema=schema, value=value):
                    expected = Draft202012Validator(schema).is_valid(value)
                    raw = json.dumps(value).encode()
                    self.assertEqual(observed(checked, raw, digest, 1) == 0, expected)

    def test_catalog_authentication_and_role_refusals_remain_distinct(self):
        for digest, role in (('0' * 64, 1), (self.catalog_digest, 0),
                             (self.catalog_digest, len(SCHEMAS) + 1)):
            with self.subTest(digest=digest, role=role):
                self.assertEqual(observed(self.checked, b'null', digest, role), 4294967293)

    def test_unsupported_literals_and_overlapping_constraints_fail_explicitly(self):
        unsupported = ({'const': []}, {'const': {}}, {'enum': [None, 0]},
                       {'enum': [None, 0.0]}, {'enum': [None, []]}, {'enum': [None, {}]},
                       {'type': None, 'const': None}, {'type': False, 'const': False},
                       {'properties': {'value': {'type': None, 'const': 'alpha'}}})
        for schema in unsupported:
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                Catalog().add(schema)
        for value in (None, False, True, 'alpha'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'overlapping catalog literals'):
                Catalog().add({'const': value, 'enum': [None, False, True, 'alpha']})


if __name__ == '__main__':
    unittest.main()
