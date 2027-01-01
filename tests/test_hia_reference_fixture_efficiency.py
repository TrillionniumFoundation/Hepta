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
                self.assertEqual(names._construct_renamed_compiler(actual, historical_mapping), rendered)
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
                self.assertEqual(names._construct_renamed_compiler(actual, current_mapping), reference)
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
    def test_complete_batch_documents_match_the_original_d761_bytes(self):
        from tools import hia_selfhost_signed_cases as signed
        from tools import hia_selfhost_scalar_casts as casts
        # Captured before adding per-invocation syntax metadata. These cover
        # every source, input case, output, offset, SSA name and original order.
        for builder, count, expected in (
            (signed.cases, 52, '73b21072cc4284bc22d03a6cba2e99e04632e8329399504b414ada6f4662e577'),
            (casts.cases, 58, '42546edd23e4e9bf38884d5e4f077f119e3b7f06de9d3ebdfbe678614ee26d2e'),
        ):
            with self.subTest(builder=builder.__module__):
                rows = builder()
                raw = json.dumps(rows, sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=False, allow_nan=False).encode()
                self.assertEqual(len(rows), count)
                self.assertEqual(sha256(raw).hexdigest(), expected)

    def test_detached_compiler_document_keeps_the_same_roundtrip_and_admission(self):
        from tests.test_hia_agent_assembly import SOURCE
        source = SOURCE.replace('exports(total)\n', '').encode()
        mapping = {'total': 'renamed'}
        original = assembly.assemble_program(source)
        expected = names._construct_renamed_compiler(source, mapping)
        before = original.canonical_bytes
        with patch.object(assembly, 'verify_program',
                          side_effect=AssertionError('fixture granted Core authority')):
            actual = names._construct_renamed_compiler_document(original.as_dict(), mapping)
        self.assertEqual(actual, expected)
        self.assertEqual(original.canonical_bytes, before)
        self.assertEqual(original.as_dict()['functions'][0]['name'], 'total')
        self.assertEqual(assembly.assemble_program(actual).as_dict()['functions'][0]['name'], 'renamed')
        invalid = original.as_dict()
        invalid['functions'][0]['blocks'][0]['ops'][-1]['attrs']['unknown'] = True
        with patch.object(assembly, 'verify_program',
                          side_effect=AssertionError('fixture granted Core authority')):
            refused = names._construct_renamed_compiler_document(invalid, mapping)
        with self.assertRaises(assembly.HIAProgramRejected):
            assembly.assemble_program(refused)

    def test_batch_layout_still_rejects_shared_or_nonconstant_byte_indices(self):
        from tools.hia_selfhost_batch import batch_cases
        from tools import hia_selfhost_signed_cases as signed
        case = signed.unbatched_cases()[0]
        for mode in ('shared', 'nonconstant'):
            document = assembly._parse_assembly_document(case['source'])
            operations = document['functions'][0]['blocks'][0]['ops']
            load = next(op for op in operations if op['op'] == 'buffer.load')
            if mode == 'shared':
                duplicate = deepcopy(load)
                duplicate['out'][0]['name'] = 'v2000'
                operations.append(duplicate)
            else:
                index = load['args'][1]
                defining = next(op for op in operations
                                if any(out['name'] == index for out in op['out']))
                defining.update(op='int.add.wrap', args=[index, index], attrs={})
            changed = {**case, 'source': assembly._render_assembly_document(document)}
            with self.subTest(mode=mode), self.assertRaisesRegex(
                    ValueError, 'unshared constant usize'), patch.object(
                    assembly, 'verify_program', side_effect=AssertionError('fixture admitted Core')):
                batch_cases([changed, changed])

    def test_batch_copies_preserve_wrapper_bytes_and_detach_mutated_containers(self):
        from tools.hia_selfhost_batch import batch_cases
        source = '''hia-asm.v1 hepta.hia.program.v8 batch_copy
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u8 = buffer.load(v0,v3)
  v5:usize = const() {"value":0}
  _ = buffer.store(v1,v5,v4)
  v6:u32 = const() {"value":0}
  ret(v6)
end
'''
        # Captured with the original whole-instruction deepcopy. This also
        # freezes rebased byte offsets, constant sharing and SSA numbering.
        expected = '''hia-asm.v1 hepta.hia.program.v8 batch_copy
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u8 = buffer.load(v0,v3)
  _ = buffer.store(v1,v3,v4)
  v5:u32 = const() {"value":0}
  v6:usize = const() {"value":1}
  v7:u8 = buffer.load(v0,v6)
  _ = buffer.store(v1,v6,v7)
  v8:u32 = const() {"value":0}
  ret(v8)
end
'''
        parse, render = assembly._parse_assembly_document, assembly._render_assembly_document
        for nested_attributes in (False, True):
            with self.subTest(nested_attributes=nested_attributes):
                actual_source = source
                if nested_attributes:
                    # Construction accepts syntax, not Core. A nested unknown
                    # attribute must stay detached and still fail admission.
                    actual_source = source.replace('buffer.load(v0,v3)',
                        'buffer.load(v0,v3) {"metadata":{"values":[1]}}')
                cases = [{"id": "copy-" + str(value), "program": "copy", "source": actual_source,
                          "source_hex": bytes([value]).hex(), "initial_hex": "a5",
                          "expected_hex": bytes([value]).hex(), "expected_values": [value]}
                         for value in (1, 2)]
                original_cases = deepcopy(cases)
                parsed, before, rendered = [], [], []

                def capture_parse(raw):
                    document = parse(raw)
                    parsed.append(document)
                    before.append(deepcopy(document))
                    return document

                def capture_render(document):
                    rendered.append(document)
                    return render(document)

                with patch.object(assembly, '_parse_assembly_document', side_effect=capture_parse), \
                        patch.object(assembly, '_render_assembly_document', side_effect=capture_render), \
                        patch.object(assembly, 'verify_program',
                                     side_effect=AssertionError('fixture admitted Core')):
                    result = batch_cases(cases)
                self.assertEqual(cases, original_cases)
                self.assertEqual(parsed, before)
                self.assertEqual((len(parsed), len(rendered), len(result)), (1, 1, 1))
                self.assertEqual((result[0]['source_hex'], result[0]['initial_hex'],
                                  result[0]['expected_hex']), ('0102', 'a5a5', '0102'))
                ops = rendered[0]['functions'][0]['blocks'][0]['ops']
                loads = [op for op in ops if op['op'] == 'buffer.load']
                # A second use of the same parsed fixture must not alias the
                # first use's renamed argument list, output dict or attrs.
                self.assertEqual(len(loads), 2)
                for field in ('args', 'out', 'attrs'):
                    self.assertIsNot(loads[0][field], loads[1][field])
                self.assertIsNot(loads[0]['out'][0], loads[1]['out'][0])
                loads[0]['args'].append('changed')
                loads[0]['out'][0]['name'] = 'changed'
                if nested_attributes:
                    loads[0]['attrs']['metadata']['values'].append(2)
                    self.assertEqual(loads[1]['attrs']['metadata']['values'], [1])
                    with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
                        assembly.assemble_program(result[0]['source'])
                    self.assertEqual((caught.exception.code, caught.exception.phase),
                                     ('E_HIA_FORMAT', 'core_verification'))
                else:
                    self.assertEqual(result[0]['source'], expected)
                    assembly.assemble_program(result[0]['source'])
                self.assertEqual(parsed, before)
                self.assertEqual(cases, original_cases)

    def test_reference_execution_keeps_each_vm_admission_canonical_result_and_trap(self):
        from hepta import hia_program_runtime as runtime
        from tools.hia_selfhost_references import _execute_reference_assembly
        source = ('hia-asm.v1 hepta.hia.program.v8 reference_boundary\n'
                  'exports(add)\n'
                  'fn add(a:u8,b:u8) -> (u8) effects(trap) entry(start)\n'
                  'block start(a:u8,b:u8)\n'
                  '  result:u8 = int.add.checked(a,b)\n'
                  '  ret(result)\nend\n')
        checked = assembly.assemble_program(source)
        arguments = ([0, 0], [254, 1], [255, 1])
        expected = []
        for values in arguments:
            try:
                expected.append(runtime.execute_program(checked, 'add', values))
            except runtime.HIAProgramTrap as exc:
                expected.append(exc.report)
        self.assertEqual([row['status'] for row in expected], ['returned', 'returned', 'trapped'])
        self.assertEqual(expected[-1]['error']['code'], 'overflow')
        verify = runtime.verify_program
        observed = []
        def observe(document):
            self.assertIs(type(document), dict)
            result = verify(document)
            observed.append(result.canonical_bytes)
            return result
        for spelling in (source, source.encode()):
            actual = []
            with patch.object(runtime, 'verify_program', side_effect=observe), patch.object(
                    assembly, 'verify_program', side_effect=AssertionError('duplicate admission')):
                for values in arguments:
                    try:
                        actual.append(_execute_reference_assembly(spelling, 'add', values))
                    except runtime.HIAProgramTrap as exc:
                        actual.append(exc.report)
            self.assertEqual(actual, expected)
        self.assertEqual(observed, [checked.canonical_bytes] * 6)

    def test_reference_execution_preserves_source_core_and_entry_refusals(self):
        from hepta import hia_program_runtime as runtime
        from tests.test_hia_agent_assembly import SOURCE
        from tools.hia_selfhost_references import _execute_reference_assembly
        def original(source, function, arguments):
            return runtime.execute_program(assembly.assemble_program(source), function, arguments)
        def refusal(call, source, function, arguments):
            with self.assertRaises(assembly.HIAProgramRejected) as caught:
                call(source, function, arguments)
            exc = caught.exception
            cause = exc.__cause__
            return (type(exc), str(exc), exc.code, getattr(exc, 'phase', None),
                    getattr(exc, 'line', None), type(cause), str(cause),
                    getattr(cause, 'code', None))
        invalid_sources = (None, bytearray(SOURCE.encode()), b'\xff', '\ufeff' + SOURCE,
                           SOURCE.replace('end\n', ''), SOURCE.replace('ret(answer)', 'ret(missing)'),
                           SOURCE.replace('int.add.wrap', 'not_an_opcode'))
        for source in invalid_sources:
            with self.subTest(source=repr(source)[:80]):
                expected = refusal(original, source, 'missing_entry', [True])
                # Syntax or Core rejection must still precede VM construction,
                # even if this invocation also has invalid entry arguments.
                with patch.object(runtime, '_Machine', side_effect=AssertionError('invalid Core ran')):
                    actual = refusal(_execute_reference_assembly, source, 'missing_entry', [True])
                self.assertEqual(actual, expected)
        for function, arguments in (('missing_entry', [1, 2]), ('total', []),
                                    ('total', [True, 1]), ('total', [2**32, 1]),
                                    ('total', None)):
            with self.subTest(function=function, arguments=arguments):
                self.assertEqual(refusal(_execute_reference_assembly, SOURCE, function, arguments),
                                 refusal(original, SOURCE, function, arguments))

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
            compiler = names._construct_renamed_compiler(source, mapping)
            reordered = names._construct_reordered_blocks(source)
        self.assertEqual((source, mapping, spellings),
            (original, {'total': 'renamed'}, ['left', 'right', 'wide_left', 'wide_right', 'answer']))
        for result in (function, values, blocks, compiler, reordered):
            self.assertIs(type(result), bytes)
            assembly.assemble_program(result)

    def test_private_compiler_construction_keeps_exact_renderer_roundtrip(self):
        from tests.test_hia_agent_assembly import SOURCE
        source = SOURCE.replace('exports(total)\n', '').encode()
        render = assembly._render_assembly_document

        def changed_opcode(document):
            rendered = render(document)
            self.assertIn('int.add.wrap(', rendered)
            return rendered.replace('int.add.wrap(', 'int.sub.wrap(', 1)

        def changed_document_and_output(document):
            operation = document['functions'][0]['blocks'][0]['ops'][-1]
            self.assertEqual(operation['op'], 'int.add.wrap')
            operation['op'] = 'int.sub.wrap'
            return render(document)

        for renderer in (changed_opcode, changed_document_and_output):
            with self.subTest(renderer=renderer.__name__), patch.object(
                    assembly, '_render_assembly_document', side_effect=renderer):
                with self.assertRaises(assembly.HIAAssemblyRejected) as caught:
                    names._construct_renamed_compiler(source, {'total': 'renamed'})
            self.assertEqual((caught.exception.code, caught.exception.phase),
                             ('E_HIA_ASSEMBLY_ROUNDTRIP', 'representation'))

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


