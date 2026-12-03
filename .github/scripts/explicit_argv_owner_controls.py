"""Original eight owner controls plus an actual explicit-argv invocation."""
import argparse,hashlib,json,os,sys,time,types
from pathlib import Path
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def main():
    p=argparse.ArgumentParser();p.add_argument("--component",type=Path,required=True);p.add_argument("--sha256",required=True);p.add_argument("--controls",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    start=time.monotonic();raw=a.component.read_bytes();assert pin(raw)["sha256"]==a.sha256
    m=types.ModuleType("explicit_owner");m.__file__=str(a.component);exec(compile(raw,str(a.component),"exec"),m.__dict__)
    root=a.output.absolute();root.mkdir(mode=0o700)
    m.DEADLINE_NS=time.monotonic_ns()+5_000_000_000;m.DEADLINE=m.DEADLINE_NS/1e9
    fixture=(a.controls/"owned-control-shell").absolute()
    owner=m.Owner(fixture)
    try:
        stdin=b"printf '%s' \"$0\"; printf '\\n'; printf 'stderr' >&2\n"
        stdout,stderr,row=owner.call(stdin,argv=(b"actual-original-argv-zero",))
        m.save(root,"stdin",stdin);m.save(root,"stdout",stdout);m.save(root,"stderr",stderr);m.save(root,"call.json",row)
        assert stdout==b"actual-original-argv-zero\n" and stderr==b"stderr"
        assert row["return_code"]==0 and row["streams_complete"] and not row["timed_out"]
        assert row["error"] is None and row["cleanup_error"] is None and row["leader_reaped"] and row["owned_group_absent"]
        before_children=Path("/proc/self/task/"+str(os.getpid())+"/children").read_text()
        for argv in ((),(b"a\0b",),["not-tuple"]):
            try:owner.call(b"",argv=argv)
            except AssertionError:pass
            else:raise AssertionError("invalid argv accepted")
        assert Path("/proc/self/task/"+str(os.getpid())+"/children").read_text()==before_children
    finally:owner.close()
    assert a.component.read_bytes()==raw
    result={"passed":True,"component":pin(raw),"actual_explicit_argv":True,"invalid_argv_prelaunch":3,"elapsed_seconds":time.monotonic()-start}
    m.save(root,"report.json",result);print("EXPLICIT_ARGV_OWNER_PASS "+json.dumps(result),flush=True)
    assert time.monotonic()-start<=60
if __name__=="__main__":main()
