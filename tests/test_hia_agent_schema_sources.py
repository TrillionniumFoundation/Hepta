"""Current catalog replay and refusal controls for all three shipped schema sources."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_hia_agent_schema_sources as checker


class AgentSchemaSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checker._require_source_scope()
        cls.catalog = (checker.ROOT / checker.CATALOG).read_bytes()
        cls.generated = {
            name: checker.render_assembly(checker.document(raw=cls.catalog, profile=profile)).encode("utf-8")
            for profile, name in checker.SOURCES
        }

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-schema-source-") as directory:
            root = Path(directory)
            for name, raw in {checker.CATALOG: self.catalog, **self.generated}.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_complete_current_sources_reproduce_without_native_execution(self):
        result = checker.check()
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["native_execution"])
        self.assertEqual({row["profile"] for row in result["files"].values()},
                         {"input", "response", "verify"})

    def test_stale_input_and_verify_are_both_reported_without_overwrite(self):
        with self.tree() as root:
            names = [name for profile, name in checker.SOURCES if profile != "response"]
            for name in names:
                (root / name).write_bytes(self.generated[name] + b"\n")
            before = {name: (root / name).read_bytes() for _, name in checker.SOURCES}
            with self.assertRaisesRegex(ValueError, "complete current schema replay differs") as error:
                checker.check(root)
            for name in names:
                self.assertIn(name, str(error.exception))
            self.assertEqual(before, {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def changed_during_replay(self, name, replacement):
        with self.tree() as root:
            path = root / name
            original = checker.document
            changed = False

            def generate(*args, **kwargs):
                nonlocal changed
                value = original(*args, **kwargs)
                if not changed:
                    changed = True
                    if replacement:
                        alternate = path.with_name(path.name + ".replacement")
                        alternate.write_bytes(path.read_bytes())
                        os.replace(alternate, path)
                    else:
                        path.write_bytes(path.read_bytes() + b"\n")
                return value

            with patch.object(checker, "document", side_effect=generate):
                with self.assertRaisesRegex(ValueError, "catalog or schema source changed during replay"):
                    checker.check(root)

    def test_catalog_byte_change_and_same_byte_replacement_are_refused(self):
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(checker.CATALOG, replacement)

    def test_schema_byte_change_and_same_byte_replacement_are_refused(self):
        name = checker.SOURCES[-1][1]
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(name, replacement)

    def test_missing_shared_and_symlink_sources_refuse_before_author_entry(self):
        for kind in ("missing", "hardlink", "symlink"):
            with self.subTest(kind=kind), self.tree() as root:
                path = root / checker.SOURCES[0][1]
                other = path.with_name("retained.hepta")
                path.rename(other)
                if kind == "hardlink":
                    os.link(other, path)
                elif kind == "symlink":
                    path.symlink_to(other)
                with patch.object(checker, "document", side_effect=AssertionError("author entered")):
                    with self.assertRaises((OSError, ValueError)):
                        checker.check(root)

    def test_unknown_author_failure_cannot_publish_a_pass(self):
        with self.tree() as root:
            with patch.object(checker, "document", side_effect=ValueError("unsupported schema")):
                with self.assertRaisesRegex(ValueError, "unsupported schema"):
                    checker.check(root)
            self.assertEqual(self.generated,
                             {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def test_native_selections_refuse_before_source_read_or_author_entry(self):
        from hepta.hia_native_helpers import native_helpers_scope

        def refused():
            with patch.object(checker, "_capture", side_effect=AssertionError("source read")), \
                    patch.object(checker, "document", side_effect=AssertionError("author entered")):
                with self.assertRaisesRegex(ValueError, "refuses native owner selection"):
                    checker.check()

        for name in checker.HELPERS:
            for value in ("", "/must-not-open-native-manifest"):
                with self.subTest(selector=name, value=value), patch.dict(os.environ, {name: value}):
                    refused()
        with native_helpers_scope():
            refused()
        token = checker.MODULE_CORE_JSON_INTAKE.set(object())
        try:
            refused()
        finally:
            checker.MODULE_CORE_JSON_INTAKE.reset(token)



class ExternalRuntimeCatalogReplayTests(unittest.TestCase):
    """Exercise the real author with an inert external checker fixture."""

    RUNTIME_COMMIT = "02c390876d4681ddfb90bb9dd6269bbf4e6f6419"
    RUNTIME_PATH = "deploy/mcp_tool_contract.py"
    RUNTIME_CASES = (
        "runtime_catalog.reviewed_checker_accepts_catalog",
        "runtime_catalog.missing_annotation_rejected",
        "runtime_catalog.schema_drift_rejected",
    )
    CHECKER = """
import copy
def catalog(tools):
    if any("openWorldHint" not in tool["annotations"] for tool in tools):
        raise ValueError("missing annotation")
    return copy.deepcopy(tools)
def make_contract(tools):
    return catalog(tools)
class ToolContract:
    def __init__(self, value):
        self.expected = copy.deepcopy(value)
    def verify(self, tools):
        if catalog(tools) != self.expected:
            raise ValueError("catalog drift")
