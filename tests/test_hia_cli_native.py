"""Exact ordinary CLI comparisons, native phase lifecycle and original callers."""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import ctypes
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import zipfile
from unittest.mock import patch

from hepta import cli
from hepta.hia_cli_native import (
    NativeCli, CliSession, SOURCES, SELECTOR, STEP_MAGIC, CONTROL_SCHEMA,
    installed_cli, _print_parser_message,
)

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_CLI_COLD_REPORT"
DEVELOPMENT = "HEPTA_HIA_CLI_DEVELOPMENT_MANIFEST"
FIXTURE_EVIDENCE = "HEPTA_HIA_CLI_FIXTURE_EVIDENCE"
ENVIRONMENT = {"COLUMNS": "80", "LINES": "24", "TERM": "dumb",
               "PYTHON_COLORS": "0", "NO_COLOR": "", "FORCE_COLOR": ""}
DIRECT_SELECTOR_DOMAIN = "EXPLICIT_NATIVE_BACKEND_FOR_RETAINED_DIRECT_OBJECT_CONTROLS"
_direct_selector_observation = None


def environment(values=None):
    result = {key: value for key, value in os.environ.items() if not key.startswith("HEPTA_HIA_")}
    result.update(ENVIRONMENT)
    result.update(values or {})
    return result


class Parsed(BaseException):
    def __init__(self, namespace):
        self.namespace = namespace


def parser_outcome(owner, argv, *, selected):
    output, errors = io.StringIO(), io.StringIO()
    real_parse = argparse.ArgumentParser.parse_args
    def stop(parser, *args, **kwargs):
        raise Parsed(real_parse(parser, *args, **kwargs))
    with redirect_stdout(output), redirect_stderr(errors):
        try:
            if selected:
                with patch.object(argparse, "ArgumentParser", side_effect=AssertionError("retained parser entered")):
                    session = owner.prepare(argv, cli)
                    if session.kind == 0:
                        answer = ("namespace", vars(session.namespace))
                    else:
                        first, second = owner.format_result(session)
                        if session.kind == 3:
                            _print_parser_message(first, sys.stderr)
                            _print_parser_message(second, sys.stderr)
                        else:
                            _print_parser_message(first + second, sys.stdout)
                        answer = ("exit", session.exit_code)
            else:
                with patch.object(argparse.ArgumentParser, "parse_args", stop):
                    cli._reference_hia_main(argv)
                raise AssertionError("reference parser did not produce a namespace")
        except Parsed as result:
            answer = ("namespace", vars(result.namespace))
        except SystemExit as error:
            answer = ("exit", error.code)
        except BaseException as error:
            answer = ("error", type(error).__name__, str(error))
    return answer, output.getvalue(), errors.getvalue()


def entry_outcome(argv, manifest=None, *, owner=None):
    if _direct_selector_observation is not None:
        original = list(argv)
        argv = list(original)
        if argv and argv[0] == "build" and not any(
                arg == "--backend" or arg.startswith("--backend=") for arg in argv):
            argv += ["--backend", "native"]
        _direct_selector_observation["invocations"].append({
            "original_argv": original, "selected_argv": list(argv),
            "native_cli_selected": manifest is not None or owner is not None})
    output, errors = io.StringIO(), io.StringIO()
    with ExitStack() as stack:
        stack.enter_context(redirect_stdout(output))
        stack.enter_context(redirect_stderr(errors))
        if manifest is not None:
            stack.enter_context(patch.dict(os.environ, {SELECTOR: str(manifest)}))
        if manifest is not None or owner is not None:
            stack.enter_context(patch.object(cli, "_reference_hia_main",
                                            side_effect=AssertionError("retained CLI entered")))
            stack.enter_context(patch.object(argparse, "ArgumentParser",
                                            side_effect=AssertionError("retained parser entered")))
        try:
            answer = ("return", owner.run(argv, cli) if owner is not None else cli.hia_main(argv))
        except SystemExit as error:
            answer = ("exit", error.code)
        except BaseException as error:
            answer = ("error", type(error).__name__, str(error))
    return answer, output.getvalue(), errors.getvalue()


class ExplicitNativeSelectorSuite(unittest.TestSuite):
    """Keep original methods/argv and name the changed direct-backend input."""
    def run(self, result, debug=False):
        global _direct_selector_observation
        if _direct_selector_observation is not None:
            raise AssertionError("direct-selector input domains must not nest")
        tests = tuple(self)
        if len(tests) != 1:
            raise AssertionError("one complete original direct control is required")
        observation = {"test": tests[0].id(), "input_domain": DIRECT_SELECTOR_DOMAIN,
                       "original_method_and_argv_unchanged": True,
                       "unchanged_original_invocation_pass_claimed": False,
                       "default_auto_qualification_transferred": False,
                       "invocations": []}
        _direct_selector_observation = observation
        if getattr(result, "stream", None) is not None:
            result.stream.writeln("[" + DIRECT_SELECTOR_DOMAIN + "] " + tests[0].id())
        try:
            return super().run(result, debug=debug)
        finally:
            _direct_selector_observation = None
            observations = getattr(tests[0].__class__, "observations", None)
            if observations is not None:
                observations.append(observation)


