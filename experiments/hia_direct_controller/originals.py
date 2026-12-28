"""Apply the original stdio and stateful case suites to installed controller members."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

PACKAGE = "2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e"
MANIFEST = "9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e"


def pin(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(controller):
    manifest = controller/"hia-controller.json"
    need(controller.name == PACKAGE and pin(manifest) == MANIFEST, "wrong installation")
    files = json.loads(manifest.read_bytes())["files"]
    need(len(files)==19 and all(pin(controller/k)==v for k,v in files.items()), "wrong member")


def complete(result, count):
    need(result.wasSuccessful() and result.testsRun == count and not result.skipped
         and not result.expectedFailures and not result.unexpectedSuccesses, "original suite")


def qualify(root, controller, build, out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"use -IB")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    verify(controller)
    for name in ("worker-prepare","job-receipt","job-supervisor"):
        key = "HIA_TEST_"+name.replace("-","_").upper()+"_EXE"
        os.environ[key] = str(controller/("hia-"+name))
    from tools.qualify_hia_controller_stdio import ROLES, qualify_packed
    suite = unittest.TestSuite()
    for module in ("worker_prepare","job_receipt","job_supervisor"):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName("tests.test_hia_"+module))
    need(suite.countTestCases()==58,"stateful suite inventory")
    with (out/"stateful.log").open("x") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    complete(result,58)
    print("58 original stateful cases passed",flush=True)
    flat = build/"flat/mcp_resource_uri"
    need(pin(flat)=="16cedcf4bfa37b6ecfa1815d2318be4574cbae1013cbc0c66dfe95e23cc40ebd", "URI private image")
    products = {name:dict(path=str(controller/("hia-agent-"+name)),flat_image=str(build/"flat"/part))
                for name,part in ROLES.items()}
    result, calls = qualify_packed(products,out)
    complete(result,26)
    verify(controller)
    need({c["role"] for c in calls} == set(ROLES), "roles exercised")
    report = dict(package=PACKAGE,manifest=MANIFEST,script=pin(Path(__file__)),stateful=58,stdio=26,
                  calls=[{k:v for k,v in row.items() if k!="seconds"} for row in calls])
    target=out/"original.json"
    target.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("CONTROLLER_ORIGINAL_PASS",len(calls),pin(target))


if __name__=="__main__":
    qualify(*map(Path,sys.argv[1:]))
