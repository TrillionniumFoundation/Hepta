"""Reconstruct both physical streams and both delivered files without ADB."""
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_delivery import read,validate
from delivery_linux import rebuild
from delivery_flow import make,pin,canonical,need,cold
from cross_cli import M3,PART,CROSS


def replay(root,compiler):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 host")
    os.umask(0o077)
    records=read()
    validate(records)
    sys.path.insert(0,str(root))
    from plan import r
    from cli_cases import profile
    inputs=r.inputs(root)
    s,meta=make(root)
    need(canonical(meta)==canonical(records["phone/schedule.json"]),"same full schedule")
    anchor=compiler.read_bytes()
    need(pin(anchor)==M3,"independent M3")

    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        def admit(name,executable,expected):
            need(pin(executable)==expected,"known image "+name)
            path=work/name
            with path.open("xb") as f:
                f.write(executable)
            path.chmod(0o500)
            def run(raw):
                p=subprocess.run([path],input=raw,capture_output=True,cwd=work,env={"PATH":"","LANG":"C"},timeout=30)
                need(not p.returncode and not p.stderr and pin(path.read_bytes())==expected,"known compiler")
                return p.stdout
            return run
        m3=admit("m3",anchor,M3)
        cross=admit("cross",m3(profile(cold.files()["cli.hepta"])),CROSS)
        for key,art in s.artifacts.items():
            need(cross(s.raw[key+"-launch"])==art,"reproduced "+key)
        plan=admit("partition",m3(profile(s.planner)),PART)
        products={}
        for name,key,n,digest,cap,status,rc,size,expected,plain in s.rows:
            if s.expected[name] is None:
                need(key=="partition" and not status,"successful external plans only")
                raw=plan(s.raw[name])
                need(len(raw)==size and pin(raw)==expected,"regenerated planner response")
                products[name]=raw
        need(len(products)==2,"both executed workloads")
        streams=rebuild(s,records["phone/results.json"],products)
    need(streams==records["linux/linux.json"]["streams"] and not work.exists() and
         compiler.read_bytes()==anchor and r.inputs(root)==inputs,"complete replay")
    print("recreated two ARM64 images and both Android streams",*streams)


if __name__=="__main__":
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
