"""Complete source relations and late physical custody for retained D5 callers."""
from contextlib import contextmanager
import ast
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from tools import hia_publication_stream_source_history as history
from tools import hia_native_cold_caller_history as cold
from tools import hia_current_source_generation as generation
from tests import hia_artifact_delivery_source_fixture as fixture

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def private_sources(names):
    with tempfile.TemporaryDirectory(prefix='hia-publication-source-history-') as directory:
        root = Path(directory)
        for name in names:
            raw, mode = history.physical(ROOT, name)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw); target.chmod(mode)
        yield root


class PublicationStreamHistoryTests(unittest.TestCase):
    def test_both_complete_inverses_replay_and_original_method_bodies_remain(self):
        for name in history.CURRENT:
            current = (ROOT / name).read_bytes()
            self.assertEqual(history.pin(current), history.CURRENT[name])
            prior = history.predecessor(name, current)
            self.assertEqual(history.pin(prior), history.PRIOR[name])
            self.assertEqual(history.predecessor(name, prior), prior)
            if name == history.ENTRY:
                self.assertEqual(prior + history.ENTRY_HOOK, current)
                before = ast.parse(prior); after = ast.parse(current)
                original = [ast.dump(n) for n in before.body if isinstance(n, ast.ClassDef)]
                actual = [ast.dump(n) for n in after.body if isinstance(n, ast.ClassDef)]
                self.assertEqual(actual, original)
            else:
                self.assertEqual(prior.replace(b"    'examples/hia_bootstrap/sha256_stream.hepta',\n",
                    b"    'examples/hia_bootstrap/cold_sha256_stream.hepta',\n"), current)

    def test_unknown_truncated_and_unlisted_sources_are_refused(self):
        for name in history.CURRENT:
            raw = (ROOT / name).read_bytes()
            for changed in (raw[:-1], raw + b'\n', bytes([raw[0] ^ 1]) + raw[1:]):
                with self.subTest(name=name, changed=sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'unknown or truncated'):
                        history.predecessor(name, changed)
        with self.assertRaises(ValueError):
            history.predecessor('hepta/unlisted.py', b'')

    def test_actual_captures_stay_current_while_the_named_view_is_prior(self):
        with private_sources((history.SOURCE, *history.CURRENT)) as root:
            state = history.Snapshot(root)
            for name in history.CURRENT:
                actual = (root / name).read_bytes()
                prior = state.project(name, actual)
                self.assertEqual(state.captured[name], actual)
                self.assertEqual(state.prior[name], prior)
                self.assertNotEqual(actual, prior)
            state.verify()
            review = state.review()
            self.assertFalse(review['physical_capture_rewritten'])
            self.assertFalse(review['current_product_execution_qualified'])
            self.assertFalse(review['whole_native_stack_qualified'])

    def test_callback_cannot_substitute_old_bytes_for_current_physical_file(self):
        with private_sources((history.SOURCE, history.PUBLICATION)) as root:
            def take(path):
                raw = path.read_bytes()
                return history.predecessor(history.PUBLICATION, raw) if path == root / history.PUBLICATION else raw
            state = history.Snapshot(root, take)
            with self.assertRaisesRegex(ValueError, 'differs from its physical root'):
                state.project(history.PUBLICATION, (root / history.PUBLICATION).read_bytes())

    def test_wrong_root_and_redirected_source_are_refused(self):
        with private_sources((history.SOURCE, history.PUBLICATION)) as root:
            wrong = root / 'another'; wrong.mkdir()
            with self.assertRaises((OSError, ValueError)):
                history.Snapshot(wrong)
            target = root / history.PUBLICATION
            raw = target.read_bytes(); target.unlink()
            elsewhere = root / 'copy.py'; elsewhere.write_bytes(raw)
            target.symlink_to(elsewhere)
            state = history.Snapshot(root)
            with self.assertRaisesRegex(ValueError, 'redirected path'):
                state.read(history.PUBLICATION)

    def test_last_callback_cannot_change_an_earlier_source(self):
        with private_sources((history.SOURCE, *history.CURRENT)) as root:
            armed = False
            def take(path):
                raw = path.read_bytes()
                if armed and path == root / history.ENTRY:
                    source = root / history.PUBLICATION
                    source.write_bytes(source.read_bytes() + b'\n')
                return raw
            state = history.Snapshot(root, take)
            for name in history.CURRENT:
                state.project(name, (root / name).read_bytes())
            armed = True
            with self.assertRaisesRegex(ValueError, 'after the last callback'):
                state.verify()

    def test_last_callback_cannot_rewrite_the_named_prior_view(self):
        with private_sources((history.SOURCE, history.PUBLICATION)) as root:
            armed = False
            state = None
            def take(path):
                raw = path.read_bytes()
                if armed and path == root / history.PUBLICATION:
                    state.prior[history.PUBLICATION] = b'forged'
                return raw
            state = history.Snapshot(root, take)
            state.project(history.PUBLICATION, (root / history.PUBLICATION).read_bytes())
            armed = True
            with self.assertRaisesRegex(ValueError, 'custody was rewritten'):
                state.verify()

    def test_outer_generation_uses_the_same_full_physical_capture(self):
        physical = {name: (ROOT / name).read_bytes() for name in history.CURRENT}
        prior, state = generation.prepare(ROOT, physical)
        for name, raw in physical.items():
            self.assertEqual(state.captures[name], raw)
            self.assertEqual(prior[name], history.predecessor(name, raw))
            self.assertEqual(state.prior_take(ROOT / name), prior[name])
        generation.verify_unchanged(state)
        self.assertIsNotNone(state.review()['publication_stream_source_history'])

    def test_inner_last_callback_cannot_change_an_outer_only_source(self):
        physical = {name: (ROOT / name).read_bytes() for name in history.CURRENT}
        _, initial = generation.prepare(ROOT, physical)
        with private_sources(tuple(initial.captures)) as root:
            armed = False
            entry_reads = 0
            def take(path):
                nonlocal entry_reads
                raw = path.read_bytes()
                if armed and path == root / history.ENTRY:
                    entry_reads += 1
                    if entry_reads == 2:
                        target = root / generation.SERVICE
                        target.write_bytes(target.read_bytes() + b'\n')
                return raw
            _, state = generation.prepare(root, physical, take=take)
            self.assertNotIn(generation.SERVICE, state.publication_stream_history.captured)
            armed = True
            with self.assertRaises(ValueError):
                generation.verify_unchanged(state)
            self.assertGreaterEqual(entry_reads, 2)


