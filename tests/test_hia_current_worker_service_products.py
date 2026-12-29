"""Original Service-slot evidence and prepared-publication interface controls.

All child records below are synthetic refusal fixtures; no native product is
constructed or executed and these controls do not grant installation scope.
"""
from contextlib import contextmanager
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_current_worker_service_products as p
from tools.hia_current_worker_controller_products import Capture

@contextmanager
def fixture():
    with tempfile.TemporaryDirectory() as temporary:
        root=Path(temporary).resolve();image=b'actual fixture image';source=b'full pack frame';product=b'bounded fixture product'
        predecessor=root/'packer.image.bin';predecessor.write_bytes(image);label='pack-00';runner='a'*64
        output=product+b'\xa5'*(p.c.CAPACITY-len(product))
        request={'format':'flat-x86-64','image':str(predecessor),'image_sha256':p.c.digest(image),
          'source':str(root/(label+'.input.bin')),'source_sha256':p.c.digest(source),'capacity':p.c.CAPACITY,
          'workspace_size':p.c.CAPACITY,'workspace_fill':0,'output':str(root/(label+'.output.bin'))}
        child={'status':'returned','abi_status':0,'core_u32':len(product),'result_u64':len(product),
          'return_encoding':'zero-extended-u32','source_unchanged':True,'forbidden_compiler_modules_loaded':[],
          'limits':copy.deepcopy(p.c.LIMITS),'source_sha256':p.c.digest(source),'image_sha256':p.c.digest(image),
          'output_sha256':p.c.digest(output)}
        receipt={**child,'case':label,'input_sha256':p.c.digest(source),'input_bytes':len(source),
          'artifact_sha256':p.c.digest(image),'format':'flat-x86-64','runner_sha256':runner,'wall_elapsed_ns':1}
        for suffix,raw in {'.input.bin':source,'.output.bin':output,'.request.json':p.c.encoded(request),
          '.stdout.log':p.c.encoded(child),'.stderr.log':b'', '.receipt.json':p.c.encoded(receipt)}.items():
            (root/(label+suffix)).write_bytes(raw)
        yield root,label,predecessor,image,source,runner,product

def read(values,capture=None):return p.pack_stage(capture or Capture(),*values[:-1])
def update(root,suffix,**fields):
    path=root/('pack-00'+suffix);value=json.loads(path.read_bytes());value.update(fields);path.write_bytes(p.c.encoded(value))

