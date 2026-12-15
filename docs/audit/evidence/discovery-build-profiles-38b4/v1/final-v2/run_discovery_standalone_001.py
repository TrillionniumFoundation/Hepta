"""Bounded observation of the uncommitted discovery source draft."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time
ROOT = Path("/tmp/hia-main-native-composition-38b4")
SOURCE = ROOT / "source-discovery"
OUT = Path('/workspace/scratch/38b49c2e4241/discovery-v2-originals/standalone-001')
OUT.mkdir(exist_ok=False)
def snapshot():
    result = {}
    for path in sorted(SOURCE.rglob("*")):
        if path.is_file():
            raw = path.read_bytes()
            st = path.stat()
            result[path.relative_to(SOURCE).as_posix()] = {
                "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "inode": str(st.st_ino), "mtime_ns": str(st.st_mtime_ns),
                "ctime_ns": str(st.st_ctime_ns), "mode": st.st_mode}
    return result
code = 'import json, sys\nfrom pathlib import Path\nsys.path.insert(0, "/tmp/hia-main-native-composition-38b4/source-discovery")\nfrom tools import generate_hia_cli_discovery_json as g\nfrom hepta import cli\nfrom hepta.hia_agent_assembly import assemble_program\nfrom hepta.hia_program_runtime import _Machine, _Owner, _View\nout=Path("/workspace/scratch/38b49c2e4241/discovery-v2-originals/standalone-001")\nraw=g.standalone_capabilities_source()\n(out/"generated.hepta").write_bytes(raw)\nprogram=assemble_program(raw)\nexpected=cli.agent_capabilities()\nexpected["implementation"]="hia_native"\nbuild=expected["build"]\nbuild["selfhost"]["hosted_cli_and_publication"]=False\nshared=build["auto_shared"]\nshared["selection"]="admitted scalar Core or a supported SIMD kernel"\nshared["simd_target_isas"]=["sse2","avx2","avx512"]\nshared["simd_native_selection"]={"applies_to":["implicit","native"],"preference":["avx512","avx2","sse2"],"scope":"features and OS vector state enabled on every CPU in the current affinity mask"}\nshared["simd_kernels"]=["sum_u8","all_zero_u8","copy_u8"]\nbuild["native_shared"]="ordinary linked native ABI; ABI inventory checked, no machine verification claim"\nwire=(json.dumps(expected,indent=2,ensure_ascii=False,sort_keys=True)+"\\n").encode()\n(out/"expected.json").write_bytes(wire)\nobservations=[]\nfor name,stdin,output_size,work_size,status in [\n("full",b"",len(wire)+17,128,len(wire)),\n("short-output",b"",len(wire)-1,128,4294967293),\n("short-work",b"",len(wire)+17,127,4294967293),\n("nonempty-request",b"x",len(wire)+17,128,4294967293)]:\n    before=[stdin,b"\\xa5"*output_size,b"\\x33"*work_size]\n    owners=[_Owner(i,bytearray(data)) for i,data in enumerate(before)]\n    machine=_Machine(program,10000000,8<<20,None,128)\n    returned=machine.invoke(machine.functions["f0"],[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)])\n    assert list(returned)==[status], (name,returned)\n    assert bytes(owners[0].data)==before[0] and bytes(owners[2].data)==before[2]\n    assert bytes(owners[1].data)==(wire+b"\\xa5"*17 if name=="full" else before[1])\n    (out/(name+".output")).write_bytes(bytes(owners[1].data))\n    observations.append({"name":name,"status":status,"complete_output_checked":True,"request_and_workspace_unchanged":True})\n(out/"OBSERVATIONS.json").write_text(json.dumps({"cases":observations,"sources":g.identities(standalone=True),"native_execution":False},indent=2)+"\\n")\nprint(json.dumps({"cases":len(observations),"hia_bytes":len(raw),"json_bytes":len(wire),"sources":len(g.identities(standalone=True)),"passed":True}))\n'
before = snapshot()
argv = [sys.executable, "-I", "-S", "-B", "-c", code]
report = {"schema": "hia.discovery.standalone.vm-observation.v1",
          "subject": "uncommitted source-discovery draft; not a frozen product",
          "argv": argv, "timeout_seconds": 60, "before": before,
          "native_execution": False, "normal_generation": True, "default_frozen_profile_not_yet_updated": False,
          "installation_run": False, "cold_run": False}
start = time.monotonic_ns()
try:
    observed = subprocess.run(argv, cwd=SOURCE, env={"PATH":"/usr/bin:/bin", "LANG":"C.UTF-8"},
                              capture_output=True, timeout=60)
    report["returncode"] = observed.returncode
    (OUT / "stdout").write_bytes(observed.stdout)
    (OUT / "stderr").write_bytes(observed.stderr)
except BaseException as error:
    report["exception"] = {"type":type(error).__name__, "message":str(error)}
finally:
    report["elapsed_ns"] = str(time.monotonic_ns() - start)
    report["after"] = snapshot()
    report["source_unchanged"] = before == report["after"]
    report["passed"] = report.get("returncode") == 0 and report["source_unchanged"]
    (OUT / "RESULT.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({k:report[k] for k in ("passed","source_unchanged","elapsed_ns")}))
raise SystemExit(0 if report["passed"] else 1)

