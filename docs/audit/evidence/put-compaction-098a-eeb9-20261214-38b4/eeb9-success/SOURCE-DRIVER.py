import ast,hashlib,json,pathlib,sys,time,traceback,unittest
ROOT=pathlib.Path.cwd().resolve();OUT=pathlib.Path(sys.argv[1]).resolve()
R={"schema":"hepta.audit.selfhost-put-persistent-regression.v1","status":"HOLD","source_commit":"eeb959a4c3518acd9253f28baa592df28c3aa9aa","native_executed":False,"worker_executed":False,"started_ns":time.monotonic_ns()}
try:
 old=(OUT/"ORIGINAL-TEST.py").read_bytes();new=(ROOT/"tests/test_hia_word_memory.py").read_bytes()
 assert len(old)==8761 and hashlib.sha256(old).hexdigest()=="799db067af353179b915dda3078538230d683128be1ae73b8d37497e4fec1985"
 assert len(new)==35588 and hashlib.sha256(new).hexdigest()=="943467d3ef8426251b30c8a4399017ea9780e74ea6d5cbe9bfd8d61c2be8cca3"
 a=ast.parse(old);b=ast.parse(new)
 av=[ast.dump(n,include_attributes=False) for n in a.body];bv=[ast.dump(n,include_attributes=False) for n in b.body]
 assert bv[:len(av)-1]==av[:-1] and bv[-1]==av[-1] and len(bv)==len(av)+3
 original=next(n for n in a.body if isinstance(n,ast.ClassDef) and n.name=="WordMemoryTests")
 actual=next(n for n in b.body if isinstance(n,ast.ClassDef) and n.name=="WordMemoryTests")
 assert ast.dump(original,include_attributes=False)==ast.dump(actual,include_attributes=False)
 original_names=[n.name for n in original.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")]
 assert len(original_names)==7
 methods=[
 "tests.test_hia_word_memory.SelfhostPutCompactionSourceTests",
 "tests.test_hia_word_memory.WordMemoryTests.test_exact_bytes_orders_alignment_and_full_u64_values",
 "tests.test_hia_word_memory.WordMemoryTests.test_bounds_keep_all_offset_bits_and_trap_before_return",
 "tests.test_hia_word_memory.WordMemoryTests.test_failing_vm_store_retains_every_byte_and_load_accepts_readonly",
 "tests.test_hia_word_memory.WordMemoryTests.test_version_types_effects_attributes_and_loan_guards"]
 R["original_seven_methods_unchanged"]=original_names
 R["methods"]=methods
 suite=unittest.TestLoader().loadTestsFromNames(methods);assert suite.countTestCases()==6
 with (OUT/"unittest.stderr").open("w") as stream:
  t=time.monotonic_ns();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 R["tests_run"]=result.testsRun;R["failures"]=len(result.failures);R["errors"]=len(result.errors);R["skips"]=len(result.skipped);R["test_elapsed_ns"]=time.monotonic_ns()-t
 from tests.test_hia_word_memory import SelfhostPutCompactionSourceTests
 R["source_counts"]=getattr(SelfhostPutCompactionSourceTests,"source_counts",None)
 assert result.wasSuccessful() and result.testsRun==6 and not result.skipped
 R["persistent_controls"]={"put_pairs":2744,"emit_wrapper_pairs":702,"fresh_vm_for_each_side":True,"old_reference":"exact acac put Core plus six full current helper bodies each pinned to original acac Core SHA","small_budget_equivalence":False}
 R["status"]="SIX_SOURCE_VM_REGRESSIONS_PASS"
except BaseException as exc:
 R["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
finally:
 R["elapsed_ns"]=time.monotonic_ns()-R["started_ns"]
 raw=(json.dumps(R,sort_keys=True,separators=(",",":"))+"\n").encode();(OUT/"REGRESSION-RESULT.json").write_bytes(raw)
 print(json.dumps({"status":R["status"],"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"tests_run":R.get("tests_run")},sort_keys=True),flush=True)
raise SystemExit(0 if R["status"]=="SIX_SOURCE_VM_REGRESSIONS_PASS" else 1)
