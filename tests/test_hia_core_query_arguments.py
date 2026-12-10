"""Complete source inverses and actual HIA query argument policy controls."""
from __future__ import annotations
import ctypes,json,os,re,struct,unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_core_query_arguments as author

ROOT=Path(__file__).resolve().parents[1]
def pin(raw):return sha256(raw).hexdigest()

class QueryArgumentBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={p:(ROOT/p).read_bytes() for p in author.BASE_SHA}
        cls.old_adapter=(ROOT/author.FIXTURE).read_bytes()
        cls.words=author.object_words(cls.old_adapter,cls.raw[author.ADAPTER])

    def test_complete_generated_endpoints_and_original_compiler_limits(self):
        self.assertEqual(author.generated(),self.raw)
        for path,raw in self.raw.items():
            self.assertLessEqual(len(raw),1<<20)
            if not path.endswith('.hepta'):continue
            doc=_parse_assembly_document(raw)
            self.assertLessEqual(len(doc['functions']),128)
            self.assertLessEqual(sum(len(f['blocks']) for f in doc['functions']),1536)
            self.assertLessEqual(sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),8192)
            self.assertLessEqual(max(len(f['blocks']) for f in doc['functions']),256)

    def test_all_seventy_existing_query_functions_are_byte_identical(self):
        base=author.source_predecessor(self.raw[author.SOURCE])
        self.assertEqual(pin(base),author.BASE_SHA[author.SOURCE])
        old=base.decode();new=self.raw[author.SOURCE].decode()
        names=re.findall(r'^fn (\w+)\(',old,re.M)
        self.assertEqual(len(names),70)
        self.assertEqual(old.splitlines()[0],new.splitlines()[0])
        for name in names:
            current='f0_before_arguments' if name=='f0' else name
            retained=author.function(new,current).group().replace('fn f0_before_arguments(','fn f0(',1)
            self.assertEqual(retained,author.function(old,name).group(),name)
        self.assertEqual(author.source_transform(base),self.raw[author.SOURCE])

    def test_complete_original_input_pipeline_and_all_resource_constants_survive(self):
        current=self.raw[author.ADAPTER];base=author.adapter_predecessor(current)
        self.assertEqual(base,self.old_adapter)
        self.assertEqual(base.split(b'\nread_input:\n',1)[1],current.split(b'\nread_input:\n',1)[1])
        self.assertEqual(re.findall(rb'^\.equ .+$',base,re.M),re.findall(rb'^\.equ .+$',current,re.M))
        for text in (b'hex_digit:',b'digest_byte:',b'compact_option:',b'agent_query_alias:',
                     b'--agent-compact',b'hia-prepare-agent-edit-query'):
            self.assertNotIn(text,current)
        self.assertEqual(current.count(b'call edit_query_start'),base.count(b'call edit_query_start')+1)
        self.assertEqual(author.adapter_transform(base),current)

    def test_link_policy_changes_exactly_the_eight_existing_complete_digest_words(self):
        base=author.link_predecessor(self.raw[author.LINK],self.words)
        self.assertEqual(pin(base),author.BASE_SHA[author.LINK])
        self.assertEqual(author.link_transform(base,self.words),self.raw[author.LINK])
        old,new=base.decode(),self.raw[author.LINK].decode()
        for variable,before,after in zip(author.DIGEST_VARIABLES,*self.words,strict=True):
            new=author.replace_word(new,'pin_0',variable,after,before)
        self.assertEqual(new,old)

    def test_complete_old_and_new_template_records_are_reproducible(self):
        before=author.template_render(ROOT,self.old_adapter)
        after=author.template_render(ROOT,self.raw[author.ADAPTER])
        self.assertEqual(pin(before),author.BASE_SHA[author.TEMPLATE])
        self.assertEqual(after,self.raw[author.TEMPLATE])

    def test_mutated_full_preimages_and_unrelated_policy_bytes_are_rejected(self):
        for transform,args in ((author.source_predecessor,(self.raw[author.SOURCE]+b'\n',)),
             (author.adapter_predecessor,(self.raw[author.ADAPTER]+b'\n',)),
             (author.link_predecessor,(self.raw[author.LINK]+b'\n',self.words))):
            with self.subTest(transform=transform.__name__):
                with self.assertRaises(ValueError):transform(*args)
        raw=self.raw[author.SOURCE].replace(b'fn query_argument_nibble(',b'fn query_argument_nibblx(',1)
        self.assertNotEqual(raw,self.raw[author.SOURCE])
        with self.assertRaises(ValueError):author.source_predecessor(raw)
        read=Path.read_bytes
        for selected in (author.FIXTURE,author.TEMPLATE):
            def altered(path,chosen=ROOT/selected):
                data=read(path)
                return data+b'\n' if path==chosen else data
            with self.subTest(path=selected),patch.object(Path,'read_bytes',altered):
                with self.assertRaises(ValueError):author.generated()

    def test_existing_recipe_and_source_table_need_no_new_path_or_ordinal(self):
        table=(ROOT/'examples/hia_bootstrap/release_stage_sources.tsv').read_bytes()
        recipe=(ROOT/'examples/hia_bootstrap/release_stage_core.hiastd').read_bytes()
        self.assertEqual(pin(table),'719dbbdfee987004e0ce8bb565384a496efd8b0a9f769c276db77d5c7737420a')
        self.assertEqual(pin(recipe),'769cd8d4ab01939ee36bd72643d5c0e5be935a47be3cee75115b2d8da329eb71')
        fields={field for line in table.decode().splitlines() for field in line.split('\t')}
        for path in author.BASE_SHA:self.assertIn(path.removeprefix('examples/hia_bootstrap/'),fields)

class QueryArgumentNativePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=Path(os.environ['HIA_QUERY_ARGUMENT_NATIVE_IMAGE']).resolve(strict=True)
        cls.output=Path(os.environ['HIA_QUERY_ARGUMENT_NATIVE_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        raw=cls.path.read_bytes()
        cls.captured={p:p.read_bytes() for p in (cls.path,ROOT/author.SOURCE,
          ROOT/'tools/generate_hia_core_query_arguments.py',ROOT/author.ADAPTER,ROOT/author.FIXTURE)}
        cls.image=NativeHiaJsonImage(raw,pin(raw));cls.rows=[]

    @classmethod
    def tearDownClass(cls):
        unchanged=all(path.read_bytes()==raw for path,raw in cls.captured.items())
        (cls.output/'observations.json').write_text(json.dumps({'component_only':True,
         'whole_cold_qualified':False,'source_and_image_unchanged':unchanged,
         'inputs':{str(p):{'bytes':len(raw),'sha256':pin(raw)} for p,raw in cls.captured.items()},
         'native_calls':cls.rows},sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('query policy input changed')

    def frame(self,args=(b'hia-prepare-edit-query',),argc=None):
        data=bytearray(136);data[:8]=author.MAGIC
        struct.pack_into('<Q',data,8,len(args) if argc is None else argc)
        for value,at,n in zip(args,(16,48,64),(32,16,65)):
            raw=(value+b'\0')[:n];data[at:at+len(raw)]=raw
        return bytes(data)

    def call(self,raw,*,outlen=48,worklen=0):
        source=ctypes.create_string_buffer(raw);output=ctypes.create_string_buffer(b'Z'*64,64)
        work=ctypes.create_string_buffer(max(1,worklen))
        code=self.image._entry(source,len(raw),output,outlen,work,worklen)
        self.assertEqual(bytes(source.raw[:len(raw)]),raw)
        self.rows.append({'test':self._testMethodName,'input_bytes':len(raw),'input_sha256':pin(raw),
         'output_bytes':outlen,'workspace_bytes':worklen,'result':code,'output_sha256':pin(output.raw)})
        self.assertEqual(bytes(output.raw[48:]),b'Z'*16)
        return code,bytes(output.raw)

    def good(self,args,mode,diagnostic=0,digest=b'\0'*32):
        code,out=self.call(self.frame(args))
        self.assertEqual(code,0);self.assertEqual(out[:48],struct.pack('<2Q',mode,diagnostic)+digest)

    def bad(self,raw,**limits):
        code,out=self.call(raw,**limits);self.assertEqual(code,64);self.assertEqual(out,b'Z'*64)

    def test_original_three_argument_routes_and_exact_output(self):
        for name in (b'hia-prepare-edit-query',b'hia-prepare-agent-edit-query',b'/tmp/hia-prepare-agent-edit-query'):
            self.good((name,),0)
            self.good((name,b'--agent-compact'),1,int(name==b'hia-prepare-agent-edit-query'))
            self.good((name,b'--agent-compact',bytes(range(32)).hex().encode()),2,
                      int(name==b'hia-prepare-agent-edit-query'),bytes(range(32)))

    def test_every_byte_hex_domain_is_accepted_or_refused_before_output(self):
        base=bytearray(b'0'*64)
        valid=b'0123456789abcdef'
        for at in (0,63):
            for value in range(256):
                text=base.copy();text[at]=value
                raw=self.frame((b'q',b'--agent-compact',bytes(text)))
                if value in valid:
                    self.good((b'q',b'--agent-compact',bytes(text)),2,digest=bytes.fromhex(text.decode()))
                else:self.bad(raw)

    def test_all_digest_positions_preserve_their_independent_nibbles(self):
        for at in range(64):
            value=bytearray(b'0'*64);value[at]=b'0123456789abcdef'[at%16]
            self.good((b'q',b'--agent-compact',bytes(value)),2,digest=bytes.fromhex(value.decode()))

    def test_original_digest_length_and_lowercase_refusals(self):
        for value in (b'',b'a'*63,b'a'*65,b'A'*64,b'f'*63+b'g',b'f'*63+b'/',b'0'*64+b'0'):
            self.bad(self.frame((b'q',b'--agent-compact',value)))
        raw=bytearray(self.frame((b'q',b'--agent-compact',b'a'*64)));raw[135]=1
        self.bad(bytes(raw))

    def test_original_option_matching_is_exact_and_nul_terminated(self):
        for value in (b'',b'--agent-compac',b'--agent-compactx',b'--AGENT-compact',b'x'*16,b'--agent-compact '):
            self.bad(self.frame((b'q',value)))
        self.good((b'q',b'--agent-compact'),1)

    def test_alias_selects_only_the_existing_agent_diagnostics(self):
        exact=b'hia-prepare-agent-edit-query'
        for name in (exact[:-1],exact+b'x',b'/'+exact,b'X'+exact[1:],b'x'*32,exact):
            self.good((name,b'--agent-compact'),1,int(name==exact))
            self.good((name,),0)

    def test_invalid_argc_and_view_extents_do_not_mutate_output(self):
        for argc in (0,4,5,255,1<<32,(1<<64)-1):self.bad(self.frame(argc=argc))
        raw=self.frame((b'q',b'--agent-compact'))
        for n in (0,1,47,49,64):self.bad(raw,outlen=n)
        self.bad(raw,worklen=1)

    def test_other_request_shapes_still_enter_the_complete_original_owner(self):
        original=author.source_predecessor((ROOT/author.SOURCE).read_bytes())
        self.assertEqual(pin(original),author.BASE_SHA[author.SOURCE])
        for raw in (b'',b'{}',self.frame()[:-1],self.frame()+b'\0',b'X'+self.frame()[1:]):
            code,out=self.call(raw)
            self.assertEqual(code,0xfffffffd)
            self.assertEqual(out,b'Z'*64)
