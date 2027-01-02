"""Explicit SLP selection boundaries; no linked or loaded native execution.

These controls distinguish source/decoder compatibility from solver proof.
They are newly proposed controls, not results from a previous qualification.
"""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_program_native as native
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_safe_core import _profile, _checked_shift_profile, _scalar_call_profile
from hepta.hia_safe_core_x64 import decode, SafeCoreMachineRejected
from hepta.hia_source_map import MachineSourceMapRejected


def dual_chain(*, schema=8, calls=False, checked_shift=False):
    params = [{'name': name, 'type': 'u64'} for name in ('x', 'y', 'k')]
    operations = []
    if checked_shift:
        operations.append({'op': 'const', 'args': [],
                           'out': [{'name': 'count', 'type': 'u64'}],
                           'attrs': {'value': 3}})
    for level, action in enumerate(('bit.xor', 'int.add.wrap', 'bit.xor', 'int.sub.wrap')):
        for prefix, initial in (('a', 'x'), ('b', 'y')):
            previous = initial if level == 0 else prefix + str(level - 1)
            selected = 'int.shl.checked' if checked_shift and level == 2 else action
            right = 'count' if checked_shift and level == 2 else 'k'
            operations.append({'op': selected, 'args': [previous, right],
                               'out': [{'name': prefix + str(level), 'type': 'u64'}],
                               'attrs': {}})
    operations.append({'op': 'int.add.wrap', 'args': ['a3', 'b3'],
                       'out': [{'name': 'sum', 'type': 'u64'}], 'attrs': {}})
    pair = {'name': 'pair', 'params': deepcopy(params), 'returns': ['u64'],
            'effects': ['trap'] if checked_shift else [], 'entry': 'entry',
            'blocks': [{'id': 'entry', 'params': deepcopy(params), 'ops': operations,
                        'term': {'op': 'ret', 'values': ['sum']}}]}
    functions = [pair]
    export = 'pair'
    if calls:
        entry = {'name': 'entry', 'params': deepcopy(params), 'returns': ['u64'],
                 'effects': [], 'entry': 'entry', 'blocks': [{
                     'id': 'entry', 'params': deepcopy(params), 'ops': [{
                         'op': 'call', 'args': ['x', 'y', 'k'],
                         'out': [{'name': 'result', 'type': 'u64'}],
                         'attrs': {'function': 'pair'}}],
                     'term': {'op': 'ret', 'values': ['result']}}]}
        functions, export = [entry, pair], 'entry'
    return {'schema': 'hepta.hia.program.v' + str(schema),
            'module': 'explicit_slp_selection', 'exports': [export], 'functions': functions}


class ExplicitSLPSelectionTests(unittest.TestCase):
    def test_default_keeps_original_single_and_call_source_decoder_domains(self):
        cases = [(dual_chain(schema=8), 1, False),
                 (dual_chain(schema=8), 2, False),
                 (dual_chain(schema=9), 3, False),
                 (dual_chain(schema=9, checked_shift=True), 2, True),
                 (dual_chain(schema=8, calls=True), None, False),
                 (dual_chain(schema=9, calls=True), None, False)]
        for document, version, shifts in cases:
            with self.subTest(version=version, shifts=shifts, schema=document['schema']):
                checked = verify_program(document)
                if version is None:
                    _scalar_call_profile(checked)
                elif shifts:
                    _checked_shift_profile(checked)
                else:
                    _profile(checked, profile_version=version)
                with patch('hepta.hia_u64_slp.plan_block',
                           side_effect=AssertionError('unselected planner was invoked')):
                    image = native.emit_program_machine(checked)
                self.assertEqual(image.profile, native.PROFILE)
                self.assertTrue(decode(image.text_bytes, checked_shift_forms=shifts))

    def test_explicit_sse2_does_not_widen_the_independent_decoder(self):
        checked = verify_program(dual_chain(calls=True))
        _scalar_call_profile(checked)
        scalar = native.emit_program_machine(checked)
        selected = native.emit_program_machine(checked, u64_slp='sse2')
        self.assertNotEqual(selected.text_bytes, scalar.text_bytes)
        self.assertEqual(selected.profile, native.PROFILE + '.u64-slp-sse2.v1')
        with self.assertRaisesRegex(SafeCoreMachineRejected, 'unsupported machine opcode'):
            decode(selected.text_bytes)

    def test_selection_survives_a_no_group_image_and_missing_or_wrong_compile_selection_refuses(self):
        document = dual_chain()
        function = document['functions'][0]
        function['blocks'][0]['ops'] = []
        function['blocks'][0]['term']['values'] = ['x']
        checked = verify_program(document)
        scalar = native.emit_program_machine(checked)
        selected = native.emit_program_machine(checked, u64_slp='sse2')
        self.assertEqual(scalar.object_bytes, selected.object_bytes)
        self.assertNotEqual(scalar, selected)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'must-not-exist.o'
            with patch.object(native, 'publish_verified', side_effect=AssertionError('published')):
                for image, options in ((selected, {}), (scalar, {'u64_slp': 'sse2'})):
                    with self.assertRaisesRegex(native.HIAProgramNativeRejected, 'independently reverified Core'):
                        native.compile_program_machine(image, program=checked, output=output,
                                                       kind='object', **options)
            self.assertFalse(output.exists())

    def test_explicit_map_and_lookup_use_the_same_selection(self):
        source = render_assembly(dual_chain())
        checked = assemble_program(source)
        image, mapping = native.emit_assembly_machine_with_map(source, u64_slp='sse2')
        self.assertEqual(image, native.emit_program_machine(checked, u64_slp='sse2'))
        self.assertEqual(mapping['profile'], image.profile)
        group = mapping['shared_emission_groups'][0]
        path = group['members'][1]
        found = native.locate_assembly_object_instruction(source, image.object_bytes, path,
                                                         u64_slp='sse2')
        self.assertEqual(found['u64_slp'], 'sse2')
        self.assertEqual(found['shared_range_owner']['path'], group['range_owner'])
        with self.assertRaisesRegex(MachineSourceMapRejected, 'object bytes differ'):
            native.locate_assembly_object_instruction(source, image.object_bytes, path)

    def test_invalid_values_and_mixed_profile_options_refuse(self):
        checked = verify_program(dual_chain())
        class StringSubclass(str):
            pass
        for value in (True, False, 0, 1, '', 'avx2', [], {}, StringSubclass('sse2')):
            with self.subTest(value=repr(value)):
                with self.assertRaisesRegex(native.HIAProgramNativeRejected, 'explicit sse2'):
                    native.emit_program_machine(checked, u64_slp=value)
        for options in ({'machine_plan': {}}, {'scan_simd': 'sse2'},
                        {'binary64_sse2': 'sse2'}):
            with self.assertRaisesRegex(native.HIAProgramNativeRejected, 'cannot combine'):
                native.emit_program_machine(checked, u64_slp='sse2', **options)

    def test_public_build_forwards_the_selection_to_both_producer_and_reemission(self):
        document = dual_chain()
        image, receipt = object(), {'ok': True}
        with patch.object(native, 'emit_program_machine', return_value=image) as emit, \
                patch.object(native, 'compile_program_machine', return_value=receipt) as compile_image:
            self.assertIs(native.build_program_machine(document, 'unused.o', kind='object',
                                                       u64_slp='sse2'), receipt)
        self.assertEqual(emit.call_args.kwargs['u64_slp'], 'sse2')
        self.assertEqual(compile_image.call_args.kwargs['u64_slp'], 'sse2')
        self.assertIs(compile_image.call_args.args[0], image)


if __name__ == '__main__':
    unittest.main()
