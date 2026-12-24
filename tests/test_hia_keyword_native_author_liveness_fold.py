"""Explicit developer keyword route; ordinary source and native entry boundaries."""
from pathlib import Path
import ast,unittest
from unittest.mock import patch
from tools import generate_hia_selfhost_keyword_modules as keyword,generate_hia_selfhost as legacy
from hepta import hia_author_liveness_native as live,hia_author_constant_fold_native as fold
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
ROOT=Path(__file__).resolve().parents[1]
def forbidden(*a,**k):raise AssertionError('unexpected native selection/fallback')
class NativeKeywordAuthorSourceTests(unittest.TestCase):
 def test_ordinary_three_sources_unchanged_without_native(self):
  with patch.object(live,'_admit',forbidden),patch.object(fold,'_admit',forbidden),patch.object(fold,'fold_authoring_constants_native',forbidden):
   result=keyword.generate(check=True)
  self.assertEqual(set(result),{'initializer','semantic','packer','table'})
  self.assertEqual([result[k]['functions'] for k in keyword.SOURCE_PATHS],[8,126,10])
 def test_selected_exact_component_domain_and_argument_relay(self):
  selection={'liveness_manifest':'live','liveness_manifest_sha256':'l'*64,'fold_manifest':'fold','fold_manifest_sha256':'f'*64};observed=[]
  def selected(nodes,module,**given):
   self.assertEqual(given,selection);observed.append((module,len(nodes),nodes[0].name));return 'document',('liveness',),'fold'
  with patch.object(keyword,'lower_native_liveness_fold',selected),patch.object(keyword,'lower',forbidden):
   for component in keyword.SOURCE_PATHS:self.assertEqual(keyword.document_native_liveness_fold(component,**selection),('document',('liveness',),'fold'))
   with self.assertRaisesRegex(ValueError,'unknown keyword component'):keyword.document_native_liveness_fold('unknown',**selection)
  self.assertEqual([(a,b) for a,b,_ in observed],[('selfhost_keyword_table',8),('selfhost_keyword_core',126),('selfhost_keyword_bundle_packer',10)])
 def test_explicit_selected_routes_do_not_fall_back(self):
  selection={'liveness_manifest':'live','liveness_manifest_sha256':'a'*64,'fold_manifest':'fold','fold_manifest_sha256':'b'*64}
  nodes=ast.parse('def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    return 0\n').body;baseline=keyword.lower(nodes,'fixture');seen=[]
  def compact(doc,**given):
   self.assertEqual(given['liveness_manifest'],'live');self.assertEqual(given['liveness_manifest_sha256'],'a'*64);given['_liveness_receipts'].append('fixture-live');seen.append('native-live');return legacy_compact(doc)
  def folding(doc,**given):
   self.assertEqual(given,{'manifest':'fold','manifest_sha256':'b'*64});seen.append('native-fold');return legacy_fold(doc),{'fixture-fold':True}
  legacy_compact=legacy.compact_authoring_cfg;legacy_fold=legacy.fold_authoring_constants
  # Injected pure routing controls, not native execution evidence.
  with patch.object(live,'_admit',lambda *a:None),patch.object(fold,'_admit',lambda *a:None),patch.object(legacy,'compact_authoring_cfg',compact),patch.object(legacy,'fold_authoring_constants',forbidden),patch.object(fold,'fold_authoring_constants_native',folding):
   result,r,f=keyword.lower_native_liveness_fold(nodes,'fixture',**selection)
  self.assertEqual(result,baseline);self.assertEqual(r,('fixture-live',));self.assertEqual(f,{'fixture-fold':True});self.assertEqual(seen,['native-live','native-fold']);verify_program(result)
 def test_bad_selection_refuses_before_native(self):
  selection={'liveness_manifest':'missing','liveness_manifest_sha256':None,'fold_manifest':'missing','fold_manifest_sha256':'b'*64}
  with patch.object(live,'_invoke',forbidden),patch.object(fold,'_invoke',forbidden),patch.object(legacy,'fold_authoring_constants',forbidden):
   with self.assertRaises(ValueError):keyword.document_native_liveness_fold('initializer',**selection)
   with patch.object(live,'_admit',lambda *a:None):
    with self.assertRaises(ValueError):keyword.document_native_liveness_fold('initializer',**{**selection,'liveness_manifest_sha256':'a'*64,'fold_manifest_sha256':None})
if __name__=='__main__':unittest.main()
