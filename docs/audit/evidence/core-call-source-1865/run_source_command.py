"""Guarded execution of original source generators or original strict source tests."""
from __future__ import annotations
import ast, hashlib, importlib.machinery, json, os, resource, runpy, stat, subprocess, sys, time, traceback, unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_integration_common as c

os.umask(0o077)
SOURCE=Path(sys.argv[1]).resolve(strict=True)
OUT=Path(sys.argv[2]).resolve(strict=True)
PLAN_PATH=Path(sys.argv[3]).resolve(strict=True)
LABEL=sys.argv[4]
EXPECTED_PLAN_SHA=sys.argv[5]
PLAN,PLAN_FILE=c.read_json(PLAN_PATH)
c.require(PLAN_FILE["sha256"]==EXPECTED_PLAN_SHA,"plan bytes differ from dispatch")
matches=[s for s in PLAN["sequence"] if s["label"]==LABEL]
c.require(len(matches)==1,"unique fixed source step required")
STEP=matches[0]
c.require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"use -I -B without optimization")
c.require(sys.version.split()[0]==STEP["python_version"],"actual interpreter version differs")
c.require(OUT!=SOURCE and SOURCE not in OUT.parents and OUT not in SOURCE.parents,"source and output overlap")
c.require(not any(n.startswith(("HEPTA_","HIA_")) for n in os.environ),"ambient product selector refused")
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(90,90))
os.nice(15)
c.require(os.getpriority(os.PRIO_PROCESS,0)==15,"exact source-only niceness required")
sys.path.insert(0,str(SOURCE))
COUNTS={"HIA_VM_entry_attempts":0,"native_loader_attempts":0,"native_entry_attempts":0,"subprocess_attempts":0}
def blocked(key):
    def reject(*args,**kwargs):
        COUNTS[key]+=1
        raise AssertionError("source-only owner refused "+key)
    return reject
def audit(event,args):
    if event in {"subprocess.Popen","os.system","os.fork","os.forkpty","os.posix_spawn","os.exec"}:
        blocked("subprocess_attempts")()
sys.addaudithook(audit)
RECORD={"schema":"hepta.audit.core-call-current1865-source-child.v1","status":"STARTED",
        "label":LABEL,"python":sys.version,"kind":STEP["kind"],"command":STEP["command"],
        "plan_sha256":EXPECTED_PLAN_SHA,"raw_original_exit":None,"counts":COUNTS,
        "counts_scope":"Forbidden descendants and HIA operations in this project child; parent process creation is separate",
        "VM_qualification":False,"native_qualification":False}
c.put(OUT/"child-start.json",RECORD)
started=time.monotonic()
failure=None
original_exit=None
observed_runs=[]
dependencies={}
read_events=[]
def retain_file(path, returned=None):
    path=Path(path).resolve(strict=True)
    row=c.stable(path,32<<20)
    if returned is not None:
        c.require(type(returned) is bytes and len(returned)==row["bytes"] and c.digest(returned)==row["sha256"],
                  "loader bytes differ from retained physical file")
    old=dependencies.get(str(path))
    c.require(old is None or old==row,"dependency identity changed while importing")
    dependencies[str(path)]=row
    c.require(len(dependencies)<=4096 and sum(x["bytes"] for x in dependencies.values())<=128<<20,
              "bounded dependency roster exceeded")
    return row
def loaded_origins():
    found={}
    for name,module in tuple(sys.modules.items()):
        value=getattr(module,"__file__",None)
        if not isinstance(value,str) or value.startswith("<"): continue
        p=Path(value)
        if not p.is_file(): continue
        row=retain_file(p)
        if name=="hepta" or name.startswith(("hepta.","tools.","tests.")):
            c.require(Path(row["path"]).is_relative_to(SOURCE),"project imported from another source")
        found[name]=row["path"]
    return found
def suite_ids(suite):
    out=[]
    for test in suite:
        out.extend(suite_ids(test) if isinstance(test,unittest.TestSuite) else [test.id()])
    return out
