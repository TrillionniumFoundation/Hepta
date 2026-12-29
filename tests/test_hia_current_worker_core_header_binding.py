"""Actual current Core header predicates and their precise source relation."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import hia_current_worker_core_header_binding as binding
from tools import hia_current_worker_core_layout as layout
from tools import hia_current_worker_core_static as static

ROOT = Path(__file__).resolve().parents[1]

class CurrentCoreHeaderBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = (ROOT / binding.CORE).read_bytes()
        cls.fixed = (ROOT / binding.POLICY).read_bytes()
        cls.original = binding.original_source(cls.fixed)
        cls.before = assemble_program(cls.original)
        cls.after = assemble_program(cls.fixed)

    def invoke(self, program, name, raw, *, kind=None, index=None, size=None):
        machine = _Machine(program, 10000, 0, None, 256)
        owner = _Owner(-1, bytearray(raw))
        view = _View(owner, False)
        args = [view, 0, len(raw) if size is None else size]
        if kind is not None:
            args = [kind, index, *args]
        result = machine.invoke(machine.functions[name], args)
        self.assertEqual(bytes(owner.data), raw)
        self.assertTrue(owner.active)
        self.assertFalse(machine.owners)
        self.assertEqual(machine.loans_started, machine.loans_ended)
        self.assertLessEqual(machine.steps, 10000)
        return result[0]

    def test_complete_source_migration_is_reversible_and_idempotent(self):
        self.assertEqual(sha256(self.original).hexdigest(), binding.ORIGINAL_SHA256)
        self.assertEqual(sha256(self.fixed).hexdigest(), binding.CURRENT_SHA256)
        self.assertEqual(binding.bind(self.original, self.core), self.fixed)
        self.assertEqual(binding.bind(self.fixed, self.core), self.fixed)

    def test_only_one_canonical_core_literal_changes(self):
        before, after = self.before.as_dict(), self.after.as_dict()
        expected = deepcopy(before)
        selected = next(f for f in expected['functions'] if f['name'] == 'f32')
        literal = next(op for block in selected['blocks'] for op in block['ops']
                       if op['out'] and op['out'][0]['name'] == 'v33')
        self.assertEqual(literal['op'], 'const')
        self.assertEqual(literal['attrs'], {'value': 2322017024661877351})
        literal['attrs']['value'] = int.from_bytes(binding.HEADER[24:32], 'little')
        self.assertEqual(after, expected)

    def test_reproduces_the_actual_rejected_current_core_input(self):
        self.assertEqual(self.invoke(self.before, 'f32', self.core), 0)
        self.assertEqual(self.invoke(self.after, 'f32', self.core), 1)
        self.assertEqual(self.invoke(self.before, 'f29', self.core, kind=12, index=0), 0)
        self.assertEqual(self.invoke(self.after, 'f29', self.core, kind=12, index=0), 1)

    def test_every_selected_static_product_source_matches_its_actual_predicate(self):
        for kind in ('emit_object', 'import_assembly', 'packed_exec'):
            paths = (layout.ARGUMENT_PAYLOAD,) if kind == 'packed_exec' else static.source_paths(kind, layout.PROGRAMS[kind][1])
            for index, path in enumerate(paths):
                with self.subTest(kind=kind, index=index, path=path):
                    raw = (ROOT / path).read_bytes()
                    self.assertEqual(self.invoke(self.after, 'f29', raw,
                        kind=static.ROLE_ORDER.index(kind) + 1, index=index), 1)

    def test_each_changed_header_byte_is_refused(self):
        for at in range(len(binding.HEADER)):
            changed = bytearray(self.core); changed[at] ^= 1
            with self.subTest(offset=at):
                self.assertEqual(self.invoke(self.after, 'f32', bytes(changed)), 0)

    def test_all_truncated_headers_refuse_before_any_buffer_access(self):
        for size in range(len(binding.HEADER)):
            with self.subTest(size=size):
                self.assertEqual(self.invoke(self.after, 'f32', self.core[:size]), 0)

    def test_unselected_version_remains_refused(self):
        changed = self.core.replace(b'hepta.hia.program.v8 core_admission\n',
                                    b'hepta.hia.program.v9 core_admission\n', 1)
        self.assertEqual(self.invoke(self.after, 'f32', changed), 0)
        with self.assertRaises(ValueError):
            binding.bind(self.fixed, changed)

    def test_unrelated_policy_mutation_is_not_rebound(self):
        for changed in (self.fixed + b'\n', self.fixed.replace(b'"value":16}', b'"value":17}', 1)):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                binding.bind(changed, self.core)

    def invoke_link(self, program, raw, source_id=53):
        machine = _Machine(program, 10000, 0, None, 256)
        owner = _Owner(-1, bytearray(raw))
        result = machine.invoke(machine.functions['source_header'],
                                [_View(owner, False), 0, len(raw), source_id])[0]
        self.assertEqual(bytes(owner.data), raw)
        self.assertTrue(owner.active)
        self.assertFalse(machine.owners)
        self.assertEqual(machine.loans_started, machine.loans_ended)
        self.assertLessEqual(machine.steps, 10000)
        return result

    def test_link_binding_is_reversible_and_idempotent_with_exact_canonical_delta(self):
        fixed = (ROOT / binding.LINK_POLICY).read_bytes()
        original = binding.original_source(fixed, linked=True)
        self.assertEqual(sha256(original).hexdigest(), binding.LINK_ORIGINAL_SHA256)
        self.assertEqual(sha256(fixed).hexdigest(), binding.LINK_CURRENT_SHA256)
        self.assertEqual(binding.bind(original, self.core, linked=True, stream=(ROOT / binding.STREAM).read_bytes()), fixed)
        self.assertEqual(binding.bind(fixed, self.core, linked=True, stream=(ROOT / binding.STREAM).read_bytes()), fixed)
        expected = assemble_program(original).as_dict()
        for name, value in (('source_header_2', 'v225'), ('source_header_6', 'v126'),
                            ('source_header_8', 'v105')):
            function = next(f for f in expected['functions'] if f['name'] == name)
            literal = next(op for block in function['blocks'] for op in block['ops']
                           if op['out'] and op['out'][0]['name'] == value)
            self.assertEqual(literal['op'], 'const')
            self.assertEqual(literal['attrs'], {'value': 2322017024661877351})
            literal['attrs']['value'] = int.from_bytes(binding.HEADER[24:32], 'little')
        self.assertEqual(assemble_program(fixed).as_dict(), expected)

    def test_link_reproduces_current_core_refusal_and_checks_every_header_boundary(self):
        fixed = (ROOT / binding.LINK_POLICY).read_bytes()
        before = assemble_program(binding.original_source(fixed, linked=True))
        after = assemble_program(fixed)
        self.assertEqual(self.invoke_link(before, self.core), 0)
        self.assertEqual(self.invoke_link(after, self.core), 1)
        for at in range(len(binding.HEADER)):
            changed = bytearray(self.core); changed[at] ^= 1
            with self.subTest(changed_byte=at):
                self.assertEqual(self.invoke_link(after, bytes(changed)), 0)
            with self.subTest(truncated_bytes=at):
                self.assertEqual(self.invoke_link(after, self.core[:at]), 0)
        changed = self.core.replace(b'hepta.hia.program.v8 core_admission\n',
                                    b'hepta.hia.program.v9 core_admission\n', 1)
        self.assertEqual(self.invoke_link(after, changed), 0)
        with self.assertRaises(ValueError):
            binding.bind(fixed, changed, linked=True, stream=(ROOT / binding.STREAM).read_bytes())

    def test_every_selected_linked_product_source_matches_its_actual_role(self):
        from tools import hia_current_worker_core_products as products
        program = assemble_program((ROOT / binding.LINK_POLICY).read_bytes())
        for kind in products.LINK_KINDS:
            role = layout.NOMINAL_ADAPTER_ROLES['tools/hia_core_edit_' + kind + '.S'][1]
            first_source = 3 if kind == 'query' else 2
            for index, path in enumerate(products.payloads(kind), first_source):
                with self.subTest(kind=kind, part=index, path=path):
                    machine = _Machine(program, 10000, 0, None, 256)
                    source_id = machine.invoke(machine.functions['role_part'], [role, index])[0]
                    self.assertTrue(16 <= source_id <= 71)
                    self.assertEqual(self.invoke_link(program, (ROOT / path).read_bytes(), source_id), 1)

    def test_link_unrelated_source_and_unselected_binding_are_refused(self):
        fixed = (ROOT / binding.LINK_POLICY).read_bytes()
        for changed in (fixed + b'\n', fixed.replace(b'"value":16}', b'"value":17}', 1)):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                binding.bind(changed, self.core, linked=True, stream=(ROOT / binding.STREAM).read_bytes())
        for source, linked in ((fixed, False), (self.fixed, True)):
            with self.assertRaises(ValueError):
                binding.bind(source, self.core, linked=linked,
                             stream=(ROOT / binding.STREAM).read_bytes() if linked else None)
        stream = (ROOT / binding.STREAM).read_bytes()
        changed = stream.replace(b'hepta.hia.program.v8 sha256_stream\n',
                                 b'hepta.hia.program.v9 sha256_stream\n', 1)
        with self.assertRaises(ValueError):
            binding.bind(fixed, self.core, linked=True, stream=changed)
        with self.assertRaises(ValueError):
            binding.bind(fixed, self.core, linked=True, stream=None)


if __name__ == '__main__':
    unittest.main(verbosity=2)
