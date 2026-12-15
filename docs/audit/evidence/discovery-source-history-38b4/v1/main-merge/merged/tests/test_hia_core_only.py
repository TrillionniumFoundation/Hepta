"""Product boundary controls plus actual standalone Core behavior."""
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools.check_hia_core_only import check, ROOT

class CoreOnlyTests(unittest.TestCase):

    def test_remote_source_links_do_not_hide_adjacent_missing_local_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            remote = '[Historical source](https://github.com/example/repository/blob/' + 'a' * 40 + '/tools/remote.py)\n'
            document = root / 'docs/START.md'
            document.write_text(remote)
            self.assertEqual(check(root)['status'], 'PASS')
            document.write_text(remote + 'Run python tools/missing_local.py\n')
            with self.assertRaisesRegex(ValueError, 'absent documented script tools/missing_local.py'):
                check(root)


    def test_remote_url_delimiters_keep_adjacent_local_artifact_checks(self):
        for remote in (
                '[source](https://example.invalid/tools/remote.py)',
                '<https://example.invalid/tests/remote.py>',
                '"https://example.invalid/tests/remote.py"',
                "'https://example.invalid/tools/remote.py'",
                'HTTPS://example.invalid/tools/remote.py '):
            with self.subTest(remote=remote), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target)
                note = root / 'docs/START.md'
                note.write_text(remote)
                self.assertEqual(check(root)['status'], 'PASS')
                note.write_text(remote + 'tools/missing_local.py.txt.gz')
                with self.assertRaisesRegex(ValueError,
                        r'absent documented script tools/missing_local\.py\.txt\.gz'):
                    check(root)

    def test_source_commit_marker_and_hostless_url_keep_local_path_checks(self):
        for document in ('docs/START.md', 'docs/evidence/REVIEW.md'):
            for reference in ('Run python tools/missing_local.py',
                              'https:///tools/missing_local.py'):
                with self.subTest(document=document, reference=reference), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                        target = root / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(ROOT / name, target)
                    note = root / document
                    note.parent.mkdir(parents=True, exist_ok=True)
                    note.write_text('Source: `' + 'a' * 40 + '`.\n' + reference)
                    with self.assertRaisesRegex(ValueError,
                            r'absent documented script tools/missing_local\.py'):
                        check(root)


    def test_retained_python_fixture_documentation_resolves_the_complete_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            fixture = root / 'tests/fixtures/preserved.py.txt'
            fixture.parent.mkdir(parents=True)
            original = b"retained Python source fixture; never imported\n"
            fixture.write_bytes(original)
            note = root / 'docs/REFERENCE.md'
            note.write_text('The exact source is tests/fixtures/preserved.py.txt.\n')
            self.assertFalse(fixture.with_suffix('').exists())
            self.assertEqual(check(root)['status'], 'PASS')
            self.assertEqual(fixture.read_bytes(), original)
            self.assertEqual(note.read_text(),
                             'The exact source is tests/fixtures/preserved.py.txt.\n')

    def test_missing_retained_fixture_cannot_borrow_an_existing_python_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            prefix = root / 'tests/fixtures/preserved.py'
            prefix.parent.mkdir(parents=True)
            prefix.write_text('VALUE = 1\n')
            (root / 'docs/REFERENCE.md').write_text(
                'The exact source is tests/fixtures/preserved.py.txt.\n')
            with self.assertRaisesRegex(
                    ValueError, r'absent documented script tests/fixtures/preserved\.py\.txt'):
                check(root)

    def test_documented_python_artifact_suffixes_use_the_complete_existing_path(self):
        references = (
            'tests/fixtures/preserved.py.txt.gz',
            'tests/fixtures/preserved.py.old',
            'tools/nested/inspect.py.backup.gz',
            'tests/fixtures/审查.py.txt.gz',
        )
        for reference in references:
            with self.subTest(reference=reference), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target)
                artifact = root / reference
                artifact.parent.mkdir(parents=True, exist_ok=True)
                raw = b'captured reference bytes; never imported\n'
                artifact.write_bytes(raw)
                (root / 'docs/REFERENCE.md').write_text(
                    'Read `' + reference + '`.\n')
                self.assertEqual(check(root)['status'], 'PASS')
                self.assertEqual(artifact.read_bytes(), raw)

    def test_missing_complete_python_artifact_cannot_borrow_shorter_prefixes(self):
        references = (
            'tests/fixtures/preserved.py.txt.gz',
            'tests/fixtures/preserved.py.old',
            'tools/nested/inspect.py.backup.gz',
            'tests/fixtures/审查.py.txt.gz',
        )
        for reference in references:
            with self.subTest(reference=reference), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target)
                prefix = root / (reference.split('.py', 1)[0] + '.py')
                prefix.parent.mkdir(parents=True, exist_ok=True)
                prefix.write_text("raise AssertionError('source references must not execute')\n")
                Path(str(prefix) + '.txt').write_bytes(b'retained source prefix\n')
                (root / 'docs/REFERENCE.md').write_text(
                    'Read `' + reference + '`.\n')
                with self.assertRaises(ValueError) as caught:
                    check(root)
                self.assertEqual(
                    str(caught.exception),
                    'docs/REFERENCE.md: absent documented script ' + reference)

    def test_documented_scripts_and_text_fixtures_keep_punctuation_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            for reference in ('tools/nested/check.release-2.py',
                              'tests/fixtures/current_case.py.txt',
                              'tests/fixtures/检查.py.txt'):
                target = root / reference
                target.parent.mkdir(parents=True, exist_ok=True)
                raw = "raise AssertionError('documentation checks must not execute scripts')\n"
                documents = (
                    reference, '`' + reference + '`',
                    '[source](' + reference + ')',
                    '[source](../' + reference + ')',
                    '[source](' + reference + '#L17)',
                    '[source](' + reference + '?raw=1)',
                    '(' + reference + '), next',
                    '"' + reference + '"; next',
                    "Run '" + reference + "'.",
                    reference + ':17',
                    'Run ' + reference + '.',
                    'Run ' + reference + '...',
                    'Run ' + reference + '。',
                    '**' + reference + '**',
                    'python\t' + reference + '\nnext command',
                    '```sh\npython ' + reference + '\n```\n',
                )
                for document in documents:
                    with self.subTest(reference=reference, document=document):
                        target.write_text(raw)
                        (root / 'docs/REFERENCE.md').write_text(document)
                        self.assertEqual(check(root)['status'], 'PASS')
                        target.unlink()
                        with self.assertRaises(ValueError) as caught:
                            check(root)
                        self.assertEqual(
                            str(caught.exception),
                            'docs/REFERENCE.md: absent documented script ' + reference)

    def test_missing_generator_dependency_is_refused_from_the_checked_source_tree(self):
        # This dependency exists in the running checkout. It must still be
        # rejected when it was omitted from the source tree being checked.
        for statement in (
                'import tools.generate_hia_shared_linker as shared',
                'from tools import generate_hia_shared_linker as shared',
                'from tools.generate_hia_shared_linker import generate',
                'def generate():\n    from tools import generate_hia_shared_linker',
                'from tools import present, generate_hia_shared_linker'):
            with self.subTest(statement=statement), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target)
                (root / 'tools').mkdir()
                (root / 'tools/present.py').write_text('VALUE = 1\n')
                (root / 'tools/generate.py').write_text(statement + '\n')
                with self.assertRaisesRegex(ValueError, 'absent tool import tools.generate_hia_shared_linker'):
                    check(root)

    def test_generator_dependency_check_preserves_symbols_and_never_executes_modules(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            (root / 'tools/nested').mkdir(parents=True)
            (root / 'tools/present.py').write_text(
                "raise AssertionError('source checks must not import generators')\n"
                'def generate():\n    return None\n')
            (root / 'tools/nested/child.py').write_text('VALUE = 1\n')
            (root / 'tools/generate.py').write_text(
                'import json\n'
                'import tools.present as present\n'
                'from tools import present as renamed\n'
                'from tools.present import generate as emit\n'
                'import tools.nested.child as child\n')
            self.assertEqual(check(root)['status'], 'PASS')

    def test_removed_source_fixture_is_refused_without_any_deleted_import(self):
        import shutil
        with tempfile.TemporaryDirectory(prefix='hia-removed-fixture-') as folder:
            root=Path(folder);(root/'docs').mkdir();(root/'tests').mkdir()
            for name in ('pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json'):
                shutil.copyfile(ROOT/name,root/name)
            # Construct only the negative input at runtime, not an unused
            # retained source-language fixture in this Core-only test module.
            fixture='module removed;'+'\n'+'export "C" '+'fn gone() -> u32 { return 1; }'
            (root/'tests'/'retired.py').write_text('SOURCE = '+repr(fixture)+'\n')
            with self.assertRaisesRegex(ValueError,'removed high-level source fixture'):
                check(root)

    def test_deleted_harness_cannot_be_advertised_as_a_current_command(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json']:
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            (root/'docs/START.md').write_text('```sh\npython tools/deleted_source_driver.py\n```\n')
            with self.assertRaisesRegex(ValueError,'absent documented script'):
                check(root)

    def test_stale_string_selector_refuses_instead_of_disappearing(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json']:
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            (root/'tools').mkdir()
            (root/'tools/gate.py').write_text("SUITE = ('tests.test_deleted_language',)\n")
            with self.assertRaisesRegex(ValueError,'absent test selector'):
                check(root)

    def test_fixed_history_and_cross_repository_urls_are_remote_source_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            (root/'docs/START.md').write_text(
                '[Historical implementation](https://github.com/TrillionniumFoundation/Hepta/'
                'blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/hia_keyword_compiler_admission.py)\n'
                '<https://github.com/TrillionniumFoundation/hepta-runtime/'
                'blob/cd828b0139bff7be183b8f614de28362eb5059b7/tests/hia_native_helper_mcp_integration.py>\n'
                '`HTTPS://example.invalid/tools/remote_only.py`\n')
            self.assertEqual(check(root)['status'],'PASS')

    def test_remote_reference_does_not_hide_an_adjacent_missing_local_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            remote='[Historical source](https://example.invalid/tools/remote_only.py)'
            for local in ('python tools/deleted_source_driver.py',
                          '`tools/deleted_source_driver.py`',
                          '[Local source](../tools/deleted_source_driver.py)',
                          'tests/deleted_source_driver.py'):
                for separator in (' ', '\n'):
                    with self.subTest(local=local, separator=separator):
                        (root/'docs/START.md').write_text(remote+separator+local+'\n')
                        with self.assertRaisesRegex(ValueError,'absent documented script'):
                            check(root)

    def test_relative_alias_import_of_removed_parser_refuses(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json']:
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            (root/'hepta').mkdir()
            (root/'hepta/bridge.py').write_text('from . import parser as old_parser\n')
            with self.assertRaisesRegex(ValueError,'deleted-language import'):
                check(root)

    def test_removed_cli_instruction_cannot_return_through_documentation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['pyproject.toml','docs/HIA_CORE_ONLY_SCOPE.json']:
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            for command in ('hepta hia build input.hepta', 'hepta check input.hepta',
                            'hepta build input.hepta', 'hepta run input.hepta',
                            'hepta lower input.hepta', 'hepta\thia\tbuild input.hepta',
                            './hepta check input.hepta', '/usr/bin/hepta lower input.hepta'):
                (root/'docs/START.md').write_text('Run '+command+'.\n')
                with self.subTest(command=command), self.assertRaisesRegex(ValueError,'removed CLI instruction'):
                    check(root)

    def test_current_source_suffix_and_adjacent_HIA_commands_do_not_restore_old_CLI(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json',
                         'examples/hia_bootstrap/bytesum.hepta',
                         'tests/fixtures/hia_artifact_session/byte_sum.core.hepta'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            (root/'docs/START.md').write_text(
                'hia check-assembly examples/hia_bootstrap/bytesum.hepta\n'
                'hia verify tests/fixtures/hia_artifact_session/byte_sum.core.hepta\n'
                'After verifying bytesum.hepta check the diagnostics.\n')
            result=check(root)
            self.assertEqual(result['status'],'PASS')
            self.assertEqual(result['hia_source_files'],2)

    def test_actual_tree_has_no_high_level_source_or_import(self):
        self.assertEqual(check()['status'],'PASS')

    def test_only_agent_console_is_installed(self):
        import tomllib
        metadata=tomllib.loads((ROOT/'pyproject.toml').read_text())
        self.assertFalse(metadata['project'].get('scripts'))
        self.assertEqual(metadata['build-system']['build-backend'], 'tools.hia_wheel_backend')

    def test_source_and_migration_cli_routes_are_rejected(self):
        for command in ['check','lower','import-executable','import-scalar','import-cpp-project','hepta','hia']:
            result=subprocess.run([sys.executable,'-B','-m','hepta',command],cwd=ROOT,capture_output=True)
            self.assertEqual(result.returncode,2,(command,result.stdout,result.stderr))

    def test_core_route_rejects_source_without_selecting_a_frontend(self):
        from hepta.hia_routes import admit_route, RouteRejected
        with self.assertRaises(RouteRejected):admit_route('removed-source',b'not Core')
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import execute_program
        text=(ROOT/'examples/hia_bootstrap/bytesum.hepta').read_bytes()
        program=assemble_program(text)
        self.assertTrue(program.report()['ok'])

    def test_release_descriptor_does_not_claim_native_completion(self):
        from tools.hia_release import describe
        value=describe()
        self.assertEqual(value['high_level_source_language'],'removed')
        self.assertFalse(value['whole_native_delivery_qualified'])
        self.assertFalse(value['production_activated'])
        expected=['capabilities','verify','compile','render-assembly','assemble','check-assembly','catalog']
        self.assertEqual(value['native_stdio_commands'],expected)
        scope=json.loads((ROOT/'docs/HIA_CORE_ONLY_SCOPE.json').read_text())
        self.assertEqual(scope['native_agent_stdio'],expected)
        from tools.generate_hia_agent_stdio import capabilities_bytes
        self.assertEqual(json.loads(capabilities_bytes())['operations'],expected)
