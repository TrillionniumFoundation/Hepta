"""Source controls for the explicit current-native job-control author.

Synthetic fixtures exercise the closed contract and real file custody.
They do not admit a Core checkout or execute a native compiler or Worker.
"""
from __future__ import annotations
import ast
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_current_worker_job_control as m


def layout_fixture():
    service = SimpleNamespace(STATE_BYTES=384 << 20, C={
        "TABLE": 32768, "SCHEDULE_DESCRIPTOR": 35840, "TASK_TABLE": 36864,
        "TASK_BYTES": 128, "TASK_COUNT": 32, "ORIGINAL_ARGS": 278 << 20,
        "NORMAL_ARGS": 279 << 20, "BRIDGE_IMAGE": 288 << 20,
        "BRIDGE_CAP": 16 << 20, "AUDIT_IMAGE": 352 << 20,
    }, SLOT={"s" + str(i): 32768 + i * 16 for i in range(36)})
    bridge = SimpleNamespace(STATE_BYTES=256 << 20, C={
        "TABLE": 32768, "SCAN": 28311552, "SCAN_HASHES": 29360128,
        "CHILD_IN": 33554432, "CHILD_OUT": 50331648,
        "HOST_ISOLATED": 816, "NATIVE_JOBS_CONFIGURED": 824, "SYSTEM_JOBCTL": 832,
    }, SLOT={"s" + str(i): 32768 + i * 16 for i in range(61)})
    return service, bridge


def selected_policy_function(source, name, **bindings):
    functions = [node for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(functions) != 1:
        raise AssertionError("unique explicit HIA policy function required")
    namespace = {"mutbuf": dict, "readbuf": bytes, "u64": int, "u32": int,
                 "ARENA": 4096, "NONE": (1 << 64) - 1,
                 "choose": lambda condition, yes, no: yes if condition else no}
    namespace.update(bindings)
    tree = ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[]))
    exec(compile(tree, "<synthetic-policy-unit-reference>", "exec"), namespace)
    return namespace[name]


def fields_fixture(keys, *, kind=6):
    none, arena, parent = (1 << 64) - 1, 4096, 128
    words = {parent: kind, parent + 24: 1 if keys else none}
    key_text = {}
    for index, key in enumerate(keys, 1):
        row, text = arena + 64 + index * 72, 8192 + index * 128
        words[row + 16] = index + 1 if index < len(keys) else none
        words[row + 40], words[row + 48] = text - arena, len(key)
        key_text[text] = key
    expected = ("tool", "arguments", "operation", "host", "job_id", "request_sha256", "report_artifact")
    def text_is(state, at, size, key):
        return key < len(expected) and key_text.get(at) == expected[key] and size == len(expected[key])
    exact = selected_policy_function(m.SERVICE_REQUEST, "exact_fields",
                                    get=lambda state, key: state.get(key, 0), text_is=text_is)
    return exact, words, parent


def original_tool_reference(name):
    row, at = 128, 8192
    raw = name.encode()
    words = {row + 24: at - 4096, row + 32: len(raw)}
    def text_is(state, position, size, key):
        return (position == at and size == len(raw) and 7 <= key < 19
                and raw == m.PUBLIC_TOOLS[key - 7].encode())
    resolve = selected_policy_function(m.SERVICE_REQUEST, "original_tool",
                                      get=lambda state, key: state.get(key, 0), text_is=text_is)
    return resolve(words, row)


def sdk_fixture():
    sdk_tools = m.PUBLIC_TOOLS[:-1] + m.PRIVATE_TOOLS + m.PUBLIC_TOOLS[-1:]
    sdk = SimpleNamespace(KEYS=("name", "arguments"), METHODS=("tools/call",),
                          STANDARD=("jsonrpc",), VERSIONS=("version",))
    tokens = tuple(dict.fromkeys((*sdk.KEYS, *sdk.METHODS, *sdk.STANDARD, *sdk_tools,
                                 *sdk.VERSIONS, "2.0", "light", "dark", "ref/resource", "ref/prompt")))
    lines = ["def sdk_tool(value:u64) -> u64:"]
    for ordinal, name in enumerate(sdk_tools, 1):
        lines.extend(("    if value == %d:" % (tokens.index(name) + 1), "        return %d" % ordinal))
    lines.extend(("    return 0", "", "def sdk_tokens(w:mutbuf, size:u64) -> u64:", "    return 0", ""))
    original = "\n".join(lines)
    sdk.standalone_program = lambda: original
    current = SimpleNamespace(sdk=sdk, sdk_tools=sdk_tools,
                              checked_source=lambda role, source: source)
    return current, tokens


