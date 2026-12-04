"""Single final source-only selector control run with full before/after pins."""
from __future__ import annotations
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
resource.setrlimit(resource.RLIMIT_AS,(512<<20,512<<20))
resource.setrlimit(resource.RLIMIT_CPU,(120,120))
assert not any(k.startswith("HEPTA_HIA_") and v for k,v in os.environ.items())
from hepta.hia_default_native_pin import RELEASE_PIN
assert RELEASE_PIN is None
# ctypes itself is a host library. No HIA/x86 target can be loaded by the suite.
import ctypes
events = []
def no_target_native(event,args):
    if event in {"subprocess.Popen","os.system","os.exec","os.posix_spawn","os.fork","os.forkpty"}:
        events.append({"event":event,"rejected":True})
        raise RuntimeError("source-only controls may not spawn a process")
    if event == "ctypes.dlopen":
        events.append({"event":event,"rejected":True})
        raise RuntimeError("source-only controls may not load a native target")
sys.addaudithook(no_target_native)
from tests import test_hia_native_simd_selector as tests

def pins():
    paths = sorted([*ROOT.glob("hepta/*.py"),*ROOT.glob("tools/*.py"),*ROOT.glob("tools/*.S"),
                    *ROOT.glob("tests/*.py"),*ROOT.glob("examples/**/*.hepta")])
    return [{"path":str(p.relative_to(ROOT)),"bytes":p.stat().st_size,
             "sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]

before=pins()
start=time.monotonic_ns()
stream=io.StringIO()
suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
end=time.monotonic_ns()
after=pins()
record={"schema":"hepta.hia.native-simd-selector-source-controls.v1",
        "scope":"neutral complete HIA bytes interpreted by existing Core reference VM; no generated native image execution",
        "tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skips":len(result.skipped),
        "passed":result.wasSuccessful(),"stdout":"","stderr":stream.getvalue(),
        "start_ns":start,"end_ns":end,"wall_ns":end-start,
        "source_before":before,"source_after":after,"sources_stable":before==after,
        "vm_calls":tests.CALLS,"blocked_native_dispatches":events,
        "native_or_provider_dispatches":0,"whole_native_pipeline_qualified":False,
        "complete_economic_cost":None}
path=ROOT/"evidence"/"CONTROLS-FINAL.json"
with path.open("x",encoding="utf-8") as out:
    out.write(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
print(stream.getvalue(),end="")
print(json.dumps({"report":str(path),"tests":result.testsRun,"passed":result.wasSuccessful(),
                  "source_count":len(before),"sources_stable":before==after,"vm_calls":len(tests.CALLS),
                  "native_or_provider_dispatches":0}))
raise SystemExit(0 if result.wasSuccessful() and before==after and not events else 1)
