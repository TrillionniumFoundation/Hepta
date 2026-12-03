"""Execute the original native NDU wheel and package controls on one fixed compiler profile."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,stat,subprocess,sys,time,traceback

def pin(path):
    p=Path(path);s=p.lstat()
    if not stat.S_ISREG(s.st_mode):raise ValueError("nonregular input: "+str(p))
    raw=p.read_bytes()
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def git(source,*args):
    r=subprocess.run(["git",*args],cwd=source,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    if r.returncode:raise ValueError("git identity failed: "+r.stderr.decode(errors="replace"))
    return r.stdout.decode().strip()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("source","output","compiler","source-build","normalizer","python","plan"):
        parser.add_argument("--"+key,type=Path,required=True)
    a=parser.parse_args();os.umask(0o022)
    plan_raw=a.plan.read_bytes();plan=json.loads(plan_raw)
    if pin(__file__)!=plan["driver"]:raise ValueError("driver is not the registered complete bytes")
    if plan["schema"]!="hepta.hia.scan-line-native-ndu-package-plan.v1":raise ValueError("plan schema")
    source=a.source.resolve(strict=True);output=a.output.resolve();output.mkdir(mode=0o700,exist_ok=False)
    report={"schema":"hepta.hia.scan-line-native-ndu-package-observation.v1","status":"HOLD",
            "scope":"DEVELOPMENT_ONLY_COMPONENT","matching_cold_qualification":False,
            "whole_native_delivery_qualified":False,"plan":{"bytes":len(plan_raw),"sha256":sha256(plan_raw).hexdigest()},
            "source_head":plan["source_head"],"source_tree":plan["source_tree"],"commands":[]}
    captured={};started=time.monotonic_ns()
    def capture(p,want=None):
        p=Path(p);got=pin(p)
        if want is not None and got!=want:raise ValueError("physical input differs: "+str(p))
        captured[str(p)]=got
        return got
    try:
        if git(source,"rev-parse","HEAD")!=plan["source_head"]:raise ValueError("source HEAD differs")
        if git(source,"rev-parse","HEAD^{tree}")!=plan["source_tree"]:raise ValueError("source tree differs")
        if git(source,"status","--porcelain=v1","--untracked-files=all"):raise ValueError("source is not clean")
        if (source/".git/objects/info/alternates").exists():raise ValueError("external Git object dependency")
        for name,want in plan["original_scripts"].items():capture(source/name,want)
        capture(a.compiler,plan["compiler"]);capture(a.source_build,plan["source_builder"]);capture(a.normalizer,plan["normalizer"])
        capture(a.plan);capture(__file__)
        if sys.version_info[:3]!=(3,12,14):raise ValueError("interpreter version differs")
        from importlib.metadata import version
        actual={name:version(name)for name in plan["dependencies"]}
        if actual!=plan["dependencies"]:raise ValueError("dependency versions differ")
        report["python"]=sys.version;report["interpreter"]=str(Path(sys.executable).resolve());report["dependencies"]=actual
        env={k:v for k,v in os.environ.items()if k!="DBUS_SESSION_BUS_ADDRESS"and not k.startswith(("HIA_","HEPTA_HIA_"))}
        env.update(PYTHONDONTWRITEBYTECODE="1",PIP_DISABLE_PIP_VERSION_CHECK="1",LC_ALL="C",LANG="C")
        wheel=output/"wheel";policy=output/"native-package-controls"
        commands=[
            ("original-wheel",[str(a.python),"-I","-B",str(source/"tools/qualify_hia_ndu_native_wheel.py"),
             "--source",str(source),"--output",str(wheel),"--compiler",str(a.compiler),
             "--source-build",str(a.source_build),"--normalizer",str(a.normalizer),"--python",str(a.python),"--pip-python",str(a.python)]),
            ("original-173-package-controls",[str(a.python),"-I","-B",str(source/"tools/qualify_hia_ndu_native_package.py"),
             "--source",str(source),"--component",str(wheel),"--compiler",str(a.compiler),"--output",str(policy)])]
        for name,argv in commands:
            directory=output/name;directory.mkdir(mode=0o700)
            (directory/"intent.json").write_text(json.dumps({"argv":argv,"aggregate_owner_seconds":600,
              "original_cleanup_seconds":3,"original_scripts_unmodified":True},sort_keys=True,indent=2)+"\n")
            begin=time.monotonic_ns()
            with (directory/"stdout").open("xb")as stdout,(directory/"stderr").open("xb")as stderr:
                child=subprocess.run(argv,cwd=source,env=env,stdout=stdout,stderr=stderr)
            row={"name":name,"argv":argv,"returncode":child.returncode,"elapsed_ns":time.monotonic_ns()-begin,
                 "stdout":pin(directory/"stdout"),"stderr":pin(directory/"stderr")}
            (directory/"terminal.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n")
            report["commands"].append(row)
            if child.returncode:raise ValueError("original component refused: "+name)
        w=json.loads((wheel/"result.json").read_bytes())
        if not(w.get("status")=="PASS"and w.get("physical_inputs_unchanged")is True
               and w.get("original_installed_methods")==17 and w.get("default_entries")==3
               and w.get("rank_mutation_controls")==97 and w.get("retained_runner_unchanged")is True):
            raise ValueError("complete retained installed gate not passed")
        p=json.loads((policy/"report.json").read_bytes())
        if not(p.get("passed")is True and p.get("controls")==173 and p.get("accepted")==9
               and p.get("refused")==164 and p.get("physical_inputs_unchanged")is True
               and p.get("original_99_payloads_individually_checked")is True):
            raise ValueError("complete original package controls not passed")
        report.update(status="ORIGINAL_NATIVE_NDU_WHEEL_AND_173_CONTROLS_PASS",wheel_report=pin(wheel/"result.json"),
                      package_report=pin(policy/"report.json"),wheel=w,package_controls=p)
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc())
    finally:
        stable=all(pin(path)==want for path,want in captured.items())
        stable=stable and git(source,"rev-parse","HEAD")==plan["source_head"]
        stable=stable and git(source,"rev-parse","HEAD^{tree}")==plan["source_tree"]
        stable=stable and not git(source,"status","--porcelain=v1","--untracked-files=all")
        report["inputs_unchanged"]=stable;report["input_pins"]=captured;report["elapsed_ns"]=time.monotonic_ns()-started
        (output/"REPORT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in report.items()if k not in ("package_controls","input_pins")},sort_keys=True),flush=True)
    return 0 if report["status"]=="ORIGINAL_NATIVE_NDU_WHEEL_AND_173_CONTROLS_PASS"and report["inputs_unchanged"] else 1
if __name__=="__main__":raise SystemExit(main())