try:
    RECORD["runtime_before"]=loaded_origins()
    old_get_data=importlib.machinery.SourceFileLoader.get_data
    old_extension_create=importlib.machinery.ExtensionFileLoader.create_module
    def observed_get_data(loader,path):
        # A missing optional pyc keeps the original loader's exception/fallback.
        try: before=Path(path).resolve(strict=True)
        except FileNotFoundError: return old_get_data(loader,path)
        original=c.stable(before,32<<20)
        raw=old_get_data(loader,path)
        current=retain_file(before,raw)
        c.require(current==original,"Python loader input changed across read")
        read_events.append({"path":str(before),"bytes":len(raw),"sha256":c.digest(raw),"kind":"Python loader get_data"})
        return raw
    def observed_extension_create(loader,spec):
        before=retain_file(loader.path)
        result=old_extension_create(loader,spec)
        c.recheck(before)
        read_events.append({"path":before["path"],"sha256":before["sha256"],"bytes":before["bytes"],
                            "kind":"host Python extension create_module; not HIA image entry"})
        return result
    with ExitStack() as guard:
        guard.enter_context(patch.object(subprocess,"Popen",blocked("subprocess_attempts")))
        guard.enter_context(patch.object(importlib.machinery.SourceFileLoader,"get_data",observed_get_data))
        guard.enter_context(patch.object(importlib.machinery.ExtensionFileLoader,"create_module",observed_extension_create))
        from hepta import hia_program_runtime as vm
        guard.enter_context(patch.object(vm._Machine,"invoke",blocked("HIA_VM_entry_attempts")))
        guard.enter_context(patch.object(vm,"execute_program",blocked("HIA_VM_entry_attempts")))
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        guard.enter_context(patch.object(NativeHiaJsonImage,"__init__",blocked("native_loader_attempts")))
        from hepta import hia_core_call_result as component
        guard.enter_context(patch.object(component,"_invoke_native_entry",blocked("native_entry_attempts")))
        import tools.hia_core_call_result_native_cases as native_cases
        c.require(native_cases.OBSERVED_CASES_SHA256 is None,"observed fixture guard must remain None")
        RECORD["guards_installed_before_target"]=True
        original_run=unittest.TextTestRunner.run
        def observe_run(runner,suite):
            ids=suite_ids(suite)
            result=original_run(runner,suite)
            observed_runs.append({"loaded_ids":ids,"testsRun":result.testsRun,
              "failures":[test.id() for test,_ in result.failures],
              "errors":[test.id() for test,_ in result.errors],
              "skipped":[[test.id(),why] for test,why in result.skipped],
              "expectedFailures":[test.id() for test,_ in result.expectedFailures],
              "unexpectedSuccesses":[test.id() for test in result.unexpectedSuccesses],
              "wasSuccessful":result.wasSuccessful()})
            return result
        guard.enter_context(patch.object(unittest.TextTestRunner,"run",observe_run))
        if STEP["kind"]=="source_gate":
            loader=unittest.TestLoader()
            suite=loader.loadTestsFromNames(STEP["selectors"])
            ids=suite_ids(suite)
            RECORD["loader"]={"selectors":STEP["selectors"],"ids":ids,"errors":loader.errors,
                              "occurrences":suite.countTestCases()}
            c.require(not loader.errors and ids==STEP["expected_ids"],"strict selected method roster differs")
            c.require(suite.countTestCases()==STEP["method_count"],"strict source method count differs")
        command=STEP["command"]
        if command[0]=="-c":
            permitted_replays={
                "NATIVE_AUTHORITY_REPLAY":("4d2c298ddca71d8d0d30bc510b3a6c4d38238f87af8b2d538ce1309ee51aaf23",
                                          "tools/generate_hia_current_native_source_authority.py"),
                "CURRENT_INVENTORY_REPLAY":("707ea76fb9fd5f6ab160d245c1b64a94d4e16377d0de6febf96824e1e3adc776",
                                            "tools/generate_hia_current_release_inventory.py")}
            selected=permitted_replays.get(STEP.get("replay_constant"))
            c.require(selected is not None and len(command)==2
                      and STEP["source_path"]=="tools/refresh_hia_derived.py"
                      and c.digest(command[1].encode())==selected[0]
                      and STEP["replay_author_path"]==selected[1],
                      "only the two exact original source replays are allowed")
            target=SOURCE/STEP["source_path"]
            target_pin=c.stable(target)
            c.require(target_pin["sha256"]==STEP["target_sha256"],"original replay source hash differs")
            module=ast.parse(target.read_bytes())
            statements=[node for node in module.body if isinstance(node,ast.Assign)
                        and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
                        and node.targets[0].id==STEP["replay_constant"]]
            c.require(len(statements)==1 and ast.literal_eval(statements[0].value)==command[1],
                      "original refresh replay text differs")
            c.recheck(target_pin)
            replay_author=c.stable(SOURCE/STEP["replay_author_path"])
            c.require(replay_author["sha256"]==STEP["replay_author_sha256"],"original replay author differs")
            sys.argv=["-c"]
            RECORD["replay_constant"]=STEP["replay_constant"]
            RECORD["replay_author"]=replay_author
        else:
            target=(SOURCE/(command[1].replace(".","/")+".py")) if command[0]=="-m" else SOURCE/command[0]
            target_pin=c.stable(target)
            c.require(target_pin["sha256"]==STEP["target_sha256"],"original command source hash differs")
            sys.argv=[str(target),*(command[2:] if command[0]=="-m" else command[1:])]
        RECORD["original_argv"]=list(sys.argv)
        RECORD["logical_command"]=list(command)
        c.put(OUT/"target-dispatch.json",{"status":"DISPATCH_INTENT","label":LABEL,
              "target":target_pin,"kind":STEP["kind"],"counts":COUNTS,"execution_may_have_occurred":True})
        try:
            if command[0]=="-m":
                runpy.run_module(command[1],run_name="__main__",alter_sys=True)
            elif command[0]=="-c":
                exec(compile(command[1],str(target)+"::"+STEP["replay_constant"],"exec"),
                     {"__name__":"__main__"})
            else:
                runpy.run_path(str(target),run_name="__main__")
        except SystemExit as ended:
            RECORD["original_system_exit"]=True
            RECORD["system_exit_type"]=type(ended.code).__name__
            RECORD["system_exit_value"]=ended.code if type(ended.code) in (int,str) or ended.code is None else repr(ended.code)
            original_exit=0 if ended.code is None else ended.code if type(ended.code) is int else 1
        else:
            RECORD["original_system_exit"]=False
            original_exit=0
        if command[0]=="-c":
            c.recheck(replay_author)
        if STEP.get("capture_hia_shape") and original_exit==0:
            from hepta.hia_agent_assembly import assemble_program
            produced=SOURCE/"examples/hia_bootstrap/core_call_result.hepta"
            produced_pin=c.stable(produced)
            raw=produced.read_bytes()
            c.require(c.digest(raw)==produced_pin["sha256"],"generated HIA readback drift")
            verified=assemble_program(raw)
            document=json.loads(verified.canonical_bytes)
            functions=document["functions"]
            blocks=[block for fn in functions for block in fn["blocks"]]
            observed={"schema":"hepta.audit.core-call-produced-source-shape.v1",
                      "source":produced_pin,"functions":len(functions),"blocks":len(blocks),
                      "operations_including_terminators":sum(len(block["ops"])+1 for block in blocks),
                      "max_blocks_per_function":max(len(fn["blocks"])for fn in functions),
                      "max_function_params":max(len(fn["params"])for fn in functions),
                      "max_block_params":max(len(block["params"])for block in blocks),
                      "canonical_program_bytes":len(verified.canonical_bytes),
                      "canonical_program_sha256":c.digest(verified.canonical_bytes),
                      "host_assembly_and_verification_only":True,"VM":False,"native":False}
            c.require(observed["functions"]<=128 and observed["blocks"]<=1536
                      and observed["operations_including_terminators"]<=8192
                      and observed["max_blocks_per_function"]<=256
                      and observed["max_function_params"]<=16 and observed["max_block_params"]<=16,
                      "original component source caps exceeded")
            c.recheck(produced_pin)
            RECORD["produced_hia_shape"]=observed
            RECORD["produced_hia_shape_record"]=c.put(OUT/"produced-hia-shape.json",observed)
        c.recheck(target_pin)
        c.require(native_cases.OBSERVED_CASES_SHA256 is None,"observed guard changed")
        c.require(not any(COUNTS.values()),"forbidden operation attempted")
        if STEP["kind"]=="source_gate":
            c.require(RECORD["original_system_exit"],"original strict source CLI did not expose its exit")
            c.require(len(observed_runs)==1 and observed_runs[0]["loaded_ids"]==STEP["expected_ids"],
                      "actual strict test execution roster differs")
        else:
            c.require(not observed_runs,"generator unexpectedly ran a test suite")
        RECORD["status"]="ORIGINAL_COMMAND_RETURNED"
