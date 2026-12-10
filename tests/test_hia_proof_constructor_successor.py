"""Retained whole-graph and explicit metadata successor controls."""
import json,struct,unittest
from pathlib import Path
from tools import hia_proof_constructor_successor as h
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

class ProofConstructorSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.read=staticmethod(lambda path:(h.ROOT/path).read_bytes())
        cls.current=cls.read(h.RECIPE)
        cls.before=h.predecessor(cls.current,cls.read)
        cls.raw,cls.record=h.metadata(cls.read)

    def test_complete_current_graph_round_trips_to_original_author(self):
        self.assertEqual(h.forward(self.before,self.read),self.current)
        self.assertEqual(h.predecessor(self.before,self.read),self.before)
        self.assertEqual(h.generated(self.read)[h.RECIPE],self.current)

    def test_all_original_nodes_and_edges_survive_exactly(self):
        published,before=parse_graph(self.before);after_published,after=parse_graph(self.current)
        self.assertEqual((published,len(before),after_published,len(after)),(4,935,4,943))
        changed={i for i,_,_,_ in h.constants()}
        self.assertEqual(changed,{909,912,918,921})
        for i,node in enumerate(before[:-1]):
            with self.subTest(node=i):
                if i not in changed:self.assertEqual(after[i],node)
                else:self.assertEqual(after[i][:3],node[:3])
        self.assertEqual(after[942],(7,0,(589,593),before[-1][3]))
        self.assertEqual(after[934:942],h.metadata_nodes(self.raw,before[926]))

    def test_current_metadata_cannot_relabel_historical_semantics(self):
        record=self.record;build=record['native_construction']['report']
        self.assertEqual(record['original_semantic_groups_status'],'historical-not-transferred')
        self.assertEqual(record['historical_semantic_group_count'],20)
        self.assertFalse(record['successor_semantics_qualified'])
        self.assertFalse(record['whole_native_release_qualified'])
        self.assertEqual(build['native_call_count'],52)
        self.assertFalse(build['original_semantic_groups_rerun'])
        self.assertEqual(h.pin(self.read(h.OLD_METADATA)),h.CONSTANTS['old_metadata'])

    def test_actual_constructor_and_facade_preserve_original_resource_limits(self):
        p=self.record['current_products']
        self.assertGreater(p['hia-nominal-constructor']['bytes'],h.CONSTANTS['old_normalizer']['bytes'])
        self.assertLessEqual(p['hia-nominal-constructor']['bytes'],8388608)
        self.assertLessEqual(p['hia-rank-public-proof.bin']['bytes'],16777216)
        self.assertLessEqual(len(self.current),1048576)
        self.assertTrue(self.record['native_construction']['report']['fixed_resource_limits_unchanged'])

    def test_each_product_length_and_hash_mutation_is_rejected(self):
        publications,nodes=parse_graph(self.current)
        for index,handle,old,new in h.constants():
            with self.subTest(node=index):
                changed=list(nodes);v=bytearray(new);v[-1]^=1;changed[index]=(12,handle,(),bytes(v))
                with self.assertRaises(ValueError):h.predecessor(encode_graph(publications,changed),self.read)
        pubs,nodes=parse_graph(self.before);changed=list(nodes);n=changed[910];changed[910]=(8,0,(571,574),b'')
        with self.assertRaises(ValueError):h.forward(encode_graph(pubs,changed),self.read)

    def test_original_business_comparison_and_capture_mutations_are_rejected(self):
        pubs,nodes=parse_graph(self.current)
        for i in (0,1,2,888,894,897,903,906,910,913,919,922,926,930,933):
            with self.subTest(node=i):
                changed=list(nodes);op,handle,args,payload=changed[i]
                if args:args=(*args[:-1],args[-1]^1)
                else:payload=payload+b'\0'
                changed[i]=(op,handle,args,payload)
                with self.assertRaises(ValueError):h.predecessor(encode_graph(pubs,changed),self.read)

    def test_all_new_metadata_operations_are_required(self):
        pubs,nodes=parse_graph(self.current)
        for i in range(934,942):
            with self.subTest(node=i):
                changed=list(nodes);op,handle,args,payload=changed[i]
                if payload:payload=bytes([payload[0]^1])+payload[1:]
                elif args:args=(*args[:-1],args[-1]^1)
                else:handle^=1
                changed[i]=(op,handle,args,payload)
                with self.assertRaises(ValueError):h.predecessor(encode_graph(pubs,changed),self.read)
        with self.assertRaises(ValueError):h.predecessor(encode_graph(pubs,nodes[:934]+nodes[942:]),self.read)

    def test_complete_metadata_and_historical_metadata_are_both_required(self):
        for name in (h.METADATA,h.OLD_METADATA):
            raw=self.read(name)
            for changed in (raw[:-1],raw+b'\n',bytes([raw[0]^1])+raw[1:]):
                with self.subTest(path=name,size=len(changed)):
                    reader=lambda path,changed=changed,name=name:changed if path==name else self.read(path)
                    with self.assertRaises(ValueError):h.metadata(reader)

    def test_resource_table_complete_inverse_and_refusals(self):
        table=self.read(h.SOURCE_TABLE);before=h.source_table_predecessor(table)
        self.assertEqual(h.source_table_forward(before),table)
        self.assertEqual(h.source_table_forward(table),table)
        self.assertEqual(table.count(h.CONSTANTS['resource_row'].encode()),1)
        for bad in (table+b'\n',table.replace(b'\t18\t',b'\t19\t',1),table+h.CONSTANTS['resource_row'].encode()):
            with self.assertRaises(ValueError):h.source_table_predecessor(bad)

    def test_unknown_truncated_or_empty_graphs_are_rejected(self):
        for raw in (b'',self.before[:-1],self.current[:-1],self.current+b'\0'):
            with self.assertRaises(ValueError):h.predecessor(raw,self.read)
