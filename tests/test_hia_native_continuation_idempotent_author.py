"""Physical and complete-source controls for continuation publication only."""
import ast
from contextlib import contextmanager, redirect_stdout
from copy import deepcopy
import io
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from tools import hia_native_continuation_idempotent_author as current


@contextmanager
def arguments(*values):
    previous = sys.argv
    sys.argv = ['idempotent-author-control', *values]
    try:
        with redirect_stdout(io.StringIO()):
            yield
    finally:
        sys.argv = previous


def stamp(path):
    return current._witness(path.lstat())


class CompleteSourceControls(unittest.TestCase):
    def test_all_fourteen_complete_authors_have_exact_inverses(self):
        self.assertEqual(len(current.PINS), 14)
        self.assertEqual(len(current.WORKER_MODULES), 9)
        self.assertEqual(len(current.CLI_MODULES), 11)
        for name in current.PINS:
            raw = (current.ROOT / ('tools/' + name + '.py')).read_bytes()
            tree = current.selected_program(name, raw)
            compile(tree, name, 'exec')
            for before, after, count in reversed(current.author_edits(name)):
                current._replace(tree, after, before, count)
            self.assertEqual(current._dump(tree), current._dump(ast.parse(raw)), name)

    def test_comment_or_body_drift_is_rejected_before_selection(self):
        name = 'generate_hia_core_companion_recipe'
        raw = (current.ROOT / ('tools/' + name + '.py')).read_bytes()
        for changed in (raw + b'\n# undeclared\n', raw.replace(b'path.write_bytes(raw)', b'pass')):
            with self.assertRaisesRegex(ValueError, 'complete retained author differs'):
                current.selected_program(name, changed)

    def test_missing_or_duplicate_anchor_is_rejected(self):
        before, after, count = current.author_edits('generate_hia_core_companion_recipe')[0]
        for body in ('pass', before + '\n' + before):
            with self.assertRaisesRegex(ValueError, 'statement inventory'):
                current._replace(ast.parse(body), before, after, count)

    def test_worker_keeps_catalog_ndu_and_both_page_profiles(self):
        from tools import generate_hia_native_worker_sources as retained
        from tools import hia_scalar_workspace_native_prepare as owner
        raw = (current.ROOT / 'tools/generate_hia_native_worker_sources.py').read_bytes()
        self.assertEqual(current.pin(raw), owner.PINS['worker'])
        owner_tree = ast.parse(Path(owner.__file__).read_bytes())
        initializer = next(node.value for node in owner_tree.body if isinstance(node, ast.Assign)
                           and any(isinstance(t, ast.Name) and t.id == 'WORKER_EDITS' for t in node.targets))
        prior = eval(compile(ast.Expression(initializer), '<retained-worker-edits>', 'eval'),
                     {'MODULE': current.PREPARER})
        changes = current.worker_edits(prior)
        selected = ast.parse(raw)
        for before, after, count in changes:
            current._replace(selected, before, after, count)
        inverse = deepcopy(selected)
        for before, after, count in reversed(changes):
            current._replace(inverse, after, before, count)
        self.assertEqual(current._dump(inverse), current._dump(ast.parse(raw)))
        main = next(node for node in selected.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        calls = []
        scope = dict(vars(retained), subprocess=SimpleNamespace(run=lambda command, **kw: calls.append((command, kw))))
        exec(compile(ast.fix_missing_locations(ast.Module(body=[main], type_ignores=[])),
                     '<retained-worker-route-control>', 'exec'), scope)
        with arguments('--check'):
            scope['main']()
        self.assertEqual(len(calls), 12)
        selected_commands = [command for command, _ in calls if command[2] == current.MODULE]
        self.assertEqual(len(selected_commands), 10)
        self.assertTrue(all(command[-1] == '--check' for command, _ in calls))
        self.assertTrue(all(kw == {'cwd': current.ROOT, 'check': True} for _, kw in calls))
        page = [command for command in selected_commands
                if 'tools.generate_hia_artifact_page_manifest' in command]
        self.assertEqual(len(page), 2)
        self.assertIn('legacy-scheduler-64k-v1', page[0])
        self.assertIn('native-source-authority-v1', page[1])
        self.assertNotIn('--native-source-authority', page[0])
        self.assertIn('--native-source-authority', page[1])
        self.assertEqual([command[3] for command, _ in calls if command[2] == current.PREPARER],
                         ['--catalog', '--ndu'])

    def test_complete_preparation_inverse_preserves_original_terminal_gate(self):
        from tools import hia_scalar_workspace_native_prepare as owner
        raw = (current.ROOT / 'tools/hia_native_cold_prepare.py').read_bytes()
        self.assertEqual(current.pin(raw), owner.PINS['prepare'])
        selected = ast.parse(raw)
        changes = current.preparation_edits(owner.PREPARATION_EDITS)
        self.assertEqual(len(changes) - len(owner.PREPARATION_EDITS), 10)
        for before, after, count in changes:
            current._replace(selected, before, after, count)
        rendered = ast.unparse(selected)
        self.assertIn('_unchanged_selection(selection)', rendered)
        self.assertIn("invoke('native-contract-producer'", rendered)
        self.assertIn('for repetition in range(2)', rendered)
        self.assertIn("'qualification_wall_limit_seconds': 180", rendered)
        self.assertIn("'cleanup_wall_limit_seconds': 3", rendered)
        entries = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                   and isinstance(node.func, ast.Name) and node.func.id == 'module'
                   and len(node.args) == 3 and isinstance(node.args[1], ast.Constant)
                   and node.args[1].value == 'tools.hia_current_release_toolchain_binding']
        self.assertEqual([node.args[0].value for node in entries],
                         ['current-compiler-release-bindings', 'current-compiler-release-bindings-check'])
        self.assertEqual(ast.unparse(entries[0].args[2]), "['--root', str(source)] + ['--write']")
        self.assertEqual(ast.unparse(entries[1].args[2]), "['--root', str(source)]")
        for before, after, count in reversed(changes):
            current._replace(selected, after, before, count)
        self.assertEqual(current._dump(selected), current._dump(ast.parse(raw)))