except BaseException as error:
    failure=error
    RECORD["status"]="HOLD"
    RECORD["error"]={"type":type(error).__name__,"message":str(error)}
    traceback.print_exc()
finally:
    try:
        RECORD["runtime_after"]=loaded_origins()
        for row in dependencies.values(): c.recheck(row)
        c.recheck(PLAN_FILE)
        RECORD["dependency_checks_complete"]=True
    except BaseException as error:
        RECORD["dependency_checks_complete"]=False
        RECORD["dependency_error"]={"type":type(error).__name__,"message":str(error)}
        if failure is None: failure=error
        else: failure.add_note("Dependency retention failed: "+repr(error))
        RECORD["status"]="HOLD"
    RECORD["dependencies"]=dependencies
    RECORD["loader_read_events"]=read_events
    RECORD["observed_runs"]=observed_runs
    RECORD["counts"]=COUNTS
    RECORD["raw_original_exit"]=original_exit
    RECORD["elapsed_seconds"]=time.monotonic()-started
    try:
        c.put(OUT/"child-result.json",RECORD)
    except BaseException as error:
        if failure is not None: failure.add_note("Child result retention failed: "+repr(error))
        else: failure=error
    print(json.dumps({k:RECORD.get(k) for k in ("status","label","raw_original_exit","counts","error")},
                     sort_keys=True),flush=True)
if failure is not None: raise failure
raise SystemExit(original_exit)