class ExportReferenceConstructionTests(unittest.TestCase):
    def test_selected_word_helpers_and_all_boundary_cases_match_full_authoring(self):
        from tools import generate_hia_selfhost as generator
        from tools import hia_selfhost_exports_cases as exports

        complete, names = generator.document()
        expected = [fn for fn in complete['functions']
                    if fn['name'] in (names['get'], names['put'])]
        with patch.object(generator, 'document', side_effect=AssertionError('unused full compiler')):
            selected, selected_names = exports._compiler_word_document()
            actual = exports.compiler_word_cases()
        self.assertEqual(selected_names, names)
        self.assertEqual(selected['functions'], expected)
        with patch.object(exports, '_compiler_word_document', return_value=(complete, names)):
            original = exports.compiler_word_cases()
        self.assertEqual(actual, original)
        self.assertEqual(len(actual), 28)
        self.assertEqual(sum('expected_trap' in row for row in actual), 22)
        # Construction reads the actual authoring text each time. Neither the
        # returned document nor its symbol table supplies cached authority.
        selected['functions'].clear()
        selected_names['get'] = 'changed'
        following, following_names = exports._compiler_word_document()
        self.assertEqual(following['functions'], expected)
        self.assertEqual(following_names, names)

    def test_all_export_reference_calls_keep_original_verified_wire_results(self):
        from hepta import hia_program as program
        from hepta import hia_program_runtime as runtime
        from tools.qualify_hia_selfhost_exports import independent_reference

        original_execute = program.execute_program
        def original_wire(document, function, arguments):
            # The previous path supplied the original canonical VerifiedProgram
            # bytes, which public execute_program independently reverified.
            raw = json.dumps(document, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=False, allow_nan=False).encode()
            return original_execute(program.VerifiedProgram(raw), function, arguments)
        with patch.object(program, 'execute_program', side_effect=original_wire):
            expected = independent_reference()
        admissions = []
        verify = runtime.verify_program
        def observe(document):
            self.assertIs(type(document), dict)
            checked = verify(document)
            admissions.append(checked.sha256)
            return checked
        with patch.object(runtime, 'verify_program', side_effect=observe):
            actual = independent_reference()
        self.assertEqual(actual, expected)
        self.assertEqual(len(admissions), 281)
        self.assertEqual(sum(len(row['calls']) for row in actual['programs']), 281)
        self.assertEqual(len(actual['compiler_words']), 28)

    def test_changed_reference_document_keeps_core_refusal_and_trap_shape(self):
        from hepta import hia_program as program
        from hepta import hia_program_runtime as runtime
        from tools.qualify_hia_selfhost_exports import independent_reference

        original_execute = program.execute_program
        for change in ('invalid-Core', 'explicit-trap'):
            with self.subTest(change=change):
                calls, changed = [], []
                def mutate_between_calls(document, function, arguments):
                    self.assertIs(type(document), dict)
                    calls.append((function, list(arguments)))
                    result = original_execute(document, function, arguments)
                    if len(calls) == 1:
                        target = next(fn for fn in document['functions']
                                      if fn['name'] == 'identity_u8')
                        if change == 'invalid-Core':
                            target['blocks'][0]['term']['values'] = ['undefined_value']
                        else:
                            target['effects'] = ['trap']
                            target['blocks'][0]['term'] = {'op': 'trap', 'code': 'user'}
                        changed.append(deepcopy(document))
                    return result
                error_type = (program.HIAProgramRejected if change == 'invalid-Core'
                              else runtime.HIAProgramTrap)
                with patch.object(program, 'execute_program', side_effect=mutate_between_calls):
                    with self.assertRaises(error_type) as actual:
                        independent_reference()
                self.assertEqual(calls, [('identity_u8', [0]), ('identity_u8', [1])])
                raw = json.dumps(changed[0], sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=False, allow_nan=False).encode()
                with self.assertRaises(error_type) as expected:
                    original_execute(program.VerifiedProgram(raw), 'identity_u8', [1])
                self.assertEqual(type(actual.exception), type(expected.exception))
                self.assertEqual(actual.exception.code, expected.exception.code)
                self.assertEqual(str(actual.exception), str(expected.exception))
                if change == 'explicit-trap':
                    self.assertEqual(actual.exception.report, expected.exception.report)


if __name__ == '__main__':
    unittest.main()
