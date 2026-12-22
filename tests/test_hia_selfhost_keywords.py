"""Exact-byte keyword semantics and real compiler capacity, not hash agreement."""
import unittest

from tools.generate_hia_selfhost import W, document
from tools.hia_selfhost_keywords import independent_reference, keyword_source
from tools.hia_selfhost_limits import MAX_BLOCKS, MAX_INSTRUCTIONS


def scanner_helpers(*entries):
    """Extract the actual checked compiler functions and every direct callee."""
    from hepta.hia_agent_assembly import render_assembly
    doc, names = document()
    functions = {fn['name']: fn for fn in doc['functions']}
    needed = set()

    def visit(name):
        if name in needed:
            return
        needed.add(name)
        for block in functions[name]['blocks']:
            for op in block['ops']:
                if op['op'] == 'call':
                    visit(op['attrs']['function'])

    for entry in entries:
        visit(names[entry])
    source = render_assembly({'schema': doc['schema'],
        'module': 'live_scanner_reference',
        'functions': [fn for fn in doc['functions'] if fn['name'] in needed]})
    return source, names


class SelfhostKeywordTests(unittest.TestCase):
    def test_length_guard_retains_every_occupied_byte_and_rejects_zero_padding_aliases(self):
        # Independent table oracle across every packed-word boundary. This
        # executes the authoring function, not a replacement native compiler;
        # the retained Core/native lookup gates qualify the actual HIA body.
        words = {'A' * (size - 1) + 'B': size for size in (1, 8, 9, 16, 17, 24, 25, 32)}
        namespace = {'readbuf': bytes, 'u64': int, 'byte': lambda s, i: s[i],
                     'choose': lambda condition, yes, no: yes if condition else no}
        exec(keyword_source(words), namespace)
        lookup = namespace['keyword']
        expected = {word.encode(): token for word, token in words.items()}
        values = {b'', b'\0', b'A' * 33}
        for word in expected:
            values.update((word, word + b'\0', word + b'X', word[:-1]))
            for at in {0, len(word) // 2, len(word) - 1}:
                for byte in range(256):
                    values.add(word[:at] + bytes([byte]) + word[at + 1:])
        for value in values:
            for offset in (0, 3):
                with self.subTest(value=value, offset=offset):
                    self.assertEqual(lookup(b'?!?'[:offset] + value, offset, len(value)),
                                     expected.get(value, 0))

    def test_known_unknown_long_nul_and_offset_inputs_match_the_independent_vm(self):
        from unittest.mock import patch
        from hepta import hia_program_runtime as runtime
        from tools.hia_selfhost_references import digest
        from tools import hia_selfhost_keywords as keywords
        verify = runtime.verify_program
        admissions = []

        def fresh_admission(document):
            self.assertIs(type(document), dict)
            checked = verify(document)
            admissions.append(checked.sha256)
            return checked

        # Keep the entire original 16-case evidence format and literal digest.
        # The current default is independently exercised by the wide-batch test.
        with patch.object(runtime, "verify_program", side_effect=fresh_admission), \
                patch.object(keywords, "_REFERENCE_BATCH_CASES", 16):
            reference = independent_reference()
        # The complete payload was independently captured before changing the
        # fixture path at 60fa2402. Preserve every original source, input, result,
        # step/resource observation, batch order and native-bank input byte.
        self.assertEqual(digest(reference),
            "3eee4fd7d718d6cb9cd057c578f0870ec49889812c5dc703bacd3d8bafb12fc4")
        long_cases = sum(len(bytes.fromhex(row["source_hex"])) > 32
                         for row in reference["keyword_cases"])
        self.assertEqual(len(admissions), len(reference["reference_batches"])
                         + long_cases + len(reference["cases"]))
        self.assertEqual(len(reference["keyword_cases"]), 2 * (3 * len(W) + 6))
        observations=[item for bank in reference["cases"] for item in bank["input_cases"]]
        self.assertEqual({item["id"] for item in observations},{item["id"] for item in reference["keyword_cases"]})
        self.assertEqual(len(observations),len(reference["keyword_cases"]))
        for bank in reference["cases"]:
            self.assertLessEqual(len(bank["input_cases"]),31)
            self.assertEqual(bank["reference_result"]["values"],[0,*bytes.fromhex(bank["expected_hex"])])
        self.assertTrue(reference["before_B0"])
        self.assertFalse(reference["all_input_correctness_proved"])
        expected = {token for token in W.values()} | {0}
        for offset in (0, 3):
            cases = [r for r in reference["keyword_cases"] if r["program"] == "keyword-offset-" + str(offset)]
            self.assertEqual({r["expected_result"] for r in cases}, expected)
            for row in cases:
                self.assertEqual(row["reference_result"]["values"], [row["expected_result"], 165])

    def test_full_compiler_fits_unchanged_caps_with_reclaimed_cfg_space(self):
        doc, names = document()
        blocks = sum(len(fn["blocks"]) for fn in doc["functions"])
        operations = sum(len(b["ops"]) for fn in doc["functions"] for b in fn["blocks"])
        self.assertLessEqual(blocks, MAX_BLOCKS)
        self.assertLessEqual(operations, MAX_INSTRUCTIONS)
        keyword = next(fn for fn in doc["functions"] if fn["name"] == names["keyword"])
        # The authoring strategy now has one branch per distinct byte length;
        # physical per-function/global Core caps above remain unchanged.
        self.assertLessEqual(len(keyword["blocks"]), 16 + 2 * len({len(word) for word in W}))
        self.assertTrue(any(op["op"] == "select" for b in keyword["blocks"] for op in b["ops"]))
        for fn in doc["functions"]:
            self.assertLessEqual(len(fn["blocks"]), 256)
            for b in fn["blocks"]:
                names = [p["name"] for p in b["params"]]
                names += [p["name"] for op in b["ops"] for p in op["out"]]
                self.assertTrue(all(int(name[1:]) < 2048 for name in names))

    def test_fixture_keyword_function_is_exactly_the_live_compiler_body(self):
        from tools.hia_selfhost_keywords import keyword_function
        full, names = document()
        original = next(fn for fn in full["functions"] if fn["name"] == names["keyword"])
        self.assertEqual(keyword_function(), {**original, "name": "f1"})

    def test_live_scanner_numeric_identifiers_preserve_full_token_state_in_Core_VM(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import execute_program
        from tools.hia_selfhost_bulk import Body
        from tools.hia_selfhost_keywords import REFERENCE_WRAPPER
        helpers, names = scanner_helpers('next_token', 'get')
        # Existing independently checked four-word materializer allocates the
        # EXACT input length, not a padded buffer that could mask EOF reads.
        wrapper = REFERENCE_WRAPPER.split('block b3(',1)[0]
        wrapper = wrapper.replace('reference_entry','observe_token',1)
        wrapper = wrapper.replace('-> (u32,u8)','-> ('+','.join(['u64']*9)+')',1)
        body = Body(44)
        body.effect('loan.end',['v43'])
        source = body.value('readbuf','borrow.read',['v42'])
        owner = body.value('buffer','buffer.new',[body.const('usize',128)])
        workspace = body.value('mutbuf','borrow.mut',[owner])
        body.effect('buffer.fill',[workspace,body.const('u8',0)])
        code = body.value('u64','call',[source,workspace],{'function':names['next_token']})
        positions = (0,8,16,24,32,40,104,120)
        observed = [body.value('u64','call',[workspace,body.const('u64',at)],
                    {'function':names['get']}) for at in positions]
        body.effect('loan.end',[source]);body.effect('loan.end',[workspace])
        body.effect('owner.drop',['v42']);body.effect('owner.drop',[owner])
        wrapper += 'block b3(v42:buffer,v43:mutbuf)\n'+body.text()
        wrapper += '  ret('+','.join([code,*observed])+')\nend\n'
        checked = assemble_program(helpers+wrapper)
        unknown = ('v','b','f','i','u','x','v0','v123','f0','b0','x9abc',
                   'u0','i0','u64x','i16x','f32','v0.value','b9-mode')
        allowed_quoted = {'value','mode','wrap','checked','function'}
        for word in (*W,*unknown):
            for prefix,quoted in (('',False),('   ',False),(' ',True)):
                text = prefix+('"'+word+'"' if quoted else word)
                wire = text.encode('ascii')
                self.assertLessEqual(len(wire),32)
                padded = wire.ljust(32,b'\0')
                arguments = [int.from_bytes(padded[i:i+8],'little') for i in range(0,32,8)]+[len(wire)]
                token = W.get(word,261)
                if quoted and word not in allowed_quoted:
                    token = 261
                if not quoted and word in allowed_quoted:
                    token = 261
                result = execute_program(checked,'observe_token',arguments)
                expected = [0,len(wire),token,0,len(prefix),int(quoted),0,0,0]
                with self.subTest(text=text):
                    self.assertEqual(result['status'],'returned')
                    self.assertEqual(result['values'],expected)
                    self.assertEqual(result['resources']['live_owners'],0)
                    self.assertEqual(result['resources']['live_local_loans'],0)

    def test_numeric_scanner_prefix_keeps_identifier_and_lexical_refusals(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        source, names = scanner_helpers('next_token', 'identifier')
        checked = assemble_program(source)
        functions = {fn['name']: fn for fn in checked.as_dict()['functions']}

        def observe(wire):
            machine = _Machine(checked, 1_000_000, 16 << 20, None, 256)
            # Exactly sized source memory makes a premature or past-EOF read
            # observable. The workspace also holds the identifier's full hash.
            roots = [_Owner(-1, bytearray(wire)), _Owner(-2, bytearray(480))]
            arguments = [_View(roots[0], False), _View(roots[1], True)]
            self.assertEqual(machine.invoke(functions[names['next_token']], arguments), [0])
            return machine, roots, arguments

        def state(root):
            return [int.from_bytes(root.data[at:at + 8], 'little')
                    for at in (0, 8, 16, 24, 32, 40, 104, 120)]

        for prefix in 'vfb':
            words = [(prefix + tail, 0) for tail in
                     ('0', '9', '18446744073709551615', '0value', '9function', '0_checked')]
            words += [(prefix + '0' + 'x' * 126, 0),
                      (prefix + '0' + 'x' * 127, 67),
                      (prefix + '0.value', 67), (prefix + '9-mode', 67)]
            for word, error in words:
                for quoted in (False, True):
                    wire = (' ' + ('"' + word + '"' if quoted else word)).encode('ascii')
                    with self.subTest(wire=wire):
                        machine, roots, arguments = observe(wire)
                        self.assertEqual(state(roots[1]), [len(wire), 261, 0, 1, int(quoted), 0, 0, 0])
                        self.assertEqual(machine.invoke(functions[names['identifier']], arguments), [0])
                        self.assertEqual(state(roots[1]),
                            [len(wire), 261, 0, 1, int(quoted), error, int(bool(error)), 0])
                        if not error:
                            name_hash = 5381
                            for byte in word.encode('ascii'):
                                name_hash = ((name_hash * 33) ^ byte) & 0xffffffff
                            self.assertEqual([int.from_bytes(roots[1].data[at:at + 8], 'little')
                                for at in (456, 464, 472)], [1 + int(quoted), len(word), name_hash])
                        self.assertFalse(machine.owners)
                        self.assertFalse(machine.chains)
                        self.assertEqual(machine.loans_started, machine.loans_ended)

        # The shortcut must not consume a forbidden trailing byte, and a
        # missing closing quote must still fail before token classification.
        for wire in (b'v0!', b'f9\0', b'b0\t'):
            with self.subTest(wire=wire):
                machine, roots, arguments = observe(wire)
                self.assertEqual(state(roots[1]), [2, 261, 0, 0, 0, 0, 0, 0])
                self.assertEqual(machine.invoke(functions[names['next_token']], arguments), [0])
                self.assertEqual(state(roots[1]), [2, 261, 0, 2, 0, 46, 2, 2])
        for wire, position, begin in ((b'"v0', 3, 0), (b' "f9!', 4, 1), (b'"b0-mode!', 8, 0)):
            with self.subTest(wire=wire):
                _, roots, _ = observe(wire)
                self.assertEqual(state(roots[1]), [position, 0, 0, begin, 1, 47, begin, 0])

    def test_numeric_prefix_keyword_conflicts_fail_before_authoring(self):
        from unittest.mock import patch
        from tools import generate_hia_selfhost as generator
        for prefix in 'vfb':
            for digit in '0123456789':
                word = prefix + digit + '_future'
                with self.subTest(word=word), patch.dict(generator.W, {word: 999}):
                    with self.assertRaisesRegex(ValueError, 'numeric identifier prefix conflicts'):
                        generator.source_program()

    def test_outside_the_packed_grammar_fails_at_authoring_time(self):
        for word in ("", "x" * 33, "f\0n", "汉"):
            with self.subTest(word=word), self.assertRaises((ValueError, UnicodeError)):
                keyword_source({word: 1})


class KeywordReferenceBatchTests(unittest.TestCase):
    def test_wide_batches_keep_every_input_and_fresh_complete_vm_admission(self):
        from unittest.mock import patch
        from hepta import hia_agent_assembly as assembly
        from hepta import hia_program_runtime as runtime
        from tools import hia_selfhost_keywords as keywords
        expected_cases = keywords.cases()
        groups = {}
        for case in expected_cases:
            groups.setdefault(case["program"], []).append(case)
        expected_order, short_ids = [], []
        for group in groups.values():
            short = [case for case in group if len(bytes.fromhex(case["source_hex"])) <= 32]
            long = [case for case in group if len(bytes.fromhex(case["source_hex"])) > 32]
            expected_order.extend(case["id"] for case in [*short, *long])
            short_ids.extend(case["id"] for case in short)
        expected_by_id = {case["id"]: case for case in expected_cases}
        documents, machines = [], []
        verify, machine_type = runtime.verify_program, runtime._Machine

        def fresh_admission(document):
            self.assertIs(type(document), dict)
            self.assertTrue(all(document is not prior for prior in documents))
            documents.append(document)
            return verify(document)

        def fresh_machine(checked, max_steps, max_heap_bytes, allocation_fail_at, max_call_depth):
            self.assertEqual((max_steps, max_heap_bytes, allocation_fail_at, max_call_depth),
                             (1_000_000, 16 << 20, None, 256))
            machine = machine_type(checked, max_steps, max_heap_bytes, allocation_fail_at, max_call_depth)
            machines.append(machine)
            return machine

        with patch.object(runtime, "verify_program", side_effect=fresh_admission), \
                patch.object(runtime, "_Machine", side_effect=fresh_machine):
            reference = keywords.independent_reference()
        self.assertEqual([row["id"] for row in reference["keyword_cases"]], expected_order)
        self.assertEqual(len(reference["keyword_cases"]), len(expected_by_id))
        for row in reference["keyword_cases"]:
            expected = expected_by_id[row["id"]]
            for key, value in expected.items():
                if key != "source":
                    self.assertEqual(row[key], value)
            self.assertEqual(row["reference_result"]["values"], [expected["expected_result"], 165])

        batches = reference["reference_batches"]
        self.assertEqual([name for batch in batches for name in batch["case_ids"]], short_ids)
        self.assertTrue(any(len(batch["case_ids"]) == 48 for batch in batches))
        batch_documents = [document for document in documents
                           if any(fn["name"] == "reference_batch" for fn in document["functions"])]
        self.assertEqual(len(batch_documents), len(batches))
        for document, batch in zip(batch_documents, batches):
            function = next(fn for fn in document["functions"] if fn["name"] == "reference_batch")
            count = len(batch["case_ids"])
            self.assertLessEqual(count, 48)
            self.assertEqual(len(function["params"]), 5 * count)
            self.assertEqual(function["blocks"][0]["params"], function["params"])
            self.assertEqual(function["returns"], ["u32", "u8"] * count)
            self.assertLessEqual(len(function["params"]), assembly.MAX_LIST_ITEMS)
            self.assertLessEqual(len(function["returns"]), assembly.MAX_LIST_ITEMS)
            arguments, outputs = [], []
            for name in batch["case_ids"]:
                case = expected_by_id[name]
                data = bytes.fromhex(case["source_hex"])
                padded = data.ljust(32, b"\0")
                arguments.extend([int.from_bytes(padded[i:i + 8], "little") for i in range(0, 32, 8)]
                                 + [len(data)])
                outputs.extend([case["expected_result"], 165])
            self.assertEqual(batch["arguments"], arguments)
            self.assertEqual(batch["result"]["values"], outputs)
            self.assertEqual(batch["result"]["status"], "returned")
            self.assertLessEqual(batch["result"]["steps"], 1_000_000)

        bank_inputs = [case for bank in reference["cases"] for case in bank["input_cases"]]
        self.assertEqual([case["id"] for case in bank_inputs], expected_order)
        for bank in reference["cases"]:
            self.assertLessEqual(len(bank["input_cases"]), 31)
            original = [expected_by_id[case["id"]] for case in bank["input_cases"]]
            source = b"".join(len(bytes.fromhex(case["source_hex"])).to_bytes(2, "little")
                              + bytes.fromhex(case["source_hex"]) for case in original)
            output = b"".join(case["expected_result"].to_bytes(8, "little") for case in original)
            self.assertEqual(bank["source_hex"], source.hex())
            self.assertEqual(bank["initial_hex"], (b"\xa5" * len(output)).hex())
            self.assertEqual(bank["expected_hex"], output.hex())
            self.assertEqual(bank["reference_result"]["values"], [0, *output])
        long_count = sum(len(bytes.fromhex(case["source_hex"])) > 32 for case in expected_cases)
        self.assertEqual(len(documents), len(batches) + long_count + len(reference["cases"]))
        self.assertEqual(len(machines), len(documents))
        self.assertEqual(len({id(machine) for machine in machines}), len(machines))
        for machine in machines:
            self.assertFalse(machine.owners)
            self.assertFalse(machine.chains)
            self.assertEqual(machine.loans_started, machine.loans_ended)
        self.assertTrue(reference["before_B0"])
        self.assertFalse(reference["all_input_correctness_proved"])

    def test_oversized_batch_still_rejects_at_the_unchanged_assembly_boundary(self):
        from unittest.mock import patch
        from hepta.hia_agent_assembly import HIAAssemblyRejected
        from hepta import hia_program_runtime as runtime
        from tools import hia_selfhost_keywords as keywords
        with patch.object(keywords, "_REFERENCE_BATCH_CASES", 52), \
                patch.object(runtime, "verify_program", wraps=runtime.verify_program) as admission:
            with self.assertRaisesRegex(HIAAssemblyRejected, "list exceeds item budget"):
                keywords.independent_reference()
        admission.assert_not_called()


if __name__ == "__main__":
    unittest.main()
