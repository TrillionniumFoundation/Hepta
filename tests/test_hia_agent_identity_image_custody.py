"""Actual builder output custody; the original compiler fixture remains a stub."""
from contextlib import contextmanager
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from tests import test_hia_agent_identity_source_binding as original
from tools.hia_selfhost_contract import PROFILE

admission, builder = original.admission, original.builder


@contextmanager
def original_fixture():
    case = original.AgentIdentitySourceBindingTests(
        'test_matching_source_retains_full_map_without_expanding_native_claims')
    case.setUp()
    try:
        yield case
    finally:
        case.doCleanups()


class AgentIdentityImageCustodyTests(unittest.TestCase):
    def test_original_matching_produced_bytes_are_published_without_native_claims(self):
        with original_fixture() as case:
            output = case.root / 'matching'
            path = builder.build(output, case.compiler, case.cold)
            manifest = json.loads(path.read_bytes())
            report = json.loads((output / 'build.json').read_bytes())
            self.assertEqual(manifest['image_sha256'],
                             sha256(b'synthetic emitted bytes; never executed\n').hexdigest())
            self.assertEqual(manifest['image_sha256'], sha256((output / 'image.bin').read_bytes()).hexdigest())
            self.assertEqual(report['profile'], PROFILE)
            self.assertEqual(case.compile.call_count, 1)
            self.assertFalse(report['native_compile_receipt']['native_execution_performed'])
            self.assertFalse(report['production_activated'])
            self.assertFalse(report['whole_stack_rewritten_in_hia'])

    def test_last_complete_source_callback_cannot_replace_compiler_output(self):
        with original_fixture() as case:
            output = case.root / 'late-replacement'
            current = admission.current_sources
            changed = []

            def late():
                value = current()
                image = output / 'image.bin'
                if image.is_file():
                    image.write_bytes(b'replacement after compilation; never executed\n')
                    changed.append(True)
                return value

            with patch.object(admission, 'current_sources', side_effect=late):
                with self.assertRaisesRegex(ValueError, 'build inputs changed'):
                    builder.build(output, case.compiler, case.cold)
            self.assertEqual(case.compile.call_count, 1)
            self.assertEqual(changed, [True])
            case.assert_no_publication(output)

    def test_truncated_or_missing_output_after_source_readback_never_publishes(self):
        for mutation in ('truncated', 'missing'):
            with self.subTest(mutation=mutation), original_fixture() as case:
                output = case.root / mutation
                current = admission.current_sources
                changed = []

                def late():
                    value = current()
                    image = output / 'image.bin'
                    if image.exists():
                        if mutation == 'missing':
                            image.unlink()
                        else:
                            image.write_bytes(image.read_bytes()[:-1])
                        changed.append(True)
                    return value

                with patch.object(admission, 'current_sources', side_effect=late):
                    with self.assertRaises((ValueError, OSError)):
                        builder.build(output, case.compiler, case.cold)
                self.assertEqual(case.compile.call_count, 1)
                self.assertEqual(changed, [True])
                case.assert_no_publication(output)


if __name__ == '__main__':
    unittest.main()
