"""Exercise the actual held-FD/pidfd owner with finite owned shell fixtures only."""
import argparse,hashlib,json,os,shutil,stat,subprocess,sys,time,types
from pathlib import Path
START=time.monotonic();DEADLINE=START+60
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("owner controls 60 seconds")
def save(path,raw,mode=0o600):
    if not isinstance(raw,bytes):raw=(json.dumps(raw,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(),mode);stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert path.read_bytes()==raw
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--component",type=Path,required=True);ap.add_argument("--component-sha256",required=True);ap.add_argument("--output",type=Path,required=True);args=ap.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    root=args.output.absolute();root.mkdir(mode=0o700)
    component=args.component.absolute();raw=component.read_bytes();assert pin(raw)["sha256"]==args.component_sha256
    module=types.ModuleType("isolated_owner_under_test");module.__file__=str(component)
    exec(compile(raw,str(component),"exec"),module.__dict__)
    original_popen=module.subprocess.Popen;original_pidfd_open=module.os.pidfd_open
    shell=Path("/bin/sh").resolve(strict=True)
    fd=os.open(shell,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_size<=4<<20
        shell_raw=b""
        while True:
            block=os.read(fd,65536)
            if not block:break
            shell_raw+=block
        after=os.fstat(fd)
        assert (before.st_dev,before.st_ino,before.st_mode,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
        assert len(shell_raw)==before.st_size and shell_raw[:4]==b"\x7fELF"
    finally:os.close(fd)
    fixture=root/"owned-control-shell";save(fixture,shell_raw,0o500)
    rows=[];report={"schema":"hepta.four-get-inline-owner-controls.v1","passed":False,"component":pin(raw),
      "actual_system_fixture":{"source_path":str(shell),"copy":pin(shell_raw)},
      "scope":"Actual owned Linux processes; no HIA compiler or candidate image is executed.",
      "component_limits_modified":False,"test_fixture_only_short_global_deadline":True,"cases":rows}
    def case(name,wire,*,short=False,late_launch=False,exited_timeout=False,fail_pidfd=False,cleanup_timeout=False):
        check();owner=module.Owner(fixture)
        module.DEADLINE_NS=time.monotonic_ns()+(80_000_000 if short else 5_000_000_000)
        module.DEADLINE=module.DEADLINE_NS/1e9
        def launch(*args,**kwargs):
            child=original_popen(*args,**kwargs)
            if late_launch:time.sleep(0.12)
            if exited_timeout or cleanup_timeout:
                communicate=child.communicate;cached=[];calls=[0]
                def race(*args,**kwargs):
                    calls[0]+=1
                    if exited_timeout:
                        if calls[0]==1:
                            cached.append(communicate(*args,**kwargs))
                            raise subprocess.TimeoutExpired("injected post-exit timeout delivery",0.08,
                                output=cached[0][0],stderr=cached[0][1])
                        return cached[0]
                    if calls[0]==2:
                        observed=communicate(*args,**kwargs)
                        raise subprocess.TimeoutExpired("injected cleanup-timeout delivery after actual drain",0.08,
                            output=observed[0],stderr=observed[1])
                    return communicate(*args,**kwargs)
                child.communicate=race
            return child
        module.subprocess.Popen=launch
        if fail_pidfd:
            def unavailable_pidfd(*args,**kwargs):raise OSError(24,"injected repeated pidfd_open failure")
            module.os.pidfd_open=unavailable_pidfd
        try:stdout,stderr,row=owner.call(wire)
        finally:
            module.subprocess.Popen=original_popen;module.os.pidfd_open=original_pidfd_open
            module.DEADLINE_NS=int(DEADLINE*1e9);module.DEADLINE=DEADLINE
            owner.close()
        row.update(case=name,prepared_input=pin(wire))
        save(root/(name+".stdin"),wire);save(root/(name+".stdout"),stdout);save(root/(name+".stderr"),stderr)
        rows.append(row)
        if fail_pidfd:assert row["error"][0]=="OSError" and len(row["pidfd_open_errors"])==2,row
        else:assert row["error"] is None,row
        if cleanup_timeout:assert row["cleanup_error"][0]=="TimeoutExpired" and not row["streams_complete"],row
        else:assert row["cleanup_error"] is None and row["streams_complete"],row
        assert row["leader_reaped"] and row["owned_group_absent"],row
        assert row["cleanup_seconds"] is None or row["cleanup_seconds"]<=3,row
        return stdout,stderr,row
    try:
        out,err,row=case("complete-output",b"printf 'out'; printf 'err' >&2; exit 0\n")
        assert out==b"out" and err==b"err" and row["return_code"]==0 and not row["timed_out"]
        out,err,row=case("nonzero-output",b"printf 'before'; printf 'failure' >&2; exit 17\n")
        assert out==b"before" and err==b"failure" and row["return_code"]==17 and not row["timed_out"]
        out,err,row=case("large-pipe",b"i=0; while [ \"$i\" -lt 16384 ]; do printf '12345678'; i=$((i+1)); done\n")
        assert out==b"12345678"*16384 and err==b"" and row["return_code"]==0 and not row["timed_out"]
        out,err,row=case("deadline-kill",b"while :; do :; done\n",short=True)
        assert row["timed_out"] and row["return_code"]==-9 and row["cleanup_seconds"] is not None
        out,err,row=case("late-launch-kill",b"while :; do :; done\n",short=True,late_launch=True)
        assert row["timed_out"] and row["return_code"]==-9 and row["cleanup_seconds"] is not None
        out,err,row=case("exit-before-timeout-delivery",b"printf 'already complete'; exit 0\n",exited_timeout=True)
        assert row["timed_out"] and row["return_code"]==0 and out==b"already complete" and err==b""
        out,err,row=case("repeated-pidfd-failure",b"while :; do :; done\n",fail_pidfd=True)
        assert row["return_code"]==-9 and row["cleanup_seconds"]<=3
        assert row["owned_waitable_child_fallback"]["kind"]=="owned-running-child-left-unreaped"
        out,err,row=case("both-timeout-prefixes",b"printf 'prefix'; printf 'errorprefix' >&2; while :; do :; done\n",short=True,cleanup_timeout=True)
        assert row["timed_out"] and row["return_code"]==-9 and out==b"prefix" and err==b"errorprefix"
        assert len(row["raw_stream_prefix_observations"])==2
        assert [v["stage"] for v in row["raw_stream_prefix_observations"]]==["work-timeout","cleanup-timeout"]
        assert all(v["stdout"]["sha256"]==pin(b"prefix")["sha256"] and v["stderr"]["sha256"]==pin(b"errorprefix")["sha256"] for v in row["raw_stream_prefix_observations"])
        assert len(rows)==8
        assert component.read_bytes()==raw and fixture.read_bytes()==shell_raw
        check();report.update(passed=True,elapsed_seconds=time.monotonic()-START)
        save(root/"report.json",report);print("FOUR_GET_OWNER_CONTROLS_PASS "+json.dumps({"cases":len(rows),"elapsed_seconds":time.monotonic()-START}),flush=True);check()
    except BaseException as error:
        report.update(passed=False,error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        save(root/"failure.json",report);raise
if __name__=="__main__":main()
