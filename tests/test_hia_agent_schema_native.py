"""Check native Agent schemas and discovery against the existing service behavior."""
from __future__ import annotations

import argparse
import ctypes
import json
from hashlib import sha256
import mmap
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import VERSION, catalog, validate
from hepta import hia_agent_describe_answer_native as describe_answer
from hepta import hia_agent_discovery_native as discovery
from hepta import hia_agent_inspection_native as inspection
from hepta.hia_agent_schema_native import SELECTOR, SOURCE, installed_agent_schema
from hepta import hia_agent_payload_schema_native as payloads
from hepta import hia_agent_plan_schema_native as plans
from hepta import hia_agent_response_schema_native as responses
from hepta import hia_agent_verify_response_schema_native as proofs
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected


PREVIOUS_CATALOG_SHA256 = 'faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74'
PREVIOUS_ROLLBACK_CATALOG_SHA256 = 'b6b8054ce46ae9ceac260e99a3d1beaf5d6c9343bc4c6e5d96281eedd3c3edfd'


def catalog_transitive_outputs():
    from importlib import import_module
    BOOT = "examples/hia_bootstrap/"
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_artifact_publication import document
    from tools.generate_hia_mcp_service import document as service_document

    result = {}

    def put(path, value):
        if path in result:
            raise ValueError("duplicate generated output: " + path)
        result[path] = value.encode("utf-8") if isinstance(value, str) else value

    def assembly(name, program):
        put(BOOT + name + ".hepta", render_assembly(program))

    # Ten ordinary MCP/configuration outputs.
    for producer, name in (
        ("generate_hia_mcp_catalog", "mcp_catalog_wire"),
        ("generate_hia_mcp_connection", "mcp_connection"),
        ("generate_hia_mcp_negotiation", "mcp_negotiation"),
        ("generate_hia_mcp_service_session", "mcp_service_session"),
        ("generate_hia_mcp_terminal", "mcp_terminal_admission"),
        ("generate_hia_mcp_sdk_request", "mcp_sdk_request"),
        ("generate_hia_mcp_http_metadata", "mcp_http_metadata"),
    ):
        module = import_module("tools." + producer)
        put(BOOT + name + ".hepta", module.render())

    from tools import generate_hia_mcp_service_dispatch as dispatch
    from tools import generate_hia_mcp_http as http
    from tools import generate_hia_worker_config_json as config
    assembly("mcp_service_dispatch",
             service_document(dispatch.source(), "mcp_service_dispatch"))
    assembly("mcp_http_dispatch",
             service_document(http.component_source("dispatch"), "mcp_http_dispatch"))
    assembly("worker_config_json",
             config.document(config.source_program(), "worker_config_json"))

    # Ten versioned HIA roles plus their separate extension JSON.
    from tools import generate_hia_mcp_job_control_v1 as jobs
    for path, raw in jobs.outputs().items():
        put(path, raw)

    # Nine resource/discovery/installation wrappers.
    for producer, function, name, options in (
        ("generate_hia_discovery_bootstrap_plan", "source_program",
         "discovery_bootstrap_plan", {}),
        ("generate_hia_discovery_bootstrap_assemble", "source_program",
         "discovery_bootstrap_assemble", {}),
        ("generate_hia_readonly_worker_capsule", "source_program",
         "worker_readonly_capsule", {}),
        ("generate_hia_readonly_worker_capsule", "source_program",
         "worker_native_capsule", {"artifact": True}),
        ("generate_hia_worker_bootstrap_flow", "program", "worker_bootstrap_flow", {}),
        ("generate_hia_controller_install", "policy_source", "controller_install", {}),
        ("generate_hia_controller_install", "policy_source", "controller_probe",
         {"stage": True}),
        ("generate_hia_release_owner", "policy_source", "release_owner", {}),
        ("generate_hia_release_owner", "policy_source", "release_dag", {"stage": True}),
    ):
        module = import_module("tools." + producer)
        assembly(name, module.document(getattr(module, function)(**options), name))

    # Twenty-three Journal transports, flows, observations, and records.
    from tools import generate_hia_agent_journal_transport as transport
    from tools import generate_hia_worker_artifact_journal as artifact
    from tools import generate_hia_worker_inspection_journal as inspection
    from tools import generate_hia_worker_candidate_journal as candidate
    from tools import generate_hia_worker_adopt_journal as adopt
    from tools import generate_hia_worker_emit_journal as emit
    from tools import generate_hia_worker_evaluate_journal as evaluate
    from tools import generate_hia_worker_verify_journal as verify
    from tools import generate_hia_worker_rollback_journal as rollback
    from tools.generate_hia_agent_journal import TOOLS
    from tools.generate_hia_worker_journal_observation import source_program as observation
    from tools.generate_hia_worker_journal_records import source_program as records

    assembly("agent_journal_transport",
             transport.document(transport.transport_program(), "agent_journal_transport"))
    assembly("worker_artifact_journal",
             document(artifact.source_program(), "artifact_journal"))
    for name, producer in inspection.SOURCES.items():
        assembly(name, document(producer(), name))

    for label, tool, ordinal, plan, outcome, inline, errors in (
        ("candidate", candidate.TOOL, TOOLS.index(candidate.TOOL.decode("ascii")) + 1,
         3, b"HIACND01", False, ()),
        ("adopt", adopt.TOOL.encode("ascii"), TOOLS.index(adopt.TOOL) + 1,
         2, b"HIAIND01", True, adopt.ERRORS),
        ("emit", emit.TOOL.encode("ascii"), TOOLS.index(emit.TOOL) + 1,
         2, b"HIAIND01", False, emit.ERRORS),
        ("evaluate", evaluate.TOOL.encode("ascii"), TOOLS.index(evaluate.TOOL) + 1,
         2, b"HIAIND01", False, evaluate.ERRORS),
        ("rollback", rollback.TOOL, 11, 1, b"HIAIND01", True, ()),
    ):
        sources = {
            "worker_" + label + "_journal":
                inspection.context_bound_flow(tool, ordinal, plan, outcome,
                    inline_transaction=inline, extra_errors=errors),
            "worker_" + label + "_journal_observation": observation(tool),
            "worker_" + label + "_journal_records": records(tool),
        }
        for name, code in sources.items():
            assembly(name, document(code, name))
    for name, program in verify.sources().items():
        assembly(name, program)
    if len(result) != 53:
        raise ValueError("additional producer inventory changed")
    if not all(type(raw) is bytes for raw in result.values()):
        raise TypeError("generated output must have exact byte representation")
    return result


