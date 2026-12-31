"""Source and full-buffer controls; three real ELF fixtures are not Core products.
Their finite observer requests are explicit fixtures, not installation receipts.
"""
from contextlib import redirect_stdout
from hashlib import sha256
import io,json,os,struct,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program
from tools import hia_current_worker_core_products as product
from tools import hia_current_worker_core_layout as layout
from tools import hia_current_worker_core_static as static
from tools import hia_current_worker_core_kits as kits
from tools import hia_current_worker_core_elf_child as child
from tools import hia_current_worker_producer_prelude as c
from tools.hia_native_adapter_binding import elf_header
ROOT=Path(__file__).resolve().parents[1]

def seed_fixture():
    prefix=bytearray(elf_header()+bytes(80));images=(b'policy'+bytes(7),b'compiler'+bytes(11),b'packer'+bytes(17))
    starts=(len(prefix),len(prefix)+len(images[0]),len(prefix)+len(images[0])+len(images[1]))
    holes=((181,0),(193,0),(205,1),(217,2))
    for at,role in holes:prefix[at-1]=0xe8;struct.pack_into('<i',prefix,at,starts[role]-at-4)
    raw=prefix+b''.join(images);struct.pack_into('<2Q',raw,96,len(raw),len(raw))
    return bytes(raw),images,holes

def executable_fixture(status=0,stderr=False):
    # write(1 or 2,"OK\n",3); exit(status), independent of HIA code generation.
    code=bytearray(bytes.fromhex('b801000000bf01000000488d3500000000ba030000000f05b83c000000bf000000000f05'))
    struct.pack_into('<i',code,13,len(code)-17);struct.pack_into('<I',code,6,2 if stderr else 1)
    struct.pack_into('<I',code,30,status)
    raw=bytearray(elf_header()+code+b'OK\n');struct.pack_into('<2Q',raw,96,len(raw),len(raw));return bytes(raw)

def transport_request(root,image):
    for name,raw in (('selected.elf',image),('input.bin',b'original input')):
        (root/name).write_bytes(raw);(root/name).chmod(0o400)
    request={'schema':child.SCHEMA,'operation':None,'image':str(root/'selected.elf'),'image_sha256':c.digest(image),
      'input':str(root/'input.bin'),'input_sha256':c.digest(b'original input'),'output_directory':str(root)}
    p=root/'request.json';p.write_bytes(c.encoded(request));p.chmod(0o400)
    (root/'owner.json.request.json').write_text(json.dumps({'qualification_seconds':180,'cleanup_seconds':3,'deadline_ns':time.monotonic_ns()+180_000_000_000}))
    return p

