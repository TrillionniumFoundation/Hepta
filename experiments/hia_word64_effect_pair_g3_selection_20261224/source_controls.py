"""Bounded source controls only. No native owner is admitted or executed here."""
from pathlib import Path
import argparse,copy,json,os,subprocess,sys,tempfile,unittest
p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);args=p.parse_args()
ROOT=args.compiler_root.resolve(strict=True);HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import pair_admission as pair
a=pair.current()
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection,compile_workspace as observer
from hepta.hia_agent_assembly import assemble_program
from experiments.hia_compiler_owners_modular.run_bool_consumer import partition,bind_partition
def git(*argv):
 return subprocess.run(["git","-C",str(ROOT),*argv],check=True,capture_output=True,text=True).stdout.strip()
class Controls(unittest.TestCase):
 def test_no_synthetic_context_admission(self):
  with self.assertRaises(ValueError):pair.prepare(None,ROOT,"1"*64,ROOT,"2"*64)
 def test_original_source_root(self):
  self.assertEqual(git("rev-parse","HEAD","HEAD^{tree}").splitlines(),["9a82b6d732ea3458b25f44ca1c5e7a611d092e07","2db532e7d7aeb2adb1ca565801fc9e9afc00a695"])
  self.assertEqual(git("status","--porcelain=v1"),"")
 def test_exact_current_sources_and_closed_driver_inventory(self):
  sources,facts=pair.current_sources(selection)
  self.assertEqual(set(sources),{"frontend","object"})
  self.assertEqual(a.digest(facts.raw),pair.META_PIN)
  raw,captures=pair.snapshot(selection,observer)
  for capture in captures:capture.recheck()
  self.assertEqual(pair.snapshot(selection,observer)[0],raw)
 def test_exact_complete_native_owner_partitions(self):
  sources,_=pair.current_sources(selection)
  for role,src in sources.items():
   w,f=partition(src.raw,"effect_pair_"+role,4);bind_partition(w,f,"effect_pair_"+role,4)
   facts=a.document(f);self.assertEqual(len(facts["budgets"]),4)
   self.assertFalse(facts["original_function_bodies_changed"])
   original=assemble_program(src.raw).as_dict()["functions"]
   actual=[fn for m in a.document(w)["modules"] for fn in m["core"]["functions"]]
   self.assertEqual({fn["name"]:fn for fn in original},{fn["name"]:fn for fn in actual})
 def request(self):
  d={"schema":pair.REQUEST_SCHEMA,"source_root":str(ROOT),"driver_root":str(HERE),"current_driver_root":str(a.HERE),"entry":"f0","namespace":"scope","parts":4,"budgets":dict(a.BUDGETS),**{k:"1"*64 for k in pair.binding_fields()}}
  d.update(frontend_report_sha256="2"*64,object_report_sha256="3"*64,pair_source_metadata_sha256=pair.META_PIN)
  return d
 def test_closed_version_request_and_budget(self):
  good=self.request();pair.validate_request(good,ROOT)
  for k,v in (("schema",pair.original().REQUEST_SCHEMA),("frontend_report_sha256",good["object_report_sha256"]),("pair_source_metadata_sha256","0"*64),("parts",65),("namespace","../unsafe"),("entry","other"),("driver_root",str(ROOT)),("budgets",{"cpu":999})):
   with self.subTest(key=k),self.assertRaises(ValueError):pair.validate_request({**good,k:v},ROOT)
  for k in good:
   bad=copy.deepcopy(good);bad.pop(k)
   with self.subTest(missing=k),self.assertRaises(ValueError):pair.validate_request(bad,ROOT)
 def test_synthetic_metadata_shape_only_not_admission(self):
  old={"owners":[{"role":r,"exact_unchanged":r} for r in ("graph","frontend","object","linker")]}
  origins={r:{"source_sha256":pair.ROLE_PINS[r],"entry":{"image_sha256":"a"*64,"callable_offset":999},"child":{"result":{"linked_image_bytes":1024}},"workspace_sha256":"b"*64} for r in pair.ROLE_KEYS}
  claims={"frontend":"1"*64,"object":"2"*64}
  selected=pair.selection_document(old,"3"*64,origins,claims)
  self.assertEqual(selected["owners"][0],old["owners"][0]);self.assertEqual(selected["owners"][3],old["owners"][3]);self.assertFalse(selected["cold_qualified"])
  self.assertEqual([x["role"] for x in selected["owners"]],["graph","frontend","object","linker"])
  bad=copy.deepcopy(origins);bad["frontend"]["source_sha256"]="0"*64
  with self.assertRaises(ValueError):pair.selection_document(old,"3"*64,bad,claims)
  with self.assertRaises(ValueError):pair.selection_document(old,"3"*64,{"object":origins["object"]},claims)
 def test_no_fake_child_success_or_original_schema(self):
  d=self.request(); raw=observer.canonical(d)
  child={"schema":pair.CHILD_SCHEMA,"status":pair.STATUS,"error":None,"request_sha256":a.digest(raw),**{k:d[k] for k in pair.binding_fields()},"retained_inputs_unchanged":True,"target_image_loaded":False,"target_image_executed":False,"completed_native_calls":10,"observations":[{}]*10}
  # Shape is not execution authority; original physical reconciliation independent.
  pair.validate_child(child,d,raw)
  for k,v in (("schema",pair.original().CHILD_SCHEMA),("completed_native_calls",9),("target_image_loaded",True),("target_image_executed",True),("frontend_report_sha256","f"*64),("retained_inputs_unchanged",False)):
   with self.subTest(key=k),self.assertRaises(ValueError):pair.validate_child({**child,k:v},d,raw)
if __name__=="__main__":
 unittest.main(argv=[sys.argv[0]],verbosity=2)