class CliSourceTests(unittest.TestCase):
    def test_assembly_driver_source_regenerates(self):
        from tools.generate_hia_assembly_driver import SOURCE, document, render_assembly, source_program

        self.assertEqual(SOURCE.read_text(), render_assembly(document(source_program(), "assembly_driver")))

    def test_complete_regeneration_and_unchanged_native_profile(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools import generate_hia_cli_control, generate_hia_cli_format
        for name, generator in (("control", generate_hia_cli_control), ("format", generate_hia_cli_format)):
            with self.subTest(kernel=name):
                document = generator.document()
                assembly = render_assembly(document)
                self.assertEqual(SOURCES[name].read_text(), assembly)
                self.assertLessEqual(len(document["functions"]), 128)
                self.assertLessEqual(sum(len(fn["blocks"]) for fn in document["functions"]), 1536)
                self.assertLessEqual(sum(len(block["ops"]) for fn in document["functions"]
                                         for block in fn["blocks"]), 8192)
                for fn in document["functions"]:
                    definitions = {value["name"] for value in fn["params"]}
                    for block in fn["blocks"]:
                        definitions.update(value["name"] for value in block["params"])
                        definitions.update(value["name"] for op in block["ops"] for value in op["out"])
                    self.assertLessEqual(len(fn["blocks"]), 256)
                    self.assertLessEqual(len(definitions), 2048)
                self.assertLessEqual(len(assembly.encode()), 1 << 20)

    def test_argument_source_and_stable_backend_transport_regenerate_together(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools import generate_hia_cli_control as control
        from tools.hia_cli_control_phases import COMMANDS
        from hepta.hia_agent_contract_profile import installed_contract_profile
        self.assertEqual((ROOT / control.ARGUMENT_SOURCE).read_text(),
                         render_assembly(control.document(argument_only=True)))
        self.assertEqual(control.FIELDS[19], "target_isa")
        self.assertEqual(control.CHOICES[5], ("object", "shared"))
        expected_backend = {"native-c703-v1": "auto", "agent-extended-v1": "native"}
        self.assertEqual(control.DEFAULTS[4], expected_backend[installed_contract_profile()])
        self.assertEqual({number: COMMANDS[number] for number in (43, 44, 45)}, {
            43: "build_verified_kernel", 44: "build_aarch64_direct",
            45: "build_hosted_arm64_scalar"})
        self.assertEqual(control.BACKEND_CODES, {
            "auto": 0, "native": 0, "selfhost": 1, "aarch64-direct": 3,
            "macos-arm64-scalar-object-hosted": 4,
            "android-arm64-scalar-object-hosted": 5})

    def test_target_help_metadata_uses_the_public_cli_contract(self):
        from tools import generate_hia_cli_control as control
        from tools import generate_hia_cli_format as formatter

        def actual_target_help():
            _, metadata, _ = formatter._metadata()
            memory = {}
            for node in ast.walk(ast.parse(metadata)):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == "put"):
                    continue
                self.assertEqual(len(node.args), 3)
                self.assertIsInstance(node.args[0], ast.Name)
                self.assertEqual(node.args[0].id, "w")
                at, value = (ast.literal_eval(item) for item in node.args[1:])
                self.assertIs(type(at), int)
                self.assertIs(type(value), int)
                for offset, byte in enumerate(value.to_bytes(8, "little")):
                    self.assertNotIn(at + offset, memory)
                    memory[at + offset] = byte

            def read16(at):
                return int.from_bytes(bytes(memory[at + i] for i in range(2)), "little")

            results = []
            for profile_index in range(2):
                # The original layouts are CPython 3.12 and 3.14; build is scope 9.
                row = formatter.SYMBOLS["F_HELP_ROWS"] + (profile_index * 16 + 9) * 8
                labels = read16(row)
                target_rows = [
                    formatter.SYMBOLS["F_HELP_LABELS"] + (labels + i) * 8
                    for i in range(memory[row + 2])
                    if memory[formatter.SYMBOLS["F_HELP_LABELS"] + (labels + i) * 8 + 2] == 6
                ]
                self.assertEqual(len(target_rows), 1)
                literal_id = read16(target_rows[0] + 4)
                descriptor = formatter.SYMBOLS["F_LITERAL_TABLE"] + literal_id * 4
                start, size = read16(descriptor), read16(descriptor + 2)
                results.append(bytes(memory[start + i] for i in range(size)).decode("ascii"))
            return tuple(results)

        self.assertEqual(control.BUILD_TARGET_HELP, cli.BUILD_TARGET_HELP)
        self.assertEqual(actual_target_help(), (cli.BUILD_TARGET_HELP,) * 2)
        marker = "target-help source-control marker"
        self.assertNotEqual(marker, cli.BUILD_TARGET_HELP)
        with patch.object(control, "BUILD_TARGET_HELP", marker):
            self.assertEqual(actual_target_help(), (marker, marker))
        self.assertEqual(control.BUILD_TARGET_HELP, cli.BUILD_TARGET_HELP)

    def test_matching_cold_build_rejects_before_output_creation(self):
        from tools.build_hia_cli_native import build
        with tempfile.TemporaryDirectory(prefix="hia-cli-bad-cold-") as folder:
            root = Path(folder)
            (root / "compiler").write_bytes(b"unqualified")
            (root / "cold").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                build(root / "output", root / "compiler", root / "cold")
            self.assertFalse((root / "output").exists())

    def test_independent_core_vm_argument_and_error_formatter(self):
        script = r'''
import ctypes,io,json,os,resource
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
resource.setrlimit(resource.RLIMIT_AS,(384<<20,384<<20))
from hepta import cli
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine,_Owner,_View
from hepta.hia_cli_native import NativeCli,SOURCES,_print_parser_message
class VM:
 def __init__(self,path):self.program=assemble_program(path.read_bytes());self.calls=0
 def _entry(self,s,ns,o,no,w,nw):
  owners=[_Owner(-1,bytearray(ctypes.string_at(s,ns))),_Owner(-2,bytearray(ctypes.string_at(o,no))),_Owner(-3,bytearray(ctypes.string_at(w,nw)))]
  machine=_Machine(self.program,25000000,64<<20,None,128)
  result=machine.invoke(self.program.as_dict()['functions'][0],[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)])[0]
  ctypes.memmove(o,bytes(owners[1].data),no);ctypes.memmove(w,bytes(owners[2].data),nw)
  self.calls+=1
  return result
control,formatter=VM(SOURCES['control']),VM(SOURCES['format'])
owner=NativeCli(control,formatter)
output=io.StringIO();errors=io.StringIO()
with patch.dict(os.environ,{'COLUMNS':'80','LINES':'24','PYTHON_COLORS':'0','TERM':'dumb'},clear=True),redirect_stdout(output),redirect_stderr(errors):
 session=owner.prepare(['build','source.hia'],cli)
 assert session.kind==3 and session.exit_code==2
 first,second=owner.format_result(session)
 _print_parser_message(first,errors);_print_parser_message(second,errors)
 assert 'the following arguments are required: --output/-o' in errors.getvalue()
 assert owner.driver_error('snow 雪 "quoted"\n')==json.dumps({'ok':False,'status':'error','diagnostics':[{'code':'E_DRIVER','message':'snow 雪 "quoted"\n','phase':'driver'}]},ensure_ascii=False,indent=2,sort_keys=True)
print(json.dumps({'control_calls':control.calls,'formatter_calls':formatter.calls,'native_image_loaded':False}))
'''
        process = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                 capture_output=True, timeout=60)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual(report["control_calls"], 1)
        self.assertEqual(report["formatter_calls"], 3)
        self.assertIs(report["native_image_loaded"], False)


    def test_capability_projection_matches_current_cli_in_both_fixed_profiles(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        # Synthetic, explicit installation-data fixtures. This compares the
        # actual CLI function, not two qualified physical installations.
        for profile, backend, arm_mcp in (
                ('native-c703-v1', 'auto', False),
                ('agent-extended-v1', 'native', True)):
            with self.subTest(profile=profile), patch.object(
                    installed, 'installed_contract_profile', return_value=profile):
                expected = cli.agent_capabilities()
                actual = generator.capabilities_from_source(source)
            self.assertEqual(actual, expected)
            self.assertEqual(json.dumps(actual, ensure_ascii=False),
                             json.dumps(expected, ensure_ascii=False))
            self.assertEqual(actual['build']['backend'], backend)
            self.assertIs(actual['build']['hosted_arm64_scalar']['mcp_producer_available'], arm_mcp)
            self.assertFalse(actual['production_activated'])
            self.assertFalse(actual['native_only_delivery_qualified'])

    def test_capability_projection_never_executes_cli_policy_or_default(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        with patch.object(installed, 'installed_contract_profile',
                          return_value='native-c703-v1') as selected, \
                patch.object(cli, 'agent_capabilities', side_effect=AssertionError('CLI policy called')), \
                patch.object(cli, '_default_build_backend', side_effect=AssertionError('CLI default called')):
            actual = generator.capabilities_from_source(source)
        self.assertEqual(actual['build']['backend'], 'auto')
        selected.assert_called_once_with()

    def test_capability_projection_refuses_unknown_or_rejected_installed_data(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        for profile in ('unknown', '', None, True, 1, ['native-c703-v1']):
            with self.subTest(profile=profile), patch.object(
                    installed, 'installed_contract_profile', return_value=profile), \
                    self.assertRaisesRegex(ValueError, 'unsupported capability installation profile'):
                generator.capabilities_from_source(source)
        with patch.object(installed, 'installed_contract_profile',
                          side_effect=ValueError('fixed catalogue rejected')), \
                self.assertRaisesRegex(ValueError, 'fixed catalogue rejected'):
            generator.capabilities_from_source(source)

    def test_capability_projection_rejects_unrecognized_current_expressions(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        cases = (
            ('str("native")', 'Call'),
            ('_default_build_backend("native")', 'Call'),
            ('_default_build_backend(profile="native-c703-v1")', 'Call'),
            ('unknown_backend', 'Name'),
            ('BUILD_TARGETS[2]', 'Subscript'),
            ('BUILD_TARGETS[:2]', 'Subscript'),
            ('list(BUILD_TARGETS[::2])', 'Call'),
            ('BUILD_TARGETS.count("native")', 'Call'),
            ('[value for value in BUILD_TARGETS]', 'ListComp'),
            ('{**{}}', 'dictionary key'),
            ('{"x": 1, "x": 2}', 'dictionary key'),
        )
        for expression, kind in cases:
            tree = ast.parse(source)
            function = next(node for node in tree.body
                            if isinstance(node, ast.FunctionDef) and node.name == 'agent_capabilities')
            returned = next(node.value for node in function.body if isinstance(node, ast.Return))
            build = next(value for key, value in zip(returned.keys, returned.values)
                         if isinstance(key, ast.Constant) and key.value == 'build')
            index = next(index for index, key in enumerate(build.keys)
                         if isinstance(key, ast.Constant) and key.value == 'backend')
            build.values[index] = ast.parse(expression, mode='eval').body
            changed = ast.unparse(ast.fix_missing_locations(tree))
            with self.subTest(expression=expression), patch.object(
                    installed, 'installed_contract_profile', return_value='native-c703-v1'), \
                    self.assertRaisesRegex(ValueError, 'unsupported.*' + kind):
                generator.capabilities_from_source(changed)

    def test_capability_projection_rejects_changed_current_source_bindings(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        replacements = (
            ('return {EXTENDED: "native", NATIVE_C703: "auto"}[installed_contract_profile()]',
             'return {EXTENDED: "auto", NATIVE_C703: "native"}[installed_contract_profile()]',
             'default-backend capability source'),
            ('extended_contract = installed_contract_profile() == EXTENDED',
             'extended_contract = True', 'current capability source prefix'),
            ('from .hia_core_api import BUILD_BACKENDS, BUILD_TARGETS, BUILD_TARGET_HELP',
             'from .hia_core_api import BUILD_BACKENDS, BUILD_TARGETS',
             'Core capability constant import'),
            ('HIA_BUILD_BACKENDS = ("auto", *BUILD_BACKENDS)',
             'HIA_BUILD_BACKENDS = tuple(BUILD_BACKENDS)', 'CLI capability constant'),
            ('HIA_BUILD_TARGETS = BUILD_TARGETS',
             'HIA_BUILD_TARGETS = BUILD_TARGETS[1:]', 'CLI capability constant'),
        )
        for original, replacement, message in replacements:
            self.assertEqual(source.count(original), 1)
            changed = source.replace(original, replacement)
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, message):
                generator.capabilities_from_source(changed)
        additions = (
            ('\nBUILD_TARGETS = ("different",)\n', 'Core capability import was rebound'),
            ('\ndef agent_capabilities():\n    return {}\n', 'one current capability function'),
            ('\nHIA_AGENT_ACTIONS = ("different",)\n', 'one literal capability source binding'),
        )
        for suffix, message in additions:
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, message):
                generator.capabilities_from_source(source + suffix)
        # A rejected source must not even consult the installed profile.
        with patch.object(installed, 'installed_contract_profile',
                          side_effect=AssertionError('invalid source reached profile')):
            with self.assertRaisesRegex(ValueError, 'CLI capability constant'):
                generator.capabilities_from_source(source.replace(
                    'HIA_BUILD_TARGETS = BUILD_TARGETS', 'HIA_BUILD_TARGETS = ()'))

    def test_capability_projection_requires_literal_unique_core_constants(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        api = (ROOT / 'hepta/hia_core_api.py').read_text()
        cases = (
            ('["native"]', 'invalid Core capability constant'),
            ('("native", "native")', 'invalid Core capability constant'),
            ('("native", 1)', 'invalid Core capability constant'),
            ('()', 'invalid Core capability constant'),
            ('tuple(["native"])', 'malformed node or string'),
        )
        with tempfile.TemporaryDirectory(prefix='hia-capability-core-') as folder:
            root = Path(folder)
            path = root / 'hepta/hia_core_api.py'
            path.parent.mkdir()
            for expression, message in cases:
                tree = ast.parse(api)
                binding = next(node for node in tree.body if isinstance(node, ast.Assign)
                               and any(isinstance(target, ast.Name) and target.id == 'BUILD_BACKENDS'
                                       for target in node.targets))
                binding.value = ast.parse(expression, mode='eval').body
                path.write_text(ast.unparse(ast.fix_missing_locations(tree)))
                with self.subTest(expression=expression), patch.object(generator, 'BASE', root), \
                        patch.object(installed, 'installed_contract_profile',
                                     side_effect=AssertionError('invalid constants reached profile')), \
                        self.assertRaisesRegex(ValueError, message):
                    generator.capabilities_from_source(source)

    def test_capability_projection_preserves_retained_literal_order_and_hia_bytes(self):
        from tools import generate_hia_cli_discovery_json as generator
        from tools import hia_cli_discovery_compat as compatibility
        from hepta import hia_agent_contract_profile as installed

        frozen = compatibility.word_original_source('hepta/cli.py')
        with patch.object(generator, '_current_capability_bindings',
                          side_effect=AssertionError('historical source took current path')), \
                patch.object(installed, 'installed_contract_profile',
                             side_effect=AssertionError('historical source read profile')):
            actual = generator.capabilities_from_source(frozen)
        fixture = compatibility.fixture()
        self.assertEqual(actual, fixture['current_capabilities'])
        # Original authored bytes bind recursive mapping order as well as values.
        raw, report = generator.generation(capabilities=actual, schema_version=8)
        expected = fixture['current_generation']
        self.assertEqual(sha256(raw).hexdigest(), expected['source_sha256'])
        self.assertEqual(len(raw), expected['source_bytes'])
        self.assertEqual(report['counts'], expected['counts'])
        self.assertEqual(report['table_sha256'], expected['table_sha256'])
        self.assertEqual((report['schema_count'], report['instruction_records']), (8, 50))

    def test_capability_projection_preserves_literal_refusals(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (
            'HIA_AGENT_ACTIONS = ("inspect", "build")\n'
            'def agent_capabilities():\n'
            '    return {"z": 2, "a": list(HIA_AGENT_ACTIONS), "m": {"b": False, "a": None}}\n'
        )
        with patch.object(installed, 'installed_contract_profile',
                          side_effect=AssertionError('literal source read profile')):
            actual = generator.capabilities_from_source(source)
            self.assertEqual(list(actual), ['z', 'a', 'm'])
            self.assertEqual(list(actual['m']), ['b', 'a'])
            self.assertEqual(actual['a'], ['inspect', 'build'])
            with self.assertRaises(AssertionError):
                generator.capabilities_from_source(source.replace(
                    'list(HIA_AGENT_ACTIONS)', 'tuple(HIA_AGENT_ACTIONS)'))
            with self.assertRaises(ValueError):
                generator.capabilities_from_source(source.replace('None', 'unknown_value'))

    def test_capability_projection_identity_includes_all_new_inputs(self):
        from tools import generate_hia_cli_discovery_json as generator

        original = (
            'hepta/cli.py', 'hepta/hia_opcodes.py', 'hepta/hia_schema.py',
            'tools/generate_hia_selfhost.py', 'tools/generate_hia_sha256.py',
            'hepta/hia_agent_assembly.py',
        )
        added = (
            'hepta/hia_core_api.py', 'hepta/hia_agent_contract_profile.py',
            'hepta/hia_loaded_source.py', 'hepta/hia_native_admission_io.py',
            'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json',
            'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
        )
        self.assertEqual(generator.DEPENDENCIES, original + added)
        before = generator.identities()
        self.assertEqual([row['path'] for row in before], list(original + added))
        with tempfile.TemporaryDirectory(prefix='hia-capability-inputs-') as folder:
            root = Path(folder)
            for name in original + added:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            with patch.object(generator, 'BASE', root):
                self.assertEqual(generator.identities(), before)
                for name in added:
                    path = root / name
                    raw = path.read_bytes()
                    path.write_bytes(raw + b'\n')
                    changed = generator.identities()
                    self.assertEqual(
                        [old['path'] for old, new in zip(before, changed) if old != new], [name])
                    old = next(row for row in before if row['path'] == name)
                    new = next(row for row in changed if row['path'] == name)
                    self.assertNotEqual(old['sha256'], new['sha256'])
                    self.assertNotEqual(old['git_blob'], new['git_blob'])
                    self.assertEqual(new['bytes'], old['bytes'] + 1)
                    path.write_bytes(raw)
                self.assertEqual(generator.identities(), before)

    def test_capability_projection_rejects_module_binding_overrides_before_profile(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        api = (ROOT / 'hepta/hia_core_api.py').read_text()
        cli_overrides = (
            "BUILD_TARGETS: tuple = ('other',)\n",
            "BUILD_TARGETS += ('other',)\n",
            "BUILD_TARGETS, unrelated = ('other',), None\n",
            "from math import pi as BUILD_TARGETS\n",
            "def BUILD_TARGETS():\n    return ()\n",
            "class BUILD_TARGETS:\n    pass\n",
            "_default_build_backend = str\n",
            "from math import cos as _default_build_backend\n",
            "HIA_AGENT_ACTIONS += ('other',)\n",
            "list = tuple\n",
            "if True:\n    BUILD_TARGETS = ('other',)\n",
            "from math import *\n",
        )
        with patch.object(installed, 'installed_contract_profile',
                          side_effect=AssertionError('module override reached profile')):
            for suffix in cli_overrides:
                message = ('unsupported Core capability constant import'
                           if suffix == 'from math import pi as BUILD_TARGETS\n'
                           else 'unsupported module capability binding')
                with self.subTest(scope='cli', suffix=suffix), \
                        self.assertRaisesRegex(ValueError, message):
                    generator.capabilities_from_source(source + '\n' + suffix)
            with tempfile.TemporaryDirectory(prefix='hia-capability-module-') as folder:
                root = Path(folder)
                path = root / 'hepta/hia_core_api.py'
                path.parent.mkdir()
                for suffix in cli_overrides[:6]:
                    path.write_text(api + '\n' + suffix)
                    with self.subTest(scope='core-api', suffix=suffix), \
                            patch.object(generator, 'BASE', root), \
                            self.assertRaisesRegex(ValueError, 'unsupported module capability binding'):
                        generator.capabilities_from_source(source)

    def test_capability_projection_keeps_function_and_class_local_names_local(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta import hia_agent_contract_profile as installed

        source = (ROOT / 'hepta/cli.py').read_text()
        api = (ROOT / 'hepta/hia_core_api.py').read_text()
        local_only = (
            '\ndef unrelated_projection_local(BUILD_TARGETS):\n'
            '    BUILD_BACKENDS = ()\n'
            '    HIA_AGENT_ACTIONS = ()\n'
            '    _default_build_backend = None\n'
            '    list = tuple\n'
            '    return BUILD_TARGETS\n'
            '\nclass UnrelatedProjectionLocal:\n'
            '    BUILD_TARGETS = ()\n'
            '    def _default_build_backend(self):\n'
            '        return None\n'
        )
        with tempfile.TemporaryDirectory(prefix='hia-capability-local-scope-') as folder:
            root = Path(folder)
            path = root / 'hepta/hia_core_api.py'
            path.parent.mkdir()
            path.write_text(api + local_only)
            with patch.object(generator, 'BASE', root), patch.object(
                    installed, 'installed_contract_profile', return_value='native-c703-v1'):
                actual = generator.capabilities_from_source(source + local_only)
                expected = cli.agent_capabilities()
        self.assertEqual(actual, expected)


class CliNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold, development = os.environ.get(COLD), os.environ.get(DEVELOPMENT)
        if cold and development:
            raise AssertionError("development cannot override current cold selection")
        if not cold and not development:
            raise unittest.SkipTest("requires explicit CLI cold report or development bundle")
        cls.temporary = None
        evidence = os.environ.get(FIXTURE_EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).absolute()
            cls.folder.mkdir(mode=0o700, parents=True)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-cli-native-tests-")
            cls.folder = Path(cls.temporary.name)
            cls.addClassCleanup(cls.temporary.cleanup)
        if cold:
            from tools.build_hia_cli_native import build
            from tools.hia_cold_compiler import compiler_from_cold_report
            cls.compiler = compiler_from_cold_report(Path(cold))
            cls.manifest = build(cls.folder / "qualified", cls.compiler, Path(cold))
            cls.scope = "MATCHING_SOURCE_COLD_BUILD"
        else:
            cls.manifest = Path(development).resolve(strict=True)
            request = json.loads((cls.manifest.parent / "control/cli-control.request.json").read_bytes())
            cls.compiler = Path(request["image"])
            expected = json.loads((cls.manifest.parent / "control/manifest.json").read_bytes())["compiler_sha256"]
            if sha256(cls.compiler.read_bytes()).hexdigest() != expected:
                raise AssertionError("development compiler receipt changed")
            cls.scope = "EXPLICIT_DEVELOPMENT_ONLY"
        cls.owner = installed_cli(str(cls.manifest))
        cls.observations = []

    @classmethod
    def tearDownClass(cls):
        (cls.folder / "observations.json").write_text(json.dumps({
            "schema": "hia.cli.native-test-observations.v1", "scope": cls.scope,
            "manifest": str(cls.manifest), "observations": cls.observations,
            "whole_native_delivery_qualified": False,
        }, indent=2, sort_keys=True) + "\n")
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def assert_parse_same(self, argv, variables=None):
        with patch.dict(os.environ, environment(variables), clear=True):
            expected = parser_outcome(self.owner, argv, selected=False)
            actual = parser_outcome(self.owner, argv, selected=True)
        self.observations.append({"test": self.id(), "argv": argv, "environment": variables,
                                  "expected": expected, "actual": actual})
        self.assertEqual(actual, expected, (argv, variables))
        return actual

    def _assert_selected_build_refused_before_input(self, argv, message, *, parser_message=None):
        from importlib import import_module
        names = (
            "hepta.hia_program_tools.read_bounded",
            "hepta.hia_program.verify_program",
            "hepta.hia_core_api.verify_core",
            "hepta.hia_program_native.build_program_machine",
            "hepta.hia_program_aarch64_direct.build_program_aarch64_direct",
            "hepta.hia_program_aarch64_direct.emit_program_aarch64_direct",
            "hepta.hia_arm64_scalar.build_macos_arm64_scalar_object",
            "hepta.hia_arm64_scalar.emit_macos_arm64_scalar_object",
            "hepta.hia_android_arm64_scalar.build_android_arm64_scalar_object",
            "hepta.hia_android_arm64_scalar.emit_android_arm64_scalar_object",
        )
        # Resolve every module before installing mocks: lazy imports must not
        # retain a mocked admission or emission alias after this control ends.
        targets = [(name, import_module(name.rsplit(".", 1)[0]), name.rsplit(".", 1)[1])
                   for name in names]
        with ExitStack() as stack:
            controls = [stack.enter_context(patch.object(module, attribute,
                side_effect=AssertionError("refused build entered " + name)))
                for name, module, attribute in targets]
            expected = entry_outcome(argv) if parser_message is not None else None
            actual = entry_outcome(argv, self.manifest)
            for control in controls:
                control.assert_not_called()
        if parser_message is not None:
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0], ("exit", 2), actual)
            self.assertEqual(actual[1], "")
            self.assertIn("hia: error: " + parser_message, actual[2])
        else:
            self.assertEqual(actual[0], ("return", 2), actual)
            self.assertEqual(json.loads(actual[1]), {
                "ok": False, "status": "error",
                "diagnostics": [{"code": "E_DRIVER", "message": message, "phase": "driver"}],
            })
            self.assertEqual(actual[2], "")
        return actual

    def test_selfhost_options_errors_and_complete_argv_preserve_current_entry(self):
        missing = str(self.folder / 'not-a-source.core.hepta')
        prefix = ['build', missing, '-o', str(self.folder / 'not-published.o')]
        tails = [
            ['--backend', 'selfhost'],
            ['--backend', 'selfhost', '--selfhost-manifest', 'compiler.json'],
            ['--backend', 'selfhost', '--selfhost-manifest-sha256', 'a' * 64],
            ['--backend', 'selfhost', '--selfhost-manifest', '', '--selfhost-manifest-sha256', 'a' * 64],
            ['--selfhost-manifest', 'compiler.json'],
            ['--selfhost-manifest', ''],
            ['--backend', 'native', '--selfhost-manifest-sha256', 'a' * 64],
            ['--selfhost', 'ambiguous'],
            ['--backend', 'selfhost', '--selfhost-manifest', 'compiler.json',
             '--selfhost-manifest-sha256', 'a' * 64],
            ['--backend=selfhost', '--selfhost-manifest=compiler.json',
             '--selfhost-manifest-sha256=' + 'b' * 64],
        ]
        for tail in tails:
            argv = prefix + tail
            with self.subTest(argv=argv), patch.dict(os.environ, environment(), clear=True):
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
                self.assertEqual(actual, expected)
                self.observations.append({'test': self.id(), 'argv': argv,
                                          'expected': expected, 'actual': actual})
        self.assertFalse((self.folder / 'not-published.o').exists())

    def test_hyphenated_build_help_matches_reference_at_every_ordinary_width(self):
        for columns in range(1, 161):
            with self.subTest(columns=columns):
                self.assert_parse_same(['build', '--help'], {'COLUMNS': str(columns)})

    def test_explicit_assembly_source_matches_reference_without_import_step(self):
        from hepta.hia_agent_assembly import render_assembly
        from tests.test_hia_agent_entry import fixture
        folder = self.folder / "explicit-assembly-entry"
        folder.mkdir(mode=0o700)
        source = folder / "program.hepta"
        source.write_text("\r\n \t\r\n" + render_assembly(fixture()).replace("\n", "\r\n"))
        cases = [
            ["verify", str(source)], ["inspect", str(source)],
            ["normalize", str(source)], ["render-assembly", str(source)],
            ["edit-query", str(source), "--function", "calculate", "--block", "entry",
             "--value", "y", "--fields", "op"],
        ]
        for argv in cases:
            with self.subTest(argv=argv), patch.dict(os.environ, environment(), clear=True):
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0], ("return", 0), actual)
            self.observations.append({"test": self.id(), "argv": argv,
                                      "expected": expected, "actual": actual})
        target = folder / "target.o"
        argv = ["build", str(source), "--backend", "native", "-o", str(target)]
        with patch.dict(os.environ, environment({"PATH": ""}), clear=True):
            expected = entry_outcome(argv)
            self.assertEqual(expected[0], ("return", 0), expected)
            reference = target.read_bytes()
            target.unlink()
            actual = entry_outcome(argv, self.manifest)
        self.assertEqual(actual, expected)
        self.assertEqual(target.read_bytes(), reference)
        self.assertEqual(reference[:4], b"\x7fELF")
        self.observations.append({"test": self.id(), "argv": argv, "expected": expected,
                                  "actual": actual, "object_sha256": sha256(reference).hexdigest()})
        source.write_text(source.read_text().replace("hia-asm.v1", "hia-asm.v99", 1))
        target.unlink()
        with patch.dict(os.environ, environment(), clear=True):
            expected = entry_outcome(argv)
            actual = entry_outcome(argv, self.manifest)
        self.assertEqual(actual, expected)
        self.assertEqual(actual[0], ("return", 2), actual)
        self.assertFalse(target.exists())

    def test_explicit_target_parsing_keeps_selected_arm_emission_refused(self):
        from tests.test_hia_arm64_scalar import scalar_document
        from hepta.hia_core_api import BUILD_TARGETS
        source = self.folder / 'target-selection.core.hepta'
        source.write_text(json.dumps(scalar_document()))
        native_parser = cli._default_build_backend() == "auto"
        parser_message = "--target aarch64-unknown-linux-gnu requires --backend selfhost or aarch64-direct"
        mismatch = 'the selected backend requires target x86_64-unknown-linux-gnu'
        for target in BUILD_TARGETS:
            for tail in (['--target', target], ['--target=' + target], ['--t', target]):
                argv = ['build', str(source), '-o', 'not-published.o'] + tail
                if native_parser and target == BUILD_TARGETS[1]:
                    with self.subTest(target=target, spelling=tail), patch.dict(os.environ, environment(), clear=True):
                        self._assert_selected_build_refused_before_input(
                            argv, mismatch, parser_message=parser_message)
                else:
                    self.assert_parse_same(argv)
        for target in BUILD_TARGETS[1:]:
            output = self.folder / (target + '-selected-refused.o')
            argv = ['build', str(source), '-o', str(output), '--target', target]
            # Both fixed distribution defaults select x86-64. Preserve the
            # native parser's original AArch64 refusal and the hosted early
            # selection refusal, with neither path reading input or helpers.
            parser_refusal = parser_message if native_parser and target == BUILD_TARGETS[1] else None
            with self.subTest(target=target), patch.dict(os.environ, environment(), clear=True):
                actual = self._assert_selected_build_refused_before_input(
                    argv, mismatch, parser_message=parser_refusal)
            self.assertFalse(output.exists())
            self.observations.append({'test': self.id(), 'target': target, 'actual': actual,
                                      'selected_native_cli_used': True,
                                      'refusal': 'backend_target_mismatch',
                                      'refusal_stage': 'argv' if parser_refusal else 'selection',
                                      'input_read': False, 'core_admitted': False,
                                      'arm_code_emitted': False, 'fallback_used': False})

    def test_hia_continuation_routes_selfhost_without_entering_direct_emitter(self):
        from tests.test_hia_agent_entry import fixture
        import hepta.hia_program_selfhost as compiler
        import hepta.hia_program_native as direct
        source = self.folder / 'selected-selfhost.core.hepta'
        source.write_text(json.dumps(fixture()))
        argv = ['build', str(source), '-o', str(self.folder / 'selfhost.o'),
                '--backend', 'selfhost', '--selfhost-manifest', 'compiler.json',
                '--selfhost-manifest-sha256', 'c' * 64]
        calls = []
        def observe(program, output, **options):
            self.assertIs(type(program), bytes)
            self.assertEqual(program, source.read_bytes())
            calls.append((sha256(program).hexdigest(), output, options))
            return {'ok': True, 'scope': 'foreign-effect-transport-control'}
        with patch.dict(os.environ, environment(), clear=True), \
                patch.object(compiler, 'build_program_selfhost', side_effect=observe), \
                patch.object(direct, 'build_program_machine', side_effect=AssertionError('direct emitter fallback')):
            expected = entry_outcome(argv)
            actual = entry_outcome(argv, self.manifest)
        self.assertEqual(actual, expected)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], calls[1])
        self.assertEqual(calls[1][2], {'manifest': 'compiler.json',
                                     'manifest_sha256': 'c' * 64,
                                     'kind': 'object', 'target': 'x86_64-unknown-linux-gnu'})
        self.observations.append({'test': self.id(), 'calls': calls,
                                  'native_build_semantics_qualified_by_this_control': False})

    def test_default_auto_object_preserves_raw_selfhost_route_without_direct_fallback(self):
        from tests.test_hia_agent_entry import fixture
        import hepta.hia_program_selfhost as compiler
        import hepta.hia_program_native as direct
        source = self.folder / "default-auto.core.hepta"
        source.write_text(json.dumps(fixture()))
        for backend in (None, "auto"):
            calls, entered = [], []
            argv = ["build", str(source), "-o", str(self.folder / "default-auto.o")]
            if backend is not None:
                argv += ["--backend", backend]
            def observe(program, output, **options):
                self.assertIs(type(program), bytes)
                self.assertEqual(program, source.read_bytes())
                calls.append((sha256(program).hexdigest(), output, options))
                return {"ok": True, "scope": "foreign-effect-transport-control"}
            real_effect = CliSession._effect
            def effect(session, operation, *args):
                entered.append(operation)
                return real_effect(session, operation, *args)
            with self.subTest(backend=backend), patch.dict(os.environ, environment(), clear=True), \
                    patch.object(compiler, "build_program_selfhost", side_effect=observe), \
                    patch.object(direct, "build_program_machine", side_effect=AssertionError("direct emitter fallback")), \
                    patch.object(CliSession, "_effect", effect):
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0], ("return", 0))
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0], calls[1])
            self.assertEqual(calls[1][2], {"manifest": None, "manifest_sha256": None,
                                         "kind": "object", "target": "x86_64-unknown-linux-gnu"})
            self.assertEqual(set(entered) & {11, 42, 43, 44, 45}, {42})
            self.observations.append({"test": self.id(), "argv": argv, "calls": calls,
                                      "actual_native_effects": entered,
                                      "native_build_semantics_qualified_by_this_control": False})

    def test_verified_shared_options_and_cross_field_refusals_match_reference(self):
        prefix = ['build', str(self.folder / 'missing-verified.core.hepta'),
                  '-o', str(self.folder / 'not-published-verified.so')]
        tails = [
            ['--kind', 'shared'],
            ['--kind', 'shared', '--backend', 'auto', '--target-isa', 'sse2'],
            ['--target-isa', 'native'],
            ['--backend', 'native', '--kind', 'shared', '--target-isa', 'sse2'],
            ['--kind', 'shared', '--target-isa', 'invalid'],
            ['--kind', 'shared', '--target'],
            ['--backend', 'selfhost', '--kind', 'shared', '--selfhost-manifest', 'compiler.json',
             '--selfhost-manifest-sha256', 'a' * 64],
        ]
        for tail in tails:
            argv = prefix + tail
            with self.subTest(argv=argv), patch.dict(os.environ, environment(), clear=True):
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
                self.assertEqual(actual, expected)
                self.observations.append({'test': self.id(), 'argv': argv,
                                          'expected': expected, 'actual': actual})
        self.assertFalse((self.folder / 'not-published-verified.so').exists())

    def test_hia_continuation_routes_verified_shared_isa_without_direct_fallback(self):
        from tests.test_hia_agent_entry import fixture
        import hepta.hia_verified_kernel as verified
        import hepta.hia_program_native as direct
        source = self.folder / 'selected-verified.core.hepta'
        source.write_text(json.dumps(fixture()))
        for selected in (None, 'native', 'sse2', 'avx2', 'avx512'):
            argv = ['build', str(source), '-o', str(self.folder / 'verified.so'), '--kind', 'shared']
            if selected is not None:
                argv += ['--target-isa', selected]
            calls = []
            def observe(program, output, **options):
                calls.append((program.sha256, output, options))
                return {'ok': True, 'scope': 'foreign-effect-transport-control'}
            with self.subTest(isa=selected), patch.dict(os.environ, environment(), clear=True), \
                    patch.object(verified, 'build_verified_kernel', side_effect=observe), \
                    patch.object(direct, 'build_program_machine', side_effect=AssertionError('direct emitter fallback')):
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0], calls[1])
            self.assertEqual(calls[1][2], {'strategy': 'auto', 'simd_isa': selected or 'native'})
            self.observations.append({'test': self.id(), 'calls': calls,
                                      'native_build_semantics_qualified_by_this_control': False})

    def test_all_platform_backend_and_target_choices_match_reference(self):
        for backend in cli.HIA_BUILD_BACKENDS:
            for target in cli.HIA_BUILD_TARGETS:
                argv = ["build", "source.core.hepta", "-o", "output.o",
                        "--backend", backend, "--target", target]
                if backend == "selfhost":
                    argv += ["--selfhost-manifest", "compiler.json",
                             "--selfhost-manifest-sha256", "c" * 64]
                with self.subTest(backend=backend, target=target):
                    if target == "aarch64-unknown-linux-gnu" and backend not in {"selfhost", "aarch64-direct"}:
                        # The parser probe stops before cross-field admission.
                        # Keep every lexical assertion and compare the full
                        # current early refusal in its actual entry domain.
                        with patch.dict(os.environ, environment(), clear=True), \
                                patch.object(CliSession, "_effect", side_effect=AssertionError("refused arguments emitted an effect")):
                            expected_entry = entry_outcome(argv)
                            actual_entry = entry_outcome(argv, owner=self.owner)
                            actual = parser_outcome(self.owner, argv, selected=False)
                        self.assertEqual(actual_entry, expected_entry)
                        self.assertEqual(actual_entry[0], ("exit", 2))
                        self.observations.append({"test": self.id(), "argv": argv,
                                                  "expected": expected_entry, "actual": actual_entry,
                                                  "early_cross_field_refusal": True})
                    else:
                        actual = self.assert_parse_same(argv)
                    self.assertEqual(actual[0][0], "namespace")
                    self.assertEqual(actual[0][1]["backend"], backend)
                    self.assertEqual(actual[0][1]["target"], target)

    def test_hia_continuation_emits_actual_platform_objects_in_hosted_environment(self):
        from itertools import product
        from hepta.hia_agent_assembly import render_assembly
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        folder = self.folder / "platform-objects"
        folder.mkdir(mode=0o700)
        source = folder / "scalar.core.hepta"
        source.write_text(json.dumps(fixtures()[0]["document"]))
        assembly = folder / "scalar.hepta"
        assembly.write_text(render_assembly(fixtures()[0]["document"]))
        cases = (
            ("native", "x86_64-unknown-linux-gnu", 11, "ELF64", 62),
            ("aarch64-direct", "aarch64-unknown-linux-gnu", 44, "ELF64", 183),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13", 45, "MACHO64", 0x0100000C),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android", 45, "ELF64", 183),
        )
        real_effect = CliSession._effect
        rows = []
        for case, (syntax, input_path) in product(cases, (("core-json", source), ("assembly", assembly))):
            backend, target, command, object_format, machine = case
            with self.subTest(backend=backend, syntax=syntax):
                output = folder / (backend + "." + syntax + ".o")
                argv = ["build", str(input_path), "-o", str(output),
                        "--backend", backend, "--target", target]
                entered = []
                def effect(session, operation, *args):
                    entered.append(operation)
                    return real_effect(session, operation, *args)
                # These hosted profiles reject every native helper selector.
                # Exercise the real pinned HIA continuation without setting one;
                # the public selected-environment refusal is covered separately.
                with patch.dict(os.environ, environment({"PATH": ""}), clear=True):
                    expected = entry_outcome(argv)
                    self.assertEqual(expected[0], ("return", 0), expected)
                    reference_bytes = output.read_bytes()
                    output.unlink()
                    with patch.object(CliSession, "_effect", effect):
                        actual = entry_outcome(argv, owner=self.owner)
                self.assertEqual(actual, expected)
                data = output.read_bytes()
                self.assertEqual(data, reference_bytes)
                self.assertEqual(set(entered) & {11, 42, 43, 44, 45}, {command})
                report = json.loads(actual[1])
                self.assertEqual(report["target"], target)
                self.assertEqual(report["artifact_sha256"], sha256(data).hexdigest())
                if object_format == "ELF64":
                    self.assertEqual(data[:6], b"\x7fELF\x02\x01")
                    self.assertEqual(struct.unpack_from("<HH", data, 16), (1, machine))
                else:
                    self.assertEqual(struct.unpack_from("<II", data), (0xFEEDFACF, machine))
                    self.assertEqual(struct.unpack_from("<I", data, 12)[0], 1)
                rows.append({"backend": backend, "target": target, "format": object_format,
                             "input_syntax": syntax,
                             "machine": machine, "artifact_sha256": sha256(data).hexdigest(),
                             "actual_native_effects": entered})
        self.observations.append({"test": self.id(), "objects": rows,
                                  "native_helper_selector_present": False,
                                  "target_execution_qualified": False,
                                  "whole_native_delivery_qualified": False})

    def test_platform_target_conflicts_and_native_helper_refusals_do_not_publish(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        folder = self.folder / "platform-refusals"
        folder.mkdir(mode=0o700)
        source = folder / "scalar.core.hepta"
        source.write_text(json.dumps(fixtures()[0]["document"]))
        cases = (
            ("native", "x86_64-unknown-linux-gnu"),
            ("aarch64-direct", "aarch64-unknown-linux-gnu"),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13"),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android"),
        )
        for backend, admitted_target in cases:
            for target in cli.HIA_BUILD_TARGETS:
                if target == admitted_target:
                    continue
                output = folder / (backend + "-" + target + ".o")
                argv = ["build", str(source), "-o", str(output),
                        "--backend", backend, "--target", target]
                with self.subTest(backend=backend, target=target), \
                        patch.dict(os.environ, environment(), clear=True):
                    expected = entry_outcome(argv)
                    actual = entry_outcome(argv, owner=self.owner)
                    self.assertEqual(actual, expected)
                    refused_at_parse = target == "aarch64-unknown-linux-gnu" and backend != "aarch64-direct"
                    self.assertEqual(actual[0], ("exit" if refused_at_parse else "return", 2))
                    self.assertFalse(output.exists())
                    if backend == "native":
                        self.assertEqual(entry_outcome(argv, self.manifest), expected)
        helper_errors = {
            "aarch64-direct": "E_HIA_PROGRAM_AARCH64_DIRECT",
            "macos-arm64-scalar-object-hosted": "E_HIA_MACOS_ARM64_SCALAR",
            "android-arm64-scalar-object-hosted": "E_HIA_ANDROID_ARM64_SCALAR",
        }
        for backend, target in cases[1:]:
            output = folder / (backend + "-selected.o")
            argv = ["build", str(source), "-o", str(output),
                    "--backend", backend, "--target", target]
            with self.subTest(backend=backend, refusal="native helper selection"), \
                    patch.dict(os.environ, environment(), clear=True):
                actual = self._assert_selected_build_refused_before_input(
                    argv, helper_errors[backend] +
                    ": this hosted profile does not accept native helper selections: " + SELECTOR)
                self.assertFalse(output.exists())
                self.observations.append({"test": self.id(), "backend": backend,
                    "target": target, "actual": actual, "refusal": "selected_native_helper",
                    "input_read": False, "core_admitted": False,
                    "arm_code_emitted": False, "fallback_used": False})
            argv += ["--selfhost-manifest", "compiler.json",
                     "--selfhost-manifest-sha256", "d" * 64]
            with self.subTest(backend=backend, refusal="selfhost pins"), \
                    patch.dict(os.environ, environment(), clear=True):
                self.assertEqual(entry_outcome(argv, self.manifest), entry_outcome(argv))
                self.assertFalse(output.exists())

    def test_platform_shared_and_isa_combinations_refuse_before_publication(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        source = self.folder / "platform-invalid-kind.core.hepta"
        source.write_text(json.dumps(fixtures()[0]["document"]))
        cases = (
            ("aarch64-direct", "aarch64-unknown-linux-gnu"),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13"),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android"),
        )
        for backend, target in cases:
            for tail in (["--kind", "shared"], ["--target-isa", "native"],
                         ["--kind", "shared", "--target-isa", "native"]):
                output = self.folder / (backend + "-invalid-kind.o")
                argv = ["build", str(source), "-o", str(output),
                        "--backend", backend, "--target", target] + tail
                with self.subTest(backend=backend, tail=tail), \
                        patch.dict(os.environ, environment(), clear=True):
                    expected = entry_outcome(argv)
                    actual = entry_outcome(argv, owner=self.owner)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("exit" if "--target-isa" in tail else "return", 2))
                self.assertFalse(output.exists())
                self.observations.append({"test": self.id(), "argv": argv,
                                          "expected": expected, "actual": actual,
                                          "published": False})

    def test_argparse_order_abbreviation_clusters_repetition_and_sentinel(self):
        cases = [
            [], ["--version"], ["--vers"], ["--version=x"], ["--help=x"], ["-hv"], ["-hh"],
            ["--"], ["--", "verify", "x"], ["-"], [""], ["bogus"],
            ["verify", "x"], ["verify", "--", "-leading"], ["verify", "--", "--"],
            ["verify", "x", "extra"], ["verify", "x", "--", "extra"],
            ["verify", "-1"], ["verify", "-1.5"], ["verify", "-.5"],
            ["verify", "-١"], ["verify", "-1\n"], ["verify", "-1."], ["verify", "-1e2"],
            ["verify", "-1x"], ["verify", "-.1x"], ["verify", "-.1."],
            ["verify", "-.1\n\n"], ["verify", "-1\n\n"], ["verify", "-1\x00"],
            ["verify", "-١e2"], ["verify", "-.١x"], ["verify", "-\U00010d40x"],
            ["verify", "-"], ["verify", "-."], ["verify", "-.x"], ["verify", "-²x"],
            ["verify", "-..1"], ["verify", "--1"], ["verify", "-1\ud800"],
            ["build", "x", "-o", "-1."], ["build", "x", "-o", "-1e2"],
            ["build", "x", "-o", "-.١tail"], ["build", "x", "-o", "-.x"],
            ["--output", "bad", "capabilities"], ["capabilities", "--version"],
            ["catalog", "--schema"], ["catalog", "--schema", "bad"],
            ["catalog", "--sch=hepta.hia.program.v2"],
            ["catalog", "--schema", "hepta.hia.program.v1", "--schema", "hepta.hia.program.v8"],
            ["catalog", "--schema", "hepta.hia.program.v8", "--schema", "hepta.hia.program.v9"],
            ["catalog", "--schema", "hepta.hia.program.v9", "--schema", "hepta.hia.program.v8"],
            ["catalog", "--schema", "hepta.hia.program.v10"],
            ["build", "x"], ["build", "--help", "--backend", "bad"],
            ["build", "--backend", "bad", "--help"], ["build", "x", "-o"],
            ["build", "x", "-oone", "--output=two"], ["build", "x", "-o=-leading"],
            ["build", "x", "-o", "--"], ["build", "x", "-o", "-1"],
            ["build", "x", "--back", "native", "--k", "object", "--t", "x86_64-unknown-linux-gnu", "-o", "o"],
            ["edit-query", "x", "--f", "a"], ["edit-query", "--help", "--f", "a"],
            ["edit-query", "x", "--function", "f", "--block", "b", "--value", "v", "--fields", ""],
            ["edit-query", "x", "--function=f", "--block=b", "--value=v", "--fields=a,,b,"],
            ["edit-apply", "x", "--query=q", "--response=r", "--output=o"],
            ["edit-batch-apply", "x", "--q", "q", "--r", "r"],
            ["impact", "x", "--request", "-not-a-value"], ["patch", "x", "--request=r", "--output", ""],
        ]
        cases += [[action, option] for action in cli.HIA_AGENT_ACTIONS for option in ("-h", "--help", "--he")]
        for argv in cases:
            with self.subTest(argv=argv):
                self.assert_parse_same(argv)

    def test_catalog_latest_and_each_old_schema_preserve_word_opcode_boundary(self):
        word_ops = {"buffer.load.u64.le", "buffer.load.u64.be",
                    "buffer.store.u64.le", "buffer.store.u64.be"}
        cases = [(None, 9), *[("hepta.hia.program.v" + str(version), version)
                             for version in range(1, 10)]]
        for schema, version in cases:
            argv = ["catalog"] + ([] if schema is None else ["--schema", schema])
            with self.subTest(schema=schema), patch.dict(os.environ, environment(), clear=True):
                parsed = self.assert_parse_same(argv)
                self.assertEqual(parsed[0][0], "namespace")
                self.assertEqual(parsed[0][1]["schema"], "hepta.hia.program.v" + str(version))
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, self.manifest)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("return", 0))
                catalog = json.loads(actual[1])
                self.assertEqual(catalog["core_schema"], "hepta.hia.program.v" + str(version))
                present = {item["name"] for item in catalog["instructions"]} & word_ops
                self.assertEqual(present, word_ops if version == 9 else set())
                self.observations.append({"test": self.id(), "argv": argv,
                                          "expected": expected, "actual": actual})
        argv = ["catalog", "--schema", "hepta.hia.program.v10"]
        with patch.dict(os.environ, environment(), clear=True):
            expected = entry_outcome(argv)
            actual = entry_outcome(argv, self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0], ("exit", 2))
            self.assertEqual(actual[1], "")
            self.observations.append({"test": self.id(), "argv": argv,
                                      "expected": expected, "actual": actual})

    def test_help_wrapping_columns_and_exact_unicode_repr(self):
        widths = ("1", "2", "3", "18", "20", "39", "40", "80", "120",
                  "0", "-1", "bad", "１２", "  +8_0  ", "1__0", "9" * 5000)
        for width in widths:
            for argv in (["--help"], ["build", "--help"], ["edit-query", "--help"],
                         ["build"], ["--version"]):
                with self.subTest(columns=width[:40], argv=argv):
                    self.assert_parse_same(argv, {"COLUMNS": width})
        for value in ("snow 雪", "emoji 😀", "'", '"', "'\"", "a\nb\tc", "\x00", "\x1f",
                      "\x7f", "\u00a0", "\u2028", "\ud800", "\udfff", "\U0001f979"):
            for argv in ([value], ["catalog", "--schema", value]):
                with self.subTest(argv=argv):
                    self.assert_parse_same(argv)

    def test_python_color_environment_precedence_and_colored_wrapping(self):
        cases = [
            ("python-force-before-no-color", {"PYTHON_COLORS": "1", "NO_COLOR": "1", "TERM": "dumb"}, True),
            ("python-disable-before-force", {"PYTHON_COLORS": "0", "FORCE_COLOR": "1", "TERM": "xterm"}, False),
            ("no-color", {"PYTHON_COLORS": "", "NO_COLOR": "1", "FORCE_COLOR": "1", "TERM": "xterm"}, False),
            ("force-color", {"PYTHON_COLORS": "", "NO_COLOR": "", "FORCE_COLOR": "1", "TERM": "dumb"}, True),
            ("dumb-terminal", {"PYTHON_COLORS": "other", "NO_COLOR": "", "FORCE_COLOR": "", "TERM": "dumb"}, False),
            ("observed-nonterminal", {"PYTHON_COLORS": "other", "NO_COLOR": "", "FORCE_COLOR": "", "TERM": "xterm"}, False),
        ]
        for name, values, colored in cases:
            for argv in (["--help"], ["build", "--help"], ["--version"], ["catalog", "--schema", "bad"]):
                with self.subTest(color_case=name, argv=argv):
                    outcome = self.assert_parse_same(argv, {**values, "COLUMNS": "39"})
                    if argv == ["--help"]:
                        self.assertEqual("\x1b[" in outcome[1],
                                         colored and sys.version_info[:2] == (3, 14))

    def test_error_json_is_native_and_keeps_active_exception_context(self):
        messages = ["ordinary", "snow 雪 😀", '"quoted"\\slash\n\t', "\ud800", "\x00\x1f"]
        from hepta import hia_program_tools
        for message in messages:
            observations = []
            class Failure(ValueError):
                def __str__(self):
                    observations.append(sys.exception() is self)
                    return message
            expected_error, actual_error = Failure(), Failure()
            with patch.dict(os.environ, environment(), clear=True):
                with patch.object(hia_program_tools, "read_bounded", side_effect=expected_error):
                    expected = entry_outcome(["verify", "unused"])
                with (patch.object(hia_program_tools, "read_bounded", side_effect=actual_error),
                      patch.object(cli, "output_json", side_effect=AssertionError("retained E_DRIVER JSON entered"))):
                    actual = entry_outcome(["verify", "unused"], self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(observations, [True, True])
            self.assertEqual(actual[0], ("return", 2))

    def test_parser_stream_write_failures_and_missing_stdout_match(self):
        class Stream:
            def __init__(self, error=None):
                self.events = []
                self.error = error
            def write(self, text):
                self.events.append(text)
                if self.error is not None:
                    raise self.error
                return len(text)
        def run(argv, selected, missing, error_type):
            stream = Stream(None if error_type is None else error_type("write stopped"))
            errors = Stream()
            with ExitStack() as stack:
                stack.enter_context(patch.dict(os.environ, environment(), clear=True))
                stack.enter_context(patch.object(sys, "stdout", None if missing else stream))
                stack.enter_context(patch.object(sys, "stderr", errors))
                if selected:
                    stack.enter_context(patch.dict(os.environ, {SELECTOR: str(self.manifest)}))
                    stack.enter_context(patch.object(argparse, "ArgumentParser", side_effect=AssertionError("retained parser")))
                try:
                    result = ("return", cli.hia_main(argv))
                except SystemExit as error:
                    result = ("exit", error.code)
                except BaseException as error:
                    result = ("raise", type(error).__name__, str(error))
            return result, stream.events, errors.events
        for missing, error_type in ((False, None), (True, None), (False, OSError),
                                   (False, AttributeError), (False, ValueError),
                                   (False, RuntimeError), (False, KeyboardInterrupt)):
            for argv in (["--help"], ["--version"]):
                with self.subTest(missing=missing, error_type=error_type, argv=argv):
                    self.assertEqual(run(argv, True, missing, error_type), run(argv, False, missing, error_type))

    def _prepare_case(self, folder):
        from tests.test_hia_agent_entry import fixture
        from hepta.hia_program import verify_program
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_edit_query import prepare_edit
        from hepta.hia_edit_batch import prepare_batch
        from hepta.hia_program_tools import PATCH_SCHEMA
        folder.mkdir(mode=0o700)
        source = fixture()
        raw = json.dumps(source).encode()
        (folder / "program.core.hepta").write_bytes(raw)
        (folder / "雪.hia").write_bytes(raw)
        (folder / "program.hepta").write_text(render_assembly(source))
        program = verify_program(raw)
        operation = source["functions"][0]["blocks"][0]["ops"][1]
        operation = {**operation, "op": "int.sub.wrap"}
        request = {"schema": PATCH_SCHEMA, "expected_sha256": program.sha256,
                   "edits": [{"action": "replace_operation", "function": "calculate",
                              "block": "entry", "index": 1, "operation": operation}]}
        selections = [{"function": "calculate", "block": "entry", "output": "y", "fields": ["op"]}]
        query = prepare_edit(program, **selections[0])
        batch = prepare_batch(program, selections)
        for name, value in (
            ("patch.json", request), ("selections.json", selections), ("query.json", query),
            ("batch.json", batch), ("response.json", {"op": "int.sub.wrap"}),
            ("batch-response.json", {"edits": [{"site": 0, "changes": {"op": "int.sub.wrap"}}]}),
        ):
            (folder / name).write_text(json.dumps(value))
        return program

    @staticmethod
    def _files(folder):
        result = {}
        for path in sorted(folder.rglob("*")):
            if path.is_dir():
                result[path.relative_to(folder).as_posix() + "/"] = None
            else:
                result[path.relative_to(folder).as_posix()] = (stat.S_IMODE(path.stat().st_mode), path.read_bytes())
        return result

    def test_all_fifteen_real_actions_and_publication_branches(self):
        cases = [
            ["capabilities"], ["catalog"], ["import-assembly", "program.hepta"],
            ["render-assembly", "program.core.hepta"], ["check-assembly", "program.hepta"],
            ["verify", "雪.hia"], ["inspect", "program.core.hepta"], ["normalize", "program.core.hepta"],
            ["build", "program.core.hepta", "-o", "target.o"],
            ["patch", "program.core.hepta", "--request", "patch.json"],
            ["impact", "program.core.hepta", "--request", "patch.json"],
            ["edit-query", "program.core.hepta", "--function", "calculate", "--block", "entry", "--value", "y", "--fields", "op"],
            ["edit-apply", "program.core.hepta", "--query", "query.json", "--response", "response.json"],
            ["edit-batch-query", "program.core.hepta", "--selections", "selections.json"],
            ["edit-batch-apply", "program.core.hepta", "--query", "batch.json", "--response", "batch-response.json"],
        ]
        output_actions = {"import-assembly", "render-assembly", "normalize", "patch",
                          "edit-query", "edit-apply", "edit-batch-query", "edit-batch-apply"}
        cases += [argv + ["-o", "published"] for argv in cases if argv[0] in output_actions]
        method = self.folder / "all-fifteen-actions"
        method.mkdir(mode=0o700)
        entered = []
        real_effect = CliSession._effect
        def effect(session, operation, *args):
            entered.append(operation)
            return real_effect(session, operation, *args)
        original_directory = Path.cwd()
        rows = []
        try:
            for index, argv in enumerate(cases):
                with self.subTest(action=argv[0], argv=argv):
                    pair = []
                    for selected in (False, True):
                        folder = method / "current"
                        self._prepare_case(folder)
                        os.chdir(folder)
                        with (patch.dict(os.environ, environment({"PATH": ""}), clear=True),
                              patch.object(CliSession, "_effect", effect)):
                            outcome = entry_outcome(argv, self.manifest if selected else None)
                        os.chdir(original_directory)
                        files = self._files(folder)
                        destination = method / ("%02d-%s" % (index, "native" if selected else "reference"))
                        folder.rename(destination)
                        pair.append((outcome, files))
                    rows.append({"argv": argv, "expected": pair[0][0], "actual": pair[1][0],
                                 "file_names": sorted(pair[1][1]), "equal": pair[0] == pair[1]})
                    self.assertEqual(pair[1], pair[0])
                    self.assertEqual(pair[1][0][0], ("return", 0))
            self.assertEqual({argv[0] for argv in cases}, set(cli.HIA_AGENT_ACTIONS))
            self.assertTrue((set(range(1, 32)) | set(range(35, 42))) <= set(entered))
            self.observations.append({"test": self.id(), "all_actions": list(cli.HIA_AGENT_ACTIONS),
                                      "cases": rows, "actual_native_effects": entered})
        finally:
            os.chdir(original_directory)
            (method / "comparisons.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n")

    def test_output_precedes_result_truth_and_query_read_errors(self):
        from hepta import hia_agent_assembly, hia_program, hia_program_tools, hia_program_native
        for action in ("check-assembly", "build"):
            def run(selected):
                events = []
                result = {"accepted": True} if action == "check-assembly" else {"ok": True}
                def output(value):
                    events.append(("output", dict(value)))
                    if action == "check-assembly":
                        value["accepted"] = False
                    else:
                        value["ok"] = 1
                with (patch.dict(os.environ, environment(), clear=True),
                      patch.object(hia_program_tools, "read_bounded", return_value=b"opaque"),
                      patch.object(hia_program, "verify_program", return_value=object()),
                      patch("hepta.hia_core_api.verify_core", return_value=object()),
                      patch.object(hia_agent_assembly, "diagnose_assembly", return_value=result),
                      patch.object(hia_program_native, "build_program_machine", return_value=result),
                      patch.object(cli, "output_json", output)):
                    argv = [action, "input"] + (["-o", "output"] if action == "build" else [])
                    outcome = entry_outcome(argv, self.manifest if selected else None)
                return outcome, events
            expected, actual = run(False), run(True)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0][0], ("return", 1))

        root = self.folder / "query-order"
        self._prepare_case(root)
        (root / "broken.json").write_text("{")
        real_read = hia_program_tools.read_bounded
        for action in ("edit-apply", "edit-batch-apply"):
            def run(selected):
                reads = []
                def read(path, *, limit=8 << 20):
                    reads.append((Path(path).name, limit))
                    return real_read(path, limit=limit)
                with (patch.dict(os.environ, environment(), clear=True),
                      patch.object(hia_program_tools, "read_bounded", read)):
                    outcome = entry_outcome([action, str(root / "program.core.hepta"), "--query",
                                             str(root / "broken.json"), "--response",
                                             str(root / "missing.json")], self.manifest if selected else None)
                return outcome, reads
            expected, actual = run(False), run(True)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0][0], ("return", 2))
            self.assertEqual(len(actual[1]), 2 if action == "edit-apply" else 3)
            if action == "edit-batch-apply":
                self.assertEqual([limit for _, limit in actual[1]], [8 << 20, 1 << 20, 64 << 10])

    def test_existing_read_ceilings_and_unicode_error_publication(self):
        root = self.folder / "bounded-inputs"
        self._prepare_case(root)
        (root / "oversized").write_bytes(b" " * ((8 << 20) + 1))
        (root / "invalid-utf8").write_bytes(b"\xff")
        (root / "input-link").symlink_to(root / "program.core.hepta")
        for argv in (
            ["verify", str(root / "oversized")],
            ["import-assembly", str(root / "invalid-utf8")],
            ["verify", str(root / "input-link")],
            ["verify", str(root / "missing")],
        ):
            with self.subTest(argv=argv), patch.dict(os.environ, environment(), clear=True):
                expected, actual = entry_outcome(argv), entry_outcome(argv, self.manifest)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("return", 2))
        for action, query, response, size in (
            ("edit-apply", "query.json", "too-big-single", (16 << 10) + 1),
            ("edit-batch-apply", "batch.json", "too-big-batch", (64 << 10) + 1),
        ):
            (root / response).write_bytes(b" " * size)
            argv = [action, str(root / "program.core.hepta"), "--query", str(root / query),
                    "--response", str(root / response)]
            with patch.dict(os.environ, environment(), clear=True):
                self.assertEqual(entry_outcome(argv, self.manifest), entry_outcome(argv))

    def test_native_ack_refusal_and_no_replay_after_consumed_effect(self):
        with patch.dict(os.environ, environment(), clear=True):
            session = self.owner.prepare(["capabilities"], cli)
        calls = []
        with patch.object(cli, "agent_capabilities", side_effect=lambda: calls.append("called") or {}):
            self.assertEqual(session.step(), 1)
            session.observe()
            with self.assertRaises(RuntimeError):
                session.observe()
            self.assertEqual(calls, ["called"])
            with self.assertRaises(RuntimeError):
                session.step()

        for defect in ("short", "magic", "sequence", "reserved", "second-argv"):
            with self.subTest(defect=defect), patch.dict(os.environ, environment(), clear=True):
                session = self.owner.prepare(["capabilities"], cli)
                self.assertEqual(session.step(), 1)
                operation, sequence = session.command[:2]
                good = session._packet(sequence, operation, 0, session.register({}), 0, 0)
                bad = bytearray(good)
                if defect == "short":
                    bad = bad[:16]
                elif defect == "magic":
                    struct.pack_into("<Q", bad, 0, 0)
                elif defect == "sequence":
                    struct.pack_into("<Q", bad, 16, sequence + 1)
                elif defect == "reserved":
                    struct.pack_into("<Q", bad, 72, 1)
                else:
                    bad = session.raw
                def native(raw):
                    source = ctypes.create_string_buffer(bytes(raw), len(raw))
                    return self.owner.control._entry(source, len(raw), session.output, len(session.output),
                                                     session.workspace, len(session.workspace))
                self.assertEqual(native(bad), 199)
                self.assertEqual(_q(session.workspace, 2080), 1)
                self.assertEqual(native(good), 199)

    def test_external_baseexception_after_native_return_closes_permission(self):
        class ForeignStop(BaseException):
            pass
        for before in (True, False):
            with patch.dict(os.environ, environment(), clear=True):
                session = self.owner.prepare(["capabilities"], cli)
            original = self.owner.control._entry
            stop = ForeignStop("native boundary stop")
            returns = []
            def interrupted(*args):
                if before:
                    raise stop
                result = original(*args)
                returns.append(result)
                raise stop
            with patch.object(self.owner.control, "_entry", interrupted):
                with self.assertRaises(ForeignStop) as observed:
                    session.step()
                self.assertIs(observed.exception, stop)
            self.assertEqual(returns, [] if before else [1])
            self.assertTrue(session.finished)
            self.assertFalse(session.pending)
            with patch.object(cli, "agent_capabilities", side_effect=AssertionError("stale effect replayed")):
                with self.assertRaises(RuntimeError):
                    session.observe()
                with self.assertRaises(RuntimeError):
                    session.step()

    def test_error_str_baseexception_preserves_object_context_and_closes(self):
        from hepta import hia_program_tools
        class ForeignStop(BaseException):
            pass
        stop = ForeignStop("str callback failed")
        events = []
        class Domain(ValueError):
            def __str__(self):
                events.append(sys.exception() is self)
                raise stop
        error = Domain()
        with patch.dict(os.environ, environment(), clear=True):
            session = self.owner.prepare(["verify", "unused"], cli)
        with patch.object(hia_program_tools, "read_bounded", side_effect=error):
            with self.assertRaises(ForeignStop) as observed:
                session.run()
        self.assertIs(observed.exception, stop)
        self.assertIs(stop.__context__, error)
        self.assertEqual(events, [True])
        self.assertTrue(session.finished)
        self.assertFalse(session.pending)
        with self.assertRaises(RuntimeError):
            session.observe()

    def test_source_bundle_binding_and_selected_fail_closed(self):
        with (patch.dict(os.environ, environment({SELECTOR: str(self.folder / "missing")}), clear=True),
              patch.object(cli, "_reference_hia_main", side_effect=AssertionError("fallback entered"))):
            with self.assertRaises(FileNotFoundError):
                cli.hia_main(["--help"])
        bundle = json.loads(self.manifest.read_bytes())
        copy = self.folder / "drift-bundle"
        shutil.copytree(self.manifest.parent, copy)
        candidate = copy / self.manifest.name
        control_manifest = copy / bundle["control_manifest"]
        metadata = json.loads(control_manifest.read_bytes())
        metadata["source_sha256"] = "0" * 64
        control_manifest.write_text(json.dumps(metadata))
        bundle["control_manifest_sha256"] = sha256(control_manifest.read_bytes()).hexdigest()
        candidate.write_text(json.dumps(bundle))
        with self.assertRaisesRegex(ValueError, "source identity"):
            installed_cli(str(candidate))
        from hepta import hia_cli_native
        bad_source = self.folder / "source-drift.hepta"
        bad_source.write_bytes(SOURCES["control"].read_bytes() + b"\n")
        with patch.dict(hia_cli_native.SOURCES, {"control": bad_source}):
            with self.assertRaisesRegex(ValueError, "source identity"):
                installed_cli(str(self.manifest))
        self.assertIsInstance(installed_cli(str(self.manifest)), NativeCli)

    def test_unchanged_original_agent_entry_suite_with_native_selected(self):
        output = self.folder / "original-agent-entry"
        output.mkdir(mode=0o700)
        script = r'''
import json,os,subprocess,sys,unittest
from pathlib import Path
from tests import test_hia_agent_entry as original
manifest,report_path=sys.argv[1:3]
actual_run=subprocess.run;injected=[];original_argv=[]
guard="import argparse\nfrom hepta import cli\ndef reject(*args,**kwargs):raise AssertionError('retained ordinary CLI/parser entered')\ncli._reference_hia_main=reject\nargparse.ArgumentParser=reject\n"
def run(argv,*args,**kwargs):
 if type(argv) is list and len(argv)>3 and argv[:3]==[sys.executable,'-B','-c'] and argv[3]==original.CHILD:
  argv=list(argv);argv[3]=guard+argv[3]
  before=json.loads(argv[4]);selected=list(before);original_argv.append(before)
  if selected and selected[0]=='build' and not any(arg=='--backend' or arg.startswith('--backend=') for arg in selected):
   selected+=['--backend','native'];argv[4]=json.dumps(selected)
  env=dict(kwargs['env']);env['HEPTA_HIA_CLI_MANIFEST']=manifest;kwargs['env']=env
  injected.append(json.loads(argv[4]))
 return actual_run(argv,*args,**kwargs)
subprocess.run=run
suite=unittest.defaultTestLoader.loadTestsFromModule(original)
def flatten(value):
 for member in value:
  if isinstance(member,unittest.TestSuite):yield from flatten(member)
  else:yield member
loaded=[case.id() for case in flatten(suite)];executed=[]
class Result(unittest.TextTestResult):
 def startTest(self,test):executed.append(test.id());super().startTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
anomalies={'failures':[(t.id(),s) for t,s in result.failures],'errors':[(t.id(),s) for t,s in result.errors],'skipped':[(t.id(),s) for t,s in result.skipped],'expected_failures':[(t.id(),s) for t,s in result.expectedFailures],'unexpected_successes':[t.id() for t in result.unexpectedSuccesses]}
passed=bool(loaded) and len(set(loaded))==len(loaded) and loaded==executed and result.testsRun==len(loaded) and bool(injected) and not any(anomalies.values())
report={'schema':'hia.cli.agent-entry-native-selector-successor.v1','status':'PASS' if passed else 'FAIL','loaded_test_ids':loaded,'executed_test_ids':executed,'tests_run':result.testsRun,'selected_child_argv':injected,'original_child_argv':original_argv,'input_domain':'EXPLICIT_NATIVE_BACKEND_FOR_RETAINED_DIRECT_OBJECT_CONTROLS','unchanged_original_invocation_pass_claimed':False,'default_auto_qualification_transferred':False,**anomalies}
Path(report_path).write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
raise SystemExit(0 if passed else 1)
'''
        (output / "controller.py").write_text(script)
        process = subprocess.run([sys.executable, "-B", str(output / "controller.py"),
                                  str(self.manifest), str(output / "report.json")], cwd=ROOT,
                                 env=environment({"PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}),
                                 capture_output=True, timeout=180)
        (output / "stdout.log").write_bytes(process.stdout)
        (output / "stderr.log").write_bytes(process.stderr)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads((output / "report.json").read_bytes())
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["loaded_test_ids"])
        self.assertEqual(report["loaded_test_ids"], report["executed_test_ids"])
        self.assertEqual(report["tests_run"], len(report["loaded_test_ids"]))
        self.assertEqual(report["input_domain"], DIRECT_SELECTOR_DOMAIN)
        self.assertIs(report["unchanged_original_invocation_pass_claimed"], False)
        self.assertIs(report["default_auto_qualification_transferred"], False)
        self.assertEqual(len(report["original_child_argv"]), len(report["selected_child_argv"]))
        for original, selected in zip(report["original_child_argv"], report["selected_child_argv"], strict=True):
            expected = original + ["--backend", "native"] if original and original[0] == "build" and not any(
                arg == "--backend" or arg.startswith("--backend=") for arg in original) else original
            self.assertEqual(selected, expected)
        self.assertFalse(any(report[key] for key in
                             ("failures", "errors", "skipped", "expected_failures", "unexpected_successes")))


    def test_actual_installed_wheel_without_retained_cli_or_checkout_resources(self):
        """Exercise the current native-only wheel, not the retired Python companion."""
        from tools import qualify_hia_native_default_distribution as qualification
        from tools.build_hia_native_distribution import verify_native_wheel
        from tests.hia_cli_installed_source_fixture import CommittedSourceFixture
        import time

        deadline = time.monotonic() + 360 * 60
        fixture = CommittedSourceFixture.from_environment(ROOT)
        self.addCleanup(fixture.verify)
        case = self.folder / "installed-control"
        case.mkdir(mode=0o700)
        source = case / "source"
        selected = fixture.clone(source)
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)
        # This is the current complete native-default workflow's original
        # aggregate budget. Every inner native stage keeps its own deadline.
        report = {
            "schema": "hepta.hia.cli-installed-native-default-control.v2",
            "status": "HOLD", "scope": "CURRENT_NATIVE_ONLY_DEFAULT_WHEEL",
            "source": selected, "companion_control_scope": self.scope,
            "whole_native_delivery_qualified": False,
            "python_import_api_provided": False,
            "original_native_stage_deadlines_changed": False,
            "processes": [], "post_checkout_removal": [], "refusals": [],
        }

        def command(arguments, label):
            remaining = deadline - time.monotonic()
            self.assertGreater(remaining, 0, "original native-default deadline reached")
            process = subprocess.run(arguments, cwd=case,
                                     env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                     capture_output=True, timeout=remaining)
            (case / (label + ".stdout")).write_bytes(process.stdout)
            (case / (label + ".stderr")).write_bytes(process.stderr)
            report["processes"].append({
                "label": label, "argv": list(map(str, arguments)),
                "returncode": process.returncode,
                "stdout_sha256": sha256(process.stdout).hexdigest(),
                "stderr_sha256": sha256(process.stderr).hexdigest(),
            })
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)

        def inventory(installed):
            records = {}
            for path in installed.rglob("*"):
                if path.is_dir():
                    self.assertFalse(path.is_symlink(), str(path))
                    continue
                self.assertTrue(path.is_file() and not path.is_symlink(), str(path))
                name = path.relative_to(installed).as_posix()
                self.assertFalse(name.lower().endswith((".py", ".pyc", ".pyo", ".pth", ".rs", ".sh")), name)
                self.assertFalse(name.endswith("/entry_points.txt"), name)
                raw = path.read_bytes()
                records[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                                 "mode": stat.S_IMODE(path.stat().st_mode)}
            return records

        def native(installed, arguments, label):
            remaining = deadline - time.monotonic()
            self.assertGreater(remaining, 0, "original native-default deadline reached")
            row = qualification.capture(case / "post-build-native", label,
                [installed / "bin/hia", *arguments], native=True,
                timeout=min(60, remaining))
            return {key: row[key] for key in ("returncode", "stdout", "stderr")}

        hidden = case / "unavailable-checkout"
        try:
            output = case / "native-default"
            command([packaging_python, "-B",
                     str(source / "tools/qualify_hia_native_default_distribution.py"),
                     "--source", str(source), "--output", str(output),
                     "--build-default", "--reuse-cold-for-false"], "default-wheel-build-and-install")
            actual = json.loads((output / "result.json").read_bytes())
            self.assertIs(actual["passed"], True)
            self.assertEqual(actual["source_head"], fixture.head)
            self.assertEqual(actual["public_default_calls"], 2)
            self.assertEqual(actual["actual_native_builds"], 2)
            self.assertIs(actual["reference_build_called"], False)
            self.assertIs(actual["terminal_source_unchanged"], True)
            self.assertEqual([row["name"] for row in actual["cases"]],
                             ["omitted", "explicit-false"])
            example = "examples/hia_bootstrap/native_wheel_request.hepta"
            sample = case / "input.hepta"
            raw = (source / example).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), fixture.files[example]["sha256"])
            sample.write_bytes(raw)
            calls = (("help", ["--help"]), ("version", ["--version"]),
                     ("capabilities", ["capabilities"]), ("catalog", ["catalog"]),
                     ("bad-command", ["missing-action"]),
                     ("check-assembly", ["check-assembly", str(sample)]),
                     ("import-assembly", ["import-assembly", str(sample)]))
            installations = []
            for row in actual["cases"]:
                gate = row["artifact_gate"]
                self.assertIs(gate["passed"], True)
                self.assertEqual(gate["original_cli_cases"], 7)
                self.assertIs(gate["all_installed_native_members_identical"], True)
                self.assertIs(gate["no_hosted_runtime_files"], True)
                self.assertIs(gate["terminal_inputs_unchanged"], True)
                wheel, = (output / row["name"] / "wheels").glob("*.whl")
                archive = verify_native_wheel(wheel, required_profile="collection")
                self.assertEqual(archive["wheel"], gate["archive"]["wheel"])
                installed = output / row["name"] / "artifact-gate/installed"
                self.assertTrue((installed / "bin/hia").read_bytes().startswith(b"\x7fELF"))
                before = inventory(installed)
                expected = {name: native(installed, argv, row["name"] + "-before-" + name)
                            for name, argv in calls}
                self.assertEqual(expected["version"]["returncode"], 0)
                self.assertEqual(expected["version"]["stdout"],
                                 qualification.pin(b"hia 0.3.0\n"))
                installations.append((row["name"], installed, before, expected))
            # Only this test's private checkout is moved. The selected original
            # committed source and other qualifications are never renamed.
            source.rename(hidden)
            self.assertFalse(source.exists())
            for profile, installed, before, expected in installations:
                for name, argv in calls:
                    observed = native(installed, argv, profile + "-without-checkout-" + name)
                    self.assertEqual(observed, expected[name], (profile, name))
                    report["post_checkout_removal"].append(
                        {"profile": profile, "case": name, "exact_result": observed})
                member = installed / "bin/hia-catalog"
                original, mode = member.read_bytes(), stat.S_IMODE(member.stat().st_mode)
                try:
                    member.chmod(mode | 0o200)
                    member.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
                    member.chmod(mode)
                    changed = native(installed, ["catalog"], profile + "-changed-catalog")
                    self.assertNotEqual(changed["returncode"], 0)
                    self.assertEqual(changed["stdout"], qualification.pin(b""))
                    self.assertEqual(changed["stderr"], qualification.pin(b""))
                    member.chmod(mode | 0o200)
                    member.write_bytes(original)
                    member.chmod(0o777)
                    writable = native(installed, ["catalog"], profile + "-writable-catalog")
                    self.assertNotEqual(writable["returncode"], 0)
                    self.assertEqual(writable["stdout"], qualification.pin(b""))
                    self.assertEqual(writable["stderr"], qualification.pin(b""))
                    report["refusals"].append({"profile": profile, "changed": changed,
                                               "writable": writable})
                finally:
                    member.chmod(mode | 0o200)
                    member.write_bytes(original)
                    member.chmod(mode)
                self.assertEqual(native(installed, ["catalog"], profile + "-restored-catalog"),
                                 expected["catalog"])
                self.assertEqual(inventory(installed), before)
            hidden.rename(source)
            fixture.verify()
            self.assertLess(time.monotonic(), deadline)
            report.update(status="PASS_INSTALLED_NATIVE_DEFAULT_CONTROL",
                          public_default_calls=actual["public_default_calls"],
                          actual_native_builds=actual["actual_native_builds"],
                          original_default_report_sha256=sha256((output / "result.json").read_bytes()).hexdigest(),
                          no_python_console_or_companion=True,
                          complete_installed_bytes_restored=True,
                          private_checkout_unavailable_during_native_calls=True,
                          selected_committed_source_unchanged=True)
            self.observations.append({"test": self.id(), "installed_report": str(case / "report.json"),
                                      "profile": report["scope"], "public_default_calls": 2})
        except BaseException as error:
            report.update(error_type=type(error).__name__, error=str(error))
            raise
        finally:
            if hidden.exists() and not source.exists():
                hidden.rename(source)
            (case / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")


def _q(buffer, offset):
    return struct.unpack_from("<Q", buffer, offset)[0]


def load_tests(loader, suite, pattern):
    selected = {
        __name__ + ".CliNativeTests.test_all_fifteen_real_actions_and_publication_branches",
        __name__ + ".CliNativeTests.test_output_precedes_result_truth_and_query_read_errors",
    }
    def cases(group):
        for item in group:
            if isinstance(item, unittest.TestSuite):
                yield from cases(item)
            else:
                yield item
    before = tuple(test.id() for test in cases(suite))
    def wrap(group):
        result = unittest.TestSuite()
        for item in group:
            if isinstance(item, unittest.TestSuite):
                result.addTest(wrap(item))
            elif item.id() in selected:
                result.addTest(ExplicitNativeSelectorSuite([item]))
            else:
                result.addTest(item)
        return result
    result = wrap(suite)
    if tuple(test.id() for test in cases(result)) != before or result.countTestCases() != len(before):
        raise AssertionError("direct-selector domains changed original test identities")
    return result



class DiscoverySeedAssemblyTests(unittest.TestCase):
    """Finite source/Core-VM controls; no native compiler or Worker is invoked."""

    @staticmethod
    def _probe(values=(0x0123456789ABCDEF, 0xFEDCBA9876543210, (1 << 64) - 1)):
        from tools import generate_hia_cli_discovery_json as generator
        source, _ = generator.source_program()
        helpers = generator.current_linear_helpers(ast.parse(source).body)
        statements = [f"    put(w, {4096 + 8 * index}, {value})"
                      for index, value in enumerate(values)]
        probe = "def seed_0(w:mutbuf) -> u64:\n" + "\n".join(statements) + "\n    return 0\n"
        return probe + "\n".join(ast.unparse(node) for node in helpers.values()), helpers

    def _documents(self, source):
        from tools import generate_hia_cli_discovery_json as generator
        with patch.object(generator, "_literal_word_seed", return_value=False):
            original = generator.document(source, word_memory=True)
        selected = generator.document(source, word_memory=True)
        return original, selected

    @staticmethod
    def _counts(document):
        return {
            "functions": len(document["functions"]),
            "blocks": sum(len(function["blocks"]) for function in document["functions"]),
            "operations": sum(len(block["ops"]) for function in document["functions"]
                              for block in function["blocks"]),
            "max_ssa": max(
                sum(len(op["out"]) for block in function["blocks"] for op in block["ops"])
                + len(function["params"])
                + sum(len(block["params"]) for block in function["blocks"])
                for function in document["functions"]),
        }

    def _seed_effects(self, function):
        self.assertEqual(len(function["blocks"]), 1)
        block = function["blocks"][0]
        values = {item["name"]: ("parameter", item["type"]) for item in function["params"]}
        effects = []
        for operation in block["ops"]:
            outputs = operation["out"]
            if operation["op"] == "const":
                self.assertEqual(operation["args"], [])
                self.assertEqual(len(outputs), 1)
                values[outputs[0]["name"]] = (outputs[0]["type"], operation["attrs"]["value"])
            elif operation["op"] == "int.cast":
                self.assertEqual(operation["attrs"], {"mode": "wrap"})
                self.assertEqual(len(outputs), 1)
                source_type, value = values[operation["args"][0]]
                self.assertEqual((source_type, outputs[0]["type"]), ("u64", "usize"))
                self.assertTrue(0 <= value < 65536)
                values[outputs[0]["name"]] = ("usize", value)
            else:
                self.assertEqual(operation["op"], "buffer.store.u64.le")
                self.assertEqual(operation["attrs"], {})
                self.assertEqual(outputs, [])
                buffer, index, value = (values[name] for name in operation["args"])
                self.assertEqual((buffer, index[0], value[0]),
                                 (("parameter", "mutbuf"), "usize", "u64"))
                effects.append((index[1], value[1]))
        self.assertEqual(block["term"]["op"], "ret")
        self.assertEqual([values[name] for name in block["term"]["values"]], [("u64", 0)])
        return effects

    def test_current_complete_generation_keeps_original_limits_and_metadata(self):
        from hepta.hia_agent_contract_profile import installed_contract_profile
        from tools import generate_hia_cli_discovery_json as generator
        profile = installed_contract_profile()
        self.assertIn(profile, ("native-c703-v1", "agent-extended-v1"))
        source, metadata = generator.source_program()
        before, after = self._documents(source)
        old_counts, counts = self._counts(before), self._counts(after)
        raw, report = generator.generation()
        self.assertEqual(report["counts"], counts)
        self.assertLess(counts["operations"], old_counts["operations"])
        for field, limit in (("functions", 128), ("blocks", 1536),
                             ("operations", 8192), ("max_ssa", 2047)):
            self.assertLessEqual(counts[field], limit)
        self.assertLessEqual(len(raw), 1048576)
        self.assertEqual((report["schema_count"], report["instruction_records"]), (9, 54))
        self.assertEqual(report["table_sha256"], metadata["table_sha256"])
        self.assertEqual(report["final_json_documents_stored"], 0)
        self.assertEqual(report["catalog_digests_stored"], 0)
        self.assertEqual(report["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(report["source_bytes"], len(raw))
        self.assertEqual(generator.CURRENT_BOUNDED_AST_SHA256,
                         "fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f")
        self.assertEqual(generator.CURRENT_TABLE_SHA256,
                         "3741f6f3a6cd0ff41d01d9417813bc86130c43af100b9d8361554d78ee1a02aa")
        self.assertIsNone(generator.current_bounded_lowering(source)[2])
        print(json.dumps({"seed_assembly_profile": profile, "baseline_counts": old_counts,
                          "generation": report}, sort_keys=True))

    def test_complete_seed_store_lists_and_every_other_function_are_preserved(self):
        from tools import generate_hia_cli_discovery_json as generator
        source, _ = generator.source_program()
        nodes = ast.parse(source).body
        helpers = generator.current_linear_helpers(nodes)
        original, selected = self._documents(source)
        self.assertEqual(original["schema"], selected["schema"])
        self.assertEqual(original["module"], selected["module"])
        self.assertEqual(len(nodes), len(original["functions"]))
        changed, stores = 0, 0
        for node, old, new in zip(nodes, original["functions"], selected["functions"]):
            with self.subTest(function=node.name):
                if generator._literal_word_seed(node, helpers):
                    self.assertEqual({key: value for key, value in old.items() if key != "blocks"},
                                     {key: value for key, value in new.items() if key != "blocks"})
                    before, after = self._seed_effects(old), self._seed_effects(new)
                    self.assertEqual(before, after)
                    self.assertNotEqual(old, new)
                    changed += 1
                    stores += len(after)
                else:
                    self.assertEqual(old, new)
        self.assertGreater(changed, 0)
        self.assertGreater(stores, 124)
        self.assertEqual(self._counts(original)["blocks"], self._counts(selected)["blocks"])
        self.assertEqual(self._counts(original)["functions"], self._counts(selected)["functions"])

    def test_nonliteral_or_incomplete_seed_shapes_keep_original_lowering(self):
        from tools import generate_hia_cli_discovery_json as generator
        original, helpers = self._probe()
        entry = ast.parse(original).body[0]
        self.assertTrue(generator._literal_word_seed(entry, helpers))
        entry_text = ast.unparse(entry)
        alternatives = (
            entry_text.replace("seed_0", "ordinary"),
            entry_text.replace("seed_0", "seed_00"),
            entry_text.replace("w: mutbuf", "w: mutbuf, index: u64").replace("4096", "index", 1),
            entry_text.replace("4096", "4097", 1),
            entry_text.replace("4096", "0", 1),
            entry_text.replace("4096", "32768", 1),
            entry_text.replace("4096", "4096 + 0", 1),
            entry_text.replace("81985529216486895", "1 + 2", 1),
            entry_text.replace("return 0", "return 1"),
            entry_text.replace("return 0", "word_store(w, 0, 7)\n    return 0"),
            entry_text.replace("def seed_0", "@decorator\ndef seed_0"),
            "def seed_0(w:mutbuf) -> u64:\n    return 0\n",
        )
        helper_text = "\n".join(ast.unparse(node) for node in helpers.values())
        for index, candidate in enumerate(alternatives):
            with self.subTest(shape=index):
                node = ast.parse(candidate).body[0]
                self.assertFalse(generator._literal_word_seed(node, helpers))
                before, after = self._documents(candidate + "\n" + helper_text)
                self.assertEqual(before, after)

    def test_every_changed_helper_disables_the_seed_selection(self):
        import copy
        from tools import generate_hia_cli_discovery_json as generator
        source, helpers = self._probe()
        original = ast.parse(source)
        for name in helpers:
            with self.subTest(helper=name):
                changed = copy.deepcopy(original)
                helper = next(node for node in changed.body if node.name == name)
                self.assertIsInstance(helper.body[-1], ast.Return)
                helper.body[-1].value = ast.Constant(19)
                self.assertEqual(generator.current_linear_helpers(changed.body, strict=False), {})
                self.assertFalse(generator._literal_word_seed(changed.body[0], {}))
                before, after = self._documents(ast.unparse(ast.fix_missing_locations(changed)))
                self.assertEqual(before, after)

    def test_real_core_vm_keeps_every_prefix_write_and_first_bounds_fault(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
        values = (0, 1, 0x0123456789ABCDEF, 0xFEDCBA9876543210, (1 << 64) - 1)
        sizes = (0, 4095, 4096, 4103, 4104, 4111, 4112, 4119, 4120, 4128)
        comparisons = []
        for value in values:
            payloads = (value, value ^ ((1 << 64) - 1), 0x8070605040302010)
            source, _ = self._probe(payloads)
            documents = self._documents(source)
            programs = [assemble_program(render_assembly(document).encode()) for document in documents]
            self.assertNotEqual(programs[0].canonical_bytes, programs[1].canonical_bytes)
            for size in sizes:
                with self.subTest(value=value, size=size):
                    before = bytes([0xA5]) * size
                    observations = []
                    for program in programs:
                        owner = _Owner(0, bytearray(before))
                        machine = _Machine(program, 10000, 8 << 20, None, 128)
                        self.assertIsNone(machine.scalar_reference)
                        self.assertIsNone(machine.package_scalar_reference())
                        try:
                            result = ("return", machine.invoke(machine.functions["f0"], [_View(owner, True)]))
                        except HIAProgramTrap as error:
                            result = ("trap", error.code, str(error))
                        observations.append((result, bytes(owner.data), machine.resources()))
                    self.assertEqual(observations[0], observations[1])
                    expected = bytearray(before)
                    failed = None
                    for index, word in enumerate(payloads):
                        offset = 4096 + index * 8
                        if offset + 8 > size:
                            failed = index
                            break
                        expected[offset:offset + 8] = word.to_bytes(8, "little")
                    self.assertEqual(observations[1][1], bytes(expected))
                    if failed is None:
                        self.assertEqual(observations[1][0], ("return", [0]))
                    else:
                        self.assertEqual(observations[1][0][:2], ("trap", "bounds"))
                    comparisons.append({"value": value, "bytes": size, "first_fault": failed,
                                        "after_sha256": sha256(observations[1][1]).hexdigest()})
        self.assertEqual(len(comparisons), 50)
        print(json.dumps({"seed_word_vm_prefix_pairs": comparisons}, sort_keys=True))

    def test_current_complete_discovery_vm_keeps_all_buffers_and_real_oracles(self):
        from hepta import hia_opcodes
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools import generate_hia_cli_discovery_json as generator
        from tools.hia_cli_discovery_controls import wire
        source, _ = generator.source_program()
        documents = self._documents(source)
        programs = [assemble_program(render_assembly(document).encode()) for document in documents]
        self.assertNotEqual(programs[0].canonical_bytes, programs[1].canonical_bytes)
        def pretty(value):
            return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
        capabilities = pretty(cli.agent_capabilities())
        v1 = pretty(hia_opcodes.opcode_catalog("hepta.hia.program.v1"))
        v9 = pretty(hia_opcodes.opcode_catalog("hepta.hia.program.v9"))
        cases = (
            ("capabilities", wire(1), len(capabilities), 131072, capabilities, len(capabilities)),
            ("catalog-v1", wire(2, b"hepta.hia.program.v1"), len(v1), 131072, v1, len(v1)),
            ("catalog-v9", wire(2, b"hepta.hia.program.v9"), len(v9), 131072, v9, len(v9)),
            ("catalog-v9-short-output", wire(2, b"hepta.hia.program.v9"), 0, 131072, None, 4294967294),
            ("unknown-schema", wire(2, b"hepta.hia.program.v0"), 32, 131072, None, 4294967293),
            ("short-work", wire(1), len(capabilities), 131071, None, 4294967292),
        )
        rows = []
        for label, request, output_size, work_size, expected_bytes, expected_result in cases:
            with self.subTest(case=label):
                observations = []
                steps = []
                for program in programs:
                    owners = [_Owner(0, bytearray(request)),
                              _Owner(1, bytearray(b"\xa5" * output_size)),
                              _Owner(2, bytearray(b"\x5a" * work_size))]
                    machine = _Machine(program, 10000000, 8 << 20, None, 128)
                    self.assertIsNone(machine.scalar_reference)
                    self.assertIsNone(machine.package_scalar_reference())
                    result = machine.invoke(machine.functions["f0"],
                        [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
                    observations.append((result, tuple(bytes(owner.data) for owner in owners), machine.resources()))
                    steps.append(machine.steps)
                self.assertEqual(observations[0], observations[1])
                result, buffers, resources = observations[1]
                self.assertEqual(result, [expected_result])
                self.assertEqual(buffers[0], request)
                if expected_bytes is not None:
                    self.assertEqual(buffers[1], expected_bytes)
                else:
                    self.assertEqual(buffers[1], b"\xa5" * output_size)
                rows.append({"label": label, "result": result, "steps": steps,
                             "buffer_sha256": [sha256(raw).hexdigest() for raw in buffers],
                             "resources": resources})
        self.assertEqual(len(rows), 6)
        print(json.dumps({"current_discovery_vm_pairs": rows}, sort_keys=True))

    def test_r5_r20_and_retained_explicit_authors_keep_complete_original_bytes(self):
        from tools import generate_hia_cli_discovery_json as generator
        from tools import hia_cli_discovery_compat as compat
        compatibility = compat.fixture()
        raw, report = generator.generation(capabilities=compatibility["legacy_capabilities"], schema_version=8)
        self.assertEqual(raw, compat.original_source(compat.R5_SOURCE_NAME))
        self.assertEqual(sha256(raw).hexdigest(), compat.R5_SOURCE_SHA256)
        self.assertEqual(report["counts"], {"functions": 39, "blocks": 256, "operations": 5476, "max_ssa": 540})
        retained = generator.capabilities_from_source(compat.word_original_source("hepta/cli.py"))
        self.assertEqual(retained, compatibility["current_capabilities"])
        raw, report = generator.generation(capabilities=retained, schema_version=8)
        expected = compatibility["current_generation"]
        for name in ("counts", "source_bytes", "source_sha256", "table_sha256"):
            self.assertEqual(report[name], expected[name])
        word_fixture = compat.word_fixture()
        retained["build"]["selfhost"]["input"] = word_fixture["current_capabilities"]["build"]["selfhost"]["input"]
        self.assertEqual(retained, word_fixture["current_capabilities"])
        raw, report = generator.generation(capabilities=retained, schema_version=9)
        for name in ("counts", "source_bytes", "source_sha256", "table_sha256"):
            self.assertEqual(report[name], word_fixture["current_generation"][name])


if __name__ == "__main__":
    unittest.main()
