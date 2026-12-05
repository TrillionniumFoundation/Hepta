"""Independent source-graph and native release qualification entry checks."""
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from tools.qualify_hia_release_owner import inventory

ROOT = Path(__file__).resolve().parents[1]
BOOT = ROOT / 'examples/hia_bootstrap'


def decode_dag(raw):
    magic, count, expected = struct.unpack_from('<8s2Q', raw)
    if magic != b'HIASTD01' or not 0 < count <= 8192:
        raise ValueError('DAG envelope')
    at, handles, publishes, operations = 24, set(), [], []
    for _ in range(count):
        op, identity, argc, size = struct.unpack_from('<4Q', raw, at)
        at += 32
        if not 1 <= op <= 19 or argc > 132 or at + argc * 8 + size > len(raw):
            raise ValueError('DAG extent')
        args = struct.unpack_from('<' + 'Q' * argc, raw, at)
        at += argc * 8
        payload = raw[at:at + size]
        at += size
        effect = 7 <= op <= 10
        if effect != (identity == 0) or (not effect and (identity in handles or not 1 <= identity <= 2048)):
            raise ValueError('DAG result identity')
        if op in (2, 3, 13, 17):
            refs = args
        elif op in (4, 14, 15):
            refs = args[:1]
        elif op in (5, 10):
            refs = args[4 if op == 5 else 2:]
        elif op == 6:
            refs = (args[0], args[2])
        elif op == 7:
            refs = (args[0],) + ((args[1],) if args[1] else ())
            publishes.append(payload.decode('ascii'))
        elif op in (8, 9, 16, 19):
            refs = args
        elif op == 18:
            refs = args[1:6]
        else:
            refs = ()
        if any(ref not in handles for ref in refs):
            raise ValueError('forward or absent DAG reference')
        if not effect:
            handles.add(identity)
        operations.append(op)
    if at != len(raw) or len(publishes) != expected or len(set(publishes)) != expected:
        raise ValueError('DAG publication inventory')
    return publishes, operations


