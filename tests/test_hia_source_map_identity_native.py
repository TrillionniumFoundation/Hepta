"""Original source-map semantics against actual pinned native selections."""
from copy import deepcopy
from hashlib import sha256
import os
import struct
import unittest
from unittest.mock import patch
from hepta.hia_source_map import (_source_name, _source_name_reference,
    source_map_document, _source_map_document_reference)
from hepta.hia_source_map_identity_native import (SELECTOR,HASH_SELECTOR,NAME_ERROR,installed_identity)

TEST_IDENTITY = 'HEPTA_HIA_SOURCE_MAP_IDENTITY_TEST_MANIFEST'
TEST_HASH = 'HEPTA_HIA_SOURCE_MAP_IDENTITY_TEST_HASH_MANIFEST'


@unittest.skipUnless(os.environ.get(TEST_IDENTITY) and os.environ.get(TEST_HASH),'actual native identity and SHA256 manifests required')
class ActualNativeSourceMapIdentityTests(unittest.TestCase):
    def setUp(self):
        self.selection={SELECTOR:os.environ[TEST_IDENTITY],HASH_SELECTOR:os.environ[TEST_HASH]}
        self.env=patch.dict(os.environ,self.selection);self.env.start();self.addCleanup(self.env.stop)

    def test_name_exact_codepoints_and_boundaries(self):
        class Subclass(str): pass
        names=['',None,0,False,Subclass('x'),'\x00','\x1f','\x20','\x7f','\x85','\ufeff','\ud800','\udfff','\U0010ffff','a'*4096,'a'*4097,'😀'*4096,'😀'*4097,'😀\r\n','\x1f'+'x'*4095]
        names.extend(chr(i) for i in range(256))
        for name in names:
            with self.subTest(name=repr(name)[:100]):
                try:expected=_source_name_reference(name)
                except ValueError as error:
                    with self.assertRaisesRegex(ValueError,NAME_ERROR):_source_name(name)
                else:self.assertIs(_source_name(name),expected)

    def test_actual_source_bytes_digest_nodes_and_metadata(self):
        rows=[{'path':'/functions/0','line':1,'nested':{'x':[1,2]}}, {'path':'/functions/0'}]
        wires=[b'',b'\0',b'a\r\n',b'\xff\xfe\x80',('原文😀\r\n').encode()]
        wires.extend(bytes((i%256 for i in range(n))) for n in (55,56,63,64,65,119,120,127,128,129,4096))
        for raw in wires:
            for name in ('x.hepta','原文😀','\ud800'):
                expected=_source_map_document_reference(raw,name,'core',rows)
                with patch('hepta.hia_source_map.sha256',side_effect=AssertionError('foreign payload SHA called')):
                    got=source_map_document(raw,name,'core',rows)
                self.assertEqual(got,expected)
                self.assertEqual(got['source_sha256'],sha256(raw).hexdigest())
                self.assertIs(got['mapping_grants_admission'],False)
                got['nodes'][0]['nested']['x'].append(3)
                self.assertEqual(rows[0]['nested']['x'],[1,2])

    def test_original_actual_assembly(self):
        from tests.test_hia_source_map import SOURCE
        from hepta.hia_agent_assembly import assemble_program_with_map
        raw=SOURCE.replace('\n','\r\n').encode()
        with patch.dict(os.environ,{k:v for k,v in os.environ.items() if k!=SELECTOR},clear=True):
            core_ref,ref=assemble_program_with_map(raw,source_name='原文.hepta')
        core,got=assemble_program_with_map(raw,source_name='原文.hepta')
        self.assertEqual(core.sha256,core_ref.sha256);self.assertEqual(got,ref)

    def test_refusal_no_fallback(self):
        with patch('hepta.hia_source_map._source_map_document_reference',side_effect=AssertionError('fallback')):
            with patch.dict(os.environ,{HASH_SELECTOR:''}):
                with self.assertRaisesRegex(ValueError,'requires selected SHA256'):
                    source_map_document(b'abc','x','core',[])
            with self.assertRaisesRegex(ValueError,'byte profile'):
                source_map_document(bytearray(b'abc'),'x','core',[])
            with self.assertRaisesRegex(ValueError,NAME_ERROR):
                source_map_document(b'abc','\x00','core',[])

    def test_raw_native_invalid_and_short_transaction(self):
        from hepta.hia_json_preflight_native import ctypes
        image=installed_identity(self.selection[SELECTOR])
        cases=[(b'',256,0xffffffff),(struct.pack('<Q',4)+struct.pack('<I',0x110000),256,0xffffffff),(struct.pack('<Q',3)+b'abc',256,0xffffffff),(struct.pack('<Q',4)+b'a\0\0\0',1,0xfffffffe)]
        for raw,cap,expected in cases:
            src=ctypes.create_string_buffer(raw);out=ctypes.create_string_buffer(b'Z'*256);work=ctypes.create_string_buffer(1)
            before=out.raw
            self.assertEqual(image._checked_default_entry(src,len(raw),out,cap,work,1),expected)
            self.assertEqual(out.raw,before);self.assertEqual(src.raw[:len(raw)],raw)
