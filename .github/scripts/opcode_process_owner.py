"""Actual original-B3 construction and six complete retained input passes; no production mutation."""
import argparse,base64,hashlib,io,json,os,resource,signal,stat,struct,subprocess,sys,time,threading,zipfile
from pathlib import Path
START_NS=time.monotonic_ns();DEADLINE_NS=START_NS+180_000_000_000
START=START_NS/1e9;DEADLINE=DEADLINE_NS/1e9
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("native component 180-second work budget")
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def held(path,maximum=64<<20):
    path=Path(path);assert path.is_absolute() and ".." not in path.parts
    fds=[];parents=[]
    try:
        fds.append(os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fds[-1])
            parents.append((fds[-1],part,fd,os.fstat(fd)));fds.append(fd)
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fds[-1]);fds.append(fd)
        before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1 and before.st_size<=maximum
        chunks=[];amount=0
        while True:
            check();raw=os.read(fd,min(65536,maximum+1-amount))
            if not raw:break
            chunks.append(raw);amount+=len(raw);assert amount<=maximum
        assert amount==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))
        for parent,name,child,old in parents:
            for now in (os.fstat(child),os.stat(name,dir_fd=parent,follow_symlinks=False)):
                assert (now.st_dev,now.st_ino,now.st_mode)==(old.st_dev,old.st_ino,old.st_mode)
        return b"".join(chunks),stamp(before)
    finally:
        for fd in reversed(fds):os.close(fd)
def save(root,name,raw,mode=0o600):
    if not isinstance(raw,bytes):raw=(json.dumps(raw,sort_keys=True,indent=2)+"\n").encode()
    path=root/name
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(),mode);stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert path.read_bytes()==raw
    return pin(raw)
def absent(pid):
    try:os.killpg(pid,0)
    except ProcessLookupError:return True
    return False
def reaped(pid):
    try:os.waitpid(pid,os.WNOHANG)
    except ChildProcessError:return True
    return False
