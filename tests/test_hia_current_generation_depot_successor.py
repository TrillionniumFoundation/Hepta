"""Ordinary current-root and retained-source coverage."""
from pathlib import Path
import json,unittest
from tools import hia_current_generation_depot_successor as relation
from tools import hia_native_final_proof_consumer_prepare as selected

ROOT=Path(__file__).resolve().parents[1]

class CurrentGenerationDepotTests(unittest.TestCase):
    def test_complete_native_products_bind_all_retained_root_edges(self):
        old,profile=relation.predecessors()
        current=(ROOT/relation.GRAPH).read_bytes()
        before_count,before=relation.parse_graph(old[relation.GRAPH])
        after_count,after=relation.parse_graph(current)
        self.assertEqual((before_count,after_count,len(before),len(after)),(1,1,1867,1867))
        self.assertEqual(sum(row[0]==8 for row in after),578)
        self.assertEqual([row[:3]for row in before],[row[:3]for row in after])
        self.assertEqual([i for i,pair in enumerate(zip(before,after,strict=True))if pair[0]!=pair[1]],
                         [row["node"]for row in profile["literal_edits"]])
        self.assertEqual(len(profile["literal_edits"]),23)
        self.assertEqual(relation.bind_graph(old[relation.GRAPH],relation.STAGE,profile=profile),current)
        prior=json.loads(old[relation.CATALOG]);actual=json.loads((ROOT/relation.CATALOG).read_bytes())
        self.assertEqual(actual["components"][2]["bytes"],5632784)
        self.assertEqual(actual["components"][2]["sha256"],relation.CURRENT_PREPARE["sha256"])
        actual["components"][2].update(relation.HISTORICAL_PREPARE)
        self.assertEqual(actual,prior)
        self.assertFalse(profile["whole_native_delivery_qualified"])

    def test_current_reader_retains_actual_rows_and_nineteen_whole_preimages(self):
        reader=selected.DepotReader(ROOT)
        self.assertEqual(len(reader.current_files),19)
        self.assertEqual(set(reader.current_files),set(selected.DEPOT_CURRENT_PATHS))
        self.assertTrue(selected.checked_depot_preimages(reader.current_files,reader.previous_files))
        for name in selected.DEPOT_CURRENT_PATHS:
            self.assertEqual(reader.physical.rows[name][0],(ROOT/name).read_bytes())
            self.assertEqual(reader.read(name),reader.previous_files[name])
        self.assertEqual(reader.depot_record()["complete_historical_predecessors"],5)
        self.assertEqual(reader.consumer_record()["complete_additional_predecessors"],3)
        self.assertEqual(reader.record()["registered_whole_predecessors"],11)
        reader.verify()

    def test_normal_fixture_adds_five_rows_outside_old_twenty_one(self):
        from tools import qualify_hia_native_final_retained_controls as controls
        capture=controls.original.PhysicalInputs(ROOT)
        old,old_archive,old_verify=controls.current_historical_buffers("bridge-source",capture)
        current,archive,verify=controls.depot_historical_buffers("bridge-source",capture)
        self.assertEqual(len(old),21)
        self.assertEqual(len(current),26)
        self.assertEqual({name:current[name]for name in old},old)
        self.assertEqual(set(current)-set(old),set(selected.DEPOT_PATHS))
        self.assertEqual(archive,old_archive)
        for name in selected.DEPOT_PATHS:
            self.assertEqual(capture.read(name),(ROOT/name).read_bytes())
            self.assertEqual(dict(zip(("bytes","sha256"),capture.rows[name][:2])),
                             relation.pin((ROOT/name).read_bytes()))
        old_verify();verify();capture.verify()

if __name__=="__main__":unittest.main()