class OriginalD5SourceFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        physical = {name: (ROOT / name).read_bytes() for name in fixture.CALLERS}
        _, state = cold.prepare(ROOT, physical)
        cold.verify_unchanged(state)
        route_inputs = set()
        if history.pin(physical[fixture.ROUTE]) == fixture.ROUTE_CURRENT:
            from tools import hia_artifact_caller_source_history as artifact
            def take(path):
                route_inputs.add(path.relative_to(ROOT).as_posix())
                return path.read_bytes()
            artifact.reviewed(ROOT, fixture.ROUTE, physical[fixture.ROUTE], take=take)
            route_inputs.add(fixture.ARTIFACT_READER)
        cls.names = tuple(sorted(set(state['captures']) | route_inputs | {
            history.SOURCE, history.ENTRY, fixture.SOURCE, fixture.FIXTURE,
            fixture.OLD_AUTHOR, fixture.AUTHOR}))

    def test_four_whole_sources_use_original_authority_without_rewriting_physical_files(self):
        with private_sources(self.names) as root:
            before = {n: history.physical(root, n) for n in self.names}
            with fixture.source_view(root) as view:
                import json
                authority = json.loads((view / fixture.FIXTURE).read_bytes())
                for name in fixture.CALLERS:
                    pin = authority['source_files'][name]
                    self.assertEqual(history.pin((view / name).read_bytes()), (pin['bytes'], pin['sha256']))
                self.assertNotEqual((view / fixture.CALLERS[1]).read_bytes(),
                                    (root / fixture.CALLERS[1]).read_bytes())
            self.assertEqual({n: history.physical(root, n) for n in self.names}, before)

    def test_unknown_current_caller_is_rejected_before_the_old_view_is_used(self):
        with private_sources(self.names) as root:
            path = root / fixture.CALLERS[1]
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                with fixture.source_view(root):
                    self.fail('unknown whole caller source was admitted')

    def test_changed_projected_file_is_rejected_at_terminal(self):
        with private_sources(self.names) as root:
            with self.assertRaisesRegex(ValueError, 'original data view changed'):
                with fixture.source_view(root) as view:
                    path = view / fixture.CALLERS[0]
                    path.write_bytes(path.read_bytes() + b'\n')

    def test_last_fixture_callback_cannot_change_an_earlier_actual_caller(self):
        with private_sources(self.names) as root:
            armed = False
            def take(path):
                raw = path.read_bytes()
                if armed and path == root / fixture.AUTHOR:
                    target = root / fixture.CALLERS[0]
                    target.write_bytes(target.read_bytes() + b'\n')
                return raw
            with self.assertRaisesRegex(ValueError, 'after the last callback'):
                with fixture.source_view(root, take=take):
                    armed = True

    def test_original_cleanups_finish_before_terminal_and_root_is_always_restored(self):
        with private_sources(self.names) as root:
            namespace = {'ROOT': root}
            class Original(unittest.TestCase):
                def setUp(self):
                    target = root / fixture.CALLERS[0]
                    self.addCleanup(lambda: target.write_bytes(target.read_bytes() + b'\n'))
            setattr(Original, fixture.CONTROL, lambda self: None)
            fixture.install(Original, namespace)
            result = unittest.TestResult()
            Original(fixture.CONTROL).run(result)
            self.assertEqual(result.testsRun, 1)
            self.assertEqual(len(result.errors), 1)
            self.assertIn('changed', result.errors[0][1])
            self.assertIs(namespace['ROOT'], root)

    def test_failed_original_setup_still_restores_root_and_runs_final_custody(self):
        with private_sources(self.names) as root:
            namespace = {'ROOT': root}
            class Original(unittest.TestCase):
                def setUp(self):
                    raise RuntimeError('original setup failed')
            setattr(Original, fixture.CONTROL, lambda self: None)
            fixture.install(Original, namespace)
            result = unittest.TestResult()
            Original(fixture.CONTROL).run(result)
            self.assertEqual(result.testsRun, 1)
            self.assertEqual(len(result.errors), 1)
            self.assertIn('original setup failed', result.errors[0][1])
            self.assertIs(namespace['ROOT'], root)


if __name__ == '__main__':
    unittest.main()