class Owner:
    def __init__(self,observer):
        self.path=observer;self.before=held(observer);self.fd=os.open(observer,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        assert stamp(os.fstat(self.fd))==self.before[1] and stat.S_IMODE(self.before[1][2])==0o500
        try:
            probe=os.pidfd_open(os.getpid())
            try:signal.pidfd_send_signal(probe,0)
            finally:os.close(probe)
        except BaseException:
            os.close(self.fd);self.fd=-1;raise
    def close(self):
        fd=self.fd;self.fd=-1
        try:
            assert stamp(os.fstat(fd))==self.before[1] and held(self.path)==self.before
        finally:os.close(fd)
    def call(self,wire,argv=None):
        if argv is not None:
            assert type(argv) is tuple and 0<len(argv)<=64
            assert all(type(value) is bytes and len(value)<=4095 and b"\0" not in value for value in argv)
        check()
        assert signal.getsignal(signal.SIGCHLD)==signal.SIG_DFL
        assert threading.active_count()==1 and len(os.listdir("/proc/self/task"))==1
        started=time.monotonic_ns();deadline_ns=min(DEADLINE_NS,started+20_000_000_000)
        process=None;pidfd=None;cleanup_start=None;timed_out=False;error=None;cleanup_error=None
        stdout=b"";stderr=b"";streams_complete=False;work_ended=None
        prefix_events=[];pidfd_errors=[];pidfd_signal_errors=[];fallback_proof=None
        usage_before=resource.getrusage(resource.RUSAGE_CHILDREN)
        def observe_prefix(stage,out,err,*,complete=False):
            nonlocal stdout,stderr,streams_complete
            if not complete:
                prefix_events.append({"stage":stage,
                    "stdout":None if out is None else {**pin(out),"base64":base64.b64encode(out).decode()},
                    "stderr":None if err is None else {**pin(err),"base64":base64.b64encode(err).decode()}})
            for name,new in (("stdout",out),("stderr",err)):
                if new is None:continue
                assert isinstance(new,bytes)
                old=stdout if name=="stdout" else stderr
                if not (new.startswith(old) or old.startswith(new)):
                    prefix_events.append({"stage":stage+"-incomparable-"+name,"raw":{**pin(new),"base64":base64.b64encode(new).decode()}})
                    raise ValueError("observed cumulative stream prefixes differ")
                if complete and not new.startswith(old):
                    raise ValueError("complete stream regressed behind its observed prefix")
                retained=new if len(new)>=len(old) else old
                if name=="stdout":stdout=retained
                else:stderr=retained
            if complete:streams_complete=True
        def open_child_pidfd():
            try:return os.pidfd_open(process.pid)
            except BaseException as exc:
                pidfd_errors.append({"type":type(exc).__name__,"error":str(exc)})
                raise
        def signal_waitable_child():
            nonlocal fallback_proof
            assert signal.getsignal(signal.SIGCHLD)==signal.SIG_DFL
            assert threading.active_count()==1 and len(os.listdir("/proc/self/task"))==1
            # WNOWAIT keeps this process's unreaped child identity reserved.
            # The only possible waiter in this single-threaded observer is held
            # out by Popen's wait lock until the signal has been delivered.
            with process._waitpid_lock:
                info=os.waitid(os.P_PID,process.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
                if info is not None:
                    assert info.si_pid==process.pid
                    fallback_proof={"kind":"owned-exited-child-left-unreaped","pid":process.pid,"waitid_pid":info.si_pid,"waitid_code":info.si_code,"waitid_status":info.si_status}
                    return
                fallback_proof={"kind":"owned-running-child-left-unreaped","pid":process.pid,"single_thread":True,"SIGCHLD_default":True,"WNOWAIT":True}
                os.kill(process.pid,signal.SIGKILL)
        try:
            command=["/proc/self/fd/"+str(self.fd)] if argv is None else list(argv)
            executable={} if argv is None else {"executable":"/proc/self/fd/"+str(self.fd)}
            process=subprocess.Popen(command,**executable,pass_fds=(self.fd,),
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,
                env={"PATH":"","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"})
            pidfd=open_child_pidfd()
            remaining=(deadline_ns-time.monotonic_ns())/1e9
            if remaining<=0:raise subprocess.TimeoutExpired("native observer launch",20)
            observed_stdout,observed_stderr=process.communicate(wire,timeout=remaining)
            work_ended=time.monotonic_ns()
            observe_prefix("work-complete",observed_stdout,observed_stderr,complete=True)
        except subprocess.TimeoutExpired as exc:
            timed_out=True;work_ended=time.monotonic_ns()
            try:observe_prefix("work-timeout",exc.stdout,exc.stderr)
            except BaseException as prefix_error:error=(type(prefix_error).__name__,str(prefix_error))
        except BaseException as exc:
            work_ended=time.monotonic_ns();error=(type(exc).__name__,str(exc))
        cleanup_start=time.monotonic_ns();cleanup_deadline=cleanup_start+3_000_000_000
        try:
            if process is not None and (timed_out or error is not None):
                if process.poll() is None:
                    if pidfd is None:
                        try:pidfd=open_child_pidfd()
                        except BaseException:signal_waitable_child()
                    if pidfd is not None:
                        try:signal.pidfd_send_signal(pidfd,signal.SIGKILL)
                        except ProcessLookupError:pass
                        except OSError as signal_error:
                            pidfd_signal_errors.append({"type":type(signal_error).__name__,"error":str(signal_error)})
                            signal_waitable_child()
                remaining=(cleanup_deadline-time.monotonic_ns())/1e9
                if remaining<=0:raise TimeoutError("original three-second cleanup exhausted")
                try:
                    observed_stdout,observed_stderr=process.communicate(timeout=remaining)
                    observe_prefix("cleanup-complete",observed_stdout,observed_stderr,complete=True)
                except subprocess.TimeoutExpired as exc:
                    observe_prefix("cleanup-timeout",exc.stdout,exc.stderr)
                    raise
        except BaseException as exc:
            cleanup_error=(type(exc).__name__,str(exc));streams_complete=False
        finally:
            if pidfd is not None:
                try:os.close(pidfd)
                except BaseException as exc:
                    cleanup_error=("PidfdCloseFailure",type(exc).__name__+": "+str(exc))
        leader_reaped=False;group_absent=False
        try:
            leader_reaped=process is not None and process.returncode is not None and reaped(process.pid)
            group_absent=leader_reaped and absent(process.pid)
        except BaseException as exc:
            cleanup_error=("TerminalProbeFailure",type(exc).__name__+": "+str(exc))
        usage_after=resource.getrusage(resource.RUSAGE_CHILDREN);ended=time.monotonic_ns()
        cleanup_seconds=(ended-cleanup_start)/1e9
        if cleanup_seconds>3:
            cleanup_error=("LateCleanup","complete terminal observation exceeded three seconds")
        row={"pid":None if process is None else process.pid,"return_code":None if process is None else process.returncode,
             "timed_out":timed_out,"error":error,"cleanup_error":cleanup_error,"streams_complete":streams_complete,
             "work_deadline_monotonic_ns":str(deadline_ns),"started_monotonic_ns":str(started),
             "work_ended_monotonic_ns":None if work_ended is None else str(work_ended),"ended_monotonic_ns":str(ended),
             "actual_child_wall_ns":str(ended-started),"prepared_stdin":pin(wire),"stdout":pin(stdout),"stderr":pin(stderr),
             "explicit_argv_hex":None if argv is None else [value.hex() for value in argv],
             "raw_stream_prefix_observations":prefix_events,"pidfd_open_errors":pidfd_errors,"pidfd_signal_errors":pidfd_signal_errors,"owned_waitable_child_fallback":fallback_proof,
             "cleanup_seconds":cleanup_seconds,"leader_reaped":leader_reaped,"owned_group_absent":group_absent,
             "child_user_cpu_seconds":usage_after.ru_utime-usage_before.ru_utime,
             "child_system_cpu_seconds":usage_after.ru_stime-usage_before.ru_stime,
             "major_faults":usage_after.ru_majflt-usage_before.ru_majflt,"minor_faults":usage_after.ru_minflt-usage_before.ru_minflt}
        return stdout,stderr,row
def keep(z,index,name,raw):
    entry=zipfile.ZipInfo(name);entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100600<<16
    z.writestr(entry,raw);index.append({"path":name,"mode":0o600,**pin(raw)})
def frame(image,source,q=None):
    if q is None:q=[len(image),len(source),1<<20,1<<20,0,(1<<64)-1]
    else:q=list(q);q[0]=len(image)
    assert len(q)==6 and q[1]==len(source) and 0<q[2]<=1<<20 and 0<q[3]<=1<<20 and q[5]==(1<<64)-1
    return b"HIAOBS02"+struct.pack("<6Q",*q)+image+source,q
def validate(stdout,stderr,row,source,q):
    assert row["error"] is None and row["cleanup_error"] is None and row["streams_complete"] and not row["timed_out"] and row["return_code"]==0 and not stderr,row
    assert row["work_ended_monotonic_ns"] is not None and int(row["work_ended_monotonic_ns"])<=int(row["work_deadline_monotonic_ns"]),row
    assert row["leader_reaped"] and row["owned_group_absent"],row
    assert row["cleanup_seconds"] is None or row["cleanup_seconds"]<=3,row
    assert stdout[:8]==b"HIAOBR02" and len(stdout)==24+len(source)+q[2]+q[3]
    assert stdout[24:24+len(source)]==source
    returned,interval=struct.unpack_from("<2Q",stdout,8)
    row.update(result_u64=str(returned),reported_native_interval_ns=str(interval),complete_observer_frame_admitted=True)
    return returned,stdout[24+len(source):24+len(source)+q[2]],stdout[-q[3]:],stdout[:16]+stdout[24:]
def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    ap=argparse.ArgumentParser();ap.add_argument("--inputs",type=Path,required=True);ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--mode",choices=("construct","compare"),required=True);ap.add_argument("--construction",type=Path)
    ap.add_argument("--self-sha256",required=True);args=ap.parse_args()
    inputs=args.inputs.absolute();out=args.output.absolute();out.mkdir(mode=0o700)
    self_before=held(Path(__file__).absolute());assert pin(self_before[0])["sha256"]==args.self_sha256
    physical={}
    def take(path,expected=None):
        path=path.absolute();raw,version=held(path)
        if expected is not None:assert pin(raw)==expected
        physical[str(path)]=(raw,version)
        return raw
    restoration=take(inputs/"restoration-report.json");assert json.loads(restoration)["passed"]
    b3=take(inputs/"original/native/original-B3.flat",{"bytes":641344,"sha256":"acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"})
    baseline=take(inputs/"candidate/get-inline-four-source-v5/baseline.hepta",{"bytes":474960,"sha256":"4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"})
    candidate=take(inputs/"candidate/get-inline-four-source-v5/candidate.hepta",{"bytes":475120,"sha256":"341dc327f4f1c0b449dceb0d342c6d51f8f207c24c6fbca6b3957f015a170071"})
    source_report=take(inputs/"candidate/get-inline-four-source-v5/report.json",{"bytes":24925,"sha256":"da3c2e1b5ed542316d6dd3488fc8eba64ce710762fc5ee54ab76c51129118a33"})
    assert json.loads(source_report)["status"]=="SOURCE_COUNT_AND_ALPHA_RELATION_PASS_NOT_NATIVE_QUALIFIED"
    observer=inputs/"original/native/original-native-observer"
    take(observer,{"bytes":1107,"sha256":"830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30"})
    owner=Owner(observer);calls=[];members=[];arms=[]
    report={"schema":"hepta.four-get-inline.native-component.v1","status":"HOLD","mode":args.mode,
      "scope":"Independent fixed-image construction or exact original names/signed inputs; no original cold or installed gate is rerun.",
      "source_commit":"5cd0aac79eb88481930ff777cbcce5a566b5ab9a","source_observer_run":47097905404,
      "work_seconds":180,"per_call_seconds":20,"cleanup_seconds":3,"whole_cold_qualified":False,
      "original_product_refs_changed":False,"general_private_call_frame_equivalence":"PENDING_SEPARATE_REVIEW",
      "source_only_prior_result_is_not_native_qualification":True,"RSS_measured":False,
      "calls":calls,"arms":arms,"input_restoration_report":pin(restoration),"source_report":pin(source_report),
      "self":pin(self_before[0])}
    try:
        with zipfile.ZipFile(out/"native-exchanges.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            if args.mode=="construct":
                def compile_one(name,image,source):
                    wire,q=frame(image,source);keep(z,members,name+"/stdin.bin",wire)
                    stdout,stderr,row=owner.call(wire);row["name"]=name;row["image"]=pin(image);row["source"]=pin(source);calls.append(row)
                    keep(z,members,name+"/stdout.bin",stdout);keep(z,members,name+"/stderr.bin",stderr)
                    returned,output,workspace,normalized=validate(stdout,stderr,row,source,q)
                    row["workspace_header"]={str(i):str(struct.unpack_from("<Q",workspace,i)[0]) for i in (0,8,16,24,40,48,64,1024)}
                    assert 0<returned<=q[2],row
                    product=output[:returned];row["product"]=pin(product)
                    keep(z,members,name+"/call.json",(json.dumps(row,sort_keys=True)+"\n").encode())
                    return product,normalized
                old,old_frame=compile_one("01-baseline-reproduction",b3,baseline);assert old==b3
                new,new_frame=compile_one("02-candidate-build",b3,candidate)
                repeated,repeated_frame=compile_one("03-candidate-repeat",b3,candidate);assert repeated==new and repeated_frame==new_frame
                old_again,back_frame=compile_one("04-candidate-original-source",new,baseline);assert old_again==b3 and back_frame==old_frame
                new2,frame2=compile_one("05-candidate-generation-two",new,candidate);assert new2==new and frame2==new_frame
                new3,frame3=compile_one("06-candidate-generation-three",new2,candidate);assert new3==new and frame3==new_frame
                old_again,old_again_frame=compile_one("07-baseline-repeat",b3,baseline);assert old_again==b3 and old_again_frame==old_frame
                report["products"]={"baseline":save(out,"baseline.flat",b3,0o400),"candidate":save(out,"candidate.flat",new,0o400)}
                report["image_bytes_delta"]=len(new)-len(b3);assert len(calls)==7
            else:
                assert args.construction is not None
                construction=args.construction.absolute()
                built_raw=take(construction/"report.json");built=json.loads(built_raw)
                assert built["status"]=="NATIVE_COMPONENT_PASS_NOT_WHOLE_COLD" and built["mode"]=="construct" and len(built["calls"])==7
                new=take(construction/"candidate.flat",built["products"]["candidate"])
                assert take(construction/"baseline.flat",built["products"]["baseline"])==b3
                report["construction_report"]=pin(built_raw)
                inputs_raw=take(inputs/"original/actual-cases/report.json",{"bytes":1313210,"sha256":"88cec25212d8b4fd4d3ac7f8aee00510868a9296f14d54551bfc5585fe7f853c"})
                cases=json.loads(inputs_raw);assert cases["passed"] and len(cases["cases"])==403 and len({c["id"] for c in cases["cases"]})==403
                zip_raw=take(inputs/"original/actual-cases/actual-inputs-results.zip",cases["archive"])
                originals={};expected={}
                with zipfile.ZipFile(io.BytesIO(zip_raw)) as original:
                    for case in cases["cases"]:
                        check();source=original.read(case["source_member"]);assert pin(source)==case["source"]
                        q=[int(v) for v in case["original_frame_u64"]]
                        original_wire,_=frame(b3,source,q)
                        assert q[0]==len(b3) and original_wire[:56].hex()==case["original_frame_header_hex"]
                        assert pin(original_wire)=={"bytes":int(case["original_input"]["bytes"]),"sha256":case["original_input"]["sha256"]}
                        raw=original.read(case["original_result_member"])
                        assert pin(raw)=={"bytes":int(case["original_result"]["bytes"]),"sha256":case["original_result"]["sha256"]}
                        h=struct.unpack_from("<8Q",raw)
                        assert raw[:8]==b"HIAQRR01" and len(raw)==64+h[1]+h[2]+h[3]+h[4]+h[6]
                        stdout=raw[64+h[3]:64+h[3]+h[1]]
                        assert pin(stdout)=={"bytes":int(case["original_stdout"]["bytes"]),"sha256":case["original_stdout"]["sha256"]}
                        assert stdout[:8]==b"HIAOBR02" and len(stdout)==24+len(source)+q[2]+q[3]
                        expected[case["id"]]=pin(stdout[:16]+stdout[24:]);originals[case["id"]]=(source,q)
                images={"A":b3,"C":b3,"B":new};assert images["A"]==images["C"]
                report.update(sequence=["A0","C0","B0","B1","C1","A1"],cases_per_arm=403,samples_per_label=2,
                    images={name:pin(raw) for name,raw in images.items()},A_A_control_is_exact_same_bytes=True,
                    statistical_stability_claimed=False,construction_cost_in_timing=False,
                    native_interval_is_monotonic_elapsed_not_cpu=True,
                    child_cpu_is_actual_RUSAGE_CHILDREN_delta_separate_from_inner_interval=True)
                for arm in report["sequence"]:
                    started=time.monotonic();inner_total=0;wall_total=0;user_cpu=0;system_cpu=0;begin=len(calls)
                    for case in cases["cases"]:
                        source,q=originals[case["id"]];wire,actual_q=frame(images[arm[0]],source,q)
                        stdout,stderr,row=owner.call(wire)
                        row.update(arm=arm,case=case["id"],source=case["source"],image=pin(images[arm[0]]),actual_stdin_header_hex=wire[:56].hex())
                        calls.append(row)
                        keep(z,members,arm+"/"+case["id"]+".stdout.bin",stdout);keep(z,members,arm+"/"+case["id"]+".stderr.bin",stderr)
                        returned,output,workspace,normalized=validate(stdout,stderr,row,source,actual_q)
                        assert pin(normalized)==expected[case["id"]],{"case":case["id"],"arm":arm,"expected":expected[case["id"]],"actual":pin(normalized)}
                        row["complete_source_output_workspace_equal_original"]=True
                        inner_total+=int(row["reported_native_interval_ns"]);wall_total+=int(row["actual_child_wall_ns"])
                        user_cpu+=row["child_user_cpu_seconds"];system_cpu+=row["child_system_cpu_seconds"]
                    summary={"arm":arm,"calls":len(calls)-begin,"actual_inner_ns_sum":str(inner_total),"actual_child_wall_ns_sum":str(wall_total),
                        "actual_child_user_cpu_seconds":user_cpu,"actual_child_system_cpu_seconds":system_cpu,
                        "elapsed_seconds_including_archive":time.monotonic()-started}
                    arms.append(summary);print("FOUR_GET_ACTUAL_ARM "+json.dumps(summary,sort_keys=True),flush=True)
                assert len(calls)==2418 and len(arms)==6 and all(a["calls"]==403 for a in arms)
        with zipfile.ZipFile(out/"native-exchanges.zip") as z:
            assert z.namelist()==[r["path"] for r in members]
            for row in members:
                check();assert pin(z.read(row["path"]))=={key:row[key] for key in ("bytes","sha256")}
        owner.close()
        for path,value in physical.items():assert held(Path(path))==value
        assert held(Path(__file__).absolute())==self_before
        raw_archive=held(out/"native-exchanges.zip",256<<20)[0]
        report.update(status="NATIVE_COMPONENT_PASS_NOT_WHOLE_COLD",full_exchange_readback=True,exchange_members=members,
            exchange_archive=pin(raw_archive),complete_input_pins={p:pin(v[0]) for p,v in physical.items()},elapsed_seconds=time.monotonic()-START)
        check();report_pin=save(out,"report.json",report);check()
        print("FOUR_GET_NATIVE_COMPONENT_PASS "+json.dumps({"mode":args.mode,"calls":len(calls),"arms":arms,
            "products":report.get("products"),"report":report_pin,"exchange_archive":report["exchange_archive"],"elapsed_seconds":time.monotonic()-START},sort_keys=True),flush=True);check()
    except BaseException as exc:
        report.update(status="HOLD",error_type=type(exc).__name__,error=str(exc),elapsed_seconds=time.monotonic()-START)
        if owner.fd>=0:
            try:owner.close()
            except BaseException as close_error:report["terminal_observer_source_error"]={"type":type(close_error).__name__,"error":str(close_error)}
        save(out,"failure.json",report)
        print("FOUR_GET_NATIVE_COMPONENT_HOLD "+json.dumps({"mode":args.mode,"calls":len(calls),"error_type":type(exc).__name__,"error":str(exc)}),flush=True)
        raise
if __name__=="__main__":main()
