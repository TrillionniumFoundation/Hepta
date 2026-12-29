"""Typed source, full ELF, closed manifests and original native transport controls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import hia_current_worker_typed as typed
from tools import generate_hia_current_worker_typed_manifest as author
from tools import hia_current_worker_native_build as construction
from tools import hia_current_worker_product_child as child
from tools import hia_current_worker_controller_products as controller
from tools import hia_current_worker_producer_prelude as c
from tools import hia_selfhost_process_owner as owner
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding

ROOT = Path(__file__).resolve().parents[1]

def fixture():
    stub = bytearray(128); holes = (4, 16, 28, 40, 52, 64, 80, 96)
    signatures = (b'\xe8',) * 6 + (b'\x48\x8d\x35', b'\xba')
    for hole, signature in zip(holes, signatures, strict=True):
        stub[hole-len(signature):hole] = signature
    binding = (sha256(stub).digest(), len(stub), holes)
    images = tuple(bytes([n+1]) * (11+n) for n in range(6))
    nominal = b'\x7fELF' + bytes(196)
    position = 0
    for index, (hole, raw) in enumerate(zip(holes, (*images, nominal, b''), strict=True)):
        value = len(stub) + position - hole - 4 if index < 7 else len(nominal)
        struct.pack_into('<i' if index < 7 else '<I', stub, hole, value)
        position += len(raw)
    header = bytearray(elf_header()); total = len(header)+len(stub)+sum(map(len,images))+len(nominal)
    struct.pack_into('<2Q', header, 96, total, total)
    binary = bytes(header+stub+b''.join(images)+nominal)
    return binary, images, nominal, binding

def frame(mode=1, previous=None):
    binary, images, nominal, binding = fixture()
    sources = {name: ('complete:' + name).encode() for name in typed.PRODUCT_SOURCES}
    wire = typed.manifest_wire(mode, 176+binding[1], binary, images, nominal,
        b'packer', b'actual compiler', b'original cold report', sources,
        b'complete original nominal construction', previous)
    return wire, binary, images, nominal, binding, sources

class TypedSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binding = read_adapter_binding((ROOT/typed.PACKER).read_bytes(),
                                          (ROOT/typed.ADAPTER).read_bytes(), calls=8)
        cls.document, cls.bounds = author.document(176+cls.binding[1])
    def test_six_original_roles_and_three_products_are_closed(self):
        self.assertEqual(tuple(typed.ROLE_SOURCES), ('facts','types','functions','materializer','exports','primitive'))
        self.assertEqual(typed.PRODUCTS, ('hia-typed-workspace','hia-typed-workspace-nominal.json','hia-typed-workspace.json'))
        self.assertEqual(typed.ROLE_SOURCES['primitive'], 'examples/hia_bootstrap/core_admission.hepta')
    def test_actual_six_role_sources_parse_without_header_changes(self):
        for name in typed.ROLE_SOURCES.values():
            with self.subTest(path=name):
                self.assertTrue(assemble_program((ROOT/name).read_bytes()).as_dict()['functions'])
    def test_original_adapter_has_six_calls_nominal_address_and_length(self):
        self.assertEqual(len(self.binding[2]), 8)
        self.assertLess(176+self.binding[1], 65536)
        with self.assertRaises(ValueError):
            read_adapter_binding((ROOT/typed.PACKER).read_bytes(),(ROOT/typed.ADAPTER).read_bytes()+b'\n',calls=8)
    def test_coordinator_frame_keeps_all_original_lengths_and_reserved_bytes(self):
        _, images, nominal, _ = fixture(); wire = typed.coordinator_wire(images, nominal)
        self.assertEqual(wire, struct.pack('<8s3Q', b'HIATCP06',6,7,4)
            +struct.pack('<7Q',*map(len,images),len(nominal))+bytes(40)+b''.join(images)+nominal)
    def test_coordinator_refuses_incomplete_or_excessive_inputs(self):
        _, images, nominal, _ = fixture()
        for selected, full in ((images[:5],nominal),(images+(b'x',),nominal),
            (list(images),nominal),((b'',)+images[1:],nominal),
            ((b'x'*((1<<20)+1),)+images[1:],nominal),(images,b'x'*176),(images,False)):
            with self.subTest(count=len(selected)), self.assertRaises(ValueError):
                typed.coordinator_wire(selected,full)
    def test_every_expected_elf_byte_and_all_payloads_are_checked(self):
        binary, images, nominal, binding = fixture()
        result=typed.inspect_placement(binary,images,nominal,binding)
        self.assertEqual(result['roles'],6);self.assertEqual(result['nominal_bytes'],len(nominal))
    def test_each_image_and_complete_nominal_tamper_is_rejected(self):
        binary, images, nominal, binding = fixture(); position=176+binding[1]
        for raw in (*images,nominal):
            changed=bytearray(binary);changed[position]^=1
            with self.subTest(position=position),self.assertRaises(ValueError):
                typed.inspect_placement(bytes(changed),images,nominal,binding)
            position+=len(raw)
    def test_all_eight_relocations_and_opaque_stub_bytes_are_checked(self):
        binary, images, nominal, binding=fixture()
        for relative in (*binding[2],110):
            changed=bytearray(binary);changed[176+relative]^=1
            with self.subTest(relative=relative),self.assertRaises(ValueError):
                typed.inspect_placement(bytes(changed),images,nominal,binding)
    def test_elf_permissions_header_and_trailing_bytes_are_rejected(self):
        binary,images,nominal,binding=fixture()
        for at in (18,24,68,96,104,124):
            changed=bytearray(binary);changed[at]^=1
            with self.subTest(offset=at),self.assertRaises(ValueError):
                typed.inspect_placement(bytes(changed),images,nominal,binding)
        with self.assertRaises(ValueError):typed.inspect_placement(binary+b'x',images,nominal,binding)
    def test_binding_extent_and_typed_holes_cannot_be_laundered(self):
        binary,images,nominal,binding=fixture()
        for bad in ((binding[0],True,binding[2]),(binding[0],128,(4,)*8),
                    (binding[0],65536,binding[2]),(binding[0].hex(),128,binding[2])):
            with self.subTest(value=bad[1]),self.assertRaises(ValueError):
                typed.inspect_placement(binary,images,nominal,bad)
    def test_manifest_frame_binds_all_sources_nominal_report_and_actual_outputs(self):
        wire,binary,images,nominal,binding,sources=frame()
        self.assertEqual(len(wire),typed.FRAME_BYTES)
        self.assertEqual(struct.unpack_from('<8s5Q',wire),
                         (b'HIACTM01',1,1,6,len(typed.PRODUCT_SOURCES),304))
        self.assertEqual(wire[typed.CONSTRUCTION_HASH_AT:typed.CONSTRUCTION_HASH_AT+32],
                         sha256(b'complete original nominal construction').digest())
        for i,name in enumerate(typed.PRODUCT_SOURCES):
            at=typed.SOURCE_DIGESTS_AT+i*32;self.assertEqual(wire[at:at+32],sha256(sources[name]).digest())
    def test_second_manifest_requires_exact_first_manifest(self):
        first=typed.expected_manifest(1,frame()[0],304);second=frame(2,first)[0]
        self.assertEqual(second[typed.NOMINAL_MANIFEST_HASH_AT:typed.NOMINAL_MANIFEST_HASH_AT+32],sha256(first).digest())
        for mode,previous in ((1,first),(2,None),(0,None),(True,None)):
            with self.subTest(mode=mode),self.assertRaises(ValueError):frame(mode,previous)
    def test_manifest_reference_has_explicit_current_scope_and_complete_nominal(self):
        wire=frame()[0];raw=typed.expected_manifest(1,wire,304);value=json.loads(raw)
        self.assertEqual(value['schema'],typed.NOMINAL_SCHEMA)
        self.assertEqual(set(value['source_sha256']),set(typed.NOMINAL_SOURCES))
        self.assertIs(value['hosted_backend_registered'],False)
        self.assertIs(value['worker_execution_qualified'],False)
        second=json.loads(typed.expected_manifest(2,frame(2,raw)[0],304))
        self.assertEqual(second['schema'],typed.PRODUCT_SCHEMA)
        self.assertEqual(set(second['source_sha256']),set(typed.PRODUCT_SOURCES))
        self.assertEqual(list(sorted(second['roles'])),sorted(typed.ROLE_SOURCES))
    def test_generated_formatter_obeys_original_compiler_and_workspace_limits(self):
        counts=self.bounds['counts']
        self.assertLessEqual(counts['functions'],128);self.assertLessEqual(counts['blocks'],1536)
        self.assertLessEqual(counts['operations'],8192);self.assertLessEqual(counts['max_function_blocks'],256)
        self.assertLessEqual(self.bounds['workspace_bytes'],16384)
        self.assertLessEqual(self.bounds['maximum_output_bytes'],32768)
        verify_program(self.document)
    def test_complete_generated_hia_round_trip_and_closed_wire(self):
        raw=render_assembly(self.document).encode('ascii')
        self.assertLessEqual(len(raw),1<<20)
        self.assertEqual(assemble_program(raw).as_dict(),verify_program(self.document).as_dict())
        source,_=author.source_program(176+self.binding[1])
        self.assertIn('read_word(s, 32) != '+str(len(typed.PRODUCT_SOURCES)),source)
        self.assertNotIn('source_manifest_template',source)
    def test_read_admission_does_not_dispatch_native(self):
        with patch.object(typed.nominal_producer,'admit',side_effect=ValueError('nominal admission first')) as selected:
            with self.assertRaisesRegex(ValueError,'nominal admission first'):
                typed.admit('/unused',{}, {}, {}, '/nominal')
        self.assertEqual(selected.call_args.args,('/nominal',{}, {}, {}))
    def test_original_native_views_remain_fixed(self):
        self.assertEqual(child.VIEWS['typed-coordinator'],(typed.LIMIT,typed.LIMIT,16384))
        self.assertEqual(child.VIEWS['typed-manifest'],(131072,typed.LIMIT,16384))
        self.assertNotEqual(typed.PREPARED_PATH,typed.RECIPE_PATH)
        self.assertNotEqual(typed.MANIFEST_MAGIC,b'HIATCM01')

def write(path,raw):
    with path.open('xb') as stream:stream.write(raw);os.fchmod(stream.fileno(),0o400)

def native_fixture(root,name,view,native):
    folder=root/name;folder.mkdir(mode=0o700);image=root/(name+'.image.bin');write(image,native)
    wire=frame()[0] if view=='typed-manifest' else typed.coordinator_wire(fixture()[1],fixture()[2])
    write(folder/'input.bin',wire)
    request={'schema':child.SCHEMA,'view':view,'image':str(image),'image_sha256':sha256(native).hexdigest(),
      'input':str(folder/'input.bin'),'input_sha256':sha256(wire).hexdigest(),'output_directory':str(folder)}
    write(folder/'request.json',c.encoded(request))
    result=owner.run_owned([sys.executable,'-I','-S','-B',str(ROOT/construction.CHILD),str(folder/'request.json')],
      cwd=folder,env=construction.ENV,stdout_path=folder/'stdout.bin',stderr_path=folder/'stderr.bin',
      receipt_path=folder/'owner.json',qualification_seconds=20,cleanup_seconds=3)
    write(folder/'OWNER_RETURN.json',c.encoded(result));return folder,image,wire,result

class ActualTypedTransportControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='hia-current-typed-transport-')
        root=Path(cls.temporary.name).resolve()
        cls.coordinator=native_fixture(root,'coordinator','typed-coordinator',bytes.fromhex('b803000000c3'))
        cls.manifest=native_fixture(root,'manifest','typed-manifest',bytes.fromhex('b803000000c3'))
        cls.refused=native_fixture(root,'zero','typed-manifest',bytes.fromhex('31c0c3'))
    @classmethod
    def tearDownClass(cls):cls.temporary.cleanup()
    def check_complete(self,item,view):
        folder,image,wire,result=item
        self.assertEqual(result['status'],'OWNED_PROCESS_COMPLETED');self.assertEqual(result['supervisor_returncode'],0)
        self.assertTrue(result['cleanup']['observed_echild']);self.assertEqual((folder/'output.bin').stat().st_size,typed.LIMIT)
        self.assertEqual((folder/'workspace.bin').stat().st_size,16384)
        capture=controller.Capture();product,evidence=construction.read_call(capture,folder,view,image,
            image.read_bytes(),wire,(ROOT/construction.OWNER).read_bytes())
        self.assertEqual(product,bytes(3));self.assertEqual(evidence['view'],view);capture.close()
    def test_actual_full_coordinator_buffers_and_owner(self):self.check_complete(self.coordinator,'typed-coordinator')
    def test_actual_full_manifest_buffers_and_owner(self):self.check_complete(self.manifest,'typed-manifest')
    def test_actual_zero_result_refusal_and_cleanup(self):
        folder,_,_,result=self.refused;self.assertEqual(result['status'],'QUALIFICATION_FAILED')
        self.assertEqual(result['supervisor_returncode'],1);self.assertTrue(result['cleanup']['observed_echild'])
        self.assertFalse((folder/'CALL.json').exists())

class ActualManifestVMControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        binding=read_adapter_binding((ROOT/typed.PACKER).read_bytes(),(ROOT/typed.ADAPTER).read_bytes(),calls=8)
        cls.prefix=176+binding[1]
        document,_=author.document(cls.prefix)
        cls.program=verify_program(document)
    def wire(self,mode,previous=None):
        _,images,nominal,_=fixture()
        binary=bytes(self.prefix)+b''.join(images)+nominal
        sources={name:('complete:'+name).encode() for name in typed.PRODUCT_SOURCES}
        return typed.manifest_wire(mode,self.prefix,binary,images,nominal,b'packer',b'current compiler',
            b'current cold',sources,b'complete nominal report',previous)
    def invoke(self,wire):
        machine=_Machine(self.program,50_000_000,64<<20,None,256)
        source=_Owner(-1,bytearray(wire));output=_Owner(-2,bytearray([205])*32768)
        workspace=_Owner(-3,bytearray(16384))
        result=machine.invoke(self.program.as_dict()['functions'][0],
            [_View(source,False),_View(output,True),_View(workspace,True)])[0]
        self.assertEqual(bytes(source.data),wire)
        self.assertEqual(len(output.data),32768);self.assertEqual(len(workspace.data),16384)
        return result,bytes(output.data)
    def test_actual_native_manifest_program_both_complete_outputs(self):
        previous=None
        for mode in (1,2):
            wire=self.wire(mode,previous);expected=typed.expected_manifest(mode,wire,self.prefix)
            result,output=self.invoke(wire)
            self.assertEqual(result,len(expected));self.assertEqual(output,expected+b'\xcd'*(32768-len(expected)))
            previous=expected
    def test_actual_manifest_program_refuses_cross_domain_and_missing_source(self):
        wire=self.wire(1)
        for at in (0,8,16,24,32,40,typed.AUTHORITY_AT,typed.CONTRACT_AT,typed.NOMINAL_MANIFEST_HASH_AT):
            changed=bytearray(wire);changed[at]^=1
            with self.subTest(offset=at):
                result,output=self.invoke(bytes(changed))
                self.assertEqual(result,0xffffffff);self.assertEqual(output,b'\xcd'*32768)
        result,output=self.invoke(wire[:-1]);self.assertEqual(result,0xffffffff);self.assertEqual(output,b'\xcd'*32768)

if __name__=='__main__':unittest.main()
