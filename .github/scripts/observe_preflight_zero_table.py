"""Own exact-D93 source construction and full-byte VM controls; no native calls."""
from __future__ import annotations
import argparse,base64,gzip,io,json,os,signal,stat,sys,time,traceback,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
START_NS=time.monotonic_ns()

def timeout(signum,frame):
    raise TimeoutError("private zero-table source observation300 deadline")

def durable_hold(out,report,error):
    signal.setitimer(signal.ITIMER_REAL,0)
    report.update(passed=False,status="ZERO_TABLE_SOURCE_HOLD",error_type=type(error).__name__,
                  error=str(error),traceback=traceback.format_exc(),
                  elapsed_seconds=(time.monotonic_ns()-START_NS)/1e9)
    raw=c.encoded(report)
    if len(raw)>2<<20:
        raw=c.encoded({"passed":False,"status":"ZERO_TABLE_SOURCE_HOLD","error":str(error)[:65536],
                       "full_failure_report_bytes":len(raw)})
    with (out/"failure.json").open("xb") as f:
        os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
    print("ZERO_TABLE_SOURCE_HOLD "+json.dumps({"passed":False,"error":str(error)},sort_keys=True),flush=True)

def main():
    ap=argparse.ArgumentParser()
    for name in ("source","output"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--self-sha256",required=True);ap.add_argument("--deadline-ns",required=True)
    a=ap.parse_args()
    c.need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"Python-I-B")
    deadline=int(a.deadline_ns);c.DEADLINE=deadline/1e9
    c.need(0<deadline-START_NS<=300_000_000_000,"shared300 source deadline")
    source=a.source.absolute();out=a.output.absolute()
    c.need(source!=out and source not in out.parents,"private source output")
    out.mkdir(mode=0o700)
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,c.DEADLINE-time.monotonic()))
    report={"schema":"hepta.private-preflight-zero-table-source.v1","passed":False,
            "native_executed":False,"whole_cold_qualified":False,"default_changed":False,
            "work_budget_seconds":300,"prior_failures_retained":True}
    held={}
    def take(path,expected=None):
        path=path.absolute();raw,version=c.held(path)
        if expected is not None:c.need(c.pin(raw)==expected,"full source binding "+str(path))
        if str(path) in held:c.need(held[str(path)]==(raw,version),"source changed between reads")
        held[str(path)]=(raw,version)
        return raw
    try:
        self_raw=take(Path(__file__).absolute())
        c.need(c.pin(self_raw)["sha256"]==a.self_sha256,"full observer source self pin")
        take(Path(c.__file__).absolute(),{"bytes":12517,"sha256":"c2d66eac2308d68a80bf42d769047e39d581363231a67016bd69288f567d2fd4"})
        profile_path=Path(__file__).absolute().parent/"preflight_zero_table_profile.py"
        controls_path=profile_path.with_name("test_preflight_zero_table.py")
        profile_raw=take(profile_path);controls_raw=take(controls_path)
        rows,identity=c.authority(source);before=c.snapshot(source,rows)
        c.save(out,"source-before.json.gz",gzip.compress(c.encoded(before),mtime=0))
        sys.path.insert(0,str(source))
        import preflight_zero_table_profile as p
        import test_preflight_zero_table as controls
        c.need(Path(p.__file__).absolute()==profile_path and Path(controls.__file__).absolute()==controls_path,
               "exact private source control modules")
        pairs=p.build(source,take)
        controls.PAIRS=pairs
        ids=[]
        class Result(unittest.TextTestResult):
            def startTest(self,test):ids.append(test.id());super().startTest(test)
        suite=unittest.defaultTestLoader.loadTestsFromModule(controls)
        c.need(suite.countTestCases()==15,"all15 original candidate source controls")
        log=io.StringIO()
        tested=unittest.TextTestRunner(stream=log,verbosity=2,resultclass=Result).run(suite)
        log_raw=log.getvalue().encode()
        c.save(out,"controls.stderr",log_raw)
        report["controls"]={"run":tested.testsRun,"failures":len(tested.failures),
                            "errors":len(tested.errors),"skipped":len(tested.skipped),"ids":ids}
        c.need(tested.wasSuccessful() and tested.testsRun==15 and len(set(ids))==15
               and not tested.skipped,"all15 full source and actual VM controls")
        products={};changes={}
        for label,pair in pairs.items():
            products[label+"-baseline.hepta"]=pair["old_raw"]
            products[label+"-candidate.hepta"]=pair["new_raw"]
            i=pair["preflight_index"]
            changes[label]={"report":pair["report"],
                            "old_function":pair["old"]["functions"][i],
                            "new_function":pair["new"]["functions"][i],
                            "old_author_function":__import__("ast").unparse(pair["nodes"][i])+"\n",
                            "new_author_function":__import__("ast").unparse(pair["changed_nodes"][i])+"\n"}
        for name,body in products.items():c.save(out,name,body)
        changes_raw=c.encoded(changes);vm_raw=c.encoded(p.VM_OBSERVATIONS)
        alias_raw=c.encoded(p.ALIAS_PREFIX_OBSERVATIONS)
        c.save(out,"complete-function-delta.json",changes_raw)
        c.save(out,"all-vm-observations.json.gz",gzip.compress(vm_raw,mtime=0))
        c.save(out,"prefix-alias-reference-models.json.gz",gzip.compress(alias_raw,mtime=0))
        after_rows,after_identity=c.authority(source);after=c.snapshot(source,after_rows)
        c.need(after_rows==rows and after_identity==identity and after==before,"full8591 source before-after")
        c.save(out,"source-after.json.gz",gzip.compress(c.encoded(after),mtime=0))
        for path,(old,version) in held.items():
            c.need(c.held(Path(path))==(old,version),"complete held input unchanged "+path)
        report.update(source_identity=identity,source_files=len(rows),source_bytes=before["total_bytes"],
                      source_before_after_equal=True,modules={k:v["report"] for k,v in pairs.items()},
                      products={k:c.pin(v) for k,v in products.items()},VM_pairs=len(p.VM_OBSERVATIONS),
                      VM_observations=c.pin(vm_raw),VM_steps_not_native_performance=True,
                      separate_prefix_alias_models=len(p.ALIAS_PREFIX_OBSERVATIONS),
                      prefix_alias_models=c.pin(alias_raw),native_ABI_aliases="NOT_RUN",
                      source_helpers={str(profile_path):c.pin(profile_raw),str(controls_path):c.pin(controls_raw)},
                      complete_function_delta=c.pin(changes_raw))
        members={**products,"complete-function-delta.json":changes_raw,
                 "all-vm-observations.json.gz":gzip.compress(vm_raw,mtime=0),
                 "prefix-alias-reference-models.json.gz":gzip.compress(alias_raw,mtime=0),
                 "controls.stderr":log_raw,"preflight_zero_table_profile.py":profile_raw,
                 "test_preflight_zero_table.py":controls_raw}
        index={name:{"mode":0o600,**c.pin(body)} for name,body in sorted(members.items())}
        members["member-index.json"]=c.encoded(index)
        compressed=io.BytesIO()
        with zipfile.ZipFile(compressed,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zipped:
            for name,body in sorted(members.items()):
                zi=zipfile.ZipInfo(name);zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100600<<16
                zipped.writestr(zi,body)
        archive=compressed.getvalue()
        c.save(out,"candidate-source.zip",archive)
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            c.need(zipped.namelist()==sorted(members),"complete candidate archive inventory")
            for name,body in members.items():
                c.need(zipped.read(name)==body,"all candidate member bytes/CRC "+name)
                c.need(stat.S_IMODE(zipped.getinfo(name).external_attr>>16)==0o600,"candidate member mode")
        report.update(passed=True,status="ZERO_TABLE_SOURCE_AND_VM_PASS_NOT_NATIVE_QUALIFIED",
                      archive={**c.pin(archive),"members":len(members),"full_readback":True},
                      elapsed_seconds=(time.monotonic_ns()-START_NS)/1e9)
        c.check();c.save(out,"report.json",report);c.check()
        print("ZERO_TABLE_SOURCE_REPORT_BASE64 "+base64.b64encode(c.encoded(report)).decode(),flush=True)
        print("ZERO_TABLE_SOURCE_ZIP_BASE64 "+base64.b64encode(archive).decode(),flush=True)
        c.check()
    except BaseException as error:
        durable_hold(out,report,error);raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)

if __name__=="__main__":main()
