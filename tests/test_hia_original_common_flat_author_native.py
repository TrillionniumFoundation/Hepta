"""Source/installed fixed common route exact resource and new named pre-entry guards."""
import hashlib,inspect,unittest
from pathlib import Path
from unittest.mock import patch
from hepta import hia_original_author_source_envelope_native as envelope
from hepta import hia_original_author_flat_final_native as final
from hepta import hia_author_graph_materialization_native as graph

class TestOriginalCommonFlatAuthor(unittest.TestCase):
    def test_original_v2_and_graph_direct_source_pins(self):
        for spec in graph._SPECS.values():
            self.assertEqual(hashlib.sha256((Path(graph.__file__).parent/spec['source_file']).read_bytes()).hexdigest(),spec['source_sha256'])
        source=Path(graph.__file__).parent/'hia_author_expression_plan_return_v2.hepta'
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),'c3c390c350e484b2322cdd6f78ccce2d3db5665d1b8a23d6d91b95bb215fca84')
    def test_named_common_graph_pair_absent_before_delegation(self):
        fn=envelope.document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph
        args={k:None for k in inspect.signature(fn).parameters if k not in ('gen','source')}
        args.update(polarity_manifest='not-entered',polarity_manifest_sha256='not-entered')
        with patch.object(envelope,'_document_original_source_layout_envelope',side_effect=AssertionError('missing graph pair delegated')):
            with self.assertRaises(ValueError):fn(None,source=b'not-selected',**args)
    def test_closed_wrong_materializer_manifest_before_read(self):
        with patch.object(graph,'regular_bytes',side_effect=AssertionError('read before exact materializer manifest pin')):
            for role in graph._SPECS:
                with self.assertRaises(ValueError):graph._admit_fixed_leaf(role,None,'0'*64)
    def test_common_final_wrong_source_before_any_admission(self):
        fn=final.document_original_flat_author_final_v2_graph_native
        args={k:None for k in inspect.signature(fn).parameters if k not in ('gen','source')}
        with patch.object(final,'_admit_final_set',side_effect=AssertionError('admitted before exact original source')):
            with self.assertRaises(ValueError):fn(None,source=b'wrong',**args)
if __name__=='__main__':unittest.main()
