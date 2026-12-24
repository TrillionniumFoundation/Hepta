"""Actual explicit developer v3 diagnostic reason; no program execution."""
from copy import deepcopy
import ctypes
import json
import os
from pathlib import Path
import struct
import unittest
from hashlib import sha256
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program,diagnose_assembly,_admit_assembly_document
from hepta.hia_program import verify_program,HIAProgramRejected
from hepta.hia_core_opcode_diagnostic_v3 import OpcodeV3Selection,decode_v3
from hepta.hia_core_admission_native import scratch_sizes
from hepta.hia_core_diagnostic_protocol import TRAILER_BYTES,NONE

MANIFEST='HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_PIN'
PARSER='HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_PARSER'
SOURCE='''hia-asm.v1 hepta.hia.program.v8 scoped
fn f(x:u32) -> (u32) effects() entry(entry)
block entry(x:u32)
  one:u32 = const() {"value":1}
  y:u32 = int.add.wrap(x,one)
  ret(y)
end
'''
def wire(doc):return json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
def error(call):
    try:call()
    except HIAProgramRejected as exc:return exc
    raise AssertionError('invalid Core admitted')
def fields(exc):return exc.code,str(exc),exc.location,exc.related_values


class SourceOpcodeV3Tests(unittest.TestCase):
    def test_native_source_is_exact_and_v1_v2_registry_unchanged(self):
        from tools.generate_hia_core_opcode_diagnostic_v3 import generate_source
        from hepta.hia_core_opcode_diagnostic_v3 import SOURCE,SOURCE_SHA256
        from hepta import hia_native_helpers as original
        self.assertEqual(generate_source(),SOURCE.read_bytes())
        self.assertEqual(sha256(SOURCE.read_bytes()).hexdigest(),SOURCE_SHA256)
        self.assertFalse(any('OPCODE_V3' in str(name) for name in original.HELPERS))

    def test_default_path_does_not_map_experimental_image(self):
        from hepta.hia_core_opcode_diagnostic_v3 import NativeCoreAdmissionOpcode3
        with patch.object(NativeCoreAdmissionOpcode3,'_result_v3',side_effect=AssertionError('experimental owner called by default')):
            doc=assemble_program(SOURCE).as_dict();verify_program(doc)
            doc['functions'][0]['blocks'][0]['ops'][1]['op']='unknown_opcode'
            self.assertEqual(error(lambda:verify_program(doc)).code,'E_HIA_OPCODE')


