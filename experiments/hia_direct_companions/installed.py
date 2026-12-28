"""Verify the installed Store before and after the original direct runtime tests."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

PACKAGE="d5d1189a24cec04503e75072472a9c4c9ab6c1f6fc0323f23572994c24b5f59f"
SERVICE="3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
CONTROL="2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e"


def need(test,msg):
    if not test:
        raise ValueError(msg)


def check(cold,files,pin):
    release=cold/"store"/PACKAGE
    wire=(cold/"package").read_bytes()
    need(pin(cold/"package")==pin(cold/"again")==PACKAGE and len(wire)==6006711,"package")
    need(not release.is_symlink() and {f.name for f in release.iterdir()}==files,"inventory")
    for f in release.iterdir():
        mode=0o400 if f.name.endswith(".bin") else 0o500
        need(f.is_file() and not f.is_symlink() and f.stat().st_nlink==1 and
             f.stat().st_mode&0o7777==mode and pin(f)==pin(cold/"stage"/f.name),f.name)
    service=cold/"base/service/releases"/SERVICE
    pack=cold/"base/control/native/store/hia-directory-package-build"
    selector=subprocess.run([service/"hia-select","verify",cold/"store","1",PACKAGE],
                            input=wire,capture_output=True,check=True,timeout=20,env={"PATH":""})
    need(not selector.stderr and selector.stdout==(cold/"verified.json").read_bytes(),"selector")
    result=subprocess.run([pack,release],input=b"",capture_output=True,check=True,timeout=20,env={"PATH":""})
    need(result.stdout==wire and result.stderr==(PACKAGE+"\n").encode(),"repack")


def main():
    root,cold,reference,target=map(lambda p:Path(p).resolve(),sys.argv[1:])
    rt=cold.parent/"source/experiments/hia_direct_store/runtime.py"
    api=runpy.run_path(str(rt))
    pin=api["pin"]
    need(pin(rt)=="f3dcd80c5c72dd2a0666c3b03e4b627e094be87fd424082638633cc55aac13e4","observer")
    doc=reference/"qualification.json"
    proof=pin(doc)
    meta=json.loads(doc.read_bytes())
    need(meta["status"]=="NATIVE_STORE_DIRECT_PASS" and meta["tests_run"]==3 and
         meta["engine_compiler_sha256"]==pin(cold/"engine/g3.flat"),"reference")
    r=cold/"store"/PACKAGE
    args=(r/"hia-agent-store",r,r/"hia-agent-store-init",r/"hia-agent-batch-commit",
          r/"hia-sqlite-agent-cost-sequence")
    files={f.name for f in args if f!=r}|{"module-"+str(i)+".bin" for i in range(4)}
    check(cold,files,pin)
    need(api["artifacts"](*args)==meta["artifacts"],"artifacts")
    result=unittest.TextTestRunner(verbosity=2).run(api["runtime_suite"](*args,target))
    need(api["complete_result"](result,3),"runtime")
    before=api["records"](reference/"runtime")
    need(before==api["records"](target) and pin(doc)==proof and
         api["artifacts"](*args)==meta["artifacts"],"inventory")
    check(cold,files,pin)
    return dict(package=PACKAGE,controller=CONTROL,service=SERVICE,
                reference=proof,compiler=meta["compiler_sha256"],cold=meta["cold_report_sha256"],
                observer=pin(Path(__file__)),runtime=pin(rt),inventory=before,tests=result.testsRun,
                artifacts=meta["artifacts"],files={f:pin(root/f) for f in
                ("tools/qualify_hia_native_store.py","tests/test_hia_agent_store_runtime.py")})


if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
