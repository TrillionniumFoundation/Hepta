"""Current native dependency controls, with the historical domains retained.

The original stage-14 registration regression runs unchanged. Retired Worker
01/02 compatibility products are not republished to satisfy historical tests;
the current release and every protocol-03 installation graph are checked here.
These source controls do not claim a complete native installation or cold build.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest

from tests import test_hia_native_release_dependencies as historical
from tools.hia_native_release_dependencies import (
    CAPTURE_TAGS, capture_paths, check_authorities, read_recipe,
    release_dependencies,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = 'tests/test_hia_native_release_dependencies.py'
ORIGINAL_PIN = (9065, 'ce620c8ebf37e3b9282a022d3542bb3b6c3b53a0d4131031fea34875897d29e5')
STAGES = (
    'helpers', 'report', 'execution_observation', 'core_lowering', 'core_emitter',
    'byte_wrapper', 'machine_object', 'profile', 'identity', 'read', 'readonly',
    'native', 'evaluate_replay', 'evaluate_intake', 'evaluate_full', 'entry',
    'service_slot_lease',
)
SCALAR_SOURCES = tuple('examples/hia_bootstrap/' + name + '.hepta' for name in (
    'core_workspace_json', 'core_admission', 'scalar_workspace_projector',
    'scalar_module_object', 'elf_static_linker',
    'scalar_workspace_pipeline_packer', 'selfhost',
))
RETIRED_SCALAR_ORACLE = 'tools/hia_scalar_workspace_pipeline.S'


def recipe_nodes(raw):
    """Read complete node extents, including Worker effects 20 through 23."""
    if len(raw) < 24:
        raise ValueError('truncated Worker recipe')
    magic, count, publications = struct.unpack_from('<8s2Q', raw)
    if magic != b'HIASTD01' or not 1 <= count <= 8192 or publications > 512:
        raise ValueError('invalid Worker recipe header')
    cursor, result = 24, []
    for _ in range(count):
        if len(raw) - cursor < 32:
            raise ValueError('truncated Worker recipe node')
        operation, identity, argc, size = struct.unpack_from('<4Q', raw, cursor)
        cursor += 32
        if not 1 <= operation <= 23 or argc > 132 or argc * 8 + size > len(raw) - cursor:
            raise ValueError('invalid Worker recipe node extent')
        argument_offset = cursor
        arguments = struct.unpack_from('<' + 'Q' * argc, raw, cursor)
        cursor += argc * 8
        payload = raw[cursor:cursor + size]
        cursor += size
        result.append((operation, identity, arguments, payload, argument_offset))
    if cursor != len(raw):
        raise ValueError('trailing Worker recipe bytes')
    return result


class NativeReleaseDependencyTests(historical.NativeReleaseDependencyTests):
    @classmethod
    def setUpClass(cls):
        raw = (ROOT / ORIGINAL).read_bytes()
        if (len(raw), sha256(raw).hexdigest()) != ORIGINAL_PIN:
            raise ValueError('complete historical dependency controls changed')

    def test_omitting_runtime_cannot_pass_a_complete_source_declaration(self):
        # Every currently published DAG must be present, including the native
        # successors that replaced the retired compatibility release.
        names = release_dependencies(ROOT)['registered_dags']
        self.assertEqual(len(names), 40)
        self.assertNotIn('worker_compat', names)
        for omitted in names:
            selected = [name for name in names if name != omitted]
            with self.subTest(omitted=omitted), self.assertRaisesRegex(
                    ValueError, 'publications differ from source table'):
                release_dependencies(ROOT, names=selected)

    def test_reordered_replaced_or_additional_publication_stage_is_refused(self):
        names = release_dependencies(ROOT)['registered_dags']
        changed = (
            [names[1], names[0], *names[2:]],
            [*names[:-1], names[-2]],
            [*names, names[-1]],
        )
        for selected in changed:
            with self.subTest(names=selected), self.assertRaisesRegex(
                    ValueError, 'publications differ from source table'):
                release_dependencies(ROOT, names=selected)

    def test_all_original_historical_controls_remain_present(self):
        tree = ast.parse((ROOT / ORIGINAL).read_bytes())
        inventory = {node.name: tuple(sorted(child.name for child in node.body
                     if isinstance(child, ast.FunctionDef) and child.name.startswith('test_')))
                     for node in tree.body if isinstance(node, ast.ClassDef)}
        self.assertEqual({name: len(methods) for name, methods in inventory.items()}, {
            'NativeReleaseDependencyTests': 3,
            'NativeMemberCaptureDependencyTests': 2,
            'WorkerCompatibilityStageDomainTests': 3,
        })


class NativeCaptureDependencyTests(unittest.TestCase):
    def test_current_compiler_captures_have_exact_sources_and_products(self):
        from tools.generate_hia_worker_compiler_release import RECIPE, SOURCES, OUTPUTS
        record = read_recipe((ROOT / RECIPE).read_bytes())
        self.assertEqual(record['sources'], sorted(SOURCES))
        self.assertEqual(record['publications'], list(OUTPUTS))
        self.assertEqual(record['publications'], [
            'hia-worker-compiler-capture', 'hia-worker-compiler-product'])
        self.assertEqual((record['nodes'], len(record['sources'])), (225, 11))
        check_authorities(ROOT, record['sources'])

    def test_unknown_capture_tag_is_refused_at_every_current_capture_node(self):
        original = (ROOT / 'examples/hia_bootstrap/release_stage_worker_compiler.hiastd').read_bytes()
        checked, tags = 0, set()
        for index, (operation, _, args, _, offset) in enumerate(recipe_nodes(original)):
            if operation != 1:
                continue
            self.assertEqual(len(args), 1)
            tags.add(args[0].to_bytes(8, 'little'))
            changed = bytearray(original)
            changed[offset:offset + 8] = b'HIAMUL02'
            with self.subTest(node=index), self.assertRaisesRegex(
                    ValueError, 'invalid native source capture operation'):
                read_recipe(bytes(changed))
            checked += 1
        self.assertEqual(checked, 25)
        self.assertEqual(tags, {b'HIARAW01', b'HIANAM01', b'HIAKOBJ1'})

    def test_retained_member_capture_tag_still_refuses_unknown_successors(self):
        from tools.generate_hia_release_stage_recipes import Recipe
        recipe = Recipe()
        # HIAMUL01 remains a valid decoder domain even though Worker 01/02
        # installation graphs and products have left the native release.
        for index in range(4):
            recipe.capture({'member.hepta': SCALAR_SOURCES[index]}, b'HIAMUL01')
        original = recipe.binary()
        self.assertEqual(read_recipe(original)['sources'], sorted(SCALAR_SOURCES[:4]))
        for index, (_, _, _, _, offset) in enumerate(recipe_nodes(original)):
            changed = bytearray(original)
            changed[offset:offset + 8] = b'HIAMUL02'
            with self.subTest(node=index), self.assertRaisesRegex(
                    ValueError, 'invalid native source capture operation'):
                read_recipe(bytes(changed))


class NativeWorkerInstallationDependencyTests(unittest.TestCase):
    def test_current_protocol_captures_all_seventeen_distinct_graph_paths(self):
        from tools.generate_hia_worker_install_owner import STAGES as actual
        from tools.hia_worker_protocols import PROTOCOLS, recipe_path
        self.assertEqual(PROTOCOLS, ('03',))
        self.assertEqual(actual, STAGES)
        paths = tuple(recipe_path('03', kind) for kind in STAGES)
        self.assertEqual(len(set(paths)), 17)
        captured = set()
        for name in paths:
            with self.subTest(graph=name):
                raw = (ROOT / name).read_bytes()
                sources = set()
                for operation, _, args, payload, _ in recipe_nodes(raw):
                    if operation == 1:
                        self.assertEqual(len(args), 1)
                        self.assertIn(args[0], CAPTURE_TAGS)
                        sources.update(capture_paths(payload))
                self.assertTrue(sources)
                check_authorities(ROOT, [name, *sources])
                self.assertNotIn(RETIRED_SCALAR_ORACLE, sources)
                captured.update(sources)
        self.assertTrue(set(SCALAR_SOURCES) <= captured)

    def test_retired_protocols_and_unknown_stages_are_refused(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe
        from tools.hia_worker_protocols import protocol, recipe_path
        for number in ('01', '02', '00', None):
            for operation in (protocol, WorkerRecipe, lambda number: recipe_path(number, 'entry')):
                with self.subTest(number=number, operation=operation), self.assertRaisesRegex(
                        ValueError, 'only native Worker protocol 03'):
                    operation(number)
        for stage in ('foreign_stage', '', None):
            with self.subTest(stage=stage), self.assertRaisesRegex(
                    ValueError, 'unknown Worker installation stage'):
                recipe_path('03', stage)

    def test_service_slot_lease_recipe_is_exact_for_native_protocol(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe
        from tools.generate_hia_worker_install_service_slot_lease import (
            build_recipe, outputs, service_slot_lease,
        )
        from tools.hia_worker_protocols import recipe_path
        recipe = build_recipe(protocol='03')
        direct = WorkerRecipe('03')
        service_slot_lease(direct)
        direct.release_dead_views()
        raw = recipe.binary()
        self.assertEqual(raw, direct.binary())
        self.assertEqual(recipe.published, ['service-slot-lease-capsule.bin',
            'service-slot-lease.json', 'hia-service-slot-lease'])
        path = recipe_path('03', 'service_slot_lease')
        self.assertEqual(outputs(protocol='03'), {path: raw})
        self.assertEqual((ROOT / path).read_bytes(), raw)
        self.assertEqual(len(recipe.nodes), 763)

    def test_scalar_descriptor_and_retained_entry_require_only_native_inputs(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, entry
        from tools.generate_hia_worker_install_workspace import (
            SCALAR_SOURCES as actual, publish_scalar_workspace,
        )
        self.assertEqual(actual, SCALAR_SOURCES)
        recipe = WorkerRecipe()
        publish_scalar_workspace(recipe)
        self.assertEqual(set(recipe.source_views), set(SCALAR_SOURCES))
        check_authorities(ROOT, recipe.source_views)
        complete = WorkerRecipe()
        entry(complete, None)
        complete.release_dead_views()
        raw = (ROOT / 'examples/hia_bootstrap/worker_install_entry.hiastd').read_bytes()
        self.assertEqual(complete.binary(), raw)
        self.assertNotIn(RETIRED_SCALAR_ORACLE.encode(), raw)
        self.assertEqual(complete.published[-4:], ['hia-workspace-scalar-link',
            'scalar-workspace-toolchain.json', 'hia-workspace-compile',
            'workspace-toolchain.json'])

    def test_scalar_descriptor_bytes_bind_product_package_and_all_seven_hia_sources(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Owner, _View
        from tests.hia_independent_vm import IndependentMachine
        from tools.generate_hia_worker_install_workspace import publish_scalar_workspace
        program = assemble_program((ROOT /
            'examples/hia_bootstrap/source_worker_install_identity.hepta').read_bytes())
        case = self

        def identity_hex(raw):
            # Interpret the complete retained HIA policy, including its frame
            # and state checks. This is independent component execution, not
            # an admitted native compiler or installed product qualification.
            request = struct.pack('<8s3Q', b'HIAWID01', 2, 1, len(raw)) + raw
            state = bytearray(2 << 20)
            struct.pack_into('<Q', state, 0, 1)
            struct.pack_into('<Q', state, 16, 1)
            owners = [_Owner(1, bytearray(request)), _Owner(2, bytearray(32 << 20)),
                      _Owner(3, state)]
            machine = IndependentMachine(program, 2_000_000, 40 << 20, None, 128)
            code = machine.invoke(machine.functions['f0'],
                [_View(owner, index != 0) for index, owner in enumerate(owners)])[0]
            case.assertEqual(code, 0)
            case.assertEqual(bytes(owners[0].data), request)
            size, = struct.unpack_from('<Q', state, 88)
            case.assertEqual(size, 2 * len(raw))
            return bytes(owners[1].data[:size])

        class DescriptorValues:
            protocol = SimpleNamespace(number='03')

            def __init__(self):
                self.executable = b'scalar executable identity fixture\x00\xff'
                self.package_pin = sha256(b'complete package identity fixture').digest()
                self.outputs, self.aliases, self.captured = {}, {}, []

            def import_product(self, name):
                case.assertEqual(name, 'hia-workspace-scalar-link')
                return self.executable

            def source(self, name):
                self.captured.append(name)
                case.assertIn(name, SCALAR_SOURCES)
                return (ROOT / name).read_bytes()

            def package(self):
                return self.package_pin

            def digest(self, raw):
                return sha256(raw).digest()

            def hex(self, raw):
                return identity_hex(raw)

            def hexdigest(self, raw):
                return self.hex(self.digest(raw))

            def literal(self, raw):
                return raw

            def concat(self, *parts):
                return b''.join(parts)

            def publish_release_alias(self, source, name, raw, mode, expected):
                case.assertEqual((source, name, mode),
                    ('hia-workspace-scalar-link', 'hia-workspace-scalar-link', 0o500))
                case.assertEqual(expected, sha256(raw).digest())
                self.aliases[name] = raw

            def publish(self, name, raw, mode, expected):
                case.assertEqual(mode, 0o400)
                case.assertEqual(expected, sha256(raw).digest())
                self.outputs[name] = raw

        values = DescriptorValues()
        publish_scalar_workspace(values)
        self.assertEqual(tuple(values.captured), SCALAR_SOURCES)
        self.assertEqual(values.aliases, {'hia-workspace-scalar-link': values.executable})
        self.assertEqual(tuple(values.outputs), ('scalar-workspace-toolchain.json',))
        raw = values.outputs['scalar-workspace-toolchain.json']
        descriptor = json.loads(raw)
        self.assertTrue(raw.endswith(b'\n'))
        self.assertEqual(descriptor['schema'], 'hepta.hia.installed-scalar-workspace-toolchain.v1')
        self.assertEqual(descriptor['executable_sha256'], sha256(values.executable).hexdigest())
        self.assertEqual(descriptor['package_sha256'], values.package_pin.hex())
        self.assertEqual(descriptor['sources'], {
            name: sha256((ROOT / name).read_bytes()).hexdigest() for name in SCALAR_SOURCES})
        self.assertNotIn(RETIRED_SCALAR_ORACLE.encode(), raw)
        self.assertEqual((descriptor['mandatory_native_core_admission'],
            descriptor['automatic_execution'], descriptor['adoption_authority']), (True, False, False))


if __name__ == '__main__':
    unittest.main()
