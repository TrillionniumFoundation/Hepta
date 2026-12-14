"""Preserve source refusals and exact reference fixtures while reducing work."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from hepta import hia_agent_assembly as assembly
from tools import hia_selfhost_names as names


class SourceControlEquivalenceTests(unittest.TestCase):
    def test_forbidden_set_is_exact_over_all_unicode_codepoints(self):
        text = ''.join(chr(value) for value in range(0x110000))
        expected = [chr(value) for value in range(32) if value not in (9, 10, 13)]
        expected.append('\ufeff')
        self.assertEqual(assembly._SOURCE_CONTROL.findall(text), expected)

    def test_utf8_allowed_control_and_non_ascii_bytes_are_unchanged(self):
        for text in ('', '\t', 'a\r\nb\n', 'a\r', 'a\u0085b\u2028c\u2029d',
                     '汉字\u007f\ufffe\U0010ffff', 'a' * assembly.MAX_LINE_BYTES):
            raw = text.encode('utf-8')
            for value in (text, raw):
                with self.subTest(value=repr(value)[:80]):
                    self.assertEqual(assembly._source(value), (raw, text.split('\n')))

    def assert_rejected(self, source, message, *, line=None, code='E_HIA_ASSEMBLY'):
        with self.assertRaises(assembly.HIAAssemblyRejected) as result:
            assembly._source(source)
        self.assertEqual(str(result.exception), code + ': ' + message)
        self.assertEqual(result.exception.code, code)
        self.assertEqual(result.exception.line, line)
        self.assertEqual(result.exception.phase, 'syntax')

    def test_control_refusals_and_order_relative_to_other_source_gates(self):
        forbidden = [chr(value) for value in range(32) if value not in (9, 10, 13)] + ['\ufeff']
        for char in forbidden:
            # Invalid CRLF earlier in the same source must not win over the
            # original whole-source control-character refusal.
            text = 'a\rb\n' + char
            for value in (text, text.encode('utf-8')):
                with self.subTest(codepoint=ord(char), kind=type(value).__name__):
                    self.assert_rejected(value, 'unsupported control character or byte-order mark')
        self.assert_rejected('\x00\ud800', 'source is not valid UTF-8')
        self.assert_rejected(b'\x00\xff', 'source is not valid UTF-8')
        self.assert_rejected('a\rb', 'line 1: carriage return must be part of CRLF', line=1)
        with patch.object(assembly, 'MAX_SOURCE_BYTES', 1):
            self.assert_rejected('\x00a', 'source exceeds byte budget', code='E_HIA_ASSEMBLY_LIMIT')
            self.assert_rejected('é', 'source exceeds byte budget', code='E_HIA_ASSEMBLY_LIMIT')
        with patch.object(assembly, 'MAX_LINES', 1):
            self.assert_rejected('a\n\x00', 'unsupported control character or byte-order mark')
            self.assert_rejected('a\nb', 'source exceeds line budget', code='E_HIA_ASSEMBLY_LIMIT')
        with patch.object(assembly, 'MAX_LINE_BYTES', 1):
            self.assert_rejected('aa\x00', 'unsupported control character or byte-order mark')
            self.assert_rejected('a\r', 'line 1: line exceeds byte budget', line=1,
                                 code='E_HIA_ASSEMBLY_LIMIT')


class ReferenceFixturePreservationTests(unittest.TestCase):
    def test_function_name_table_matches_generated_and_checked_in_source_order(self):
        from tools import generate_hia_selfhost as generator
        from tools.qualify_hia_selfhost import SOURCE
        generated, expected = generator.document()
        actual = generator.function_names()
        self.assertEqual(actual, expected)
        self.assertEqual(list(actual.values()), [fn['name'] for fn in generated['functions']])
        checked_in = assembly.assemble_program(SOURCE.read_bytes()).as_dict()
        self.assertEqual(list(actual.values()), [fn['name'] for fn in checked_in['functions']])
        # Each invocation reads current authoring text; no compiler document,
        # admission, previous result or function-number table is cached.
        import ast
        source = generator.source_program()
        nodes = ast.parse(source).body
        expected_order = [node.name for node in nodes]
        with patch.object(generator, 'Builder', side_effect=AssertionError('unused CFG built')), \
                patch.object(generator, 'compact_authoring_cfg',
                             side_effect=AssertionError('unused CFG verified')):
            first = generator.function_names()
            second = generator.function_names()
        self.assertEqual(list(first), expected_order)
        first['caller_edit'] = 'f999'
        self.assertEqual(second, actual)
        # Reordering source definitions must change their numbers exactly as
        # document() would, including the original compile-first restriction.
        changed = [nodes[0], nodes[-1], *nodes[1:-1]]
        with patch.object(generator, 'source_program', return_value='\n'.join(ast.unparse(n) for n in changed)):
            self.assertEqual(generator.function_names(),
                             {n.name: 'f' + str(i) for i, n in enumerate(changed)})
        with patch.object(generator, 'source_program', return_value='\n'.join(ast.unparse(n) for n in nodes[1:])):
            with self.assertRaises(AssertionError):
                generator.function_names()

    def test_complete_compiler_renames_keep_original_and_modified_bytes(self):
        # Keep the c80eb2e identities attached to their actual historical inputs.
        # Both input variants and the whole function map are frozen test data;
        # live mutate_compiler() reads the current contract's symbol table.
        import gzip
        from pathlib import Path
        from tools.generate_hia_selfhost import document
        from tools.qualify_hia_selfhost import SOURCE, mutate_compiler

        fixture_path = Path(__file__).resolve().parent / 'fixtures' / 'hia_compiler_rename_reference.json.gz'
        compressed = fixture_path.read_bytes()
        self.assertEqual(sha256(compressed).hexdigest(),
                         '0bfb03e219dc31352ae92e22288139e66e1c00ab4a4861648b54712c8e213069')
        fixture = json.loads(gzip.decompress(compressed))
        self.assertEqual(fixture['schema'], 'hepta.hia.compiler-rename-reference.v1')
        self.assertEqual(fixture['source_commit'], '6923b86d9a007aa15b9a5803b35c0f288590dfd2')
        self.assertEqual(fixture['historical_algorithm_commit'], 'c80eb2ecc5d08421a3d124c879edb33cefff2267')
        self.assertEqual(fixture['original_source_git_blob'], '8471227648daffef977be26ad6b55395677cdc12')
        self.assertEqual(fixture['generator_git_blob'], '36f1932306a324ef3a2783b66ab48dece029597d')
        historical_mapping = fixture['function_mapping']
        self.assertEqual(len(historical_mapping), 125)
        encoded_mapping = (json.dumps(historical_mapping, sort_keys=True, separators=(',', ':')) + '\n').encode()
        self.assertEqual(sha256(encoded_mapping).hexdigest(),
                         '62bae0752472b42925bb380df4731fd29da618253acdcc8dc5b63886a1d50531')
        self.assertEqual([row['label'] for row in fixture['cases']], ['original', 'modified'])
        historical = {row['label']: row for row in fixture['cases']}
        # These four original golden identities and the original byte length
        # are unchanged. The historical oracle still covers every compiler
        # function, SSA use, formal return origin, block, entry and edge.
        cases = (
            ('original', 'b23924a2817e384a6597a7ed97a8ebe521f8402bc0f3d6ebc8593cb5b3750029',
             'b9fab42fc7ab22ff19525cf0bc0b3dc7e92511ac12d51df038a608412902a7f1',
             'bbd534f4799bc2fc76e787e21ba7a8cab79b4d3e38e2b41bbd22a1decb316063'),
            ('modified', '07957626a208ee3e873540b24cdd0a40adcbcc55de47914692fcf5e31de58661',
             '25dd7b4753da78c3ee0f04a8f98e87e04859f2d67d9255c562e17a7ef406cb96',
             'b99ab525232bc54a6919ae057ae0da8745ab47f576e3d9435c6b98b4dfb59d6d'),
        )
        for label, input_hash, source_hash, core_hash in cases:
            with self.subTest(scope='historical', source=source_hash):
                actual = historical[label]['source_utf8'].encode('utf-8')
                self.assertEqual(len(actual), 462153)
                self.assertEqual(historical[label]['source_sha256'], input_hash)
                self.assertEqual(sha256(actual).hexdigest(), input_hash)
                rendered = names.renamed_compiler(actual, historical_mapping)
                self.assertEqual(len(rendered), 769584)
                self.assertEqual(sha256(rendered).hexdigest(), source_hash)
                self.assertEqual(assembly.assemble_program(rendered).sha256, core_hash)

        # Check the entire current compiler with the original public three-pass
        # transformation. Each public pass retains its complete Core admission;
        # the composed function is never used to generate its own expectation.
        _, table = document()
        current_mapping = {number: name for name, number in table.items()}
        source = SOURCE.read_bytes()
        for label, actual in (('original', source), ('modified', mutate_compiler(source))):
            with self.subTest(scope='current', compiler=label):
                reference = names.renamed_blocks(
                    names.renamed_values(names.renamed_source(actual, current_mapping)))
                rendered = names.renamed_compiler(actual, current_mapping)
                self.assertEqual(rendered, reference)
                self.assertEqual(assembly.assemble_program(rendered).sha256,
                                 assembly.assemble_program(reference).sha256)

    def test_composed_renames_cannot_admit_an_invalid_final_program(self):
        source = (b'hia-asm.v1 hepta.hia.program.v8 fixture\n'
                  b'fn first() -> (u32) effects() entry(start)\nblock start()\n'
                  b'  result:u32 = call() {"function":"second"}\n  ret(result)\nend\n'
                  b'fn second() -> (u32) effects() entry(start)\nblock start()\n'
                  b'  result:u32 = const() {"value":7}\n  ret(result)\nend\n')
        for mapping in ({'first': 'same', 'second': 'same'},
                        {'first': 'valid', 'second': '__hia_reserved'},
                        {'first': 'valid', 'second': 'invalid-name'}):
            with self.subTest(mapping=mapping), self.assertRaises(assembly.HIAProgramRejected):
                names.renamed_compiler(source, mapping)

    def test_complete_changed_fixture_outputs_match_prior_reference_bytes(self):
        # Captured from bfea47b before changing construction. The SHA covers
        # every source, input, output, case name, refusal expectation and order;
        # no qualification result or VerifiedProgram is reused by the builder.
        expected = {
            'cases': (34, '765368987b8b0718e3bf60552698c9c4a4b8256f33f795271952e5cb46befc8f'),
            'value_cases': (28, '563e9a9dfef86adfd1658592d2f1b65666951a3dc6d9700cd83862f8d63a05ca'),
            'value_refusals': (10, '81618ca2cc4edb95ce7c597d3477e49eb6acc05fbfecd59667bc949bbbcc6160'),
            'block_cases': (24, 'bb385be6ec8d3b1e9cd7162b51366b95add3ce2be4af5bea6a34e6494ab2e61a'),
            'block_refusals': (9, '6740abddc19e0c970251d6cf04cf3b312edfb431095f6a1b376eed38742db828'),
        }
        for name, (count, digest) in expected.items():
            with self.subTest(builder=name):
                rows = getattr(names, name)()
                self.assertEqual(len(rows), count)
                self.assertEqual(len({row['id'] for row in rows}), count)
                encoded = json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()
                self.assertEqual(sha256(encoded).hexdigest(), digest)


class AssemblyConstructionBoundaryTests(unittest.TestCase):
    def test_batch_construction_cannot_admit_a_bad_helper(self):
        from tools.hia_selfhost_batch import batch_cases
        from tools import hia_selfhost_signed_cases as signed
        case = next(row for row in signed.unbatched_cases()
                    if row['program'] == 'i8-unit-tuple')
        case['source'] = case['source'].replace('ret(v1,v0)', 'ret(missing,v0)')
        original = deepcopy(case)
        with patch.object(assembly, 'verify_program',
                          side_effect=AssertionError('fixture admitted Core')):
            result = batch_cases([case])
        self.assertEqual(case, original)
        self.assertEqual(len(result), 1)
        self.assertIs(type(result[0]['source']), str)
        self.assertIn('ret(missing,v0)', result[0]['source'])
        # The unchanged consuming witness still performs full public admission.
        with patch.object(signed, 'cases', return_value=result):
            with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
                signed.independent_reference()
        self.assertEqual((caught.exception.code, caught.exception.phase),
                         ('E_HIA_SSA', 'core_verification'))

    def test_private_syntax_documents_are_fresh_and_grant_no_admission(self):
        from tests.test_hia_agent_assembly import SOURCE
        from hepta.hia_program import VerifiedProgram
        source = SOURCE.replace('ret(answer)', 'ret(missing)').encode()
        with patch.object(assembly, 'verify_program', side_effect=AssertionError('construction admitted Core')):
            first = assembly._parse_assembly_document(source)
            second = assembly._parse_assembly_document(source)
            before = deepcopy(first)
            text = assembly._render_assembly_document(first)
            self.assertEqual(first, before)
        self.assertIs(type(first), dict)
        self.assertNotIsInstance(first, VerifiedProgram)
        self.assertEqual(text.encode(), source)
        first['functions'][0]['params'][0]['name'] = 'changed'
        first['functions'][0]['blocks'][0]['ops'][0]['attrs']['mode'] = 'checked'
        self.assertEqual(second, before)
        self.assertEqual(source, SOURCE.replace('ret(answer)', 'ret(missing)').encode())
        with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
            assembly.assemble_program(text)
        self.assertEqual((caught.exception.code, caught.exception.phase), ('E_HIA_SSA', 'core_verification'))
        with self.assertRaises(assembly.HIAProgramRejected):
            assembly.render_assembly(second)
        forged = VerifiedProgram(json.dumps(second).encode())
        with self.assertRaises(assembly.HIAProgramRejected):
            assembly.render_assembly(forged)

    def test_public_assemble_and_render_keep_each_complete_admission(self):
        from tests.test_hia_agent_assembly import SOURCE
        reference = assembly.verify_program
        with patch.object(assembly, 'verify_program', wraps=reference) as verifier:
            checked = assembly.assemble_program(SOURCE)
            self.assertEqual(verifier.call_count, 1)
        for value in (checked, checked.as_dict()):
            with self.subTest(kind=type(value).__name__), patch.object(
                    assembly, 'verify_program', wraps=reference) as verifier:
                self.assertEqual(assembly.render_assembly(value), SOURCE)
                self.assertEqual(verifier.call_count, 2)
        changed = SOURCE.replace('ret(answer)', 'ret(a64)')
        with patch.object(assembly, '_render_assembly_document', return_value=changed), patch.object(
                assembly, 'verify_program', wraps=reference) as verifier:
            with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
                assembly.render_assembly(checked)
            self.assertEqual(verifier.call_count, 2)
        self.assertEqual((caught.exception.code, caught.exception.phase),
                         ('E_HIA_ASSEMBLY_ROUNDTRIP', 'representation'))

    def test_public_render_keeps_detached_input_during_spelling(self):
        from tests.test_hia_agent_assembly import SOURCE
        document = assembly._parse_assembly_document(SOURCE)
        # Caller-owned aliases cannot become the representation being emitted.
        document['functions'][0]['blocks'][0]['params'] = document['functions'][0]['params']
        render = assembly._render_assembly_document
        def mutate_caller(data):
            document['functions'][0]['params'][0]['name'] = 'changed_after_admission'
            self.assertEqual(data['functions'][0]['params'][0]['name'], 'a')
            return render(data)
        with patch.object(assembly, '_render_assembly_document', side_effect=mutate_caller):
            self.assertEqual(assembly.render_assembly(document), SOURCE)

    def test_private_fixture_transformations_do_not_issue_verified_authority(self):
        from tests.test_hia_agent_assembly import SOURCE
        source = SOURCE.replace('exports(total)\n', '').encode()
        original = bytes(source)
        mapping = {'total': 'renamed'}
        spellings = ['left', 'right', 'wide_left', 'wide_right', 'answer']
        with patch.object(assembly, 'verify_program', side_effect=AssertionError('fixture admitted Core')):
            function = names._construct_renamed_source(source, mapping)
            values = names._construct_renamed_values(source, spellings)
            blocks = names._construct_renamed_blocks(source, ['start'])
            reordered = names._construct_reordered_blocks(source)
        self.assertEqual((source, mapping, spellings),
            (original, {'total': 'renamed'}, ['left', 'right', 'wide_left', 'wide_right', 'answer']))
        for result in (function, values, blocks, reordered):
            self.assertIs(type(result), bytes)
            assembly.assemble_program(result)

    def test_public_fixture_transformations_still_reject_invalid_input_Core(self):
        from tests.test_hia_agent_assembly import SOURCE
        source = SOURCE.replace('exports(total)\n', '').encode()
        invalid = source.replace(b'ret(answer)', b'ret(missing)')
        transforms = (
            (names.renamed_source, names._construct_renamed_source, ({'total': 'renamed'},)),
            (names.renamed_values, names._construct_renamed_values,
             (['left', 'right', 'wide_left', 'wide_right', 'answer'],)),
            (names.renamed_blocks, names._construct_renamed_blocks, (['start'],)),
            (names.reordered_blocks, names._construct_reordered_blocks, ()),
        )
        for transform, construct, arguments in transforms:
            with self.subTest(transform=transform.__name__):
                self.assertEqual(transform(source, *arguments), construct(source, *arguments))
                with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
                    transform(invalid, *arguments)
                self.assertEqual((caught.exception.code, caught.exception.phase),
                                 ('E_HIA_SSA', 'core_verification'))
        with self.assertRaises(assembly.HIAAssemblyRejected):
            names.renamed_compiler(invalid, {'total': 'renamed'})

    def test_public_fixture_transformations_still_reject_invalid_final_Core(self):
        from tests.test_hia_agent_assembly import SOURCE
        source = SOURCE.replace('exports(total)\n', '').encode()
        for transform, arguments in (
                (names.renamed_source, ({'total': '__hia_reserved'},)),
                (names.renamed_values, (['same', 'same'],)),
                (names.renamed_blocks, (['invalid-name'],))):
            with self.subTest(transform=transform.__name__), self.assertRaises(assembly.HIAProgramRejected):
                transform(source, *arguments)


class CheckedDataReuseSourceTests(unittest.TestCase):
    """Same-call data reuse does not issue or replace Core admission."""

    @staticmethod
    def source():
        return (
            'hia-asm.v1 hepta.hia.program.v8 reuse_fixture\n'
            'fn f0(input:readbuf,output:mutbuf,workspace:mutbuf) -> (u32) '
            'effects(read,write,trap) entry(start)\n'
            'block start(input:readbuf,output:mutbuf,workspace:mutbuf)\n'
            '  result:u32 = const() {"value":1}\n'
            '  ret(result)\nend\n'
        )

    @staticmethod
    def mutable_ids(value):
        pending, seen = [value], set()
        while pending:
            item = pending.pop()
            if type(item) not in (dict, list) or id(item) in seen:
                continue
            seen.add(id(item))
            pending.extend(item.values() if type(item) is dict else item)
        return seen

    def test_primitive_pair_keeps_full_admission_and_detached_mutable_data(self):
        from hepta import hia_program as programs
        document = assembly._parse_assembly_document(self.source())
        function = document['functions'][0]
        # Caller aliases are not inherited by the detached checked document.
        function['blocks'][0]['params'] = function['params']
        reference = programs.verify_program(document)
        with patch.object(programs, '_decode', wraps=programs._decode) as decode, \
                patch.object(programs, '_verify_function', wraps=programs._verify_function) as body:
            checked, data = programs._verify_program_data(document)
        decode.assert_called_once()
        body.assert_called_once()
        self.assertEqual(checked, reference)
        self.assertEqual(data, reference.as_dict())
        self.assertTrue(self.mutable_ids(document).isdisjoint(self.mutable_ids(data)))
        data['functions'][0]['effects'].append('alloc')
        self.assertEqual(checked.as_dict(), reference.as_dict())
        second, second_data = programs._verify_program_data(document)
        self.assertEqual(second, reference)
        self.assertTrue(self.mutable_ids(data).isdisjoint(self.mutable_ids(second_data)))
        self.assertEqual(second_data, reference.as_dict())
        first_public, second_public = checked.as_dict(), checked.as_dict()
        first_public['functions'][0]['params'][0]['name'] = 'mutated_snapshot'
        self.assertEqual(second_public, reference.as_dict())
        invalid = deepcopy(document)
        invalid['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        for value in (invalid, programs.VerifiedProgram(json.dumps(invalid).encode())):
            for verify in (programs.verify_program, programs._verify_program_data):
                with self.subTest(api=verify.__name__, forged=type(value).__name__), \
                        self.assertRaises(programs.HIAProgramRejected):
                    verify(value)

    def test_composite_pairs_return_final_primitive_and_recheck_both_wire_forms(self):
        from hepta import hia_program as programs
        from tests.test_hia_program_composite import module, record
        from tests.test_hia_program import b, f, i, ret
        document = module([record('Pair', [('left', 'u64'), ('right', 'u64')])],
            f('entrypoint', [('left', 'u64'), ('right', 'u64')], ['u64'], [], [
                b('start', [('left', 'u64'), ('right', 'u64')], [
                    i('record.make', ['left', 'right'], [('pair', 'Pair')]),
                    i('record.unpack', ['pair'], [('one', 'u64'), ('two', 'u64')]),
                ], ret('one')),
            ]))
        original_public = programs.verify_program
        with patch.object(programs, 'verify_program', wraps=original_public) as public_calls:
            public = programs.verify_program(document)
        self.assertEqual(public_calls.call_count, 2)
        with patch.object(programs, 'verify_program', wraps=original_public) as public_calls:
            self.assertEqual(programs.verify_program(public), public)
        self.assertEqual(public_calls.call_count, 3)
        checked, primitive = programs._verify_program_data(document)
        self.assertEqual(checked, public)
        self.assertEqual(primitive, checked.as_dict())
        self.assertNotIn('types', primitive)
        self.assertNotEqual(primitive['schema'], document['schema'])
        self.assertIs(type(checked.structured_bytes), bytes)
        with patch.object(programs, '_decode', wraps=programs._decode) as decoded, \
                patch.object(programs, '_verify_function', wraps=programs._verify_function) as body:
            repeated, repeated_data = programs._verify_program_data(checked)
        self.assertEqual(decoded.call_count, 2)
        body.assert_called_once()
        self.assertEqual(repeated, checked)
        self.assertEqual(repeated_data, primitive)
        self.assertTrue(self.mutable_ids(primitive).isdisjoint(self.mutable_ids(repeated_data)))
        changed = deepcopy(document)
        changed['module'] = 'another_module'
        changed_structured = json.dumps(
            changed, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
        forged = (
            programs.VerifiedProgram(checked.canonical_bytes + b' ', checked.structured_bytes),
            programs.VerifiedProgram(checked.canonical_bytes, changed_structured),
        )
        for value in forged:
            for verify in (programs.verify_program, programs._verify_program_data):
                with self.subTest(api=verify.__name__), patch.object(
                        programs, '_verify_function', wraps=programs._verify_function) as body:
                    with self.assertRaises(programs.HIAProgramRejected) as error:
                        verify(value)
                    self.assertEqual(error.exception.code, 'E_HIA_CORE')
                    body.assert_called_once()
        mutable_wire = programs.VerifiedProgram(
            checked.canonical_bytes, bytearray(checked.structured_bytes))
        for verify in (programs.verify_program, programs._verify_program_data):
            with self.assertRaises(programs.HIAProgramRejected) as error:
                verify(mutable_wire)
            self.assertEqual(error.exception.code, 'E_HIA_FORMAT')

    def test_private_assembly_preserves_public_calls_and_refusal_cause_fields(self):
        from hepta import hia_program as programs
        source = self.source()
        reference = assembly.verify_program
        with patch.object(assembly, 'verify_program', wraps=reference) as public_verify:
            public = assembly.assemble_program(source)
        public_verify.assert_called_once()
        with patch.object(assembly, '_verify_program_data',
                          wraps=programs._verify_program_data) as private_verify:
            checked, data = assembly._assemble_program_data(source)
        private_verify.assert_called_once()
        self.assertEqual(checked, public)
        self.assertEqual(data, public.as_dict())
        for malformed in (source.replace('ret(result)', 'ret(missing)'),
                          source.replace('block start(', 'block invalid-name('),
                          b'\xff'):
            failures = []
            for construct in (assembly.assemble_program, assembly._assemble_program_data):
                with self.assertRaises(assembly.HIAAssemblyRejected) as error:
                    construct(malformed)
                value = error.exception
                failures.append((type(value), str(value), value.code, value.phase, value.line,
                                 type(value.__cause__), str(value.__cause__)))
            self.assertEqual(failures[0], failures[1])

    def test_selected_decoder_and_scope_keep_original_post_admission_snapshot(self):
        import os
        from hepta import hia_program as programs
        from hepta import hia_native_helpers as helpers
        from hepta import hia_json_decode_native as decoder
        source, events = self.source(), []

        class SourceDecoder:
            def decode(self, wire, **options):
                events.append((wire, dict(options)))
                selected = {name: options[name] for name in
                            ('object_pairs_hook', 'parse_int', 'parse_constant')
                            if options.get(name) is not None}
                return json.loads(wire, **selected)

        # Source-only routing probe: no native owner or image is invoked.
        with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': '/source-only-selector'},
                        clear=True), \
                patch.object(helpers, 'native_helpers_scope_active', return_value=False), \
                patch.object(decoder, 'installed_decoder', return_value=SourceDecoder()):
            with patch.object(programs, 'decode_internal_canonical',
                              wraps=programs.decode_internal_canonical) as snapshots:
                expected = assembly.assemble_program(source).as_dict()
            self.assertEqual(snapshots.call_count, 2)
            previous_events = list(events)
            events.clear()
            with patch.object(programs, 'decode_internal_canonical',
                              wraps=programs.decode_internal_canonical) as snapshots:
                checked, data = assembly._assemble_program_data(source)
            self.assertEqual(snapshots.call_count, 2)
            self.assertEqual(data, expected)
            self.assertEqual(events, previous_events)

        # Even an empty selector conservatively keeps the old snapshot path.
        # Presence is an observation, not acquired owner or concurrency custody.
        for environment, scope in (({}, True), ({'HEPTA_HIA_JSON_DECODE_MANIFEST': ''}, False)):
            with patch.dict(os.environ, environment, clear=True), \
                    patch.object(helpers, 'native_helpers_scope_active', return_value=scope), \
                    patch.object(programs, 'decode_internal_canonical',
                                      wraps=programs.decode_internal_canonical) as snapshots:
                assembly._assemble_program_data(source)
            self.assertEqual(snapshots.call_count, 2)

        marker = ValueError('selected post-admission snapshot refused')
        original = programs.decode_internal_canonical
        for construct in (lambda: assembly.assemble_program(source).as_dict(),
                          lambda: assembly._assemble_program_data(source)[1]):
            calls = []

            def refuse_second(*args, **kwargs):
                calls.append((args, kwargs))
                if len(calls) == 2:
                    raise marker
                return original(*args, **kwargs)

            with patch.dict(os.environ, {}, clear=True), \
                    patch.object(helpers, 'native_helpers_scope_active', return_value=True), \
                    patch.object(programs, 'decode_internal_canonical', side_effect=refuse_second):
                with self.assertRaises(ValueError) as error:
                    construct()
            self.assertIs(error.exception, marker)
            self.assertEqual(len(calls), 2)

    def test_resource_policy_readonly_loop_and_old_wrapper_keep_identical_refusals(self):
        from hepta import hia_program as programs
        from hepta import hia_resource_modules_v2 as resource
        checked, data = programs._verify_program_data(
            assembly._parse_assembly_document(self.source()))
        before = deepcopy(data)
        self.assertIs(resource._resource_profile_document(data), data)
        self.assertEqual(data, before)
        self.assertEqual(resource._resource_profile_source(checked), data)
        self.assertIsNot(resource._resource_profile_source(checked), data)
        variants = []
        value = deepcopy(data)
        value['exports'] = []
        variants.append(value)
        value = deepcopy(data)
        value['functions'][0]['returns'] = ['bool']
        variants.append(value)
        value = deepcopy(data)
        value['functions'][0]['effects'] = ['alloc']
        variants.append(value)
        for value in variants:
            original = deepcopy(value)
            forged = programs.VerifiedProgram(json.dumps(value).encode())
            failures = []
            for call in (lambda: resource._resource_profile_source(forged),
                         lambda: resource._resource_profile_document(value)):
                with self.assertRaises(ValueError) as error:
                    call()
                failures.append((type(error.exception), str(error.exception)))
            self.assertEqual(failures[0], failures[1])
            self.assertEqual(value, original)
        # Pure capability data is not an admission. Core still rejects a bad
        # SSA edge even if the separate capability filter accepts its shape.
        invalid = deepcopy(data)
        invalid['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        self.assertIs(resource._resource_profile_document(invalid), invalid)
        with self.assertRaises(programs.HIAProgramRejected):
            programs._verify_program_data(invalid)

    def test_adapter_rejects_invalid_linked_core_before_its_separate_policy(self):
        import ast
        import os
        from pathlib import Path
        from unittest.mock import Mock
        from hepta import hia_program as programs
        from hepta import hia_resource_modules_v2 as resource
        root = Path(__file__).resolve().parents[1]
        tree = ast.parse((root / 'tests/hia_compiler_owned_adapter.py').read_bytes())
        main = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'main')
        starts = [index for index, node in enumerate(main.body)
                  if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Name)
                  and node.value.func.id == '_verify_program_data']
        self.assertEqual(len(starts), 1)
        statements = deepcopy(main.body[starts[0]:starts[0] + 3])
        self.assertIsInstance(statements[1], ast.If)
        self.assertEqual(ast.unparse(statements[2].value),
                         '_resource_profile_document(core)')
        only = ast.Module(body=statements, type_ignores=[])
        ast.fix_missing_locations(only)
        stage = compile(only, '<actual-adapter-complete-admission-then-policy>', 'exec')
        document = assembly._parse_assembly_document(self.source())
        for valid in (True, False):
            candidate = deepcopy(document)
            if not valid:
                candidate['functions'][0]['blocks'][0]['term']['values'] = ['missing']
            policy = Mock(wraps=resource._resource_profile_document)
            namespace = {
                'json': json, 'os': os, 'core_raw': json.dumps(candidate).encode(),
                '_verify_program_data': programs._verify_program_data,
                '_resource_profile_document': policy,
                'native_helpers_scope_active': lambda: False,
            }
            with patch.dict(os.environ, {}, clear=True), patch.object(
                    programs, '_verify_function', wraps=programs._verify_function) as body:
                if valid:
                    exec(stage, namespace)
                    self.assertEqual(namespace['core'], document)
                    policy.assert_called_once()
                else:
                    with self.assertRaises(programs.HIAProgramRejected):
                        exec(stage, namespace)
                    policy.assert_not_called()
            body.assert_called_once()


if __name__ == '__main__':
    unittest.main()
