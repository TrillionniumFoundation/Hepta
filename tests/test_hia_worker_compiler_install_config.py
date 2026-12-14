"""Independent HIA controls for the selected-compiler installation prerequisite.

The component binds configuration and packs the complete existing bound ELF.
It does not activate an installed Worker route, execute a selected compiler,
or transfer the separate source-matching native/cold qualifications.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Owner, _View
from tests.hia_independent_vm import IndependentMachine
from tools import generate_hia_worker_compiler_bound as bound
from tools import generate_hia_worker_compiler_install_config as author
from tools import generate_hia_worker_install_selected_compiler as install
from tools.generate_hia_release_collection_release import template

ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = Path(bound.__file__).resolve().parents[1]
PINS = b'c' * 32 + b'b' * 32 + b'w' * 32 + b'p' * 32
RUNNER = b'\x7fELF' + bytes(range(172))  # Explicit byte fixture; never executed.
CHOICE = {'selfhost_compiler_manifest': '/owned/compiler/manifest.json',
          'selfhost_compiler_sha256': 'ab' * 32}


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def request(root=b'/owned/source', choice=None, pins=PINS, runner=RUNNER):
    choice = json_bytes(CHOICE) if choice is None else choice
    return (struct.pack('<8s3Q', author.INPUT_MAGIC, len(root), len(choice), len(runner))
            + pins + root + choice + runner)


def run_policy(program, raw, output_size, work_size, *, fill=0):
    owners = [_Owner(1, bytearray(raw)), _Owner(2, bytearray([fill]) * output_size),
              _Owner(3, bytearray([fill]) * work_size)]
    machine = IndependentMachine(program, 8_000_000, 8 << 20, None, 128)
    result = machine.invoke(machine.functions['f0'],
        [_View(owner, index != 0) for index, owner in enumerate(owners)])[0]
    if bytes(owners[0].data) != raw:
        raise AssertionError('immutable configuration input changed')
    return result, bytes(owners[1].data[:result]) if result <= output_size else b''


class SelectedCompilerInstallConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program((ROOT / author.SOURCE).read_bytes())

    def invoke(self, raw=None, *, fill=0, output_size=author.OUTPUT_BYTES,
               work_size=author.WORKSPACE_BYTES):
        return run_policy(self.program, request() if raw is None else raw,
                          output_size, work_size, fill=fill)

    def test_retained_hia_and_dag_match_their_actual_authors(self):
        self.assertEqual((ROOT / author.SOURCE).read_text(), author.render())
        recipe = install.build_recipe(root=BASE_ROOT)
        self.assertEqual((ROOT / install.RECIPE).read_bytes(), recipe.binary())

    def test_complete_output_matches_existing_bound_configuration_bytes(self):
        for root in (b'/', b'/owned/source', '/owned/编译器'.encode()):
            with self.subTest(root=root):
                count, raw = self.invoke(request(root=root))
                expected = bound.frozen_config(root, json_bytes(CHOICE), PINS[64:96], RUNNER)
                self.assertEqual((count, raw), (len(expected), expected))
                self.assertEqual(raw[32:64], PINS[64:96])
                self.assertEqual(raw[64:96], sha256(RUNNER).digest())
                self.assertEqual(raw[96:128], bytes(32))

    def test_noncanonical_selection_bytes_and_supported_profiles_are_preserved(self):
        choices = [CHOICE, {**CHOICE, 'selfhost_delivery_profile': None},
            {**CHOICE, 'selfhost_delivery_profile': 'selfhost-scalar-shared-v1'},
            {**CHOICE, 'selfhost_delivery_profile': 'selfhost-scalar-shared-v1',
             'selfhost_execution_profile': 'selfhost-scalar-shared-execution-v1'}]
        for selected in choices:
            choice = (' \n' + json.dumps(selected, indent=2) + '\t ').encode()
            with self.subTest(selected=selected):
                count, raw = self.invoke(request(choice=choice))
                expected = bound.frozen_config(b'/owned/source', choice, PINS[64:96], RUNNER)
                self.assertEqual((count, raw), (len(expected), expected))

    def test_only_worker_source_slot_is_bound_and_all_supervisor_bytes_affect_pin(self):
        _, original = self.invoke()
        for offset in (0, 32, 96):
            changed = bytearray(PINS)
            changed[offset] ^= 1
            self.assertEqual(self.invoke(request(pins=bytes(changed)))[1], original)
        pins = PINS[:64] + b'x' * 32 + PINS[96:]
        self.assertNotEqual(self.invoke(request(pins=pins))[1], original)
        runner = RUNNER[:-1] + bytes([RUNNER[-1] ^ 1])
        changed = self.invoke(request(runner=runner))[1]
        self.assertEqual(changed[64:96], sha256(runner).digest())
        self.assertNotEqual(changed[64:96], original[64:96])

    def test_reused_nonzero_buffers_do_not_change_configuration(self):
        self.assertEqual(self.invoke(), self.invoke(fill=0xa5))

    def test_wrong_frame_extents_capacity_and_identity_width_are_refused(self):
        original = request()
        cases = [original[:159], original[:-1], original + b'\0', b'WRONG001' + original[8:],
                 request(pins=PINS[:-1]), request(pins=PINS + b'\0'),
                 request(runner=RUNNER[:-1]), request(choice=b''), request(root=b'')]
        for offset, value in ((8, 4096), (16, 16385), (24, 262145),
                              (8, (1 << 64) - 1), (16, (1 << 64) - 1)):
            changed = bytearray(original)
            struct.pack_into('<Q', changed, offset, value)
            cases.append(bytes(changed))
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.invoke(raw)[0], author.REFUSALS['frame'])
        self.assertEqual(self.invoke(output_size=author.OUTPUT_BYTES - 1)[0], author.REFUSALS['frame'])
        self.assertEqual(self.invoke(work_size=author.WORKSPACE_BYTES - 1)[0], author.REFUSALS['frame'])

    def test_source_root_keeps_existing_normal_path_utf8_and_source_join_bounds(self):
        roots = [b'relative', b'/a/', b'/a//b', b'/a/./b', b'/a/../b', b'/a\0b',
                 b'/a/\xff', b'/a/\xc0\xaf', b'/a/\xed\xa0\x80', b'/' + b'a' * 4094]
        for root in roots:
            with self.subTest(root=root[:32]):
                self.assertEqual(self.invoke(request(root=root))[0], author.REFUSALS['root'])

    def test_closed_selection_missing_pin_bad_path_unknown_fields_and_profiles_refuse(self):
        values = [{}, {'selfhost_compiler_manifest': CHOICE['selfhost_compiler_manifest']},
            {**CHOICE, 'selfhost_compiler_sha256': 'G' * 64},
            {**CHOICE, 'selfhost_compiler_manifest': 'relative/manifest'},
            {**CHOICE, 'selfhost_compiler_manifest': '/a/../manifest'},
            {**CHOICE, 'unexpected_authority': True},
            {**CHOICE, 'selfhost_execution_profile': 'selfhost-scalar-shared-execution-v1'},
            {**CHOICE, 'selfhost_delivery_profile': 'leaf-v1'}]
        malformed = [json_bytes(value) for value in values]
        malformed += [json_bytes(CHOICE)[:-1] + b',"selfhost_compiler_sha256":"' + b'ab' * 32 + b'"}',
                      json_bytes(CHOICE) + b'garbage', b'[]']
        for index, choice in enumerate(malformed):
            with self.subTest(index=index):
                self.assertEqual(self.invoke(request(choice=choice))[0], author.REFUSALS['selection'])

    def test_selection_upper_bound_is_kept_without_changing_native_owner_limit(self):
        choice = json_bytes(CHOICE)
        accepted = choice + b' ' * (16384 - len(choice))
        count, raw = self.invoke(request(choice=accepted))
        self.assertEqual(count, 128 + len(b'/owned/source') + 16384 + len(RUNNER))
        self.assertEqual(raw, bound.frozen_config(b'/owned/source', accepted, PINS[64:96], RUNNER))
        self.assertEqual(self.invoke(request(choice=accepted + b' '))[0], author.REFUSALS['frame'])


class SelectedCompilerInstallationDagTests(unittest.TestCase):
    def test_only_retained_native_products_and_explicit_operator_inputs_are_imported(self):
        recipe = install.build_recipe(root=BASE_ROOT)
        imports = {payload.decode() for op, _, _, payload in recipe.nodes if op == 11}
        self.assertEqual(imports, {*install.INPUTS, *install.IMAGES,
            'worker-identity-pins.bin', 'hia-subprocess', 'selfhost.image.bin',
            'hia-worker-selected-compiler-pack'})
        self.assertEqual(tuple(recipe.published), install.OUTPUTS)
        publications = [node for node in recipe.nodes if node[0] == 20]
        self.assertEqual([node[2][1] for node in publications], [0o400, 0o500])
        self.assertTrue(all(node[2][2] for node in publications))
        self.assertIn((9, 0, (recipe.source_views[bound.ADAPTER],),
            sha256((BASE_ROOT / bound.ADAPTER).read_bytes()).digest()), recipe.nodes)

    def test_existing_bound_hia_packer_and_full_byte_comparison_agree(self):
        program = assemble_program((ROOT / author.SOURCE).read_bytes())
        _, configuration = run_policy(program, request(), author.OUTPUT_BYTES, author.WORKSPACE_BYTES)
        images = (b'\xb8\x01\x00\x00\x00\xc3', b'\xb8\x02\x00\x00\x00\xc3',
                  b'\xb8\x03\x00\x00\x00\xc3')  # Distinct explicit component byte fixtures.
        frame = (struct.pack('<8s4Q', bound.PACKER_MAGIC, *map(len, (*images, configuration)))
                 + b''.join((*images, configuration)))
        packer = assemble_program((BASE_ROOT / bound.PACKER_SOURCE).read_bytes())
        count, actual = run_policy(packer, frame, 2 << 20, 16)
        prefix, holes, _ = template(BASE_ROOT, bound.ADAPTER, bound.CALLS)

        class ValueRecipe:
            def literal(self, value): return value
            def concat(self, *parts): return b''.join(parts)
            def length(self, value): return struct.pack('<Q', len(value))
            def q(self, *values): return struct.pack('<' + 'Q' * len(values), *values)
            def node(self, op, args):
                if op == 15:
                    value, at, size = args
                    return value[at:at + size]
                if op == 8:
                    if args[0] != args[1]:
                        raise AssertionError('complete native template comparison failed')
                    return 0
                raise AssertionError('unexpected test dataflow operation')

        expected = install.expected_bound_elf(ValueRecipe(), images, configuration, prefix, holes)
        self.assertEqual((count, actual), (len(expected), expected))
        independent = bytearray(prefix + b''.join(images) + struct.pack('<Q', len(configuration)) + configuration)
        struct.pack_into('<2Q', independent, 96, len(independent), len(independent))
        for name, index in bound.CALLS:
            struct.pack_into('<i', independent, holes[name],
                len(prefix) + sum(map(len, images[:index])) - holes[name] - 4)
        self.assertEqual(expected, independent)

    def test_retired_protocol_cannot_publish_selected_material(self):
        from types import SimpleNamespace
        with self.assertRaisesRegex(ValueError, 'native Worker protocol 03'):
            install.publish_selected_compiler(SimpleNamespace(protocol=SimpleNamespace(number='02')))


if __name__ == '__main__':
    unittest.main()