class NativeReleaseOwnerSourceTests(unittest.TestCase):
    def test_complete_special_graphs_have_exact_stage_outputs_and_prior_references(self):
        table = (BOOT / 'release_stage_sources.tsv').read_text('ascii').splitlines()[1:]
        outputs = {}
        for line in table:
            fields = line.split('\t')
            if fields[0] == 'output':
                outputs.setdefault(int(fields[1]), []).append(fields[2])
        expected = {
            'safe': outputs[1], 'constructor': outputs[2], 'core': outputs[3],
            'additional': [name for stage in range(4, 11) for name in outputs[stage]],
        }
        all_names = []
        for kind, names in expected.items():
            with self.subTest(kind=kind):
                actual, operations = decode_dag((BOOT / f'release_stage_{kind}.hiastd').read_bytes())
                self.assertEqual(actual, names)
                self.assertIn(10, operations)
                all_names.extend(actual)
        self.assertEqual(len(all_names), 66)
        self.assertEqual(len(set(all_names)), 66)

    def test_core_graph_retains_dynamic_codec_roundtrips_and_exact_tail_checks(self):
        _, operations = decode_dag((BOOT / 'release_stage_core.hiastd').read_bytes())
        self.assertIn(18, operations)
        self.assertIn(19, operations)
        raw = (BOOT / 'release_stage_core.hiastd').read_bytes()
        broken = bytearray(raw)
        struct.pack_into('<Q', broken, 24 + 8, 2049)
        with self.assertRaises(ValueError):
            decode_dag(broken)
        with self.assertRaises(ValueError):
            decode_dag(raw + b'trailing')

    def test_authored_core_recipe_is_the_checked_resource(self):
        from tools.generate_hia_release_core_recipe import CoreRecipe
        self.assertEqual(CoreRecipe().build().binary(), (BOOT / 'release_stage_core.hiastd').read_bytes())

    def test_authored_component_recipes_are_the_checked_resources(self):
        from importlib import import_module
        # Source authors must reproduce the actual retained graph, including
        # compiler identity, kit footers, receipt versions and product pins.
        for name in ('proof', 'value', 'program_llvm_engine',
                     'program_llvm_budget', 'program_llvm_public'):
            with self.subTest(component=name):
                author = import_module('tools.generate_hia_' + name + '_native_release')
                recipe, _, _ = author.build_recipe()
                self.assertEqual(recipe.binary(), (ROOT / author.RECIPE).read_bytes())
        from tools.generate_hia_native_controller_release import build_recipe, specifications
        controller, _ = build_recipe(specifications())
        self.assertEqual(controller.binary(),
                         (BOOT / 'release_stage_controller.hiastd').read_bytes())

    def test_inventory_keeps_every_independent_source_pin_in_byte_order(self):
        pins = {'z.hepta': sha256(b'z').hexdigest(), 'a/empty': sha256(b'').hexdigest()}
        raw = inventory(pins)
        self.assertEqual(raw[:16], struct.pack('<8sQ', b'HIASPI01', 2))
        at, observed = 16, []
        while at < len(raw):
            size, = struct.unpack_from('<Q', raw, at)
            pin = raw[at + 8:at + 40].hex()
            name = raw[at + 40:at + 40 + size].decode('ascii')
            observed.append((name, pin))
            at += 40 + size
        self.assertEqual(observed, sorted(pins.items()))
        for name in ('/absolute', '../escape', 'a//b', './same', 'a/../b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inventory({name: pins['z.hepta']})


class NativeReleaseOwnerRoleSourceTests(unittest.TestCase):
    """Keep the initial package builder distinct from final collection tools."""

    @staticmethod
    def policy():
        from tools.generate_hia_release_owner import policy_source
        namespace = dict(readbuf=bytes, mutbuf=bytearray, u64=int, u32=int,
                         byte=lambda buf, at: buf[at],
                         store=lambda buf, at, value: buf.__setitem__(at, value),
                         length=len,
                         choose=lambda condition, yes, no: yes if condition else no,
                         word_load=lambda buf, at: struct.unpack_from('<Q', buf, at)[0])
        exec(compile(policy_source(), 'release-owner-policy', 'exec'), namespace)
        return namespace

    @staticmethod
    def recipes():
        lines = (BOOT / 'release_member_sources.tsv').read_text('ascii').splitlines()
        declared = int(lines[0].split('\t')[1])
        rows = [line.split('\t') for line in lines[1:]]
        if len(rows) != declared:
            raise AssertionError('actual member inventory is incomplete')
        return rows

    @staticmethod
    def packet(rows):
        raw = bytearray(struct.pack('<8sQ', b'HIARLST1', len(rows)))
        for row in rows:
            cells = row[:2]
            for source in row[2:]:
                cells += source.split('=')
            raw.append(len(cells))
            for cell in cells:
                data = cell.encode('ascii')
                raw += bytes([len(data)]) + data
        return bytes(raw)

    def admit(self, raw, expected=205):
        policy = self.policy()
        workspace = bytearray(4194304)
        policy['constants'](workspace)
        workspace[200704:200704 + len(raw)] = raw
        struct.pack_into('<Q', workspace, 112, len(raw))
        request = bytearray(288)
        struct.pack_into('<Q', request, 120, expected)
        return policy['admit_recipes'](request, workspace)

    def test_complete_current_member_plan_admits_original_first_role(self):
        rows = self.recipes()
        self.assertEqual(len(rows), 205)
        self.assertEqual(rows[0][0], 'hia-directory-package-build')
        self.assertEqual(self.admit(self.packet(rows)), 1)

    def test_changed_first_role_order_count_duplicates_and_extents_refuse(self):
        original = self.recipes()
        for name in ('hia-directory-release-set', 'hia-directory-package-builx'):
            rows = [row[:] for row in original]
            rows[0][0] = name
            with self.subTest(first_role=name):
                self.assertEqual(self.admit(self.packet(rows)), 0)
        rows = [row[:] for row in original]
        rows[0], rows[1] = rows[1], rows[0]
        self.assertEqual(self.admit(self.packet(rows)), 0)
        rows = [row[:] for row in original]
        rows[1][0] = rows[0][0]
        self.assertEqual(self.admit(self.packet(rows)), 0)
        raw = self.packet(original)
        for changed in (raw[:-1], raw + b'\0',
                        raw[:8] + struct.pack('<Q', 0) + raw[16:],
                        raw[:8] + struct.pack('<Q', 257) + raw[16:]):
            with self.subTest(packet_bytes=len(changed), prefix=changed[:16].hex()):
                self.assertEqual(self.admit(changed), 0)
        self.assertEqual(self.admit(raw, expected=203), 0)
        self.assertEqual(self.admit(raw, expected=0), 1)

    def test_final_frame_requires_the_later_collection_directory(self):
        products, _ = decode_dag((BOOT / 'release_stage_collection.hiastd').read_bytes())
        self.assertIn('hia-directory-release-set', products)
        policy = self.policy()
        for name, accepted in (('hia-directory-release-set', 1),
                               ('hia-directory-package-build', 0)):
            with self.subTest(final_directory_role=name):
                workspace = bytearray(4194304)
                policy['constants'](workspace)
                roles = ('hia-release-set-finalize', name, 'hia-release-set',
                         'hia-subprocess-set')
                struct.pack_into('<Q', workspace, 1599904, len(roles))
                for index, role in enumerate(roles):
                    data = role.encode('ascii')
                    at = 1600000 + index * 160
                    struct.pack_into('<3Q', workspace, at, 10 + index, 176, len(data))
                    workspace[at + 32:at + 32 + len(data)] = data
                struct.pack_into('<2Q', workspace, 1530096, 13, 176)
                struct.pack_into('<Q', workspace, 104, 1)
                artifact = b'hia-artifact'
                workspace[200704:200704 + len(artifact)] = artifact
                struct.pack_into('<4Q', workspace, 294912, 30, 176, 200704, len(artifact))
                self.assertEqual(policy['final_frame'](bytes(288), workspace), accepted)
                if accepted:
                    self.assertEqual(struct.unpack_from('<Q', workspace, 1530040)[0], 11)


if __name__ == '__main__':
    unittest.main()
