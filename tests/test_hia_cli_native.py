"""Exact ordinary CLI comparisons, native phase lifecycle and original callers."""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import ctypes
from hashlib import sha256
from functools import partial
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
from hepta.hia_schema import LATEST_CORE_SCHEMA, PRIMITIVE_PROFILES
from hepta.hia_cli_native import (
    NativeCli, CliSession, SOURCES, SELECTOR, STEP_MAGIC, CONTROL_SCHEMA,
    installed_cli, _print_parser_message,
)

ROOT = Path(__file__).resolve().parents[1]
# The selected native CLI retains its original closed grammar. The new public
# current-module backend is deliberately hosted-only and is tested as a refusal.
NATIVE_BUILD_BACKENDS = ("native", "selfhost", "aarch64-direct",
    "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
    "complete-pipeline-source-object")
COLD = "HEPTA_HIA_CLI_COLD_REPORT"
DEVELOPMENT = "HEPTA_HIA_CLI_DEVELOPMENT_MANIFEST"
FIXTURE_EVIDENCE = "HEPTA_HIA_CLI_FIXTURE_EVIDENCE"
SOURCE_BUILDER = "HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST"
SOURCE_BUILDER_SHA = "HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST_SHA256"
ENVIRONMENT = {"COLUMNS": "80", "LINES": "24", "TERM": "dumb",
               "PYTHON_COLORS": "0", "NO_COLOR": "", "FORCE_COLOR": ""}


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
                    cli._reference_hia_main(argv, _native_build_grammar=True)
                raise AssertionError("reference parser did not produce a namespace")
        except Parsed as result:
            answer = ("namespace", vars(result.namespace))
        except SystemExit as error:
            answer = ("exit", error.code)
        except BaseException as error:
            answer = ("error", type(error).__name__, str(error))
    return answer, output.getvalue(), errors.getvalue()


def entry_outcome(argv, manifest=None, *, owner=None):
    output, errors = io.StringIO(), io.StringIO()
    with ExitStack() as stack:
        stack.enter_context(redirect_stdout(output))
        stack.enter_context(redirect_stderr(errors))
        if manifest is None and owner is None:
            # Keep the original reference grammar while hia_main still owns
            # environment selection and all installed native dispatch checks.
            stack.enter_context(patch.object(cli, "_reference_hia_main",
                partial(cli._reference_hia_main, _native_build_grammar=True)))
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


