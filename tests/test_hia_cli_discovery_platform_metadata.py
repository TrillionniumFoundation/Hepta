"""Current platform metadata executes in HIA and retains the old literal inputs."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from hepta import cli
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_opcodes import opcode_catalog
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_cli_discovery_json as generator
from tools import hia_cli_discovery_compat as compat
from tools.hia_cli_discovery_controls import wire

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_GENERATION = {
    'source_sha256': 'e1fbca7c394cbd310eb2c24d00083c4f05c1d6a39db82f99e8168828926a882d',
    'source_bytes': 351414,
    'counts': {'blocks': 255, 'functions': 41, 'max_ssa': 597, 'operations': 7950},
    'table_sha256': 'e6e744546ed3cec57df8cae8957678048adad6b322e208debf149af67e9eee75',
}


def current_capabilities():
    """Review platform additions independently of the source extractor."""
    value = compat.dual_version_capabilities()
    build = value['build']
    build['auto_object'] = 'selfhost native object from bounded raw Core input; no direct-emitter fallback'
    build['available_backends'] = ['auto', 'native', 'selfhost', 'aarch64-direct',
        'macos-arm64-scalar-object-hosted', 'android-arm64-scalar-object-hosted']
    build['aarch64_direct'] = {'target': 'aarch64-unknown-linux-gnu', 'kind': 'object',
                             'self_hosted': False, 'native_execution_qualified': False}
    build['hosted_arm64_scalar'] = {
        'targets': ['arm64-apple-macos13', 'aarch64-linux-android'],
        'input': 'primitive v8; one block/function; u8/u32/u64 wrapping scalars',
        'max_parameters': 6, 'max_operations': 64, 'kind': 'object',
        'self_hosted': False, 'native_execution_qualified': False,
        'mcp_producer_available': False}
    build['selfhost']['output_targets'] = ['x86_64-unknown-linux-gnu', 'aarch64-unknown-linux-gnu']
    build['selfhost']['aarch64_scope'] = (
        'explicit development cross compiler, scalar ELF object; no installation qualification')
    return value


def pretty(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


class PlatformCapabilityExtractionTests(unittest.TestCase):
    SAMPLE = ("HIA_AGENT_ACTIONS = ('catalog', 'capabilities')\n"
              "HIA_BUILD_BACKENDS = ('native', 'selfhost')\n"
              "HIA_BUILD_TARGETS = ('x86_64-unknown-linux-gnu',)\n"
              "def agent_capabilities():\n"
              "    return {'z': list(HIA_AGENT_ACTIONS), 'a': list(HIA_BUILD_BACKENDS), "
              "'targets': list(HIA_BUILD_TARGETS)}\n")

    def test_literal_order_and_current_independent_metadata(self):
        value = generator.capabilities_from_source(self.SAMPLE)
        self.assertEqual(list(value), ['z', 'a', 'targets'])
        self.assertEqual(value['z'], ['catalog', 'capabilities'])
        self.assertEqual(value['a'], ['native', 'selfhost'])
        self.assertEqual(value['targets'], ['x86_64-unknown-linux-gnu'])
        self.assertEqual(generator.capabilities_from_source((ROOT / 'hepta/cli.py').read_bytes()),
                         current_capabilities())
        self.assertEqual(cli.agent_capabilities(), current_capabilities())

    def test_source_is_not_executed(self):
        source = "raise AssertionError('source must never execute')\n" + self.SAMPLE
        self.assertEqual(generator.capabilities_from_source(source),
                         generator.capabilities_from_source(self.SAMPLE))

    def test_dynamic_or_rebound_capability_inputs_are_refused(self):
        mutations = {
            'dynamic': self.SAMPLE.replace("('native', 'selfhost')", "tuple(('native', 'selfhost'))"),
            'mutable': self.SAMPLE.replace("('native', 'selfhost')", "['native', 'selfhost']"),
            'non-string': self.SAMPLE.replace("('native', 'selfhost')", "('native', 1)"),
            'duplicate': self.SAMPLE + "HIA_BUILD_BACKENDS = ('other',)\n",
            'conditional': self.SAMPLE + "if True:\n    HIA_BUILD_BACKENDS = ('other',)\n",
            'annotated': self.SAMPLE.replace('HIA_BUILD_BACKENDS =', 'HIA_BUILD_BACKENDS: tuple ='),
            'augmented': self.SAMPLE + "HIA_BUILD_BACKENDS += ('other',)\n",
            'unpack': self.SAMPLE + "HIA_BUILD_BACKENDS, other = ('other',), None\n",
            'delete': self.SAMPLE + 'del HIA_BUILD_BACKENDS\n',
            'shadowed list': 'list = tuple\n' + self.SAMPLE,
            'imported list': 'from builtins import tuple as list\n' + self.SAMPLE,
            'star import': 'from builtins import *\n' + self.SAMPLE,
            'defined list': 'def list(x):\n    return x\n' + self.SAMPLE,
            'function rebind': self.SAMPLE + 'agent_capabilities = dict\n',
            'unknown': self.SAMPLE.replace('list(HIA_BUILD_BACKENDS)', 'list(OTHER_BACKENDS)'),
            'keyword': self.SAMPLE.replace('list(HIA_BUILD_BACKENDS)', 'list(value=HIA_BUILD_BACKENDS)'),
            'two args': self.SAMPLE.replace('list(HIA_BUILD_BACKENDS)', 'list(HIA_BUILD_BACKENDS, 1)'),
            'attribute': self.SAMPLE.replace('list(HIA_BUILD_BACKENDS)', 'builtins.list(HIA_BUILD_BACKENDS)'),
            'arbitrary': self.SAMPLE.replace('list(HIA_BUILD_BACKENDS)', 'evaluate(HIA_BUILD_BACKENDS)'),
            'except binding': self.SAMPLE + 'try:\n    pass\nexcept Exception as list:\n    pass\n',
            'match binding': self.SAMPLE + 'match 0:\n    case list:\n        pass\n',
        }
        for label, source in mutations.items():
            with self.subTest(label=label), self.assertRaises(ValueError):
                generator.capabilities_from_source(source)

    def test_function_requires_one_literal_mapping_return(self):
        mutations = {
            'duplicate': self.SAMPLE + 'def agent_capabilities():\n    return {}\n',
            'async': self.SAMPLE + 'async def agent_capabilities():\n    return {}\n',
            'parameter': self.SAMPLE.replace('agent_capabilities():', 'agent_capabilities(list):'),
            'decorator': self.SAMPLE.replace('def agent_capabilities', '@decorate\ndef agent_capabilities'),
            'annotation': self.SAMPLE.replace('agent_capabilities():', 'agent_capabilities() -> dict:'),
            'side effect': self.SAMPLE.replace('    return', '    mutate()\n    return'),
            'conditional': self.SAMPLE.replace('    return', '    if True:\n        return'),
            'nonmapping': self.SAMPLE[:self.SAMPLE.index('def agent_capabilities')] +
                'def agent_capabilities():\n    return list(HIA_AGENT_ACTIONS)\n',
        }
        for label, source in mutations.items():
            with self.subTest(label=label), self.assertRaises(ValueError):
                generator.capabilities_from_source(source)
        source = self.SAMPLE.replace('    return', '    "literal description"\n    return')
        self.assertEqual(generator.capabilities_from_source(source),
                         generator.capabilities_from_source(self.SAMPLE))

    def test_original_v8_and_r5_metadata_remain_exact_explicit_inputs(self):
        verified = compat.fixture()
        old = generator.capabilities_from_source(compat.word_original_source('hepta/cli.py'))
        self.assertEqual(old, verified['current_capabilities'])
        raw, report = generator.generation(capabilities=old, schema_version=8)
        expected = verified['current_generation']
        for name in ('source_sha256', 'source_bytes', 'counts', 'table_sha256'):
            self.assertEqual(report[name], expected[name])
        self.assertEqual(report['scope'], 'SOURCE_GENERATION_NOT_RUNTIME_OR_COLD_QUALIFICATION')
        self.assertEqual(sha256(raw).hexdigest(), expected['source_sha256'])
        raw, report = generator.generation(capabilities=verified['legacy_capabilities'], schema_version=8)
        self.assertEqual(raw, compat.original_source(compat.R5_SOURCE_NAME))
        self.assertEqual(report['counts'], {'functions': 39, 'blocks': 256,
                                          'operations': 5476, 'max_ssa': 540})


class PlatformDiscoveryHiaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.report = generator.generation()
        cls.program = assemble_program(cls.raw)

    def invoke(self, request, output_bytes, work_bytes=131072, *, program=None):
        owners = [_Owner(0, bytearray(request)),
                  _Owner(1, bytearray(b'\xa5' * output_bytes)),
                  _Owner(2, bytearray(b'\x5a' * work_bytes))]
        machine = _Machine(self.program if program is None else program,
                           10000000, 8 << 20, None, 128)
        result = machine.invoke(machine.functions['f0'],
            [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
        self.assertEqual(bytes(owners[0].data), request)
        return result[0], bytes(owners[1].data), bytes(owners[2].data)

    def test_current_assets_regenerate_under_unchanged_compiler_limits(self):
        self.assertEqual(self.raw, generator.TARGET.read_bytes())
        self.assertEqual({name: self.report[name] for name in EXPECTED_GENERATION}, EXPECTED_GENERATION)
        self.assertEqual((self.report['schema_count'], self.report['instruction_records']), (9, 54))
        self.assertEqual((self.report['final_json_documents_stored'], self.report['catalog_digests_stored']), (0, 0))
        self.assertLessEqual(self.report['counts']['operations'], 8192)
        source, metadata = generator.source_program()
        _, calls, proof = generator.current_bounded_lowering(source)
        self.assertEqual(len(calls), 19)
        self.assertTrue(proof['complete_ast_inverse_identical'])
        self.assertEqual(proof['original_ast_sha256'],
                         '9854f2a70de8e534312eaf7d9f04e9eeeb5d14dd425657033254b5c386df65d2')
        self.assertEqual(metadata['table_sha256'], EXPECTED_GENERATION['table_sha256'])
        self.assertEqual(generator.standalone_capabilities_source(),
                         generator.STANDALONE_CAPABILITIES.read_bytes())

    def test_hia_metadata_and_catalog_match_independent_oracles(self):
        rows = [(wire(1), pretty(current_capabilities()))]
        rows += [(wire(2, schema.encode()), pretty(opcode_catalog(schema)))
                 for schema in ('hepta.hia.program.v1', 'hepta.hia.program.v8', 'hepta.hia.program.v9')]
        for request, expected in rows:
            with self.subTest(request=request):
                result, output, _ = self.invoke(request, len(expected) + 37)
                self.assertEqual(result, len(expected))
                self.assertEqual(output, expected + b'\xa5' * 37)

    def test_hia_short_output_and_workspace_preserve_output(self):
        expected = pretty(current_capabilities())
        for extent in (0, len(expected) - 1):
            with self.subTest(output_bytes=extent):
                result, output, _ = self.invoke(wire(1), extent)
                self.assertEqual(result, 4294967294)
                self.assertEqual(output, b'\xa5' * extent)
        for extent in (0, 131071):
            with self.subTest(work_bytes=extent):
                result, output, work = self.invoke(wire(1), len(expected), extent)
                self.assertEqual(result, 4294967292)
                self.assertEqual(output, b'\xa5' * len(expected))
                self.assertEqual(work, b'\x5a' * extent)

    def test_standalone_hia_capabilities_keep_platform_qualification_scope(self):
        program = assemble_program(generator.STANDALONE_CAPABILITIES.read_bytes())
        result, output, _ = self.invoke(b'', 8192, 128, program=program)
        self.assertLess(result, 8192)
        value = json.loads(output[:result])
        self.assertEqual(value['build']['available_backends'], current_capabilities()['build']['available_backends'])
        for name in ('aarch64_direct', 'hosted_arm64_scalar'):
            self.assertEqual(value['build'][name], current_capabilities()['build'][name])
        self.assertEqual(value['implementation'], 'hia_native')
        self.assertIs(value['build']['selfhost']['hosted_cli_and_publication'], False)
        self.assertIs(value['native_only_delivery_qualified'], False)
        self.assertIs(value['production_activated'], False)
        self.assertEqual(output[result:], b'\xa5' * (8192 - result))


if __name__ == '__main__':
    unittest.main()
