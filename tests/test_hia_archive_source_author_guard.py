"""Regress the actual changed-archive versus retained-input author guards."""
import ast
from pathlib import Path
import unittest

WORKFLOW = ".github/workflows/hia-archive-reverse-fingerprint-source-authoring.yml"
OLD_ARCHIVE_SHA256 = "60ba22fc9b3171279eb5d61b85bfa8be228f432a16ca6a3f8c7a98dcfaa426b8"
ACTUAL_A5_ARCHIVE_SHA256 = "d59df14dce3646585381070855a34ae72dccad0f81f7a99713288946ec149226"
ARCHIVE = "examples/hia_bootstrap/cold_master_archive.hepta"


def guards(raw):
    lines = raw.decode("utf-8").splitlines()
    blocks = []
    index = 0
    while index < len(lines):
        if lines[index].strip() == "python -I -B - <<'PY'":
            block = []
            index += 1
            while index < len(lines) and lines[index].strip() != "PY":
                if not lines[index].startswith("          "):
                    raise ValueError("complete original embedded Python indentation")
                block.append(lines[index][10:])
                index += 1
            if index == len(lines):
                raise ValueError("complete original embedded Python terminator")
            blocks.append(ast.parse("\n".join(block) + "\n"))
        index += 1
    matches = [tree for tree in blocks if any(isinstance(node, ast.For)
        and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Attribute)
        and isinstance(node.iter.func.value, ast.Name)
        and node.iter.func.value.id == "native_patch" for node in tree.body)]
    if len(matches) != 1:
        raise ValueError("one whole native source postcondition block")
    result = {}
    for collection in ("native_patch", "retained_d3_fix"):
        loops = [node for node in matches[0].body if isinstance(node, ast.For)
            and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Attribute)
            and isinstance(node.iter.func.value, ast.Name)
            and node.iter.func.value.id == collection]
        if len(loops) != 1:
            raise ValueError("one exact " + collection + " loop")
        assertions = [node for node in loops[0].body if isinstance(node, ast.Assert)
            and {"new_files", "old_files", "expected_pin"}.issubset(
                {n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)})]
        if len(assertions) != 1:
            raise ValueError("one complete " + collection + " digest relation")
        result[collection] = compile(ast.Expression(assertions[0].test),
            "<actual-frozen-author-postcondition>", "eval")
    return result


class ArchiveSourceAuthorGuardControls(unittest.TestCase):
    raw_source = None

    @classmethod
    def setUpClass(cls):
        raw = cls.raw_source
        if raw is None:
            raw = (Path(__file__).resolve().parents[1] / WORKFLOW).read_bytes()
        cls.actual = guards(raw)

    def accepted(self, collection, old, new, expected):
        return eval(self.actual[collection], {"__builtins__": {}},
            {"name": ARCHIVE, "old_files": {ARCHIVE: old},
             "new_files": {ARCHIVE: new}, "expected_pin": {"sha256": expected}})

    def test_actual_changed_archive_is_required_and_accepted(self):
        self.assertTrue(self.accepted("native_patch", OLD_ARCHIVE_SHA256,
            ACTUAL_A5_ARCHIVE_SHA256, ACTUAL_A5_ARCHIVE_SHA256))

    def test_unchanged_archive_cannot_satisfy_new_source_delta(self):
        self.assertFalse(self.accepted("native_patch", OLD_ARCHIVE_SHA256,
            OLD_ARCHIVE_SHA256, OLD_ARCHIVE_SHA256))

    def test_wrong_new_digest_is_rejected(self):
        self.assertFalse(self.accepted("native_patch", OLD_ARCHIVE_SHA256,
            ACTUAL_A5_ARCHIVE_SHA256, "0" * 64))

    def test_retained_input_stays_exact_and_rejects_change(self):
        self.assertTrue(self.accepted("retained_d3_fix", OLD_ARCHIVE_SHA256,
            OLD_ARCHIVE_SHA256, OLD_ARCHIVE_SHA256))
        self.assertFalse(self.accepted("retained_d3_fix", OLD_ARCHIVE_SHA256,
            ACTUAL_A5_ARCHIVE_SHA256, ACTUAL_A5_ARCHIVE_SHA256))


if __name__ == "__main__":
    unittest.main()
