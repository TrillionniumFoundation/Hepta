"""Drive the checked Linux controller with new payloads, receipts and malformed observations."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_control import read,validate
from control_flow import make,pin,canonical,need
from job_plan import envelope,json_wire
from cross_cli import M3


def challenge(root,compiler):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated Linux test")
    os.umask(0o077)
    data=read()
    validate(data)
    sys.path.insert(0,str(root))
    from cli_cases import profile
    s,meta=make(root)
    need(meta==data["phone/schedule.json"] and pin(compiler.read_bytes())==M3,"frozen control source and compiler")
    expected=data["linux/linux.json"]["images"]["controller"]
    events=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        exe=d/"controller"
        p=subprocess.run([compiler],input=profile(s.control.src),cwd=d,env={"PATH":"","LANG":"C"},
                         timeout=30,check=True,capture_output=True)
        need(not p.stderr and pin(p.stdout)==expected,"independently reviewed executable")
        exe.write_bytes(p.stdout)
        exe.chmod(0o500)

        def call(tag,raw,out,status=0):
            result=subprocess.run([exe],input=raw,cwd=d,env={"PATH":"","LANG":"C"},
                                  timeout=20,capture_output=True)
            need(result.returncode==status and result.stdout==out and not result.stderr,
                 (tag,"unexpected observation",result.returncode,len(result.stdout)))
            events.append([tag,len(raw),pin(raw),result.returncode,len(out),pin(out)])

        metadata=s.expected["alpha-profile"]
        profile_hash=s.control.base["profile"]
        catalog=s.control.base["catalog"]
        start=b"A000"+profile_hash.encode()+catalog.encode()+metadata
        call("control",start,b"Q")
        for name,offset,reason in (("metadata",132,42),("profile",4,43),("catalog",68,44)):
            bad=bytearray(start)
            bad[offset]^=1
            call(name,bad,f"!{reason}".encode())
        for index,frame in enumerate((b"X",b"A",b"Q",b"C",b"D",b"R",b"R"+b"0"*136)):
            call("header-"+str(index),frame,b"!56")
        call("above-frame-bound",b"X"*262145,b"",2)

        for n in (2,9,10,55,56,63,64,65,99,100,255,256,4096,249999,250000,250001):
            payload=b"\4"+(bytes(range(251))*(1+n//251))[:n-1]
            _,body=envelope(profile_hash,"alpha",payload)
            request=pin(body).encode()
            wire=b"Qsa000"+body+b"\0"+payload
            call("length-"+str(n),wire,b"C"+request if n<=250000 else b"!46")
            if n<=4096:
                call("changed-"+str(n),wire[:-1]+bytes([wire[-1]^1]),b"!46")
        _,body=envelope(profile_hash,"beta",b"\x04new")
        identity=pin(body).encode()
        call("new-claim",b"C000"+identity*2,b"D")
        call("existing",b"C001"+identity*2,b"!47")
        call("different-claim",b"C001"+identity+b"0"*64,b"!50")
        call("failed-child-with-output",b"Ds"+identity+b"002x",b"!52")
        call("zero-missing-output",b"Ds"+identity+b"000",b"!52")
        call("unexpected-exit",b"Ds"+identity+b"127",b"!48")
        call("non-decimal-exit",b"Ds"+identity+b"1x0",b"!48")
        call("changed-claim",b"R"+identity+b"0"*64+b"000000---",b"!50")
        for n in (0,1,9,10,99,100,511,1024,8193,110111):
            raw=(bytes(range(256))*(1+n//256))[:n]
            rc=0 if n else 2
            receipt=json_wire(dict(cancelled=False,exit_code=rc,output_bytes=n,output_complete=True,
                              output_sha256=pin(raw),request_sha256=identity.decode(),timed_out=False))
            call("publish-"+str(n),b"Ds"+identity+f"{rc:03d}".encode()+raw,b"P"+receipt)
            head=b"R"+identity*2+f"{len(receipt):06d}{rc:03d}".encode()
            call("reopen-"+str(n),head+receipt+raw,b"T"+receipt)
            call("alter-status-"+str(n),head[:-3]+b"bad"+receipt+raw,b"!51")
            call("alter-receipt-"+str(n),head+b"X"+receipt[1:]+raw,b"!52")
            call("alter-output-"+str(n),head+receipt+raw+b"x",b"!52")
        need(pin(exe.read_bytes())==expected,"unaltered controller")
    need(not d.exists() and pin(compiler.read_bytes())==M3,"complete cleanup")
    print(json.dumps(dict(commands=len(events),ordered=pin(canonical(events)),bytes=sum(r[1] for r in events)),
                     sort_keys=True))


if __name__=="__main__":
    challenge(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