class CliSourceTests(unittest.TestCase):

    def test_recorded_default_preserves_hosted_build_refusals_before_input(self):
        from hepta import hia_cli_installation as installation
        from importlib import import_module
        targets = [
            (import_module(module), attribute)
            for module, attribute in (
                ("hepta.hia_program_tools", "read_bounded"),
                ("hepta.hia_core_api", "build_core"),
                ("hepta.hia_program_aarch64_direct", "build_program_aarch64_direct"),
                ("hepta.hia_arm64_scalar", "build_macos_arm64_scalar_object"),
                ("hepta.hia_android_arm64_scalar", "build_android_arm64_scalar_object"),
            )
        ]
        cases = (
            ("aarch64-direct", "aarch64-unknown-linux-gnu"),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13"),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android"),
            ("complete-pipeline-source-object", "x86_64-unknown-linux-gnu"),
        )
        with tempfile.TemporaryDirectory(prefix="hia-cli-recorded-owner-") as temporary:
            root = Path(temporary).resolve()
            package, _, _, _, _ = self._installation_metadata_fixture(root)
            source, destination = root / "unread.hia", root / "unpublished.o"
            source.write_bytes(b"input must remain unread")
            owner = NativeCli(None, None, selection_binding=())
            with patch.dict(os.environ, environment(), clear=True), \
                 patch.object(installation, "__file__", str(package / "hia_cli_installation.py")), \
                 patch("hepta.hia_cli_native.installed_cli", return_value=owner):
                selected = installation.installed_default_cli()
            manifest = str(package / installation.SUBDIRECTORY / "bundle/manifest.json")

            def phase(candidate, backend, target, *, incomplete=False):
                session = CliSession.__new__(CliSession)
                session.owner, session.common = candidate, {}
                session.cli = cli
                session.namespace = SimpleNamespace(
                    hia_action="build", input=str(source), output=str(destination),
                    backend=backend, target=target, kind="object", machine_plan=None,
                    encoding_manifest=None, encoding_manifest_sha256=None,
                    selfhost_manifest=("unread-compiler.json" if backend == cases[-1][0] and not incomplete else None),
                    selfhost_manifest_sha256=("d" * 64 if backend == cases[-1][0] and not incomplete else None))
                return session._effect(35, 0, 0, 0, 0)

            def refusal(candidate, backend, target, *, incomplete=False):
                try:
                    phase(candidate, backend, target, incomplete=incomplete)
                except ValueError as error:
                    return type(error), str(error)
                self.fail("recorded native selection admitted a hosted-only build owner")

            with ExitStack() as stack:
                sentinels = [stack.enter_context(patch.object(module, attribute,
                    side_effect=AssertionError("selection refusal performed input or build")))
                    for module, attribute in targets]
                for backend, target in cases:
                    for invalid in (False, True):
                        with self.subTest(backend=backend, invalid_target=invalid):
                            selected_target = "unsupported-target" if invalid else target
                            with patch.dict(os.environ, environment({SELECTOR: manifest}), clear=True):
                                explicit = refusal(NativeCli(None, None), backend, selected_target)
                            with patch.dict(os.environ, environment(), clear=True):
                                before = dict(os.environ)
                                recorded = refusal(selected, backend, selected_target)
                                self.assertEqual(dict(os.environ), before)
                            self.assertEqual(recorded, explicit)
                    # The original unselected continuation remains a separate
                    # hosted positive. This checks admission, never emission.
                    with patch.dict(os.environ, environment(), clear=True):
                        self.assertEqual(phase(NativeCli(None, None), backend, target), (0, 0, 0))
                with patch.dict(os.environ, environment({SELECTOR: manifest}), clear=True):
                    explicit = refusal(NativeCli(None, None), cases[-1][0], cases[-1][1], incomplete=True)
                with patch.dict(os.environ, environment(), clear=True):
                    self.assertEqual(refusal(selected, cases[-1][0], cases[-1][1], incomplete=True), explicit)
                for sentinel in sentinels:
                    sentinel.assert_not_called()
            self.assertEqual(source.read_bytes(), b"input must remain unread")
            self.assertFalse(destination.exists())


    def test_recorded_cli_discovery_projects_one_declaration_without_selection(self):
        from hepta.hia_cli_installation import native_cli_installation_profile, FOREIGN_OWNERS
        from hepta.hia_language_registry import language_registry, render_language_reference
        from hepta.hia_optimization import native_optimization_cli_profile
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
             patch("hepta.hia_cli_installation._admit_installation",
                   side_effect=AssertionError("discovery inspected an installation")), \
             patch("hepta.hia_cli_installation.installed_default_cli",
                   side_effect=AssertionError("discovery selected the default owner")), \
             patch("hepta.hia_cli_native.installed_cli",
                   side_effect=AssertionError("discovery selected a native owner")), \
             patch("hepta.hia_cli_native._load_manifest",
                   side_effect=AssertionError("discovery loaded a native image")):
            expected = native_cli_installation_profile()
            registry = language_registry()
            capabilities = cli.agent_capabilities()
            reference = render_language_reference()
        self.assertEqual(registry["cli_installation"], expected)
        self.assertEqual(capabilities["cli_installation"], expected)
        self.assertEqual(capabilities["language_registry"], registry)
        self.assertEqual(expected["native_owner_profile"], native_optimization_cli_profile())
        self.assertEqual(expected["retained_foreign_owners"], list(FOREIGN_OWNERS))
        self.assertEqual(expected["selection_order"], [
            "explicit HEPTA_HIA_CLI_MANIFEST",
            "recorded native CLI in this installed package",
            "original hosted development entry when no installation is present",
        ])
        self.assertEqual(expected["installation_record"], "_data/hia-native-cli/installation.json")
        self.assertEqual(expected["selected_owner"], "native-cli-control-format")
        self.assertEqual(expected["invalid_or_unreadable_installation"], "reject")
        self.assertEqual(expected["unsupported_native_action_or_owner"], "original native refusal")
        self.assertTrue(expected["requires_matching_source_cold_build"])
        self.assertTrue(expected["ordinary_entry_without_manifest_environment"])
        for name in ("hosted_fallback_after_selected_refusal",
                     "discovery_observes_or_activates_installation",
                     "qualification_granted", "whole_cli_native", "whole_core_native", "worker_native"):
            self.assertIs(expected[name], False, name)
        self.assertIn("## Ordinary CLI installation", reference)
        self.assertIn(expected["installation_record"], reference)
        self.assertIn(expected["selected_owner"], reference)
        for owner in FOREIGN_OWNERS:
            self.assertIn(owner, reference)

    def test_recorded_cli_discovery_is_detached_and_ignores_active_environment(self):
        from hepta.hia_cli_installation import native_cli_installation_profile
        from hepta.hia_language_registry import language_registry
        expected = native_cli_installation_profile()
        registry = language_registry()
        with patch.dict(os.environ, {SELECTOR: "/not-read-by-discovery/manifest.json"}), \
             patch("hepta.hia_cli_installation._admit_installation",
                   side_effect=AssertionError("discovery admitted a local installation")), \
             patch("hepta.hia_cli_native.installed_cli",
                   side_effect=AssertionError("discovery followed the ambient selector")), \
             patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            declaration = native_cli_installation_profile()
            selected_registry = language_registry()
            self.assertEqual(declaration, expected)
            self.assertEqual(selected_registry, registry)
            self.assertEqual(cli.agent_capabilities()["cli_installation"], expected)
            declaration["retained_foreign_owners"].clear()
            declaration["selection_order"].reverse()
            declaration["native_owner_profile"]["route_source_files"].clear()
            selected_registry["cli_installation"]["native_owner_profile"]["profiles"].clear()
            selected_registry["cli_installation"]["whole_core_native"] = True
            self.assertEqual(native_cli_installation_profile(), expected)
            self.assertEqual(language_registry(), registry)
            self.assertEqual(cli.agent_capabilities()["cli_installation"], expected)

    @staticmethod
    def _installation_metadata_fixture(root):
        # Inert byte fixtures exercise admission only; they are never mapped or
        # reported as a cold compiler or native execution qualification.
        from hepta import hia_cli_installation as installation
        from hepta.hia_cli_native import CLI_PROFILE, SCHEMA, FORMAT_SCHEMA
        encode = lambda value: (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
        names = {"cli.py", "hia_cli_native.py", "hia_core_api.py", "hia_native_helpers.py",
                 "hia_optimization.py", "hia_json_preflight_native.py", "hia_cli_installation.py"}
        owners = {name: ("inert owner " + name).encode() for name in names}
        sources = {name: ("inert " + name + " source").encode() for name in ("control", "format")}
        compiler = sha256(b"inert compiler").hexdigest()
        cold = sha256(b"inert cold identity").hexdigest()
        payload, children = {}, {}
        for name, schema in (("control", CONTROL_SCHEMA), ("format", FORMAT_SCHEMA)):
            image = "cli-" + name + ".image.bin"
            payload[name + "/" + image] = ("not executable: " + name).encode()
            child = {"schema": schema, "source_sha256": sha256(sources[name]).hexdigest(),
                     "image_path": image, "image_sha256": sha256(payload[name + "/" + image]).hexdigest(),
                     "compiler_sha256": compiler}
            payload[name + "/manifest.json"] = encode(child)
            children[name] = {"manifest": child}
        bundle = {"schema": SCHEMA, "profile": CLI_PROFILE,
                  "route_sources": {name: sha256(owners[name]).hexdigest() for name in CLI_PROFILE["route_source_files"]}}
        for name in ("control", "format"):
            bundle[name + "_manifest"] = name + "/manifest.json"
            bundle[name + "_manifest_sha256"] = sha256(payload[name + "/manifest.json"]).hexdigest()
        source_manifest = {"hepta/" + name: sha256(raw).hexdigest() for name, raw in owners.items()}
        source_manifest.update({"examples/hia_bootstrap/cli_" + name + ".hepta": sha256(raw).hexdigest()
                                for name, raw in sources.items()})
        source_manifest["tools/install_hia_cli_native.py"] = sha256(b"inert installer").hexdigest()
        build = {"schema": "hepta.hia.cli-native-build.v1", "scope": "MATCHING_SOURCE_COLD_BUILD",
                 "bundle": bundle, "optimization_control_profile": CLI_PROFILE,
                 "source_manifest": source_manifest, "owner_sources_before": dict(source_manifest),
                 "owner_sources_after": dict(source_manifest), "children": children,
                 "compiler_sha256": compiler, "cold_report_sha256": cold,
                 "retained_foreign_owners": list(installation.FOREIGN_OWNERS),
                 "optimization_semantic_checker_owned_by_HIA": False, "native_compiler_profile_expanded": False,
                 "whole_cli_native": False, "whole_native_delivery_qualified": False, "production_activated": False}
        payload["manifest.json"], payload["build.json"] = encode(bundle), encode(build)
        package = root / "hepta"
        package.mkdir()
        for name, raw in owners.items():
            (package / name).write_bytes(raw)
        for name, raw in sources.items():
            target = package / "_data/examples/hia_bootstrap" / ("cli_" + name + ".hepta")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        record = {"schema": installation.SCHEMA,
                  "members": {name: sha256(raw).hexdigest() for name, raw in payload.items()},
                  "owner_sources": {name: sha256(raw).hexdigest() for name, raw in owners.items()},
                  "compiler_sha256": compiler, "cold_report_sha256": cold,
                  "selected_owner": "native-cli-control-format",
                  "retained_foreign_owners": list(installation.FOREIGN_OWNERS), "whole_cli_native": False,
                  "whole_core_native": False, "worker_native": False}
        destination = package / installation.SUBDIRECTORY
        for name, raw in payload.items():
            path = destination / "bundle" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        (destination / "installation.json").write_bytes(encode(record))
        return package, payload, owners, sources, build

    def test_default_installation_admits_complete_record_without_executing_an_image(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-record-") as temporary:
            package, payload, owners, sources, build = self._installation_metadata_fixture(Path(temporary).resolve())
            with patch("hepta.hia_cli_native.installed_cli", side_effect=AssertionError("image selection entered")):
                self.assertEqual(installation._admit_payload(payload, owners, sources), build)
                manifest, held = installation._admit_installation(package)
            self.assertEqual(manifest, package / installation.SUBDIRECTORY / "bundle/manifest.json")
            self.assertIn(package / "hia_cli_installation.py", held)
            self.assertEqual(held[manifest][0], payload["manifest.json"])
            self.assertIs(build["whole_cli_native"], False)
            self.assertEqual(build["retained_foreign_owners"], installation.FOREIGN_OWNERS)

    def test_default_installation_refuses_development_scope_and_rehashed_source_substitutions(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-record-") as temporary:
            _, payload, owners, sources, original = self._installation_metadata_fixture(Path(temporary).resolve())
            mutations = [lambda b: b.update(scope="DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD"),
                         lambda b: b.update(cold_report_sha256=None),
                         lambda b: b.update(compiler_sha256="0" * 64),
                         lambda b: b.update(owner_sources_before={}, owner_sources_after={}),
                         lambda b: b["source_manifest"].pop("tools/install_hia_cli_native.py"),
                         lambda b: b["source_manifest"].update({"hepta/hia_cli_installation.py": "0" * 64}),
                         lambda b: b["owner_sources_after"].update({"hepta/cli.py": "0" * 64}),
                         lambda b: b["children"]["control"]["manifest"].update(image_sha256="0" * 64),
                         lambda b: b.update(retained_foreign_owners=[])]
            for flag in ("whole_cli_native", "whole_native_delivery_qualified", "production_activated",
                         "optimization_semantic_checker_owned_by_HIA", "native_compiler_profile_expanded"):
                mutations.append(lambda b, flag=flag: b.update({flag: True}))
            for index, mutate in enumerate(mutations):
                changed = json.loads(json.dumps(original))
                mutate(changed)
                candidate = {**payload, "build.json": json.dumps(changed).encode()}
                with self.subTest(mutation=index), self.assertRaises(ValueError):
                    installation._admit_payload(candidate, owners, sources)
            for name in payload:
                with self.subTest(missing=name), self.assertRaises(ValueError):
                    installation._admit_payload({k: v for k, v in payload.items() if k != name}, owners, sources)

    def test_default_installation_absence_and_incomplete_records_are_distinct(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-record-") as temporary:
            root = Path(temporary).resolve()
            package = root / "hepta"
            package.mkdir()
            self.assertIsNone(installation._admit_installation(package))
            destination = package / installation.SUBDIRECTORY
            destination.mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                installation._admit_installation(package)
            marker = destination / "installation.json"
            for raw in (b"{}", b'{"schema":1,"schema":2}', b'{"schema":NaN}'):
                marker.write_bytes(raw)
                with self.subTest(record=raw), self.assertRaises(ValueError):
                    installation._admit_installation(package)

    def test_default_installation_checks_each_package_source_image_and_record(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-record-") as temporary:
            package, payload, owners, _, _ = self._installation_metadata_fixture(Path(temporary).resolve())
            destination = package / installation.SUBDIRECTORY
            paths = [package / name for name in owners]
            paths += [destination / "bundle" / name for name in payload]
            for path in paths:
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b" ")
                    with self.subTest(changed=str(path)), self.assertRaises(ValueError):
                        installation._admit_installation(package)
                finally:
                    path.write_bytes(original)
            marker = destination / "installation.json"
            original = marker.read_bytes()
            try:
                record = json.loads(original)
                record["whole_core_native"] = True
                marker.write_text(json.dumps(record))
                with self.assertRaises(ValueError):
                    installation._admit_installation(package)
            finally:
                marker.write_bytes(original)
            self.assertIsNotNone(installation._admit_installation(package))

    def test_default_installation_rejects_linked_and_oversized_input_files(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-path-") as temporary:
            root = Path(temporary).resolve()
            ordinary = root / "ordinary"
            ordinary.write_bytes(b"bytes")
            self.assertEqual(installation._read(ordinary, 5)[0], b"bytes")
            with self.assertRaises(ValueError):
                installation._read(ordinary, 4)
            link = root / "symbolic"
            link.symlink_to(ordinary)
            with self.assertRaises(ValueError):
                installation._read(link, 5)
            os.link(ordinary, root / "hard")
            with self.assertRaises(ValueError):
                installation._read(ordinary, 5)

    def test_explicit_native_cli_selection_precedes_any_default_installation(self):
        with patch.dict(os.environ, {SELECTOR: "explicit-original-manifest"}), \
             patch("hepta.hia_cli_installation.installed_default_cli", side_effect=AssertionError("default entered")), \
             patch("hepta.hia_cli_native.installed_cli") as select:
            select.return_value.run.return_value = 31
            self.assertEqual(cli.hia_main(["--version"]), 31)
            select.assert_called_once_with("explicit-original-manifest")
            select.return_value.run.assert_called_once_with(["--version"], cli)
            select.side_effect = ValueError("original explicit refusal")
            with self.assertRaisesRegex(ValueError, "original explicit refusal"):
                cli.hia_main(["--version"])

    def test_recorded_default_uses_existing_owner_without_environment_or_hosted_fallback(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-default-") as temporary:
            package, _, _, _, _ = self._installation_metadata_fixture(Path(temporary).resolve())
            owner = SimpleNamespace(_selection_binding=(), run=lambda argv, module: 23)
            with patch.dict(os.environ, environment(), clear=True), \
                 patch.object(installation, "__file__", str(package / "hia_cli_installation.py")), \
                 patch("hepta.hia_cli_native.installed_cli", return_value=owner) as select, \
                 patch.object(cli, "_reference_hia_main", side_effect=AssertionError("hosted fallback")), \
                 patch("hepta.hia_program_tools.read_bounded", side_effect=AssertionError("input was read")):
                before = dict(os.environ)
                self.assertEqual(cli.hia_main(["--version"]), 23)
                select.assert_called_once_with(str(package / installation.SUBDIRECTORY / "bundle/manifest.json"))
                self.assertEqual(dict(os.environ), before)
                self.assertTrue(owner._selection_binding)
                def refuse(argv, module):
                    raise ValueError("existing owner refused unsupported action")
                owner.run = refuse
                with self.assertRaisesRegex(ValueError, "existing owner refused"):
                    cli.hia_main(["module-source-map", "unread-input.json"])
                self.assertEqual(dict(os.environ), before)

    def test_absent_default_preserves_the_original_development_entry(self):
        with patch.dict(os.environ, environment(), clear=True), \
             patch("hepta.hia_cli_installation.installed_default_cli", return_value=None), \
             patch("hepta.hia_cli_native.installed_cli", side_effect=AssertionError("image selection entered")), \
             patch.object(cli, "_reference_hia_main", return_value=17) as reference:
            self.assertEqual(cli.hia_main(["verify", "unread-input.json"]), 17)
            reference.assert_called_once_with(["verify", "unread-input.json"])

    def test_default_selection_detects_source_change_during_original_owner_loading(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-default-") as temporary:
            package, _, _, _, _ = self._installation_metadata_fixture(Path(temporary).resolve())
            target = package / "hia_core_api.py"
            def load(manifest):
                target.write_bytes(target.read_bytes() + b"changed")
                return SimpleNamespace(_selection_binding=())
            with patch.object(installation, "__file__", str(package / "hia_cli_installation.py")), \
                 patch("hepta.hia_cli_native.installed_cli", side_effect=load), self.assertRaises(ValueError):
                installation.installed_default_cli()

    def test_default_install_author_rejects_unqualified_cold_before_creating_selection(self):
        from tools.install_hia_cli_native import install
        from hepta.hia_cli_installation import SUBDIRECTORY
        with tempfile.TemporaryDirectory(prefix="hia-cli-install-") as temporary:
            root = Path(temporary).resolve()
            package = root / "hepta"
            package.mkdir()
            manifest, compiler, report = root / "manifest.json", root / "compiler", root / "cold.json"
            manifest.write_bytes(b"{}")
            compiler.write_bytes(b"not-qualified")
            report.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                install(manifest, package, compiler=compiler, cold_report=report)
            self.assertFalse((package / SUBDIRECTORY).exists())




    def test_complete_regeneration_and_unchanged_native_profile(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools import generate_hia_cli_control, generate_hia_cli_format
        self.assertEqual(generate_hia_cli_control.SCHEMAS, tuple(PRIMITIVE_PROFILES))
        self.assertEqual(generate_hia_cli_control.DEFAULTS[2], LATEST_CORE_SCHEMA)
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


    def test_fresh_generated_core_vm_refuses_hosted_module_extension(self):
        script = r'''
import ctypes,io,json,resource
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
resource.setrlimit(resource.RLIMIT_AS,(384<<20,384<<20))
from hepta import cli
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine,_Owner,_View
from hepta.hia_cli_native import NativeCli,SOURCES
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
prefix=['build','unread.json','-o','unpublished.o']
cases=[(['--backend','current-module'],'invalid choice'),
 (['--module-profile','module-built-classic-v9-object-development-v1'],'unrecognized arguments')]
with patch('argparse.ArgumentParser',side_effect=AssertionError('retained parser entered')):
 for tail,message in cases:
  session=owner.prepare(prefix+tail,cli)
  assert session.kind==3 and session.exit_code==2,(tail,session.kind,session.exit_code)
  first,second=owner.format_result(session)
  assert message in first+second,(tail,first,second)
print(json.dumps({'control_calls':control.calls,'formatter_calls':formatter.calls,'native_image_loaded':False,'input_or_backend_entered':False}))
'''
        process = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                 capture_output=True, timeout=60)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual(report["control_calls"], 2)
        self.assertEqual(report["formatter_calls"], 4)
        self.assertIs(report["native_image_loaded"], False)
        self.assertIs(report["input_or_backend_entered"], False)

    def test_matching_cold_build_rejects_before_output_creation(self):
        from tools.build_hia_cli_native import build
        with tempfile.TemporaryDirectory(prefix="hia-cli-bad-cold-") as folder:
            root = Path(folder)
            (root / "compiler").write_bytes(b"unqualified")
            (root / "cold").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                build(root / "output", root / "compiler", root / "cold")
            self.assertFalse((root / "output").exists())

    def test_native_source_selection_is_complete_and_cold_only(self):
        from tools.build_hia_cli_native import _build
        with tempfile.TemporaryDirectory(prefix="hia-cli-selection-") as temporary:
            root = Path(temporary)
            pairs = ((root / "manifest.json", None), (None, "0" * 64),
                     (root / "manifest.json", "0" * 64))
            for index, pair in enumerate(pairs):
                output = root / str(index)
                with self.assertRaises(ValueError):
                    _build(output, root / "missing-compiler",
                           source_builder_manifest=pair[0],
                           source_builder_manifest_sha256=pair[1])
                self.assertFalse(output.exists())

    def test_native_source_batch_requires_exact_source_and_member_order(self):
        from tools.build_hia_cli_native import _cli_source_bundle, _cli_source_result
        inputs = {"control": b"control source", "format": b"format source"}
        images = {"control": b"control image", "format": b"format image"}
        request = _cli_source_bundle(inputs)
        self.assertEqual(request[:24], b"HIAREL01" + struct.pack("<2Q", 2, 0))
        wire = bytearray(b"HIAREL01" + struct.pack("<2Q", 4, 0))
        offsets = []
        for name, source in inputs.items():
            label = ("cli-" + name + ".hepta").encode("ascii")
            for key, value in ((label, source), (label + b".bin", images[name])):
                offsets.append(len(wire))
                wire += struct.pack("<3Q", len(key), 0o400, len(value)) + key + value
        good = bytes(wire)
        self.assertEqual(_cli_source_result(good, inputs), images)
        for length in range(len(good)):
            with self.subTest(truncated=length), self.assertRaises(ValueError):
                _cli_source_result(good[:length], inputs)
        mutations = [good + b"\0", b"NOHEADER" + good[8:]]
        for at in (8, 16):
            changed = bytearray(good)
            struct.pack_into("<Q", changed, at, 1)
            mutations.append(bytes(changed))
        for at in offsets:
            for field, value in ((0, 0), (8, 0o600), (16, 0), (16, (1 << 20) + 1)):
                changed = bytearray(good)
                struct.pack_into("<Q", changed, at + field, value)
                mutations.append(bytes(changed))
        changed = bytearray(good)
        changed[offsets[0] + 24 + len(b"cli-control.hepta")] ^= 1
        mutations.append(bytes(changed))
        for changed in mutations:
            with self.subTest(mutated=len(changed)), self.assertRaises(ValueError):
                _cli_source_result(changed, inputs)
        for bad in ({}, {"format": inputs["format"], "control": inputs["control"]},
                    {**inputs, "extra": b"extra"}, {"control": b"", "format": b"x"}):
            with self.assertRaises(ValueError):
                _cli_source_bundle(bad)

    @unittest.skipUnless(sys.platform == "linux" and os.uname().machine == "x86_64",
                         "sealed descriptor transport is Linux x86-64 only")
    def test_native_source_failed_child_retains_bytes_and_never_publishes_images(self):
        from tools.build_hia_cli_native import _native_cli_images
        with tempfile.TemporaryDirectory(prefix="hia-cli-failed-batch-") as temporary:
            root = Path(temporary)
            manifest, image = root / "manifest.json", root / "image"
            manifest.write_bytes(b"captured manifest")
            image.write_bytes(b"captured image")
            selection = {"manifest_path": manifest, "manifest": manifest.read_bytes(),
                         "image_path": image, "image": image.read_bytes()}
            failures = (subprocess.CompletedProcess(["sealed", "build"], 27, b"partial", b"failure"),
                        subprocess.TimeoutExpired(["sealed", "build"], 20,
                                                  output=b"partial timeout", stderr=b"timeout"))
            for index, failure in enumerate(failures):
                output = root / str(index)
                output.mkdir()
                if isinstance(failure, BaseException):
                    mocked = patch("subprocess.run", side_effect=failure)
                else:
                    mocked = patch("subprocess.run", return_value=failure)
                with mocked as run, self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                    _native_cli_images(output, selection, b"compiler",
                                       {"control": b"control", "format": b"format"})
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.kwargs["timeout"], 20)
                self.assertEqual(run.call_args.kwargs["env"], {"PATH": ""})
                self.assertEqual(run.call_args.args[0][1:], ["build"])
                evidence = output / "native-source-builder"
                record = json.loads((evidence / "receipt.json").read_bytes())
                self.assertEqual(record["status"], "FAILED")
                self.assertIs(record["python_child_started"], False)
                self.assertIs(record["selected_inputs_unchanged"], True)
                self.assertEqual((evidence / "stdout.hiapack").read_bytes(),
                                 failure.output if isinstance(failure, BaseException) else failure.stdout)
                self.assertFalse((output / "control").exists())
                self.assertFalse((output / "manifest.json").exists())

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
 pipeline=['build','source.hia','-o','new-directory','--backend','complete-pipeline-source-object']
 session=owner.prepare(pipeline,cli)
 assert session.kind==3 and session.exit_code==2
 first,second=owner.format_result(session)
 assert '--backend complete-pipeline-source-object requires --selfhost-manifest and --selfhost-manifest-sha256' in first+second
 session=owner.prepare(pipeline+['--selfhost-manifest','build.json','--selfhost-manifest-sha256','a'*64],cli)
 assert session.kind==0 and session.namespace.backend=='complete-pipeline-source-object'
 assert session.namespace.selfhost_manifest=='build.json' and session.namespace.selfhost_manifest_sha256=='a'*64
 assert owner.driver_error('snow 雪 "quoted"\n')==json.dumps({'ok':False,'status':'error','diagnostics':[{'code':'E_DRIVER','message':'snow 雪 "quoted"\n','phase':'driver'}]},ensure_ascii=False,indent=2,sort_keys=True)
print(json.dumps({'control_calls':control.calls,'formatter_calls':formatter.calls,'native_image_loaded':False}))
'''
        process = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                 capture_output=True, timeout=60)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual(report["control_calls"], 3)
        self.assertEqual(report["formatter_calls"], 6)
        self.assertIs(report["native_image_loaded"], False)


    def test_modern_native_control_declaration_keeps_semantic_and_backend_boundaries(self):
        from hepta.hia_optimization import native_optimization_cli_profile, optimization_entrypoints
        from tools import generate_hia_cli_control as control, generate_hia_cli_format as formatter
        from tools.hia_cli_control_phases import COMMANDS
        declaration = native_optimization_cli_profile()
        self.assertEqual(control.ACTIONS, (*cli.HIA_AGENT_ACTIONS, declaration["action"]))
        self.assertEqual(len(cli.HIA_AGENT_ACTIONS), 15)
        self.assertEqual(declaration["action_number"], 16)
        self.assertEqual(len(control.FIELDS), 25)
        self.assertEqual(control.FIELDS[20:23], tuple(declaration["appended_namespace_fields"]))
        self.assertEqual(control.FIELDS[23:], tuple(declaration["build_encoding_namespace_fields"]))
        self.assertEqual(declaration["semantic_effect"], 45)
        self.assertEqual(COMMANDS[45], "verify_core_optimization")
        self.assertEqual(control.CHOICES[21], tuple(declaration["profiles"]))
        self.assertEqual(optimization_entrypoints()["native_cli"], declaration)
        self.assertFalse(declaration["native_semantic_checker_implemented"])
        self.assertFalse(declaration["backend_refinement_proved"])
        self.assertFalse(declaration["native_execution_qualified"])
        self.assertFalse(declaration["receipt_grants_admission"])
        self.assertFalse(declaration["receipt_grants_execution"])
        self.assertFalse(declaration["fallback_used"])
        self.assertEqual(declaration["other_native_helper_selection"], "rejected")
        self.assertEqual(formatter.SYMBOLS["F_USAGE_PARTS"] - formatter.SYMBOLS["F_USAGE_ROWS"], 17 * 16)
        self.assertEqual(formatter.SYMBOLS["F_HELP_LABELS"] - formatter.SYMBOLS["F_HELP_ROWS"], 17 * 16)
        declaration["profiles"].clear()
        self.assertEqual(len(native_optimization_cli_profile()["profiles"]), 2)



    def test_merged_namespace_and_formatter_regions_are_disjoint(self):
        from hepta.hia_optimization import native_optimization_cli_profile
        from hepta import hia_cli_native
        from tools import generate_hia_cli_control as control, generate_hia_cli_format as formatter
        declaration = native_optimization_cli_profile()
        original = ("help", "version", "schema", "output", "backend", "kind", "target",
                    "request", "function", "block", "value", "fields", "selections",
                    "query", "response", "input", "hia_action", "selfhost_manifest",
                    "selfhost_manifest_sha256", "machine_plan", "candidate", "profile", "policy")
        self.assertEqual(control.FIELDS[:23], original)
        self.assertEqual(control.FIELDS[23:], ("encoding_manifest", "encoding_manifest_sha256"))
        self.assertEqual(declaration["namespace_field_count"], 25)
        self.assertEqual(declaration["formatter_state_base"], 1280)
        self.assertEqual(hia_cli_native.NAMESPACE_FIELD_COUNT, len(control.FIELDS))
        self.assertEqual(hia_cli_native.FORMAT_STATE_BASE, formatter.FORMAT_STATE_BASE)
        field_end = control.SYMBOLS["FIELD_BASE"] + len(control.FIELDS) * control.SYMBOLS["FIELD_STRIDE"]
        self.assertEqual(field_end, 1056)
        self.assertLessEqual(field_end, formatter.FORMAT_STATE_BASE)
        state = ("F_CURSOR", "F_SPLIT", "F_COLUMNS", "F_WIDTH", "F_NEGATIVE", "F_COLOR",
                 "F_OVERFLOW", "F_HELP_POSITION", "F_UNICODE_COUNT", "F_USAGE_ROW",
                 "F_HELP_ROW", "F_LINE", "F_WORDS", "F_VAR_CURSOR")
        self.assertEqual([formatter.SYMBOLS[name] for name in state],
                         list(range(1280, 1280 + 8 * len(state), 8)))
        self.assertLessEqual(formatter.SYMBOLS[state[-1]] + 8, control.SYMBOLS["CONTROL_BASE"])
        self.assertEqual(dict(control.TOKENS)["--machine-plan"], 19)
        self.assertEqual(dict(control.TOKENS)["--candidate"], 20)
        self.assertEqual(dict(control.TOKENS)["--profile"], 21)
        self.assertEqual(dict(control.TOKENS)["--policy"], 22)
        self.assertEqual(dict(control.TOKENS)["--encoding-manifest"], 23)
        self.assertEqual(dict(control.TOKENS)["--encoding-manifest-sha256"], 24)

    def test_merged_encoding_plan_and_modern_cli_in_independent_core_vm(self):
        script = r'''
import ctypes,io,json,os,resource
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
resource.setrlimit(resource.RLIMIT_AS,(384<<20,384<<20))
from hepta import cli
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine,_Owner,_View
from hepta.hia_cli_native import NativeCli,SOURCES,_print_parser_message
from hepta.hia_optimization import native_optimization_cli_profile
from tests.test_hia_cli_native import entry_outcome,parser_outcome
from hepta import hia_program_tools,hia_core_api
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
with patch.dict(os.environ,{'COLUMNS':'80','LINES':'24','PYTHON_COLORS':'0','TERM':'dumb'},clear=True), \
     patch.object(hia_program_tools,'read_bounded',side_effect=AssertionError('input read')) as input_read, \
     patch.object(hia_core_api,'build_core',side_effect=AssertionError('backend entered')) as backend:
 build=['build','unread.core.hepta','-o','unpublished.o']
 encoding=['--encoding-manifest','雪 encoder.json','--encoding-manifest-sha256','a'*64]
 session=owner.prepare(build+encoding,cli)
 assert session.kind==0 and session.namespace.encoding_manifest=='雪 encoder.json'
 assert session.namespace.encoding_manifest_sha256=='a'*64 and session.namespace.machine_plan is None
 assert not hasattr(session.namespace,'candidate')
 modern=['verify-optimization','source.core.hepta','--candidate','candidate.core.hepta',
         '--profile',native_optimization_cli_profile()['profiles'][0]]
 assert parser_outcome(owner,modern,selected=True)==parser_outcome(owner,modern,selected=False)
 cases=[
  (build+['--machine-plan','plan.json']+encoding,'--machine-plan requires the explicit hosted --backend aarch64-direct'),
  (build+['--backend','aarch64-direct']+encoding,'encoding options require --backend native'),
  (build+encoding[:2],'supply both --encoding-manifest and --encoding-manifest-sha256'),
  (modern+encoding,'unrecognized arguments:')]
 for argv,message in cases:
  session=owner.prepare(argv,cli)
  assert session.kind==3 and session.exit_code==2
  first,second=owner.format_result(session)
  errors=io.StringIO()
  _print_parser_message(first,errors);_print_parser_message(second,errors)
  actual=(('exit',2),'',errors.getvalue())
  assert message in actual[2],actual
  # Modern native parsing is bound to the declared native reference grammar.
  # The default public optimization entry has a separate hosted profile scope.
  expected=(parser_outcome(owner,argv,selected=False) if argv[0]=='verify-optimization'
            else entry_outcome(argv))
  assert actual==expected,(argv,actual,expected)
 input_read.assert_not_called();backend.assert_not_called()
print(json.dumps({'control_calls':control.calls,'formatter_calls':formatter.calls,'native_image_loaded':False,'input_or_backend_entered':False}))
'''
        process = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                 capture_output=True, timeout=60)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual(report["control_calls"], 6)
        self.assertEqual(report["formatter_calls"], 10)
        self.assertIs(report["native_image_loaded"], False)
        self.assertIs(report["input_or_backend_entered"], False)


    def test_default_installation_access_errors_never_select_hosted_cli(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-unreadable-") as temporary:
            package = Path(temporary).resolve() / "hepta"
            package.mkdir()
            fake_module = package / "hia_cli_installation.py"
            fake_module.write_text("# inert module-location fixture\n")
            data = package / "_data"
            data.mkdir()
            original_lstat = Path.lstat
            for inaccessible in (data, package / installation.SUBDIRECTORY):
                for error in (PermissionError(13, "inaccessible installation"),
                              OSError(5, "installation metadata I/O failed"),
                              NotADirectoryError(20, "installation parent is not a directory")):
                    def reject(path, *args, **kwargs):
                        if path == inaccessible:
                            raise error
                        return original_lstat(path, *args, **kwargs)
                    with self.subTest(path=str(inaccessible), error=type(error).__name__), \
                         patch.dict(os.environ, environment(), clear=True), \
                         patch.object(installation, "__file__", str(fake_module)), \
                         patch.object(Path, "lstat", new=reject), \
                         patch.object(cli, "_reference_hia_main",
                                      side_effect=AssertionError("hosted fallback entered")) as hosted, \
                         patch("hepta.hia_cli_native.installed_cli",
                               side_effect=AssertionError("native image selected before admission")) as selected:
                        with self.assertRaises(type(error)) as caught:
                            cli.hia_main(["--version"])
                        self.assertIs(caught.exception, error)
                        hosted.assert_not_called()
                        selected.assert_not_called()

    def test_default_installation_dangling_parent_and_selection_are_refusals(self):
        from hepta import hia_cli_installation as installation
        with tempfile.TemporaryDirectory(prefix="hia-cli-dangling-") as temporary:
            root = Path(temporary).resolve()
            package = root / "hepta"
            package.mkdir()
            data = package / "_data"
            data.symlink_to(root / "missing-data", target_is_directory=True)
            with self.assertRaises(ValueError):
                installation._admit_installation(package)
            data.unlink()
            data.mkdir()
            selected = package / installation.SUBDIRECTORY
            selected.symlink_to(root / "missing-installation", target_is_directory=True)
            with self.assertRaises(ValueError):
                installation._admit_installation(package)
            selected.unlink()
            self.assertIsNone(installation._admit_installation(package))

    def test_install_publisher_requires_capabilities_and_closed_create_only_members(self):
        from tools import install_hia_cli_native as author
        with patch.object(os, "supports_dir_fd", set()):
            with self.assertRaisesRegex(ValueError, "directory-relative"):
                author._publication_support()
        author._publication_support()
        with tempfile.TemporaryDirectory(prefix="hia-cli-dirfd-") as temporary:
            root = Path(temporary).resolve()
            destination = root / "installation"
            destination.mkdir()
            member = "bundle/control/manifest.json"
            with author._directory(destination) as descriptor:
                author._write_new(descriptor, member, b"complete inert record\n")
                with self.assertRaises(FileExistsError):
                    author._write_new(descriptor, member, b"replacement forbidden\n")
                for foreign in ("../outside", "/absolute", "bundle/../outside",
                                "bundle/control/unlisted", "installation.json/child"):
                    with self.subTest(path=foreign), self.assertRaises(ValueError):
                        author._write_new(descriptor, foreign, b"must not be written")
            target = destination / member
            self.assertEqual(target.read_bytes(), b"complete inert record\n")
            self.assertEqual(stat.S_IMODE(target.lstat().st_mode), 0o400)
            self.assertEqual(target.lstat().st_nlink, 1)
            self.assertEqual(sorted(p.relative_to(root).as_posix()
                                    for p in root.rglob("*") if p.is_file()),
                             ["installation/bundle/control/manifest.json"])

    def test_install_publisher_refuses_parent_symlink_replacement_before_write(self):
        from tools import install_hia_cli_native as author
        with tempfile.TemporaryDirectory(prefix="hia-cli-parent-race-") as temporary:
            root = Path(temporary).resolve()
            destination, outside = root / "installation", root / "outside"
            destination.mkdir()
            outside.mkdir()
            original_open = os.open
            replaced = []
            def swap(path, flags, *args, **kwargs):
                if path == "control" and kwargs.get("dir_fd") is not None and not replaced:
                    parent = destination / "bundle/control"
                    parent.rename(destination / "bundle/retained-control")
                    parent.symlink_to(outside, target_is_directory=True)
                    replaced.append(True)
                return original_open(path, flags, *args, **kwargs)
            with author._directory(destination) as descriptor:
                with patch.object(os, "open", side_effect=swap):
                    with self.assertRaises(OSError):
                        author._write_new(descriptor, "bundle/control/manifest.json",
                                          b"must not escape through the substituted parent")
            self.assertEqual(replaced, [True])
            self.assertEqual(list(outside.iterdir()), [])
            self.assertEqual(list((destination / "bundle/retained-control").iterdir()), [])

    def test_install_publisher_refuses_package_ancestor_symlink_replacement(self):
        from tools import install_hia_cli_native as author
        with tempfile.TemporaryDirectory(prefix="hia-cli-root-race-") as temporary:
            root = Path(temporary).resolve()
            package, outside = root / "hepta", root / "outside"
            package.mkdir()
            outside.mkdir()
            original_open = os.open
            replaced = []
            def swap(path, flags, *args, **kwargs):
                if path == "hepta" and kwargs.get("dir_fd") is not None and not replaced:
                    package.rename(root / "retained-hepta")
                    package.symlink_to(outside, target_is_directory=True)
                    replaced.append(True)
                return original_open(path, flags, *args, **kwargs)
            with patch.object(os, "open", side_effect=swap):
                with self.assertRaises(OSError):
                    with author._directory(package) as descriptor:
                        author._write_new(descriptor, "installation.json", b"must not escape")
            self.assertEqual(replaced, [True])
            self.assertEqual(list(outside.iterdir()), [])
            self.assertEqual(list((root / "retained-hepta").iterdir()), [])


class CliNativeTests(unittest.TestCase):

    def test_actual_recorded_default_refuses_hosted_build_owners_before_input(self):
        cold = os.environ.get(COLD)
        if cold is None:
            self.skipTest("recorded selection requires the original matching-source cold report")
        from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
        from tools.install_hia_cli_native import install
        case = (self.folder / "installed-default-owner-refusals").resolve()
        case.mkdir(mode=0o700)
        source, wheels, installed = case / "source", case / "wheels", case / "installed"
        source.mkdir(mode=0o700)
        resources = ((tuple("docs/" + name for name in DISCOVERY_FILES) + NATIVE_SOURCE_FILES
                      + SOURCE_BUILD_FILES + COMPILER_BUILD_FILES + SCALAR_LEAF_BUILD_FILES + PUBLICATION_BUILD_FILES)
                     + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES
                     + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES)
        shutil.copytree(ROOT / "hepta", source / "hepta", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in (*resources, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        input_path = case / "unread.hia"
        input_path.write_bytes(b"refusal must precede program input")
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)
        records = []
        report = {"schema": "hepta.hia.recorded-cli-owner-refusals.v1", "status": "HOLD",
                  "source_scope": self.scope, "processes": records,
                  "whole_cli_native": False, "whole_core_native": False, "worker_native": False}

        def command(arguments, label, *, env=None):
            result = subprocess.run(arguments, cwd=case, env=env, capture_output=True, timeout=120)
            (case / (label + ".stdout")).write_bytes(result.stdout)
            (case / (label + ".stderr")).write_bytes(result.stderr)
            records.append({"label": label, "argv": arguments, "returncode": result.returncode,
                            "stdout_sha256": sha256(result.stdout).hexdigest(),
                            "stderr_sha256": sha256(result.stderr).hexdigest()})
            (case / "processes.json").write_text(json.dumps(records, sort_keys=True, indent=2) + "\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result

        child = r'''
import argparse,importlib.abc,importlib.metadata,io,json,os,sys
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
installed=Path(sys.argv[1]).resolve(strict=True)
input_path=Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(installed))
assert not any(key.startswith("HEPTA_HIA_") for key in os.environ)
class NoTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=="tools" or fullname.startswith("tools."):
   raise AssertionError("recorded selection imported authoring tools")
sys.meta_path.insert(0,NoTools())
from hepta import cli
from hepta.hia_cli_native import installed_cli,SELECTOR
from hepta.hia_cli_installation import SUBDIRECTORY
entries=[e for e in importlib.metadata.distribution("hia-core").entry_points
         if e.group=="console_scripts" and e.name=="hia"]
assert len(entries)==1 and entries[0].value=="hepta.cli:hia_main"
entry=entries[0].load()
manifest=installed/"hepta"/SUBDIRECTORY/"bundle/manifest.json"
owner=installed_cli(str(manifest))
native_returns={"control":[],"format":[]}
for name,image in (("control",owner.control),("format",owner.formatter)):
 original=image._entry
 def observed(*args,_name=name,_original=original):
  value=_original(*args)
  native_returns[_name].append(int(value))
  return value
 image._entry=observed
def forbidden(*args,**kwargs):
 raise AssertionError("refused recorded owner performed a hosted, input or build effect")
cli._reference_hia_main=forbidden
argparse.ArgumentParser=forbidden
names=(
 ("hepta.hia_program_tools","read_bounded"),
 ("hepta.hia_core_api","build_core"),
 ("hepta.hia_program_aarch64_direct","build_program_aarch64_direct"),
 ("hepta.hia_program_aarch64_direct","emit_program_aarch64_direct"),
 ("hepta.hia_arm64_scalar","build_macos_arm64_scalar_object"),
 ("hepta.hia_arm64_scalar","emit_macos_arm64_scalar_object"),
 ("hepta.hia_android_arm64_scalar","build_android_arm64_scalar_object"),
 ("hepta.hia_android_arm64_scalar","emit_android_arm64_scalar_object"),
 ("hepta.hia_complete_pipeline_source","_build_core_pipeline_object"),
)
# Resolve real modules before applying sentinels, so no imported alias can
# retain a sentinel after this isolated observation.
targets=[(import_module(module),attribute) for module,attribute in names]
cases=(
 ("aarch64-direct","aarch64-unknown-linux-gnu","E_HIA_PROGRAM_AARCH64_DIRECT",[]),
 ("macos-arm64-scalar-object-hosted","arm64-apple-macos13","E_HIA_MACOS_ARM64_SCALAR",[]),
 ("android-arm64-scalar-object-hosted","aarch64-linux-android","E_HIA_ANDROID_ARM64_SCALAR",[]),
 ("complete-pipeline-source-object","x86_64-unknown-linux-gnu","E_HIA_SELFHOST_PROFILE",
  ["--selfhost-manifest","unread-compiler.json","--selfhost-manifest-sha256","d"*64]),
)
def call(argv):
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):
  try:kind,code="return",entry(argv)
  except SystemExit as error:kind,code="exit",error.code
 return {"kind":kind,"code":code,"stdout":output.getvalue(),"stderr":errors.getvalue()}
rows=[]
input_before=input_path.read_bytes()
with ExitStack() as stack:
 sentinels=[stack.enter_context(patch.object(module,attribute,side_effect=forbidden))
            for module,attribute in targets]
 for backend,target,error_code,tail in cases:
  for invalid in (False,True):
   destination=Path.cwd()/(backend+("-wrong-target" if invalid else "")+".o")
   argv=["build",str(input_path),"-o",str(destination),"--backend",backend,
         "--target",("x86_64-unknown-linux-gnu" if target!="x86_64-unknown-linux-gnu"
                     else "aarch64-unknown-linux-gnu") if invalid else target]+tail
   before=dict(os.environ)
   ordinary=call(argv)
   assert dict(os.environ)==before and SELECTOR not in os.environ
   os.environ[SELECTOR]=str(manifest)
   try:explicit=call(argv)
   finally:del os.environ[SELECTOR]
   assert ordinary==explicit,(backend,invalid,ordinary,explicit)
   assert ordinary["kind"]=="return" and ordinary["code"]==2 and ordinary["stderr"]=="",ordinary
   document=json.loads(ordinary["stdout"])
   assert document["ok"] is False and document["status"]=="error"
   if not invalid:
    diagnostic,=document["diagnostics"]
    assert diagnostic["code"]=="E_DRIVER" and error_code+": " in diagnostic["message"],diagnostic
   assert not destination.exists()
   rows.append({"backend":backend,"target":target,"invalid_target":invalid,
                "argv":argv,"ordinary":ordinary,"explicit":explicit,
                "input_read":False,"output_created":False})
 for sentinel in sentinels:sentinel.assert_not_called()
assert input_path.read_bytes()==input_before and all(native_returns.values())
assert SELECTOR not in os.environ and sys.flags.isolated and sys.flags.no_site and os.environ["PATH"]==""
assert not any(name=="tools" or name.startswith("tools.") for name in sys.modules)
print(json.dumps({"schema":"hepta.hia.recorded-cli-owner-refusals-observation.v1",
 "status":"PASS_RECORDED_OWNER_REFUSALS","console_entry_point":entries[0].value,
 "manifest_environment_present":False,"cases":rows,"native_returns":native_returns,
 "input_sha256":sha256(input_before).hexdigest(),"input_reads":0,"output_creations":0,
 "whole_cli_native":False,"whole_core_native":False,"worker_native":False},sort_keys=True))
'''
        try:
            command([packaging_python, "-B", "-m", "pip", "wheel", "--no-cache-dir", "--no-deps",
                     "--no-index", "--no-build-isolation", "--wheel-dir", str(wheels), str(source)], "wheel-build")
            wheel, = wheels.glob("*.whl")
            command([packaging_python, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-deps",
                     "--no-index", "--target", str(installed), str(wheel)], "wheel-install")
            install(self.manifest.resolve(strict=True), (installed / "hepta").resolve(strict=True),
                    compiler=self.compiler.resolve(strict=True), cold_report=Path(cold).resolve(strict=True))
            script = case / "installed-owner-refusals.py"
            script.write_text(child)
            result = command([sys.executable, "-I", "-S", "-B", str(script), str(installed), str(input_path)],
                             "installed-owner-refusals", env=environment({"PATH": "", "PYTHONPATH": ""}))
            observed = json.loads(result.stdout)
            self.assertEqual(observed["status"], "PASS_RECORDED_OWNER_REFUSALS")
            self.assertEqual(len(observed["cases"]), 8)
            self.assertTrue(all(observed["native_returns"].values()))
            self.assertEqual((observed["input_reads"], observed["output_creations"]), (0, 0))
            report.update(status=observed["status"], observation=observed,
                          wheel_sha256=sha256(wheel.read_bytes()).hexdigest())
            self.observations.append({"test": self.id(), "report": str(case / "report.json"),
                                      "cases": 8, "manifest_environment_present": False})
        except BaseException as error:
            report.update(error_type=type(error).__name__, error=str(error))
            raise
        finally:
            (case / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    def test_actual_installed_default_native_cli_without_manifest_environment(self):
        cold = os.environ.get(COLD)
        if cold is None:
            self.skipTest("ordinary default installation requires the original matching-source cold report")
        from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
        from tests.test_hia_agent_entry import fixture
        from tools.install_hia_cli_native import install
        from hepta.hia_cli_installation import SUBDIRECTORY
        case = (self.folder / "installed-default-native").resolve()
        case.mkdir(mode=0o700)
        source, wheels, installed = case / "source", case / "wheels", case / "installed"
        source.mkdir(mode=0o700)
        resources = ((tuple("docs/" + name for name in DISCOVERY_FILES) + NATIVE_SOURCE_FILES
                      + SOURCE_BUILD_FILES + COMPILER_BUILD_FILES + SCALAR_LEAF_BUILD_FILES + PUBLICATION_BUILD_FILES)
                     + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES
                     + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES)
        shutil.copytree(ROOT / "hepta", source / "hepta", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in (*resources, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        inputs = case / "input.hia"
        inputs.write_text(json.dumps(fixture()))
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)
        records = []
        report = {"schema": "hepta.hia.installed-default-cli-observation.v1", "status": "HOLD",
                  "source_scope": self.scope, "processes": records, "whole_cli_native": False,
                  "whole_core_native": False, "worker_native": False}

        def command(arguments, label, *, env=None):
            result = subprocess.run(arguments, cwd=case, env=env, capture_output=True, timeout=120)
            (case / (label + ".stdout")).write_bytes(result.stdout)
            (case / (label + ".stderr")).write_bytes(result.stderr)
            records.append({"label": label, "argv": arguments, "returncode": result.returncode,
                            "stdout_sha256": sha256(result.stdout).hexdigest(),
                            "stderr_sha256": sha256(result.stderr).hexdigest()})
            (case / "processes.json").write_text(json.dumps(records, sort_keys=True, indent=2) + "\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result

        child = r'''
import argparse,importlib.abc,importlib.metadata,io,json,os,sys
from contextlib import redirect_stdout,redirect_stderr
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1]).resolve(strict=True)
input_path=Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(installed))
assert not any(key.startswith("HEPTA_HIA_") for key in os.environ)
forbidden_entries={"tools":[],"hosted_cli":[],"retained_parser":[]}
class NoTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=="tools" or fullname.startswith("tools."):
   forbidden_entries["tools"].append(fullname)
   raise AssertionError("installed default imported authoring tools")
sys.meta_path.insert(0,NoTools())
from hepta import cli
from hepta.hia_cli_native import installed_cli,SELECTOR
from hepta.hia_cli_installation import SUBDIRECTORY,FOREIGN_OWNERS
from hepta import hia_program_tools
def no_hosted(*args,**kwargs):
 forbidden_entries["hosted_cli"].append(True)
 raise AssertionError("default installation fell back to hosted CLI")
def no_parser(*args,**kwargs):
 forbidden_entries["retained_parser"].append(True)
 raise AssertionError("retained parser entered")
cli._reference_hia_main=no_hosted
argparse.ArgumentParser=no_parser
entries=[e for e in importlib.metadata.distribution("hia-core").entry_points
         if e.group=="console_scripts" and e.name=="hia"]
assert len(entries)==1 and entries[0].value=="hepta.cli:hia_main"
entry=entries[0].load()
root=installed/"hepta"/SUBDIRECTORY
marker=root/"installation.json"
manifest=root/"bundle/manifest.json"
marker_raw=marker.read_bytes()
record=json.loads(marker_raw)
assert record["selected_owner"]=="native-cli-control-format"
assert record["retained_foreign_owners"]==FOREIGN_OWNERS
assert not any(record[k] for k in ("whole_cli_native","whole_core_native","worker_native"))
owner=installed_cli(str(manifest))
native_returns={"control":[],"format":[]}
for name,image in (("control",owner.control),("format",owner.formatter)):
 original=image._entry
 def observed(*args,_name=name,_original=original):
  result=_original(*args)
  native_returns[_name].append(int(result))
  return result
 image._entry=observed
reads=[]
original_read=hia_program_tools.read_bounded
def read(*args,**kwargs):
 reads.append(str(args[0]))
 return original_read(*args,**kwargs)
hia_program_tools.read_bounded=read
calls=[]
def call(argv):
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):
  try:kind,code="return",entry(argv)
  except SystemExit as error:kind,code="exit",error.code
 result={"argv":argv,"kind":kind,"code":code,"stdout":output.getvalue(),"stderr":errors.getvalue()}
 calls.append(result)
 return result