@unittest.skipUnless(os.environ.get(MANIFEST),'actual developer v3 manifest required')
class ActualOpcodeV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(os.environ[MANIFEST]);cls.selection=OpcodeV3Selection(str(path),sha256(path.read_bytes()).hexdigest());cls.image=cls.selection.image

    def test_unknown_opcode_ascii_unicode_empty_args_and_duplicates(self):
        base=assemble_program(SOURCE).as_dict()
        for op in ('unknown_opcode','未知','','with space','control\tname','quote"\\','🚀'):
            for args in (['x','one'],[],['x','x']):
                doc=deepcopy(base);ins=doc['functions'][0]['blocks'][0]['ops'][1];ins['op']=op;ins['args']=args
                expected=error(lambda:verify_program(doc))
                self.assertEqual(expected.code,'E_HIA_OPCODE')
                with (patch('hepta.hia_program._verify_function',side_effect=AssertionError('host body')),
                      patch('hepta.hia_opcodes.opcode_spec',side_effect=AssertionError('host opcode'))):
                    actual=error(lambda:self.selection.admit(wire(doc)))
                self.assertEqual(fields(actual),fields(expected));self.assertEqual(actual.native_diagnostic_reason,2)
                self.assertEqual(actual.native_location['value'],op);self.assertEqual(actual.native_related_values,tuple(args))

    def test_precedence_and_existing_ssa_reason(self):
        doc=assemble_program(SOURCE).as_dict();ins=doc['functions'][0]['blocks'][0]['ops'][1];ins['op']='unknown_opcode';ins['args'][1]='missing'
        expected=error(lambda:verify_program(doc));actual=error(lambda:self.selection.admit(wire(doc)))
        self.assertEqual(fields(actual),fields(expected));self.assertEqual(actual.native_diagnostic_reason,1)
        from tools.hia_word_memory_cases import foreign_program
        doc=foreign_program();doc['schema']='hepta.hia.program.v8'
        expected=error(lambda:verify_program(doc));result=self.image._result_v3(wire(doc))
        self.assertEqual(expected.code,'E_HIA_OPCODE');self.assertEqual(result[0],0xfffffff0);self.assertEqual(result[3],0)
        self.assertIn('requires HIA program v9',str(expected))
        actual=error(lambda:self.selection.admit(wire(doc)));self.assertEqual(actual.code,expected.code);self.assertNotEqual(str(actual),str(expected))

    def test_valid_and_unchanged_nonopcode_status(self):
        doc=assemble_program(SOURCE).as_dict();self.selection.admit(wire(doc));self.assertEqual(self.image._result_v3(wire(doc)),(0,None,(),0))
        bad=deepcopy(doc);bad['functions'][0]['blocks'][0]['ops'][1]['attrs']={'unknown':True}
        expected=error(lambda:verify_program(bad));actual=error(lambda:self.selection.admit(wire(bad)))
        self.assertEqual(actual.code,expected.code);self.assertEqual(self.image._result_v3(wire(bad))[3],0)

    def test_raw_trailer_rejects_wrong_reason_context_and_preserves_bytes(self):
        doc=assemble_program(SOURCE).as_dict();doc['functions'][0]['blocks'][0]['ops'][1]['op']='unknown_opcode';raw=wire(doc)
        size,arena_size=scratch_sizes(len(raw));state=ctypes.create_string_buffer(size);arena=ctypes.create_string_buffer(arena_size);source=ctypes.create_string_buffer(raw)
        status=self.image._entry(source,len(raw),state,size,arena,arena_size);self.assertEqual(status,0xfffffff0)
        expected=state.raw;self.assertEqual(decode_v3(state,arena,len(raw),status)[2],2);self.assertEqual(state.raw,expected)
        base=size-TRAILER_BYTES
        for offset,value in ((8,2),(152,9),(64,NONE),(32,4),(128,NONE),(104,0)):
            altered=ctypes.create_string_buffer(expected,len(expected));struct.pack_into('<Q',altered,base+offset,value);before=altered.raw
            with self.subTest(offset=offset),self.assertRaises(RuntimeError):decode_v3(altered,arena,len(raw),status)
            self.assertEqual(altered.raw,before)
        self.assertEqual(source.raw[:len(raw)],raw)

    @unittest.skipUnless(os.environ.get('HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_V2_PIN'),'actual original v2 manifest required')
    def test_original_v2_native_behavior_remains_distinct(self):
        from hepta.hia_core_ssa_diagnostic_v2 import LocalPureSsaBinding
        path=Path(os.environ['HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_V2_PIN']);v2=LocalPureSsaBinding(str(path),sha256(path.read_bytes()).hexdigest()).image
        base=assemble_program(SOURCE).as_dict()
        self.assertEqual(v2._result_v2(wire(base)),self.image._result_v3(wire(base)))
        bad=deepcopy(base);bad['functions'][0]['blocks'][0]['ops'][1]['op']='unknown_opcode'
        expected=error(lambda:verify_program(bad));old=error(lambda:v2.admit(wire(bad)));new=error(lambda:self.selection.admit(wire(bad)))
        self.assertEqual(old.code,new.code);self.assertNotEqual(fields(old),fields(expected));self.assertEqual(fields(new),fields(expected))
        self.assertEqual(v2._result_v2(wire(bad))[3],0);self.assertEqual(self.image._result_v3(wire(bad))[3],2)
        bad['functions'][0]['blocks'][0]['ops'][1]['args'][1]='missing'
        self.assertEqual(v2._result_v2(wire(bad)),self.image._result_v3(wire(bad)))
        self.assertEqual(fields(error(lambda:v2.admit(wire(bad)))),fields(error(lambda:self.selection.admit(wire(bad)))))
        from tools.hia_word_memory_cases import foreign_program
        known=foreign_program();known['schema']='hepta.hia.program.v8'
        self.assertEqual(v2._result_v2(wire(known)),self.image._result_v3(wire(known)))

    def test_manifest_identity_and_explicit_scope_refusals(self):
        import tempfile
        path=Path(os.environ[MANIFEST]);raw=path.read_bytes();doc=json.loads(raw)
        with self.assertRaises(ValueError):OpcodeV3Selection(str(path),'0'*64)
        with patch.dict(os.environ,{'HEPTA_HIA_UNREGISTERED_MANIFEST':str(path)}):
            with self.assertRaises(ValueError):OpcodeV3Selection(str(path),sha256(raw).hexdigest())
            with self.assertRaises(ValueError):self.selection.admit(wire(assemble_program(SOURCE).as_dict()))
        with tempfile.TemporaryDirectory() as temp:
            temp=Path(temp);image=(path.parent/doc['image_path']).read_bytes();(temp/'image.bin').write_bytes(image)
            for key,value in (('schema','bad'),('source_sha256','0'*64),('image_sha256','0'*64),('compiler_sha256','bad'),('compiler_sha256','0'*64)):
                candidate=dict(doc,image_path='image.bin');candidate[key]=value
                pin=temp/'manifest.json';pin.write_bytes(wire(candidate))
                with self.subTest(key=key),self.assertRaises(ValueError):OpcodeV3Selection(str(pin),sha256(pin.read_bytes()).hexdigest())
            pin.write_bytes(wire(dict(doc,image_path='image.bin')))
            selected=OpcodeV3Selection(str(pin),sha256(pin.read_bytes()).hexdigest())
            (temp/'image.bin').write_bytes(bytes([image[0]^1])+image[1:])
            with self.assertRaises(ValueError):selected.admit(wire(assemble_program(SOURCE).as_dict()))

    @unittest.skipUnless(os.environ.get(PARSER),'actual original parser manifest required')
    def test_paired_native_parser_position_and_core_diagnostic_relay(self):
        from hepta.hia_assembly_core_native import installed_frontend
        from hepta.hia_assembly_source_positions import decode_positions
        parser=installed_frontend(os.environ[PARSER])
        # This is a direct developer composition test, not a public or Agent
        # wrapper selection. Original assembly diagnostic materialization is
        # exercised with the actual native v3 refusal in place of verify_program.
        sources=[SOURCE.replace('int.add.wrap','unknown_opcode'),SOURCE.replace('int.add.wrap(x,one)','unknown_opcode(x,x)'),SOURCE.replace('int.add.wrap','unknown_opcode').replace('\n','\r\n')]
        for source in sources:
            raw=source.encode();name='opcode.hepta';expected=diagnose_assembly(raw,source_name=name)
            core_wire,positions=parser.render_with_positions(raw);locations=decode_positions(raw,positions);document=json.loads(core_wire)
            def native_verify(received):
                self.assertEqual(received,document);self.selection.admit(core_wire);raise AssertionError('negative unexpectedly admitted')
            with patch('hepta.hia_agent_assembly.verify_program',side_effect=native_verify),patch('hepta.hia_agent_assembly._parse_assembly_document',side_effect=AssertionError('host parser')):
                refusal=error(lambda:_admit_assembly_document(document,raw,locations,source_name=name))
            from hepta.hia_diagnostics import assembly_rejection
            self.assertEqual(assembly_rejection(refusal),expected)


if __name__=='__main__':unittest.main()
