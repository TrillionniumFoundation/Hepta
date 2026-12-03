"""Common release-fixture composition keeps both historical endpoints explicit."""
from hashlib import sha1
from pathlib import Path
import unittest

from tests import test_hia_original393_current_test_predecessors as prior_controls
from tools import hia_current_source_generation as generation


class CommonRelease393CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior_controls.Original393CurrentTestPredecessorTests.setUpClass()

    def setUp(self):
        self.control = prior_controls.Original393CurrentTestPredecessorTests(
            'test_both_complete_fixed_predecessors_and_git_blobs_are_restored')
        self.control.setUp()
        self.addCleanup(self.control.doCleanups)

    def test_complete_common_intermediate_and_original_sources_stay_distinct(self):
        restored, review, history = self.control.prepare()
        name = generation.RELEASE_INSTALL_SOURCE
        actual = (self.control.root / name).read_bytes()
        self.assertEqual(generation.pin(actual), {
            'bytes': 35712,
            'sha256': 'd0b8ab7ad1b63837a9fa26956a0a9848f06422c45ebed66c89af19e0e56159cc'})
        self.assertEqual(review['complete_relation_current_sources'][name], {
            'bytes': 35523,
            'sha256': '0d8ad9bd439a8adf157bdce32a2458de968b818acdbf137adedbc0983cd3a798'})
        self.assertEqual(generation.pin(restored[name]), {
            'bytes': 35511,
            'sha256': 'e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240'})
        self.assertEqual(review['physical_current_git_blobs'][name],
                         '9fbb8903b1d39e5d87fe996028d112aa666b10e6')
        self.assertEqual(review['git_blobs'][name]['current'],
                         '62e20125dfc55b5cb2d3a54727434abae0fae381')
        self.assertEqual(sha1(b'blob ' + str(len(restored[name])).encode()
                            + b'\0' + restored[name]).hexdigest(),
                         '1ba454a87088f9272021d36d9f2c5bd312d60776')
        direct, direct_review = generation._retained_release_install_source(
            history, self.control.sources)
        self.assertEqual(direct[name], restored[name])
        self.assertEqual(review['common_release_source_composition'], direct_review)
        self.assertEqual((self.control.root / name).read_bytes(), actual)
        generation._terminal_physical(history)

    def test_retained_intermediate_cannot_impersonate_the_common_physical_input(self):
        import json
        from tools import hia_frozen_component_sources as engine
        restored, _, _ = self.control.prepare()
        name = generation.RELEASE_INSTALL_SOURCE
        relation = json.loads((self.control.root / generation.ORIGINAL393_TEST_FIXTURE).read_bytes())
        intermediate = generation._forward_source_relation(
            restored[name], relation['files'][name], engine)
        self.assertEqual(generation.pin(intermediate), {
            'bytes': 35523,
            'sha256': '0d8ad9bd439a8adf157bdce32a2458de968b818acdbf137adedbc0983cd3a798'})
        (self.control.root / name).write_bytes(intermediate)
        with self.assertRaisesRegex(ValueError, 'physical source is unreviewed'):
            self.control.prepare()


if __name__ == '__main__':
    unittest.main()
