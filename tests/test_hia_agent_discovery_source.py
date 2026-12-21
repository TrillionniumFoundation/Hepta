"""Independent test-side readers for the bounded Discovery data ABI.

These readers only inspect immutable bytes. They do not execute generated HIA.
The production author and the native loader do not import this module.
"""
import struct
import unittest

from hepta.hia_agent_discovery_native import (
    DISCOVERY_RESOURCE_NAMES, MACRO_PROFILE_ROLE, PROFILE_NAMES, WORKSPACE_BYTES,
)
from hepta.hia_agent_macro_discovery import macro_policy_guidance
from hepta.hia_agent_service import HIAAgentService, _manifest_document, _profile_documents
from hepta.hia_agent_store import wire
from hepta.hia_opcodes import opcode_catalog
from hepta.hia_schema import PRIMITIVE_PROFILES, schema_registry
from tools import generate_hia_agent_discovery as author


def decode_recipe_table(table, recipe_count):
    """Return complete recipe bytes and piece counts after checking all extents."""
    header_bytes = 4 + 12 * recipe_count
    if len(table) < header_bytes:
        raise AssertionError('recipe header is truncated')
    data_base = struct.unpack_from('<I', table, 0)[0]
    if not header_bytes <= data_base <= len(table):
        raise AssertionError('recipe data base is outside the table')
    results = []
    counts = []
    for index in range(recipe_count):
        relative, count, size = struct.unpack_from('<III', table, 4 + 12 * index)
        entry = header_bytes + relative
        if not count or not size or entry > data_base or count * 8 > data_base - entry:
            raise AssertionError('recipe entries are outside the header')
        output = bytearray()
        for part in range(count):
            offset, width = struct.unpack_from('<II', table, entry + part * 8)
            if offset > len(table) - data_base or width > len(table) - data_base - offset:
                raise AssertionError('recipe piece is outside the data pool')
            if width > size - len(output):
                raise AssertionError('recipe piece exceeds the declared output')
            output.extend(table[data_base + offset:data_base + offset + width])
        if len(output) != size:
            raise AssertionError('recipe output extent differs')
        results.append(bytes(output))
        counts.append(count)
    return results, counts


def decode_seed(seed, table_size):
    """Interpret literal and overlapping u16-distance copies without the author."""
    result = bytearray()
    cursor = 0
    while cursor < len(seed):
        tag = seed[cursor]
        cursor += 1
        if tag < 128:
            count = tag + 1
            if count > len(seed) - cursor or count > table_size - len(result):
                raise AssertionError('literal exceeds its declared source or destination')
            result.extend(seed[cursor:cursor + count])
            cursor += count
        else:
            count = (tag & 127) + 3
            if len(seed) - cursor < 2 or count > table_size - len(result):
                raise AssertionError('copy exceeds its declared source or destination')
            distance = int.from_bytes(seed[cursor:cursor + 2], 'little')
            cursor += 2
            if distance == 0 or distance > len(result):
                raise AssertionError('copy distance is outside prior output')
            for _ in range(count):
                result.append(result[-distance])
    if cursor != len(seed) or len(result) != table_size:
        raise AssertionError('decoded seed extent differs')
    return bytes(result)


def render_profile_template(template, fields):
    """Expand only the seven stable ABI markers; preserve every literal byte."""
    if len(fields) != 7:
        raise AssertionError('Discovery profiles have seven variable fields')
    result = bytearray()
    cursor = 0
    while cursor < len(template):
        unit = template[cursor]
        cursor += 1
        if unit != 0:
            result.append(unit)
            continue
        if cursor >= len(template):
            raise AssertionError('profile marker is truncated')
        marker = template[cursor]
        cursor += 1
        if not 1 <= marker <= len(fields):
            raise AssertionError('profile marker is outside the fixed field table')
        field = fields[marker - 1]
        if not field:
            raise AssertionError('referenced profile field is empty')
        result.extend(field)
    return bytes(result)


