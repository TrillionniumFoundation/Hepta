"""Independent controls for scalar-heavy Core captures and assembly parsing."""
import json
import unittest
from unittest.mock import patch

from hepta import hia_agent_assembly as assembly
from hepta import hia_program as core


class MixedContainers(unittest.TestCase):
    def test_scalars_and_shared_children_charged_per_occurrence(self):
        leaf = ["word", 127, False, None]
        subtree = {"value": leaf, "unit": {}}
        original = [subtree, leaf, True, [], subtree]
        # Root plus two seven-node dicts, one five-node list and two leaves.
        limit = 22
        wire = json.dumps(original, separators=(",", ":")).encode()
        with patch.object(core, "MAX_NODES", limit):
            detached = core._bounded_detached_snapshot(original)
            self.assertEqual(detached, original)
            self.assertEqual(core._structure(detached), len(wire))
        for visit in (core._bounded_detached_snapshot, core._structure):
            with patch.object(core, "MAX_NODES", limit - 1):
                with self.assertRaisesRegex(core.HIAProgramRejected, "queued-node"):
                    visit(original)
        leaf.append("caller")
        self.assertEqual(detached, json.loads(wire))
        detached[0]["value"].append("left")
        self.assertEqual(detached[-1]["value"], detached[1])
        self.assertEqual(len(detached[1]), 4)

    def test_empty_children_at_maximum_depth_and_mixed_error_order(self):
        with patch.object(core, "MAX_DEPTH", 1):
            for visit in (core._bounded_detached_snapshot, core._structure):
                visit([[], {}, "word", None])
                with self.assertRaisesRegex(core.HIAProgramRejected, "E_HIA_LIMIT"):
                    visit([["word"], {}, None])
                with self.assertRaisesRegex(core.HIAProgramRejected, "non-string"):
                    visit([{42: "invalid"}])
        with patch.multiple(core, MAX_DEPTH=0, MAX_BYTES=2):
            with self.assertRaisesRegex(core.HIAProgramRejected, "byte budget"):
                core._structure([{}, None])

    def test_non_scalar_types_do_not_define_verifier_equality(self):
        class Unexpected(type):
            def __eq__(self, other):
                raise AssertionError("JSON admission invoked a caller comparison")

        class Unsupported(metaclass=Unexpected):
            pass

        for visit in (core._bounded_detached_snapshot, core._structure):
            with self.assertRaisesRegex(core.HIAProgramRejected, "E_HIA_FORMAT"):
                visit({"x": [None, Unsupported()]})


class AssemblySyntax(unittest.TestCase):
    SOURCE = """# 位置
hia-asm.v2 hepta.hia.program.v9 sample
fn f(x:u32) -> (u32) effects() entry(b)
block b(*)
  y:u32 = const 7
  z:u32 = int.add.wrap(x, y) # 注
  ret(z)
end
fn g(x:u32) -> (u32) effects() entry(b)
block b(*)
  y:u32 = call f(x)
  ret(y)
end
"""

    def test_measured_and_unmeasured_paths_keep_exact_document_and_spans(self):
        parse = assembly._parse_assembly_document
        for source in (self.SOURCE, assembly.render_assembly(assembly.assemble_program(self.SOURCE))):
            raw = source.replace("\n", "\r\n").encode()
            locations = []
            self.assertEqual(parse(raw), parse(raw, locations=locations))
            calls = [row for row in locations if row["kind"] == "function_reference"]
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]["function"], "g")
            self.assertEqual(raw[calls[0]["byte_start"]:calls[0]["byte_end"]], b"f")

    def test_singleton_budget_and_empty_item_priority(self):
        for parse, item in ((assembly._parameters, " x:u32 "), (assembly._names, " x ")):
            self.assertEqual(parse(" \t", 3), [])
            with patch.object(assembly, "MAX_LIST_ITEMS", 0):
                for text in (item, item + ",", "bad name"):
                    with self.assertRaisesRegex(assembly.HIAAssemblyRejected, "item budget"):
                        parse(text, 3)
            with self.assertRaisesRegex(assembly.HIAAssemblyRejected, "empty list item"):
                parse(item + ", ", 3)
