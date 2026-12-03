"""Complete predecessor domains and explicit current frontend construction."""
from pathlib import Path
from hashlib import sha256
import json
import struct
import unittest
from tools import generate_hia_cold_toolchain_build as original
from tools import hia_reference_word_cold_profile as reference
from tools import hia_front_inline_cold_profile as current
from tools import hia_native_front_inline_prepare as prepare
from tools import hia_native_cold_prepare as prior_prepare
from tests.hia_front_inline_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
RetainedReferenceTopologyTests = scope("test_hia_reference_word_cold_profile.py")["CurrentReferenceWordColdProfileTests"]

class CurrentFrontendColdProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = (ROOT/reference.CURRENT_BUNDLE).read_bytes()
        cls.bundle = (ROOT/current.CURRENT_BUNDLE).read_bytes()
        cls.authority = (ROOT/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
        cls.prior = current.graph(ROOT,current=False)
        cls.selected = current.graph(ROOT,current=True)

    def test_complete_predecessor_recipe_and_authority_inverses(self):
        self.assertEqual(current.pin(self.parent), current.BUNDLE_PIN)
        self.assertEqual(current.compose_recipe(self.parent), self.bundle)
        self.assertEqual(current.compose_recipe(self.bundle), self.bundle)
        self.assertEqual(current.inverse_recipe(self.bundle), self.parent)
        self.assertEqual(current.pin(current.inverse_authority(self.authority)), current.AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(self.authority), self.authority)
        self.assertEqual(len(json.loads(self.authority)["paths"]), 1910)
        original55 = reference.inverse_recipe(current.inverse_recipe(self.bundle))
        self.assertEqual(current.pin(original55),reference.BUNDLE_PIN)
        self.assertEqual(sha256(original.original_qualification_recipe(original55)).hexdigest(),original.ORIGINAL_QUALIFICATION_RECIPE_SHA256)

    def test_all_57_roots_and_sixty_phase_bytes_are_retained(self):
        self.assertEqual(struct.unpack_from("<3Q",self.bundle,16),(59,60,907))
        end = 256 + 57*384
        self.assertEqual(self.bundle[256:end],self.parent[256:end])
        self.assertEqual(self.bundle[end+768:end+768+60*384],self.parent[end:end+60*384])
        self.assertEqual(self.bundle[40:96],self.parent[40:96])
        self.assertEqual(self.bundle[112:256],self.parent[112:256])
        self.assertEqual(original.phase_sources(self.bundle),original.phase_sources(self.parent))

    def test_only_exact_104_frontend_aliases_change(self):
        old_start=256+(57+60)*384
        counts={"assembly":0,"projector":0}
        for i in range(907):
            before=self.parent[old_start+i*288:old_start+(i+1)*288]
            after=self.bundle[old_start+768+i*288:old_start+768+(i+1)*288]
            kind,role=struct.unpack_from("<2Q",before)
            size=struct.unpack_from("<Q",before,24)[0]
            alias=before[160:160+size].decode()
            expected=next((row for row in current.FRONT_ROWS if kind==0 and role==row[2] and alias==row[3]),None)
            if expected:
                inverse=bytearray(after);struct.pack_into("<Q",inverse,8,role)
                self.assertEqual(bytes(inverse),before)
                self.assertEqual(struct.unpack_from("<Q",after,8)[0],expected[0])
                counts[alias]+=1
            else:
                self.assertEqual(after,before)
        self.assertEqual(counts,{"assembly":52,"projector":52})

    def test_changed_prior_or_current_bundle_fields_are_refused(self):
        for at in (16,96,256+7*384+192,256+53*384+64,256+55*384+32,
                   256+57*384+24,256+58*384+64,256+59*384+104,256+(59+60)*384+8):
            bad=bytearray(self.bundle);bad[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):current.inverse_recipe(bytes(bad))
        for raw in (self.bundle[:-1],self.bundle+b"\0",b"HIAQBT01"+bytes(248)):
            with self.assertRaises(ValueError):current.inverse_recipe(raw)

    def test_partial_same_count_and_unrelated_authority_changes_are_refused(self):
        value=json.loads(self.authority)
        variants=[dict(value,paths=value["paths"][:-1]),
                  dict(value,paths=sorted([*value["paths"],"examples/hia_bootstrap/undeclared.hepta"])),
                  dict(value,paths=sorted([p for p in value["paths"] if p!=current.EXTRA_SOURCES[0]]+[current.EXTRA_SOURCES[0]+".relabel"]))]
        for changed in variants:
            with self.assertRaises(ValueError):current.inverse_authority((json.dumps(changed,indent=2)+"\n").encode())
        with self.assertRaises(ValueError):current.inverse_authority(self.authority+b"\n")

    def test_every_prior_plan_node_publication_and_binding_is_preserved(self):
        self.assertEqual(len(self.prior.stages),7);self.assertEqual(len(self.selected.stages),7)
        additional={original.artifact(index,name) for index,name,*_ in current.FRONT_ROWS}
        self.assertEqual([row for row in self.selected.publications if row["name"] not in additional],self.prior.publications)
        for before,after in zip(self.prior.stages,self.selected.stages):
            self.assertEqual(before.name,after.name)
            if before.name=="complete-vms":
                self.assertEqual(after.p.nodes[:len(before.p.nodes)],before.p.nodes)
                self.assertEqual(after.bindings[:len(before.bindings)],before.bindings)
                self.assertEqual(after.publications[:len(before.publications)],before.publications)
                self.assertEqual([row["name"] for row in after.publications[len(before.publications):]],sorted(additional))
                self.assertGreater(len(after.p.nodes),len(before.p.nodes))
            else:
                self.assertEqual(before.p.pack(),after.p.pack())
                def normalize(rows,build):
                    result=[]
                    for row in rows:
                        item=dict(row)
                        if item["kind"]==2:item["index"]=build.publications[item["index"]]["name"]
                        if item.get("source")==current.CURRENT_BUNDLE:item["source"]=reference.CURRENT_BUNDLE
                        result.append(item)
                    return result
                self.assertEqual(normalize(before.bindings,self.prior),normalize(after.bindings,self.selected))
        self.assertEqual(self.selected.front_bundle_uses,1)
        self.assertEqual(self.selected.reference_bundle_uses,0)
        self.assertLessEqual(max(len(s.bindings) for s in self.selected.stages),64)

    def test_all_ten_selected_frontends_use_fresh_cold_backend_calls(self):
        stage=self.selected.stages[3]
        prior=self.prior.stages[3]
        self.assertEqual(stage.name,"complete-vms")
        expected=[current.front.selected_role(role) for role in current.front.PARENTS]
        calls={row["label"]:row for row in stage.p.describe() if row["operation"]==5}
        for role in expected:
            self.assertNotIn(role,prior.flats)
            self.assertIn(original.BOOT+role+".hepta",[row["source"] for row in stage.bindings if row["kind"]==1])
            self.assertEqual(calls[role+":independent-cold-bulk-word-machine-emission"]["args"][0],stage.seeds["cold-bulk-word"])
        self.assertEqual(len(current.EXTRA_SOURCES),9)

    def test_prior_preparation_bytes_globals_and_complete_AST_are_retained(self):
        before=dict(vars(prior_prepare))
        function=prepare.preparation_function()
        self.assertEqual(current.pin(Path(prior_prepare.__file__).read_bytes()),current.PREPARE_PIN)
        self.assertEqual(vars(prior_prepare),before)
        self.assertIsNot(function.__globals__,vars(prior_prepare))
        self.assertEqual({key for key in before if function.__globals__[key] is not before[key]},{"main"})
        self.assertEqual(current.pin(reference.inverse_prepare(Path(prior_prepare.__file__).read_bytes())),reference.PREPARE_PIN)

if __name__=="__main__":
    unittest.main()
