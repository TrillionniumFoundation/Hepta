"""Reconstruct Android audits off-device. Execute only pinned x86-64 Linux tools."""
from pathlib import Path
import os
import platform
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_control import read,validate
from control_linux import rebuild
from control_flow import make,pin,canonical,need
from cross_cli import M3,PART


def replay(root,compiler):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 host")
    os.umask(0o077)
    data=read()
    validate(data)
    sys.path.insert(0,str(root))
    from plan import r
    from cli_cases import profile
    inputs=r.inputs(root)
    s,meta=make(root)
    need(canonical(meta)==canonical(data["phone/schedule.json"]),"recreated schedule")
    original=compiler.read_bytes()
    need(pin(original)==M3,"independent M3")
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        def invoke(name,executable,expected):
            need(pin(executable)==expected,"known image "+name)
            path=work/name
            with path.open("xb") as f:
                f.write(executable)
            path.chmod(0o500)
            def run(raw):
                p=subprocess.run([path],input=raw,capture_output=True,cwd=work,timeout=30,env={"PATH":"","LANG":"C"})
                need(not p.returncode and not p.stderr and pin(path.read_bytes())==expected,"known clean compiler")
                return p.stdout
            return run
        host=invoke("m3",original,M3)
        planner=invoke("partition",host(profile(s.subjects["partition"])),PART)
        external={}
        for name,key,n,digest,cap,status,rc,size,expected,plain in s.rows:
            if s.expected[name] is None:
                need(key=="partition" and not status,"only successful plans are external")
                raw=planner(s.raw[name])
                need(len(raw)==size and pin(raw)==expected,"partition output")
                external[name]=raw
        need(len(external)==3,"complete partition set")
        streams=rebuild(s,data["phone/results.json"],external)
    need(streams==data["linux/linux.json"]["streams"] and not Path(tmp).exists() and
         compiler.read_bytes()==original and r.inputs(root)==inputs,"complete replay")
    print("reconstructed full Android streams",*streams)


if __name__=="__main__":
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
