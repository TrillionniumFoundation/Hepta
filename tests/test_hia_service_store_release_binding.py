"""Complete five-source inverses and actual Store release product bindings."""
from __future__ import annotations
import json,os,subprocess,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools import hia_service_store_release_binding as binding
from tools import generate_hia_service_store_admission as admission
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

ROOT=Path(__file__).resolve().parents[1]
BASE='df4baf6c19be5d827dc03704f035e3b09b7446c0'

class StoreReleaseBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths=(admission.SOURCE,admission.PACKER,admission.ADAPTER,binding.METADATA,binding.RECIPE)
        cls.current={p:(ROOT/p).read_bytes() for p in cls.paths}
        cls.original={p:subprocess.check_output(['git','show',BASE+':'+p],cwd=ROOT,timeout=20) for p in cls.paths}
        cls.build=Path(os.environ['HIA_STORE_ADMISSION_BUILD']);cls.wrapper=cls.build.parent/'native-wrapper-v1'

    def test_all_five_complete_inverses_equal_original_git_blobs(self):
        for path in self.paths:
            self.assertEqual(binding.predecessor(path,self.current[path],ROOT),self.original[path])
            self.assertEqual(binding.predecessor(path,self.original[path],ROOT),self.original[path])
        self.assertEqual(binding.generated(ROOT),{p:self.current[p] for p in (binding.METADATA,binding.RECIPE)})

    def test_all_521_operations_and_six_publications_preserved(self):
        old_count,old=parse_graph(self.original[binding.RECIPE]);new_count,new=parse_graph(self.current[binding.RECIPE])
        expected={229,232,235,238,241,244,247,250,287,290,311,314,429,431,436,439,441,442,444}
        self.assertEqual((old_count,new_count,len(old),len(new)),(6,6,521,521))
        self.assertEqual({i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b},expected)
        self.assertEqual([n for n in old if n[0]==7],[n for n in new if n[0]==7])
        for i in set(range(521))-expected:self.assertEqual(old[i],new[i])
        self.assertEqual(self.current[binding.RECIPE],encode_graph(new_count,new))

    def test_actual_native_products_equal_frozen_new_metadata(self):
        metadata=json.loads(self.current[binding.METADATA]);product=next(p for p in metadata['products'] if p['name']==binding.PRODUCT)
        files={'body':self.build/'new_transport.flat','packer_flat':self.build/'new_packer.flat',
               'native_packer':self.wrapper/'new-native-packer','product':self.build/'new-store-unique'}
        for key,path in files.items():self.assertEqual(product[key],binding.pin(path.read_bytes()))
        executable=files['product'].read_bytes()
        self.assertEqual(product['layout']['body_offset'],1717);self.assertEqual(product['layout']['call_hole'],615)
        self.assertEqual(bytes.fromhex(product['layout']['prefix_hex']),executable[:1717])
        _,nodes=parse_graph(self.current[binding.RECIPE]);self.assertEqual(nodes[442][3],executable[:1717])
        self.assertEqual(executable[1717:],files['body'].read_bytes())

    def test_other_five_products_and_all_unrelated_metadata_remain_original(self):
        before=json.loads(self.original[binding.METADATA]);after=json.loads(self.current[binding.METADATA])
        for a,b in zip(before['products'],after['products'],strict=True):
            if a['name']!=binding.PRODUCT:self.assertEqual(a,b)
        self.assertEqual({k:v for k,v in before.items() if k not in ('products','compiled','source_files')},
                         {k:v for k,v in after.items() if k not in ('products','compiled','source_files','store_admission_successor')})
        for key in ('source_files','compiled'):
            changed={p for p in before[key] if before[key][p]!=after[key][p]}
            self.assertEqual(changed,set(self.paths[:3]) if key=='source_files' else set(self.paths[:2]))
            self.assertEqual(set(before[key]),set(after[key]))
        scope=after['store_admission_successor']
        self.assertFalse(scope['whole_release_qualified']);self.assertFalse(scope['whole_cold_qualified'])
        self.assertFalse(scope['whole_installed_qualified']);self.assertFalse(scope['original_native_limits_changed'])

    def test_metadata_changes_cannot_impersonate_exact_successor(self):
        for key in ('stage','native_construction_passed','source_files','products'):
            changed=json.loads(self.current[binding.METADATA]);changed[key]=None
            with self.assertRaises(ValueError):binding.predecessor(binding.METADATA,binding.encoded(changed),ROOT)
        with self.assertRaises(ValueError):binding.predecessor(binding.METADATA,self.current[binding.METADATA]+b'\n',ROOT)

    def test_graph_literals_structure_and_unrelated_operations_are_binding(self):
        count,nodes=parse_graph(self.current[binding.RECIPE])
        for index in (0,229,247,287,311,429,436,441,442,444,446,520):
            changed=list(nodes);op,identity,args,payload=changed[index]
            if payload:payload=bytes([payload[0]^1])+payload[1:]
            elif args:args=(args[0]^1,*args[1:])
            else:identity^=1
            changed[index]=(op,identity,args,payload)
            with self.assertRaises(ValueError):binding.predecessor(binding.RECIPE,encode_graph(count,changed),ROOT)
        for raw in (self.current[binding.RECIPE][:-1],self.current[binding.RECIPE]+b'\0'):
            with self.assertRaises(ValueError):binding.predecessor(binding.RECIPE,raw,ROOT)

    def test_all_three_source_endpoint_mutations_are_rejected(self):
        for path in self.paths[:3]:
            with self.assertRaises(ValueError):binding.predecessor(path,self.current[path]+b'\n',ROOT)
        with self.assertRaises(ValueError):binding.predecessor('unregistered',b'',ROOT)

    def test_complete_predecessor_fixture_has_no_mutable_semantic_fields(self):
        original=(ROOT/binding.PROFILE).read_bytes()
        with TemporaryDirectory(prefix='hia-store-release-fixture-control-') as directory:
            root=Path(directory);path=root/binding.PROFILE;path.parent.mkdir(parents=True)
            variants=[original+b'\n',original[:-1],bytes([original[0]^1])+original[1:]]
            changed=json.loads(original);changed['actual_records']['controls']['record']['skips']=1
            variants.append(binding.encoded(changed))
            for raw in variants:
                path.write_bytes(raw)
                with self.assertRaises(ValueError):binding.profile(root)

if __name__=='__main__':unittest.main()
