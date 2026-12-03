"""Current reference VM selection preserves the complete original cold domain."""
from pathlib import Path
from hashlib import sha256
import copy,json,struct,tempfile,unittest
from tools import hia_reference_word_cold_profile as current
from tools import generate_hia_cold_toolchain_build as old

ROOT=Path(__file__).resolve().parents[1]
class CurrentReferenceWordColdProfileTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.parent=(ROOT/old.BUNDLE_RECIPE).read_bytes()
  cls.bundle=(ROOT/current.CURRENT_BUNDLE).read_bytes()
  cls.authority=(ROOT/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
  cls.original=current.graph(ROOT,current=False)
  cls.selected=current.graph(ROOT,current=True)
 def test_complete_original_bundle_and_authority_inverses(self):
  self.assertEqual(current.pin(self.parent),current.BUNDLE_PIN)
  self.assertEqual(current.compose_recipe(self.parent),self.bundle)
  self.assertEqual(current.compose_recipe(self.bundle),self.bundle)
  self.assertEqual(current.inverse_recipe(self.bundle),self.parent)
  self.assertEqual(current.pin(current.inverse_authority(self.authority)),current.AUTHORITY_PIN)
  self.assertEqual(current.compose_authority(self.authority),self.authority)
  self.assertEqual(len(json.loads(self.authority)["paths"]),1901)
 def test_original_roots_all_phase_bytes_and_limits_preserved(self):
  self.assertEqual(struct.unpack_from("<3Q",self.bundle,16),(57,60,907))
  end=256+55*384
  self.assertEqual(self.bundle[256:end],self.parent[256:end])
  self.assertEqual(self.bundle[end+768:end+768+60*384],self.parent[end:end+60*384])
  self.assertEqual(self.bundle[40:96],self.parent[40:96])
  self.assertEqual(self.bundle[112:256],self.parent[112:256])
  self.assertEqual(old.phase_sources(self.bundle),old.phase_sources(self.parent))
  self.assertEqual(sha256(old.original_qualification_recipe(self.parent)).hexdigest(),old.ORIGINAL_QUALIFICATION_RECIPE_SHA256)
 def test_only_exact_49_vm_root_bindings_change(self):
  old_start=256+(55+60)*384;new_start=old_start+768;counts={"vm":0,"vm_30m":0}
  for i in range(907):
   before=self.parent[old_start+i*288:old_start+(i+1)*288]
   after=self.bundle[new_start+i*288:new_start+(i+1)*288]
   kind,role=struct.unpack_from("<2Q",before);n=struct.unpack_from("<Q",before,24)[0]
   alias=before[160:160+n].decode()
   expected=next((x for x in current.VM_ROWS if kind==0 and role==x[3] and alias==x[4]),None)
   if expected:
    restored=bytearray(after);struct.pack_into("<Q",restored,8,role)
    self.assertEqual(bytes(restored),before);self.assertEqual(struct.unpack_from("<Q",after,8)[0],expected[0]);counts[alias]+=1
   else:self.assertEqual(after,before)
  self.assertEqual(counts,{"vm":47,"vm_30m":2})
 def test_original_root_phase_other_binding_and_new_root_mutations_refused(self):
  changes=(256+7*384+192,256+33*384+64,256+57*384+100,256+(57+60)*384+24,
           256+55*384+24,256+55*384+64,256+56*384+32,16,96)
  for at in changes:
   bad=bytearray(self.bundle);bad[at]^=1
   with self.subTest(at=at),self.assertRaises(ValueError):current.inverse_recipe(bytes(bad))
  for raw in (self.bundle[:-1],self.bundle+b"\0",b"HIAQBT01"+bytes(248)):
   with self.assertRaises(ValueError):current.inverse_recipe(raw)
 def test_unrelated_authority_partial_extension_and_prepare_mutations_refused(self):
  value=json.loads(self.authority)
  for paths in ([x for x in value["paths"] if x!=current.EXTRA_SOURCES[0]],
                [*value["paths"],"examples/hia_bootstrap/unreviewed.hepta"],
                [x for x in value["paths"] if x!="Makefile"]):
   raw=(json.dumps(dict(value,paths=sorted(paths)),indent=2)+"\n").encode()
   with self.assertRaises(ValueError):current.inverse_authority(raw)
  raw=(ROOT/"tools/hia_native_cold_prepare.py").read_bytes()
  self.assertEqual(current.pin(current.inverse_prepare(raw)),current.PREPARE_PIN)
  for raw in (raw.replace(b"default=\"original\"",b"default=\"guarded-word-v1\""),
              raw.replace(b"qualification_wall_limit_seconds\": 180",b"qualification_wall_limit_seconds\": 181")):
   with self.assertRaises(ValueError):current.inverse_prepare(raw)
 def test_all_original_plan_nodes_are_retained_byte_exact(self):
  self.assertEqual(len(self.original.stages),7);self.assertEqual(len(self.selected.stages),7)
  for before,after in zip(self.original.stages,self.selected.stages):
   self.assertEqual(before.name,after.name)
   if before.name=="complete-vms":
    self.assertEqual(after.p.nodes[:len(before.p.nodes)],before.p.nodes)
    self.assertGreater(len(after.p.nodes),len(before.p.nodes))
    self.assertEqual(after.publications[:len(before.publications)],before.publications)
    self.assertEqual([p["name"] for p in after.publications[len(before.publications):]],
                     ["artifact-055-reference_word_vm","artifact-056-reference_word_vm_30m"])
   else:self.assertEqual(after.p.pack(),before.p.pack())
 def test_all_prior_publications_and_non_target_bindings_retained(self):
  extra={old.artifact(i,name) for i,name,*_ in current.VM_ROWS}
  self.assertEqual([p for p in self.selected.publications if p["name"] not in extra],self.original.publications)
  for before,after in zip(self.original.stages,self.selected.stages):
   def normalize(rows,graph):
    result=[]
    for row in rows:
     row=dict(row)
     if row["kind"]==2:row["index"]=graph.publications[row["index"]]["name"]
     if row.get("source")==current.CURRENT_BUNDLE:row["source"]=old.BUNDLE_RECIPE
     if row.get("source") in current.EXTRA_SOURCES:continue
     result.append(row)
    return result
   self.assertEqual(normalize(before.bindings,self.original),normalize(after.bindings,self.selected))
  self.assertEqual(self.selected.reference_bundle_uses,1)
  self.assertLessEqual(max(len(s.bindings) for s in self.selected.stages),64)
 def test_current_inputs_are_separate_complete_fixed_profiles(self):
  for profile,spec in current.words.PROFILES.items():
   self.assertNotEqual(spec["parent"],spec["output"])
   self.assertEqual(current.pin((ROOT/spec["parent"]).read_bytes()),(spec["bytes"],spec["sha256"]))
   self.assertEqual(current.pin((ROOT/spec["output"]).read_bytes()),current.SOURCE_PINS[profile])
  stage=next(s for s in self.selected.stages if s.name=="complete-vms")
  paths=[b["source"] for b in stage.bindings if b["kind"]==1]
  for spec in current.words.PROFILES.values():
   self.assertIn(spec["parent"],paths);self.assertIn(spec["output"],paths)
  binding=self.selected.stages[-1]
  paths=[b["source"] for b in binding.bindings if b["kind"]==1]
  self.assertIn(current.CURRENT_BUNDLE,paths);self.assertNotIn(old.BUNDLE_RECIPE,paths)
if __name__=="__main__":unittest.main()

