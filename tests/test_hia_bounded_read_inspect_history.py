"""Reject undeclared variants while recovering the complete pre-inspect owner."""
from hashlib import sha256
from pathlib import Path
import unittest

from tools.hia_bounded_read_source_history import prior_take

ROOT = Path(__file__).resolve().parents[1]
NAME = "hepta/hia_program_tools.py"
ENTRY = (b"    from .hia_cli_inspect_native import selected_inspect\n"
         b"    selected = selected_inspect(verified)\n"
         b"    if selected is not None:\n"
         b"        return selected\n")


class BoundedReadInspectHistoryTests(unittest.TestCase):
    def test_current_and_previous_whole_files_recover_original_owner(self):
        actual = (ROOT / NAME).read_bytes()
        original = (ROOT / "tests/fixtures/hia_legacy_byte_components_ff636"
                    / (NAME + ".txt")).read_bytes()
        self.assertEqual(sha256(actual).hexdigest(),
                         "b75c28f97c8a38a309ebcdd0f75ee38034981e2e320f5036671a81c6b75ca6f2")
        self.assertEqual(sha256(original).hexdigest(),
                         "f25118745cd5eb4a9b9023f531812597b776196498591232f49d5bc93966c501")
        self.assertEqual(actual.count(ENTRY), 1)
        previous = actual.replace(ENTRY, b"")
        self.assertEqual(sha256(previous).hexdigest(),
                         "fa0d5f4dd465858c910f93afed7d309ae8a376b12904f714321860ebc91ae0ac")
        self.assertEqual(prior_take(NAME, actual), original)
        self.assertEqual(prior_take(NAME, previous), original)
        self.assertEqual((ROOT / NAME).read_bytes(), actual)

    def test_modified_or_partial_inspect_entry_is_not_a_predecessor(self):
        actual = (ROOT / NAME).read_bytes()
        changes = (
            actual.replace(b"from .hia_cli_inspect_native import", b"from .hia_cli_inspect_nativf import", 1),
            actual.replace(b"    selected = selected_inspect(verified)\n", b"", 1),
            actual.replace(b"        return selected\n", b"        return None\n", 1),
            actual.replace(ENTRY, ENTRY + ENTRY, 1),
            actual + b"\n",
            actual[:-1],
        )
        for changed in changes:
            with self.subTest(sha256=sha256(changed).hexdigest()):
                with self.assertRaises(ValueError):
                    prior_take(NAME, changed)

    def test_nonexact_bytes_and_wrong_path_cannot_enter_the_relation(self):
        actual = (ROOT / NAME).read_bytes()
        class Derived(bytes):
            pass
        for changed in (bytearray(actual), memoryview(actual), Derived(actual), None, actual.decode()):
            with self.subTest(type=type(changed).__name__):
                with self.assertRaises(TypeError):
                    prior_take(NAME, changed)
        for name in ("hepta/hia_bounded_read_native.py", "hepta/not_a_declared_owner.py"):
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    prior_take(name, actual)


if __name__ == "__main__":
    unittest.main()