class PhysicalPublicationControls(unittest.TestCase):
    def test_same_bytes_and_mode_preserve_every_physical_stamp(self):
        with TemporaryDirectory(prefix='hia-idempotent-') as directory:
            path = Path(directory) / 'source'
            path.write_bytes(b'whole current source\n')
            path.chmod(0o644)
            before = stamp(path)
            for raw in (path.read_bytes(), bytearray(path.read_bytes())):
                self.assertFalse(current.write_required(path, raw))
                self.assertFalse(current.mode_required(path, 0o644))
                self.assertEqual(stamp(path), before)

    def test_new_and_changed_bytes_still_reach_the_original_writer(self):
        with TemporaryDirectory(prefix='hia-idempotent-') as directory:
            path = Path(directory) / 'source'
            self.assertTrue(current.write_required(path, b'first'))
            path.write_bytes(b'first')
            before = stamp(path)
            self.assertTrue(current.write_required(path, b'changed'))
            path.write_bytes(b'changed')
            self.assertEqual(path.read_bytes(), b'changed')
            self.assertNotEqual(stamp(path), before)

    def test_redirected_or_multilink_output_is_rejected(self):
        with TemporaryDirectory(prefix='hia-idempotent-') as directory:
            root = Path(directory)
            target = root / 'target'
            target.write_bytes(b'current')
            link = root / 'link'
            link.symlink_to(target)
            with self.assertRaisesRegex(ValueError, 'single-link publication'):
                current.write_required(link, b'current')
            link.unlink()
            os.link(target, link)
            with self.assertRaisesRegex(ValueError, 'single-link publication'):
                current.write_required(target, b'current')

    def test_original_custody_still_rejects_changed_and_same_byte_rewrites(self):
        from tools.hia_native_package_cli_history import _Capture
        with TemporaryDirectory(prefix='hia-idempotent-') as directory:
            root = Path(directory)
            for payload in (b'changed', b'current'):
                path = root / 'source'
                path.write_bytes(b'current')
                path.chmod(0o644)
                capture = _Capture(root)
                capture.take('source')
                path.write_bytes(payload)
                with self.assertRaisesRegex(ValueError, 'complete input changed'):
                    capture.verify()

    def test_real_sqlite_platform_author_computes_but_does_not_rewrite(self):
        with TemporaryDirectory(prefix='hia-idempotent-sqlite-') as directory:
            root = Path(directory)
            with current._scope('generate_hia_sqlite_connection_platform', {'ROOT': root}) as scope:
                base, output = root / scope['BASE'], root / scope['OUTPUT']
                base.parent.mkdir(parents=True)
                raw = (current.ROOT / scope['BASE']).read_bytes()
                base.write_bytes(raw)
                expected = scope['derive'](raw)
                output.write_bytes(expected)
                output.chmod(0o644)
                previous, calls = scope['derive'], []
                def counted(value):
                    calls.append(value)
                    return previous(value)
                scope['derive'] = counted
                before = stamp(output)
                with arguments():
                    scope['main']()
                    scope['main']()
                self.assertEqual(calls, [raw, raw])
                self.assertEqual(stamp(output), before)
                output.chmod(0o600)
                with arguments():
                    scope['main']()
                self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o644)
                corrected = stamp(output)
                with arguments():
                    scope['main']()
                self.assertEqual(stamp(output), corrected)
                output.write_bytes(b'changed')
                stale = stamp(output)
                with arguments('--check'), self.assertRaisesRegex(ValueError, 'generated|mechanical source differs'):
                    scope['main']()
                self.assertEqual(stamp(output), stale)
                with arguments():
                    scope['main']()
                self.assertEqual(output.read_bytes(), expected)

    def test_original_finish_and_metadata_keep_plans_and_authority_unchanged(self):
        with TemporaryDirectory(prefix='hia-idempotent-plans-') as directory:
            root = Path(directory)
            with current._scope('generate_hia_cold_toolchain_build') as scope:
                build = scope['Build'](root)
                build.stage('empty-control')
                result = current.finish(build, root / scope['PLANS'])
                bundle = root / scope['BUNDLE_RECIPE']
                bundle.write_bytes(b'fixture bundle input')
                metadata = current.encode_metadata(root, result, result['source_paths'])
                names = [scope['AUTHORITY'], scope['RECIPE'], result['stages'][0]['plan'],
                         scope['PLANS'] + 'build-plan.json']
                before = {name: (root / name).read_bytes() for name in names}
                identities = {name: stamp(root / name) for name in names}
                repeated = current.finish(build, root / scope['PLANS'])
                self.assertEqual(repeated, result)
                self.assertEqual(current.encode_metadata(root, repeated, result['source_paths']), metadata)
                self.assertEqual({name: (root / name).read_bytes() for name in names}, before)
                self.assertEqual({name: stamp(root / name) for name in names}, identities)
                self.assertEqual(current.encode_metadata(root, repeated, result['source_paths'],
                                                        scope['POST_RECIPE']), metadata)
                with self.assertRaises(TypeError):
                    current.encode_metadata(root, repeated, result['source_paths'], recipe_path=None)
                build.stages[0].bindings.extend([{}] * 65)
                with self.assertRaisesRegex(ValueError, 'sixty-four stage imports'):
                    current.finish(build, root / scope['PLANS'])

    def test_existing_common_metadata_owner_remains_selected(self):
        raw = (current.ROOT / 'tools/generate_hia_common_source_phase_plans.py').read_bytes()
        chosen = current.selected_program('generate_hia_common_source_phase_plans', raw)
        before = next(node for node in ast.parse(raw).body
                      if isinstance(node, ast.FunctionDef) and node.name == 'publish_phase')
        after = next(node for node in chosen.body
                     if isinstance(node, ast.FunctionDef) and node.name == 'publish_phase')
        self.assertEqual([current._dump(node) for node in after.body[1:]],
                         [current._dump(node) for node in before.body[1:]])

    def test_common_phase_publication_preserves_stamps_without_changing_original_module(self):
        from tools import generate_hia_common_source_phase_plans as original
        original_publish = original.publish_phase
        original_code = original_publish.__code__
        with TemporaryDirectory(prefix='hia-idempotent-phase-') as directory:
            root = Path(directory)
            path = root / 'phase.hiacases'
            path.write_bytes(b'complete phase bytes')
            before = stamp(path)
            with current._scope('generate_hia_common_source_phase_plans') as scope:
                self.assertEqual(scope['publish_phase'](root, path.name, path.read_bytes()), path.stat().st_size)
                self.assertEqual(stamp(path), before)
                self.assertEqual(scope['publish_phase'](root, path.name, b'new phase'), len(b'new phase'))
                self.assertEqual(path.read_bytes(), b'new phase')
            self.assertIs(original.publish_phase, original_publish)
            self.assertIs(original.publish_phase.__code__, original_code)

    def test_construction_factory_rejects_another_source_or_binding_domain(self):
        from tools import hia_front_word_c2_profile as original
        expected = current.PINS['hia_front_word_c2_profile']
        for name, wanted, bindings in (
            ('graph', expected, {}),
            ('generate', (expected[0], '0' * 64), {}),
            ('generate', expected, {'graph': original.graph}),
        ):
            with self.assertRaisesRegex(ValueError, 'construction'):
                current.construction_function(original, name, wanted, bindings)


if __name__ == '__main__':
    unittest.main()
