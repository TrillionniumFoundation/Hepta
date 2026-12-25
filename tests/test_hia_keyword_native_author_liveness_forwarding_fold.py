"""Separate explicit full developer author route, no ordinary/prior-route fallback."""
import ast,unittest
from unittest.mock import patch
from tools import generate_hia_selfhost_keyword_modules as keyword,generate_hia_selfhost as legacy
from hepta import hia_author_liveness_native as live,hia_author_forwarding_native as forwarding,hia_author_constant_fold_native as fold
from hepta.hia_program import verify_program

def forbidden(*a,**k):raise AssertionError('unexpected selected hosted/forwarding path')
class FullNativeKeywordAuthorSourceTests(unittest.TestCase):
 def test_original_three_sources_never_select_forwarding(self):
  with patch.object(forwarding,'_admit',forbidden),patch.object(forwarding,'compact_authoring_cfg_native_forwarding',forbidden):
   r=keyword.generate(check=True)
  self.assertEqual([r[k]['functions'] for k in keyword.SOURCE_PATHS],[8,126,10])
 def test_previous_developer_route_never_selects_forwarding(self):
  sel={'liveness_manifest':'l','liveness_manifest_sha256':'a'*64,'fold_manifest':'f','fold_manifest_sha256':'b'*64};raw=ast.parse('def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    return 0\n').body;expected=keyword.lower(raw,'fixture');host=legacy.compact_authoring_cfg;hostfold=legacy.fold_authoring_constants
  def compact(doc,**kw):kw['_liveness_receipts'].append('test-live');return host(doc)
  with patch.object(live,'_admit',lambda *a:None),patch.object(fold,'_admit',lambda *a:None),patch.object(forwarding,'_admit',forbidden),patch.object(forwarding,'compact_authoring_cfg_native_forwarding',forbidden),patch.object(legacy,'compact_authoring_cfg',compact),patch.object(fold,'fold_authoring_constants_native',lambda doc,**kw:(hostfold(doc),'test-fold')):
   doc,l,f=keyword.lower_native_liveness_fold(raw,'fixture',**sel)
  self.assertEqual((doc,l,f),(expected,('test-live',),'test-fold'))
 def test_full_explicit_fixed_domain_and_three_selection_relay(self):
  sel={'liveness_manifest':'l','liveness_manifest_sha256':'a'*64,'forward_manifest':'w','forward_manifest_sha256':'b'*64,'fold_manifest':'f','fold_manifest_sha256':'c'*64};seen=[]
  def lower(nodes,module,**given):self.assertEqual(given,sel);seen.append((module,len(nodes)));return 'doc',('liveness',),'forward','fold'
  with patch.object(keyword,'lower_native_liveness_forwarding_fold',lower),patch.object(keyword,'lower',forbidden),patch.object(keyword,'lower_native_liveness_fold',forbidden):
   for k in keyword.SOURCE_PATHS:self.assertEqual(keyword.document_native_liveness_forwarding_fold(k,**sel),('doc',('liveness',),'forward','fold'))
   with self.assertRaises(ValueError):keyword.document_native_liveness_forwarding_fold('unknown',**sel)
  self.assertEqual(seen,[('selfhost_keyword_table',8),('selfhost_keyword_core',126),('selfhost_keyword_bundle_packer',10)])
 def test_full_explicit_no_host_compaction_or_fold_fallback(self):
  sel={'liveness_manifest':'l','liveness_manifest_sha256':'a'*64,'forward_manifest':'w','forward_manifest_sha256':'b'*64,'fold_manifest':'f','fold_manifest_sha256':'c'*64};raw=ast.parse('def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    return 0\n').body;expected=keyword.lower(raw,'fixture');host=legacy.compact_authoring_cfg;hostfold=legacy.fold_authoring_constants;seen=[]
  def selected(doc,**kw):self.assertEqual(kw,{k:v for k,v in sel.items() if not k.startswith('fold_')});seen.append('native-live-forward');return host(doc),('live-test',),'forward-test'
  def selected_fold(doc,**kw):self.assertEqual(kw,{'manifest':'f','manifest_sha256':'c'*64});seen.append('native-fold');return hostfold(doc),'fold-test'
  # Injected pure controls verify routing only, not native execution.
  with patch.object(live,'_admit',lambda *a:None),patch.object(forwarding,'_admit',lambda *a:None),patch.object(fold,'_admit',lambda *a:None),patch.object(forwarding,'compact_authoring_cfg_native_forwarding',selected),patch.object(fold,'fold_authoring_constants_native',selected_fold),patch.object(legacy,'compact_authoring_cfg',forbidden),patch.object(legacy,'fold_authoring_constants',forbidden):
   result,l,w,f=keyword.lower_native_liveness_forwarding_fold(raw,'fixture',**sel)
  self.assertEqual((result,l,w,f),(expected,('live-test',),'forward-test','fold-test'));self.assertEqual(seen,['native-live-forward','native-fold']);verify_program(result)
 def test_invalid_full_selection_refuses_before_native(self):
  sel={'liveness_manifest':'missing','liveness_manifest_sha256':'a'*64,'forward_manifest':'missing','forward_manifest_sha256':None,'fold_manifest':'missing','fold_manifest_sha256':'c'*64}
  with patch.object(live,'_admit',lambda *a:None),patch.object(live,'_invoke',forbidden),patch.object(forwarding,'_invoke',forbidden),patch.object(fold,'_invoke',forbidden),patch.object(legacy,'compact_authoring_cfg',forbidden),patch.object(legacy,'fold_authoring_constants',forbidden):
   with self.assertRaises(ValueError):keyword.document_native_liveness_forwarding_fold('initializer',**sel)
   with patch.object(forwarding,'_admit',lambda *a:None):
    with self.assertRaises(ValueError):keyword.document_native_liveness_forwarding_fold('initializer',**{**sel,'forward_manifest_sha256':'b'*64,'fold_manifest_sha256':None})
if __name__=='__main__':unittest.main()
