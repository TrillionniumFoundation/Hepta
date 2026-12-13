from __future__ import annotations
import hashlib,json,os,sys,time,traceback,unittest
from pathlib import Path
binding_path=Path(sys.argv[1])
raw=binding_path.read_bytes()
if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise SystemExit("native binding SHA differs")
B=json.loads(raw)
source=Path(B["source"])
out=Path(B["output"])
if sys.flags.isolated!=1 or not sys.dont_write_bytecode:raise SystemExit("isolated no-bytecode child required")
if (os.environ.get("HEPTA_HIA_SCALAR_MODULES_COLD_REPORT")!=B["cold"]["path"]
    or os.environ.get("HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE")!=str(out/"fixture-retained")):
    raise SystemExit("native child must select only this bound predecessor and evidence directory")
sys.path.insert(0,str(source))
started=time.monotonic()
summary={"schema":"hepta.audit.typed-module-integration-native-test-result.v1","status":"started",
    "scope":"FINITE_TYPED_SCALAR_MODULE_ABI_CONTROLS","source_tree":B["source_tree"],"expected_tests":6,
    "cold_report_sha256":B["cold"]["sha256"],"arm_target_native_execution":False,"own_linux_x86_64_linked_execution":True,"general_module_ABI_qualified":False}
try:
    loader=unittest.TestLoader()
    expected_selectors=[
        ("tests.test_hia_scalar_modules_native.ScalarModuleNativeTests",6)]
    if [(row["selector"],row["count"]) for row in B["selectors"]]!=expected_selectors:
        raise ValueError("exact original/new native selectors differ")
    suite=unittest.TestSuite()
    selected=[]
    names=[]
    for row in B["selectors"]:
        loaded=loader.loadTestsFromName(row["selector"])
        group=list(loaded)
        ids=[case.id() for case in group]
        if loader.errors or len(ids)!=row["count"] or ids!=row["test_ids"]:
            raise ValueError("exact native selector/load failed: "+row["selector"])
        selected.extend(group)
        names.extend(ids)
        suite.addTests(group)
    if len(names)!=6 or len(set(names))!=6:
        raise ValueError("exact Native6 denominator differs")
    for case in selected:
        module=sys.modules[case.__class__.__module__]
        expected=source/(case.__class__.__module__.replace(".","/")+".py")
        if Path(module.__file__).resolve()!=expected.resolve():
            raise ValueError("native test module imported from another source")
    (out/"selected-native-test-ids.json").write_text(json.dumps({"count":6,"ids":names},indent=2)+"\n")
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    summary.update(tests_run=result.testsRun,test_ids=names,
        failures=[{"test":case.id(),"detail":detail} for case,detail in result.failures],
        errors=[{"test":case.id(),"detail":detail} for case,detail in result.errors],
        skipped=[{"test":case.id(),"reason":reason} for case,reason in result.skipped],
        expected_failures=[{"test":case.id(),"detail":detail} for case,detail in result.expectedFailures],
        unexpected_successes=[case.id() for case in result.unexpectedSuccesses])
    if (result.testsRun!=6 or not result.wasSuccessful() or result.errors or result.failures
        or result.skipped or result.expectedFailures or result.unexpectedSuccesses):
        raise AssertionError("complete original Native6 did not pass")
    summary["status"]="passed"
except BaseException as error:
    summary.update(status="failed",error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
finally:
    summary["seconds"]=time.monotonic()-started
    (out/"native-test-result.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps({key:summary.get(key) for key in ("status","tests_run","expected_tests","seconds","error_type","error")},sort_keys=True),flush=True)
raise SystemExit(0 if summary["status"]=="passed" else 1)