for argv in (["--version"],["--help"],["verify",str(input_path)],["capabilities"],["verify"]):
 before=dict(os.environ)
 ordinary=call(argv)
 assert dict(os.environ)==before and SELECTOR not in os.environ
 os.environ[SELECTOR]=str(manifest)
 try:explicit=call(argv)
 finally:del os.environ[SELECTOR]
 assert ordinary==explicit,(ordinary,explicit)
assert calls[0]["code"]==0 and calls[0]["stdout"]=="hia "+cli.__version__+"\n"
assert calls[4]["code"]==0 and json.loads(calls[4]["stdout"])["status"]=="standalone_core_checked"
assert calls[6]["code"]==0 and json.loads(calls[6]["stdout"])["schema"]=="hepta.hia.agent-entry.v1"
assert calls[8]["code"]==2 and "required: input" in calls[8]["stderr"]
before_reads=list(reads)
for argv in (["source-map","unread.json"],["module-source-map","unread.json"],
             ["migrate","unread.json"],["build","unread.json","-o","unwritten.o","--backend","current-module"]):
 result=call(argv)
 assert result["kind"]=="exit" and result["code"]==2 and result["stdout"]=="",result
assert reads==before_reads and not Path("unwritten.o").exists()
refusals=[]
def refuse(label,expected):
 counts={name:len(values) for name,values in native_returns.items()}
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):
  try:entry(["verify",str(input_path)])
  except expected as error:refusals.append({"case":label,"type":type(error).__name__})
  else:raise AssertionError("bad default installation accepted: "+label)
 assert output.getvalue()==errors.getvalue()==""
 assert counts=={name:len(values) for name,values in native_returns.items()}
 assert reads==before_reads
