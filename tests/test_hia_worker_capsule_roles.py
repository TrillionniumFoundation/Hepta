"""Current Worker role-directory construction and preserved source domains."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WorkerCapsuleRoleDirectorySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_current_source_generation as generation
        cls.generation = generation
        cls.physical = generation.PhysicalHistory(ROOT, Path.read_bytes)
        cls.history = generation._worker_capsule_role_history_module(cls.physical)
        cls.previous, cls.review = cls.history['project'](cls.physical, generation.__dict__)
        cls.data = cls.history['relation']()
        cls.store_data = cls.history['store_module_relation']()
        if cls.previous is None:
            raise ValueError('current role-directory tests require the current source tuple')

    @classmethod
    def tearDownClass(cls):
        cls.generation._terminal_physical(cls.physical)

    def original_author(self, name):
        module = types.ModuleType('_hia_worker_capsule_original_' + Path(name).stem)
        module.__file__ = str(ROOT / name)
        exec(compile(self.previous[name], module.__file__, 'exec'), module.__dict__)
        return module

    def test_both_legacy_binding_programs_are_byte_identical(self):
        from tools import generate_hia_worker_install_bind as current
        original = self.original_author('tools/generate_hia_worker_install_bind.py')
        for protocol in ('01', '02'):
            with self.subTest(protocol=protocol):
                self.assertEqual(current.render(protocol), original.render(protocol))

    def test_both_legacy_complete_recipe_sets_are_byte_identical(self):
        from tools import generate_hia_worker_install_recipes as current
        original = self.original_author('tools/generate_hia_worker_install_recipes.py')
        for protocol in ('01', '02'):
            with self.subTest(protocol=protocol):
                before = original.recipes(protocol=protocol)
                after = current.recipes(protocol=protocol)
                self.assertEqual(set(before), set(after))
                for name in before:
                    self.assertEqual(before[name].binary(), after[name].binary(), name)

    def test_current_binding_is_the_exact_normal_author_output(self):
        from tools import generate_hia_worker_install_bind as current
        text, record = current.render('03')
        self.assertEqual((ROOT / 'examples/hia_bootstrap/source_worker_install_bind.hepta').read_bytes(), text.encode())
        self.assertEqual(record['sha256'], sha256(text.encode()).hexdigest())
        self.assertEqual(current.CAPSULE_ROLE_DIRECTORY, 'worker-capsule-roles-v1')
        original = self.original_author('tools/generate_hia_worker_install_bind.py')
        self.assertNotEqual(original.render('03')[0], text)

    def test_role_publication_has_complete_selected_products_modes_and_digests(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, publish_capsule_roles, roles
        from tools.generate_hia_worker_capsule_check import KINDS
        original_bootstrap = 'hia-agent-discovery-bootstrap-carrier'
        successor_bootstrap = 'hia-agent-discovery-bootstrap-root-v1'
        names = list(dict.fromkeys(name for kind in KINDS for name in roles(kind)))

        class Capture(WorkerRecipe):
            def __init__(self):
                super().__init__('03')
                self.imports, self.outputs = {}, []

            def import_product(self, name):
                handle = super().import_product(name)
                self.imports[handle] = name
                return handle

            def publish(self, name, value, mode=0o400, expected=0):
                self.outputs.append((name, value, mode, expected))
                super().publish(name, value, mode, expected)

        recipe = Capture()
        publish_capsule_roles(recipe)
        self.assertEqual([r[0] for r in recipe.outputs], ['worker-capsule-roles-v1/' + n for n in names])
        self.assertIn(original_bootstrap, names)
        self.assertNotIn(original_bootstrap, recipe.imports.values())
        self.assertIn(successor_bootstrap, recipe.imports.values())
        for (path, value, mode, expected), logical in zip(recipe.outputs, names):
            with self.subTest(role=logical):
                self.assertEqual(recipe.imports[value], successor_bootstrap if logical == original_bootstrap else logical)
                self.assertEqual(mode, 0o500)
                self.assertNotEqual(expected, 0)
                self.assertIn((13, expected, (value,), b''), recipe.nodes)
                self.assertIn((20, 0, (value, 0o500, expected), path.encode()), recipe.nodes)

    def test_current_entry_recipe_really_publishes_the_directory(self):
        from tools.generate_hia_worker_install_recipes import recipes, roles
        from tools.generate_hia_worker_capsule_check import KINDS
        recipe = recipes(ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', protocol='03')['entry']
        expected = list(dict.fromkeys('worker-capsule-roles-v1/' + n for k in KINDS for n in roles(k)))
        expected += ['worker-capsule-roles-v1/module-' + str(n) + '.bin' for n in range(4)]
        self.assertEqual([n for n in recipe.published if n.startswith('worker-capsule-roles-v1/')], expected)
        self.assertEqual(recipe.binary(), (ROOT / 'examples/hia_bootstrap/worker_install_entry.hiastd').read_bytes())

    def test_store_module_publication_has_the_complete_admitted_loader_closure(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe, publish_capsule_store_modules
        plan = json.loads((ROOT / 'examples/hia_bootstrap/agent_store/build-plan.json').read_bytes())
        self.assertEqual(plan['schema'], 'hepta.hia.agent-store-build-plan.v1')
        self.assertEqual([row['role'] for row in plan['modules']], list(range(4)))

        class Capture(WorkerRecipe):
            def __init__(self):
                super().__init__('03')
                self.outputs = []

            def publish(self, name, value, mode=0o400, expected=0):
                self.outputs.append((name, value, mode, expected))
                super().publish(name, value, mode, expected)

        recipe = Capture()
        publish_capsule_store_modules(recipe)
        names = ['module-' + str(n) + '.bin' for n in range(4)]
        self.assertEqual([row[0] for row in recipe.outputs],
                         ['worker-capsule-roles-v1/' + name for name in names])
        self.assertEqual(set(recipe.imports), set(names))
        for (path, value, mode, expected), name in zip(recipe.outputs, names):
            with self.subTest(module=name):
                self.assertEqual(value, recipe.imports[name])
                self.assertEqual(mode, 0o400)
                self.assertNotEqual(expected, 0)
                self.assertIn((13, expected, (value,), b''), recipe.nodes)
                self.assertIn((20, 0, (value, 0o400, expected), path.encode()), recipe.nodes)
        for protocol in ('01', '02'):
            with self.subTest(protocol=protocol), self.assertRaises(ValueError):
                publish_capsule_store_modules(WorkerRecipe(protocol))

    def test_only_current_entry_and_six_manifests_use_the_private_directory(self):
        from tools.generate_hia_worker_install_bind import policy_source
        for protocol in ('01', '02', '03'):
            text = policy_source(protocol)
            node = next(n for n in ast.parse(text).body if n.name == 'configuration')
            body = ast.get_source_segment(text, node)
            # The package digest remains an input and the Store profile remains
            # unchanged. Only the current launcher release section stops using it.
            fragment = 'hex_input(s, o, w, piece(w, 5), 32)'
            self.assertEqual(fragment in body, protocol != '03')
        from tools import generate_hia_worker_install_bind as current
        original = self.original_author('tools/generate_hia_worker_install_bind.py')
        old = ast.parse(original.policy_source('03'))
        new = ast.parse(current.policy_source('03'))
        old_profile = next(n for n in old.body if n.name == 'profile')
        new_profile = next(n for n in new.body if n.name == 'profile')
        self.assertEqual(ast.dump(old_profile, include_attributes=False), ast.dump(new_profile, include_attributes=False))

    def test_all_six_manifest_templates_and_embedded_entry_agree(self):
        # This is a source-level framing control, not native execution evidence.
        # The complete ordinary installation gate supplies the native execution.
        from tools.generate_hia_worker_install_bind import policy_source

        def write(buffer, index, value):
            buffer[index] = value & 255

        def copy(source, output, target, start, count):
            output[target:target + count] = source[start:start + count]

        for protocol in ('01', '02', '03'):
            namespace = dict(readbuf=bytes, mutbuf=bytearray, u64=int, u32=int,
                             length=len, byte=lambda b, i: b[i], store=write, copy=copy,
                             word_load=lambda b, i: struct.unpack_from('<Q', b, i)[0],
                             choose=lambda c, yes, no: yes if c else no)
            exec(compile(policy_source(protocol), '<normal-binding-source>', 'exec'), namespace)
            work, output = bytearray(2097152), bytearray(33554432)
            namespace['constants'](work)
            package = bytes(range(32))
            output[16777216 + 64:16777216 + 96] = package
            expected = 'worker-capsule-roles-v1' if protocol == '03' else 'store/' + package.hex()
            for ordinal, kind in enumerate(('read', 'readonly', 'native', 'evaluate-replay', 'evaluate-intake', 'evaluate-full'), 1):
                namespace['put'](work, 256, 0)
                self.assertEqual(namespace['manifest_template'](output, work, ordinal), 1)
                record = json.loads(bytes(output[:namespace['get'](work, 256)]))
                self.assertEqual(record['release'], expected)
                self.assertEqual(record['launcher'], 'store/' + package.hex() + '/hia-agent-' + kind + '-launcher')
            profile = b'{}\n'
            pins = b'\0' * 96 + sha256(profile).digest()
            launcher = b'\x7fELF' + b'\0' * 172
            parts = (profile, b'\0' * 40, launcher, pins, struct.pack('<Q', 0), package)
            wire = b'HIAWIB01' + struct.pack('<3Q', 3, 0, len(parts))
            wire += b''.join(struct.pack('<Q', len(p)) + p for p in parts)
            self.assertEqual(namespace['framing'](wire, work), 1)
            self.assertEqual(namespace['configuration'](wire, output, work), 1)
            at = struct.unpack_from('<Q', output, 16 + 2 * 8)[0]
            size = struct.unpack_from('<Q', output, at)[0]
            self.assertEqual(bytes(output[at + 8:at + 8 + size]), expected.encode() + b'\0')

    def test_whole_endpoints_reject_mixed_unknown_bytes_and_wrong_mode(self):
        names = set(self.data['after']) | set(self.data['support']) | set(self.store_data['after']) | {
            'tools/hia_current_source_generation.py', 'tools/hia_worker_capsule_role_history.py'}
        with tempfile.TemporaryDirectory(prefix='hia-role-history-controls-') as area:
            root = Path(area)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
                path.chmod(0o644)
            for name in self.data['files']:
                path = root / name
                correct = path.read_bytes()
                for bad in (correct + b'\n', self.previous[name]):
                    path.write_bytes(bad)
                    with self.subTest(path=name, mutation='bytes'), self.assertRaises(ValueError):
                        self.history['project'](self.generation.PhysicalHistory(root, Path.read_bytes), self.generation.__dict__)
                path.write_bytes(correct)
                path.chmod(0o600)
                with self.subTest(path=name, mutation='mode'), self.assertRaises(ValueError):
                    self.history['project'](self.generation.PhysicalHistory(root, Path.read_bytes), self.generation.__dict__)
                path.chmod(0o644)
            history = self.generation.PhysicalHistory(root, Path.read_bytes)
            self.history['project'](history, self.generation.__dict__)
            (root / 'tests/test_hia_worker_capsule_roles.py').write_bytes((root / 'tests/test_hia_worker_capsule_roles.py').read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                self.generation._terminal_physical(history)

    def test_store_module_relation_preserves_f12_and_rejects_each_complete_endpoint(self):
        names = set(self.data['after']) | set(self.data['support']) | set(self.store_data['after']) | {
            'tools/hia_current_source_generation.py', 'tools/hia_worker_capsule_role_history.py'}
        with tempfile.TemporaryDirectory(prefix='hia-store-module-history-controls-') as area:
            root = Path(area)
            actual = {name: (ROOT / name).read_bytes() for name in names}
            for name, value in actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(value)
                path.chmod(0o644)

            def history():
                return self.generation.PhysicalHistory(root, Path.read_bytes)

            for name in self.store_data['after']:
                path = root / name
                path.write_bytes(actual[name] + b'\n')
                with self.subTest(path=name, mutation='unknown complete bytes'), self.assertRaises(ValueError):
                    self.history['project'](history(), self.generation.__dict__)
                path.write_bytes(actual[name])
                path.chmod(0o600)
                with self.subTest(path=name, mutation='mode'), self.assertRaises(ValueError):
                    self.history['project'](history(), self.generation.__dict__)
                path.chmod(0o644)

            inverse = self.history['engine'](history(), self.generation.__dict__)
            previous = {name: inverse(actual[name], row, self.store_data['before'][name])
                        for name, row in self.store_data['files'].items()}
            for name, value in previous.items():
                (root / name).write_bytes(value)
                with self.subTest(path=name, mutation='mixed F12 endpoint'), self.assertRaises(ValueError):
                    self.history['project'](history(), self.generation.__dict__)
                (root / name).write_bytes(actual[name])
            for name, value in previous.items():
                (root / name).write_bytes(value)
            self.assertEqual(self.history['project'](history(), self.generation.__dict__),
                             self.history['_retained_pre_store_module_project'](history(), self.generation.__dict__))
            for name in previous:
                (root / name).write_bytes(actual[name])
            bound = history()
            self.history['project'](bound, self.generation.__dict__)
            name = 'examples/hia_bootstrap/agent_store/build-plan.json'
            (root / name).write_bytes(actual[name] + b'\n')
            with self.assertRaises(ValueError):
                self.generation._terminal_physical(bound)


if __name__ == '__main__':
    unittest.main()
