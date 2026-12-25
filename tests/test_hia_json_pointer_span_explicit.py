"""Direct package source, original validator and explicit exact binding refusal controls."""
import hashlib,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from hepta import hia_json_source_positions_native as original
from hepta.hia_json_pointer_span_native import (
    SOURCE,SOURCE_SHA256,NativePositionSelection,NativePointerSpanBinding,BoundNativePointerPositions,
    explicit_native_pointer_positions)
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_local_pure_graph_cli import _LOCAL_PURE_GRAPH_V1
from tools.generate_hia_json_pointer_span import document

class ExplicitJsonPointerSpanSourceTests(unittest.TestCase):
    def test_exact_direct_source_and_original_pointer_owner(self):
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),SOURCE_SHA256)
        self.assertEqual(SOURCE.read_bytes(),render_assembly(document()).encode())
        self.assertEqual(hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest(),
                         '9fcd1f6e68cf14b4c6ea25ec06292807d7663f6a35958cce2d73ef74cc6e767d')
        self.assertEqual(original.PositionedJson._parts('/~~01'),['~~1'])
        with self.assertRaisesRegex(ValueError,'invalid JSON pointer escape'):
            original.PositionedJson._parts('/missing/~x')

    def test_closed_manifest_and_ambient_refusal_before_native_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'manifest.json';path.write_text('{}')
            with patch.object(NativePositionSelection,'__init__',side_effect=AssertionError('must refuse before native map')):
                with self.assertRaises(ValueError):NativePointerSpanBinding(str(path),'0'*64)
                with self.assertRaises(ValueError):NativePointerSpanBinding(str(path),hashlib.sha256(path.read_bytes()).hexdigest())
                with patch.dict(os.environ,{'HEPTA_HIA_JSON_POINTER_SPAN_MANIFEST':''}):
                    with self.assertRaises(ValueError):explicit_native_pointer_positions(b'',b'',manifest_path=str(path),manifest_sha256='0'*64)
                token=_LOCAL_PURE_GRAPH_V1.set(object())
                try:
                    with self.assertRaises(ValueError):NativePointerSpanBinding(str(path),'0'*64)
                finally:_LOCAL_PURE_GRAPH_V1.reset(token)
    def test_exact_binding_and_original_validation_required(self):
        with self.assertRaises(ValueError):BoundNativePointerPositions(object(),b'',b'')
        binding=object.__new__(NativePointerSpanBinding);binding.native=object.__new__(NativePositionSelection)
        with patch.object(NativePointerSpanBinding,'check_files'),patch.object(NativePositionSelection,'pointer',side_effect=AssertionError('invalid arena must not select')):
            with self.assertRaises(ValueError):BoundNativePointerPositions(binding,b'',b'')