marker.chmod(0o600)
try:
 marker.write_bytes(b"{}")
 refuse("bad-record",ValueError)
 os.environ[SELECTOR]=str(manifest)
 try:assert call(["--version"])["code"]==0
 finally:del os.environ[SELECTOR]
finally:marker.write_bytes(marker_raw);marker.chmod(0o400)
held=marker.with_name("installation.held")
marker.rename(held)
try:refuse("missing-record",FileNotFoundError)
finally:held.rename(marker)
for path in (installed/"hepta/hia_cli_installation.py",root/"bundle/control/cli-control.image.bin"):
 raw=path.read_bytes();mode=path.stat().st_mode&0o777
 path.chmod(0o600)
 try:path.write_bytes(raw+b"changed");refuse("changed-"+path.name,ValueError)
 finally:path.write_bytes(raw);path.chmod(mode)
assert call(["--version"])["code"]==0
assert all(native_returns.values()) and not any(forbidden_entries.values())
assert not any(name=="tools" or name.startswith("tools.") for name in sys.modules)
assert SELECTOR not in os.environ and sys.flags.isolated and sys.flags.no_site and os.environ["PATH"]==""
print(json.dumps({"schema":"hepta.hia.installed-default-cli-execution.v1","status":"PASS_DEFAULT_NATIVE_CONTROL_FORMAT",
 "console_entry_point":entries[0].value,"manifest_environment_present":False,"native_returns":native_returns,
 "installed_reader_sha256":sha256((installed/"hepta/hia_cli_installation.py").read_bytes()).hexdigest(),
 "record_sha256":sha256(marker_raw).hexdigest(),"calls":calls,"refusals":refusals,
 "program_reads":reads,"forbidden_entries":forbidden_entries,"retained_foreign_owners":FOREIGN_OWNERS,
 "whole_cli_native":False,"whole_core_native":False,"worker_native":False},sort_keys=True))
