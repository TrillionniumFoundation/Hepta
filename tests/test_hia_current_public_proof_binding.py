"""Complete predecessor and refusal controls for the current proof layer."""
from hashlib import sha1
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_current_public_proof_binding as current
from tools import hia_current_shared_stage_binding as shared
ROOT = Path(__file__).resolve().parents[1]


class CurrentPublicProofBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile(ROOT)
        cls.compiler = current.previous.load_profile(ROOT)

    def test_six_complete_inverses_recover_original_git_blobs(self):
        for name in current.PATHS:
            raw = (ROOT / name).read_bytes()
            stage = next((s for s in current.STAGES if current.previous.graph_path(s) == name), None)
            if stage:
                raw = current.previous.before_inventory(raw, stage, profile=self.compiler)
            before = current.predecessor(name, raw, profile=self.profile)
            self.assertEqual(current.forward(name, before, profile=self.profile), raw)
            if stage:
                before = current.previous.retained_graph(before, stage, profile=self.compiler)
            row = self.profile['git_previous_blobs'][name]
            self.assertEqual(current.pin(before), {key: row[key] for key in ('bytes', 'sha256')})
            self.assertEqual(sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest(), row['blob'])

    def test_original_strict_layer_refuses_new_graphs_and_composition_is_idempotent(self):
        layers = dict(profile=shared.load_profile(ROOT), compiler_profile=self.compiler, proof_profile=self.profile)
        for stage in current.previous.STAGES:
            raw = (ROOT / current.previous.graph_path(stage)).read_bytes()
            before = shared.git_predecessor(raw, stage, **layers)
            self.assertEqual(current.pin(before), self.compiler['graphs'][stage]['previous'])
            for admitted in (before, raw):
                self.assertEqual(shared.bind_graph(admitted, stage, **layers), raw)
            proof_graph = current.bind_graph(before, stage, profile=self.profile, compiler_profile=self.compiler)
            self.assertEqual(current.git_predecessor(proof_graph, stage, profile=self.profile,
                                                     compiler_profile=self.compiler), before)
            for admitted in (before, proof_graph):
                self.assertEqual(current.bind_graph(admitted, stage, profile=self.profile,
                                                   compiler_profile=self.compiler), proof_graph)
            if stage in current.STAGES:
                with self.assertRaisesRegex(ValueError, 'both complete admitted endpoints'):
                    current.previous.bind_graph(proof_graph, stage, profile=self.compiler)
        self.assertEqual(current.previous.PROFILE_PIN, self.profile['compiler_profile'])
        before = {n: current.compiler._read(ROOT / n) for n in current.PATHS}
        result = shared.prepare(ROOT, write=True)
        self.assertEqual(before, {n: current.compiler._read(ROOT / n) for n in current.PATHS})
        self.assertEqual((result['source_graphs_bound'], result['builder_graphs_bound']), (14, 12))

    def test_metadata_selects_observed_products_without_transferring_other_source_roles(self):
        raw = (ROOT / current.METADATA).read_bytes()
        old = current.predecessor(current.METADATA, raw, profile=self.profile)
        self.assertEqual(current.select_metadata(old), raw)
        self.assertEqual(json.loads(old)['profile'], 'constructor-dispatch-v99')
        self.assertEqual(json.loads(raw)['profile'], current.PROFILE_NAME)
        self.assertEqual(current.constructors.RANK_PIN, current.ndu.OLD_RANK)
        report, declaration, ndu = current.checked_observation(current.default_read, self.profile)
        self.assertEqual(report['products'][current.NORMALIZER], ndu['products']['normalizer'])
        active, retained = (set(self.profile[k]) for k in ('actual_proof_source_reads', 'retained_nonexecuted_proof_declarations'))
        self.assertFalse(active & retained)
        self.assertEqual(active | retained, set(declaration['native_construction']['report']['source_files']))
        self.assertEqual(self.profile['native_authority_paths_added'], [])
        for key in current.FALSE_CLAIMS:
            self.assertIs(self.profile[key], False)

    def test_changed_full_endpoints_and_loaded_execution_are_refused(self):
        for name in current.PATHS:
            raw = (ROOT / name).read_bytes()
            for stage in current.STAGES:
                if name == current.previous.graph_path(stage):
                    raw = current.previous.before_inventory(raw, stage, profile=self.compiler)
            changed = bytearray(raw)
            changed[-1] ^= 1
            for bad in (bytes(changed), raw[:-1], raw + b'\0', bytearray(raw)):
                with self.assertRaises(ValueError):
                    current.predecessor(name, bad, profile=self.profile)
        with patch.object(current, 'factory_hashes', lambda *args, **kwargs: b''):
            with self.assertRaises(ValueError):
                current.load_profile(ROOT)
        with patch.object(current, 'OLD_FACTORY_NORMALIZER', '0' * 64):
            with self.assertRaises(ValueError):
                current.load_profile(ROOT)


if __name__ == '__main__':
    unittest.main()
