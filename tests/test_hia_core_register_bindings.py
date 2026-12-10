"""Complete predecessor, source registration and native role binding controls."""
from pathlib import Path
import re,unittest
from hashlib import sha256
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_register_bindings as h
from tools import generate_hia_core_edit_packer as packer
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_elf_linker import SOURCE as LINK_SOURCE
from tools.hia_native_release_dependencies import read_source_table,read_recipe

class RegisterBindingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words=h.adapter_words(h.ROOT)
        cls.current={path:(h.ROOT/path).read_bytes() for path in (h.APP,h.LINK,h.TABLE)}
        cls.before={h.APP:h.inverse(cls.current[h.APP],'app',cls.words),
                    h.LINK:h.inverse(cls.current[h.LINK],'link',cls.words),
                    h.TABLE:h.table_predecessor(cls.current[h.TABLE])}
    def test_complete_source_owners_round_trip_and_preserve_all_original_functions(self):
        for path,kind in ((h.APP,'app'),(h.LINK,'link')):
            before=self.before[path];after=self.current[path]
            self.assertEqual(sha256(before).hexdigest(),h.BASE_SHA[path])
            self.assertEqual(h.transform(before,kind,self.words),after)
            self.assertEqual(h.inverse(after,kind,self.words),before)
            self.assertEqual(h.inverse(before,kind,self.words),before)
            oldnames=re.findall(rb'^fn (\w+)\(',before,re.M)
            newnames=re.findall(rb'^fn (\w+)\(',after,re.M)
            self.assertEqual(len(newnames)-len(oldnames),1 if kind=='app' else 3)
            retained={'f29'} if kind=='app' else {'source_header','role_part','name_bytes'}
            modified={row[0] for row in (h.APP_COUNTS if kind=='app' else h.LINK_COUNTS)}
            modified.add('f27' if kind=='app' else 'pin_0')
            for rawname in oldnames:
                name=rawname.decode()
                if name in modified:continue
                old=h.function(before.decode(),name).group()
                newname=name+'_before_register' if name in retained else name
                new=h.function(after.decode(),newname).group()
                self.assertEqual(new.replace('fn '+newname+'(','fn '+name+'(',1),old,name)
    def test_every_changed_count_and_digest_word_is_bound(self):
        for path,kind in ((h.APP,'app'),(h.LINK,'link')):
            current=self.current[path].decode()
            changes=list(h.APP_COUNTS if kind=='app' else h.LINK_COUNTS)
            changes += [(('f27' if kind=='app' else 'pin_0'),var,old,new)
                        for var,old,new in zip(h.APP_DIGEST_VARIABLES if kind=='app' else h.LINK_DIGEST_VARIABLES,*self.words[kind],strict=True)]
            for fn,var,old,new in changes:
                with self.subTest(path=path,function=fn,var=var):
                    bad=h.replace_word(current,fn,var,new,new^1).encode()
                    with self.assertRaises(ValueError):h.inverse(bad,kind,self.words)
    def test_original_business_functions_and_wrapper_suffix_cannot_change(self):
        for path,kind in ((h.APP,'app'),(h.LINK,'link')):
            raw=self.current[path];text=raw.decode()
            originals=re.findall(r'^fn (\w+)\(',self.before[path].decode(),re.M)
            for name in originals[:2]+originals[-2:]:
                target=name+'_before_register' if 'fn '+name+'_before_register(' in text else name
                bad=h.replace_function(text,target,lambda b:b.replace('const() {"value":','const() {"value":1',1))
                if bad==text:bad=text.replace('fn '+target+'(','fn changed_'+target+'(',1)
                with self.assertRaises(ValueError):h.inverse(bad.encode(),kind,self.words)
            for bad in (raw+b'\n',raw[:-1],raw.replace(b'_before_register',b'_before_register_changed',1)):
                with self.assertRaises(ValueError):h.inverse(bad,kind,self.words)
    def test_original_packer_policy_full_inverse_matches_complete_fixture(self):
        policy=packer.SOURCE
        changes=[
          (' and tag != REGISTER_PACK_MAGIC',''),
          ('    register = tag == REGISTER_PACK_MAGIC\n',''),
          ('slots = choose(register, 10, choose(wide, 9, choose(extended, 6, 4)))',
           'slots = choose(wide, 9, choose(extended, 6, 4))'),
          ('    if register and (parts != 10 or calls != 12):\n        return 16\n',''),
        ]
        for old,new in changes:
            self.assertEqual(policy.count(old),1);policy=policy.replace(old,new)
        policy=policy.replace('WIDE_PACK_MAGIC',str(packer.WIDE_MAGIC)).replace('EXTENDED_PACK_MAGIC',str(packer.EXTENDED_MAGIC)).replace('PACK_MAGIC',str(packer.MAGIC))
        helpers=LINK_SOURCE[LINK_SOURCE.index('\ndef uint('):]
        before=render_assembly(document(policy+helpers,'core_edit_packer')).encode()
        self.assertEqual(before,(h.ROOT/'tests/fixtures/hia_core_edit_packer_before.hepta').read_bytes())
        self.assertEqual(packer.render().encode(),(h.ROOT/'examples/hia_bootstrap/core_edit/packer.hepta').read_bytes())
    def test_full_source_table_inverse_preserves_every_prior_path_and_publication(self):
        old=read_source_table(self.before[h.TABLE]);new=read_source_table(self.current[h.TABLE])
        self.assertEqual(h.table_transform(self.before[h.TABLE]),self.current[h.TABLE])
        self.assertEqual(new['stages'],old['stages'])
        self.assertEqual(new['publications'],old['publications'])
        self.assertEqual(set(new['sources'])-set(old['sources']),{h.SOURCE})
        self.assertEqual(set(old['sources'])-set(new['sources']),set())
        oldrows=self.before[h.TABLE].decode().splitlines();newrows=self.current[h.TABLE].decode().splitlines()
        def untouched(rows):
            return [r for r in rows if not r.startswith('compile\t3\tnominal-') and 'core_cli/register_relay.hepta' not in r]
        self.assertEqual(untouched(newrows),untouched(oldrows))
        for raw in (self.current[h.TABLE]+b'\n',self.current[h.TABLE].replace(b'register_relay.hepta',b'register_relay_changed.hepta',1),
                    self.current[h.TABLE].replace(b'compile\t3\t',b'compile\t4\t',1)):
            with self.assertRaises(ValueError):h.table_predecessor(raw)
    def test_both_actual_native_roles_and_release_dag_capture_the_same_hia_source(self):
        report=h.checked_release_sources()
        self.assertEqual(report['new_source'],h.SOURCE)
        self.assertIn(h.SOURCE,report['core_recipe']['sources'])
        from tools import build_hia_core_edit as core,build_hia_core_static as static
        self.assertEqual(core.OBJECT_BUILD_IMAGES[h.SOURCE],'build_register_relay')
        self.assertEqual(list(core.OBJECT_BUILD_IMAGES)[-2:],
                         ['examples/hia_bootstrap/core_cli/source_input.hepta',h.SOURCE])
        self.assertEqual(static.source_paths('emit_object',core.PROGRAMS['emit_object'][1])[-1],h.SOURCE)
        self.assertEqual(core.STATIC_RELOCATIONS['tools/hia_core_edit_emit_object.S'][-1],('register_relay',9))
        self.assertEqual(len(core.STATIC_RELOCATIONS['tools/hia_core_edit_emit_object.S']),12)
    def test_full_generated_endpoints_are_readonly_and_original_limits_remain(self):
        def ident(p):
            s=p.stat()
            return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')]
        paths=[h.APP,h.LINK,h.TABLE,h.SOURCE,'examples/hia_bootstrap/source_core_packed_assets.hepta',
               'examples/hia_bootstrap/core_edit/packer.hepta','examples/hia_bootstrap/release_stage_core.hiastd']
        before={p:((h.ROOT/p).read_bytes(),ident(h.ROOT/p)) for p in paths}
        output=h.generated()
        for path,raw in output.items():
            self.assertEqual((h.ROOT/path).read_bytes(),raw,path)
            self.assertLessEqual(len(raw),1<<20)
            if path.endswith('.hepta'):
                text=raw.decode();functions=re.split(r'(?=^fn )',text,flags=re.M)[1:]
                blocks=[len(re.findall(r'^block ',f,re.M)) for f in functions]
                self.assertLessEqual(len(functions),128);self.assertLessEqual(sum(blocks),1536)
                self.assertLessEqual(max(blocks),256)
                self.assertLessEqual(len(re.findall(r'^  [^ ]+.* = ',text,re.M)),8192)
        self.assertEqual(before,{p:((h.ROOT/p).read_bytes(),ident(h.ROOT/p)) for p in paths})