class DiscoverySourceContractTests(unittest.TestCase):
    """Check author data against its host definitions without a native target.

    The seven profile definitions are the bounded native Discovery definitions.
    These tests do not qualify every profile of the public HIAAgentService.
    """

    @classmethod
    def setUpClass(cls):
        cls.table, cls.seed = author.discovery_table()
        cls.recipe_count = (
            len(PRIMITIVE_PROFILES) + 1 + MACRO_PROFILE_ROLE + len(DISCOVERY_RESOURCE_NAMES)
        )
        cls.bodies, cls.piece_counts = decode_recipe_table(cls.table, cls.recipe_count)

    def test_fixed_workspace_and_seed_preserve_the_complete_table(self):
        self.assertEqual(WORKSPACE_BYTES, 72 * 1024)
        self.assertEqual(self.recipe_count, 26)
        self.assertLessEqual(len(self.table) + len(self.seed), WORKSPACE_BYTES)
        self.assertEqual(decode_seed(self.seed, len(self.table)), self.table)

    def test_catalogs_registry_and_resources_equal_current_host_wire(self):
        catalogs = [opcode_catalog(schema) for schema in PRIMITIVE_PROFILES]
        names = [*PRIMITIVE_PROFILES, 'schema_registry']
        documents = [*catalogs, schema_registry()]
        for index, (name, document) in enumerate(zip(names, documents)):
            with self.subTest(recipe=name):
                self.assertEqual(self.bodies[index], wire(document))
                self.assertLessEqual(len(self.bodies[index]), 65536)
        resources = HIAAgentService._reference_resource_documents()
        self.assertEqual(tuple(resources), DISCOVERY_RESOURCE_NAMES)
        offset = len(documents) + MACRO_PROFILE_ROLE
        for index, (name, document) in enumerate(resources.items(), offset):
            with self.subTest(recipe=name):
                self.assertEqual(self.bodies[index], wire(document))
                self.assertLessEqual(len(self.bodies[index]), 65536)

    def test_single_piece_profiles_preserve_variable_fields_and_complete_wire(self):
        profile_offset = len(PRIMITIVE_PROFILES) + 1
        self.assertEqual(MACRO_PROFILE_ROLE, len(PROFILE_NAMES) + 2)
        self.assertEqual(
            self.piece_counts[profile_offset:profile_offset + MACRO_PROFILE_ROLE],
            [1] * MACRO_PROFILE_ROLE,
        )
        variants = (
            ({}, 0, {}, {}, {}),
            (
                {'worker': 'short', 'unicode': '\u6d4b\u8bd5', 'escaped': 'line\nquote"\\\x00'},
                (1 << 64) - 1,
                {'compiler': 'compiler/variable-width', 'target': 'target/short'},
                {'backend': {'id': 'profile-artifact', 'size': 129}},
                {'tool_catalog': {'sha256': 'e' * 64, 'name': 'catalog'}},
            ),
        )
        catalog_digest = '1' * 64
        roots_digest = '2' * 64
        for variant, (identities, root_count, profiles, artifacts, resources) in enumerate(variants):
            documents = _profile_documents(identities, catalog_digest, root_count, roots_digest)
            self.assertEqual(tuple(documents), PROFILE_NAMES)
            documents['manifest'] = _manifest_document(
                identities, catalog_digest, profiles, artifacts, resources
            )
            documents['macro_policy'] = macro_policy_guidance(identities)
            fields = (
                wire(identities), catalog_digest.encode('ascii'), wire(root_count),
                roots_digest.encode('ascii'), wire(profiles), wire(artifacts), wire(resources),
            )
            for index, (name, document) in enumerate(documents.items(), profile_offset):
                with self.subTest(variant=variant, profile=name):
                    actual = render_profile_template(self.bodies[index], fields)
                    self.assertEqual(actual, wire(document))
                    self.assertLessEqual(len(actual), 65536)


if __name__ == '__main__':
    unittest.main()
