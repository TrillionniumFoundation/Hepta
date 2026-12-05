#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256
import json,shutil,sys,time,traceback,unittest
SOURCE=Path("/home/qq/hia-release-7be5b2c0120d/terminal-policy-source-v1")
OUT=Path("/home/qq/hia-release-7be5b2c0120d/terminal-native-controls-v1")
sys.path.insert(0,str(SOURCE))
from tests.test_hia_mcp_terminal_native import McpTerminalNativeTests
expected=json.loads((OUT/"new-build-v2.json").read_bytes())
assert expected["passed"]
report={"schema":"hia.complete-original-native-terminal-tests.v1","passed":False,
 "common_base":expected["common_base"],"whole_cold_qualified":False,
 "source":expected["source"],"generator":expected["generator"],"controls":expected["controls"],
 "expected_image":expected["new_image"],"expected_compiler":expected["compiler"],
 "original_methods_retained":True,"started_unix_ns":time.time_ns()}
def save():(OUT/"complete-native-control-result.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def pin(p):
 raw=Path(p).read_bytes();return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
original=McpTerminalNativeTests.setUpClass.__func__
def setup(cls):
 original(cls)
 cls.addClassCleanup(shutil.copytree,cls.folder,OUT/"complete-native-call-records")
 report["actual_compiler"]=pin(cls.folder/"B1.image.bin")
 report["actual_image"]=pin(cls.image);save()
 assert report["actual_compiler"]=={k:expected["compiler"][k] for k in ("bytes","sha256")}
 assert report["actual_image"]=={k:expected["new_image"][k] for k in ("bytes","sha256")}
McpTerminalNativeTests.setUpClass=classmethod(setup)
save()
try:
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(McpTerminalNativeTests)
 count=suite.countTestCases();assert count==10
 with (OUT/"complete-native-controls.stderr.txt").open("x") as stream:
  result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 report["tests_expected"]=count;report["tests_run"]=result.testsRun
 report["failures"]=[(t.id(),e) for t,e in result.failures];report["errors"]=[(t.id(),e) for t,e in result.errors]
 report["skipped"]=result.skipped;report["expected_failures"]=result.expectedFailures
 report["unexpected_successes"]=[t.id() for t in result.unexpectedSuccesses]
 report["native_calls"]=McpTerminalNativeTests.sequence
 report["log"]=pin(OUT/"complete-native-controls.stderr.txt")
 for key in ("source","generator","controls"):
  assert pin(expected[key]["path"])=={k:expected[key][k] for k in ("bytes","sha256")}
 report["passed"]=bool(result.wasSuccessful() and result.testsRun==count and not (
  result.failures or result.errors or result.skipped or result.expectedFailures or result.unexpectedSuccesses))
 save();print(json.dumps(report,sort_keys=True),flush=True)
 assert report["passed"]
except BaseException:
 report["error"]=traceback.format_exc();save();raise