class CoreSourceControls(unittest.TestCase):
    def test_exact_five_products(self):
        self.assertEqual(product.PRODUCTS,('hia-emit-object','hia-build-object','hia-import-assembly','hia-prepare-edit-query','hia-worker-scalar-implementation'))
    def test_original_ordinals_are_not_renumbered(self):
        self.assertEqual((static.ROLE_ORDER.index('emit_object')+1,static.ROLE_ORDER.index('import_assembly')+1),(12,9))
        self.assertEqual(tuple(layout.NOMINAL_ADAPTER_ROLES[p][1] for p in product.LINK_ADAPTERS),(1,0,15,12))
    def test_all_declared_physical_sources_and_original_hia_parse(self):
        self.assertEqual(len(product.SOURCE_INPUTS),len(set(product.SOURCE_INPUTS)))
        for path in product.SOURCE_INPUTS:
            with self.subTest(path=path):
                raw=(ROOT/path).read_bytes();self.assertTrue(raw)
                if path.endswith('.hepta'):self.assertTrue(assemble_program(raw).as_dict()['functions'])
    def test_current_core_and_five_packed_images(self):
        self.assertIn('examples/hia_bootstrap/core_admission.hepta',product.payloads('build_object'))
        self.assertIn('examples/hia_bootstrap/core_nominal_build_hash.hepta',product.payloads('build_object'))
        self.assertNotIn('examples/hia_bootstrap/core_nominal_report_json.hepta',product.payloads('build_object'))
        self.assertEqual(len(layout.PACKED_BUILD_IMAGES),5)
    def test_unselected_cli_roles_refuse(self):
        for name in ('dispatch','apply','publish_query','publish_batch','',None):
            with self.subTest(name=name),self.assertRaises(ValueError):product.payloads(name)
    def test_source_bundle_binds_complete_pairs(self):
        src={'x.hepta':b'original','y.hepta':b'full source'};images={'x.hepta':b'image1','y.hepta':b'image2'}
        wire=kits.source_bundle(src,images);self.assertEqual(kits.compiled_sources(wire,src),images)
        self.assertEqual(struct.unpack_from('<3Q',wire),(kits.MAGIC,4,0))
    def test_source_bundle_rejects_aliases_types_and_capacity(self):
        for src in ({'../x':b'x'},{'/x':b'x'},{'a'*124:b'x'},{'x':b''},{'x':False},{'x':b'x'*((1<<20)+1)}):
            with self.subTest(src_type=type(src)),self.assertRaises(ValueError):kits.source_bundle(src)
    def test_source_directory_refuses_mode_source_tail_and_duplicate(self):
        src={'x':b'abcd'};wire=kits.source_bundle(src,{'x':b'image'})
        wrong=bytearray(wire);struct.pack_into('<Q',wrong,32,0o500)
        for raw,wanted in ((wire+b'x',src),(wire[:-1],src),(bytes(wrong),src),(wire,{'x':b'abce'}),(wire,{'q':b'abcd'}),(wire[:24]+wire[24:53]*2,src)):
            with self.subTest(length=len(raw)),self.assertRaises(ValueError):kits.compiled_sources(raw,wanted)
    def test_complete_seed_template_and_four_calls(self):
        raw,images,holes=seed_fixture();binding=kits.template_binding(raw,images)
        self.assertEqual(binding[1],holes);self.assertIsInstance(kits.verify_kit(raw,binding,images),dict)
    def test_custom_kit_checks_every_header_stub_and_image_byte(self):
        raw,images,_=seed_fixture();prefix,holes=kits.template_binding(raw,images)
        actual=(b'newpolicy',b'newcompiler'*3,b'newpacker'*2)
        changed=bytearray(prefix);starts=(len(prefix),len(prefix)+len(actual[0]),len(prefix)+len(actual[0])+len(actual[1]))
        for at,role in holes:struct.pack_into('<i',changed,at,starts[role]-at-4)
        changed+=b''.join(actual);struct.pack_into('<2Q',changed,96,len(changed),len(changed))
        kits.verify_kit(bytes(changed),(prefix,holes),actual)
        for at in (0,96,177,181,len(prefix),len(changed)-1):
            bad=bytearray(changed);bad[at]^=1
            with self.subTest(offset=at),self.assertRaises(ValueError):kits.verify_kit(bytes(bad),(prefix,holes),actual)
    def test_missing_or_extra_seed_call_refuses(self):
        raw,images,_=seed_fixture();changed=bytearray(raw);changed[180]=0
        with self.assertRaises(ValueError):kits.template_binding(bytes(changed),images)
        changed=bytearray(raw);at=230;changed[at-1]=0xe8;struct.pack_into('<i',changed,at,256-at-4)
        with self.assertRaises(ValueError):kits.template_binding(bytes(changed),images)
    def test_compile_cache_only_within_one_session_and_every_source_rechecked(self):
        calls=[]
        class Fake:
            def compile(self,label,name):calls.append((label,name));return Path('/held'),b'actual'
        obj=kits.NativeKits.__new__(kits.NativeKits);obj.session=Fake();obj.images={}
        observed=[];obj.source=lambda name:observed.append(name)
        self.assertEqual(obj.compile('x'),obj.compile('x'));self.assertEqual(len(calls),1);self.assertEqual(observed,['x','x'])
        other=kits.NativeKits.__new__(kits.NativeKits);other.session=Fake();other.images={};other.source=lambda n:None
        other.compile('x');self.assertEqual(len(calls),2)
    def test_capture_refuses_source_drift(self):
        obj=kits.NativeKits.__new__(kits.NativeKits)
        obj.session=SimpleNamespace(held={'x':b'original'},capture=SimpleNamespace(read=lambda p:b'drift'),sources={'x':c.digest(b'original')})
        with self.assertRaises(ValueError):obj.source('x')
    def test_static_complete_alignment_and_images(self):
        stub=bytearray(24);stub[3]=0xe8;images=(b'full-one',b'full-two')
        body=bytearray(stub);struct.pack_into('<i',body,4,len(body)-8)
        body+=images[0];body.extend(bytes(-len(body)%8));body+=images[1]
        header=bytearray(elf_header());struct.pack_into('<2Q',header,96,len(header)+len(body),len(header)+len(body))
        binary=bytes(header+body);layout.check_placement(binary,stub,[(4,0)],images)
        for at in (176,180,len(binary)-1):
            bad=bytearray(binary);bad[at]^=1
            with self.subTest(offset=at),self.assertRaises(ValueError):layout.check_placement(bytes(bad),stub,[(4,0)],images)
    def test_native_codec_requires_full_round_trip(self):
        codec=static.ReleaseCodec.__new__(static.ReleaseCodec);codec.executable=lambda mode,capacity:mode
        codec.call=lambda program,operation,wire:b'packed' if program==1 else b'wrong'
        with self.assertRaises(ValueError):codec.compress(b'original',100)
    def test_read_admission_does_not_execute(self):
        with patch.object(product,'_open',return_value='retained') as opened:
            self.assertEqual(product.admit('out',{}, {}, {},'nom','safe'),'retained');self.assertFalse(opened.call_args.kwargs['execute'])
    def test_original_native_window_and_flat_transport(self):
        self.assertEqual((child.NATIVE_SECONDS,child.OWNER_SECONDS),(120,180))
        source=(ROOT/kits.DRIVER).read_text();self.assertIn('api.compile_stage(session.folder,label,packer_path,wire)',source)
        self.assertIn('compiled_sources(built,sources)==independent',source)
        self.assertNotIn("'sources',",source);self.assertNotIn('proof_subject=True',source)
    def test_input_bound_alias_and_duplicate_keys(self):
        with self.assertRaises(ValueError):child.unique([('x',1),('x',2)])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/'input';p.write_bytes(b'original');p.chmod(0o400)
            raw,physical=child.read(p,20);self.assertEqual(raw,b'original');self.assertEqual(physical['st_size'],8)
            with self.assertRaises(ValueError):child.read(p,7)
            link=p.with_name('alias');link.symlink_to(p)
            with self.assertRaises(ValueError):child.read(link,20)
    def test_complete_window_is_reserved_before_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();req=transport_request(root,executable_fixture())
            (root/'owner.json.request.json').write_text(json.dumps({'qualification_seconds':180,'cleanup_seconds':3,'deadline_ns':time.monotonic_ns()+122_000_000_000}))
            with patch.object(child.subprocess,'run',side_effect=AssertionError('must not dispatch')),self.assertRaises(ValueError):child.run(req)