"""

    @contextmanager
    def author_tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-catalog-replay-") as directory:
            root = Path(directory) / "source"
            (root / "tools").mkdir(parents=True)
            (root / "docs").mkdir()
            driver = root / "tools/generate_hia_agent_native_contract.py"
            driver.write_bytes((checker.ROOT / "tools/generate_hia_agent_native_contract.py").read_bytes())
            document = "HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md"
            (root / "docs" / document).write_bytes((checker.ROOT / "docs" / document).read_bytes())
            yield root, driver, Path(directory) / "external-replay.json"

    def run_author(self, driver, arguments=(), runtime_source=None):
        from contextlib import redirect_stderr, redirect_stdout
        import io
        import json
        import runpy
        import subprocess
        import sys

        captured = io.StringIO()
        calls = []

        def git_read(argv, **kwargs):
            self.assertEqual(argv, [
                "git", "-C", "/fixture/runtime", "show",
                self.RUNTIME_COMMIT + ":" + self.RUNTIME_PATH,
            ])
            self.assertEqual(kwargs, {"check": True, "capture_output": True, "timeout": 10})
            self.assertIsNotNone(runtime_source, "unrequested external Runtime replay")
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, stdout=runtime_source.encode())

        with patch.object(sys, "argv", [str(driver), *map(str, arguments)]), \
                patch.object(sys, "path", list(sys.path)), \
                patch("subprocess.run", side_effect=git_read), \
                redirect_stdout(captured), redirect_stderr(io.StringIO()):
            runpy.run_path(str(driver), run_name="__main__")
        return json.loads(captured.getvalue()), calls

    def outputs(self, root):
        return {name: (root / "docs" / name).read_bytes() for name in (
            "HIA_AGENT_NATIVE_TOOL_CATALOG.json",
            "HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json",
        )}

    def test_optional_replay_keeps_complete_canonical_bytes_and_all_three_checks(self):
        from hashlib import sha256
        import json

        with self.author_tree() as (root, driver, external):
            baseline, no_calls = self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--runtime-checkout", "/fixture/runtime",
                         "--runtime-report", external), self.CHECKER)
            self.assertEqual(no_calls, [])
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.outputs(root), before)
            canonical = json.loads(before["HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"])
            self.assertEqual(canonical["runtime_catalog_check"], {"status": "not_run"})
            from hepta.hia_core_upgrade import migration_declaration

            adapters = migration_declaration()["adapters"]
            self.assertEqual([row["adapter"] for row in adapters], [
                "upgrade_core_to_v6", "upgrade_core_to_v7",
                "import_legacy_composite_v2", "upgrade_core_v8_to_v9",
            ])
            migration_checks = []
            for adapter in adapters:
                name = "candidate.migrate." + adapter["adapter"]
                migration_checks.append(
                    {"case": name, "expected": "accept", "passed": True})
                migration_checks.extend(
                    {"case": name + ".reject_" + field,
                     "expected": "reject", "passed": True}
                    for field in ("adapter", "target_core_schema", "legacy_profile",
                                  "behavior_equivalence_proved"))
            self.assertEqual(len(migration_checks), 20)
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"].startswith("candidate.migrate.")],
                migration_checks)
            retained = [row for row in canonical["checks"]
                        if not row["case"].startswith("candidate.migrate.")]
            self.assertEqual(len(retained), 380)
            # Complete ordered checks from b158b21a453b6ac86987a97757f141ee810b8ebc.
            self.assertEqual(
                sha256(json.dumps(retained, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=True).encode("ascii")).hexdigest(),
                "46bb09e54fad30b43d51a39cc45c8b9cc30534e731b5180e6d6e365a86ebe881")
            self.assertEqual(canonical["check_count"], 380 + len(migration_checks))
            self.assertEqual(len(canonical["checks"]), canonical["check_count"])
            self.assertEqual(len({row["case"] for row in canonical["checks"]}),
                             canonical["check_count"])
            self.assertEqual(canonical["catalog_sha256"],
                             sha256(before["HIA_AGENT_NATIVE_TOOL_CATALOG.json"]).hexdigest())
            self.assertEqual(canonical["generator_sha256"],
                             sha256(driver.read_bytes()).hexdigest())
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"] in self.RUNTIME_CASES], [])
            self.assertEqual(
                [row for row in canonical["checks"]
                 if row["case"].startswith("runtime_catalog.")],
                [{"case": "runtime_catalog.explicit_four_boolean_annotations",
                  "passed": True}])
            replay = json.loads(external.read_bytes())
            self.assertEqual(replay, summary["runtime_catalog_replay"])
            self.assertEqual(replay["check_count"], 3)
            self.assertEqual(replay["checks"], [
                {"case": name, "passed": True} for name in self.RUNTIME_CASES])
            self.assertEqual(replay["canonical_report_sha256"],
                             sha256(before["HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"]).hexdigest())
            self.assertEqual(replay["catalog_sha256"], canonical["catalog_sha256"])
            self.assertEqual(replay["generator_sha256"], canonical["generator_sha256"])
            self.assertEqual(replay["runtime_catalog_check"]["source_commit"], self.RUNTIME_COMMIT)
            self.assertEqual(replay["runtime_catalog_check"]["source_path"], self.RUNTIME_PATH)
            self.assertEqual(replay["runtime_catalog_check"]["source_sha256"],
                             sha256(self.CHECKER.encode()).hexdigest())
            self.assertTrue(replay["claims"]["runtime_catalog_checker_replayed"])
            self.assertTrue(all(value is False for name, value in replay["claims"].items()
                                if name != "runtime_catalog_checker_replayed"))
            self.assertEqual({key: summary[key] for key in baseline}, baseline)

    def test_check_mode_replays_external_checks_without_modifying_canonical_outputs(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--check", "--runtime-checkout", "/fixture/runtime",
                         "--runtime-report", external), self.CHECKER)
            self.assertEqual(len(calls), 1)
            self.assertEqual(summary["runtime_catalog_replay"]["check_count"], 3)
            self.assertEqual(self.outputs(root), before)
            self.assertTrue(external.is_file())

    def test_external_refusal_and_each_missing_negative_check_cannot_publish_a_pass(self):
        refused = self.CHECKER.replace(
            "        if catalog(tools) != self.expected:",
            "        if True:")
        missing_annotation_accepted = self.CHECKER.replace(
            'if any("openWorldHint" not in tool["annotations"] for tool in tools):',
            "if False:")
        changed_catalog_accepted = self.CHECKER.replace(
            "        if catalog(tools) != self.expected:",
            "        if False:")
        for source, error in (
                (refused, ValueError),
                (missing_annotation_accepted, AssertionError),
                (changed_catalog_accepted, AssertionError)):
            with self.subTest(source=source), self.author_tree() as (root, driver, external):
                self.run_author(driver)
                before = self.outputs(root)
                with self.assertRaises(error):
                    self.run_author(
                        driver, ("--runtime-checkout", "/fixture/runtime",
                                 "--runtime-report", external), source)
                self.assertEqual(self.outputs(root), before)
                self.assertFalse(external.exists())

    def test_stale_canonical_check_refuses_before_external_replay_without_overwriting(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            path = root / "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"
            path.write_bytes(path.read_bytes() + b"\n")
            before = self.outputs(root)
            with self.assertRaisesRegex(SystemExit, "current catalog author outputs differ"):
                self.run_author(
                    driver, ("--check", "--runtime-checkout", "/fixture/runtime",
                             "--runtime-report", external))
            self.assertEqual(self.outputs(root), before)
            self.assertFalse(external.exists())

    def test_report_requires_explicit_runtime_and_new_external_destination(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            external.write_bytes(b"retained external report\n")
            for arguments in (
                    ("--runtime-report", external),
                    ("--runtime-checkout", "/fixture/runtime",
                     "--runtime-report", root / "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"),
                    ("--runtime-checkout", "/fixture/runtime", "--runtime-report", external)):
                with self.subTest(arguments=arguments), self.assertRaises(SystemExit):
                    self.run_author(driver, arguments)
            self.assertEqual(self.outputs(root), before)
            self.assertEqual(external.read_bytes(), b"retained external report\n")

    def test_original_checkout_option_preserves_external_results_on_stdout(self):
        with self.author_tree() as (root, driver, external):
            self.run_author(driver)
            before = self.outputs(root)
            summary, calls = self.run_author(
                driver, ("--runtime-checkout", "/fixture/runtime"), self.CHECKER)
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.outputs(root), before)
            self.assertEqual(summary["runtime_catalog_replay"]["checks"], [
                {"case": name, "passed": True} for name in self.RUNTIME_CASES])
            self.assertFalse(external.exists())

class SchemaAuthorCompactionTests(unittest.TestCase):
    """Finite author transformations, not native compilation qualifications."""


    @staticmethod
    def lower_widen_fixture(source, *, inline):
        import ast
        from hepta.hia_program import verify_program
        from tools import generate_hia_agent_schema as author
        nodes = ast.parse(source).body
        total = author.total_scalar_functions(nodes)
        if inline:
            nodes = author._response_schema_nodes(nodes)
        names = {node.name: f"f{index}" for index, node in enumerate(nodes)}
        signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                                  node.returns.id) for node in nodes}
        functions = []
        for node in nodes:
            builder_class = author._ResponseSchemaBuilder if inline else author.LinkerBuilder
            builder = builder_class(node, names, signatures, total)
            builder.statements(node.body)
            functions.append({"name": names[node.name],
                "params": [builder.param(value) for value in builder.params],
                "returns": [builder.returns], "effects": ["read", "write", "trap"],
                "entry": "b0", "blocks": builder.blocks})
        document = {"schema": "hepta.hia.program.v8", "module": "schema_widen_fixture",
                    "functions": functions}
        verify_program(document)
        return document, names

    def test_response_widen_requires_the_complete_original_identity_and_direct_calls(self):
        import ast
        from tools import generate_hia_agent_schema as author
        identity = "def widen(value:u64) -> u64:\n    return value\n"
        entry = "def sample(value:u32) -> u64:\n    return widen(value)\n"
        nodes = ast.parse(entry + identity).body
        frozen = ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False)
        retained = author._response_schema_nodes(nodes)
        self.assertEqual([node.name for node in retained], ["sample"])
        self.assertIs(retained[0], nodes[0])
        self.assertEqual(ast.dump(ast.Module(body=nodes, type_ignores=[]),
                                  include_attributes=False), frozen)
        changed = (
            "", identity + identity,
            identity.replace("return value", "return value + 0"),
            identity.replace("return value", "return 0"),
            identity.replace("value:u64", "value:u32"),
            identity.replace("-> u64", "-> u32"),
            identity.replace("value:u64", "value:u64 = 0"),
            identity.replace("value:u64", "value:u64, other:u64"),
            "@decorator\n" + identity,
            identity.replace("return value", "value = value\n    return value"),
        )
        for replacement in changed:
            with self.subTest(identity=replacement), self.assertRaisesRegex(
                    ValueError, "exact private widen identity"):
                author._response_schema_nodes(ast.parse(entry + replacement).body)
        with self.assertRaisesRegex(ValueError, "exact private widen identity"):
            author._response_schema_nodes(ast.parse(identity + entry).body)
        for expression in ("widen", "widen()", "widen(value, value)",
                           "widen(value=value)", "widen(*value)", "widen(**value)"):
            source = entry.replace("widen(value)", expression) + identity
            with self.subTest(expression=expression), self.assertRaisesRegex(
                    ValueError, "one direct positional argument"):
                author._response_schema_nodes(ast.parse(source).body)

    def test_response_widen_preserves_actual_casts_and_original_type_rejection(self):
        from hepta.hia_program import execute_program, HIAProgramRejected
        identity = "def widen(value:u64) -> u64:\n    return value\n"
        cases = (
            ("u8", (0, 1, 255)),
            ("u32", (0, 1, 1 << 31, (1 << 32) - 1)),
            ("u64", (0, 1 << 32, (1 << 64) - 1)),
            ("i64", (-(1 << 63), -1, 0, (1 << 63) - 1)),
        )
        for typ, values in cases:
            for expression in ("widen(value)", "widen(widen(value))"):
                source = f"def sample(value:{typ}) -> u64:\n    return {expression}\n" + identity
                original, old_names = self.lower_widen_fixture(source, inline=False)
                candidate, names = self.lower_widen_fixture(source, inline=True)
                self.assertEqual(len(original["functions"]), len(candidate["functions"]) + 1)
                operations = [op for function in candidate["functions"]
                              for block in function["blocks"] for op in block["ops"]]
                self.assertFalse(any(op["op"] == "call" for op in operations))
                self.assertEqual(sum(op["op"] == "int.cast" for op in operations),
                                 0 if typ == "u64" else 1)
                for value in values:
                    with self.subTest(typ=typ, value=value, expression=expression):
                        expected = execute_program(original, old_names["sample"], [value])
                        actual = execute_program(candidate, names["sample"], [value])
                        self.assertEqual(actual["status"], "returned")
                        self.assertEqual(actual["values"], expected["values"])
                        self.assertEqual(actual["values"], [value % (1 << 64)])
        for typ in ("bool", "readbuf", "mutbuf"):
            source = f"def sample(value:{typ}) -> u64:\n    return widen(value)\n" + identity
            codes = []
            for inline in (False, True):
                with self.subTest(rejected_type=typ, inline=inline):
                    with self.assertRaises(HIAProgramRejected) as failure:
                        self.lower_widen_fixture(source, inline=inline)
                    codes.append(failure.exception.code)
            self.assertEqual(codes[0], codes[1])

    @staticmethod
    def widen_owned_entry(document, selected, index):
        from hepta.hia_opcodes import EFFECTS
        operations = []
        serial = 0
        def emit(op, args=(), typ=None, **attrs):
            nonlocal serial
            value = "owned_" + str(serial) if typ is not None else None
            serial += 1
            operations.append({"op": op, "args": list(args),
                "out": [] if value is None else [{"name": value, "type": typ}], "attrs": attrs})
            return value
        def constant(value, typ="u64"):
            return emit("const", typ=typ, value=value)
        owner = emit("buffer.new", [constant(2, "usize")], "buffer")
        view = emit("borrow.mut", [owner], "mutbuf")
        emit("buffer.store", [view, constant(0, "usize"), constant(0, "u8")])
        emit("buffer.store", [view, constant(1, "usize"), constant(255, "u8")])
        result = emit("call", [view, constant(index)], "u64", function=selected)
        count = emit("buffer.load", [view, constant(0, "usize")], "u8")
        emit("loan.end", [view])
        emit("owner.drop", [owner])
        document["functions"].append({"name": "owned_entry", "params": [],
            "returns": ["u64", "u8"], "effects": sorted(EFFECTS), "entry": "entry",
            "blocks": [{"id": "entry", "params": [], "ops": operations,
                        "term": {"op": "ret", "values": [result, count]}}]})
        return document

    def test_response_widen_keeps_one_effectful_argument_and_first_trap(self):
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_program_runtime import HIAProgramTrap
        identity = "def widen(value:u64) -> u64:\n    return value\n"
        effect = ("def effect(w:mutbuf, index:u64) -> u32:\n"
                  "    store(w, 0, byte(w, 0) + 1)\n"
                  "    return byte(w, index)\n")
        for index, later_trap, expected in ((1, False, [255, 1]),
                                            (2, False, "bounds"),
                                            (1, True, "overflow"),
                                            (2, True, "bounds")):
            tail = "value + (1 << 64)" if later_trap else "value"
            source = ("def sample(w:mutbuf, index:u64) -> u64:\n"
                      "    value = widen(effect(w, index))\n"
                      f"    return {tail}\n" + identity + effect)
            observed = []
            for inline in (False, True):
                with self.subTest(index=index, later_trap=later_trap, inline=inline):
                    document, names = self.lower_widen_fixture(source, inline=inline)
                    entry = next(fn for fn in document["functions"] if fn["name"] == names["sample"])
                    effect_calls = [op for block in entry["blocks"] for op in block["ops"]
                                    if op["op"] == "call"
                                    and op["attrs"]["function"] == names["effect"]]
                    self.assertEqual(len(effect_calls), 1)
                    document = self.widen_owned_entry(document, names["sample"], index)
                    verify_program(document)
                    if isinstance(expected, list):
                        result = execute_program(document, "owned_entry", [])
                        self.assertEqual(result["status"], "returned")
                        observed.append(result["values"])
                    else:
                        with self.assertRaises(HIAProgramTrap) as failure:
                            execute_program(document, "owned_entry", [])
                        observed.append(failure.exception.code)
            self.assertEqual(observed, [expected, expected])


    @staticmethod
    def original_schema_table(name, entries):
        # The complete original emitter is the reference, including eager
        # word loads and its ordered last-match-wins selection.
        lines = [f'def {name}(w:mutbuf, start:u64, size:u64) -> u64:']
        for offset in range(0, max(len(text) for _, text in entries), 8):
            lines += [f'    word_{offset} = 0', f'    if size > {offset}:',
                      f'        remaining = size - {offset}',
                      f'        word_{offset} = ascii_word(w, start + {offset}, choose(remaining > 8, 8, remaining))']
        lines.append('    selected = 0')
        for value, text in entries:
            raw = text.encode('ascii')
            checks = [f'size == {len(raw)}']
            for offset in range(0, len(raw), 8):
                word = raw[offset:offset + 8]
                checks.append(f'word_{offset} == {int.from_bytes(word, "little")}')
            condition = ' and '.join(checks)
            lines.append(f'    selected = choose({condition}, {value}, selected)')
        lines.append('    return selected')
        return '\n'.join(lines) + '\n'

    def test_response_table_heads_preserve_complete_reads_and_last_match(self):
        import ast
        from tools import generate_hia_agent_schema as author
        entries = [(1, ""), (2, "\0"), (3, "A"), (4, "A\0"),
                   (5, "ABCDEFGH"), (6, "ABCDEFGH\0"),
                   (7, "ABCDEFGH\0\0"), (8, "ABCDEFGH12345678"),
                   (9, "ABCDEFGH123456789"), (0, "A"), (11, "A")]
        original = self.original_schema_table("lookup", entries)
        self.assertEqual(author.table("lookup", entries), original)
        candidate = author.table("lookup", entries, share_heads=True)
        old_node, new_node = (ast.parse(text).body[0] for text in (original, candidate))
        stop = next(i for i, statement in enumerate(old_node.body)
                    if isinstance(statement, ast.Assign)
                    and statement.targets[0].id == "selected")
        self.assertEqual([ast.dump(node, include_attributes=False)
                          for node in old_node.body[:stop]],
                         [ast.dump(node, include_attributes=False)
                          for node in new_node.body[:stop]])
        head_calls = [node for node in ast.walk(new_node)
                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id == "_schema_table_head"]
        expected_heads = {(len(text.encode("ascii")),
                           int.from_bytes(text.encode("ascii")[:8], "little"))
                          for _, text in entries if text}
        self.assertEqual(len(head_calls), len(expected_heads))
        mask = (1 << 64) - 1
        payloads = [text.encode("ascii") for _, text in entries] + [
            b"unknown", b"ABCDEFGH123456780", b"\xff", b"A\x80", bytes(range(32))]
        for payload in payloads:
            for start, size in ((0, len(payload)), (0, 0), (0, 1), (0, 8),
                                (0, 9), (0, 17), (0, mask), (1, len(payload)),
                                (mask, 1), (mask - 7, 9)):
                observations = []
                for shared, text in ((False, original), (True, candidate)):
                    reads = []
                    def ascii_word(workspace, offset, count):
                        value = 0
                        for index in range(count):
                            address = (offset + index) & mask
                            reads.append(address)
                            if address >= len(workspace):
                                raise LookupError(("bounds", address))
                            value |= workspace[address] << (index * 8)
                        return value
                    namespace = {"mutbuf": bytes, "u64": int, "bool": bool,
                                 "choose": lambda c, yes, no: yes if c else no,
                                 "ascii_word": ascii_word}
                    exec(compile((author.SCHEMA_TABLE_HEAD if shared else "") + text,
                                 "<schema-table-head-observation>", "exec"), namespace)
                    try:
                        result = ("returned", namespace["lookup"](payload, start, size))
                    except LookupError as error:
                        result = ("rejected", error.args)
                    observations.append((result, tuple(reads)))
                with self.subTest(payload=payload, start=start, size=size):
                    self.assertEqual(observations[0], observations[1])
                    if start == 0 and size == len(payload):
                        matches = [value for value, text in entries
                                   if text.encode("ascii") == payload]
                        self.assertEqual(observations[1][0],
                                         ("returned", matches[-1] if matches else 0))
        for invalid in (None, 0, 1, "yes"):
            with self.subTest(flag=invalid), self.assertRaises(ValueError):
                author.table("lookup", entries, share_heads=invalid)
        for shared in (False, True):
            with self.assertRaises(ValueError):
                author.table("lookup", [], share_heads=shared)
            with self.assertRaises(UnicodeEncodeError):
                author.table("lookup", [(1, "\u0100")], share_heads=shared)

    @staticmethod
    def table_owned_entry(document, selected, payload, arguments):
        from hepta.hia_opcodes import EFFECTS
        operations = []
        serial = 0
        def emit(op, args=(), typ=None, **attrs):
            nonlocal serial
            value = "table_owned_" + str(serial) if typ is not None else None
            serial += 1
            operations.append({"op": op, "args": list(args),
                "out": [] if value is None else [{"name": value, "type": typ}], "attrs": attrs})
            return value
        def constant(value, typ="u64"):
            return emit("const", typ=typ, value=value)
        owner = emit("buffer.new", [constant(len(payload), "usize")], "buffer")
        view = emit("borrow.mut", [owner], "mutbuf")
        for index, byte in enumerate(payload):
            emit("buffer.store", [view, constant(index, "usize"), constant(byte, "u8")])
        result = emit("call", [view, *(constant(value) for value in arguments)],
                      "u64", function=selected)
        emit("loan.end", [view])
        emit("owner.drop", [owner])
        document["functions"].append({"name": "table_owned_entry", "params": [],
            "returns": ["u64"], "effects": sorted(EFFECTS), "entry": "entry",
            "blocks": [{"id": "entry", "params": [], "ops": operations,
                        "term": {"op": "ret", "values": [result]}}]})
        return document

    def test_response_table_head_uses_actual_u64_core_and_preserves_first_trap(self):
        import ast
        from copy import deepcopy
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_program_runtime import HIAProgramTrap
        from tools import generate_hia_agent_schema as author
        pure, names = self.lower_widen_fixture(author.SCHEMA_TABLE_HEAD, inline=False)
        head = pure["functions"][0]
        self.assertEqual([operation["op"] for block in head["blocks"]
                          for operation in block["ops"]],
                         ["compare.eq", "compare.eq", "bool.and"])
        edges = (0, 1, 255, (1 << 32) - 1, 1 << 32, 1 << 63, (1 << 64) - 1)
        for first in edges:
            for second in edges:
                arguments = [first, second, second, first]
                result = execute_program(pure, names["_schema_table_head"], arguments)
                self.assertEqual(result["values"], [first == second and second == first])
                arguments = [first, first, second, second]
                self.assertEqual(execute_program(
                    pure, names["_schema_table_head"], arguments)["values"], [True])
        ascii_node = next(node for node in ast.parse(author.HELPERS).body
                          if node.name == "ascii_word")
        ascii_source = ast.get_source_segment(author.HELPERS, ascii_node) + "\n"
        entries = [(1, "A"), (2, "ABCDEFGH"), (3, "ABCDEFGH\0"),
                   (4, "ABCDEFGH123456789"), (11, "A")]
        documents = []
        for shared in (False, True):
            lookup = (author.table("lookup", entries, share_heads=True) if shared
                      else self.original_schema_table("lookup", entries))
            source = ("def sample(w:mutbuf, start:u64, size:u64, shift:u64) -> u64:\n"
                      "    value = lookup(w, start, size)\n"
                      "    return value + (1 << shift)\n" + lookup + ascii_source
                      + (author.SCHEMA_TABLE_HEAD if shared else ""))
            documents.append(self.lower_widen_fixture(source, inline=False))
        cases = ((b"A", 0, 1, 0, [12]), (b"ABCDEFGH", 0, 8, 0, [3]),
                 (b"ABCDEFGH\0", 0, 9, 0, [4]),
                 (b"ABCDEFGH123456789", 0, 17, 0, [5]),
                 (b"unknown", 0, 7, 0, [1]),
                 (b"A", 0, 0, 0, [1]),
                 (b"A", 0, 2, 64, "bounds"),
                 (b"A", (1 << 64) - 1, 1, 64, "bounds"),
                 (b"A", 0, 1, 64, "overflow"))
        for payload, start, size, shift, expected in cases:
            observed = []
            for document, names in documents:
                current = self.table_owned_entry(deepcopy(document), names["sample"],
                                                  payload, [start, size, shift])
                verify_program(current)
                with self.subTest(payload=payload, start=start, size=size, shift=shift):
                    if isinstance(expected, list):
                        observed.append(execute_program(current, "table_owned_entry", [])["values"])
                    else:
                        with self.assertRaises(HIAProgramTrap) as failure:
                            execute_program(current, "table_owned_entry", [])
                        observed.append(failure.exception.code)
            self.assertEqual(observed, [expected, expected])

    def test_response_boolean_dispatch_requires_exact_single_get_and_live_references(self):
        import ast
        from tools import generate_hia_agent_schema as author
        catalog = author.Catalog(compact_properties=True)
        catalog.uses_property_dispatch = True
        catalog.property_predicates["_schema_boolean(w, node)"] = 1
        current = catalog.property_dispatch()
        original = ("def _schema_property_dispatch(s:readbuf, w:mutbuf, node:u64, predicate:u64) -> u64:\n"
                    "    if predicate == 0:\n        return 1\n"
                    "    if predicate == 1:\n        return _schema_boolean(w, node)\n"
                    "    return 0\n")
        for kind in (0, 1, 2, 3, 4, (1 << 64) - 1):
            for predicate in (0, 1, 2):
                observed = []
                for body in (original, current):
                    reads = []
                    def get(workspace, node):
                        reads.append(node)
                        return kind
                    namespace = {"readbuf": dict, "mutbuf": dict, "u64": int,
                                 "choose": lambda c, yes, no: yes if c else no, "get": get}
                    exec(compile(author.SCHEMA_LEAF_PREDICATES + body,
                                 "<schema-boolean-single-read>", "exec"), namespace)
                    result = namespace["_schema_property_dispatch"]({}, {}, 64, predicate)
                    observed.append((result, reads))
                self.assertEqual(observed[0], observed[1])
                self.assertEqual(observed[1][1], [64] if predicate == 1 else [])
        for body in (original, current):
            reads = []
            def bad_get(workspace, node):
                reads.append(node)
                raise LookupError("original get failed")
            namespace = {"readbuf": dict, "mutbuf": dict, "u64": int,
                         "choose": lambda c, yes, no: yes if c else no, "get": bad_get}
            exec(compile(author.SCHEMA_LEAF_PREDICATES + body,
                         "<schema-boolean-original-trap>", "exec"), namespace)
            with self.assertRaisesRegex(LookupError, "original get failed"):
                namespace["_schema_property_dispatch"]({}, {}, 64, 1)
            self.assertEqual(reads, [64])
        remaining = author._response_leaf_predicates([current])
        self.assertNotIn("_schema_boolean", [node.name for node in ast.parse(remaining).body])
        for reference in ("def probe(w:mutbuf, node:u64) -> u64:\n    return _schema_boolean(w, node)\n",
                          "def probe(w:mutbuf, node:u64) -> u64:\n    return _schema_boolean\n"):
            self.assertEqual(author._response_leaf_predicates([reference]),
                             author.SCHEMA_LEAF_PREDICATES)
        old = author.SCHEMA_LEAF_PREDICATES
        for changed in (old.replace("kind = get(w, node)", "kind = get(w, node + 8)"),
                        old.replace("kind = get(w, node)", "kind = get(w, node)\n    extra = get(w, node)"),
                        old.replace("kind == 2", "kind == 3"),
                        old.replace("node:u64", "node:u32", 1),
                        old + author._response_boolean_source()):
            with self.subTest(helper=changed), patch.object(author, "SCHEMA_LEAF_PREDICATES", changed):
                with self.assertRaisesRegex(ValueError, "exact private single-get"):
                    catalog.property_dispatch()
                with self.assertRaisesRegex(ValueError, "exact private single-get"):
                    author._response_leaf_predicates([current])

    def test_response_literal_folding_retains_actual_effects_and_checked_traps(self):
        from copy import deepcopy
        from hepta.hia_program import execute_program, verify_program, HIAProgramRejected
        from hepta.hia_program_runtime import HIAProgramTrap
        from tools import generate_hia_agent_schema as author
        source = ("def sample(w:mutbuf, index:u64) -> u64:\n"
                  "    store(w, 0, byte(w, 0) + 1)\n"
                  "    value = narrow(257)\n"
                  "    return value + (1 << index)\n"
                  "def narrow(value:u8) -> u64:\n    return value\n")
        original, names = self.lower_widen_fixture(source, inline=False)
        frozen = deepcopy(original)
        folded = author.fold_authoring_constants(original)
        self.assertEqual(original, frozen)
        old_casts = sum(op["op"] == "int.cast" for fn in original["functions"]
                        for block in fn["blocks"] for op in block["ops"])
        new_casts = sum(op["op"] == "int.cast" for fn in folded["functions"]
                        for block in fn["blocks"] for op in block["ops"])
        self.assertLess(new_casts, old_casts)
        retained = lambda value: [(fn["name"], block["id"], op["op"], op["attrs"])
            for fn in value["functions"] for block in fn["blocks"] for op in block["ops"]
            if op["op"] not in {"const", "int.cast", "int.add.wrap", "int.sub.wrap", "int.mul.wrap"}]
        self.assertEqual(retained(original), retained(folded))
        for index, expected in ((0, [2, 1]), (1, [3, 1]), (64, "overflow")):
            observed = []
            for document in (original, folded):
                current = self.widen_owned_entry(deepcopy(document), names["sample"], index)
                verify_program(current)
                if isinstance(expected, list):
                    observed.append(execute_program(current, "owned_entry", [])["values"])
                else:
                    with self.assertRaises(HIAProgramTrap) as failure:
                        execute_program(current, "owned_entry", [])
                    observed.append(failure.exception.code)
            self.assertEqual(observed, [expected, expected])
        invalid = deepcopy(original)
        operation = next(op for fn in invalid["functions"] for block in fn["blocks"]
                         for op in block["ops"] if op["op"] == "const"
                         and op["attrs"].get("value") == 257)
        operation["out"][0]["type"] = "u8"
        with self.assertRaises(HIAProgramRejected):
            author.fold_authoring_constants(invalid)

    @staticmethod
    def literal_ops(prefix, value=7, typ="u64", cast=None):
        name = prefix + "_literal"
        operations = [{"op": "const", "args": [],
                       "out": [{"name": name, "type": typ}], "attrs": {"value": value}}]
        if cast is not None:
            result = prefix + "_cast"
            operations.append({"op": "int.cast", "args": [name],
                               "out": [{"name": result, "type": cast}],
                               "attrs": {"mode": "wrap"}})
            name = result
        return operations, name

    @classmethod
    def branch_document(cls, *, resources=False, argument=False, returns="u64"):
        from copy import deepcopy
        parameters = [{"name": "flag", "type": "bool"}]
        forwarded = []
        if resources:
            forwarded += [{"name": "source", "type": "readbuf"},
                          {"name": "writer", "type": "mutbuf"}]
        if argument:
            forwarded.append({"name": "argument", "type": "u64"})
        parameters += deepcopy(forwarded)
        entry = {"id": "entry", "params": deepcopy(parameters), "ops": [], "term": {
            "op": "branch", "cond": "flag",
            "then": {"target": "left", "args": [item["name"] for item in forwarded]},
            "else": {"target": "right", "args": [item["name"] for item in forwarded]}}}
        blocks = [entry]
        for prefix in ("left", "right"):
            operations, result = cls.literal_ops(prefix, typ=returns)
            blocks.append({"id": prefix,
                "params": [{"name": prefix + "_" + item["name"], "type": item["type"]}
                           for item in forwarded],
                "ops": operations, "term": {"op": "ret", "values": [result]}})
        return {"schema": "hepta.hia.program.v8", "module": "schema_tail_controls",
                "functions": [{"name": "schema_tail", "params": parameters,
                    "returns": [returns], "effects": ["read", "write", "trap"],
                    "entry": "entry", "blocks": blocks}]}

    def test_inline_leaf_predicates_match_original_rules_and_short_circuit_payload_reads(self):
        import ast
        from tools.generate_hia_agent_schema import Catalog
        leaves = [{"type": kind} for kind in ("string", "array", "object", "null", "boolean")]
        leaves += [{"const": "first"}, {"type": "string", "const": "first"},
                   {"enum": ["first", "second", "first"]},
                   {"type": "string", "enum": ["first", "second"]},
                   {"type": "string", "const": "first", "description": "annotation"},
                   {"const": False}, {"const": True}, {"const": None}]
        for schema in leaves:
            reference, candidate = Catalog(), Catalog()
            name = reference.add(schema)
            expression = candidate._inline_leaf(schema, "node")
            self.assertIsInstance(expression, str)
            self.assertEqual(candidate.symbols, reference.symbols)
            self.assertEqual(candidate.rules, {})
            if type(schema.get("const")) is str or "enum" in schema:
                calls = [node for node in ast.walk(ast.parse(expression, mode="eval"))
                         if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                         and node.func.id == "value_symbol"]
                self.assertEqual(len(calls), 1)
            for kind in range(8):
                for symbol in (0, *reference.symbols.values(), 63):
                    with self.subTest(schema=schema, kind=kind, symbol=symbol):
                        observed, selected = [], []
                        def get(workspace, offset):
                            observed.append(offset)
                            if offset == 64:
                                return kind
                            self.assertEqual(kind, 4, "non-string payload was accessed")
                            self.assertIn(offset, (88, 96))
                            return 1024 if offset == 88 else 5
                        def value_symbol(workspace, start, size):
                            self.assertEqual((kind, start, size), (4, 1024, 5))
                            selected.append(symbol)
                            return symbol
                        namespace = {"readbuf": bytes, "mutbuf": dict, "u64": int,
                            "get": get, "value_symbol": value_symbol,
                            "choose": lambda condition, yes, no: yes if condition else no}
                        body = "\n".join(body for _, body in reference.rules.values())
                        exec(compile(body, "<original-schema-leaf>", "exec"), namespace)
                        expected = namespace[name](b"", {}, 64)
                        observed.clear()
                        selected.clear()
                        actual = eval(compile(expression, "<inline-schema-leaf>", "eval"),
                                      namespace, {"s": b"", "w": {}, "node": 64})
                        self.assertEqual(actual, expected)
                        self.assertIn(actual, (0, 1))
                        if kind != 4:
                            self.assertTrue(all(offset == 64 for offset in observed))
                            self.assertEqual(selected, [])

    def test_numeric_const_inlining_keeps_the_original_checker_and_refusal(self):
        from tools.generate_hia_agent_schema import Catalog
        for value in (0, 1, 5, 13, (1 << 64) - 1):
            original, candidate = Catalog(), Catalog()
            name = original.add({"const": value})
            expression = candidate._inline_leaf({"const": value}, "node")
            calls = []
            def numeric(source, workspace, node, low, high):
                calls.append((source, workspace, node, low, high))
                if outcome == "refuse":
                    raise ValueError("original numeric owner refusal")
                return outcome
            namespace = {"readbuf": bytes, "mutbuf": dict, "u64": int,
                         "integer_u64_between": numeric}
            exec(compile("\n".join(body for _, body in original.rules.values()),
                         "<original-numeric-leaf>", "exec"), namespace)
            source, workspace = b"original", {}
            for outcome in (0, 1, "refuse"):
                observations = []
                for run in (lambda: namespace[name](source, workspace, 64),
                            lambda: eval(expression, namespace,
                                         {"s": source, "w": workspace, "node": 64})):
                    calls.clear()
                    if outcome == "refuse":
                        with self.assertRaisesRegex(ValueError, "original numeric owner refusal"):
                            run()
                    else:
                        self.assertEqual(run(), outcome)
                    observations.append(list(calls))
                self.assertEqual(observations[0], observations[1])
                self.assertEqual(observations[0], [(source, workspace, 64, value, value)])

    def test_required_only_keeps_nonobjects_full_scan_unknown_keys_and_padding(self):
        from tools import generate_hia_agent_schema as author
        required_sets = ([], ["a"], ["a", "b"], ["a", "b", "a", "c", "d"])
        present_sets = ([], ["unknown"], ["a", "unknown"], ["unknown", "a", "b"],
                        ["a", "b", "c", "d", "unknown"])
        for required in required_sets:
            reference, candidate = author.Catalog(), author.Catalog()
            # Property keys have no value-symbol bitmap limit.
            for index in range(70):
                reference.symbol(reference.keys, "prior_" + str(index))
                candidate.symbol(candidate.keys, "prior_" + str(index))
            schema = {"required": required}
            name = reference.add(schema)
            expression = candidate._inline_leaf(schema, "node")
            self.assertIsInstance(expression, str)
            self.assertEqual(candidate.keys, reference.keys)
            self.assertEqual(list(candidate.keys)[70:], list(dict.fromkeys(required)))
            for kind in range(8):
                for present in present_sets:
                    with self.subTest(required=required, kind=kind, present=present):
                        memory = {64: kind, 88: 1 if present else author.END}
                        texts = {}
                        for index, field in enumerate(present, 1):
                            record, address = 64 + index * 56, 8192 + index
                            memory.update({record + 16: index + 1 if index < len(present) else author.END,
                                           record + 40: address, record + 48: len(field)})
                            texts[address] = field
                        reads, visited = [], []
                        def get(workspace, offset):
                            reads.append(offset)
                            if kind != 6:
                                self.assertEqual(offset, 64, "nonobject child chain was read")
                            return memory[offset]
                        def property_key(workspace, address, size):
                            field = texts[address]
                            self.assertEqual(size, len(field))
                            visited.append(field)
                            return reference.keys.get(field, 0)
                        namespace = {"readbuf": bytes, "mutbuf": dict, "u64": int,
                                     "get": get, "property_key": property_key,
                                     "choose": lambda condition, yes, no: yes if condition else no}
                        code = "\n".join(body for _, body in reference.rules.values())
                        exec(compile(code + author.REQUIRED_PROPERTIES,
                                     "<required-property-authors>", "exec"), namespace)
                        expected = namespace[name](b"", {}, 64)
                        original_reads, original_visits = list(reads), list(visited)
                        reads.clear()
                        visited.clear()
                        actual = eval(expression, namespace, {"s": b"", "w": {}, "node": 64})
                        self.assertEqual(actual, expected)
                        self.assertEqual(reads, original_reads)
                        self.assertEqual(visited, original_visits)
                        self.assertEqual(visited, present if kind == 6 and required else [])
                        semantic = kind != 6 or set(required).issubset(present)
                        self.assertEqual(actual, int(semantic))

    def test_inline_symbol_order_and_bitmap_boundary_keep_original_contract(self):
        from tools.generate_hia_agent_schema import Catalog
        class OriginalCalls(Catalog):
            def _inline_leaf(self, schema, node):
                return None
        schema = {"type": "object", "properties": {
            "first": {"enum": ["z", "a", "z"]},
            "second": {"type": "string", "const": "b"},
            "third": {"type": "string"}, "fourth": {"enum": ["a", "c"]}},
            "required": ["first", "second"], "additionalProperties": False}
        original, candidate = OriginalCalls(), Catalog()
        original.add(schema)
        root = candidate.add(schema)
        self.assertEqual(candidate.symbols, original.symbols)
        self.assertEqual(candidate.keys, original.keys)
        self.assertEqual(candidate.symbols, {"z": 1, "a": 2, "b": 3, "c": 4})
        self.assertLess(len(candidate.rules), len(original.rules))
        self.assertIn(root, [name for name, _ in candidate.rules.values()])
        leaf = candidate.add({"type": "string"})
        self.assertIn(leaf, [name for name, _ in candidate.rules.values()])
        boundary = Catalog()
        for index in range(1, 63):
            boundary.symbol(boundary.symbols, "prior_" + str(index))
        expression = boundary._inline_leaf({"enum": ["last"]}, "node")
        self.assertIn("== 63", expression)
        with self.assertRaisesRegex(ValueError, "catalog enum exceeds uniqueness bitmap"):
            boundary._inline_leaf({"enum": ["beyond"]}, "node")
        self.assertEqual(boundary.symbols["beyond"], 64)
        for invalid in ({"const": ""}, {"const": "\u00e9"},
                        {"required": [""]}, {"required": ["\u00e9"]}):
            with self.subTest(invalid_literal=invalid):
                with self.assertRaises(ValueError) as expected:
                    Catalog().add(invalid)
                with self.assertRaises(ValueError) as actual:
                    Catalog()._inline_leaf(invalid, "node")
                self.assertEqual(actual.exception.args, expected.exception.args)

    def test_constrained_mixed_numeric_and_unknown_rules_use_original_path(self):
        from tools.generate_hia_agent_schema import Catalog
        class OriginalCalls(Catalog):
            def _inline_leaf(self, schema, node):
                return None
        schemas = (
            {"type": "string", "minLength": 2},
            {"type": "integer", "minimum": 0, "maximum": 9}, {"type": "integer"},
            {"type": "number", "minimum": 0, "maximum": 1},
            {"type": "integer", "const": 7}, {"type": "boolean", "const": False},
            {"type": "null", "const": None}, {"const": -1},
            {"required": ["a", "b", "c", "d", "e"]}, {"required": [False]},
            {"required": ["a"], "type": "object"},
            {"type": "object", "const": "text"}, {"const": "first", "enum": ["first"]},
            {"enum": ["first", 7]}, {"type": "mystery"},
            {"type": "string", "unexpected": True})
        for schema in schemas:
            with self.subTest(schema=schema):
                original, candidate = OriginalCalls(), Catalog()
                self.assertIsNone(candidate._inline_leaf(schema, "node"))
                parent = {"allOf": [schema]}
                try:
                    expected = original.add(parent)
                except (ValueError, KeyError, TypeError) as refusal:
                    with self.assertRaises(type(refusal)) as actual:
                        candidate.add(parent)
                    self.assertEqual(actual.exception.args, refusal.args)
                else:
                    self.assertEqual(candidate.add(parent), expected)
                    self.assertEqual(candidate.rules, original.rules)
                    self.assertEqual(candidate.symbols, original.symbols)
                    self.assertEqual(candidate.keys, original.keys)

    def test_constant_return_tail_sharing_preserves_resources_arguments_and_input(self):
        from copy import deepcopy
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        original = self.branch_document(resources=True, argument=True)
        for block in original["functions"][0]["blocks"][1:]:
            operations, value = self.literal_ops(block["id"], value=7, typ="u32", cast="u64")
            block["ops"], block["term"]["values"] = operations, [value]
        frozen = deepcopy(original)
        shared = _share_constant_return_tails(original)
        self.assertEqual(original, frozen)
        self.assertIsNot(shared, original)
        before, after = frozen["functions"][0], shared["functions"][0]
        self.assertEqual({key: value for key, value in before.items() if key != "blocks"},
                         {key: value for key, value in after.items() if key != "blocks"})
        self.assertEqual([block["id"] for block in after["blocks"]], ["entry", "left"])
        self.assertEqual(after["blocks"][1], before["blocks"][1])
        self.assertEqual(after["blocks"][0]["params"], before["blocks"][0]["params"])
        self.assertEqual(after["blocks"][0]["ops"], before["blocks"][0]["ops"])
        for arm in ("then", "else"):
            self.assertEqual(after["blocks"][0]["term"][arm]["target"], "left")
            self.assertEqual(after["blocks"][0]["term"][arm]["args"],
                             before["blocks"][0]["term"][arm]["args"])
        self.assertEqual([p["type"] for p in after["blocks"][1]["params"]],
                         ["readbuf", "mutbuf", "u64"])

    def test_literal_wrap_return_tails_preserve_core_execution(self):
        from hepta.hia_program import execute_program
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        original = self.branch_document(returns="u32")
        for block in original["functions"][0]["blocks"][1:]:
            operations, value = self.literal_ops(block["id"], value=(1 << 32) + 9,
                                                 typ="u64", cast="u32")
            block["ops"], block["term"]["values"] = operations, [value]
        shared = _share_constant_return_tails(original)
        self.assertEqual(len(original["functions"][0]["blocks"]), 3)
        self.assertEqual(len(shared["functions"][0]["blocks"]), 2)
        for flag in (False, True):
            for document in (original, shared):
                self.assertEqual(execute_program(document, "schema_tail", [flag])["values"], [9])

    def test_checked_memory_and_parameter_derived_tails_are_not_shared(self):
        from copy import deepcopy
        from hepta.hia_program import execute_program
        from hepta.hia_program_runtime import HIAProgramTrap
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        checked = self.branch_document()
        for block in checked["functions"][0]["blocks"][1:]:
            prefix = block["id"]
            a, first = self.literal_ops(prefix + "_a", value=(1 << 64) - 1)
            b, second = self.literal_ops(prefix + "_b", value=1)
            value = prefix + "_sum"
            block["ops"] = a + b + [{"op": "int.add.checked", "args": [first, second],
                "out": [{"name": value, "type": "u64"}], "attrs": {}}]
            block["term"]["values"] = [value]
        memory = self.branch_document(resources=True, returns="u8")
        for block in memory["functions"][0]["blocks"][1:]:
            prefix = block["id"]
            operations, offset = self.literal_ops(prefix + "_offset", value=0, typ="usize")
            value = prefix + "_loaded"
            block["ops"] = operations + [{"op": "buffer.load",
                "args": [prefix + "_source", offset],
                "out": [{"name": value, "type": "u8"}], "attrs": {}}]
            block["term"]["values"] = [value]
        parameter = self.branch_document(argument=True)
        for block in parameter["functions"][0]["blocks"][1:]:
            block["term"]["values"] = [block["id"] + "_argument"]
        cast_parameter = self.branch_document(argument=True, returns="u32")
        for block in cast_parameter["functions"][0]["blocks"][1:]:
            value = block["id"] + "_converted"
            block["ops"].append({"op": "int.cast", "args": [block["id"] + "_argument"],
                "out": [{"name": value, "type": "u32"}], "attrs": {"mode": "wrap"}})
            block["term"]["values"] = [value]
        for label, document in (("checked", checked), ("memory", memory),
                                ("parameter", parameter), ("cast_parameter", cast_parameter)):
            with self.subTest(label=label):
                frozen = deepcopy(document)
                self.assertEqual(_share_constant_return_tails(document), frozen)
                self.assertEqual(document, frozen)
        shared = _share_constant_return_tails(checked)
        for flag in (False, True):
            failures = []
            for document in (checked, shared):
                with self.assertRaises(HIAProgramTrap) as failure:
                    execute_program(document, "schema_tail", [flag])
                failures.append(failure.exception.code)
            self.assertEqual(failures[0], failures[1])

    def test_literal_values_types_and_return_positions_remain_distinct(self):
        from copy import deepcopy
        from hepta.hia_program import execute_program
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        cases = []
        for label, left_type, left_value, right_type, right_value in (
                ("different_value", "u64", 7, "u64", 8),
                ("different_width", "u32", 7, "u64", 7),
                ("different_signedness", "i8", -1, "u8", 255)):
            document = self.branch_document()
            for block, typ, value in zip(document["functions"][0]["blocks"][1:],
                                         (left_type, right_type), (left_value, right_value)):
                operations, result = self.literal_ops(block["id"], value=value, typ=typ, cast="u64")
                block["ops"], block["term"]["values"] = operations, [result]
            cases.append((label, document))
        bool_int = self.branch_document()
        for block, typ, value in zip(bool_int["functions"][0]["blocks"][1:],
                                     ("bool", "u8"), (True, 1)):
            first, _ = self.literal_ops(block["id"] + "_unused", value=value, typ=typ)
            second, result = self.literal_ops(block["id"], value=7)
            block["ops"], block["term"]["values"] = first + second, [result]
        cases.append(("bool_and_integer_are_not_equal_literals", bool_int))
        return_index = self.branch_document()
        for index, block in enumerate(return_index["functions"][0]["blocks"][1:]):
            first, a = self.literal_ops(block["id"] + "_a", value=7)
            second, b = self.literal_ops(block["id"] + "_b", value=8)
            block["ops"], block["term"]["values"] = first + second, [[a, b][index]]
        cases.append(("different_local_return", return_index))
        for label, document in cases:
            with self.subTest(label=label):
                frozen = deepcopy(document)
                shared = _share_constant_return_tails(document)
                self.assertEqual(shared, frozen)
                self.assertEqual(document, frozen)
                for flag in (False, True):
                    self.assertEqual(execute_program(document, "schema_tail", [flag])["values"],
                                     execute_program(shared, "schema_tail", [flag])["values"])

    def test_parameter_signatures_and_function_boundaries_are_not_coalesced(self):
        from copy import deepcopy
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        ordered = self.branch_document(resources=True, argument=True)
        function = ordered["functions"][0]
        right = function["blocks"][2]
        right["params"][0], right["params"][1] = right["params"][1], right["params"][0]
        arguments = function["blocks"][0]["term"]["else"]["args"]
        arguments[0], arguments[1] = arguments[1], arguments[0]
        arity = self.branch_document(resources=True, argument=True)
        arity["functions"][0]["blocks"][2]["params"].pop()
        arity["functions"][0]["blocks"][0]["term"]["else"]["args"].pop()
        for document in (ordered, arity):
            self.assertEqual(_share_constant_return_tails(document), document)
        independent = self.branch_document()
        second = deepcopy(independent["functions"][0])
        second["name"], second["entry"] = "other_tail", "other_entry"
        for block in second["blocks"]:
            block["id"] = "other_" + block["id"]
            if block["term"]["op"] == "branch":
                for arm in ("then", "else"):
                    block["term"][arm]["target"] = "other_" + block["term"][arm]["target"]
        independent["functions"].append(second)
        shared = _share_constant_return_tails(independent)
        self.assertEqual([f["name"] for f in shared["functions"]], ["schema_tail", "other_tail"])
        self.assertEqual([[b["id"] for b in f["blocks"]] for f in shared["functions"]],
                         [["entry", "left"], ["other_entry", "other_left"]])
        for original, result in zip(independent["functions"], shared["functions"]):
            self.assertEqual(original["entry"], result["entry"])
            self.assertEqual(original["params"], result["params"])
            self.assertEqual(original["effects"], result["effects"])
            self.assertEqual(original["returns"], result["returns"])

    def test_invalid_literals_and_foreign_values_refuse_before_transformation(self):
        from copy import deepcopy
        from hepta.hia_program import HIAProgramRejected
        from tools.generate_hia_agent_schema import _share_constant_return_tails
        invalid = self.branch_document(returns="u8")
        invalid["functions"][0]["blocks"][1]["ops"][0]["attrs"]["value"] = 256
        foreign = self.branch_document(argument=True)
        foreign["functions"][0]["blocks"][1]["term"]["values"] = ["argument"]
        for document in (invalid, foreign):
            frozen = deepcopy(document)
            with self.assertRaises(HIAProgramRejected):
                _share_constant_return_tails(document)
            self.assertEqual(document, frozen)

    def execute_lowered_schema_rule(self, schema, memory, expected, *, compact_properties=False):
        """Lower real resource signatures, then call them from a scalar owner."""
        import ast
        from hepta.hia_opcodes import EFFECTS
        from hepta.hia_program import execute_program, verify_program
        from tools import generate_hia_agent_schema as author
        catalog = author.Catalog(compact_properties=compact_properties)
        selected = catalog.add(schema)
        helpers = ("def get(w:mutbuf, offset:u64) -> u64:\n"
                   "    value = 0\n"
                   "    index = 0\n"
                   "    while index < 8:\n"
                   "        value = value | (byte(w, offset + index) << (index * 8))\n"
                   "        index = index + 1\n"
                   "    return value\n"
                   "def value_symbol(w:mutbuf, start:u64, size:u64) -> u64:\n"
                   "    return get(w, start)\n")
        helpers += ("def property_key(w:mutbuf, start:u64, size:u64) -> u64:\n"
                    "    return get(w, start)\n")
        source = (helpers + author.SCHEMA_LEAF_PREDICATES
                  + catalog.property_dispatch() + "\n".join(
            body for _, body in catalog.rules.values()))
        nodes = ast.parse(source).body
        names = {node.name: f"f{index}" for index, node in enumerate(nodes)}
        signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                                  node.returns.id) for node in nodes}
        total = author.total_scalar_functions(nodes)
        functions = []
        for node in nodes:
            builder = author.LinkerBuilder(node, names, signatures, total)
            builder.statements(node.body)
            functions.append({"name": names[node.name],
                "params": [builder.param(value) for value in builder.params],
                "returns": [builder.returns], "effects": ["read", "write", "trap"],
                "entry": "b0", "blocks": builder.blocks})
        operations = []
        serial = 0
        def emit(op, arguments=(), typ=None, **attributes):
            nonlocal serial
            outputs = []
            name = None
            if typ is not None:
                name = "value_" + str(serial)
                serial += 1
                outputs = [{"name": name, "type": typ}]
            operations.append({"op": op, "args": list(arguments),
                               "out": outputs, "attrs": attributes})
            return name
        def constant(value, typ="u64"):
            return emit("const", typ=typ, value=value)
        source_owner = emit("buffer.new", [constant(1, "usize")], "buffer")
        workspace_owner = emit("buffer.new", [constant(4096, "usize")], "buffer")
        source_view = emit("borrow.read", [source_owner], "readbuf")
        workspace_view = emit("borrow.mut", [workspace_owner], "mutbuf")
        for offset, value in sorted(memory.items()):
            for index in range(8):
                emit("buffer.store", [workspace_view, constant(offset + index, "usize"),
                                      constant((value >> (index * 8)) & 255, "u8")])
        value = emit("call", [source_view, workspace_view, constant(64)], "u64",
                     function=names[selected])
        emit("loan.end", [workspace_view])
        emit("loan.end", [source_view])
        emit("owner.drop", [workspace_owner])
        emit("owner.drop", [source_owner])
        functions.append({"name": "scalar_fixture", "params": [], "returns": ["u64"],
                          "effects": sorted(EFFECTS), "entry": "entry",
                          "blocks": [{"id": "entry", "params": [], "ops": operations,
                                      "term": {"op": "ret", "values": [value]}}]})
        document = {"schema": "hepta.hia.program.v8", "module": "schema_inline_ssa",
                    "functions": functions}
        # In particular, verification must reject a stale pre-short-circuit
        # SSA name. The scalar entry owns and closes every real resource.
        verify_program(document)
        result = execute_program(document, "scalar_fixture", [])
        self.assertEqual(result["status"], "returned")
        self.assertEqual(result["values"], [expected])

    def test_inline_choice_accumulation_keeps_values_local_after_each_short_circuit(self):
        leaves = [{"type": "string"}, {"enum": ["first", "second"]},
                  {"type": "boolean"}, {"const": None}]
        for keyword in ("oneOf", "anyOf"):
            for kind in range(7):
                for symbol in (0, 1, 2):
                    with self.subTest(keyword=keyword, kind=kind, symbol=symbol):
                        matches = (int(kind == 4) +
                                   int(kind == 4 and symbol in (1, 2)) +
                                   int(kind in (1, 2)) + int(kind == 0))
                        expected = int(matches == 1 if keyword == "oneOf" else matches != 0)
                        # A non-string payload address is deliberately out of
                        # range: preserved short circuit must prevent its read.
                        memory = {64: kind, 88: 1024 if kind == 4 else 65536,
                                  96: 1, 1024: symbol}
                        self.execute_lowered_schema_rule({keyword: leaves}, memory, expected)

    def test_inline_contains_accumulation_keeps_the_previous_value_and_closed_resources(self):
        from tools.generate_hia_agent_schema import END
        members = ((), ((4, 1),), ((4, 0),), ((1, 0), (4, 1)),
                   ((4, 1), (4, 0)), ((4, 0), (2, 0)),
                   ((4, 2), (3, 0), (4, 0)), ((3, 0), (3, 1)))
        for predicate in ({"enum": ["first", "second"]}, {"type": "boolean"}):
            for records in members:
                with self.subTest(predicate=predicate, records=records):
                    memory = {64: 5, 88: 1 if records else END}
                    for index, (kind, symbol) in enumerate(records, 1):
                        record = 64 + index * 56
                        payload = 1024 + index * 8
                        memory.update({record: kind,
                            record + 16: index + 1 if index < len(records) else END,
                            record + 24: payload if kind == 4 else 65536,
                            record + 32: 1, payload: symbol})
                    expected = int(any(kind in (1, 2) if predicate.get("type") == "boolean"
                                       else kind == 4 and symbol in (1, 2)
                                       for kind, symbol in records))
                    self.execute_lowered_schema_rule({"contains": predicate}, memory, expected)
            for kind in (0, 4, 6):
                with self.subTest(predicate=predicate, nonarray_kind=kind):
                    self.execute_lowered_schema_rule({"contains": predicate},
                                                     {64: kind, 88: 65536}, 1)


    def test_shared_leaf_lowering_retains_finite_masks_and_guarded_payload_access(self):
        from tools import generate_hia_agent_schema as author
        leaves = ({"type": "boolean"}, {"const": "first"},
                  {"enum": ["first", "second", "first"]})
        for schema in leaves:
            catalog = author.Catalog()
            expression = catalog._inline_leaf(schema, "node")
            shared = author._share_schema_leaf_expression(expression, "node")
            self.assertNotEqual(shared, expression)
            self.assertIn("_schema_boolean(" if schema.get("type") == "boolean"
                          else "_schema_string_symbols(", shared)
            for kind in range(8):
                for symbol in (0, 1, 2, 63):
                    with self.subTest(schema=schema, kind=kind, symbol=symbol):
                        reads, symbols = [], []
                        def get(workspace, offset):
                            reads.append(offset)
                            if offset == 64:
                                return kind
                            self.assertEqual(kind, 4, "shared helper read a nonstring payload")
                            self.assertIn(offset, (88, 96))
                            return 1024 if offset == 88 else 5
                        def value_symbol(workspace, start, size):
                            self.assertEqual((kind, start, size), (4, 1024, 5))
                            symbols.append(symbol)
                            return symbol
                        namespace = {"mutbuf": dict, "u64": int, "get": get,
                                     "value_symbol": value_symbol,
                                     "choose": lambda condition, yes, no: yes if condition else no}
                        exec(compile(author.SCHEMA_LEAF_PREDICATES,
                                     "<shared-finite-leaves>", "exec"), namespace)
                        expected = eval(expression, namespace, {"w": {}, "node": 64})
                        reads.clear()
                        symbols.clear()
                        actual = eval(shared, namespace, {"w": {}, "node": 64})
                        self.assertEqual(actual, expected)
                        self.assertIn(actual, (0, 1))
                        self.assertEqual(reads.count(64), 1)
                        if kind != 4 or schema.get("type") == "boolean":
                            self.assertEqual(reads, [64])
                            self.assertEqual(symbols, [])
                        else:
                            self.assertEqual(reads, [64, 88, 96])
                            self.assertEqual(symbols, [symbol])
        value = "value_symbol(w, get(w, node + 24), get(w, node + 32))"
        refused = (
            "foreign_value(w, node)",
            f"choose(get(w, node) == 4 and ({value} == 64), 1, 0)",
            f"choose(get(w, node) == 4 and (((1 >> {value}) & 1) != 0), 1, 0)",
            f"choose(get(w, node) == 4 and (((18446744073709551616 >> {value}) & 1) != 0), 1, 0)",
            f"choose(get(w, record) == 4 and ({value} == 1), 1, 0)",
        )
        for expression in refused:
            with self.subTest(unchanged_expression=expression):
                self.assertEqual(author._share_schema_leaf_expression(expression, "node"),
                                 expression)

    def test_schema_value_renaming_is_local_bijective_and_preserves_resource_arguments(self):
        from copy import deepcopy
        from hepta.hia_program import execute_program, verify_program
        from tools import generate_hia_agent_schema as author
        original = self.branch_document(resources=True, argument=True)
        second = deepcopy(original["functions"][0])
        second["name"] = "v9000"
        original["functions"].append(second)
        frozen = deepcopy(original)
        dense = author._renumber_schema_values(original)
        self.assertEqual(original, frozen)
        self.assertIsNot(dense, original)
        verify_program(dense)
        for before, after in zip(original["functions"], dense["functions"]):
            self.assertEqual(before["name"], after["name"])
            self.assertEqual(before["returns"], after["returns"])
            self.assertEqual(before["effects"], after["effects"])
            self.assertEqual(before["entry"], after["entry"])
            self.assertEqual([block["id"] for block in before["blocks"]],
                             [block["id"] for block in after["blocks"]])
            self.assertEqual([value["type"] for value in before["params"]],
                             [value["type"] for value in after["params"]])
            definitions = list(after["params"])
            for block in after["blocks"]:
                definitions.extend(block["params"])
                definitions.extend(value for op in block["ops"] for value in op["out"])
            names = set(value["name"] for value in definitions)
            self.assertEqual(names, {"v" + str(index) for index in range(len(names))})
            self.assertEqual(after["params"], after["blocks"][0]["params"])
            for old_block, new_block in zip(before["blocks"], after["blocks"]):
                self.assertEqual([value["type"] for value in old_block["params"]],
                                 [value["type"] for value in new_block["params"]])
                self.assertEqual([op["op"] for op in old_block["ops"]],
                                 [op["op"] for op in new_block["ops"]])
                self.assertEqual([op["attrs"] for op in old_block["ops"]],
                                 [op["attrs"] for op in new_block["ops"]])
            for arm in ("then", "else"):
                edge = after["blocks"][0]["term"][arm]
                self.assertEqual(edge["args"], [value["name"] for value in after["params"][1:]])
                self.assertEqual(edge["target"], before["blocks"][0]["term"][arm]["target"])
        self.assertEqual({key: value for key, value in dense["functions"][0].items() if key != "name"},
                         {key: value for key, value in dense["functions"][1].items() if key != "name"})
        scalar = self.branch_document()
        compact = author._renumber_schema_values(scalar)
        for flag in (False, True):
            self.assertEqual(execute_program(scalar, "schema_tail", [flag])["values"],
                             execute_program(compact, "schema_tail", [flag])["values"])


    def test_property_dispatch_keeps_encounter_order_first_refusal_and_all_reads(self):
        from copy import deepcopy
        from tools import generate_hia_agent_schema as author
        schemas = (
            {"type": "object", "properties": {"a": {"type": "boolean"},
              "b": {"enum": ["yes", "no"]}}, "required": ["a"],
             "additionalProperties": False},
            {"properties": {"a": {"type": "boolean"}, "b": {"const": "yes"}},
             "required": ["a"], "additionalProperties": True},
            {"type": "object", "properties": {"a": {"type": "boolean"}},
             "required": ["missing"], "additionalProperties": False},
            {"properties": {"a": {"type": "boolean"}},
             "additionalProperties": {"enum": ["yes", "no"]}},
        )
        records_cases = ((), (("a", 1, 0),), (("a", 2, 0), ("b", 4, 1)),
                         (("a", 4, 1), ("b", 4, 2)),
                         (("a", 1, 0), ("b", 4, 0)),
                         (("unknown", 1, 0),), (("unknown", 4, 2),),
                         (("a", 1, 0), ("a", 2, 0)), (("missing", 1, 0),))
        for schema in schemas:
            original = deepcopy(schema)
            reference = author.Catalog()
            compact = author.Catalog(compact_properties=True)
            names = (reference.add(schema), compact.add(schema))
            self.assertEqual(schema, original)
            self.assertEqual(reference.keys, compact.keys)
            self.assertEqual(reference.symbols, compact.symbols)
            self.assertEqual([row[0] for row in reference.rules.values()],
                             [row[0] for row in compact.rules.values()])
            for root_kind in (0, 4, 6):
                for records in records_cases:
                    with self.subTest(schema=schema, root_kind=root_kind, records=records):
                        memory = {64: root_kind, 88: 1 if records else author.END}
                        for index, (key, kind, symbol) in enumerate(records, 1):
                            record = 64 + index * 56
                            key_pointer, value_pointer = 1024 + index * 16, 2048 + index * 16
                            memory.update({record: kind,
                                record + 16: index + 1 if index < len(records) else author.END,
                                record + 24: value_pointer if kind == 4 else 65536,
                                record + 32: 1, record + 40: key_pointer, record + 48: 1,
                                key_pointer: reference.keys.get(key, 0), value_pointer: symbol})
                        observations = []
                        for catalog, name in zip((reference, compact), names):
                            reads = []
                            def get(workspace, offset):
                                reads.append(offset)
                                self.assertIn(offset, workspace, "unexpected resource read")
                                return workspace[offset]
                            namespace = {"readbuf": dict, "mutbuf": dict, "u64": int,
                                "get": get, "choose": lambda c, yes, no: yes if c else no,
                                "property_key": lambda w, start, size: get(w, start),
                                "value_symbol": lambda w, start, size: get(w, start)}
                            source = (author.REQUIRED_PROPERTIES + author.SCHEMA_LEAF_PREDICATES
                                      + catalog.property_dispatch() + "\n".join(
                                          text for _, text in catalog.rules.values()))
                            exec(compile(source, "<property-dispatch-read-equivalence>", "exec"),
                                 namespace)
                            actual = namespace[name]({}, memory, 64)
                            self.assertIn(actual, (0, 1))
                            observations.append((actual, tuple(reads)))
                            if catalog is compact:
                                reads.clear()
                                self.assertEqual(namespace["_schema_property_dispatch"](
                                    {}, memory, 64, len(catalog.property_predicates) + 1), 0)
                                self.assertEqual(reads, [])
                        self.assertEqual(observations[0], observations[1])
        for invalid in (None, 0, 1, "true"):
            with self.subTest(invalid_compaction_flag=invalid):
                with self.assertRaises(ValueError):
                    author.Catalog(compact_properties=invalid)

    def test_property_dispatch_retains_owned_buffer_validation_and_cleanup(self):
        from tools.generate_hia_agent_schema import END
        schema = {"type": "object", "properties": {"a": {"type": "boolean"},
                   "b": {"enum": ["yes"]}}, "required": ["a"], "additionalProperties": False}
        cases = (((), 0), ((("a", 1, 0),), 1),
                 ((("a", 2, 0), ("b", 4, 1)), 1),
                 ((("a", 4, 1), ("b", 6, 0)), 0),
                 ((("a", 1, 0), ("b", 4, 0)), 0),
                 ((("unknown", 1, 0),), 0),
                 ((("a", 1, 0), ("a", 2, 0)), 1))
        for records, expected in cases:
            for compact in (False, True):
                with self.subTest(records=records, compact_properties=compact):
                    memory = {64: 6, 88: 1 if records else END}
                    for index, (key, kind, symbol) in enumerate(records, 1):
                        record = 64 + index * 56
                        key_pointer, value_pointer = 1024 + index * 16, 2048 + index * 16
                        memory.update({record: kind,
                            record + 16: index + 1 if index < len(records) else END,
                            record + 24: value_pointer if kind == 4 else 65536,
                            record + 32: 1, record + 40: key_pointer, record + 48: 1,
                            key_pointer: {"a": 1, "b": 2}.get(key, 0), value_pointer: symbol})
                    self.execute_lowered_schema_rule(schema, memory, expected,
                                                     compact_properties=compact)

    def test_all_five_profiles_fit_the_original_structural_limits(self):
        from tools import generate_hia_agent_schema as author
        from tools.hia_selfhost_contract import validate_contract
        from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
        from hepta.hia_program import verify_program
        from hepta.hia_agent_assembly import render_assembly, assemble_program
        raw = author.CATALOG.read_bytes()
        limits = validate_contract()["limits"]
        for profile in ("input", "response", "verify", "payload", "plan"):
            with self.subTest(profile=profile):
                document = author.document(raw=raw, profile=profile)
                checked = verify_program(document)
                functions = document["functions"]
                blocks = [block for function in functions for block in function["blocks"]]
                self.assertLessEqual(len(functions), MAX_FUNCTIONS)
                self.assertLessEqual(len(blocks), MAX_BLOCKS)
                self.assertLessEqual(sum(len(block["ops"]) for block in blocks), MAX_INSTRUCTIONS)
                for function in functions:
                    self.assertLessEqual(len(function["blocks"]), limits["blocks_per_function"])
                    definitions = list(function["params"])
                    for block in function["blocks"]:
                        definitions.extend(block["params"])
                        definitions.extend(value for operation in block["ops"]
                                           for value in operation["out"])
                    self.assertLessEqual(max(int(value["name"][1:]) for value in definitions),
                                         limits["ssa_index_max"])
                assembly = render_assembly(document).encode("utf-8")
                self.assertLessEqual(len(assembly), 1 << 20)
                self.assertEqual(assemble_program(assembly).canonical_bytes, checked.canonical_bytes)
        # These are structural source bounds. Native output size and the
        # original 20-second compiler deadline still require actual replay.


if __name__ == "__main__":
    unittest.main()