class AgentSchemaSourceTests(unittest.TestCase):
    def test_generated_source_matches_catalog(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_schema import document
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))
        self.assertEqual(responses.SOURCE.read_text(), render_assembly(document(profile='response')))
        self.assertEqual(proofs.SOURCE.read_text(), render_assembly(document(profile='verify')))
        self.assertEqual(payloads.SOURCE.read_text(), render_assembly(document(profile='payload')))
        self.assertEqual(plans.SOURCE.read_text(), render_assembly(document(profile='plan')))
        from tools.generate_hia_sqlite_store import document as rollback_document
        self.assertEqual(SOURCE.with_name('sqlite_rollback_policy.hepta').read_text(),
                         render_assembly(rollback_document('policy')))
        from tools.generate_hia_agent_journal import document as journal_document
        self.assertEqual(SOURCE.with_name('agent_journal.hepta').read_text(),
                         render_assembly(journal_document()))
        from tools.generate_hia_mcp_service import document as service_document
        from tools.generate_hia_mcp_service_bootstrap import source as service_source
        from tools.generate_hia_mcp_http import component_source
        self.assertEqual(SOURCE.with_name('mcp_service_bootstrap.hepta').read_text(),
                         render_assembly(service_document(service_source(), 'mcp_service_bootstrap')))
        self.assertEqual(SOURCE.with_name('mcp_http_controller_bootstrap.hepta').read_text(),
                         render_assembly(service_document(component_source('bootstrap'),
                                                          'mcp_http_bootstrap')))
        from tools.generate_hia_mcp_input_diagnostic import source_program as mcp_diagnostic_source
        self.assertEqual(SOURCE.with_name('mcp_input_diagnostic.hepta').read_text(),
                         render_assembly(service_document(mcp_diagnostic_source(),
                                                          'mcp_input_diagnostic')))
        from tools.generate_hia_worker_artifact_diagnostic import (
            document as diagnostic_document, diagnostic_document as payload_diagnostic)
        tools = (
            ('hia_artifact', 'worker_artifact_diagnostic'),
            ('hia_context', 'worker_context_diagnostic'),
            ('hia_inspect', 'worker_inspection_diagnostic'),
            ('hia_candidate', 'worker_candidate_diagnostic'),
            ('hia_emit', 'worker_emit_diagnostic'),
            ('hia_evaluate', 'worker_evaluate_diagnostic'),
            ('hia_adopt', 'worker_adopt_diagnostic'),
            ('hia_rollback', 'worker_rollback_diagnostic'),
        )
        for tool, module in tools:
            with self.subTest(catalog_diagnostic=module):
                self.assertEqual(SOURCE.with_name(module + '.hepta').read_text(),
                                 render_assembly(diagnostic_document(tool, module=module)))
        from hepta.hia_agent_contract import COST_POLICY_SCHEMA
        self.assertEqual(SOURCE.with_name('worker_context_cost_diagnostic.hepta').read_text(),
                         render_assembly(payload_diagnostic(
                             COST_POLICY_SCHEMA, module='worker_context_cost_diagnostic',
                             label='cost_policy')))
        from tools.generate_hia_mcp_request import render as request_source
        self.assertEqual(SOURCE.with_name('mcp_request_route.hepta').read_text(), request_source())

    def test_current_candidate_formats_are_admitted_by_generated_core(self):
        import struct
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_agent_store import wire
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_program_runtime import _Machine, _Owner, _View

        document, pin = catalog()
        role, tool = next((role, tool) for role, tool in enumerate(document['tools'], 1)
                          if tool['name'] == 'hia_candidate')
        checked = assemble_program(SOURCE.read_bytes())
        source = {'id': 'fixture:artifact', 'sha256': 'a' * 64,
                  'uri': 'hia://artifacts/fixture-artifact'}
        for source_format in ('core-json', 'hia-asm.v1', 'typed-workspace-json.v3',
                              'typed-workspace-json.v6'):
            with self.subTest(source_format=source_format):
                arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                             'context': {'id': 'fixture:context', 'sha256': 'c' * 64},
                             'change': {'kind': 'import', 'format': source_format,
                                        'source': source}}
                validate(arguments, tool['inputSchema'])
                raw = wire(arguments)
                arena_size, parser_size = arena_sizes(len(raw), 262144, 128)
                arena = bytearray(max(128, arena_size) + 8192)
                struct.pack_into('<Q64s', arena, 0, role, pin.encode('ascii'))
                owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(parser_size)),
                          _Owner(-3, arena))
                machine = _Machine(checked, 10000000, 16 << 20, None, 128)
                result = machine.invoke(checked.as_dict()['functions'][0], [
                    _View(owners[0], False), _View(owners[1], True),
                    _View(owners[2], True)])[0]
                self.assertEqual(result, 0)
                self.assertEqual(bytes(owners[0].data), raw)


    def test_transitive_catalog_derived_sources_match(self):
        root = Path(__file__).resolve().parents[1]
        for relative, expected in catalog_transitive_outputs().items():
            with self.subTest(source=relative):
                self.assertEqual((root / relative).read_bytes(), expected)

    def test_generated_discovery_matches_current_opcodes(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_discovery import answer_source, document, source_program
        self.assertEqual(discovery.SOURCE.read_text(),
                         render_assembly(document(source_program(), 'agent_discovery')))
        self.assertEqual(describe_answer.SOURCE.read_text(),
                         render_assembly(document(answer_source(), 'agent_describe_answer')))


    def test_generated_inspection_matches_current_core_renderer(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_inspection import document, source_program
        self.assertEqual(inspection.SOURCE.read_text(),
                         render_assembly(document(source_program(), 'agent_inspection')))


    _NULL_LITERAL_BEFORE = "            values = [schema['const']] if 'const' in schema else schema['enum']\n            symbols = [self.symbol(self.symbols, text) for text in values]\n            if kind != 'string':\n                reject('get(w, node) != 4')\n            add('value = value_symbol(w, get(w, node + 24), get(w, node + 32))')\n            reject(' and '.join(f'value != {n}' for n in symbols))"
    _NULL_LITERAL_AFTER = "            if 'const' in schema and schema['const'] is None:\n                reject('get(w, node) != 0')\n            else:\n                values = [schema['const']] if 'const' in schema else schema['enum']\n                symbols = [self.symbol(self.symbols, text) for text in values]\n                if kind != 'string':\n                    reject('get(w, node) != 4')\n                add('value = value_symbol(w, get(w, node + 24), get(w, node + 32))')\n                reject(' and '.join(f'value != {n}' for n in symbols))"

    def _null_literal_original_author(self):
        """Load only the exact predecessor reconstructed from this one reviewed hunk."""
        from types import SimpleNamespace
        from tools import generate_hia_agent_schema as author
        raw = Path(author.__file__).read_bytes()
        old, new = self._NULL_LITERAL_BEFORE.encode(), self._NULL_LITERAL_AFTER.encode()
        self.assertEqual(raw.count(new), 1)
        baseline = self._sharing_original_author().__baseline_source__
        self.assertEqual(sha256(baseline.replace(new, old, 1)).hexdigest(),
                         'fe657a20878e981dd00face95a2b2b9be613954f9374889d3a8d1dabd68318eb')
        original = raw.replace(new, old, 1)
        self.assertEqual(sha256(original).hexdigest(),
                         'c5041cceff132ae8254ff36b2e2255468cd179de5ceabcdc9c6570a267fcbf0e')
        self.assertEqual(original.replace(old, new, 1), raw)
        namespace = {'__name__': '_hia_agent_schema_fixed_const_null_baseline',
                     '__file__': author.__file__}
        exec(compile(original, author.__file__, 'exec'), namespace)
        return SimpleNamespace(**namespace)

    @staticmethod
    def _null_literal_schema(value_schema):
        return {'type': 'object',
                'properties': {'tag': {'const': 'null-literal-control'},
                               'value': value_schema},
                'required': ['tag', 'value'], 'additionalProperties': False}

    def _null_literal_program(self, schema, author=None):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        if author is None:
            from tools import generate_hia_agent_schema as author
        raw = json.dumps({'tools': [{'name': 'literal_control', 'inputSchema': schema}]},
                         sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        document = author.document(raw)
        assembly = render_assembly(document).encode()
        return assemble_program(assembly), sha256(raw).hexdigest(), assembly

    def _null_literal_invoke(self, checked, pin, value):
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'),
                         allow_nan=False).encode()
        arena_size, parser_size = arena_sizes(len(raw), 262144, 128)
        arena = bytearray(max(128, arena_size) + 8192)
        struct.pack_into('<Q64s', arena, 0, 1, pin.encode('ascii'))
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(parser_size)),
                  _Owner(-3, arena))
        machine = _Machine(checked, 10000000, 16 << 20, None, 128)
        result = machine.invoke(checked.as_dict()['functions'][0], [
            _View(owners[0], False), _View(owners[1], True),
            _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), raw)
        self.assertIn(result, (0, 1))
        return result

    @staticmethod
    def _null_literal_values():
        return (None, False, True, 0, 1, -1, 0.0, 1.5, '', 'null', 'allowed',
                [], [None], {}, {'value': None})

    def test_null_literal_actual_core_vm_accepts_only_json_null(self):
        from jsonschema import Draft202012Validator
        schema = self._null_literal_schema({'const': None})
        checked, pin, _ = self._null_literal_program(schema)
        cases = [{'tag': 'null-literal-control', 'value': value}
                 for value in self._null_literal_values()]
        cases += [None, [], {}, {'tag': 'null-literal-control'}, {'value': None},
                  {'tag': 'changed', 'value': None},
                  {'tag': 'null-literal-control', 'value': None, 'extra': None}]
        rows = []
        for value in cases:
            expected = Draft202012Validator(schema).is_valid(value)
            with self.subTest(value=value):
                result = self._null_literal_invoke(checked, pin, value)
                self.assertEqual(result == 0, expected)
            rows.append({'value': value, 'expected': expected, 'result': result})
        self.assertEqual(sum(row['expected'] for row in rows), 1)
        print(json.dumps({'const_null_core_vm': rows}, sort_keys=True))

    def test_null_literal_type_and_combinator_intersections_match_actual_vm(self):
        from jsonschema import Draft202012Validator
        shapes = (
            {'type': 'null', 'const': None},
            {'type': 'string', 'const': None},
            {'anyOf': [{'const': None}, {'const': 'allowed'}]},
            {'oneOf': [{'const': None}, {'type': 'null'}]},
            {'allOf': [{'const': None}, {'not': {'const': 'forbidden'}}]},
            {'if': {'const': None}, 'then': {'type': 'null'},
             'else': {'const': 'allowed'}},
        )
        rows = []
        for number, shape in enumerate(shapes):
            schema = self._null_literal_schema(shape)
            checked, pin, _ = self._null_literal_program(schema)
            for value in self._null_literal_values():
                body = {'tag': 'null-literal-control', 'value': value}
                expected = Draft202012Validator(schema).is_valid(body)
                with self.subTest(shape=shape, value=value):
                    result = self._null_literal_invoke(checked, pin, body)
                    self.assertEqual(result == 0, expected)
                rows.append({'shape': number, 'value': value,
                             'expected': expected, 'result': result})
        self.assertEqual(len(rows), 90)
        print(json.dumps({'const_null_intersection_core_vm': rows}, sort_keys=True))

    def test_null_literal_bool_and_string_paths_keep_original_bytes_and_vm_results(self):
        from jsonschema import Draft202012Validator
        original = self._null_literal_original_author()
        rows = []
        for constant in (False, True, 'null'):
            schema = self._null_literal_schema({'const': constant})
            checked, pin, actual = self._null_literal_program(schema)
            _, old_pin, baseline = self._null_literal_program(schema, original)
            self.assertEqual((pin, actual), (old_pin, baseline))
            for value in self._null_literal_values():
                body = {'tag': 'null-literal-control', 'value': value}
                expected = Draft202012Validator(schema).is_valid(body)
                with self.subTest(constant=constant, value=value):
                    result = self._null_literal_invoke(checked, pin, body)
                    self.assertEqual(result == 0, expected)
                rows.append({'constant': constant, 'value': value,
                             'expected': expected, 'result': result})
        self.assertEqual(len(rows), 45)
        print(json.dumps({'retained_const_core_vm': rows}, sort_keys=True))

    def test_null_literal_does_not_admit_mixed_enums_or_other_unsupported_literals(self):
        from tools import generate_hia_agent_schema as author
        original = self._null_literal_original_author()
        refused = (
            {'enum': [None]}, {'enum': ['allowed', None]},
            {'enum': [False]}, {'enum': ['allowed', 0]},
            {'const': None, 'enum': [None]},
            {'const': None, 'enum': ['allowed']},
            {'const': 0}, {'const': 1}, {'const': 1.0}, {'const': []},
            {'const': {}}, {'const': ''}, {'const': 'café'},
            {'const': None, 'unknown_schema_keyword': True},
        )
        for schema in refused:
            with self.subTest(schema=schema):
                with self.assertRaises(ValueError) as previous:
                    original.Catalog().add(schema)
                with self.assertRaises(ValueError) as current:
                    author.Catalog().add(schema)
                self.assertEqual(str(current.exception), str(previous.exception))

    def test_null_literal_current_catalog_locations_are_exact_and_closed(self):
        from hepta.hia_agent_contract_profile import installed_contract_profile
        from tools import generate_hia_agent_schema as author
        raw = author.CATALOG.read_bytes()
        profile = installed_contract_profile()
        expected_sha = {
            'native-c703-v1': '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68',
            'agent-extended-v1': 'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29',
        }
        self.assertIn(profile, expected_sha)
        self.assertEqual(sha256(raw).hexdigest(), expected_sha[profile])
        paths = []
        def visit(value, path):
            if type(value) is dict:
                if 'const' in value and value['const'] is None:
                    paths.append(path + '/const')
                for key, child in value.items():
                    visit(child, path + '/' + key)
            elif type(value) is list:
                for index, child in enumerate(value):
                    visit(child, path + '/' + str(index))
        visit(json.loads(raw), '')
        base = '/tools/6/outputSchema/properties/result/allOf/0/'
        expected = sorted(
            base + branch + '/properties/subject/properties/' + field + '/const'
            for branch in ('then/properties/checks/items',
                           'else/allOf/6/then/properties/checks/items/oneOf/1')
            for field in ('base_program', 'base_core_sha256'))
        self.assertEqual(sorted(paths), expected if profile == 'agent-extended-v1' else [])
        print(json.dumps({'fixed_profile': profile, 'const_null_paths': sorted(paths)},
                         sort_keys=True))

    def test_null_literal_complete_documents_preserve_original_applicable_outputs(self):
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_agent_contract_profile import installed_contract_profile
        from tools import generate_hia_agent_schema as author
        original = self._null_literal_original_author()
        profile = installed_contract_profile()
        self.assertIn(profile, ('native-c703-v1', 'agent-extended-v1'))
        rows = []
        for role in ('input', 'response', 'verify', 'payload', 'plan'):
            document = author.document(profile=role)
            current = render_assembly(document).encode()
            if profile == 'agent-extended-v1' and role == 'verify':
                with self.assertRaisesRegex(ValueError, 'unsupported catalog literal: None'):
                    original.document(profile=role)
                original_equal = False
            else:
                baseline = render_assembly(original.document(profile=role)).encode()
                self.assertEqual(current, baseline)
                original_equal = True
            rows.append({'role': role, 'bytes': len(current),
                         'sha256': sha256(current).hexdigest(),
                         'functions': len(document['functions']),
                         'blocks': sum(len(function['blocks'])
                                       for function in document['functions']),
                         'operations': sum(len(block['ops'])
                                           for function in document['functions']
                                           for block in function['blocks']),
                         'original_full_bytes_equal': original_equal})
        self.assertEqual(sum(row['original_full_bytes_equal'] for row in rows),
                         5 if profile == 'native-c703-v1' else 4)
        print(json.dumps({'fixed_profile': profile, 'normal_schema_documents': rows,
                          'native_execution_qualification': False}, sort_keys=True))


    _DISCOVERY_ALIAS_IMPORT = 'from hepta.hia_agent_contract_profile import EXTENDED, NATIVE_C703, installed_contract_profile\n'
    _DISCOVERY_ALIAS_BODY = "    profile = installed_contract_profile()\n    if profile == NATIVE_C703:\n        table = pack_catalog_recipes(recipes)\n    elif profile == EXTENDED:\n        # The plan resource body already occurs in the earlier plan profile.\n        # Declare only that one shared span; keep every recipe and its order.\n        recipes = [tuple(recipe) for recipe in recipes]\n        parent = recipes[len(documents) + PROFILE_NAMES.index('plan')]\n        child = recipes[len(documents) + profile_count + DISCOVERY_RESOURCE_NAMES.index('plan_schema')]\n        if len(parent) != 1 or len(child) != 3 or child[0] != b'{' or child[2] != b'}':\n            raise ValueError('extended plan discovery recipes have changed shape')\n        at = parent[0].find(child[1])\n        if at < 0 or parent[0].find(child[1], at + 1) != -1:\n            raise ValueError('extended plan resource is not one unique profile span')\n        table = pack_catalog_recipes(recipes, shared_piece=(child[1], parent[0], at))\n    else:\n        raise ValueError('unsupported fixed discovery contract profile')\n"

    def _discovery_alias_inputs(self):
        from tools import generate_hia_agent_discovery as author
        from hepta.hia_agent_store import wire
        documents = [*(author.opcode_catalog(schema) for schema in author.PRIMITIVE_PROFILES),
                     author.schema_registry()]
        resources = HIAAgentService._reference_resource_documents()
        self.assertEqual(tuple(resources), author.DISCOVERY_RESOURCE_NAMES)
        templates = [tuple(parts) for parts in author.profile_templates()]
        self.assertEqual(len(templates), author.PROFILE_RECIPE_COUNT)
        recipes = [*(tuple(author.canonical_parts(value)) for value in documents), *templates,
                   *(tuple(author.canonical_parts(value)) for value in resources.values())]
        expected = [*(wire(value) for value in documents),
                    *(b''.join(parts) for parts in templates),
                    *(wire(value) for value in resources.values())]
        self.assertEqual(len(recipes), 27)
        self.assertEqual([b''.join(parts) for parts in recipes], expected)
        parent_index = len(documents) + author.PROFILE_NAMES.index('plan')
        child_index = (len(documents) + author.PROFILE_RECIPE_COUNT
                       + author.DISCOVERY_RESOURCE_NAMES.index('plan_schema'))
        self.assertLess(parent_index, child_index)
        parent, = recipes[parent_index]
        opening, child, closing = recipes[child_index]
        self.assertEqual((opening, closing), (b'{', b'}'))
        self.assertEqual(len(child), 4303)
        at = parent.find(child)
        self.assertGreaterEqual(at, 0)
        self.assertEqual(parent.find(child, at + 1), -1)
        return author, recipes, expected, (child, parent, at), parent_index, child_index

    def _discovery_alias_decode(self, table, count=27):
        base, = struct.unpack_from('<I', table)
        header = 4 + 12 * count
        self.assertLessEqual(header, base)
        self.assertLessEqual(base, len(table))
        rows = []
        for index in range(count):
            relative, length, size = struct.unpack_from('<III', table, 4 + 12 * index)
            start = header + relative
            self.assertGreater(length, 0)
            self.assertLessEqual(start + 8 * length, base)
            pieces = []
            for piece_index in range(length):
                offset, extent = struct.unpack_from('<II', table, start + 8 * piece_index)
                self.assertLessEqual(offset + extent, len(table) - base)
                pieces.append(table[base + offset:base + offset + extent])
            self.assertEqual(sum(map(len, pieces)), size)
            rows.append(tuple(pieces))
        return rows

    def _discovery_alias_original_author(self):
        from types import SimpleNamespace
        from tools import generate_hia_agent_discovery as author
        raw = Path(author.__file__).read_bytes()
        added_import = self._DISCOVERY_ALIAS_IMPORT.encode()
        added_body = self._DISCOVERY_ALIAS_BODY.encode()
        self.assertEqual(raw.count(added_import), 1)
        self.assertEqual(raw.count(added_body), 1)
        original = raw.replace(added_import, b'', 1).replace(
            added_body, b'    table = pack_catalog_recipes(recipes)\n', 1)
        self.assertEqual(sha256(original).hexdigest(),
                         '5e5cf258941090db15d09d08098e554c756a40b13a822ebdf974a8d921fcca7e')
        restored = original.replace(b'from hepta.hia_agent_contract import catalog, validate\n',
                                    b'from hepta.hia_agent_contract import catalog, validate\n'
                                    + added_import, 1)
        restored = restored.replace(b'    table = pack_catalog_recipes(recipes)\n', added_body, 1)
        self.assertEqual(restored, raw)
        namespace = {'__name__': '_hia_discovery_exact_alias_predecessor', '__file__': author.__file__}
        exec(compile(original, author.__file__, 'exec'), namespace)
        return SimpleNamespace(**namespace)

    def _discovery_alias_program(self):
        import ast
        from hepta.hia_agent_assembly import (
            MAX_BLOCKS, MAX_FUNCTIONS, MAX_OPERATIONS, assemble_program, render_assembly,
        )
        from tools import generate_hia_agent_discovery as author
        packed, seeded = [], []
        real_pack, real_seed = author.pack_catalog_recipes, author.pack_seed

        def capture_pack(documents, **kwargs):
            raw = real_pack(documents, **kwargs)
            packed.append((raw, kwargs))
            return raw

        def capture_seed(table, *, history=1):
            self.assertEqual(history, 1024)
            raw = real_seed(table, history=history)
            seeded.append(raw)
            return raw

        with (patch.object(author, 'pack_catalog_recipes', side_effect=capture_pack),
              patch.object(author, 'pack_seed', side_effect=capture_seed)):
            source = author.source_program()
        self.assertEqual(len(packed), 1)
        self.assertEqual(len(seeded), 1)
        table, kwargs = packed[0]
        seed = seeded[0]
        self.assertLessEqual(len(table) + len(seed), author.WORKSPACE_BYTES)
        program = author.document(source, 'agent_discovery')
        functions = len(program['functions'])
        blocks = sum(len(fn['blocks']) for fn in program['functions'])
        operations = sum(len(block['ops']) for fn in program['functions'] for block in fn['blocks'])
        self.assertLessEqual(functions, MAX_FUNCTIONS)
        self.assertLessEqual(blocks, MAX_BLOCKS)
        self.assertLessEqual(operations, MAX_OPERATIONS)
        assembly = render_assembly(program).encode()
        checked = assemble_program(assembly)
        names = [node.name for node in ast.parse(source).body]
        actual_functions = checked.as_dict()['functions']
        self.assertEqual(len(names), len(actual_functions))
        self.assertEqual([fn['name'] for fn in actual_functions],
                         ['f' + str(index) for index in range(len(names))])
        return (author, table, seed, kwargs, checked, dict(zip(names, actual_functions, strict=True)),
                assembly, {'functions': functions, 'blocks': blocks, 'operations': operations})

    def test_discovery_default_packer_keeps_both_complete_original_tables(self):
        author, recipes, expected, _, _, _ = self._discovery_alias_inputs()
        profile = author.installed_contract_profile()
        original = {
            'native-c703-v1': (58081, '52d9c4aae2dca3ccda4c6a3421ec8c70d69db0cb492582b44472108c6c7da221',
                               15586, '571a9f17c318f5fd9ad691cfd57608499b6457db9cf3aaa162e9cd0e35a7d8ac'),
            'agent-extended-v1': (59521, '6316f7d336be936843c5e21a1ee22446b0dee6736b216b26c7daa0afaa41a094',
                                  15880, 'ce7634c34ee0a16d46f139ee82bd310b090fac4001767acd5eea41f222840ab6'),
        }
        self.assertIn(profile, original)
        table = author.pack_catalog_recipes(recipes)
        self.assertEqual(author.pack_catalog_recipes(recipes, shared_piece=None), table)
        seed = author.pack_seed(table, history=1024)
        self.assertEqual((len(table), sha256(table).hexdigest(), len(seed), sha256(seed).hexdigest()),
                         original[profile])
        decoded = self._discovery_alias_decode(table)
        self.assertEqual(decoded, recipes)
        self.assertEqual([b''.join(parts) for parts in decoded], expected)

    def test_discovery_single_alias_preserves_every_recipe_piece_and_order(self):
        author, recipes, expected, alias, parent_index, child_index = self._discovery_alias_inputs()
        original = author.pack_catalog_recipes(recipes)
        shared = author.pack_catalog_recipes(recipes, shared_piece=alias)
        self.assertEqual(len(original) - len(shared), 4303)
        self.assertEqual(original[:4 + 12 * 27], shared[:4 + 12 * 27])
        self.assertEqual(self._discovery_alias_decode(shared), recipes)
        self.assertEqual([b''.join(parts) for parts in self._discovery_alias_decode(shared)], expected)
        header = 4 + 12 * 27
        parent_row = header + struct.unpack_from('<I', shared, 4 + 12 * parent_index)[0]
        child_row = header + struct.unpack_from('<I', shared, 4 + 12 * child_index)[0] + 8
        parent_offset, parent_size = struct.unpack_from('<II', shared, parent_row)
        child_offset, child_size = struct.unpack_from('<II', shared, child_row)
        self.assertEqual((child_offset, child_size), (parent_offset + alias[2], len(alias[0])))
        self.assertLessEqual(child_offset + child_size, parent_offset + parent_size)
        self.assertEqual(expected[child_index], b'{' + alias[0] + b'}')

    def test_discovery_single_alias_rejects_inexact_missing_and_late_parents(self):
        from tools.generate_hia_agent_stdio import pack_catalog_recipes
        parent, child, at = b'prefix-middle-suffix', b'middle', 7
        documents = [(parent,), (b'{', child, b'}')]
        valid = (child, parent, at)
        self.assertEqual([b''.join(parts) for parts in self._discovery_alias_decode(
            pack_catalog_recipes(documents, shared_piece=valid), count=2)],
            [parent, b'{' + child + b'}'])
        invalid = [[], (child, parent), (child, parent, at, 0), (b'', parent, 0),
                   (child, bytearray(parent), at), (bytearray(child), parent, at),
                   (child.decode(), parent, at), (child, parent, True),
                   (child, parent, -1), (child, parent, 0), (child, parent, len(parent)),
                   (parent, parent, 0), (parent + b'!', parent, 0)]
        for value in invalid:
            with self.subTest(alias=repr(value)), self.assertRaises(ValueError):
                pack_catalog_recipes(documents, shared_piece=value)
        for pieces in ([(child,), (parent,)], [(child,)], [(parent,)]):
            with self.subTest(documents=pieces), self.assertRaises(ValueError):
                pack_catalog_recipes(pieces, shared_piece=valid)

    def test_discovery_extended_alias_rejects_unknown_profile_and_plan_shape(self):
        author, _, _, _, _, _ = self._discovery_alias_inputs()
        with (patch.object(author, 'installed_contract_profile', return_value='unknown-profile'),
              patch.object(author, 'pack_catalog_recipes', side_effect=AssertionError('packing began')),
              self.assertRaisesRegex(ValueError, 'unsupported fixed discovery contract profile')):
            author.source_program()
        templates = [tuple(parts) for parts in author.profile_templates()]
        plan_index = author.PROFILE_NAMES.index('plan')
        real_parts = author.canonical_parts
        plan_schema = HIAAgentService._reference_resource_documents()['plan_schema']
        original_parts = tuple(real_parts(plan_schema))
        for wrong in ((b'{', b'}'), (b'[', original_parts[1], b'}'),
                      (b'{', b'not present in plan', b'}')):
            def changed_parts(value):
                return wrong if value == plan_schema else tuple(real_parts(value))
            with (self.subTest(resource_parts=wrong),
                  patch.object(author, 'installed_contract_profile', return_value=author.EXTENDED),
                  patch.object(author, 'canonical_parts', side_effect=changed_parts),
                  patch.object(author, 'pack_catalog_recipes', side_effect=AssertionError('packing began')),
                  self.assertRaisesRegex(ValueError, 'extended plan')):
                author.source_program()
        for parent in ((b'a', b'b'), (original_parts[1] + original_parts[1],)):
            changed = list(templates)
            changed[plan_index] = parent
            with (self.subTest(parent_pieces=len(parent)),
                  patch.object(author, 'installed_contract_profile', return_value=author.EXTENDED),
                  patch.object(author, 'profile_templates', return_value=changed),
                  patch.object(author, 'pack_catalog_recipes', side_effect=AssertionError('packing began')),
                  self.assertRaisesRegex(ValueError, 'extended plan')):
                author.source_program()

    def test_discovery_actual_core_unpacks_all_27_complete_recipes(self):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        author, table, seed, kwargs, checked, functions, assembly, counts = self._discovery_alias_program()
        _, _, expected, alias, _, _ = self._discovery_alias_inputs()
        profile = author.installed_contract_profile()
        self.assertEqual(kwargs, {'shared_piece': alias} if profile == author.EXTENDED else {})
        machine = _Machine(checked, 50000000, 16 << 20, None, 128)
        workspace = _Owner(-3, bytearray(b'\xa5' * author.WORKSPACE_BYTES))
        self.assertEqual(machine.invoke(functions['seed'], [_View(workspace, True)]), [0])
        self.assertEqual(bytes(workspace.data[:len(table)]), b'\xa5' * len(table))
        self.assertEqual(bytes(workspace.data[len(table):len(table) + len(seed)]), seed)
        self.assertEqual(machine.invoke(functions['unpack_table'], [_View(workspace, True)]), [1])
        self.assertEqual(bytes(workspace.data[:len(table)]), table)
        snapshot = bytes(workspace.data)
        rows = []
        for index, original in enumerate(expected, 1):
            output = _Owner(-2, bytearray(b'\xa5' * (len(original) + 33)))
            result = machine.invoke(functions['catalog'], [_View(workspace, True), _View(output, True), index])[0]
            self.assertEqual(result, len(original))
            self.assertEqual(bytes(output.data), b'\xa5' * 32 + original + b'\xa5')
            self.assertEqual(bytes(workspace.data), snapshot)
            rows.append({'recipe': index, 'bytes': len(original), 'sha256': sha256(original).hexdigest()})
        for name in ('plan_schema', 'proof_contract'):
            role = author.DISCOVERY_RESOURCE_NAMES.index(name) + 1
            version = len(author.PRIMITIVE_PROFILES) + 1 + author.PROFILE_RECIPE_COUNT + role
            raw = struct.pack('<QQ', author.RESOURCE_MAGIC, role)
            source = _Owner(-1, bytearray(raw))
            expected_body = expected[version - 1]
            output = _Owner(-2, bytearray(b'\xa5' * (len(expected_body) + 33)))
            result = machine.invoke(functions['discover'], [
                _View(source, False), _View(output, True), _View(workspace, True)])[0]
            self.assertEqual(result, len(expected_body) + 32)
            self.assertEqual(bytes(output.data), struct.pack('<QQQQ', version, 0, 0, len(expected_body))
                             + expected_body + b'\xa5')
            self.assertEqual(bytes(source.data), raw)
            self.assertEqual(bytes(workspace.data), snapshot)
        print(json.dumps({'discovery_alias_profile': profile, 'actual_core_recipes': rows,
                          'resource_entries': ['plan_schema', 'proof_contract'],
                          'table_bytes': len(table), 'seed_bytes': len(seed),
                          'workspace_bytes': author.WORKSPACE_BYTES, 'pack_history': 1024,
                          'core_steps': machine.steps, 'assembly_sha256': sha256(assembly).hexdigest(),
                          'counts': counts, 'native_execution_qualification': False}, sort_keys=True))

    def test_discovery_actual_core_keeps_output_and_recipe_bounds(self):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        author, table, seed, _, checked, functions, _, _ = self._discovery_alias_program()
        _, _, expected, _, _, child_index = self._discovery_alias_inputs()
        machine = _Machine(checked, 50000000, 16 << 20, None, 128)
        whole = bytearray(table + seed + b'\xa5' * (author.WORKSPACE_BYTES - len(table) - len(seed)))
        for version in (0, 28):
            workspace, output = _Owner(-3, bytearray(whole)), _Owner(-2, bytearray(b'\xa5' * 16384))
            self.assertEqual(machine.invoke(functions['catalog'],
                [_View(workspace, True), _View(output, True), version]), [4294967295])
            self.assertEqual(bytes(output.data), b'\xa5' * 16384)
            self.assertEqual(workspace.data, whole)
        for index, body in enumerate(expected, 1):
            size = len(body) + 31
            workspace, output = _Owner(-3, bytearray(whole)), _Owner(-2, bytearray(b'\xa5' * size))
            self.assertEqual(machine.invoke(functions['catalog'],
                [_View(workspace, True), _View(output, True), index]), [4294967294])
            self.assertEqual(bytes(output.data), b'\xa5' * size)
            self.assertEqual(workspace.data, whole)
        base, = struct.unpack_from('<I', table)
        entry = 4 + 12 * 27 + struct.unpack_from('<I', table, 4 + 12 * child_index)[0] + 8
        for field, value in ((entry, author.WORKSPACE_BYTES - base + 1),
                             (entry + 4, author.WORKSPACE_BYTES + 1)):
            changed = bytearray(whole)
            struct.pack_into('<I', changed, field, value)
            workspace, output = _Owner(-3, changed), _Owner(-2, bytearray(b'\xa5' * 8192))
            before = bytes(workspace.data)
            self.assertEqual(machine.invoke(functions['catalog'],
                [_View(workspace, True), _View(output, True), child_index + 1]), [4294967295])
            self.assertEqual(bytes(output.data), b'\xa5' * 32 + b'{' + b'\xa5' * (8192 - 33))
            self.assertEqual(bytes(workspace.data), before)
        workspace = _Owner(-3, bytearray(b'\xa5' * author.WORKSPACE_BYTES))
        machine.invoke(functions['seed'], [_View(workspace, True)])
        workspace.data[len(table):len(table) + 3] = b'\x80\x00\x00'
        before = bytes(workspace.data)
        self.assertEqual(machine.invoke(functions['unpack_table'], [_View(workspace, True)]), [0])
        self.assertEqual(bytes(workspace.data), before)

    def test_discovery_fixed_native_outputs_stay_exact_and_extended_fits(self):
        from hepta.hia_agent_assembly import render_assembly
        author, table, seed, _, _, _, current, counts = self._discovery_alias_program()
        original = self._discovery_alias_original_author()
        current_answer = render_assembly(author.document(author.answer_source(), 'agent_describe_answer')).encode()
        original_answer = render_assembly(original.document(original.answer_source(), 'agent_describe_answer')).encode()
        self.assertEqual(current_answer, original_answer)
        if author.installed_contract_profile() == author.NATIVE_C703:
            baseline = render_assembly(original.document(original.source_program(), 'agent_discovery')).encode()
            self.assertEqual(current, baseline)
            self.assertEqual(len(table) + len(seed), 73667)
        else:
            self.assertEqual(author.installed_contract_profile(), author.EXTENDED)
            with self.assertRaisesRegex(ValueError, 'Agent discovery recipes exceed the private workspace'):
                original.source_program()
            self.assertEqual(len(table), 59521 - 4303)
            self.assertLessEqual(len(table) + len(seed), 72 * 1024)
        print(json.dumps({'fixed_profile': author.installed_contract_profile(),
                          'discovery_bytes': len(current), 'discovery_sha256': sha256(current).hexdigest(),
                          'answer_bytes': len(current_answer), 'answer_sha256': sha256(current_answer).hexdigest(),
                          'native_discovery_full_bytes_preserved': author.installed_contract_profile() == author.NATIVE_C703,
                          'answer_full_bytes_preserved': True, 'counts': counts,
                          'normal_authoring_only': True}, sort_keys=True))


    def _sharing_original_author(self):
        """Recover only the complete, hash-pinned d613 author, without a second source file."""
        from types import SimpleNamespace
        from tools import generate_hia_agent_schema as author
        current = Path(author.__file__).read_bytes()
        self.assertEqual(sha256(current).hexdigest(),
                         '719d9a97a575a2a4b8b30ef974a35a61e8c5dd4ae20eaa4ad8530ad932bb4b42')
        original = current
        replacements = [(1278, b"# This source profile has three schema programs beyond the retained native\n# extent. Share only its explicit leaf templates and common response envelope.\n# Other catalogues, including native-c703 and retained fixtures, keep the\n# original authoring path and complete generated bytes.\nSHARED_RULE_CATALOG = 'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29'\n", b''), (12204, b"SHARED_RULES = {\n    'shared_string_choice': '''\ndef shared_string_choice(s:readbuf, w:mutbuf, node:u64, allowed:u64) -> u64:\n    if get(w, node) != 4:\n        return 0\n    value = value_symbol(w, get(w, node + 24), get(w, node + 32))\n    return choose((allowed & (1 << value)) != 0, 1, 0)\n''',\n    'shared_string_length': '''\ndef shared_string_length(s:readbuf, w:mutbuf, node:u64, low:u64, high:u64) -> u64:\n    if get(w, node) != 4:\n        return 0\n    start = get(w, node + 24)\n    size = get(w, node + 32)\n    count = string_length(w, start, size)\n    if count < low:\n        return 0\n    if count > high:\n        return 0\n    return 1\n''',\n    'shared_required_key': '''\ndef shared_required_key(s:readbuf, w:mutbuf, node:u64, wanted:u64) -> u64:\n    if get(w, node) == 6:\n        item = get(w, node + 24)\n        seen = 0\n        while item != 18446744073709551615:\n            record = 64 + item * 56\n            member = property_key(w, get(w, record + 40), get(w, record + 48))\n            if member == wanted:\n                seen = seen | 1\n            item = get(w, record + 16)\n        if seen != 1:\n            return 0\n    return 1\n''',\n}\n\n\n", b''), (13376, b"    def __init__(self, *, shared_leaves=False):\n        if type(shared_leaves) is not bool:\n            raise ValueError('schema leaf sharing must be a fixed authoring choice')\n", b'    def __init__(self):\n'), (13626, b'        self.shared_leaves = shared_leaves\n        self.bindings = {}\n        self.shared_helpers = {}\n', b''), (14222, b'            binding = self.shared_leaf(schema) if self.shared_leaves else None\n            if binding is None:\n                self.rules[key][1] = self.function(name, schema)\n            else:\n                helper, arguments = binding\n                self.bindings[name] = binding\n                self.shared_helpers.setdefault(helper, SHARED_RULES[helper])\n', b'            self.rules[key][1] = self.function(name, schema)\n'), (14617, b"\n    def shared_leaf(self, schema):\n        fields = set(schema)\n        values = None\n        if fields in ({'const'}, {'type', 'const'}) and type(schema['const']) is str:\n            if 'type' not in schema or schema['type'] == 'string':\n                values = [schema['const']]\n        elif (fields == {'type', 'enum'} and schema['type'] == 'string'\n              and type(schema['enum']) is list and schema['enum']\n              and all(type(value) is str for value in schema['enum'])):\n            values = schema['enum']\n        if values is not None:\n            allowed = 0\n            for value in values:\n                allowed |= 1 << self.symbol(self.symbols, value)\n            return 'shared_string_choice', (allowed,)\n        if (fields == {'type', 'minLength', 'maxLength'} and schema['type'] == 'string'\n                and type(schema['minLength']) is int and type(schema['maxLength']) is int\n                and 0 <= schema['minLength'] <= schema['maxLength'] <= END):\n            return 'shared_string_length', (schema['minLength'], schema['maxLength'])\n        if (fields == {'required'} and type(schema['required']) is list\n                and len(schema['required']) == 1):\n            return 'shared_required_key', (self.symbol(self.keys, schema['required'][0]),)\n        return None\n\n    def call(self, name, node='node'):\n        helper, arguments = self.bindings.get(name, (name, ()))\n        extra = ''.join(f', {value}' for value in arguments)\n        return f'{helper}(s, w, {node}{extra})'\n", b''), (16383, b"    def function(self, name, schema, *, result_dispatch=False):\n        parameter = ', role:u64' if result_dispatch else ''\n        lines = [f'def {name}(s:readbuf, w:mutbuf, node:u64{parameter}) -> u64:']\n", b"    def function(self, name, schema):\n        lines = [f'def {name}(s:readbuf, w:mutbuf, node:u64) -> u64:']\n"), (16830, b'            return self.call(self.add(sub), node)\n', b"            return f'{self.add(sub)}(s, w, {node})'\n"), (21143, b"                    expression = ('dispatch_response_result(s, w, record, role)'\n                                  if result_dispatch and key == 'result'\n                                  else call(properties[key], 'record'))\n                    reject(expression + ' == 0', scope + 2)\n", b"                    reject(call(properties[key], 'record') + ' == 0', scope + 2)\n"), (26422, b'        lines += [f\'            if tag == {tag}:\', f\'                return 1 - {catalog.call(rule, "64")}\']\n', b"        lines += [f'            if tag == {tag}:', f'                return 1 - {rule}(s, w, 64)']\n"), (26651, b"def shared_response_dispatch(raw, catalog):\n    envelope = None\n    roles = []\n    for role, tool in enumerate(json.loads(raw)['tools'], 1):\n        if tool['name'] == 'hia_verify':\n            continue\n        schema = tool['outputSchema']\n        if (set(schema) - KEYWORDS or schema.get('type') != 'object'\n                or type(schema.get('properties')) is not dict\n                or 'result' not in schema['properties']):\n            raise ValueError('shared response envelope is outside its fixed schema shape')\n        common = dict(schema, properties=dict(schema['properties'], result={}))\n        if envelope is None:\n            envelope = common\n        elif json.dumps(common, separators=(',', ':')) != json.dumps(envelope, separators=(',', ':')):\n            raise ValueError('shared response envelopes differ outside their result schema')\n        roles.append((role, catalog.add(schema['properties']['result'])))\n    if not roles:\n        raise ValueError('shared response envelope has no fixed roles')\n    common = catalog.function('shared_response_envelope', envelope, result_dispatch=True)\n    dispatch = ['def dispatch_schema(s:readbuf, w:mutbuf, role:u64) -> u64:']\n    results = ['def dispatch_response_result(s:readbuf, w:mutbuf, node:u64, role:u64) -> u64:']\n    for role, rule in roles:\n        dispatch += [f'    if role == {role}:',\n                     '        return 1 - shared_response_envelope(s, w, 64, role)']\n        results += [f'    if role == {role}:', f'        return {catalog.call(rule)}']\n    dispatch += ['    return 4294967293']\n    results += ['    return 0']\n    return '\\n'.join((*dispatch, '', *results, '', common))\n\n\n", b''), (28364, b"    shared = profile in ('input', 'response', 'verify') and sha256(raw).hexdigest() == SHARED_RULE_CATALOG\n    catalog = Catalog(shared_leaves=shared)\n", b'    catalog = Catalog()\n'), (28532, b"    if shared and profile == 'response':\n        dispatch = shared_response_dispatch(raw, catalog)\n    elif profile == 'plan':\n", b"    if profile == 'plan':\n"), (29490, b'            lines += [f\'    if role == {role}:\', f\'        return 1 - {catalog.call(name, "64")}\']\n', b"            lines += [f'    if role == {role}:', f'        return 1 - {name}(s, w, 64)']\n"), (30456, b'    rules = [rule for _, rule in catalog.rules.values() if rule]\n', b'    rules = [rule for _, rule in catalog.rules.values()]\n'), (31117, b"        helpers, extra, receipt, *rules, *catalog.shared_helpers.values(),\n        data_source(), decimal_program() if numeric else ''))\n", b"        helpers, extra, receipt, *rules, data_source(), decimal_program() if numeric else ''))\n")]
        for offset, selected, previous in reversed(replacements):
            self.assertEqual(original[offset:offset + len(selected)], selected)
            original = original[:offset] + previous + original[offset + len(selected):]
        self.assertEqual(sha256(original).hexdigest(),
                         'b50542d24732dbdd072c8d7c04806b62c0416352bca0b11c6bc91ceff38e81f8')
        namespace = {'__name__': '_hia_agent_schema_fixed_d613_baseline',
                     '__file__': author.__file__, '__baseline_source__': original}
        exec(compile(original, author.__file__, 'exec'), namespace)
        return SimpleNamespace(**namespace)

    @staticmethod
    def _sharing_example(schema):
        """Small positive data fixtures; the independent validator checks every result."""
        from copy import deepcopy
        from jsonschema import Draft202012Validator
        if 'const' in schema:
            return deepcopy(schema['const'])
        if 'enum' in schema:
            return deepcopy(schema['enum'][0])
        for keyword in ('oneOf', 'anyOf'):
            if keyword in schema and 'type' not in schema:
                for branch in schema[keyword]:
                    value = AgentSchemaSourceTests._sharing_example(branch)
                    if Draft202012Validator(schema).is_valid(value):
                        return value
                raise ValueError('fixture union has no simple positive')
        kind = schema.get('type')
        if kind == 'object' or (kind is None and ('properties' in schema or 'required' in schema)):
            return {key: AgentSchemaSourceTests._sharing_example(schema.get('properties', {}).get(key, {}))
                    for key in schema.get('required', ())}
        if kind == 'array':
            return [AgentSchemaSourceTests._sharing_example(schema.get('items', {}))
                    for _ in range(schema.get('minItems', 0))]
        if kind == 'string':
            if schema.get('pattern') == '^[0-9a-f]{64}$':
                return 'a' * 64
            if schema.get('pattern') == '^(0|[1-9][0-9]{0,19})$':
                return '0'
            if schema.get('pattern') == '^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$':
                return 'hia://artifacts/fixture'
            return 'x' * max(1, schema.get('minLength', 0))
        if kind in ('integer', 'number'):
            return schema.get('minimum', 0)
        if kind == 'boolean':
            return False
        return None

    def _sharing_programs(self, raw, profile='input', *, selected_digest=None):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from tools import generate_hia_agent_schema as author
        original = self._sharing_original_author()
        baseline = assemble_program(render_assembly(original.document(raw, profile=profile)).encode())
        if selected_digest is None:
            selected = author.document(raw, profile=profile)
        else:
            # Synthetic bounded fixtures select the same leaf implementation;
            # the production selection remains the one fixed catalogue digest.
            with patch.object(author, 'SHARED_RULE_CATALOG', selected_digest):
                selected = author.document(raw, profile=profile)
        return baseline, assemble_program(render_assembly(selected).encode())

    def _sharing_vm_pair(self, programs, raw, role, pin, *, expected=None,
                         workspace_bytes=None, output_bytes=None):
        from hepta.hia_json_decode_native import arena_sizes
        from hepta.hia_program_runtime import _Machine, _Owner, _View, _underlying, HIAProgramTrap

        class TracedMachine(_Machine):
            def operation(machine, instruction, env, depth):
                op = instruction['op']
                if op.startswith(('buffer.load', 'buffer.store')):
                    args = [env[name] for name in instruction['args']]
                    owner = _underlying(args[0])
                    # Record attempts before dispatch, including the first
                    # refused access, without replacing the actual VM action.
                    machine.accesses.append((op, owner.ident, *args[1:]))
                return super().operation(instruction, env, depth)

        arena_size, parser_size = arena_sizes(len(raw), 262144, 128)
        arena_size = max(128, arena_size) + 8192 if workspace_bytes is None else workspace_bytes
        parser_size = parser_size if output_bytes is None else output_bytes
        outcomes = []
        for program in programs:
            arena = bytearray(b'\x5a' * arena_size)
            if len(arena) >= 72:
                struct.pack_into('<Q64s', arena, 0, role, pin.encode('ascii'))
            owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(b'\xa5' * parser_size)),
                      _Owner(-3, arena))
            machine = TracedMachine(program, 10000000, 32 << 20, None, 128)
            machine.accesses = []
            try:
                outcome = ('return', machine.invoke(program.as_dict()['functions'][0], [
                    _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0])
            except HIAProgramTrap as error:
                outcome = ('trap', error.code, str(error))
            self.assertEqual(bytes(owners[0].data), raw)
            outcomes.append((outcome, tuple(bytes(owner.data) for owner in owners), machine.accesses))
        self.assertEqual(outcomes[0], outcomes[1])
        if expected is not None:
            self.assertEqual(outcomes[1][0], ('return', expected))
        outcome, buffers, accesses = outcomes[1]
        return {'outcome': outcome, 'buffer_bytes': [len(value) for value in buffers],
                'buffer_sha256': [sha256(value).hexdigest() for value in buffers],
                'access_count': len(accesses),
                'access_sha256': sha256(json.dumps(accesses, separators=(',', ':')).encode()).hexdigest()}

    @staticmethod
    def _sharing_fixture(value_schema):
        schema = {'type': 'object', 'properties': {'value': value_schema, 'marker': {'const': 'symbol-0'}},
                  'required': ['value'], 'additionalProperties': False}
        raw = json.dumps({'tools': [{'name': 'sharing_fixture', 'inputSchema': schema}]},
                         separators=(',', ':'), allow_nan=False).encode()
        return schema, raw, sha256(raw).hexdigest()

    def test_shared_schema_fixed_sources_native_bytes_and_all_capacity_bounds(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools import generate_hia_agent_schema as author
        original = self._sharing_original_author()
        raw = author.CATALOG.read_bytes()
        extended = sha256(raw).hexdigest() == author.SHARED_RULE_CATALOG
        self.assertIn(sha256(raw).hexdigest(), (author.SHARED_RULE_CATALOG,
                      '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68'))
        rows = []
        old_extent = {'input': (124, 1540), 'response': (140, 1780), 'verify': (150, 1697)}
        for profile in ('input', 'response', 'verify', 'payload', 'plan'):
            before, after = original.document(raw, profile=profile), author.document(raw, profile=profile)
            old_bytes, new_bytes = (render_assembly(document).encode() for document in (before, after))
            functions = len(after['functions'])
            blocks = sum(len(function['blocks']) for function in after['functions'])
            operations = sum(len(block['ops']) for function in after['functions'] for block in function['blocks'])
            local = max(len(function['blocks']) for function in after['functions'])
            self.assertLessEqual(functions, 128)
            self.assertLessEqual(blocks, 1536)
            self.assertLessEqual(operations, 8192)
            self.assertLessEqual(local, 256)
            self.assertLessEqual(len(new_bytes), 1048576)
            if extended and profile in old_extent:
                self.assertEqual((len(before['functions']), sum(len(f['blocks']) for f in before['functions'])),
                                 old_extent[profile])
                self.assertNotEqual(old_bytes, new_bytes)
            else:
                self.assertEqual(old_bytes, new_bytes)
            rows.append({'profile': profile, 'functions': functions, 'blocks': blocks,
                         'operations': operations, 'max_local_blocks': local, 'bytes': len(new_bytes),
                         'sha256': sha256(new_bytes).hexdigest(), 'original_bytes_equal': old_bytes == new_bytes})
        print(json.dumps({'schema_sharing_extent': rows, 'catalog_sha256': sha256(raw).hexdigest(),
                          'native_execution_qualification': False}, sort_keys=True))

    def test_shared_schema_exact_catalog_and_leaf_shapes_keep_closed_old_paths(self):
        from tools import generate_hia_agent_schema as author
        original = self._sharing_original_author()
        raw = author.CATALOG.read_bytes() + b' '
        for profile in ('input', 'response', 'verify', 'payload', 'plan'):
            self.assertEqual(author.source_program(raw, profile=profile), original.source_program(raw, profile=profile))
        unselected = ({'const': None}, {'const': True}, {'type': 'null', 'const': 'literal'},
                      {'type': 'string', 'const': 'literal', 'minLength': 1},
                      {'enum': ['literal']}, {'required': ['first', 'second']},
                      {'type': 'string', 'minLength': 1})
        for schema in unselected:
            old, new = original.Catalog(), author.Catalog(shared_leaves=True)
            self.assertEqual(old.add(schema), new.add(schema))
            self.assertEqual(old.rules, new.rules)
            self.assertFalse(new.bindings)
        for schema in ({'const': 'literal', 'enum': ['literal']}, {'type': 'string', 'enum': ['literal', None]},
                       {'const': 7}, {'const': 'literal', 'unknown': True}):
            for catalog_type, options in ((original.Catalog, {}), (author.Catalog, {'shared_leaves': True})):
                with self.assertRaises(ValueError):
                    catalog_type(**options).add(schema)
        with self.assertRaisesRegex(ValueError, 'fixed authoring choice'):
            author.Catalog(shared_leaves=1)

    def test_shared_schema_actual_vm_string_masks_cover_zero_and_all_63_symbols(self):
        from jsonschema import Draft202012Validator
        strings = ['symbol-' + str(index) for index in range(63)]
        schema, raw, pin = self._sharing_fixture({'type': 'string', 'enum': strings})
        programs = self._sharing_programs(raw, selected_digest=pin)
        rows = []
        for value in (*strings, 'absent', '', None, False, 0, [], {}):
            body = {'value': value}
            expected = 0 if Draft202012Validator(schema).is_valid(body) else 1
            rows.append(self._sharing_vm_pair(programs, json.dumps(body).encode(), 1, pin, expected=expected))
        self.assertEqual(sum(row['outcome'] == ('return', 0) for row in rows), 63)
        print(json.dumps({'sharing_63_symbol_vm': rows}, sort_keys=True))

    def test_shared_schema_actual_vm_length_required_and_literal_intersections(self):
        from jsonschema import Draft202012Validator
        shapes = ({'type': 'string', 'minLength': 1, 'maxLength': 3},
                  {'required': ['target']},
                  {'type': 'object', 'properties': {'tag': {'const': 'tag'},
                    'text': {'type': 'string', 'minLength': 1, 'maxLength': 3},
                    'choice': {'type': 'string', 'enum': ['first', 'second']}},
                   'required': ['tag', 'text', 'choice'], 'additionalProperties': False})
        values = (None, False, 0, [], {}, '', 'a', 'abc', 'abcd', 'é', '\x00', '\n',
                  {'target': None}, {'other': None}, {'target': 1, 'other': 2},
                  {'tag': 'tag', 'text': 'abc', 'choice': 'first'},
                  {'tag': 'tag', 'text': 'abcd', 'choice': 'first'},
                  {'tag': 'tag', 'text': 'a', 'choice': 'absent'},
                  {'tag': 'tag', 'text': 'a', 'choice': 'second', 'extra': 0})
        rows = []
        for number, shape in enumerate(shapes):
            schema, raw, pin = self._sharing_fixture(shape)
            programs = self._sharing_programs(raw, selected_digest=pin)
            for value in values:
                body = {'value': value}
                expected = 0 if Draft202012Validator(schema).is_valid(body) else 1
                row = self._sharing_vm_pair(programs, json.dumps(body).encode(), 1, pin, expected=expected)
                rows.append(dict(row, shape=number))
        self.assertEqual(len(rows), 57)
        print(json.dumps({'sharing_leaf_intersection_vm': rows}, sort_keys=True))

    def test_shared_schema_complete_input_program_uses_every_original_tool_role(self):
        from copy import deepcopy
        from jsonschema import Draft202012Validator
        from tools import generate_hia_agent_schema as author
        raw = author.CATALOG.read_bytes()
        programs, pin = self._sharing_programs(raw), sha256(raw).hexdigest()
        rows = []
        for role, tool in enumerate(json.loads(raw)['tools'], 1):
            schema = tool['inputSchema']
            good = self._sharing_example(schema)
            self.assertTrue(Draft202012Validator(schema).is_valid(good))
            missing, wrong, extra = deepcopy(good), deepcopy(good), deepcopy(good)
            required = schema['required'][0]
            del missing[required]
            wrong[required] = []
            extra['unknown_schema_sharing_field'] = 0
            for label, value in (('positive', good), ('missing', missing), ('wrong_type', wrong), ('extra', extra)):
                expected = 0 if Draft202012Validator(schema).is_valid(value) else 1
                self.assertEqual(expected, 0 if label == 'positive' else 1)
                row = self._sharing_vm_pair(programs, json.dumps(value).encode(), role, pin, expected=expected)
                rows.append(dict(row, tool=tool['name'], case=label))
        self.assertEqual(len(rows), 44)
        print(json.dumps({'sharing_complete_input_vm': rows}, sort_keys=True))

    def test_shared_schema_complete_response_envelopes_and_result_dispatch_match_vm(self):
        from copy import deepcopy
        from jsonschema import Draft202012Validator
        from tools import generate_hia_agent_schema as author
        raw = author.CATALOG.read_bytes()
        programs = {profile: self._sharing_programs(raw, profile) for profile in ('response', 'verify')}
        pin, rows = sha256(raw).hexdigest(), []
        for role, tool in enumerate(json.loads(raw)['tools'], 1):
            schema = tool['outputSchema']
            common = {'contract_version': VERSION, 'request_id': 'fixture:response'}
            completed = dict(common, status='completed', result=self._sharing_example(schema['properties']['result']))
            accepted = dict(common, status='accepted', operation=self._sharing_example(schema['properties']['operation']))
            rejected = dict(common, status='rejected', error=self._sharing_example(schema['properties']['error']))
            unknown = dict(common, status='unknown', operation=self._sharing_example(schema['properties']['operation']),
                           error=self._sharing_example(schema['properties']['error']))
            missing = deepcopy(completed)
            del missing['result'][schema['properties']['result']['required'][0]]
            conflict = dict(completed, error=deepcopy(rejected['error']))
            for label, value in (('completed', completed), ('accepted', accepted), ('rejected', rejected),
                                 ('unknown', unknown), ('result_missing', missing), ('conflict', conflict)):
                expected = 0 if Draft202012Validator(schema).is_valid(value) else 1
                self.assertEqual(expected, 0 if label in ('completed', 'accepted', 'rejected', 'unknown') else 1)
                pair = programs['verify' if tool['name'] == 'hia_verify' else 'response']
                row = self._sharing_vm_pair(pair, json.dumps(value).encode(), role, pin, expected=expected)
                rows.append(dict(row, tool=tool['name'], case=label))
        self.assertEqual(len(rows), 66)
        print(json.dumps({'sharing_complete_response_vm': rows}, sort_keys=True))

    def test_shared_schema_full_verify_preserves_typed_arm_and_original_core_scope(self):
        from copy import deepcopy
        from jsonschema import Draft202012Validator
        from tools import generate_hia_agent_schema as author
        raw = author.CATALOG.read_bytes()
        role, tool = next((role, tool) for role, tool in enumerate(json.loads(raw)['tools'], 1)
                          if tool['name'] == 'hia_verify')
        schema = tool['outputSchema']
        good = {'contract_version': VERSION, 'request_id': 'fixture:verify', 'status': 'completed',
                'result': self._sharing_example(schema['properties']['result'])}
        cases = [('core', good, True)]
        if sha256(raw).hexdigest() == author.SHARED_RULE_CATALOG:
            properties = schema['properties']['result']['properties']
            typed = deepcopy(good)
            typed['result'].update(typed_scalar_workspace_profile=self._sharing_example(properties['typed_scalar_workspace_profile']),
                                   target_triple='x86_64-unknown-linux-gnu', object_format='elf')
            typed['result']['checks'][0]['subject'].update(base_program=None, base_core_sha256=None)
            arm = deepcopy(good)
            arm['result'].update(hosted_scalar_object_proof_profile=self._sharing_example(properties['hosted_scalar_object_proof_profile']),
                                 target_triple='aarch64-linux-android', object_format='ELF64')
            invalid = deepcopy(typed)
            invalid['result']['object_format'] = 'macho'
            absent = deepcopy(arm)
            del absent['result']['target_triple']
            cases += [('typed', typed, True), ('arm', arm, True), ('typed_wrong_format', invalid, False),
                      ('arm_missing_target', absent, False)]
        wrong = deepcopy(good)
        wrong['result']['checks'][0]['claim'] = 'unknown_claim'
        cases.append(('unknown_claim', wrong, False))
        programs, pin, rows = self._sharing_programs(raw, 'verify'), sha256(raw).hexdigest(), []
        for label, value, valid in cases:
            self.assertEqual(Draft202012Validator(schema).is_valid(value), valid, label)
            row = self._sharing_vm_pair(programs, json.dumps(value).encode(), role, pin, expected=0 if valid else 1)
            rows.append(dict(row, case=label))
        print(json.dumps({'sharing_verify_scope_vm': rows}, sort_keys=True))

    def test_shared_schema_original_pin_role_decode_and_workspace_refusals_keep_all_bytes(self):
        from tools import generate_hia_agent_schema as author
        raw = author.CATALOG.read_bytes()
        pin, rows = sha256(raw).hexdigest(), []
        for profile in ('input', 'response', 'verify'):
            programs = self._sharing_programs(raw, profile)
            role = 7 if profile == 'verify' else 1
            for options in ({'role': role, 'pin': '0' * 64}, {'role': 0, 'pin': pin},
                            {'role': 256, 'pin': pin},
                            *({'role': role, 'pin': pin, 'workspace_bytes': size} for size in (0, 71, 8319)),
                            *({'role': role, 'pin': pin, 'output_bytes': size} for size in (0, 127))):
                rows.append(dict(self._sharing_vm_pair(programs, b'{}', expected=4294967293, **options),
                                 profile=profile, case=options))
            for body in (b'{', b'{"field":', b'[true,', b'null trailing'):
                row = self._sharing_vm_pair(programs, body, role, pin)
                self.assertEqual(row['outcome'][0], 'return')
                self.assertGreaterEqual(row['outcome'][1], 4294967292)
                rows.append(dict(row, profile=profile, malformed=body.decode()))
        self.assertEqual(len(rows), 36)
        print(json.dumps({'sharing_refusal_vm': rows}, sort_keys=True))

    def test_shared_schema_common_envelope_requires_complete_ordered_identity(self):
        from copy import deepcopy
        from tools import generate_hia_agent_schema as author
        document = json.loads(author.CATALOG.read_bytes())
        author.shared_response_dispatch(json.dumps(document).encode(), author.Catalog(shared_leaves=True))
        ordinary = [tool for tool in document['tools'] if tool['name'] != 'hia_verify']
        changed = deepcopy(document)
        target = next(tool for tool in changed['tools'] if tool['name'] == ordinary[1]['name'])
        target['outputSchema']['properties']['request_id'] = {'const': 'changed'}
        with self.assertRaisesRegex(ValueError, 'differ outside'):
            author.shared_response_dispatch(json.dumps(changed).encode(), author.Catalog(shared_leaves=True))
        changed = deepcopy(document)
        target = next(tool for tool in changed['tools'] if tool['name'] == ordinary[0]['name'])
        del target['outputSchema']['properties']['result']
        with self.assertRaisesRegex(ValueError, 'outside its fixed schema shape'):
            author.shared_response_dispatch(json.dumps(changed).encode(), author.Catalog(shared_leaves=True))
        with self.assertRaisesRegex(ValueError, 'no fixed roles'):
            author.shared_response_dispatch(b'{"tools":[]}', author.Catalog(shared_leaves=True))


class AgentInspectionNativeTests(unittest.TestCase):
    manifest = None
    native_release = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent inspection image')

    def test_ordinary_lowering_reports_use_exact_native_text_digest_and_store_refs(self):
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, branch_program, exhaustive_u8_workload,
        )

        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            service = HIAAgentService(Path(temporary) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                store_json = service.store.json

                def forbid_host_projection(value, kind):
                    self.assertNotEqual(kind, 'inspection', 'hosted lowering serialization entered')
                    return store_json(value, kind)

                for source in (add_program(), branch_program()):
                    args = session.arguments(mutable=False, program=session.artifact(source), view='lowering')
                    reference = service.call('hia_inspect', args)
                    self.assertEqual(reference['status'], 'completed', reference)
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch.object(service.store, 'json', side_effect=forbid_host_projection)):
                        selected = service.call('hia_inspect', args)
                    self.assertEqual(selected, reference)
                    result = selected['result']['view_artifact']
                    receipt, _ = service.store.get_json(result, kind='inspection')
                    artifact, _ = service.store.get(receipt['object'], kind='lowering-object')
                    self.assertTrue(artifact.startswith(b'\x7fELF'))
            finally:
                service.close()

    def test_ordinary_summary_retains_exact_nominal_origin_without_hosted_renderer(self):
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, exhaustive_u8_workload,
        )
        root = Path(__file__).resolve().parents[1]
        nominal = (root / 'examples/hia_program/generic_owned_enum.hepta').read_bytes()
        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            service = HIAAgentService(Path(temporary) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                sources = (session.artifact(add_program()), service.store.put(nominal, 'input'))
                for source in sources:
                    args = session.arguments(mutable=False, program=source, view='summary')
                    reference = service.call('hia_inspect', args)
                    self.assertEqual(reference['status'], 'completed', reference)
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch('hepta.hia_program_tools.inspect_program',
                                side_effect=AssertionError('hosted summary entered'))):
                        self.assertEqual(service.call('hia_inspect', args), reference)
            finally:
                service.close()

    def test_ordinary_candidate_ingress_and_diagnostics_without_hosted_admission(self):
        if self.native_release is None:
            self.skipTest('provide the matching release for candidate import')
        from hashlib import sha256
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_agent_candidate_native import NativeAgentCandidateImport, IMPORT_EXECUTABLES
        from hepta.hia_agent_store_native import capture_release_image
        from hepta import hia_program
        from hepta.hia_program import HIAProgramRejected, VerifiedProgram, native_verified_program_scope, verify_program
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, exhaustive_u8_workload,
        )
        root = Path(__file__).resolve().parents[1]
        captures = []
        for name, limit in IMPORT_EXECUTABLES.values():
            pin = sha256((self.native_release / name).read_bytes()).hexdigest()
            captures.append(capture_release_image(self.native_release, name, limit, pin))
        importer = NativeAgentCandidateImport(*captures, str(self.manifest))
        nominal = (root / 'examples/hia_program/generic_owned_enum.hepta').read_text()
        primitive = {**add_program(), 'schema': 'hepta.hia.program.v6'}
        sources = ((primitive, 'core-json'), (render_assembly(primitive), 'hia-asm.v1'),
                   (nominal, 'core-json'), ('{"a":1,"a":2}', 'core-json'),
                   ('invalid assembly', 'hia-asm.v1'), ('', 'hia-asm.v1'),
                   ({**primitive, 'schema': 'not-admitted'}, 'core-json'),
                   ({key: value for key, value in primitive.items() if key != 'functions'}, 'core-json'))
        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            state = Path(temporary) / 'state'
            ordinary = HIAAgentService(state)
            try:
                session = Session(ToolClient(ordinary.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                controls = []
                nominal_ref = session.artifact(nominal)
                nominal_program = verify_program(nominal)
                primitive_ref = session.artifact(primitive)
                lowering = session.arguments(mutable=False, program=primitive_ref, view='lowering')
                expected_lowering = ordinary.call('hia_inspect', lowering)
                self.assertEqual(expected_lowering['status'], 'completed', expected_lowering)
                for raw, source_format in sources:
                    source = session.artifact(raw)
                    args = session.arguments(change={'kind': 'import', 'format': source_format, 'source': source})
                    reply = ordinary.call('hia_candidate', args)
                    controls.append((args, reply))
            finally:
                ordinary.close()
            selected = HIAAgentService(state, native_candidate_import=importer)
            try:
                with patch.object(HIAAgentService, '_reference_import',
                                  side_effect=AssertionError('hosted retained Core entered')):
                    confirmed = selected._program(nominal_ref)
                    self.assertEqual(confirmed, nominal_program)
                    explanation = selected.call('hia_inspect', session.arguments(
                        mutable=False, program=nominal_ref, view='summary'))
                    self.assertEqual(explanation['status'], 'completed', explanation)

                reference = hia_program._verify_program_reference

                def forbid_host_consumer_recheck(program):
                    self.assertNotIsInstance(program, VerifiedProgram, 'hosted consumer Core recheck entered')
                    return reference(program)

                with patch.object(hia_program, '_verify_program_reference',
                                  side_effect=forbid_host_consumer_recheck):
                    self.assertEqual(selected.call('hia_inspect', lowering), expected_lowering)
                    with (patch.object(importer, 'retained_program', wraps=importer.retained_program) as owner,
                          native_verified_program_scope(importer.recheck_for_request())):
                        self.assertEqual(verify_program(nominal_program), nominal_program)
                        self.assertEqual(verify_program(nominal_program), nominal_program)
                        forged = VerifiedProgram(verify_program(primitive).canonical_bytes,
                                                 nominal_program.structured_bytes)
                        with self.assertRaisesRegex(HIAProgramRejected, 'structured input and executable core differ'):
                            verify_program(forged)
                        owner.assert_called_once_with(nominal_program.structured_bytes)
                for index, (args, expected) in enumerate(controls):
                    args = {**args, 'request_key': args['request_key'] + '/native'}
                    if index < 3:
                        self.assertEqual(expected['status'], 'completed', expected)
                        with patch.object(HIAAgentService, '_reference_import',
                                          side_effect=AssertionError('hosted import entered')):
                            result = selected.call('hia_candidate', args)
                        self.assertEqual(result['result'], expected['result'])
                    else:
                        self.assertEqual(expected['status'], 'rejected', expected)
                        if index == 3:
                            result = selected.call('hia_candidate', args)
                        else:
                            with patch.object(HIAAgentService, '_reference_import',
                                              side_effect=AssertionError('hosted refusal entered')):
                                result = selected.call('hia_candidate', args)
                        self.assertEqual(result['error'], expected['error'])
            finally:
                selected.close()

    def test_ordinary_function_and_block_artifact_bytes_without_host_projection(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_program import VerifiedProgram, verify_program
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, branch_program, exhaustive_u8_workload,
        )
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                for source in (add_program(), branch_program()):
                    verified = verify_program(source)
                    issued = service.store.put(verified.canonical_bytes, 'core')
                    fn = source['functions'][0]
                    shared = session.arguments(mutable=False, program=issued)
                    cases = [
                        (dict(shared, view='function', selector={'function': fn['name']}), fn),
                        (dict(shared, view='function', selector={'function': fn['name'] + ' '}),
                         'function is not in this program'),
                        (dict(shared, view='block', selector={'block': 'entry'}),
                         'function view requires an exact function'),
                        (dict(shared, view='block', selector={'function': fn['name'], 'block': '否' * 128}),
                         'block is not in this function'),
                        (dict(shared, view='block', selector={'function': fn['name']}),
                         'block is not in this function'),
                    ]
                    cases.extend((dict(shared, view='block', selector={'function': fn['name'], 'block': b['id']}), b)
                                 for b in fn['blocks'])
                    expected = [service.call('hia_inspect', args) for args, _ in cases]
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch.object(VerifiedProgram, 'as_dict',
                                       side_effect=AssertionError('hosted projection entered'))):
                        for (args, body), reference in zip(cases, expected):
                            with self.subTest(args=args):
                                result = service.call('hia_inspect', args)
                                self.assertEqual(result, reference)
                                if type(body) is str:
                                    self.assertEqual(result['error']['message'], body)
                                else:
                                    raw, _ = service.store.get(result['result']['view_artifact'], kind='inspection')
                                    self.assertEqual(raw, wire(body))
            finally:
                service.close()


class AgentDiscoveryNativeTests(unittest.TestCase):
    manifest = None
    answer_manifest = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent discovery image')

    def test_profiles_initialize_and_reopen_without_hosted_discovery_documents(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_schema import schema_registry

        expected_registry = wire(schema_registry())
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            state = Path(root) / 'state'
            roots = (Path(root) / 'input', Path(root) / '制品')
            for path in roots:
                path.mkdir()

            def startup_documents(service):
                refs = (service.manifest, *service.profile_artifacts.values(), *service.resources.values())
                return {ref['id']: service.store.get(ref)[0] for ref in refs}

            original = HIAAgentService(state, artifact_roots=roots)
            try:
                expected_refs = (original.manifest, original.profiles, original.profile_artifacts, original.resources)
                expected_documents = startup_documents(original)
            finally:
                original.close()

            with (patch.dict('os.environ', {discovery.SELECTOR: str(self.manifest)}),
                  patch('hepta.hia_schema.schema_registry', side_effect=AssertionError('hosted registry used')),
                  patch('hepta.hia_opcodes.opcode_catalog', side_effect=AssertionError('hosted opcodes used')),
                  patch('hepta.hia_agent_service._profile_documents', side_effect=AssertionError('hosted profiles used')),
                  patch('hepta.hia_agent_service._manifest_document', side_effect=AssertionError('hosted manifest used')),
                  patch('hepta.hia_agent_service._verification_examples_document',
                        side_effect=AssertionError('hosted verification examples used')),
                  patch.object(HIAAgentService, '_reference_resource_documents',
                               side_effect=AssertionError('hosted discovery resources used')),
                  patch('hepta.hia_agent_macro_discovery.macro_policy_guidance',
                        side_effect=AssertionError('hosted macro guidance used'))):
                for _ in range(2):
                    service = HIAAgentService(state, artifact_roots=roots)
                    try:
                        self.assertEqual((service.manifest, service.profiles, service.profile_artifacts,
                                          service.resources), expected_refs)
                        self.assertEqual(startup_documents(service), expected_documents)
                        reply = service.call('hia_describe', {'section': 'language'})
                        self.assertEqual(reply['status'], 'completed', reply)
                        ref = reply['result']['resources'][0]
                        self.assertEqual(ref, service.resources['schema_registry'])
                        raw, _ = service.store.get(ref, kind='discovery')
                        self.assertEqual(raw, expected_registry)
                    finally:
                        service.close()

    def test_exact_issued_resources_and_canonical_catalog_for_all_versions(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_opcodes import opcode_catalog
        sections = ('manifest', 'language', 'backend', 'examples', 'diagnostics', 'plans')
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                backend = service.profiles['backend']['id']
                cases = [{'section': section, 'language_schema': version,
                          'backend_profile': backend, 'max_bytes': 512}
                         for version in discovery.VERSIONS for section in sections]
                cases.extend({'section': section} for section in sections)
                cases += [
                    {'section': 'language', 'language_schema': '否' * 128},
                    {'section': 'language', 'backend_profile': '不存在', 'language_schema': 'bad'},
                    {'section': 'language', 'backend_profile': 'bad',
                     'language_schema': 'bad', 'cursor': 'cursor'},
                ]
                reference = [service.call('hia_describe', case) for case in cases]
                catalogs = {version: wire(opcode_catalog(version)) for version in discovery.VERSIONS}
                selectors = {discovery.SELECTOR: str(self.manifest)}
                if self.answer_manifest is not None:
                    selectors[describe_answer.SELECTOR] = str(self.answer_manifest)
                with (patch.dict('os.environ', selectors),
                      patch.object(service, '_reference_describe', side_effect=AssertionError('host routing used')),
                      patch('hepta.hia_opcodes.opcode_catalog', side_effect=AssertionError('host catalog used'))):
                    for args, expected in zip(cases, reference):
                        with self.subTest(args=args):
                            result = service.call('hia_describe', args)
                            self.assertEqual(result, expected)
                            if args['section'] == 'language' and result['status'] == 'completed':
                                body = result['result']
                                raw, _ = service.store.get(body['resources'][-1], kind='profile')
                                self.assertEqual(raw, catalogs[body['language_catalogs'][0]['id']])
            finally:
                service.close()


class AgentSchemaNativeTests(unittest.TestCase):
    manifest = None
    payload_manifest = None
    plan_manifest = None
    response_manifest = None
    proof_manifest = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent input schema image')
        self.image = installed_agent_schema(str(self.manifest))


    def test_all_published_import_formats_are_admitted_natively(self):
        doc, pin = catalog()
        role, tool = next((role, tool) for role, tool in enumerate(doc['tools'], 1)
                          if tool['name'] == 'hia_candidate')
        formats = tool['inputSchema']['properties']['change']['oneOf'][0]['properties']['format']['enum']
        from hepta.hia_agent_contract_profile import (
            EXTENDED, NATIVE_C703, installed_contract_profile)
        expected = {
            NATIVE_C703: (
                '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68',
                ['hia-asm.v1', 'core-json', 'typed-workspace-json.v3',
                 'typed-workspace-json.v6']),
            EXTENDED: (
                'ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29',
                ['hia-asm.v1', 'core-json', 'core-workspace-json.v1']),
        }
        profile = installed_contract_profile()
        self.assertIn(profile, expected)
        expected_pin, expected_formats = expected[profile]
        self.assertEqual(pin, expected_pin)
        self.assertEqual(formats, expected_formats)
        ref = {'id': 'fixture:source', 'sha256': 'a' * 64,
               'uri': 'hia://artifacts/fixture-source'}
        arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                     'context': {'id': 'fixture:context', 'sha256': 'b' * 64},
                     'change': {'kind': 'import', 'source': ref}}
        for format_name in formats:
            value = dict(arguments, change=dict(arguments['change'], format=format_name))
            validate(value, tool['inputSchema'])
            with self.subTest(format=format_name):
                self.assertTrue(self.image.accepts(value, role, pin))
        other_domain = [name for name in (
            'typed-workspace-json.v3', 'typed-workspace-json.v6',
            'core-workspace-json.v1') if name not in expected_formats]
        for format_name in ('typed-workspace-json.v5', 'typed-workspace-json.v7',
                            'typed-workspace-json.V6', 'typed-workspace-json.v6\n',
                            *other_domain):
            self.assertNotIn(format_name, formats)
            value = dict(arguments, change=dict(arguments['change'], format=format_name))
            with self.subTest(rejected_format=format_name):
                with self.assertRaises(AgentRejected):
                    validate(value, tool['inputSchema'])
                self.assertFalse(self.image.accepts(value, role, pin))
        self.assertFalse(self.image.accepts(arguments, role, pin))

    def test_all_five_schema_profiles_bind_only_the_current_catalog(self):
        if any(path is None for path in (self.payload_manifest, self.plan_manifest,
                                         self.response_manifest, self.proof_manifest)):
            self.skipTest('provide all five matching catalog schema images')
        doc, pin = catalog()
        self.assertNotEqual(pin, PREVIOUS_CATALOG_SHA256)
        roles = {tool['name']: role for role, tool in enumerate(doc['tools'], 1)}
        rejected = {'contract_version': VERSION, 'request_id': 'test',
                    'status': 'rejected', 'error': {
                        'code': 'E_HIA_PROOF_SCOPE', 'phase': 'verification',
                        'message': 'A declared proof obligation is missing',
                        'retry_action': 'correct_input', 'details_artifact': None}}
        layout = {'schema': 'hepta.hia.agent.block-layout.v1', 'core_sha256': 'a' * 64,
                  'block_order': {'choose': ['entry', 'yes', 'no']}}
        cases = (
            ('input', self.image, {'section': 'manifest'}, roles['hia_describe']),
            ('response', responses.installed_agent_response_schema(str(self.response_manifest)),
             rejected, roles['hia_describe']),
            ('verify', proofs.installed_agent_verify_response_schema(str(self.proof_manifest)),
             rejected, roles['hia_verify']),
            ('payload', payloads.installed_agent_payload_schema(str(self.payload_manifest)),
             HIAAgentService._examples()['workload'], payloads.WORKLOAD_ROLE),
            ('plan', plans.installed_agent_plan_schema(str(self.plan_manifest)),
             layout, plans.PLAN_ROLE),
        )
        for label, image, value, role in cases:
            with self.subTest(profile=label):
                self.assertTrue(image.accepts(value, role, pin))
                for stale in (PREVIOUS_CATALOG_SHA256, '0' * 64, 'f' * 64):
                    with self.subTest(rejected_catalog=stale):
                        with self.assertRaisesRegex(ValueError, 'authenticate'):
                            image.accepts(value, role, stale)
                self.assertTrue(image.accepts(value, role, pin))

    def test_every_tool_valid_and_mutated_arguments_match_reference(self):
        doc, pin = catalog()
        common = {'catalog_sha256': pin, 'request_key': 'fixture:request'}
        context = {'id': 'fixture:context', 'sha256': 'c' * 64}
        profile = {'id': 'fixture:profile', 'sha256': 'b' * 64}
        ref = {'id': 'fixture:artifact', 'sha256': 'a' * 64,
               'uri': 'hia://artifacts/fixture-artifact'}
        current = {'generation': '1', 'epoch': '2'}
        bound = {**common, 'context': context}
        tools = {
            'hia_describe': {'section': 'manifest'},
            'hia_artifact': {**common, 'artifact_profile': profile,
                             'source': {'kind': 'utf8', 'text': '葡萄'}},
            'hia_read': {'catalog_sha256': pin, 'artifact': ref, 'max_bytes': 512.0},
            'hia_context': {**common, 'compiler_profile': profile, 'target_profile': profile,
                             'baseline_program': None, 'workload': ref, 'objective': ref,
                             'budget': {'max_candidates': 8, 'max_model_tokens': -0.0,
                                        'max_total_wall_ms': 60000, 'max_native_wall_ms': 1000,
                                        'max_memory_bytes': '16777216', 'cost_policy': ref}},
            'hia_inspect': {'catalog_sha256': pin, 'context': context,
                             'program': ref, 'view': 'summary'},
            'hia_candidate': {**bound, 'change': {'kind': 'patch', 'base_program': ref,
                             'patch_schema': 'hepta.hia.patch.v2', 'patch': ref}},
            'hia_verify': {**bound, 'candidate': ref, 'base_program': ref,
                           'validation_profile': profile, 'subject': {'kind': 'core'},
                           'claims': ['core_admission', 'behavior_equivalence']},
            'hia_emit': {**bound, 'candidate': ref, 'backend_profile': profile, 'output_kind': 'object',
                         'codegen': {'kind': 'canonical', 'lowering_profile': profile},
                         'verification_receipts': [ref]},
            'hia_evaluate': {**bound, 'baseline_artifact': ref, 'candidate_artifact': ref,
                             'build_receipt': ref, 'verification_receipts': [ref]},
            'hia_adopt': {**bound, 'target_slot': 'fixture:slot', 'expected_current': current,
                          'candidate_artifact': ref, 'evaluation_receipt': ref,
                          'verification_receipts': [ref]},
            'hia_rollback': {**bound, 'target_slot': 'fixture:slot', 'expected_current': current,
                             'retained_generation': '1', 'reason': 'fixture only'},
            'hia_slot_status': {'catalog_sha256': pin, 'observation_id': 'fixture:observation',
                                'target_slot': 'fixture:slot'},
        }
        self.assertEqual(set(tools), {tool['name'] for tool in doc['tools']})
        for role, tool in enumerate(doc['tools'], 1):
            name, schema = tool['name'], tool['inputSchema']
            args = tools[name]
            self.assertTrue(self.image.accepts(args, role, pin), name)
            cases = [args, [], None, dict(args, not_a_catalog_field=3)]
            for key in args:
                cases.append({k: v for k, v in args.items() if k != key})
                cases += [dict(args, **{key: value}) for value in (None, [], {}, False, '\n', 512.5)]
            if name == 'hia_read':
                cases.extend(dict(args, max_bytes=value) for value in (0, 511.99, 512, 65536.0,
                             65536.00000000001, True, 1 << 91, 5e-324))
                cases.append(dict(args, artifact=dict(ref, sha256='a' * 64 + '\n')))
            if name == 'hia_verify':
                cases += [dict(args, claims=['core_admission', 'core_admission']),
                          dict(args, claims=['behavior_equivalence'], base_program=None)]
            if name == 'hia_describe':
                cases.extend(dict(args, observation_id=value) for value in (
                    'a', 'x' * 192, 'discovery:one', '', None, False, 1,
                    'x' * 193, 'contains space', '-leading', '非ASCII'))
                cases.append(dict(args, request_key='not-a-discovery-field'))
            elif name != 'hia_slot_status':
                cases.append(dict(args, observation_id='discovery-cannot-retry-effects'))
            for case in cases:
                try:
                    validate(case, schema)
                except AgentRejected:
                    expected = False
                else:
                    expected = True
                with self.subTest(name=name, case=case):
                    self.assertEqual(self.image.accepts(case, role, pin), expected)
        with self.assertRaisesRegex(ValueError, 'authenticate'):
            self.image.accepts(tools['hia_describe'], 1, '0' * 64)

    def test_issued_evaluation_inputs_match_reference(self):
        from hepta.hia_agent_contract import COST_POLICY_SCHEMA, OBJECTIVE_SCHEMA, WORKLOAD_SCHEMA
        from hepta.hia_agent_payload_schema_native import COST_POLICY_ROLE, OBJECTIVE_ROLE, WORKLOAD_ROLE
        from hepta.hia_agent_store import decode_data, wire

        if self.payload_manifest is None:
            self.skipTest('provide the matching evaluation payload image')
        image = payloads.installed_agent_payload_schema(str(self.payload_manifest))
        _, pin = catalog()
        example = HIAAgentService._examples()
        workload, objective, policy = (example[name] for name in ('workload', 'objective', 'cost_policy'))
        case = workload['cases'][0]
        buffer = {'function': 'take', 'arguments': [{'bytes_hex': '00ff'}]}
        buffers = {**workload, 'schema': 'hepta.hia.agent.workload.v2', 'cases': [buffer],
                   'foreign_buffer_exports': [{'function': 'take', 'max_buffer_bytes': 1048576}]}
        cases = (
            (WORKLOAD_ROLE, WORKLOAD_SCHEMA, [
                workload, buffers, dict(workload, cases=[]),
                *(dict(workload, cases=[dict(case, arguments=[n, -n])])
                  for n in (0.0, 1.0, 1.5, 2.**52 - 0.5, 2.**53, 1e300, 10**100, 5e-324)),
                *(dict(buffers, cases=[dict(buffer, arguments=[{'bytes_hex': data}])])
                  for data in ('', 'ff', 'f', 'FF', '00 ff', '00\n', '0\n', '00\n\n')),
                dict(buffers, cases=[dict(buffer, arguments=[{'byte_length': 1048577, 'fill_byte': 0}])]),
                dict(buffers, cases=[dict(buffer, arguments=[{'byte_length': 1048576.0, 'fill_byte': 255}])]),
            ]),
            (OBJECTIVE_ROLE, OBJECTIVE_SCHEMA, [
                objective, dict(objective, required_claims=['encoding_check']),
                dict(objective, required_claims=['core_admission', 'core_admission']),
                *(dict(objective, min_improvement_ratio=n)
                  for n in (False, -0.0, -5e-324, 5e-324, 0.5, 1, 1.0000000000000002, 1 << 80)),
            ]),
            (COST_POLICY_ROLE, COST_POLICY_SCHEMA, [
                policy, dict(policy, expected_invocations='09'),
                dict(policy, external_costs={**policy['external_costs'], 'model_tokens': 1e8}),
                dict(policy, external_costs={**policy['external_costs'], 'model_tokens': 1e8 + 1}),
            ]),
        )
        for role, schema, values in cases:
            for value in values:
                raw = b' \n' + wire(value) + b'\n '
                with self.subTest(role=role, value=value):
                    try:
                        validate(decode_data(raw), schema)
                    except AgentRejected:
                        expected = False
                    else:
                        expected = True
                    self.assertEqual(image.accepts_wire(raw, role, pin), expected)

    def test_issued_machine_plan_schema_matches_all_four_shapes(self):
        from hepta.hia_agent_contract import PLAN_SCHEMA
        from hepta.hia_agent_store import decode_data, wire

        if self.plan_manifest is None:
            self.skipTest('provide the matching machine-plan schema image')
        image = plans.installed_agent_plan_schema(str(self.plan_manifest))
        _, pin = catalog()
        layout = {'schema': 'hepta.hia.agent.block-layout.v1', 'core_sha256': 'a' * 64,
                  'block_order': {'choose': ['entry', 'yes', 'no']}}
        explicit = dict(layout, schema='hepta.hia.agent.machine-plan.v2',
                        function_order=['choose'], scratch_registers={'r10': 'r11', 'r11': 'r10'},
                        instruction_selection={'move_immediate': 'mov32_if_exact',
                                               'alu_immediate': 'imm8_if_exact'},
                        function_alignment=32)
        scalar = dict(explicit, schema='hepta.hia.agent.machine-plan.v3',
                      instruction_selection=dict(explicit['instruction_selection'], scalar_select='branch'),
                      value_registers={'choose': {'cond': 'r12'}})
        leaf = dict(scalar, schema='hepta.hia.agent.machine-plan.v4',
                    value_registers={'choose': {'cond': 'r8'}})
        large = [f'{index:04x}' + 'x' * 124 for index in reversed(range(4096))]
        cases = {
            'layout': layout, 'explicit': explicit, 'scalar': scalar, 'leaf': leaf,
            'empty layout': dict(layout, block_order={}),
            'empty explicit layout': dict(explicit, block_order={}),
            'missing type': {k: v for k, v in layout.items() if k != 'schema'},
            'unknown field': dict(scalar, extra=True),
            'unknown type': dict(leaf, schema='hepta.hia.agent.machine-plan.v5'),
            'empty block list': dict(layout, block_order={'choose': []}),
            'non-string block': dict(layout, block_order={'choose': ['entry', 2]}),
            'wide block name': dict(layout, block_order={'choose': ['a' * 129]}),
            'duplicate block': dict(layout, block_order={'choose': ['entry', 'yes', 'entry']}),
            'duplicate function': dict(explicit, function_order=['a', 'b', 'a']),
            'layout property limit': dict(layout, block_order={str(i): ['entry'] for i in range(1025)}),
            'invalid scalar register': dict(scalar, value_registers=leaf['value_registers']),
            'incorrect register type': dict(leaf, value_registers={'choose': {'cond': ['r8']}}),
            'maximum unique blocks': dict(layout, block_order={'choose': large}),
            'distant duplicate blocks': dict(layout, block_order={'choose': large[:-1] + large[:1]}),
            'over maximum blocks': dict(layout, block_order={'choose': large + ['extra']}),
            'Unicode exact distinctness': dict(layout, block_order={'choose': ['é', 'é', '😀', '😃']}),
        }
        for number in (False, 1, 16, 16.0, 32, 64, 128, None, '16'):
            cases['alignment ' + repr(number)] = dict(explicit, function_alignment=number)
        wires = {name: wire(value) for name, value in cases.items()}
        wires['exponent alignment'] = wire(explicit).replace(b'"function_alignment":32', b'"function_alignment":32e0')
        wires['escaped duplicate'] = wire(dict(layout, block_order={'choose': ['X', 'X']})).replace(
            b'["X","X"]', b'["X","\\u0058"]')
        for label, raw in wires.items():
            with self.subTest(case=label):
                try:
                    validate(decode_data(raw), PLAN_SCHEMA)
                except AgentRejected:
                    expected = False
                else:
                    expected = True
                self.assertEqual(image.accepts_wire(b' \n' + raw, plans.PLAN_ROLE, pin), expected)
        with self.assertRaisesRegex(ValueError, 'authenticate'):
            image.accepts_wire(wires['layout'], 2, pin)

    def test_selected_service_admits_frozen_evaluation_inputs_natively(self):
        from tools.hia_agent_native_qualification import Session, ToolClient

        if self.payload_manifest is None:
            self.skipTest('provide the matching evaluation payload image')
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                example = service._examples()

                def result_only(value, schema, label='arguments'):
                    if label != 'result':
                        raise AssertionError('hosted validator selected for admitted evaluation input: ' + label)
                    return validate(value, schema, label)

                with (patch.dict('os.environ', {SELECTOR: str(self.manifest),
                                                payloads.SELECTOR: str(self.payload_manifest)}),
                      patch('hepta.hia_agent_service.validate', result_only)):
                    session.freeze(example['workload'], objective=example['objective'])
                    self.assertEqual(service._context(session.context)['ref'], session.context)
            finally:
                service.close()

    def test_selected_ordinary_service_uses_native_decisions(self):
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                bad = {'section': 'nonsense'}
                old = service.call('hia_describe', bad)
                with patch.dict('os.environ', {SELECTOR: str(self.manifest)}):
                    self.assertEqual(service.call('hia_describe', bad), old)

                    def output_only(value, schema, label='arguments'):
                        if label != 'result':
                            raise AssertionError('hosted input validator selected for admitted request')
                        return validate(value, schema, label)

                    with patch('hepta.hia_agent_service.validate', output_only):
                        result = service.call('hia_describe', {'section': 'manifest'})
                        self.assertEqual(result['status'], 'completed', result)
                with patch.dict('os.environ', {SELECTOR: str(Path(root) / 'missing.json')}):
                    result = service.call('hia_describe', {'section': 'manifest'})
                    self.assertEqual(result['status'], 'rejected')
            finally:
                service.close()


class AgentResponseSchemaNativeTests(unittest.TestCase):
    manifest = None
    response_manifest = None
    proof_manifest = None
    test_root = None

    def setUp(self):
        if self.response_manifest is None or self.proof_manifest is None:
            self.skipTest('provide both matching native response schema images')

    def test_response_shape_and_rejected_proof_shape_match_catalog(self):
        response = responses.installed_agent_response_schema(str(self.response_manifest))
        proof = proofs.installed_agent_verify_response_schema(str(self.proof_manifest))
        doc, pin = catalog()
        rejected = {'contract_version': VERSION, 'request_id': 'test',
                    'status': 'rejected', 'error': {
                        'code': 'E_HIA_PROOF_SCOPE', 'phase': 'verification',
                        'message': 'A declared proof obligation is missing',
                        'retry_action': 'correct_input', 'details_artifact': None}}
        for role, tool in enumerate(doc['tools'], 1):
            checker = proof if tool['name'] == 'hia_verify' else response
            schema = tool['outputSchema']
            self.assertTrue(checker.accepts(rejected, role, pin))
            for value in ([], dict(rejected, status='completed'),
                          dict(rejected, result={}), dict(rejected, extra=1),
                          dict(rejected, error=dict(rejected['error'], phase=False))):
                with self.assertRaises(AgentRejected):
                    validate(value, schema, 'result')
                self.assertFalse(checker.accepts(value, role, pin))

    def test_retained_receipt_validation_uses_the_native_role_and_keeps_diagnostics(self):
        from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

        paths = {proofs.SELECTOR: str(self.proof_manifest)}
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                candidate = session.import_program(add_program())
                result = session.verify(candidate)
                receipt = result['verification_receipt']
                record, _ = service.store.get_json(receipt, kind='verification-receipt')

                def forbid_host_checks(value, schema, label='arguments'):
                    if label == 'verification.checks':
                        raise AssertionError('hosted retained receipt checker entered')
                    return validate(value, schema, label)

                with (patch.dict('os.environ', paths),
                      patch('hepta.hia_agent_service.validate', forbid_host_checks)):
                    self.assertEqual(service._verification(receipt, session.context, candidate), record)
                    emitted = session.emit(candidate, receipts=[receipt])
                    self.assertEqual(emitted['candidate'], candidate)

                check, = record['checks']
                cases = {
                    'repeated proof property': [check, check],
                    'invalid scope': [dict(check, subject=False)],
                    'empty checks': [],
                }
                for label, checks in cases.items():
                    with self.subTest(kind=label):
                        bad = service.store.json(dict(record, checks=checks), 'verification-receipt')
                        with self.assertRaises(AgentRejected) as expected:
                            service._verification(bad, session.context, candidate)
                        with patch.dict('os.environ', paths), self.assertRaises(AgentRejected) as actual:
                            service._verification(bad, session.context, candidate)
                        self.assertEqual(str(actual.exception), str(expected.exception))
            finally:
                service.close()


    def test_selected_service_uses_native_schemas_for_completed_result(self):
        paths = {SELECTOR: str(self.manifest), responses.SELECTOR: str(self.response_manifest),
                 proofs.SELECTOR: str(self.proof_manifest)}
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                arguments = {'section': 'manifest'}
                original = service.call('hia_describe', arguments)
                self.assertEqual(original['status'], 'completed', original)
                with (patch.dict('os.environ', paths),
                      patch('hepta.hia_agent_service.validate',
                            side_effect=AssertionError('hosted schema validator selected'))):
                    self.assertEqual(service.call('hia_describe', arguments), original)
                bad = dict(original, result=dict(original['result'], resources=False))
                with self.assertRaises(AgentRejected) as expected:
                    service._validate_tool_response('hia_describe', bad)
                with patch.dict('os.environ', paths), self.assertRaises(AgentRejected) as actual:
                    service._validate_tool_response('hia_describe', bad)
                self.assertEqual(str(actual.exception), str(expected.exception))
            finally:
                service.close()



class RollbackCatalogNativeTests(unittest.TestCase):
    manifest = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native rollback policy image')
        from hepta.hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image
        self.image = _installed_json_image(
            str(self.manifest), SOURCE.with_name('sqlite_rollback_policy.hepta'),
            'hepta.hia.sqlite-rollback-policy-native.v1', NativeHiaJsonImage)

    def call_policy(self, arguments):
        from hepta.hia_agent_store import wire
        raw = wire({'tool': 'hia_rollback', 'arguments': arguments})
        source = ctypes.create_string_buffer(raw)
        output = ctypes.create_string_buffer(4194304)
        nodes = min(((len(raw) + 1) >> 1) + 1, 262144)
        scratch = ctypes.create_string_buffer(64 + nodes * 56 + len(raw) + 32768)
        size = self.image._entry(source, len(raw), output, len(output), scratch, len(scratch))
        self.assertGreaterEqual(size, 64)
        self.assertLessEqual(size, len(output))
        body = bytes(output[:size])
        magic, status, fields, payload_size = struct.unpack_from('<8s3Q', body)
        self.assertEqual(magic, b'HIASQPL1')
        self.assertEqual(payload_size, len(body) - 64)
        return status, fields, body

    def test_current_catalog_is_admitted_and_stale_identity_keeps_exact_refusal(self):
        _, pin = catalog()
        self.assertNotEqual(pin, PREVIOUS_CATALOG_SHA256)
        arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                     'context': {'id': 'fixture:context', 'sha256': 'b' * 64},
                     'target_slot': 'fixture:slot',
                     'expected_current': {'generation': '1', 'epoch': '2'},
                     'retained_generation': '1', 'reason': 'fixture only'}
        status, fields, body = self.call_policy(arguments)
        self.assertEqual((status, fields), (0, 9))
        self.assertEqual(struct.unpack_from('<Q', body, 64)[0], 64)
        self.assertEqual(body[136:200], pin.encode('ascii'))
        for stale in (PREVIOUS_CATALOG_SHA256, PREVIOUS_ROLLBACK_CATALOG_SHA256,
                      '0' * 64, 'f' * 64):
            with self.subTest(rejected_catalog=stale):
                status, fields, body = self.call_policy(dict(arguments, catalog_sha256=stale))
                self.assertEqual((status, fields), (1, 0))
                error = json.loads(body[64:])
                self.assertEqual(error['code'], 'E_HIA_CATALOG_STALE')
                self.assertEqual(error['phase'], 'admission')
                self.assertEqual(error['retry_action'], 'correct_input')
        status, fields, body = self.call_policy(dict(arguments, extra=True))
        self.assertEqual((status, fields), (1, 0))
        self.assertEqual(json.loads(body[64:])['code'], 'E_HIA_SCHEMA')
        status, fields, _ = self.call_policy(arguments)
        self.assertEqual((status, fields), (0, 9))



class McpBootstrapCatalogNativeTests(unittest.TestCase):
    service_manifest = None
    http_manifest = None

    def setUp(self):
        if self.service_manifest is None or self.http_manifest is None:
            self.skipTest('provide both matching native MCP bootstrap images')

    def catalog_admission(self, image, raw, *, http, digest=None):
        # The component fixture executes the initial argv phases, then supplies
        # the capture owner's catalog digest at its declared admission boundary.
        # It does not qualify the filesystem capture or complete MCP transport.
        from tools.generate_hia_mcp_service_owner_common import C, SLOT, STATE_BYTES
        with mmap.mmap(-1, STATE_BYTES) as work:
            pointer = ctypes.addressof(ctypes.c_char.from_buffer(work))
            source = ctypes.create_string_buffer(b'')
            output = ctypes.create_string_buffer(128)

            def put(at, value):
                struct.pack_into('<Q', work, at, value)

            def get(at):
                return struct.unpack_from('<Q', work, at)[0]

            def step():
                return image._entry(source, 0, output, len(output), pointer, len(work))

            put(112, 6 if http else 4)
            put(120, 64)
            put(128, 64)
            arguments = [b'/tmp/config.json', b'1' * 64,
                         b'/tmp/hia-controller.json', b'2' * 64]
            if http:
                arguments.extend((b'127.0.0.1', b'0'))
            at = 65536
            for index, argument in enumerate(arguments):
                put(2048 + index * 16, at)
                put(2056 + index * 16, len(argument))
                work[at:at + len(argument) + 1] = argument + b'\0'
                at += len(argument) + 1
            self.assertEqual(step(), 1)
            self.assertEqual(struct.unpack_from('<Q', output)[0], 107)
            put(8, os.geteuid())
            self.assertEqual(step(), 1)
            self.assertEqual(struct.unpack_from('<Q', output)[0], 39)
            put(8, os.getpid())
            self.assertEqual(step(), 6)
            self.assertEqual(get(16), 7)
            bound_pin = bytes(work[35648:35680])
            pin_at = get(SLOT['catalog_pin'])
            self.assertEqual(get(SLOT['catalog_pin'] + 8), 64)
            self.assertEqual(bytes(work[pin_at:pin_at + 64]), bound_pin.hex().encode())

            put(0, 31)
            put(8, 0)
            put(312, 5)
            put(1112, len(raw))
            put(1128, 7)
            put(304, 8)
            work[C['SHA_OUTPUT']:C['SHA_OUTPUT'] + 32] = (
                sha256(raw).digest() if digest is None else digest)
            work[C['CATALOG_RAW']:C['CATALOG_RAW'] + len(raw)] = raw
            result = step()
            return (bound_pin, result, get(312), get(344),
                    get(SLOT['catalog'] + 8))

    def test_startup_catalog_pin_matches_current_and_rejects_changed_capture(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image
        catalog_raw = (SOURCE.parents[2] / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
        current_pin = sha256(catalog_raw).digest()
        owners = (
            ('service', self.service_manifest, 'mcp_service_bootstrap.hepta',
             'hepta.hia.mcp-service-bootstrap-native.v1', False),
            ('http', self.http_manifest, 'mcp_http_controller_bootstrap.hepta',
             'hepta.hia.mcp-http-controller-bootstrap-native.v1', True),
        )
        for label, manifest, name, schema, http in owners:
            image = _installed_json_image(str(manifest), SOURCE.with_name(name),
                                          schema, NativeHiaJsonImage)
            with self.subTest(owner=label, capture='current'):
                self.assertEqual(self.catalog_admission(image, catalog_raw, http=http),
                                 (current_pin, 6, 6, len(catalog_raw), len(catalog_raw)))
            variants = (
                ('whitespace', catalog_raw + b'\n', None),
                ('one-byte', catalog_raw[:-1] + bytes([catalog_raw[-1] ^ 1]), None),
                ('empty-with-current-digest', b'', current_pin),
            )
            for case, raw, digest in variants:
                with self.subTest(owner=label, capture=case):
                    self.assertEqual(self.catalog_admission(image, raw, http=http, digest=digest),
                                     (current_pin, 0, 5, 0, 0))



class CatalogDiagnosticNativeTests(unittest.TestCase):
    mcp_manifest = None
    worker_manifest = None

    def setUp(self):
        if self.mcp_manifest is None or self.worker_manifest is None:
            self.skipTest('provide both matching native catalog diagnostic images')
        from hepta.hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image
        self.mcp_image = _installed_json_image(
            str(self.mcp_manifest), SOURCE.with_name('mcp_input_diagnostic.hepta'),
            'hepta.hia.mcp-input-diagnostic-native.v1', NativeHiaJsonImage)
        self.worker_image = _installed_json_image(
            str(self.worker_manifest), SOURCE.with_name('worker_candidate_diagnostic.hepta'),
            'hepta.hia.worker-candidate-diagnostic-native.v1', NativeHiaJsonImage)

    def invoke(self, image, arguments, *, role=None, pin=None, raw_selector=0):
        from hepta.hia_agent_store import wire
        raw = wire(arguments)
        source = ctypes.create_string_buffer(raw)
        output_size = (8 << 20) + 512 if role is not None else 25088
        with mmap.mmap(-1, output_size) as output, mmap.mmap(-1, 32 << 20) as work:
            output_pointer = ctypes.addressof(ctypes.c_char.from_buffer(output))
            work_pointer = ctypes.addressof(ctypes.c_char.from_buffer(work))
            output[:128] = b'\xa5' * 128
            if role is not None:
                struct.pack_into('<Q64s', work, 0, role | (raw_selector << 32), pin.encode())
            code = image._entry(source, len(raw), output_pointer, len(output),
                                work_pointer, len(work))
            if 0 < code < 4294967292:
                self.assertLessEqual(code, len(output))
                body = bytes(output[:code])
            else:
                body = b''
            return code, body, bytes(output[:128]) == b'\xa5' * 128

    def test_diagnostic_pin_guards_both_canonical_and_raw_selectors(self):
        _, pin = catalog()
        arguments = {'section': 'manifest'}
        for selector in (0, 1):
            with self.subTest(selector=selector):
                self.assertEqual(self.invoke(self.mcp_image, arguments, role=1,
                                             pin=pin, raw_selector=selector)[:2], (0, b''))
                for stale in (PREVIOUS_CATALOG_SHA256, '0' * 64, 'f' * 64):
                    with self.subTest(rejected_catalog=stale):
                        self.assertEqual(self.invoke(self.mcp_image, arguments, role=1,
                                                     pin=stale, raw_selector=selector),
                                         (4294967293, b'', True))
        for role, selector in ((0, 0), (12, 0), (1, 2)):
            with self.subTest(role=role, selector=selector):
                self.assertEqual(self.invoke(self.mcp_image, arguments, role=role,
                                             pin=pin, raw_selector=selector),
                                 (4294967293, b'', True))

    def test_all_import_formats_match_both_native_diagnostic_contracts(self):
        doc, pin = catalog()
        role, tool = next((role, tool) for role, tool in enumerate(doc['tools'], 1)
                          if tool['name'] == 'hia_candidate')
        formats = tool['inputSchema']['properties']['change']['oneOf'][0]['properties']['format']['enum']
        arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                     'context': {'id': 'fixture:context', 'sha256': 'b' * 64},
                     'change': {'kind': 'import', 'source': {
                         'id': 'fixture:source', 'sha256': 'a' * 64,
                         'uri': 'hia://artifacts/fixture-source'}}}
        for format_name in formats:
            value = dict(arguments, change=dict(arguments['change'], format=format_name))
            validate(value, tool['inputSchema'])
            with self.subTest(format=format_name):
                for selector in (0, 1):
                    self.assertEqual(self.invoke(self.mcp_image, value, role=role, pin=pin,
                                                 raw_selector=selector)[:2], (0, b''))
                self.assertEqual(self.invoke(self.worker_image, value)[:2], (0, b''))
        invalid = [arguments]
        for format_name in ('typed-workspace-json.v5', 'typed-workspace-json.v7',
                            'typed-workspace-json.V6', 'typed-workspace-json.v6\n'):
            self.assertNotIn(format_name, formats)
            invalid.append(dict(arguments, change=dict(arguments['change'], format=format_name)))
        for value in invalid:
            with self.subTest(rejected_change=value['change']):
                with self.assertRaises(AgentRejected):
                    validate(value, tool['inputSchema'])
                for selector in (0, 1):
                    code, raw, _ = self.invoke(self.mcp_image, value, role=role,
                                              pin=pin, raw_selector=selector)
                    self.assertGreater(code, 0)
                    error = json.loads(raw)
                    self.assertEqual(error['code'], -32602)
                    self.assertEqual(error['message'],
                                     'HIA input does not match its advertised contract: '
                                     'arguments.change: oneOf constraints are not satisfied')
                code, raw, _ = self.invoke(self.worker_image, value)
                self.assertGreater(code, 0)
                error = json.loads(raw)
                self.assertEqual(error['code'], 'E_HIA_SCHEMA')
                self.assertEqual(error['phase'], 'admission')
                self.assertEqual(error['retry_action'], 'correct_input')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--test-root', type=Path, required=True)
    parser.add_argument('--payload-manifest', type=Path)
    parser.add_argument('--plan-manifest', type=Path)
    parser.add_argument('--response-manifest', type=Path)
    parser.add_argument('--proof-manifest', type=Path)
    parser.add_argument('--rollback-policy-manifest', type=Path)
    parser.add_argument('--service-bootstrap-manifest', type=Path)
    parser.add_argument('--http-bootstrap-manifest', type=Path)
    parser.add_argument('--mcp-input-diagnostic-manifest', type=Path)
    parser.add_argument('--worker-candidate-diagnostic-manifest', type=Path)
    parser.add_argument('--discovery-manifest', type=Path)
    parser.add_argument('--describe-answer-manifest', type=Path)
    parser.add_argument('--inspection-manifest', type=Path)
    parser.add_argument('--native-release', type=Path)
    args = parser.parse_args()
    AgentSchemaNativeTests.manifest = args.manifest.resolve()
    AgentSchemaNativeTests.payload_manifest = args.payload_manifest
    AgentSchemaNativeTests.plan_manifest = args.plan_manifest
    AgentSchemaNativeTests.response_manifest = args.response_manifest
    AgentSchemaNativeTests.proof_manifest = args.proof_manifest
    RollbackCatalogNativeTests.manifest = args.rollback_policy_manifest
    McpBootstrapCatalogNativeTests.service_manifest = args.service_bootstrap_manifest
    McpBootstrapCatalogNativeTests.http_manifest = args.http_bootstrap_manifest
    CatalogDiagnosticNativeTests.mcp_manifest = args.mcp_input_diagnostic_manifest
    CatalogDiagnosticNativeTests.worker_manifest = args.worker_candidate_diagnostic_manifest
    AgentSchemaNativeTests.test_root = args.test_root.resolve()
    AgentResponseSchemaNativeTests.manifest = AgentSchemaNativeTests.manifest
    AgentResponseSchemaNativeTests.response_manifest = args.response_manifest
    AgentResponseSchemaNativeTests.proof_manifest = args.proof_manifest
    AgentResponseSchemaNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentDiscoveryNativeTests.manifest = args.discovery_manifest
    AgentDiscoveryNativeTests.answer_manifest = args.describe_answer_manifest
    AgentDiscoveryNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentInspectionNativeTests.manifest = args.inspection_manifest
    AgentInspectionNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentInspectionNativeTests.native_release = args.native_release
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(cls)
                              for cls in (AgentSchemaSourceTests, AgentSchemaNativeTests,
                                          AgentResponseSchemaNativeTests, AgentDiscoveryNativeTests,
                                          AgentInspectionNativeTests, RollbackCatalogNativeTests,
                                          McpBootstrapCatalogNativeTests, CatalogDiagnosticNativeTests))
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