def author_fixture(directory):
    generated = {m.BOOT + "mcp_jobs_v1_" + name + ".hepta": ("synthetic policy " + name).encode()
                 for name in m.ROLE_NAMES}
    generated["docs/HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"] = b'{"synthetic":true}\n'
    current = SimpleNamespace(
        root=Path(directory), rows={}, head="1" * 40, tree="2" * 40, pins={},
        checked_roles={name: {"synthetic": True} for name in m.ROLE_NAMES},
        close_loaded_sources=lambda: None,
        route_map=lambda: {name: {"sdk": i + 1 if i < 11 else 15,
                                 "service": i + 1 if i < 11 else 16}
                           for i, name in enumerate(m.PUBLIC_TOOLS)})
    return current, generated


class CurrentJobControlTests(unittest.TestCase):
    def test_01_public_catalog_is_exact_current_twelve(self):
        self.assertEqual(m.validate_public_tools(list(m.PUBLIC_TOOLS)), m.PUBLIC_TOOLS)

    def test_02_legacy_eleven_tool_catalog_is_rejected(self):
        with self.assertRaises(ValueError):
            m.validate_public_tools(m.PUBLIC_TOOLS[:-1])

    def test_03_missing_current_public_tool_is_rejected(self):
        with self.assertRaises(ValueError):
            m.validate_public_tools(m.PUBLIC_TOOLS[1:])

    def test_04_public_order_is_not_set_equivalence(self):
        with self.assertRaises(ValueError):
            m.validate_public_tools(tuple(reversed(m.PUBLIC_TOOLS)))

    def test_05_duplicate_public_name_is_rejected(self):
        with self.assertRaises(ValueError):
            m.validate_public_tools(m.PUBLIC_TOOLS[:-1] + (m.PUBLIC_TOOLS[0],))

    def test_06_unknown_extra_public_name_is_rejected(self):
        with self.assertRaises(ValueError):
            m.validate_public_tools(m.PUBLIC_TOOLS + ("unknown",))

    def test_07_additional_envelopes_have_closed_original_operation_fields(self):
        catalog = m.catalog(SimpleNamespace(public_tools=m.PUBLIC_TOOLS))
        self.assertEqual([row["name"] for row in catalog], list(m.NAMES))
        for row in catalog:
            schema = row["inputSchema"]
            self.assertFalse(schema["additionalProperties"])
            self.assertEqual(schema["required"], ["tool", "arguments", "operation"])
            self.assertEqual(schema["properties"]["tool"]["enum"], list(m.PUBLIC_TOOLS))
            operation = schema["properties"]["operation"]
            self.assertFalse(operation["additionalProperties"])
            self.assertEqual(operation["required"], ["host", "job_id", "request_sha256", "report_artifact"])
            self.assertEqual(operation["properties"]["report_artifact"], {"type": "null"})

    def test_08_status_and_cancel_have_distinct_effect_declarations(self):
        status, cancel = m.catalog(SimpleNamespace(public_tools=m.PUBLIC_TOOLS))
        self.assertTrue(status["annotations"]["readOnlyHint"])
        self.assertFalse(status["annotations"]["destructiveHint"])
        self.assertFalse(cancel["annotations"]["readOnlyHint"])
        self.assertTrue(cancel["annotations"]["destructiveHint"])
        self.assertFalse(cancel["annotations"]["idempotentHint"])

    def test_09_literal_dispatch_preserves_current_values(self):
        source = "def route(value:u64)->u64:\n    if value == 30:\n        return 15\n    if value == 31:\n        return 16\n    return 0\n"
        self.assertEqual(m.literal_dispatch(source, "route"), {30: 15, 31: 16})

    def test_10_duplicate_literal_dispatch_key_is_rejected(self):
        source = "def route(value):\n    if value == 3:\n        return 1\n    if value == 3:\n        return 2\n    return 0\n"
        with self.assertRaises(ValueError):
            m.literal_dispatch(source, "route")

    def test_11_boolean_dispatch_key_or_result_is_rejected(self):
        for key, result in (("True", "1"), ("1", "True")):
            source = "def route(value):\n    if value == %s:\n        return %s\n    return 0\n" % (key, result)
            with self.subTest(key=key, result=result), self.assertRaises(ValueError):
                m.literal_dispatch(source, "route")

    def test_12_else_dispatch_branch_is_rejected(self):
        source = "def route(value):\n    if value == 1:\n        return 1\n    else:\n        return 2\n    return 0\n"
        with self.assertRaises(ValueError):
            m.literal_dispatch(source, "route")

    def test_13_nonzero_unknown_token_fallthrough_is_rejected(self):
        source = "def route(value):\n    if value == 1:\n        return 1\n    return 7\n"
        with self.assertRaises(ValueError):
            m.literal_dispatch(source, "route")

    def test_14_missing_duplicate_or_foreign_dispatch_signature_is_rejected(self):
        good = "def route(value):\n    if value == 1:\n        return 1\n    return 0\n"
        for source in ("", good + good, good.replace("value):", "other):")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                m.literal_dispatch(source, "route")

    def test_15_actual_named_state_regions_have_expected_bounds(self):
        m.validate_layout(*layout_fixture())

    def test_16_state_capacity_drift_is_rejected(self):
        for index in (0, 1):
            values = layout_fixture()
            values[index].STATE_BYTES += 1
            with self.subTest(index=index), self.assertRaises(ValueError):
                m.validate_layout(*values)

    def test_17_each_required_layout_offset_is_checked(self):
        original = layout_fixture()
        for index, common in enumerate(original):
            for name in common.C:
                values = copy.deepcopy(original)
                values[index].C[name] += 1
                with self.subTest(index=index, name=name), self.assertRaises(ValueError):
                    m.validate_layout(*values)

    def test_18_missing_or_extra_slot_is_rejected(self):
        for kind in ("missing", "extra"):
            values = layout_fixture()
            slots = values[0].SLOT
            slots.pop(next(iter(slots))) if kind == "missing" else slots.update(extra=34000)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                m.validate_layout(*values)

    def test_19_slot_order_is_bound(self):
        values = layout_fixture()
        values[1].SLOT = dict(reversed(tuple(values[1].SLOT.items())))
        with self.assertRaises(ValueError):
            m.validate_layout(*values)

    def test_20_slot_extent_cannot_enter_control_region(self):
        values = layout_fixture()
        values[0].SLOT["s35"] = m.S_MODE
        with self.assertRaises(ValueError):
            m.validate_layout(*values)

    def test_21_text_migration_requires_a_unique_reviewed_site(self):
        self.assertEqual(m.one("before", "before", "after"), "after")
        for text in ("", "before before"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                m.one(text, "before", "after")

    def test_22_function_migration_does_not_change_neighbor(self):
        source = "def selected():\n    return 1\n\ndef neighbor():\n    return 1\n"
        changed = m.function(source, "selected", lambda value: m.one(value, "return 1", "return 2"))
        self.assertIn("def selected():\n    return 2", changed)
        self.assertIn("def neighbor():\n    return 1", changed)

    def test_23_missing_or_duplicate_function_is_rejected(self):
        good = "def selected():\n    return 1\n"
        for source in ("", good + good):
            with self.subTest(source=source), self.assertRaises(ValueError):
                m.function(source, "selected", lambda value: value)

    def test_24_fragment_renames_internal_helpers_and_calls(self):
        source = "def inner(value:u64)->u64:\n    return value\n\ndef outer(value:u64)->u64:\n    return inner(value)\n"
        common = SimpleNamespace(authored=lambda raw, **kwargs: raw)
        result = m.fragment(source, common, "jobs_")
        tree = ast.parse(result)
        self.assertEqual([node.name for node in tree.body], ["jobs_inner", "jobs_outer"])
        self.assertEqual(tree.body[1].body[0].value.func.id, "jobs_inner")

    def test_25_literal_writer_uses_complete_utf8_bytes(self):
        text, start = "control λ", 7
        raw, memory = text.encode(), bytearray(64)
        def put(state, at, value):
            state[at:at + 8] = value.to_bytes(8, "little")
        def store(state, at, value):
            state[at] = value
        write = selected_policy_function(m.literal_function("literal", text), "literal", put=put, store=store)
        self.assertEqual(write(memory, start), start + len(raw))
        self.assertEqual(bytes(memory[start:start + len(raw)]), raw)
        self.assertEqual(bytes(memory[:start]), bytes(start))

    def test_26_original_control_tool_lookup_covers_all_twelve(self):
        expected = list(range(1, 12)) + [16]
        self.assertEqual([original_tool_reference(name) for name in m.PUBLIC_TOOLS], expected)

    def test_27_slot_status_does_not_collide_with_control_ordinals(self):
        self.assertEqual(original_tool_reference("hia_slot_status"), 16)
        self.assertEqual(original_tool_reference(m.NAMES[0]), 0)
        self.assertEqual(original_tool_reference(m.NAMES[1]), 0)

    def test_28_unknown_or_nested_control_original_tool_is_rejected(self):
        for name in ("", "unknown", "hia_describe_extra", *m.NAMES, *m.PRIVATE_TOOLS):
            with self.subTest(name=name):
                self.assertEqual(original_tool_reference(name), 0)

    def test_29_sdk_extension_preserves_existing_fifteen_ordinals(self):
        current, tokens = sdk_fixture()
        source = m.service_sdk(current)
        actual = m.literal_dispatch(source, "sdk_tool")
        for ordinal, name in enumerate(current.sdk_tools, 1):
            self.assertEqual(actual[tokens.index(name) + 1], ordinal)
        self.assertEqual(actual[len(tokens) + 1], 16)
        self.assertEqual(actual[len(tokens) + 2], 17)
        self.assertEqual(len(actual), 17)

    def test_30_sdk_matches_only_complete_additional_control_names(self):
        current, tokens = sdk_fixture()
        source = m.service_sdk(current)
        def word(raw, at, length):
            return int.from_bytes(raw[at - 22000:at - 22000 + length], "little")
        match = selected_policy_function(source, "jobs_sdk_tokens", sdk_word=word)
        for index, name in enumerate(m.NAMES, len(tokens) + 1):
            raw = name.encode()
            self.assertEqual(match(raw, len(raw)), index)
        for name in ("", "hia_job_status_v2", "hia_job_status_v1_extra", "hia_job_cancel_v", "hia_job_cancem_v1"):
            raw = name.encode()
            with self.subTest(name=name):
                self.assertEqual(match(raw, len(raw)), 0)

    def test_31_closed_operation_field_sets_are_accepted(self):
        exact, state, parent = fields_fixture(["tool", "arguments", "operation"])
        self.assertTrue(exact(state, parent, 0, 3))
        exact, state, parent = fields_fixture(["host", "job_id", "request_sha256", "report_artifact"])
        self.assertTrue(exact(state, parent, 3, 4))

    def test_32_duplicate_operation_field_is_rejected(self):
        exact, state, parent = fields_fixture(["tool", "arguments", "operation", "tool"])
        self.assertFalse(exact(state, parent, 0, 3))

    def test_33_missing_or_unknown_operation_field_is_rejected(self):
        for keys in (["tool", "arguments"], ["tool", "arguments", "operation", "unknown"]):
            exact, state, parent = fields_fixture(keys)
            self.assertFalse(exact(state, parent, 0, 3))

    def test_34_null_or_wrong_parent_kind_is_rejected(self):
        exact, state, parent = fields_fixture(["tool", "arguments", "operation"], kind=4)
        self.assertFalse(exact(state, parent, 0, 3))
        self.assertFalse(exact(state, (1 << 64) - 1, 0, 3))

    def test_35_job_name_has_original_ascii_and_length_bounds(self):
        check = selected_policy_function(m.SERVICE_REQUEST, "job_name",
                                         byte=lambda raw, at: raw[at])
        for name in (b"a", b"job-1_a", b"x" * 128):
            self.assertTrue(check(name, 0, len(name)))
        for name in (b"", b"x" * 129, b"../x", b"job.id", "λ".encode()):
            self.assertFalse(check(name, 0, len(name)))

    def test_36_authoring_closes_all_outputs_without_worker_qualification(self):
        with tempfile.TemporaryDirectory() as directory:
            current, generated = author_fixture(directory)
            with mock.patch.object(m, "CurrentAuthority", return_value=current), \
                    mock.patch.object(m, "outputs", return_value=generated):
                report, receipt = m.author(Path(directory) / "new", {})
            self.assertEqual(report["status"], "PASS_CURRENT_JOB_CONTROL_AUTHORING")
            self.assertTrue(report["outputs_closed"])
            self.assertEqual(report["outputs_before"], report["outputs_after"])
            self.assertEqual(set(report["outputs"]), set(generated))
            self.assertTrue(all(report[flag] is False for flag in m.QUALIFICATION_FLAGS))
            self.assertFalse(report["source_admission_scope"]["standalone_normal_source_qualified"])
            self.assertEqual(json.loads(Path(receipt["path"]).read_bytes()), report)

    def test_37_missing_or_extra_generated_role_is_rejected_before_publication(self):
        for kind in ("missing", "extra"):
            with tempfile.TemporaryDirectory() as directory:
                current, generated = author_fixture(directory)
                generated.pop(next(iter(generated))) if kind == "missing" else generated.update({"extra.hepta": b"extra"})
                target = Path(directory) / "new"
                with mock.patch.object(m, "CurrentAuthority", return_value=current), \
                        mock.patch.object(m, "outputs", return_value=generated), \
                        self.assertRaises(ValueError):
                    m.author(target, {})
                report = json.loads((target / "REPORT.json").read_bytes())
                self.assertEqual(report["status"], "FAIL")
                self.assertEqual(report["outputs"], {})

    def _tamper_first_output(self, kind):
        with tempfile.TemporaryDirectory() as directory:
            current, generated = author_fixture(directory)
            target, first, writes = Path(directory) / "new", [], []
            original = m.write_new
            def writing(path, raw, mode=0o400, *, outputs=None):
                result = original(path, raw, mode, outputs=outputs)
                writes.append(path)
                if not first:
                    first.append(path)
                elif len(writes) == 2:
                    path = first[0]
                    if kind == "replace":
                        replacement = path.with_name(path.name + ".replacement")
                        replacement.write_bytes(path.read_bytes())
                        replacement.chmod(0o400)
                        os.replace(replacement, path)
                    else:
                        raw = path.read_bytes()
                        path.chmod(0o600)
                        path.write_bytes(bytes((raw[0] ^ 1,)) + raw[1:])
                        path.chmod(0o400)
                return result
            with mock.patch.object(m, "CurrentAuthority", return_value=current), \
                    mock.patch.object(m, "outputs", return_value=generated), \
                    mock.patch.object(m, "write_new", side_effect=writing), \
                    self.assertRaises(ValueError):
                m.author(target, {})
            report = json.loads((target / "REPORT.json").read_bytes())
            self.assertEqual(len(writes), 11)
            self.assertEqual(report["status"], "FAIL")
            self.assertFalse(report["outputs_closed"])
            self.assertTrue(any(item["scope"] == "published-current-policies"
                                for item in report["closure_errors"]))

    def test_38_same_byte_output_replacement_during_later_writes_is_rejected(self):
        self._tamper_first_output("replace")

    def test_39_output_byte_change_during_later_writes_is_rejected(self):
        self._tamper_first_output("bytes")

    def test_40_cli_input_closure_failure_prints_no_success(self):
        from tools import generate_hia_current_worker_job_controls as cli
        raw, error = b"{}", RuntimeError("injected context closure failure")
        class ContextCapture:
            def read(self, path):
                return raw
            def close(self):
                raise error
        stream = io.StringIO()
        with mock.patch.object(cli, "Capture", return_value=ContextCapture()), \
                mock.patch.object(cli, "author", return_value=(
                    {"status": "PASS_CURRENT_JOB_CONTROL_AUTHORING", "profile": m.PROFILE},
                    {"path": "/explicit/receipt"})) as authored, \
                contextlib.redirect_stdout(stream):
            with self.assertRaises(RuntimeError) as observed:
                cli.main(["--context", "/explicit/context",
                          "--context-sha256", cli.hashlib.sha256(raw).hexdigest(),
                          "--output", "/explicit/new"])
        self.assertIs(observed.exception, error)
        self.assertEqual(stream.getvalue(), "")
        authored.assert_called_once()

    def test_41_control_decoder_failure_cannot_reuse_a_prior_object(self):
        exact = mock.Mock(return_value=False)
        rejected = object()
        advance = selected_policy_function(
            m.SERVICE_REQUEST, "advance", ARENA_BYTES=32 << 20,
            get=lambda state, offset: state.get(offset, 0),
            rpc_error=lambda state, code: rejected, exact_fields=exact)
        for result in (0, 1, 127, (32 << 20) + 1, (1 << 32) - 4):
            state = {0: 81, 8: result, 4096 + 64: 6}
            with self.subTest(result=result):
                self.assertIs(advance(b"", {}, state), rejected)
                exact.assert_not_called()
        state = {0: 81, 8: 128, 4096 + 64: 6}
        self.assertIs(advance(b"", {}, state), rejected)
        exact.assert_called_once()


if __name__ == "__main__":
    unittest.main()
