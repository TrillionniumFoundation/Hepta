"""Product boundary controls plus actual standalone Core behavior."""
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools.check_hia_core_only import check, ROOT

class DocumentedScriptReferenceTests(unittest.TestCase):
    def check_document(self, text, *, script=None):
        with tempfile.TemporaryDirectory(prefix='hia-document-owner-') as directory:
            root = Path(directory)
            for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            audit = root / 'docs/audit/references.md'
            audit.parent.mkdir()
            audit.write_text(text)
            if script is not None:
                target = root / script
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('# current local script\n')
            return check(root)

    def test_external_complete_urls_do_not_claim_local_scripts(self):
        for url in (
            'https://github.com/TrillionniumFoundation/hepta-runtime/blob/'
            'cd828b0139bff7be183b8f614de28362eb5059b7/tests/hia_native_helper_mcp_integration.py',
            'https://raw.githubusercontent.com/another/Hepta/main/tools/foreign.py',
            'https://example.org/tests/foreign.py?source=tools/also_foreign.py#L10',
        ):
            with self.subTest(url=url):
                self.assertEqual(self.check_document('[source](' + url + ')')['status'], 'PASS')

    def test_same_repository_urls_still_require_existing_scripts(self):
        for url in (
            'https://github.com/TrillionniumFoundation/Hepta/blob/main/tests/missing.py#L10',
            'https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/main/tools/missing.py',
            'HTTPS://GITHUB.COM/trillionniumfoundation/HEPTA/blob/main/%74ests/missing.py',
        ):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, 'absent documented script'):
                self.check_document('[source](' + url + ')')

    def test_existing_local_scripts_work_in_relative_and_owned_url_forms(self):
        text = ('python tools/current.py\n'
                '[source](https://github.com/TrillionniumFoundation/Hepta/blob/main/tools/current.py)\n')
        self.assertEqual(self.check_document(text, script='tools/current.py')['status'], 'PASS')

    def test_external_url_does_not_hide_an_adjacent_missing_local_script(self):
        text = ('[external](https://github.com/other/project/blob/main/tests/foreign.py) '
                '`python tools/missing_local.py`\n')
        with self.assertRaisesRegex(ValueError, 'absent documented script tools/missing_local.py'):
            self.check_document(text)

    def test_incomplete_url_does_not_hide_a_missing_local_script(self):
        with self.assertRaisesRegex(ValueError, 'absent documented script tests/missing.py'):
            self.check_document('https:///tests/missing.py')



