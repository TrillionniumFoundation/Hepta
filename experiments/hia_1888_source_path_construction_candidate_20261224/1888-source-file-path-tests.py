import runpy,unittest
from pathlib import Path
from unittest.mock import patch
from tools import hia_selfhost_contract as c
candidate=runpy.run_path(str(Path(__file__).with_name('1888-source-file-path-candidate.py')))['candidate']
ref=c.validated_snapshot()
with patch.object(c,'file_digests',candidate):
 assert c.validated_snapshot()==ref
 suite=unittest.TestSuite()
 for mod in ['tests.test_hia_selfhost_source_snapshot','tests.test_hia_selfhost_contract']:
  obj=__import__(mod,fromlist=['*'])
  for name in dir(obj):
   cls=getattr(obj,name)
   if isinstance(cls,type) and issubclass(cls,unittest.TestCase):
    for t in unittest.defaultTestLoader.getTestCaseNames(cls):
     if mod.endswith('source_snapshot') or 'source_inventory' in t or 'validated_snapshot' in t or 'relative_source_traversal' in t or 'unreadable_added_package' in t:
      suite.addTest(cls(t))
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 assert result.wasSuccessful() and result.testsRun==29
 print('exact current source snapshot',len(ref[1]),'tests',result.testsRun)
