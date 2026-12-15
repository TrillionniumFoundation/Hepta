import unittest
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected
from tools.hia_project import combine, expand
from tests.test_hia_scalar_partition import chain


class ProjectTests(unittest.TestCase):
    def test_two_spellings_have_identical_core(self):
        text = chain(2, 8)
        left, right = text.split("fn step1", 1)
        fragments = [left.encode(), (left.splitlines()[0] + "\nfn step1" + right).encode()]
        expected = assemble_program(text).canonical_bytes
        self.assertEqual(combine(fragments)[0].canonical_bytes, expected)
        preview = [p.replace(b"hia-asm.v1", b"hia-asm.v2-preview")
                   .replace(b'call() {"function":"step1"}', b"call @step1()")
                   .replace(b'const() {"value":37}', b"const 37")
                   .replace(b"block begin()", b"// entry\nblock begin()") for p in fragments]
        checked, report = combine(preview, preview=True)
        self.assertEqual(checked.canonical_bytes, expected)
        self.assertEqual(report["operations"], 16)
        self.assertEqual(report["files"][0]["rewritten_lines"], [1, 4, 6])
        for original in preview:
            expanded, _changes = expand(original, preview=True)
            self.assertEqual(expanded.count(b"\n"), original.count(b"\n"))
        with self.assertRaises(ValueError):
            combine(preview)

    def test_refusals_keep_core_and_export_rules(self):
        text = chain(2, 5).encode()
        for pieces in ([], [text, text], [text.replace(b"exports(entry)", b"")],
                       [text.replace(b'"step1"', b'"missing"')],
                       [text, text.split(b"exports(entry)")[0] + b"\n" + text.split(b"exports(entry)")[1]]):
            with self.assertRaises((ValueError, HIAProgramRejected)):
                combine(pieces)
        for bad in (b"const 0003", b"const -1", b"const 4294967296", b"const 3 // tail"):
            with self.assertRaises((ValueError, HIAProgramRejected)):
                combine([text.replace(b'const() {"value":3}', bad)
                         .replace(b"hia-asm.v1", b"hia-asm.v2-preview")], preview=True)