class ActualELFTransportControls(unittest.TestCase):
    def test_real_sealed_elf_complete_output_and_input(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=transport_request(root,executable_fixture());out=io.StringIO()
            with redirect_stdout(out):self.assertEqual(child.run(p),0)
            self.assertEqual((root/'output.bin').read_bytes(),b'OK\n');self.assertEqual((root/'input.bin').read_bytes(),b'original input')
            receipt=json.loads((root/'CALL.json').read_bytes());self.assertEqual(receipt['seal_mask'],15)
            self.assertTrue(receipt['complete_selected_elf_rechecked']);self.assertEqual(receipt['native_seconds'],120)
    def test_real_nonzero_elf_refusal_retains_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=transport_request(root,executable_fixture(status=7))
            with self.assertRaises(ValueError):child.run(p)
            self.assertEqual((root/'output.bin').read_bytes(),b'OK\n');self.assertFalse((root/'CALL.json').exists())
    def test_real_stderr_refusal_retains_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=transport_request(root,executable_fixture(stderr=True))
            with self.assertRaises(ValueError):child.run(p)
            self.assertEqual((root/'native-stderr.bin').read_bytes(),b'OK\n');self.assertFalse((root/'CALL.json').exists())

class OriginalProductReadBoundControls(unittest.TestCase):
    """Real file publication/read admission; these fixtures are not Safe products."""
    def published(self,root,raw):
        path=root/'hia-safe-core-prove';path.write_bytes(raw);path.chmod(0o500)
        capture=c.modules()[1].Capture()
        session=product.construction.Session.__new__(product.construction.Session)
        session.folder=root;session.execute=False;session.capture=capture
        session.products={};session.expected=set()
        session.publish('hia-safe-core-prove',raw)
        selected=SimpleNamespace(capture=capture,report={'product':session.products['hia-safe-core-prove']})
        return selected,path

    def test_complete_published_bytes_reuse_the_original_small_and_wide_bounds(self):
        for size in (257,c.CAPACITY-1,c.CAPACITY+1,8<<20):
            with self.subTest(size=size),tempfile.TemporaryDirectory() as d:
                raw=bytes((size%251,))*size;selected,path=self.published(Path(d).resolve(),raw)
                original=dict(selected.capture.limits)
                self.assertEqual(original[str(path)],max(c.CAPACITY,size))
                self.assertEqual(product._safe_prover(selected),raw)
                self.assertEqual(selected.capture.limits,original)
                selected.capture.close()

    def test_original_pinned_reader_reproduces_the_actual_bound_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            raw=b'complete held fixture'*31;selected,path=self.published(Path(d).resolve(),raw)
            original=dict(selected.capture.limits)
            with self.assertRaisesRegex(ValueError,'input read bound changed'):
                selected.capture.pinned(selected.report['product'])
            self.assertEqual(product._safe_prover(selected),raw)
            self.assertEqual(selected.capture.limits,original)
            selected.capture.close()

    def test_existing_capture_does_not_authorize_a_changed_explicit_pin(self):
        with tempfile.TemporaryDirectory() as d:
            selected,path=self.published(Path(d).resolve(),b'complete original bytes')
            reference=selected.report['product'];original=dict(selected.capture.limits)
            changed=({**reference,'bytes':reference['bytes']+1},{**reference,'bytes':True},
                     {**reference,'sha256':'0'*64},{**reference,'sha256':'invalid'},
                     {**reference,'mode':0o500})
            for ref in changed:
                with self.subTest(ref=ref),self.assertRaises(ValueError):
                    product._safe_prover(SimpleNamespace(capture=selected.capture,report={'product':ref}))
            self.assertEqual(selected.capture.limits,original)
            selected.capture.close()

    def test_same_bytes_replacement_keeps_the_original_physical_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();raw=b'same bytes, different inode'
            selected,path=self.published(root,raw)
            replacement=root/'replacement';replacement.write_bytes(raw);replacement.chmod(0o500)
            os.replace(replacement,path)
            with self.assertRaises(ValueError):product._safe_prover(selected)
            with self.assertRaises(ValueError):selected.capture.close()

    def test_modified_and_grown_held_products_still_refuse(self):
        for replacement in (b'changed bytes',b'original bytes plus growth'):
            with self.subTest(replacement=replacement),tempfile.TemporaryDirectory() as d:
                selected,path=self.published(Path(d).resolve(),b'original bytes')
                original=dict(selected.capture.limits)
                path.chmod(0o700);path.write_bytes(replacement);path.chmod(0o500)
                with self.assertRaises(ValueError):product._safe_prover(selected)
                self.assertEqual(selected.capture.limits,original)
                with self.assertRaises(ValueError):selected.capture.close()

    def test_unrelated_read_bound_and_symlink_do_not_become_admitted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();path=root/'actual';raw=b'actual fixture';path.write_bytes(raw)
            capture=c.modules()[1].Capture();capture.read(path,limit=8<<20)
            reference=c.pin(path,raw);selected=SimpleNamespace(capture=capture,report={'product':reference})
            with self.assertRaisesRegex(ValueError,'input read bound changed'):product._safe_prover(selected)
            capture.close()
            alias=root/'alias';alias.symlink_to(path)
            with self.assertRaises(ValueError):
                product._safe_prover(SimpleNamespace(capture=c.modules()[1].Capture(),report={'product':c.pin(alias,raw)}))
