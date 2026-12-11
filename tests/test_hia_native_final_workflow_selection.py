"""Ordinary source/AST checks for complete final workflow entrypoint selection."""
import ast
from contextlib import ExitStack
import importlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import textwrap
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def python_blocks(raw):
    """Read the declared Python here-documents as text; never run a shell."""
    lines = raw.decode().splitlines()
    result = []
    index = 0
    while index < len(lines):
        line = lines[index]
        match = re.search(r"python\b.*\s-\s+<<'([A-Z_]+)'", line)
        if not match:
            index += 1
            continue
        marker = match.group(1)
        index += 1
        if line.endswith("\\"):
            if index < len(lines) and lines[index].strip().startswith("2>&1 | tee "):
                index += 1
        selected = []
        while index < len(lines) and lines[index].strip() != marker:
            selected.append(lines[index])
            index += 1
        if index == len(lines):
            raise AssertionError("complete declared Python here-document required")
        result.append(textwrap.dedent("\n".join(selected)) + "\n")
        index += 1
    return result


class NativeFinalWorkflowSelectionTests(unittest.TestCase):
    def setUp(self):
        guard = ExitStack()
        self.addCleanup(guard.close)
        blocked = AssertionError("source-only workflow checks must not launch processes or use networks")
        for owner, names in (
            (subprocess, ("Popen", "run", "call", "check_call", "check_output")),
            (os, ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system")),
            (socket, ("create_connection",)),
            (socket.socket, ("connect", "connect_ex")),
        ):
            for name in names:
                if hasattr(owner, name):
                    guard.enter_context(mock.patch.object(owner, name, side_effect=blocked))
        self.selected = importlib.import_module("tools.hia_native_final_workflow_selection")

    def test_both_complete_workflows_replay_all_public_and_service_endpoints(self):
        selected = self.selected
        originals = {name: (ROOT / name).read_bytes() for name in selected.CURRENT}
        for name, raw in originals.items():
            with self.subTest(workflow=name):
                before = selected.workflow_predecessor(name, raw)
                self.assertEqual(selected.pin(before), selected.previous.CURRENT[name])
                self.assertEqual(selected.choose_workflow(name, before), raw)
                versions = selected.previous.workflow_versions(name, before)
                self.assertEqual(len(versions), selected.previous.VERSION_COUNTS[name])
                self.assertEqual(selected.pin(selected.service_workflow(name, raw)),
                                 selected.previous.previous.IDENTITIES[name][1])
                self.assertEqual(selected.pin(selected.service_predecessor(name, raw)),
                                 selected.previous.previous.IDENTITIES[name][0])
        observed = selected.observation()
        self.assertEqual(sum(len(row["retained_public_versions"]) for row in observed["files"].values()), 9)
        self.assertTrue(all(observed[field] is False for field in selected.previous.FALSE_FIELDS))
        self.assertEqual({name: (ROOT / name).read_bytes() for name in originals}, originals)

    def test_all_original_budgets_owner_flags_and_historical_controls_remain(self):
        selected = self.selected
        for name in selected.CURRENT:
            raw = (ROOT / name).read_bytes()
            before = selected.workflow_predecessor(name, raw)
            def obligations(value):
                return [line for line in value.decode().splitlines() if any(token in line for token in (
                    "timeout", "phase_count", "qualification_nodes", "whole_cold_qualified",
                    "whole_native_delivery_qualified", "production_authority", "historical_qualification",
                    "cold_qualification_granted", "original_native_cold_budget_changed"))]
            self.assertEqual(obligations(raw), obligations(before))
            for watch in selected.WATCHES:
                self.assertIn(("      - '" + watch + "'\n").encode(), raw)
        native = (ROOT / selected.NATIVE).read_text()
        for command in (
            "tests.test_hia_current_native_source_profile",
            "tests.test_hia_background_bridge_generation_controls",
            "tools/qualify_hia_background_bridge_generation_controls.py",
            "tools/hia_generation_source_derivation.py retained-controls",
            "tools/qualify_hia_generation_source_derivation.py",
            "tools/hia_native_cold_construct.py",
            "tools/construct_hia_native_distribution_frontend.py",
        ):
            self.assertIn(command, native)
        self.assertIn("assert prep['phase_count'] == 60 and prep['qualification_nodes'] == 479890", native)

    def test_final_profile_declarations_match_preserved_cli_arguments(self):
        selected = self.selected
        prepare = importlib.import_module("tools.hia_native_final_native_prepare")
        prepare.checked_previous()
        # The whole preparation factory can invoke reviewed assembler authors.
        # Read only its retained argument-selection data; do not run that factory.
        program = ast.parse(Path(prepare.previous.__file__).read_bytes())
        function = next(node for node in program.body
                        if isinstance(node, ast.FunctionDef) and node.name == "select_main")
        edits = next(node.value for node in function.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "edits" for target in node.targets))
        declarations = {}
        for edit in edits.elts:
            after = edit.elts[1]
            if not any(isinstance(node, ast.Constant) and isinstance(node.value, str)
                       and 'parser.add_argument("--' in node.value for node in ast.walk(after)):
                continue
            self.assertTrue(all(isinstance(node, (ast.BinOp, ast.Add, ast.Constant, ast.Name,
                                                 ast.Attribute, ast.Load)) for node in ast.walk(after)))
            statement = eval(compile(ast.Expression(body=after), "<profile-declaration-data>", "eval"),
                             {"__builtins__": {}, "current": prepare.current, "PROFILE": prepare.PROFILE})
            call = ast.parse(statement).body[0].value
            choice = next(item.value for item in call.keywords if item.arg == "choices")
            self.assertIs(ast.literal_eval(next(item.value for item in call.keywords if item.arg == "required")), True)
            declarations[call.args[0].value] = ast.literal_eval(choice)
        expected = {
            "--native-source-profile": selected.PROFILE,
            "--common-operator-profile": selected.OPERATOR_PROFILE,
        }
        self.assertEqual(set(declarations), set(expected))
        native = (ROOT / selected.NATIVE).read_text()
        for flag, value in expected.items():
            self.assertEqual(declarations[flag], (value,))
            self.assertIn(flag + " " + value, native)
        before = selected.workflow_predecessor(selected.NATIVE).decode()
        for argument in (
            "--frontend-vm-profile inline-read-guarded-word-c2-service-borrowed-u64-v1",
            "--generation-composite-profile generation-borrowed-composites-v1",
            "--background-bridge-profile background-full-u64-error-length-v1",
        ):
            self.assertEqual(native.count(argument), before.count(argument))
        self.assertIn("tools/hia_native_final_native_prepare.py", native)

    def test_current_pipeline_and_retained_export_callbacks_are_selected_together(self):
        selected = self.selected
        native = (ROOT / selected.NATIVE).read_text()
        for command in (
            "tools/hia_native_final_source_derivation.py capture-inputs",
            "tools/hia_native_final_source_derivation.py capture-products",
            "tools/author_hia_native_final_distribution_frontend.py",
            "tools/export_hia_native_final_bootstrap.py",
        ):
            self.assertEqual(native.count("python -I -B " + command), 1)
        self.assertEqual(native.count("from tools.hia_native_final_source_derivation import validate_preparation_selection"), 2)
        self.assertEqual(native.count("--authority-profile " + selected.PROFILE), 2)
        export = importlib.import_module("tools.export_hia_native_final_bootstrap")
        function = export.export_function()
        for name, callback in (("_check_u64_export_sources", export.check_executed_sources),
                               ("_check_u64_preparation_selection", export.check_preparation_selection),
                               ("_reviewed_u64_metadata", export.reviewed_metadata)):
            self.assertIs(function.__globals__[name], callback)
        self.assertIn("--source-profile inline-read-guarded-word-c2-service-borrowed-u64-v1", native)
        frontend = importlib.import_module("tools.author_hia_native_final_distribution_frontend")
        compile(ast.fix_missing_locations(frontend.selected_program((ROOT / frontend.PARENT).read_bytes())),
                "<final-workflow-frontend-source-only>", "exec")

    def test_embedded_python_and_actual_current_custody_branch(self):
        selected = self.selected
        blocks = {}
        for name in selected.CURRENT:
            blocks[name] = python_blocks((ROOT / name).read_bytes())
            self.assertTrue(blocks[name])
            for index, program in enumerate(blocks[name]):
                compile(program, name + ":python:" + str(index), "exec")
        self.assertEqual(len(blocks[selected.CUSTODY]), 1)
        tree = ast.parse(blocks[selected.CUSTODY][0])
        branches = [node for node in tree.body if isinstance(node, ast.If)
                    and ast.dump(node.test, include_attributes=False) == ast.dump(
                        ast.parse("authority_profile == FINAL_AUTHORITY_PROFILE", mode="eval").body,
                        include_attributes=False)]
        self.assertEqual(len(branches), 1)
        capture = importlib.import_module("tools.hia_native_final_source_derivation")
        final = capture.current
        raw = (ROOT / final.AUTHORITY).read_bytes()
        namespace = {"authority_profile": final.PROFILE, "FINAL_AUTHORITY_PROFILE": final.PROFILE,
                     "selected_final_authority_paths": capture.selected_authority_paths,
                     "authority_raw": raw, "sources": dict.fromkeys(json.loads(raw)["paths"]),
                     "contract": {"source_domain": "native"},
                     "source_domain": lambda value: value["source_domain"]}
        exec(compile(ast.fix_missing_locations(ast.Module(body=branches, type_ignores=[])),
                     "<positive-current-source-selector>", "exec"), namespace)
        self.assertEqual(namespace["authority_paths"], json.loads(raw)["paths"])
        self.assertEqual(len(namespace["authority_paths"]), 1878)
        custody = (ROOT / selected.CUSTODY).read_text()
        self.assertIn("HIA_SOURCE_AUTHORITY_PROFILE: '" + final.PROFILE + "'", custody)
        self.assertIn("tests.test_hia_native_final_service_source_capture", custody)


if __name__ == "__main__":
    unittest.main()
