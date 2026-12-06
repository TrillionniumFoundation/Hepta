"""Pre-timing controls for the frozen full v8 experiment; no timing samples."""
import argparse, ast, copy, importlib.util, json, os, resource, signal, sys, time, traceback
from hashlib import sha256
from pathlib import Path

OVERLAY=Path(__file__).resolve().parents[1]
ROOT=OVERLAY.parent
BASE=ROOT/"source-D"
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
own=module(OVERLAY/"tools/cpp_v8_owned_process.py","cpp_v8_owned_controls")
writer=module(OVERLAY/"tools/benchmark_hia_verified_kernels_cpp_v8.py","cpp_v8_writer_controls")
reader=module(OVERLAY/"tools/read_hia_verified_kernel_cpp_campaign_v8.py","cpp_v8_reader_controls")
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    began=time.monotonic();deadline=began+300
    work=args.output.absolute();work.mkdir(mode=0o700);logs=work/"logs";logs.mkdir()
    report={"schema":"hia.cpp-v8.pre-timing-controls.v1","passed":False,"controls":[],
            "commands":[],"performance_samples":0,"experimental_model_calls":0,
            "development_model_cost":"unknown; not recorded as zero","work_seconds":300,
            "term_seconds":5,"kill_seconds":5}
    def check(name,call):
        tick=time.monotonic_ns();call();report["controls"].append({"name":name,"passed":True,"wall_ns":time.monotonic_ns()-tick})
    def reject(call,kind=ValueError,contains=None):
        try:call()
        except kind as exc:
            if contains is not None:assert contains in str(exc),str(exc)
            return
        raise AssertionError("required rejection did not occur")
    def command(label,argv,seconds=20,accepted=True,code=0):
        row=own.run_owned(label,[str(x)for x in argv],BASE,env,min(deadline,time.monotonic()+seconds),logs)
        report["commands"].append(row)
        assert row["cleanup_complete"] and row["observed_echild"] and row["error"] is None and not row["log_limit"],row
        assert row["passed"] is accepted,row
        if code is not None:assert row["returncode"]==code,row
        return row
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        report["owner_admission"]=own.enable_subreaper()
        env,report["environment_admission"]=own.admit_private_environment(dict(os.environ))
        env.update(PATH=str(ROOT/"python/bin")+":/home/qq/.cargo/bin:/usr/bin:/bin",
                   TMPDIR=str(ROOT/"tmp"),PYTHONDONTWRITEBYTECODE="1",GIT_OPTIONAL_LOCKS="0",
                   GIT_NO_LAZY_FETCH="1",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_TERMINAL_PROMPT="0")
        for name,program,seconds,accepted,code in [
            ("owner-normal",'print("normal owned child")',5,True,0),
            ("owner-nonzero",'raise SystemExit(7)',5,False,7),
            ("owner-timeout",'import time; time.sleep(30)',0.15,False,None),
            ("owner-escaped-session",'import os,time; p=os.fork(); (os.setsid(),time.sleep(30)) if p==0 else print(p)',5,False,0),
            ("owner-terminated-adopted",'import os,time; p=os.fork(); os._exit(0) if p==0 else time.sleep(0.05)',5,True,0)]:
            row=command(name,[sys.executable,"-I","-B","-c",program],seconds,accepted,code)
            assert row["timed_out"] is (name=="owner-timeout")
            if name=="owner-escaped-session":assert row["unexpected_children_after_leader"] and row["signals"] and row["adopted_children_reaped"]
            if name=="owner-terminated-adopted":assert row["adopted_children_reaped"] and not row["signals"]
            report["controls"].append({"name":name,"passed":True,"actual_outcome":row["passed"]})
        for path in sorted((OVERLAY/"tools").glob("*.py")):
            check("syntax:"+path.name,lambda path=path:compile(path.read_bytes(),str(path),"exec"))
        prepared=reader.inputs(BASE)
        protocol,current,v6,v7,previous,original_protocol,profiles,audited=prepared
        original=writer.input_snapshot(BASE)[2]
        expected=reader.expected_comparison(v6,original_protocol)
        check("independent-1661-full-inventory",lambda:reader.require(
            reader.wire(expected)==reader.wire(writer.comparison_inventory(original)) and
            len(expected)==1661 and len(profiles)==18 and len(v6.expected_cases(original_protocol))==763,
            "independent inventory mismatch"))
        # Positive profile admission must reach the absent result, never claim readback PASS.
        check("complete-profile-admitted-before-result",lambda:reject(
            lambda:v6.readback(BASE,work/"absent-result",previous,original_protocol,profiles,current_linker_profile=current),
            FileNotFoundError))
        mutations=[
            ("flags",lambda p:p["flags"].append("--allow-shlib-undefined")),
            ("path",lambda p:p.update(path="/usr/bin/ld")),
            ("scope",lambda p:p.update(scope="historical qualification")),
            ("extra",lambda p:p.update(extra=True)),
            ("false-to-zero",lambda p:p.update(historical_qualification_reused=0)),
            ("old-sha",lambda p:p.update(historical_sha256=p["sha256"])),
            ("new-sha",lambda p:p.update(sha256=p["historical_sha256"]))]
        for label,change in mutations:
            altered=copy.deepcopy(current);change(altered)
            check("reject-profile-"+label,lambda altered=altered:reject(lambda:v6.readback(
                BASE,work/"absent-result",previous,original_protocol,profiles,current_linker_profile=altered),
                ValueError,"complete predeclared v8 linker profile differs"))
        check("reject-profile-omitted",lambda:reject(lambda:v6.readback(
            BASE,work/"absent-result",previous,original_protocol,profiles),ValueError,"explicit v8"))
        for raw in ('{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}'):
            check("strict-json:"+raw,lambda raw=raw:reject(lambda:reader.strict_json(raw)))
        sample={"batch":0,"calls":1000,"checksum":123,"elapsed_ns":10000,"ns_per_call":10.0}
        check("valid-raw-sample",lambda:reader.sample_check(sample,0,1000,123))
        for field,value in [("batch",True),("calls",True),("checksum",124),("elapsed_ns",0),("ns_per_call",float("inf")),("ns_per_call",11.0)]:
            changed=dict(sample);changed[field]=value
            check("reject-sample-"+field+"-"+str(value),lambda changed=changed:reject(lambda:reader.sample_check(changed,0,1000,123)))
        # A complete-state assertion is required even with authentic source/profile input.
        incomplete=work/"incomplete.json";incomplete.write_text(json.dumps({"schema":"hepta.hia.verified-kernel-microbench.v8.cpp-campaign","ok":False,"status":"failed"}))
        check("reject-incomplete-campaign",lambda:reject(lambda:reader.readback(BASE,incomplete,prepared),ValueError,"did not complete"))
        os.sched_setaffinity(0,{15})
        cpp=work/"reference-cpp.so";driver=work/"driver-layout"
        command("compile-cpp",["/usr/bin/g++",*protocol["cpp_flags"],OVERLAY/protocol["cpp_source"]["path"],"-o",cpp])
        command("compile-original-driver",["/usr/bin/gcc","-O3","-std=c11",BASE/"benchmarks/hia_verified_kernels/driver_layout.c","-ldl","-o",driver])
        checksums=v7.independent_checksums(original_protocol)
        spans=[c for c in expected if c["arm"]=="cpp" and c["mode"]!="scalar"]
        assert len(spans)==138
        for i,case in enumerate(spans):
            label=f"untimed-cpp-{i:03d}"
            command(label,[driver,case["mode"],cpp,"reference_"+case["mode"],21,
                    original_protocol["span_iterations"][str(case["length"])],case["length"],
                    case["gap"],case["address_order"],"--validate-only"])
            records=[reader.strict_json(line)for line in(logs/(label+".stdout")).read_bytes().splitlines()]
            assert len(records)==2 and records[0]["validation_only"] is True
            v7.validate_observation(dict(records[0],validation_only=False),case,[15])
            assert reader.wire(records[1])==reader.wire({"record":"validation","ok":True,"timed_samples":0,
                "length":case["length"],"offsets_checked":16,"checksum":checksums[case["mode"],case["length"]]})
        report["controls"].append({"name":"all-138-real-Cpp-untimed-layouts","passed":True,"cases":138,"timed_samples":0})
        scalar_code='import ctypes; d=ctypes.CDLL('+repr(str(cpp))+'); f=d.reference_madd; f.argtypes=[ctypes.c_uint64]*3; f.restype=ctypes.c_uint64; v=0x123456789abcdef\nfor i in range(257):\n e=(v*0x9e3779b97f4a7c15+i)&((1<<64)-1); v=f(v,0x9e3779b97f4a7c15,i); assert v==e\nprint("257 scalar wraparound checks passed")'
        command("untimed-cpp-scalar",[sys.executable,"-I","-B","-c",scalar_code])
        invalids=[
            ("extent","f=d.reference_sum; f.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]; f(a,1,2)"),
            ("null","f=d.reference_sum; f.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]; f(None,1,1)"),
            ("overflow","f=d.reference_sum; f.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]; f(ctypes.c_void_p((1<<64)-1),2,2)"),
            ("overlap","f=d.reference_copy; f.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]; f(a,16,a,16,2)")]
        for label,body in invalids:
            code='import ctypes,resource; resource.setrlimit(resource.RLIMIT_CORE,(0,0)); d=ctypes.CDLL('+repr(str(cpp))+'); a=(ctypes.c_ubyte*16)(); '+body+'; raise SystemExit(99)'
            command("reject-cpp-"+label,[sys.executable,"-I","-B","-c",code],accepted=False,code=-signal.SIGABRT)
        report["cpp_image"]=own.file_identity(cpp)
        report["driver_image"]=own.file_identity(driver)
        report["all_original_fixed_object_controls"]=audited
        report["owner_function_sha256"]=own.OWNER_FUNCTION_SHA256
        report["passed"]=True
    except BaseException as exc:
        report["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
    finally:
        reaped=[];signals=[];end=time.monotonic()+5
        while not own.no_children() and time.monotonic()<end:
            for pid in own.direct_children():own.signal_direct_child(pid,signal.SIGKILL,signals)
            own.reap_adopted(None,reaped);time.sleep(0.025)
        report["final_cleanup"]={"observed_echild":own.no_children(),"remaining":own.direct_children(),"signals":signals,"reaped":reaped}
        if not report["final_cleanup"]["observed_echild"] or report["final_cleanup"]["remaining"] or signals:report["passed"]=False
        report["wall_seconds"]=time.monotonic()-began
        pin=own.write_json(work/"REPORT.json",report)
        print(json.dumps({"passed":report["passed"],"controls":len(report["controls"]),"commands":len(report["commands"]),"report":pin,"error":report.get("error")}),flush=True)
    return 0 if report["passed"]else 1
if __name__=="__main__":raise SystemExit(main())
