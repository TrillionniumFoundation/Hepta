"""The frame fast path preserves the original driver and short-view fallback."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_document import bulk_word_document
from tools.generate_hia_cold_qualification_driver import policy_source as current_policy_source
from tools.hia_cold_codec_loops import original_checked_driver_source
from tools.hia_cold_driver_frame import guarded_driver_frame


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_WORD_SHA256 = "5566029a44371bc4260d8fbe370eae41905e227bf150c47bfb48547c987efaf2"
ORIGINAL_BYTE_SHA256 = "8c6089f65e036dd09c71054bf291e948ec0e76ff9f2efe197763e5ba92f63aed"


def policy_source(*, word=True, digest_memo=True):
    """Retain the original non-memo frame view and the actual current driver."""
    current = current_policy_source(word=word, digest_memo=digest_memo)
    return current if digest_memo else original_checked_driver_source(current)


def original_source():
    current = policy_source(digest_memo=False)
    tree = ast.parse(current)
    matches = [node for node in tree.body
               if isinstance(node, ast.FunctionDef) and node.name == "call"]
    if len(matches) != 1 or not matches[0].body or not isinstance(matches[0].body[0], ast.If):
        raise ValueError("cold frame view requires one complete guarded call")
    matches[0].body = matches[0].body[1:]
    original = ast.unparse(tree) + "\n"
    if sha256(original.encode()).hexdigest() != ORIGINAL_WORD_SHA256:
        raise ValueError("cold frame view differs from the complete historical word driver")
    if guarded_driver_frame(original) != current:
        raise ValueError("cold frame view does not recover the complete current frame")
    return original


class ColdDriverFrameTests(unittest.TestCase):
    def test_whole_original_source_and_fallback_are_preserved(self):
        original = original_source()
        self.assertEqual(sha256(original.encode()).hexdigest(), ORIGINAL_WORD_SHA256)
        self.assertEqual(guarded_driver_frame(original), policy_source(digest_memo=False))
        self.assertEqual(sha256(policy_source(word=False, digest_memo=False).encode()).hexdigest(),
                         ORIGINAL_BYTE_SHA256)

    def test_complete_guard_and_captured_scalar_store_order(self):
        call = next(node for node in ast.parse(policy_source(digest_memo=False)).body if node.name == "call")
        guard = call.body[0]
        self.assertIsInstance(guard, ast.If)
        self.assertFalse(guard.orelse)
        self.assertEqual(ast.unparse(guard.test), "length(w) >= 8 and length(o) >= 64")
        self.assertEqual([ast.unparse(node) for node in guard.body], [
            "word_store(w, 0, phase)", "word_store(o, 0, number)",
            "word_store(o, 8, a)", "word_store(o, 16, b)",
            "word_store(o, 24, c)", "word_store(o, 32, d)",
            "word_store(o, 40, e)", "word_store(o, 48, f)",
            "word_store(o, 56, mask)", "return 1"])

    def test_missing_duplicate_changed_and_already_guarded_helpers_are_refused(self):
        source = original_source()
        nodes = {node.name: ast.get_source_segment(source, node)
                 for node in ast.parse(source).body}
        for name in ("call", "put"):
            for changed in (source.replace(nodes[name], ""), source + "\n" + nodes[name],
                            source.replace(nodes[name], nodes[name].replace("return", "return 0 +", 1))):
                with self.subTest(helper=name, mutation=changed[-80:]):
                    with self.assertRaises(ValueError):
                        guarded_driver_frame(changed)
        with self.assertRaises(ValueError):
            guarded_driver_frame(policy_source(digest_memo=False))
        with self.assertRaises(ValueError):
            guarded_driver_frame(policy_source(word=False, digest_memo=False))

    def test_original_view_refuses_changed_guard_or_fallback_before_return(self):
        current = policy_source(digest_memo=False)
        changes = (
            current.replace("length(w) >= 8", "length(w) >= 7", 1),
            current.replace("word_store(o, 8, a)", "word_store(o, 8, b)", 1),
            current.replace("put(o, 8, a)", "put(o, 8, b)", 1),
        )
        for changed in changes:
            with self.subTest(change=changed):
                self.assertNotEqual(changed, current)
                with patch(__name__ + ".policy_source", return_value=changed):
                    with self.assertRaises(ValueError):
                        original_source()

    def test_only_call_changes_in_emitted_driver(self):
        before = bulk_word_document(original_source(), "cold_qualification_driver")
        after = bulk_word_document(policy_source(digest_memo=False), "cold_qualification_driver")
        self.assertEqual(len(before["functions"]), len(after["functions"]))
        call_index = next(i for i, node in enumerate(ast.parse(policy_source(digest_memo=False)).body)
                          if node.name == "call")
        changed = [i for i, pair in enumerate(zip(before["functions"], after["functions"]))
                   if pair[0] != pair[1]]
        self.assertEqual(changed, [call_index])
        # Retain the complete historical framed document, then bind the
        # additional memo layer to the actual current generated document.
        self.assertEqual(sha256(render_assembly(after).encode()).hexdigest(),
                         "122ed45fbb8a7d8c369c9a133c7ebaf67d1ff4666d4ea363d185311cd466de25")
        current = bulk_word_document(policy_source(), "cold_qualification_driver")
        self.assertEqual(render_assembly(current).encode(),
                         (ROOT / "examples/hia_bootstrap/cold_qualification_driver.hepta").read_bytes())


if __name__ == "__main__":
    unittest.main()