class FrozenQualificationSourceTests(unittest.TestCase):
    def fixture(self, directory):
        from tools.check_hia_core_only import FROZEN_SOURCE_MANIFEST
        root = Path(directory) / 'source'
        manifest = json.loads((ROOT / FROZEN_SOURCE_MANIFEST).read_text())
        self.assertEqual(len(manifest['files']), 8)
        for name in ('pyproject.toml', 'docs/HIA_CORE_ONLY_SCOPE.json',
                     FROZEN_SOURCE_MANIFEST, *(entry['path'] for entry in manifest['files'])):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        return root, root / FROZEN_SOURCE_MANIFEST, manifest

    def test_exact_historical_inputs_are_checked_and_counted_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            root, _path, _manifest = self.fixture(directory)
            result = check(root)
            self.assertEqual(result['status'], 'PASS')
            self.assertEqual(result['hia_source_files'], 0)
            self.assertEqual(result['frozen_qualification_source_files'], 8)
            self.assertFalse(result['frozen_qualification_replayed'])
            self.assertEqual(len(result['frozen_qualification_source_manifest_sha256']), 64)
            active = root / 'examples/current.hepta'
            shutil.copyfile(ROOT / 'examples/hia_bootstrap/bytesum.hepta', active)
            self.assertEqual(check(root)['hia_source_files'], 1)

    def test_missing_changed_and_wrong_length_members_refuse(self):
        for mode in ('missing', 'changed', 'wrong_length'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root, path, manifest = self.fixture(directory)
                member = root / manifest['files'][0]['path']
                if mode == 'missing':
                    member.unlink()
                elif mode == 'changed':
                    member.write_bytes(member.read_bytes() + b'\n')
                else:
                    manifest['files'][0]['bytes'] += 1
                    path.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(ValueError, 'invalid frozen qualification source declaration'):
                    check(root)

    def test_no_declaration_or_extra_legacy_source_keeps_suffix_refusal(self):
        for mode in ('missing_manifest', 'extra_source', 'moved_source'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root, path, manifest = self.fixture(directory)
                if mode == 'missing_manifest':
                    path.unlink()
                elif mode == 'extra_source':
                    shutil.copyfile(ROOT / 'examples/hia_bootstrap/bytesum.hepta',
                                    root / 'examples/unlisted.hia')
                else:
                    member = root / manifest['files'][0]['path']
                    member.rename(root / 'examples/moved.core.json')
                with self.assertRaisesRegex(ValueError, 'required .hepta'):
                    check(root)

    def test_duplicate_or_broadened_declarations_refuse(self):
        for mode in ('duplicate_member', 'duplicate_field', 'unknown_field', 'replayed_claim'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root, path, manifest = self.fixture(directory)
                if mode == 'duplicate_member':
                    manifest['files'].append(dict(manifest['files'][0]))
                elif mode == 'unknown_field':
                    manifest['permit_all_legacy_sources'] = True
                elif mode == 'replayed_claim':
                    manifest['qualification_replayed'] = True
                encoded = json.dumps(manifest)
                if mode == 'duplicate_field':
                    encoded = encoded[:-1] + ', "qualification_replayed": false}'
                path.write_text(encoded)
                with self.assertRaisesRegex(ValueError, 'invalid frozen qualification source declaration'):
                    check(root)

    def test_valid_extra_member_substitution_and_changed_provenance_refuse(self):
        from hashlib import sha256
        for mode in ('extra_member', 'substituted_member', 'source_commit'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root, path, manifest = self.fixture(directory)
                if mode == 'source_commit':
                    manifest['source_commit'] = 'a' * 40
                else:
                    raw = (ROOT / 'examples/hia_bootstrap/bytesum.hepta').read_bytes()
                    extra = 'examples/replacement.hia'
                    (root / extra).write_bytes(raw)
                    entry = {'path': extra, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                    if mode == 'extra_member':
                        manifest['files'].append(entry)
                    else:
                        manifest['files'][0] = entry
                path.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(ValueError, 'invalid frozen qualification source declaration'):
                    check(root)

    @unittest.skipUnless(hasattr(Path, 'symlink_to'), 'symbolic-link API required')
    def test_symbolic_member_and_parent_are_not_read_as_frozen_sources(self):
        for mode in ('member', 'parent'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root, _path, manifest = self.fixture(directory)
                member = root / manifest['files'][0]['path']
                source = member if mode == 'member' else member.parent
                retained = Path(directory) / 'retained'
                source.rename(retained)
                source.symlink_to(retained, target_is_directory=mode == 'parent')
                with self.assertRaisesRegex(ValueError, 'symbolic component'):
                    check(root)

    def test_matching_digest_does_not_replace_program_verification(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as directory:
            root, path, manifest = self.fixture(directory)
            entry = manifest['files'][0]
            raw = b'{"schema":"hepta.hia.program.v9999"}\n'
            (root / entry['path']).write_bytes(raw)
            entry.update(bytes=len(raw), sha256=sha256(raw).hexdigest())
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'invalid HIA source content'):
                check(root)


class CoreOnlyTests(unittest.TestCase):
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
        self.assertEqual(metadata['project']['scripts'],{'hia':'hepta.cli:hia_main'})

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
        expected=['capabilities','verify','compile','render-assembly','assemble','check-assembly']
        self.assertEqual(value['native_stdio_commands'],expected)
        scope=json.loads((ROOT/'docs/HIA_CORE_ONLY_SCOPE.json').read_text())
        self.assertEqual(scope['native_agent_stdio'],expected)
        from tools.generate_hia_agent_stdio import capabilities_bytes
        self.assertEqual(json.loads(capabilities_bytes())['operations'],expected)