'''
        try:
            command([packaging_python, "-B", "-m", "pip", "wheel", "--no-cache-dir", "--no-deps",
                     "--no-index", "--no-build-isolation", "--wheel-dir", str(wheels), str(source)], "wheel-build")
            wheel, = wheels.glob("*.whl")
            with zipfile.ZipFile(wheel) as archive:
                self.assertEqual(archive.read("hepta/hia_cli_installation.py"),
                                 (ROOT / "hepta/hia_cli_installation.py").read_bytes())
                self.assertFalse(any(name.startswith(("tools/", "examples/")) for name in archive.namelist()))
            command([packaging_python, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-deps",
                     "--no-index", "--target", str(installed), str(wheel)], "wheel-install")
            marker = install(self.manifest.resolve(strict=True), (installed / "hepta").resolve(strict=True),
                             compiler=self.compiler.resolve(strict=True), cold_report=Path(cold).resolve(strict=True))
            self.assertEqual(marker, installed / "hepta" / SUBDIRECTORY / "installation.json")
            self.assertEqual(json.loads(marker.read_bytes())["selected_owner"], "native-cli-control-format")
            script = case / "installed-default.py"
            script.write_text(child)
            result = command([sys.executable, "-I", "-S", "-B", str(script), str(installed), str(inputs)],
                             "installed-execution", env=environment({"PATH": "", "PYTHONPATH": ""}))
            observed = json.loads(result.stdout)
            (case / "installed-execution.json").write_text(json.dumps(observed, sort_keys=True, indent=2) + "\n")
            self.assertEqual(observed["status"], "PASS_DEFAULT_NATIVE_CONTROL_FORMAT")
            self.assertFalse(observed["manifest_environment_present"])
            self.assertTrue(all(observed["native_returns"].values()))
            self.assertEqual(len(observed["refusals"]), 4)
            self.assertFalse(any(observed["forbidden_entries"].values()))
            self.assertEqual(observed["installed_reader_sha256"], sha256((ROOT / "hepta/hia_cli_installation.py").read_bytes()).hexdigest())
            self.assertFalse(observed["whole_cli_native"] or observed["whole_core_native"] or observed["worker_native"])
            report.update(status=observed["status"], observation=observed,
                          wheel_sha256=sha256(wheel.read_bytes()).hexdigest())
            self.observations.append({"test": self.id(), "report": str(case / "report.json"),
                                      "native_returns": observed["native_returns"], "manifest_environment_present": False})
        except BaseException as error:
            report.update(error_type=type(error).__name__, error=str(error))
            raise
        finally:
            (case / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    @classmethod
    def setUpClass(cls):
        cold, development = os.environ.get(COLD), os.environ.get(DEVELOPMENT)
        selected, selected_sha = os.environ.get(SOURCE_BUILDER), os.environ.get(SOURCE_BUILDER_SHA)
        if (selected is None) != (selected_sha is None) or (selected is not None and not cold):
            raise AssertionError("source-builder selection requires both manifest/SHA and the original cold report")
        cls.source_builder = selected
        cls.source_builder_sha = selected_sha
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
            outer = json.loads(Path(cold).read_bytes())
            nested = json.loads(Path(outer["nested_report"]).read_bytes())
            cls.compiler = Path(nested["generations"][-1]["produced_image"])
            if selected is None:
                cls.manifest = build(cls.folder / "qualified", cls.compiler, Path(cold))
                cls.scope = "MATCHING_SOURCE_COLD_BUILD"
            else:
                # This is the real batch, not a synthetic native receipt.
                with patch("tools.build_hia_cli_native.compile_stage",
                           side_effect=AssertionError("Python compiler child fallback entered")):
                    cls.manifest = build(cls.folder / "qualified", cls.compiler, Path(cold),
                                         source_builder_manifest=selected,
                                         source_builder_manifest_sha256=selected_sha)
                cls.scope = "MATCHING_SOURCE_COLD_NATIVE_SOURCE_BUILDER"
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

    def test_actual_source_builder_pair_keeps_original_companion_images(self):
        if self.source_builder is None:
            self.assertFalse((self.manifest.parent / "native-source-builder").exists())
            return
        from tools.build_hia_cli_native import build
        reference = build(self.folder / "ordinary-compiler-pair", self.compiler, Path(os.environ[COLD]))
        compared = ["manifest.json"]
        for name in ("control", "format"):
            compared.extend((name + "/manifest.json", name + "/cli-" + name + ".image.bin"))
        for name in compared:
            self.assertEqual((self.manifest.parent / name).read_bytes(),
                             (reference.parent / name).read_bytes(), name)
        record = json.loads((self.manifest.parent / "build.json").read_bytes())
        self.assertEqual(record["schema"], "hepta.hia.cli-native-build.v2")
        self.assertEqual(record["python_compiler_children_started"], 0)
        self.assertEqual(record["bootstrap_compile_transport"], "sealed-native-source-cli")
        self.assertIs(record["whole_cli_native"], False)
        batch = json.loads((self.manifest.parent / "native-source-builder/receipt.json").read_bytes())
        self.assertEqual(batch["status"], "COMPILED_BOTH_ORIGINAL_CLI_SOURCES")
        self.assertEqual(batch["returncode"], 0)
        self.assertEqual(batch["wall_limit_seconds"], 20)
        self.assertIs(batch["selected_inputs_unchanged"], True)
        self.observations.append({"test": self.id(), "actual_both_producers_executed": True,
                                  "exact_files_compared": compared, "batch": batch,
                                  "whole_cli_native": False})

    def test_selected_source_builder_pin_failure_has_no_compile_fallback(self):
        if self.source_builder is None:
            return
        from tools.build_hia_cli_native import build
        output = self.folder / "bad-source-builder-pin"
        wrong = ("0" if self.source_builder_sha[0] != "0" else "1") + self.source_builder_sha[1:]
        with patch("tools.build_hia_cli_native.compile_stage",
                   side_effect=AssertionError("Python compiler child fallback entered")), self.assertRaises(ValueError):
            build(output, self.compiler, Path(os.environ[COLD]),
                  source_builder_manifest=self.source_builder,
                  source_builder_manifest_sha256=wrong)
        self.assertFalse(output.exists())

    def assert_parse_same(self, argv, variables=None):
        with patch.dict(os.environ, environment(variables), clear=True):
            expected = parser_outcome(self.owner, argv, selected=False)
            actual = parser_outcome(self.owner, argv, selected=True)
        self.observations.append({"test": self.id(), "argv": argv, "environment": variables,
                                  "expected": expected, "actual": actual})
        self.assertEqual(actual, expected, (argv, variables))
        return actual

    def _assert_selected_build_refused_before_input(self, argv, message):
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
            actual = entry_outcome(argv, self.manifest)
            for control in controls:
                control.assert_not_called()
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
            ['--encoding', 'ambiguous'],
            ['--encoding-manifest', ''],
            ['--encoding-manifest', '/encoding.json'],
            ['--encoding-manifest-sha256', 'a' * 64],
            ['--encoding-manifest', '/encoding.json', '--encoding-manifest-sha256', ''],
            ['--encoding-manifest', '/encoding.json', '--encoding-manifest-sha256', 'z' * 64],
            ['--encoding-manifest=/encoding.json', '--encoding-manifest-sha256=' + 'a' * 64],
            ['--backend', 'aarch64-direct', '--encoding-manifest', '/encoding.json'],
            ['--backend', 'selfhost', '--selfhost-manifest', '/compiler.json',
             '--selfhost-manifest-sha256', 'a' * 64, '--encoding-manifest', '/encoding.json',
             '--encoding-manifest-sha256', 'b' * 64],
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

    def test_explicit_target_parsing_keeps_selected_arm_emission_refused(self):
        from tests.test_hia_arm64_scalar import scalar_document
        from hepta.hia_core_api import BUILD_TARGETS
        source = self.folder / 'target-selection.core.hepta'
        source.write_text(json.dumps(scalar_document()))
        for target in BUILD_TARGETS:
            for tail in (['--target', target], ['--target=' + target], ['--t', target]):
                self.assert_parse_same(['build', str(source), '-o', 'not-published.o'] + tail)
        self.assert_parse_same(['build', str(source), '-o', 'not-published.o',
                                '--target', 'aarch64-unknown-linux-gnu'])
        for target in BUILD_TARGETS[1:]:
            output = self.folder / (target + '-selected-refused.o')
            argv = ['build', str(source), '-o', str(output), '--target', target]
            # A target never chooses another backend. The omitted backend is
            # native/x86-64, so reject this mismatch before any input or helper.
            with self.subTest(target=target), patch.dict(os.environ, environment(), clear=True):
                actual = self._assert_selected_build_refused_before_input(
                    argv, 'the selected backend requires target x86_64-unknown-linux-gnu')
            self.assertFalse(output.exists())
            self.observations.append({'test': self.id(), 'target': target, 'actual': actual,
                                      'selected_native_cli_used': True,
                                      'refusal': 'backend_target_mismatch',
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
            calls.append((program.sha256, output, options))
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


    def test_current_module_backend_and_selector_remain_native_cli_refusals(self):
        from hepta import hia_core_api, hia_program_tools
        prefix = ["build", str(self.folder / "unread-current-module"),
                  "-o", str(self.folder / "unpublished-current-module")]
        for tail in (
                ["--backend", "current-module"],
                ["--backend", "current-module", "--selfhost-manifest", "complete.json",
                 "--selfhost-manifest-sha256", "c" * 64],
                ["--backend", "native", "--module-profile",
                 "module-built-classic-v9-object-development-v1"]):
            with self.subTest(tail=tail), patch.dict(os.environ, environment(), clear=True), \
                    patch.object(hia_core_api, "build_core", side_effect=AssertionError("backend fallback")), \
                    patch.object(hia_program_tools, "read_bounded", side_effect=AssertionError("input read")):
                actual = entry_outcome(prefix + tail, self.manifest)
            self.assertEqual(actual[0], ("exit", 2))
            self.assertEqual(actual[1], "")
        self.assertFalse(Path(prefix[3]).exists())

    def test_all_platform_backend_and_target_choices_match_reference(self):
        self.assertEqual(cli.HIA_BUILD_BACKENDS, (*NATIVE_BUILD_BACKENDS, "current-module"))
        for backend in NATIVE_BUILD_BACKENDS:
            for target in cli.HIA_BUILD_TARGETS:
                argv = ["build", "source.core.hepta", "-o", "output.o",
                        "--backend", backend, "--target", target]
                if backend in cli.PINNED_BUILD_BACKENDS:
                    argv += ["--selfhost-manifest", "compiler.json",
                             "--selfhost-manifest-sha256", "c" * 64]
                with self.subTest(backend=backend, target=target):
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
            ("aarch64-direct", "aarch64-unknown-linux-gnu", 43, "ELF64", 183),
            ("macos-arm64-scalar-object-hosted", "arm64-apple-macos13", 44, "MACHO64", 0x0100000C),
            ("android-arm64-scalar-object-hosted", "aarch64-linux-android", 44, "ELF64", 183),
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
                self.assertEqual(set(entered) & {11, 42, 43, 44}, {command})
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
                    self.assertEqual(actual[0], ("return", 2))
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
            ["catalog", "--schema", "hepta.hia.program.v99"],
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
        cases += [["catalog", "--schema", schema] for schema in PRIMITIVE_PROFILES]
        default = self.assert_parse_same(["catalog"])
        self.assertEqual(default[0][0], "namespace")
        self.assertEqual(default[0][1]["schema"], LATEST_CORE_SCHEMA)
        cases += [[action, option] for action in cli.HIA_AGENT_ACTIONS for option in ("-h", "--help", "--he")]
        for argv in cases:
            with self.subTest(argv=argv):
                self.assert_parse_same(argv)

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
        cases += [["catalog", "--schema", schema] for schema in PRIMITIVE_PROFILES]
        # Exercise both explicit input formats through every ordinary native action.
        cases += [["program.hepta" if item in {"program.core.hepta", "雪.hia"} else item
                   for item in argv] for argv in cases
                  if any(item in {"program.core.hepta", "雪.hia"} for item in argv)]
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
        # Run the complete original module. Its original eight CLI tests use
        # the selected native fifteen-action entry; the two migration classes
        # exercise the explicitly hosted entry and its own refusal controls.
        script = r'''
import json,os,subprocess,sys,unittest
from pathlib import Path
from tests import test_hia_agent_entry as original
manifest,report_path=sys.argv[1:3]
actual_run=subprocess.run
injected=[];hosted=[];active=None;executed=[]
native_guard="""import argparse
from hepta import cli
def reject(*args,**kwargs):raise AssertionError('retained ordinary CLI/parser entered')
cli._reference_hia_main=reject
argparse.ArgumentParser=reject
"""
hosted_guard="""import os as _hosted_os
from hepta import cli as _hosted_cli
from hepta.hia_cli_native import SELECTOR as _hosted_selector
from hepta.hia_core_upgrade import migration_declaration as _hosted_declaration
assert _hosted_selector not in _hosted_os.environ
_hosted_reference=_hosted_cli._reference_hia_main
_hosted_migration=_hosted_cli._migration_main
_hosted_entry=_hosted_cli.hia_main
_hosted_calls=[]
def _observed_hosted_reference(*args,**kwargs):
 _hosted_calls.append('reference')
 return _hosted_reference(*args,**kwargs)
def _observed_hosted_migration(*args,**kwargs):
 _hosted_calls.append('migration')
 return _hosted_migration(*args,**kwargs)
def _observed_hosted_entry(argv):
 assert type(argv) is list
 action=_hosted_declaration()['entrypoints']['cli']['action']
 expected='migration' if argv and argv[0]==action else 'reference'
 try:return _hosted_entry(argv)
 finally:assert _hosted_calls==[expected], ('ordinary hosted dispatch differs',expected,_hosted_calls)
_hosted_cli._reference_hia_main=_observed_hosted_reference
_hosted_cli._migration_main=_observed_hosted_migration
_hosted_cli.hia_main=_observed_hosted_entry
"""
hosted_classes=(original.ExplicitMigrationEntryTests,original.MigrationSourceSpanTests)
def run(argv,*args,**kwargs):
 if type(argv) is list and len(argv)>3 and argv[:3]==[sys.executable,'-B','-c'] and argv[3]==original.CHILD:
  assert active is not None, 'CLI child outside an original test'
  argv=list(argv);env=dict(kwargs['env'])
  record={'test_id':active.id(),'argv':json.loads(argv[4])}
  if type(active) is original.AgentEntryTests:
   argv[3]=native_guard+argv[3]
   env['HEPTA_HIA_CLI_MANIFEST']=manifest
   injected.append(record)
  else:
   assert type(active) in hosted_classes, 'undeclared entry class'
   assert 'HEPTA_HIA_CLI_MANIFEST' not in env
   argv[3]=hosted_guard+argv[3]
   hosted.append(record)
  kwargs['env']=env
 return actual_run(argv,*args,**kwargs)
subprocess.run=run
def flatten(value):
 for member in value:
  if isinstance(member,unittest.TestSuite):yield from flatten(member)
  else:yield member