class ServiceProductsControls(unittest.TestCase):
    def test_complete_original_pack_receipt_and_full_output(self):
        with fixture() as v:
            capture=Capture();product,receipt,output,files=read(v,capture)
            self.assertEqual(product,v[-1]);self.assertEqual(len(output),1<<20)
            self.assertEqual(set(files),set(p.SUFFIXES));self.assertEqual(len(capture.held),7);capture.close()
    def test_original_compile_only_fields_are_not_pack_receipts(self):
        with fixture() as v:
            update(v[0],'.receipt.json',produced_image='invented')
            with self.assertRaises(ValueError):read(v)
    def test_original_wall_bound_is_not_extended(self):
        for wall in (True,0,20_000_000_000):
            with fixture() as v:
                update(v[0],'.receipt.json',wall_elapsed_ns=wall)
                with self.assertRaises(ValueError):read(v)
    def test_original_one_mib_and_child_resource_bounds(self):
        for key,value in (('output_capacity',8<<20),('address_bytes',512<<20),('cpu_seconds',11),('workspace_bytes',2<<20)):
            with fixture() as v:
                limits={**p.c.LIMITS,key:value}
                for suffix in ('.stdout.log','.receipt.json'):update(v[0],suffix,limits=limits)
                with self.subTest(key=key),self.assertRaises(ValueError):read(v)
    def test_return_types_status_and_high_bits_remain_exact(self):
        for change in ({'abi_status':False},{'abi_status':1},{'core_u32':True},{'result_u64':1<<32},
          {'source_unchanged':1},{'return_encoding':'u64'},{'status':'unknown'}):
            with fixture() as v:
                for suffix in ('.stdout.log','.receipt.json'):update(v[0],suffix,**change)
                with self.subTest(change=change),self.assertRaises(ValueError):read(v)
    def test_full_output_tail_cannot_be_rehashed(self):
        with fixture() as v:
            target=v[0]/'pack-00.output.bin';raw=target.read_bytes()[:-1]+b'X';target.write_bytes(raw)
            for suffix in ('.stdout.log','.receipt.json'):update(v[0],suffix,output_sha256=p.c.digest(raw))
            with self.assertRaises(ValueError):read(v)
    def test_short_output_does_not_pass_original_checker(self):
        with fixture() as v:
            target=v[0]/'pack-00.output.bin';raw=target.read_bytes()[:-1];target.write_bytes(raw)
            for suffix in ('.stdout.log','.receipt.json'):update(v[0],suffix,output_sha256=p.c.digest(raw))
            with self.assertRaises(ValueError):read(v)
    def test_stream_mismatch_missing_and_nonempty_stderr(self):
        for suffix,raw in (('.stderr.log',b'warning'),('.input.bin',b'changed')):
            with fixture() as v:
                (v[0]/('pack-00'+suffix)).write_bytes(raw)
                with self.assertRaises(ValueError):read(v)
        with fixture() as v:
            (v[0]/'pack-00.stderr.log').unlink()
            with self.assertRaises((OSError,ValueError)):read(v)
    def test_child_receipt_and_request_are_independent(self):
        with fixture() as v:
            update(v[0],'.stdout.log',core_u32=1)
            with self.assertRaises(ValueError):read(v)
        with fixture() as v:
            update(v[0],'.request.json',capacity=8<<20)
            with self.assertRaises(ValueError):read(v)
    def test_captured_evidence_changed_after_observation_is_refused(self):
        with fixture() as v:
            capture=Capture();read(v,capture);path=v[0]/'pack-00.output.bin';path.write_bytes(path.read_bytes())
            with self.assertRaises(ValueError):capture.close()
    def test_same_bytes_replacement_is_not_original_custody(self):
        with fixture() as v:
            capture=Capture();read(v,capture);path=v[0]/'pack-00.output.bin';new=v[0]/'replacement';new.write_bytes(path.read_bytes());new.replace(path)
            with self.assertRaises(ValueError):capture.close()
    def test_flat_entry_is_not_a_packer_stage(self):
        with fixture() as v:
            args=list(v);args[1]='pack-04'
            with self.assertRaises(ValueError):read(args)
    def test_unknown_or_outside_stage_does_not_read(self):
        for label in ('../pack-00','pack-99',False):
            with fixture() as v:
                args=list(v);args[1]=label
                with self.assertRaises(ValueError):read(args)
    def test_all_eleven_exact_plain_products_have_prelude_pins(self):
        class Selected:
            records={n:{'bytes':200+i,'sha256':f'{i+1:064x}'} for i,n in enumerate(p.PRODUCTS)}
            def recheck(self):pass
        r=p.ServiceProducts.prelude(Selected());self.assertEqual(len(p.PRODUCTS),11)
        self.assertEqual(tuple(r.published),p.PRODUCTS);self.assertEqual(set(r.imports),set(p.INPUT_NAMES.values()))
        self.assertEqual(sum(op==9 for op,_,_,_ in r.nodes),11)
    def test_bad_current_context_never_starts_original_builder(self):
        with (patch.object(p.c,'current_context',side_effect=ValueError('wrong source')),
              patch.object(p.original,'build',side_effect=AssertionError('no product dispatch'))):
            with self.assertRaisesRegex(ValueError,'wrong source'):p.build('/unused',{}, {}, {})
    def test_no_installation_or_recovery_authority_is_granted(self):
        for name in ('worker_installation_qualified','worker_recovery_qualified','service_slot_invocation_qualified'):
            self.assertIs(p.SCOPE[name],False)
        self.assertEqual(p.c.CAPACITY,1<<20);self.assertIs(p.SCOPE['original_receipts_rewritten'],False)

if __name__=='__main__':unittest.main()
