"""Closed explicit developer route source resource and no-entry boundary controls."""
import hashlib,inspect,unittest
from pathlib import Path
from unittest.mock import patch
from hepta import hia_author_final_bytes_native as final
from hepta import hia_original_author_flat_final_native as route
from hepta import hia_original_author_source_envelope_native as envelope
from hepta import hia_author_short_circuit_polarity_native as polarity

class TestFlatOriginalFinalNative(unittest.TestCase):
    def test_exact_direct_non_agent_sources(self):
        for spec in final._SPECS.values():
            self.assertEqual(hashlib.sha256((Path(final.__file__).parent/spec['source_file']).read_bytes()).hexdigest(),spec['source_sha256'])
        self.assertEqual(hashlib.sha256(polarity.SOURCE.read_bytes()).hexdigest(),polarity.SOURCE_SHA256)
    def test_wrong_new_fixed_manifest_before_input_access(self):
        with patch.object(final,'regular_bytes',side_effect=AssertionError('read before exact fixed manifest digest')):
            for role in final._SPECS:
                with self.assertRaises(ValueError):
                    final._admit_fixed_leaf(role,None,'0'*64)
        with patch.object(route,'regular_bytes',side_effect=AssertionError('read before exact renderer digest')):
            with self.assertRaises(ValueError):
                route._admit_renderer(None,'0'*64)
    def test_closed_original_source_before_admission(self):
        fn=route.document_original_flat_author_final_native
        kwargs={k:None for k in inspect.signature(fn).parameters if k not in ('gen','source')}
        with patch.object(route,'_admit_final_set',side_effect=AssertionError('entered before exact source')):
            with self.assertRaises(ValueError):fn(None,source=b'wrong',**kwargs)
    def test_named_polarity_both_absent_before_delegate(self):
        fn=envelope.document_original_source_layout_envelope_operation_json_verify_bytes_polarity
        kwargs={k:None for k in inspect.signature(fn).parameters if k not in ('gen','source')}
        with patch.object(envelope,'_document_original_source_layout_envelope',side_effect=AssertionError('explicit new polarity route fallback')):
            with self.assertRaises(ValueError):fn(None,source=b'not selected',**kwargs)
    def test_fixed_final_pairs_before_flat_author_entry(self):
        fn=route.document_original_flat_author_final_native
        kwargs={k:None for k in inspect.signature(fn).parameters if k not in ('gen','source')}
        kwargs.update(polarity_manifest='not-entered',polarity_manifest_sha256='not-entered')
        from tools import generate_hia_selfhost as gen
        exact=gen.source_program(byte_word_io=False).encode('ascii')
        self.assertEqual(hashlib.sha256(exact).hexdigest(),route.SOURCE_SHA256)
        with patch.object(route,'document_original_source_layout_envelope_operation_json_verify_bytes_polarity',side_effect=AssertionError('flat author entered before new final pins')):
            with self.assertRaises(ValueError):fn(gen,source=exact,**kwargs)

if __name__=='__main__':unittest.main()