loader=unittest.defaultTestLoader
suite=loader.loadTestsFromModule(original)
loaded=[case.id() for case in flatten(suite)]
native_ids=[case.id() for case in flatten(loader.loadTestsFromTestCase(original.AgentEntryTests))]
hosted_ids=[case.id() for cls in hosted_classes for case in flatten(loader.loadTestsFromTestCase(cls))]
assert loaded==native_ids+hosted_ids, 'complete original class inventory changed'
class Result(unittest.TextTestResult):
 def startTest(self,test):
  global active
  assert active is None
  active=test;executed.append(test.id());super().startTest(test)
 def stopTest(self,test):
  global active
  try:super().stopTest(test)
  finally:active=None
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
anomalies={'failures':[(t.id(),s) for t,s in result.failures],'errors':[(t.id(),s) for t,s in result.errors],'skipped':[(t.id(),s) for t,s in result.skipped],'expected_failures':[(t.id(),s) for t,s in result.expectedFailures],'unexpected_successes':[t.id() for t in result.unexpectedSuccesses]}
native_children={row['test_id'] for row in injected}
hosted_children={row['test_id'] for row in hosted}
passed=bool(loaded) and len(set(loaded))==len(loaded) and loaded==executed and result.testsRun==len(loaded) and native_children==set(native_ids) and bool(hosted_children) and hosted_children<=set(hosted_ids) and not any(anomalies.values())
report={'schema':'hia.cli.original-agent-entry-native-selection.v1','status':'PASS' if passed else 'FAIL','loaded_test_ids':loaded,'executed_test_ids':executed,'tests_run':result.testsRun,'native_test_ids':native_ids,'hosted_test_ids':hosted_ids,'selected_child_argv':[row['argv'] for row in injected],'selected_children':injected,'hosted_children':hosted,'hosted_reference_entry_checked':True,**anomalies}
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
        self.assertEqual(report["native_test_ids"] + report["hosted_test_ids"],
                         report["loaded_test_ids"])
        self.assertTrue(report["hosted_reference_entry_checked"])
        self.assertFalse(any(report[key] for key in
                             ("failures", "errors", "skipped", "expected_failures", "unexpected_successes")))

        # A valid native selection still rejects the hosted-only operation.
        # Neither migration nor source-map requests may enter an adapter or
        # publish an output by falling back to the retained hosted parser.
        from hepta import hia_core_api, hia_core_upgrade
        targets = [(hia_core_api, "migrate_core")] + [
            (hia_core_upgrade, name) for name in
            ("migrate_program", "upgrade_core_to_v6", "upgrade_core_to_v7",
             "import_legacy_composite_v2")]
        self.assertEqual(len(cli.HIA_AGENT_ACTIONS), 15)
        self.assertNotIn("migrate", cli.HIA_AGENT_ACTIONS)
        for source_map in (False, True):
            destination = output / ("unpublished-map.json" if source_map else "unpublished.json")
            argv = ["migrate", str(output / "unread-source.json"),
                    "--adapter", "upgrade_core_to_v7",
                    "--target-core-schema", "hepta.hia.program.v7",
                    "--output", str(destination)]
            if source_map:
                argv.append("--source-map")
            with self.subTest(source_map=source_map), ExitStack() as stack:
                stack.enter_context(patch.dict(os.environ, environment(), clear=True))
                controls = [stack.enter_context(patch.object(module, name,
                    side_effect=AssertionError("selected native migration entered " + name)))
                    for module, name in targets]
                result = entry_outcome(argv, self.manifest)
                for control in controls:
                    control.assert_not_called()
            self.assertEqual(result[0], ("exit", 2), result)
            self.assertEqual(result[1], "")
            self.assertIn("invalid choice: 'migrate'", result[2])
            self.assertFalse(destination.exists())
            self.observations.append({"test": self.id(), "argv": argv, "actual": result,
                                      "selected_native_cli_used": True,
                                      "migration_adapter_calls": 0, "fallback_used": False})


    def test_actual_installed_wheel_without_retained_cli_or_checkout_resources(self):
        from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
        from tests.test_hia_agent_entry import fixture
        case = self.folder / "installed-control"
        case.mkdir(mode=0o700)
        source, wheels, installed = case / "source", case / "wheels", case / "installed"
        source.mkdir(mode=0o700)
        resources = ((tuple("docs/" + name for name in DISCOVERY_FILES) + NATIVE_SOURCE_FILES
                     + SOURCE_BUILD_FILES + COMPILER_BUILD_FILES + SCALAR_LEAF_BUILD_FILES + PUBLICATION_BUILD_FILES) + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES)
        required = {
            "control": "examples/hia_bootstrap/cli_control.hepta",
            "format": "examples/hia_bootstrap/cli_format.hepta",
        }
        for name in required.values():
            self.assertIn(name, NATIVE_SOURCE_FILES)
        shutil.copytree(ROOT / "hepta", source / "hepta", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in (*resources, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        bundle = case / "bundle"
        shutil.copytree(self.manifest.parent, bundle)
        manifest = bundle / self.manifest.name
        inputs = case / "input.hia"
        inputs.write_text(json.dumps(fixture()))
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)
        records = []
        source_hashes = {name: sha256(path.read_bytes()).hexdigest() for name, path in SOURCES.items()}
        report = {
            "schema": "hepta.hia.cli-installed-control.v1", "status": "HOLD", "scope": self.scope,
            "whole_native_delivery_qualified": False, "source_sha256_before": source_hashes,
            "packaging_uses_declared_resources_only": True, "processes": records,
            "original_manifest": str(self.manifest), "manifest": str(manifest),
        }

        def command(arguments, label, *, env=None):
            result = subprocess.run(arguments, cwd=case, env=env, capture_output=True, timeout=120)
            (case / (label + ".stdout")).write_bytes(result.stdout)
            (case / (label + ".stderr")).write_bytes(result.stderr)
            records.append({"label": label, "argv": arguments, "returncode": result.returncode,
                            "stdout_sha256": sha256(result.stdout).hexdigest(),
                            "stderr_sha256": sha256(result.stderr).hexdigest()})
            (case / "processes.json").write_text(json.dumps(records, sort_keys=True, indent=2) + "\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result

        child = r'''
import argparse,importlib.abc,importlib.metadata,io,json,os,sys
from contextlib import redirect_stdout,redirect_stderr
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1]).resolve(strict=True)
manifest=Path(sys.argv[2]).resolve(strict=True)
input_path=Path(sys.argv[3]).resolve(strict=True)
sys.path.insert(0,str(installed))
forbidden_entries={"tools":[],"retained_cli":[],"retained_parser":[]}
class NoTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=="tools" or fullname.startswith("tools."):
   forbidden_entries["tools"].append(fullname)
   raise AssertionError("installed native CLI imported authoring tools")
sys.meta_path.insert(0,NoTools())
from hepta import cli
from hepta.hia_cli_native import SOURCES,SELECTOR,installed_cli
def forbidden_cli(*args,**kwargs):
 forbidden_entries["retained_cli"].append(True)
 raise AssertionError("retained CLI body entered")
def forbidden_parser(*args,**kwargs):
 forbidden_entries["retained_parser"].append(True)
 raise AssertionError("retained argparse entered")
cli._reference_hia_main=forbidden_cli
argparse.ArgumentParser=forbidden_parser
entries=[e for e in importlib.metadata.distribution("hia-core").entry_points
         if e.group=="console_scripts" and e.name=="hia"]
assert len(entries)==1 and entries[0].value=="hepta.cli:hia_main"
entry=entries[0].load()
assert entry is cli.hia_main
os.environ[SELECTOR]=str(manifest)
source_bytes={}
for name,path in SOURCES.items():
 assert path.resolve(strict=True)==installed/"hepta/_data/examples/hia_bootstrap"/("cli_"+name+".hepta")
 source_bytes[name]=path.read_bytes()
owner=installed_cli(str(manifest))
native_returns={"control":[],"format":[]}
for name,image in (("control",owner.control),("format",owner.formatter)):
 original=image._entry
 def record(*args,_name=name,_original=original):
  result=_original(*args)
  native_returns[_name].append(int(result))
  return result
 image._entry=record
calls=[]
def call(argv):
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):
  try:kind,code="return",entry(argv)
  except SystemExit as error:kind,code="exit",error.code
 value={"argv":argv,"kind":kind,"code":code,"stdout":output.getvalue(),"stderr":errors.getvalue()}
 calls.append(value)
 return value
version=call(["--version"])
assert version["kind"]=="exit" and version["code"]==0 and version["stdout"]=="hia "+cli.__version__+"\n" and version["stderr"]==""
help_result=call(["--help"])
assert help_result["code"]==0 and help_result["stderr"]=="" and all(name in help_result["stdout"] for name in cli.HIA_AGENT_ACTIONS)
verified=call(["verify",str(input_path)])
assert verified["kind"]=="return" and verified["code"]==0 and json.loads(verified["stdout"])["status"]=="standalone_core_checked"
capabilities=call(["capabilities"])
assert capabilities["kind"]=="return" and capabilities["code"]==0 and json.loads(capabilities["stdout"])["schema"]=="hepta.hia.agent-entry.v1"
bad=call(["verify"])
assert bad["kind"]=="exit" and bad["code"]==2 and "required: input" in bad["stderr"] and bad["stdout"]==""
missing=call(["verify",str(input_path.with_suffix(".missing"))])
assert missing["kind"]=="return" and missing["code"]==2 and json.loads(missing["stdout"])["diagnostics"][0]["code"]=="E_DRIVER"
refusals=[]
def refuse(label,expected):
 before={name:len(values) for name,values in native_returns.items()}
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):
  try:entry(["--version"])
  except expected as error:refusals.append({"case":label,"type":type(error).__name__,"message":str(error)})
  else:raise AssertionError("selected invalid installation or bundle was accepted: "+label)
 assert output.getvalue()==errors.getvalue()==""
 assert before=={name:len(values) for name,values in native_returns.items()}
for name,path in SOURCES.items():
 original=source_bytes[name]
 path.write_bytes(original+b"\n")
 try:refuse("changed-installed-"+name,ValueError)
 finally:path.write_bytes(original)
 held=path.with_suffix(path.suffix+".held")
 path.rename(held)
 try:refuse("missing-installed-"+name,FileNotFoundError)
 finally:held.rename(path)
 restored=call(["--version"])
 assert restored["code"]==0
bundle_original=manifest.read_bytes()
metadata=json.loads(bundle_original)
for label,change in (("bundle-schema",{"schema":"unrecognized"}),
                     ("bundle-child-traversal",{"control_manifest":"../outside.json"}),
                     ("bundle-child-hash",{"control_manifest_sha256":"0"*64})):
 manifest.write_text(json.dumps({**metadata,**change}))
 try:refuse(label,ValueError)
 finally:manifest.write_bytes(bundle_original)
os.environ[SELECTOR]=str(manifest.with_suffix(".missing"))
try:refuse("missing-selected-bundle",FileNotFoundError)
finally:os.environ[SELECTOR]=str(manifest)
os.environ[SELECTOR]=""
try:refuse("empty-selected-bundle",OSError)
finally:os.environ[SELECTOR]=str(manifest)
assert all(path.read_bytes()==source_bytes[name] for name,path in SOURCES.items())
assert manifest.read_bytes()==bundle_original
assert all(native_returns.values()) and not any(forbidden_entries.values())
assert not any(name=="tools" or name.startswith("tools.") for name in sys.modules)
assert sys.flags.isolated and sys.flags.no_site and os.environ["PATH"]==""
print(json.dumps({"schema":"hepta.hia.cli-installed-execution.v1",
 "status":"PASS_INSTALLED_NATIVE_CLI_CONTROL","python":sys.version,
 "installed_source_paths":{name:str(path) for name,path in SOURCES.items()},
 "source_sha256":{name:sha256(raw).hexdigest() for name,raw in source_bytes.items()},
 "bundle_sha256":sha256(bundle_original).hexdigest(),"native_returns":native_returns,
 "console_entry_point":entries[0].value,"isolated_without_site":True,"empty_PATH":True,
 "forbidden_entries":forbidden_entries,"calls":calls,"refusals":refusals,
 "sources_and_bundle_restored":True,"whole_native_delivery_qualified":False},sort_keys=True))
'''
        try:
            command([packaging_python, "-B", "-m", "pip", "wheel", "--no-cache-dir", "--no-deps",
                     "--no-index", "--no-build-isolation", "--wheel-dir", str(wheels), str(source)], "wheel-build")
            wheel, = wheels.glob("*.whl")
            with zipfile.ZipFile(wheel) as archive:
                members = archive.namelist()
                for name, resource in required.items():
                    self.assertEqual(archive.read("hepta/_data/" + resource), SOURCES[name].read_bytes())
                self.assertFalse(any(name.startswith(("tools/", "examples/")) for name in members))
            command([packaging_python, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-deps",
                     "--no-index", "--target", str(installed), str(wheel)], "wheel-install")
            script = case / "installed-control.py"
            script.write_text(child)
            env = environment({"PATH": "", "PYTHONPATH": ""})
            result = command([sys.executable, "-I", "-S", "-B", str(script), str(installed),
                              str(manifest), str(inputs)], "installed-execution", env=env)
            observed = json.loads(result.stdout)
            (case / "installed-execution.json").write_text(json.dumps(observed, sort_keys=True, indent=2) + "\n")
            self.assertEqual(observed["schema"], "hepta.hia.cli-installed-execution.v1")
            self.assertEqual(observed["status"], "PASS_INSTALLED_NATIVE_CLI_CONTROL")
            self.assertEqual(observed["source_sha256"], source_hashes)
            self.assertEqual(len(observed["refusals"]), 9)
            self.assertTrue(observed["isolated_without_site"])
            self.assertTrue(observed["empty_PATH"])
            self.assertTrue(all(observed["native_returns"].values()))
            self.assertFalse(any(observed["forbidden_entries"].values()))
            report.update(status="PASS_INSTALLED_NATIVE_CLI_CONTROL",
                          wheel={"path": str(wheel), "bytes": wheel.stat().st_size,
                                 "sha256": sha256(wheel.read_bytes()).hexdigest()},
                          installed_execution=observed)
            self.observations.append({"test": self.id(), "installed_report": str(case / "report.json"),
                                      "native_returns": observed["native_returns"],
                                      "refusal_cases": [row["case"] for row in observed["refusals"]]})
        except BaseException as error:
            report.update(error_type=type(error).__name__, error=str(error))
            raise
        finally:
            report["source_sha256_after"] = {name: sha256(path.read_bytes()).hexdigest()
                                             for name, path in SOURCES.items()}
            report["original_sources_preserved"] = report["source_sha256_after"] == source_hashes
            if not report["original_sources_preserved"]:
                report["status"] = "HOLD"
            (case / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        self.assertTrue(report["original_sources_preserved"])


    def test_merged_encoder_options_preserve_modern_fields_and_plan_error_precedence(self):
        prefix = ["build", str(self.folder / "merged-unread.core.hepta"),
                  "-o", str(self.folder / "merged-unpublished.o")]
        encoding = ["--encoding-manifest", "雪 encoding.json",
                    "--encoding-manifest-sha256", "a" * 64]
        result = self.assert_parse_same(prefix + encoding)
        self.assertEqual(result[0][0], "namespace")
        self.assertEqual(result[0][1]["encoding_manifest"], "雪 encoding.json")
        self.assertEqual(result[0][1]["encoding_manifest_sha256"], "a" * 64)
        self.assertIsNone(result[0][1]["machine_plan"])
        self.assertNotIn("candidate", result[0][1])
        for tail, message in (
                (["--machine-plan", "plan.json"] + encoding,
                 "--machine-plan requires the explicit hosted --backend aarch64-direct"),
                (["--backend", "aarch64-direct"] + encoding,
                 "encoding options require --backend native"),
                (encoding[:2],
                 "supply both --encoding-manifest and --encoding-manifest-sha256")):
            with self.subTest(tail=tail), patch.dict(os.environ, environment(), clear=True):
                expected = entry_outcome(prefix + tail)
                actual = entry_outcome(prefix + tail, self.manifest)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0], ("exit", 2))
            self.assertEqual(actual[1], "")
            self.assertIn(message, actual[2])
        self.assertFalse(Path(prefix[3]).exists())


    def test_machine_plan_namespace_and_option_forms_match_reference(self):
        prefix = ["build", "source.core.hepta", "-o", "output.o",
                  "--backend", "aarch64-direct",
                  "--target", "aarch64-unknown-linux-gnu"]
        for tail, expected in (
                ([], None),
                (["--machine-plan", "plan.json"], "plan.json"),
                (["--machine-plan=plan.json"], "plan.json"),
                (["--machine", "plan.json"], "plan.json"),
                (["--machine-plan", ""], ""),
                (["--machine-plan", "雪 plan.json"], "雪 plan.json"),
                (["--machine-plan", "first", "--machine-plan=second"], "second")):
            with self.subTest(tail=tail):
                result = self.assert_parse_same(prefix + tail)
                self.assertEqual(result[0][0], "namespace")
                self.assertEqual(result[0][1]["machine_plan"], expected)
        for tail in (["--machine-plan"], ["--machine-plan", "--"],
                     ["--machine-plan", "--help"], ["--machine-plan=x", "--help"]):
            with self.subTest(error_or_help=tail):
                self.assert_parse_same(prefix + tail)

    def test_machine_plan_wrong_backend_keeps_reference_error_precedence(self):
        prefix = ["build", str(self.folder / "machine-plan-unread-source"),
                  "-o", str(self.folder / "machine-plan-unpublished")]
        for backend in NATIVE_BUILD_BACKENDS:
            if backend == "aarch64-direct":
                continue
            for plan in ("plan.json", ""):
                argv = prefix + ["--backend", backend, "--machine-plan", plan]
                if backend in cli.PINNED_BUILD_BACKENDS:
                    argv += ["--selfhost-manifest", "compiler.json",
                             "--selfhost-manifest-sha256", "c" * 64]
                with self.subTest(backend=backend, plan=plan), \
                        patch.dict(os.environ, environment(), clear=True):
                    expected = entry_outcome(argv)
                    actual = entry_outcome(argv, self.manifest)
                self.assertEqual(actual, expected)
                self.assertEqual(actual[0], ("exit", 2))
                self.assertIn("--machine-plan requires the explicit hosted --backend aarch64-direct",
                              actual[2])
                self.assertEqual(actual[1], "")
        self.assertFalse(Path(prefix[3]).exists())

    def test_machine_plan_selected_cli_refuses_before_input_and_backend(self):
        from hepta import hia_program_tools
        from hepta.hia_core_api import build_profiles
        declaration = build_profiles()["aarch64-direct"]["machine_plan"]
        self.assertEqual(declaration["cli_owner"], "hosted-python")
        self.assertFalse(declaration["native_cli_supported"])
        self.assertFalse(declaration["native_cli_fallback"])
        for plan in ("unread-plan.json", "", "雪 plan.json"):
            destination = self.folder / ("machine-plan-refused-" + str(len(plan)) + ".o")
            argv = ["build", str(self.folder / "machine-plan-unread.core"),
                    "-o", str(destination), "--backend", "aarch64-direct",
                    "--target", "aarch64-unknown-linux-gnu", "--machine-plan", plan]
            with self.subTest(plan=plan), \
                    patch.dict(os.environ, environment(), clear=True), \
                    patch.object(hia_program_tools, "decode_json",
                                 side_effect=AssertionError("native plan decoded")) as decode:
                actual = self._assert_selected_build_refused_before_input(
                    argv, "--machine-plan requires the explicit hosted CLI without a native CLI selection")
                decode.assert_not_called()
            self.assertFalse(destination.exists())
            self.observations.append({"test": self.id(), "argv": argv, "actual": actual,
                                      "plan_read": False, "input_read": False,
                                      "backend_called": False, "fallback_used": False})



    def test_modern_native_actual_installed_wheel_preserves_foreign_checker_boundary(self):
        from hepta.hia_agent_contract import (
            DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES,
            SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, BACKEND_BUILD_FILES,
            EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES,
            EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES,
        )
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import affine
        case = self.folder / "installed-modern-control"
        case.mkdir(mode=0o700)
        source, wheels, installed = case / "source", case / "wheels", case / "installed"
        source.mkdir(mode=0o700)
        resources = (tuple("docs/" + name for name in DISCOVERY_FILES) + NATIVE_SOURCE_FILES
            + SOURCE_BUILD_FILES + COMPILER_BUILD_FILES + SCALAR_LEAF_BUILD_FILES
            + PUBLICATION_BUILD_FILES + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES
            + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES
            + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES
            + OBJECT_VALIDATION_FILES)
        shutil.copytree(ROOT / "hepta", source / "hepta",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in (*resources, "setup.py", "pyproject.toml", "MANIFEST.in"):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        bundle = case / "bundle"
        shutil.copytree(self.manifest.parent, bundle)
        manifest = bundle / self.manifest.name
        cases = []
        for version in (8, 9):
            before = affine(version)
            candidate, _ = fold_constants(before)
            paths = []
            for name, value in (("before", before), ("candidate", candidate.as_dict())):
                path = case / ("%s-v%d.json" % (name, version))
                path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
                paths.append(str(path))
            cases.append({"version": version, "before": paths[0],
                          "candidate": paths[1], "profile": SCALAR_CFG_PROFILE})
        subjects = case / "subjects.json"
        subjects.write_text(json.dumps(cases, sort_keys=True), encoding="utf-8")
        records = []
        packaging_python = os.environ.get("HEPTA_HIA_TEST_PACKAGING_PYTHON", sys.executable)

        def command(arguments, label, *, env=None):
            result = subprocess.run(arguments, cwd=case, env=env,
                                    capture_output=True, timeout=120)
            (case / (label + ".stdout")).write_bytes(result.stdout)
            (case / (label + ".stderr")).write_bytes(result.stderr)
            records.append({"label": label, "argv": arguments,
                "returncode": result.returncode,
                "stdout_sha256": sha256(result.stdout).hexdigest(),
                "stderr_sha256": sha256(result.stderr).hexdigest()})
            (case / "processes.json").write_text(
                json.dumps(records, sort_keys=True, indent=2) + "\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result

        child = r'''
import argparse,importlib.abc,importlib.metadata,importlib.util,io,json,os,sys
from contextlib import redirect_stdout,redirect_stderr
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1]).resolve(strict=True)
manifest=Path(sys.argv[2]).resolve(strict=True)
subjects=json.loads(Path(sys.argv[3]).read_bytes())
expect=sys.argv[4]
checkout=Path(sys.argv[5]).resolve(strict=True)
assert sys.flags.isolated and os.environ["PATH"]==""
assert not any(p and (Path(p).resolve()==checkout or checkout in Path(p).resolve().parents) for p in sys.path)
sys.path.insert(0,str(installed))
forbidden={"tools":[],"hosted":[],"argparse":[]}
class NoTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=="tools" or fullname.startswith("tools."):
   forbidden["tools"].append(fullname)
   raise AssertionError("installed native optimization imported authoring tools")
sys.meta_path.insert(0,NoTools())
import hepta
from hepta import cli
from hepta.hia_cli_native import SOURCES,SELECTOR,installed_cli
from hepta.hia_optimization import native_optimization_cli_profile
from hepta.hia_program import verify_program
assert Path(hepta.__file__).resolve().parent==installed/"hepta"
def no_hosted(*args,**kwargs):
 forbidden["hosted"].append(True)
 raise AssertionError("selected optimization entered hosted CLI")
def no_argparse(*args,**kwargs):
 forbidden["argparse"].append(True)
 raise AssertionError("selected optimization entered retained argparse")
cli._reference_hia_main=no_hosted
cli._optimization_main=no_hosted
cli._run_hosted_optimization=no_hosted
argparse.ArgumentParser=no_argparse
entries=[x for x in importlib.metadata.distribution("hia-core").entry_points
         if x.group=="console_scripts" and x.name=="hia"]
assert len(entries)==1 and entries[0].value=="hepta.cli:hia_main"
entry=entries[0].load()
assert entry is cli.hia_main
os.environ[SELECTOR]=str(manifest)
declaration=native_optimization_cli_profile()
metadata=json.loads(manifest.read_bytes())
assert metadata["profile"]==declaration
sources={}
for name,path in SOURCES.items():
 assert path.resolve(strict=True)==installed/"hepta/_data/examples/hia_bootstrap"/("cli_"+name+".hepta")
 sources[str(path)]=path.read_bytes()
for name in declaration["route_source_files"]:
 path=installed/"hepta"/name
 sources[str(path)]=path.read_bytes()
 assert sha256(sources[str(path)]).hexdigest()==metadata["route_sources"][name]
sources[str(manifest)]=manifest.read_bytes()
owner=installed_cli(str(manifest))
native_returns={"control":[],"format":[]}
for name,image in (("control",owner.control),("format",owner.formatter)):
 original=image._entry
 def record(*args,_name=name,_original=original):
  value=_original(*args)
  native_returns[_name].append(int(value))
  return value
 image._entry=record
output,errors=io.StringIO(),io.StringIO()
with redirect_stdout(output),redirect_stderr(errors):
 try:entry(["verify-optimization","--help"])
 except SystemExit as error:assert error.code==0
 else:raise AssertionError("native help did not terminate")
assert "verify-optimization" in output.getvalue() and errors.getvalue()==""
solver_available=importlib.util.find_spec("z3") is not None
assert solver_available==(expect=="verified")
assert bool(sys.flags.no_site)==(expect=="unknown")
calls=[]
for subject in subjects:
 supplied_inputs={side:Path(subject[key]).read_bytes() for side,key in (("base","before"),("candidate","candidate"))}
 argv=["verify-optimization",subject["before"],"--candidate",subject["candidate"],
       "--profile",subject["profile"]]
 output,errors=io.StringIO(),io.StringIO()
 with redirect_stdout(output),redirect_stderr(errors):code=entry(argv)
 assert errors.getvalue()==""
 report=json.loads(output.getvalue())
 assert report["status"]==expect and code==(0 if expect=="verified" else 1)
 assert report["required_profile"]==subject["profile"]
 inputs={}
 for side,key in (("base","before"),("candidate","candidate")):
  supplied=supplied_inputs[side]
  assert Path(subject[key]).read_bytes()==supplied
  admitted=verify_program(supplied)
  assert report[side+"_input_sha256"]==admitted.input_sha256
  assert report[side+"_sha256"]==admitted.sha256
  supplied_sha256=sha256(supplied).hexdigest()
  assert admitted.input_sha256!=supplied_sha256
  inputs[side]={"path":subject[key],"bytes":len(supplied),"supplied_sha256":supplied_sha256,
                "canonical_input_sha256":admitted.input_sha256,"core_sha256":admitted.sha256}
 assert not report["claims"]["backend_refinement_proved"]
 assert not report["claims"]["native_execution_qualified"]
 if expect=="verified":
  assert report["base_sha256"]!=report["candidate_sha256"]
  assert report["obligations"] and all(x["result"]=="unsat" for x in report["obligations"])
 calls.append({"version":subject["version"],"argv":argv,"exit_code":code,"report":report,"inputs":inputs})
assert all(native_returns.values())
assert not any(forbidden.values())
assert not any(name=="tools" or name.startswith("tools.") for name in sys.modules)
assert all(Path(path).read_bytes()==raw for path,raw in sources.items())
print(json.dumps({"schema":"hepta.hia.cli-native-modern-installed-control.v1",
 "status":"PASS_INSTALLED_NATIVE_MODERN_CONTROL","expected_semantic_status":expect,
 "solver_available":solver_available,"semantic_owner":"Python/Z3",
 "semantic_checker_owned_by_HIA":False,"whole_native_delivery_qualified":False,
 "console_entry_point":entries[0].value,"installed_root":str(installed),
 "empty_PATH":True,"isolated":True,"no_site":bool(sys.flags.no_site),
 "source_sha256":{path:sha256(raw).hexdigest() for path,raw in sources.items()},
 "native_returns":native_returns,"forbidden_entries":forbidden,"calls":calls},sort_keys=True))
'''
        command([packaging_python, "-B", "-m", "pip", "wheel", "--no-cache-dir", "--no-deps",
                 "--no-index", "--no-build-isolation", "--wheel-dir", str(wheels), str(source)],
                "wheel-build")
        wheel, = wheels.glob("*.whl")
        with zipfile.ZipFile(wheel) as archive:
            self.assertFalse(any(name.startswith(("tools/", "examples/"))
                                 for name in archive.namelist()))
            for name, path in SOURCES.items():
                resource = "hepta/_data/examples/hia_bootstrap/cli_" + name + ".hepta"
                self.assertEqual(archive.read(resource), path.read_bytes())
        command([packaging_python, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-deps",
                 "--no-index", "--target", str(installed), str(wheel)], "wheel-install")
        source.rename(case / "source-not-used-by-installed-child")
        script = case / "installed-modern-control.py"
        script.write_text(child, encoding="utf-8")
        for expect, options in (("verified", ["-I", "-B"]), ("unknown", ["-I", "-S", "-B"])):
            result = command([sys.executable, *options, str(script), str(installed),
                              str(manifest), str(subjects), expect, str(ROOT)],
                             "installed-" + expect,
                             env=environment({"PATH": "", "PYTHONPATH": ""}))
            observed = json.loads(result.stdout)
            (case / ("installed-" + expect + ".json")).write_text(
                json.dumps(observed, sort_keys=True, indent=2) + "\n")
            self.assertEqual(observed["status"], "PASS_INSTALLED_NATIVE_MODERN_CONTROL")
            self.assertEqual(observed["expected_semantic_status"], expect)
            self.assertEqual([row["version"] for row in observed["calls"]], [8, 9])
            self.assertFalse(observed["semantic_checker_owned_by_HIA"])
            self.assertFalse(observed["whole_native_delivery_qualified"])
            self.assertTrue(all(observed["native_returns"].values()))
            self.assertFalse(any(observed["forbidden_entries"].values()))
            self.observations.append({"test": self.id(), "installed_report":
                str(case / ("installed-" + expect + ".json")),
                "semantic_owner": observed["semantic_owner"], "status": expect})

    def _modern_native_arguments(self, original, candidate, profile, policy=None):
        root = Path(tempfile.mkdtemp(prefix="modern-native-", dir=self.folder))
        paths = {}
        values = {"before": original, "candidate": candidate}
        if policy is not None:
            values["policy"] = policy
        for name, value in values.items():
            path = root / (name + ".json")
            if hasattr(value, "as_dict"):
                value = value.as_dict()
            path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
            paths[name] = path
        argv = ["verify-optimization", str(paths["before"]),
                "--candidate", str(paths["candidate"]), "--profile", profile]
        if policy is not None:
            argv += ["--policy", str(paths["policy"])]
        return argv, paths

    def _modern_native_outcome(self, argv, *, variables=None, owner=None):
        selected = {SELECTOR: str(self.manifest), **(variables or {})}
        with patch.dict(os.environ, environment(selected), clear=True), \
                patch.object(cli, "_optimization_main", side_effect=AssertionError("hosted optimization fallback")), \
                patch.object(cli, "_run_hosted_optimization", side_effect=AssertionError("hosted semantic dispatch")):
            observed = entry_outcome(argv, None if owner is not None else self.manifest, owner=owner)
        self.observations.append({"test": self.id(), "argv": argv, "actual": observed,
                                  "control": "native", "semantic_checker": "Python/Z3",
                                  "native_semantic_checker_qualified": False})
        return observed, json.loads(observed[1]) if observed[1] else None

    def test_modern_native_grammar_profiles_and_help_match_declared_reference(self):
        from hepta.hia_optimization import native_optimization_cli_profile
        declaration = native_optimization_cli_profile()
        for profile in declaration["profiles"]:
            prefix = ["verify-optimization", "before.json", "--candidate", "after.json",
                      "--profile", profile]
            observed = self.assert_parse_same(prefix)
            self.assertEqual(observed[0][1], {
                "hia_action": "verify-optimization", "input": "before.json",
                "candidate": "after.json", "profile": profile, "policy": None})
            for option in ("--policy", "--pol"):
                self.assert_parse_same(prefix + [option, "policy.json"])
            self.assert_parse_same(["verify-optimization", "雪 before.json",
                "--candidate=雪 after.json", "--prof=" + profile, "--policy="])
        for argv in (["verify-optimization"],
                     ["verify-optimization", "before.json"],
                     ["verify-optimization", "before.json", "--candidate", "after.json"],
                     ["verify-optimization", "before.json", "--candidate", "after.json",
                      "--profile", "hia.optimization.future.v10"],
                     ["verify-optimization", "before.json", "--candidate", "after.json",
                      "--profile", "hia.optimization.scalar-regions.v1"]):
            self.assertEqual(self.assert_parse_same(argv)[0], ("exit", 2))
        for width in (1, 2, 7, 16, 24, 40, 79, 120, 160):
            with self.subTest(width=width):
                self.assert_parse_same(["verify-optimization", "--help"], {"COLUMNS": str(width)})

    def test_modern_native_v8_v9_actual_nonidentity_proofs_keep_foreign_scope(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from hepta.hia_program import verify_program
        from tests.test_hia_optimization_scalar_cfg import affine
        for version in (8, 9):
            original = affine(version)
            candidate, _ = fold_constants(original)
            argv, paths = self._modern_native_arguments(original, candidate, SCALAR_CFG_PROFILE)
            observed, report = self._modern_native_outcome(argv)
            self.assertEqual(observed[0], ("return", 0), observed)
            self.assertEqual(observed[2], "")
            self.assertEqual(report["status"], "verified")
            self.assertEqual(report["required_profile"], SCALAR_CFG_PROFILE)
            self.assertNotEqual(report["base_sha256"], report["candidate_sha256"])
            for side, name in (("base", "before"), ("candidate", "candidate")):
                admitted = verify_program(paths[name].read_bytes())
                self.assertEqual(report[side + "_input_sha256"], admitted.input_sha256)
                self.assertEqual(report[side + "_sha256"], admitted.sha256)
            self.assertTrue(report["obligations"])
            self.assertTrue(all(row["result"] == "unsat" for row in report["obligations"]))
            self.assertFalse(report["claims"]["backend_refinement_proved"])
            self.assertFalse(report["claims"]["native_execution_qualified"])

    def test_modern_native_all_callees_and_loop_obligations_are_actual(self):
        from copy import deepcopy
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import foldable_scalar_calls, swapping_loop
        document = foldable_scalar_calls(9)
        folded, _ = fold_constants(document)
        argv, _ = self._modern_native_arguments(document, folded, SCALAR_CFG_PROFILE)
        observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 0), proof)
        self.assertEqual({row["function"] for row in proof["obligations"]}, {"entry", "helper"})
        changed = deepcopy(folded.as_dict())
        constant = next(op for op in changed["functions"][1]["blocks"][0]["ops"]
                        if op["op"] == "const" and op["attrs"]["value"] == 42)
        constant["attrs"]["value"] = 43
        argv, _ = self._modern_native_arguments(document, changed, SCALAR_CFG_PROFILE)
        observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 1), proof)
        self.assertEqual(proof["status"], "rejected")
        self.assertTrue(any(row["result"] == "sat" for row in proof["obligations"]))
        loop = swapping_loop(8)
        changed = deepcopy(loop)
        changed["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
        argv, _ = self._modern_native_arguments(loop, changed, SCALAR_CFG_PROFILE)
        observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 0), proof)
        self.assertEqual(len(proof["obligations"]), 4)
        self.assertFalse(proof["claims"]["termination_proved"])
        self.assertFalse(proof["resource_delta"]["vm_tick_count_preserved"])

    def test_modern_native_resource_models_and_barrier_refusal(self):
        from copy import deepcopy
        from hepta.hia_optimization import RESOURCE_V89_PROFILE
        from hepta.hia_optimization_models import word_model_obligation_names
        from tests.test_hia_optimization_v89 import equivalent_literal
        from tests.test_hia_returned_loans import loan_program
        from tools.hia_word_memory_cases import owned_program
        for document in (loan_program("mut", "recursive"), owned_program()):
            argv, _ = self._modern_native_arguments(
                document, equivalent_literal(document), RESOURCE_V89_PROFILE)
            observed, proof = self._modern_native_outcome(argv)
            self.assertEqual(observed[0], ("return", 0), proof)
            self.assertTrue(proof["claims"]["returned_loan_contracts_preserved"])
            self.assertFalse(proof["claims"]["resource_operation_rewrites_proved"])
            self.assertFalse(proof["claims"]["termination_proved"])
            self.assertEqual([row["model"] for row in proof["model_obligations"]],
                             word_model_obligation_names(proof["resource_model"]["word_operations"]))
            self.assertTrue(all(row["result"] == "unsat" for row in proof["model_obligations"]))
            self.assertFalse(proof["claims"]["backend_refinement_proved"])
        document = owned_program()
        changed = deepcopy(document)
        next(op for fn in changed["functions"] for block in fn["blocks"] for op in block["ops"]
             if op["op"] == "buffer.load.u64.le")["op"] = "buffer.load.u64.be"
        argv, _ = self._modern_native_arguments(document, changed, RESOURCE_V89_PROFILE)
        observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 1), proof)
        self.assertEqual(proof["status"], "unknown")
        self.assertEqual(proof["model_obligations"], [])

    def test_modern_native_unknown_timeout_and_solver_failures_remain_nonproof(self):
        from hepta.hia_optimization import DEFAULT_POLICY, SCALAR_CFG_PROFILE, RESOURCE_V89_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine, modern
        from tests.test_hia_program import b, f, i, m, ret
        recursive = modern(m(f("entry", [("x", "u32")], ["u32"], [], [
            b("entry", [("x", "u32")], [
                i("call", ["x"], [("v", "u32")], function="entry")], ret("v"))])), 9)
        cases = [(affine(8), affine(9), SCALAR_CFG_PROFILE, None, "unknown"),
                 (recursive, recursive, SCALAR_CFG_PROFILE, None, "unknown"),
                 (affine(9), affine(9), RESOURCE_V89_PROFILE, None, "unknown")]
        cases.extend((affine(9), affine(9), SCALAR_CFG_PROFILE,
                      {**DEFAULT_POLICY, **delta}, status)
                     for delta, status in (({"timeout_ms": 0}, "timeout"),
                                           ({"max_scalar_operations": 0}, "unknown"),
                                           ({"max_obligations": 0}, "unknown")))
        for original, candidate, profile, policy, status in cases:
            argv, _ = self._modern_native_arguments(original, candidate, profile, policy)
            observed, proof = self._modern_native_outcome(argv)
            self.assertEqual(observed[0], ("return", 1), proof)
            self.assertEqual(proof["status"], status)
            self.assertFalse(proof["claims"]["backend_refinement_proved"])
        argv, _ = self._modern_native_arguments(affine(9), affine(9), SCALAR_CFG_PROFILE)
        with patch.dict(sys.modules, {"z3": None}):
            observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 1))
        self.assertEqual(proof["status"], "unknown")
        with patch("z3.get_version_string", return_value="unqualified"):
            observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 1))
        self.assertEqual(proof["status"], "unknown")

    def test_modern_native_bounded_inputs_and_receipts_do_not_grant_authority(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, DEFAULT_POLICY
        from hepta.hia_core_api import verify_core_optimization
        from tests.test_hia_optimization_scalar_cfg import affine
        document = affine(9)
        argv, paths = self._modern_native_arguments(document, document, SCALAR_CFG_PROFILE)
        alias = paths["before"].with_name("alias.json")
        alias.symlink_to(paths["before"])
        bad = list(argv)
        bad[1] = str(alias)
        with patch("hepta.hia_core_api.verify_core_optimization",
                   side_effect=AssertionError("symlink entered checker")) as checker:
            observed, error = self._modern_native_outcome(bad)
        self.assertEqual(observed[0], ("return", 2), observed)
        checker.assert_not_called()
        self.assertIn("diagnostics", error)
        oversized = paths["before"].with_name("oversized.json")
        oversized.write_bytes(b" " * ((8 << 20) + 1))
        bad[1] = str(oversized)
        with patch("hepta.hia_core_api.verify_core_optimization",
                   side_effect=AssertionError("oversized input entered checker")) as checker:
            observed, _ = self._modern_native_outcome(bad)
        self.assertEqual(observed[0], ("return", 2), observed)
        checker.assert_not_called()
        receipt = verify_core_optimization(document, document, profile=SCALAR_CFG_PROFILE)
        argv, _ = self._modern_native_arguments(document, receipt, SCALAR_CFG_PROFILE)
        observed, proof = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 1), proof)
        self.assertEqual(proof["status"], "rejected")
        self.assertFalse(proof["claims"]["backend_refinement_proved"])
        argv, paths = self._modern_native_arguments(document, document, SCALAR_CFG_PROFILE, DEFAULT_POLICY)
        paths["policy"].write_text('{"schema":"first","schema":"second"}', encoding="utf-8")
        with patch("hepta.hia_core_api.verify_core_optimization",
                   side_effect=AssertionError("duplicate policy entered checker")) as checker:
            observed, _ = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 2), observed)
        checker.assert_not_called()

    def test_modern_native_selection_changes_refuse_before_checker_and_output(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from hepta.hia_program_tools import read_bounded
        from hepta.hia_core_api import verify_core_optimization
        from tests.test_hia_optimization_scalar_cfg import affine
        argv, _ = self._modern_native_arguments(affine(9), affine(9), SCALAR_CFG_PROFILE)
        with patch("hepta.hia_program_tools.read_bounded",
                   side_effect=AssertionError("input read under foreign native selection")) as reader:
            observed, _ = self._modern_native_outcome(
                argv, variables={"HEPTA_HIA_CORE_ADMISSION_MANIFEST": ""})
        self.assertEqual(observed[0], ("return", 2), observed)
        reader.assert_not_called()
        with patch("hepta.hia_native_helpers.native_helpers_scope_active", return_value=True), \
                patch("hepta.hia_program_tools.read_bounded",
                      side_effect=AssertionError("input read under active helper scope")) as reader:
            observed, _ = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 2), observed)
        reader.assert_not_called()
        reads = []
        def late_read(path, **options):
            reads.append(path)
            raw = read_bounded(path, **options)
            os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"] = ""
            return raw
        with patch("hepta.hia_program_tools.read_bounded", side_effect=late_read), \
                patch("hepta.hia_core_api.verify_core_optimization",
                      side_effect=AssertionError("late selection entered checker")) as checker:
            observed, _ = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 2), observed)
        self.assertEqual(len(reads), 1)
        checker.assert_not_called()
        def late_checker(*args, **kwargs):
            report = verify_core_optimization(*args, **kwargs)
            self.assertEqual(report["status"], "verified")
            os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"] = ""
            return report
        with patch("hepta.hia_core_api.verify_core_optimization", side_effect=late_checker) as checker:
            observed, report = self._modern_native_outcome(argv)
        self.assertEqual(observed[0], ("return", 2), observed)
        self.assertEqual(checker.call_count, 1)
        self.assertNotIn("verified", json.dumps(report))

    def test_modern_native_namespace_and_retained_bundle_cannot_drift(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        argv, _ = self._modern_native_arguments(affine(9), affine(9), SCALAR_CFG_PROFILE)
        with patch.dict(os.environ, environment({SELECTOR: str(self.manifest)}), clear=True):
            session = self.owner.prepare(argv, cli)
            session.namespace.candidate = "changed-after-parse"
            with patch("hepta.hia_program_tools.read_bounded",
                       side_effect=AssertionError("drifted namespace read input")) as reader, \
                    redirect_stdout(io.StringIO()) as output:
                self.assertEqual(session.run(), 2)
            reader.assert_not_called()
            self.assertNotIn("verified", output.getvalue())
        copied = self.folder / "modern-drift-bundle"
        shutil.copytree(self.manifest.parent, copied)
        manifest = copied / self.manifest.name
        owner = installed_cli(str(manifest))
        with patch.dict(os.environ, environment({SELECTOR: str(manifest)}), clear=True):
            session = owner.prepare(argv, cli)
            manifest.write_bytes(manifest.read_bytes() + b"\n")
            with patch("hepta.hia_program_tools.read_bounded",
                       side_effect=AssertionError("drifted bundle read input")) as reader, \
                    redirect_stdout(io.StringIO()) as output:
                self.assertEqual(session.run(), 2)
            reader.assert_not_called()
            self.assertNotIn("verified", output.getvalue())

    def test_modern_native_typed_reply_and_one_shot_effect_permissions(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        argv, _ = self._modern_native_arguments(affine(9), affine(9), SCALAR_CFG_PROFILE)
        for defect in ("handle", "status-zero", "status-outside", "reserved-result"):
            with self.subTest(defect=defect), \
                    patch.dict(os.environ, environment({SELECTOR: str(self.manifest)}), clear=True):
                session = self.owner.prepare(argv, cli)
                for _ in range(12):
                    self.assertEqual(session.step(), 1)
                    if session.command[0] == 45:
                        break
                    session.observe()
                self.assertEqual(session.command[0], 45)
                operation, sequence = session.command[:2]
                handle = session.register({"status": "verified"})
                values = [handle, 1, 0]
                values[{"handle": 0, "status-zero": 1,
                        "status-outside": 1, "reserved-result": 2}[defect]] = {
                    "handle": 0, "status-zero": 0,
                    "status-outside": 5, "reserved-result": 1}[defect]
                bad = session._packet(sequence, operation, 0, *values)
                good = session._packet(sequence, operation, 0, handle, 1, 0)
                def native(raw):
                    source = ctypes.create_string_buffer(raw, len(raw))
                    return self.owner.control._entry(
                        source, len(raw), session.output, len(session.output),
                        session.workspace, len(session.workspace))
                self.assertEqual(native(bad), 199)
                self.assertEqual(native(good), 199)
        with patch.dict(os.environ, environment({SELECTOR: str(self.manifest)}), clear=True):
            session = self.owner.prepare(argv, cli)
            while session.step() == 1:
                if session.command[0] == 45:
                    break
                session.observe()
            with patch("hepta.hia_core_api.verify_core_optimization",
                       return_value={"status": "undeclared"}) as checker:
                with self.assertRaisesRegex(RuntimeError, "undeclared outcome"):
                    session.observe()
            self.assertEqual(checker.call_count, 1)
            self.assertTrue(session.finished)
            self.assertFalse(session.pending)
            with self.assertRaises(RuntimeError):
                session.observe()
            with self.assertRaises(RuntimeError):
                session.step()

    def test_modern_native_v1_and_mixed_bundles_are_explicitly_rejected(self):
        from hepta.hia_cli_native import SCHEMA, FORMAT_SCHEMA
        original = json.loads(self.manifest.read_bytes())
        for defect in ("v1", "missing-profile", "wrong-profile", "route-source", "mixed-control", "mixed-format"):
            copied = self.folder / ("modern-bundle-" + defect)
            shutil.copytree(self.manifest.parent, copied)
            manifest = copied / self.manifest.name
            bundle = json.loads(manifest.read_bytes())
            if defect == "v1":
                bundle["schema"] = "hepta.hia.cli-native-bundle.v1"
            elif defect == "missing-profile":
                del bundle["profile"]
            elif defect == "wrong-profile":
                bundle["profile"]["semantic_effect"] = 44
            elif defect == "route-source":
                bundle["route_sources"]["hia_optimization.py"] = "0" * 64
            else:
                name = defect.removeprefix("mixed-")
                child = copied / bundle[name + "_manifest"]
                metadata = json.loads(child.read_bytes())
                metadata["schema"] = "hepta.hia.cli-" + name + "-native.v1"
                raw = (json.dumps(metadata, sort_keys=True) + "\n").encode()
                child.write_bytes(raw)
                bundle[name + "_manifest_sha256"] = sha256(raw).hexdigest()
            manifest.write_text(json.dumps(bundle, sort_keys=True), encoding="utf-8")
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                installed_cli(str(manifest))
        self.assertEqual(json.loads(self.manifest.read_bytes()), original)
        self.assertEqual(original["schema"], SCHEMA)
        self.assertEqual(json.loads((self.manifest.parent / original["control_manifest"]).read_bytes())["schema"],
                         CONTROL_SCHEMA)
        self.assertEqual(json.loads((self.manifest.parent / original["format_manifest"]).read_bytes())["schema"],
                         FORMAT_SCHEMA)


def _q(buffer, offset):
    return struct.unpack_from("<Q", buffer, offset)[0]


if __name__ == "__main__":
    unittest.main()
