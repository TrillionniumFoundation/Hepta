"""Recreate the entire Android session and rerun both Linux objects without ADB."""
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_profile import read,validate
from profile_linux import reconstruct,scalar,make,pin,canonical,need,replay_queue
from recovery_linux import direct,cold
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
        m3=admit("host",anchor,M3)
        admit("x86-m3",m3(profile((root/"examples/hia_bootstrap/selfhost.hepta").read_bytes())),M3)
        cross=admit("x86-cross",m3(profile(cold.files()["cli.hepta"])),CROSS)
        for key,art in s.artifacts.items():
            need(cross(s.raw[key+"-launch"])==art,"reproduced ARM64 "+key)
        planner=admit("planner",m3(profile(s.planner)),PART)
        external={k:planner(s.raw[k]) for k in ("beta-launch","gamma-launch")}
        streams=reconstruct(s,records["phone/results.json"],external)
        checked=direct(s,work,s.artifacts["delta"])
        fresh=scalar(s,work)
        matched=replay_queue(s,work)
        need(matched==records["linux/linux.json"]["profile"],"all result-convention deliveries and controls")
        known=records["linux/linux.json"]["scalar"]
        need(fresh["images"]==known["images"] and all([r[:-1] for r in fresh[k]]==[r[:-1] for r in known[k]]
             for k in ("builds","executions")),"unchanged Linux stdout and exits")
        old=records["linux/linux.json"]["recovery"]
        need(all(old[k]==checked[k] for k in ("versions","builds","policy","observer","slot","driver","bytes")) and
             [r[0] for r in old["samples"]]==[r[0] for r in checked["samples"]],"same native execution cases")
    need(streams==records["linux/linux.json"]["streams"] and not work.exists() and
         compiler.read_bytes()==anchor and r.inputs(root)==inputs,"complete replay")
    print("reconstructed Android streams",*streams,"and executed",len(checked["samples"]),"Linux register comparisons and",len(fresh["executions"]),"CLI comparisons and",len(matched["events"]),"private queue events")


if __name__=="__main__":
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
