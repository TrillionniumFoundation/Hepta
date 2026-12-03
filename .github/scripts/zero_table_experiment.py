"""Own bounded evidence phases; preserve each raw terminal result before admission."""
from __future__ import annotations
import argparse,hashlib,json,os,signal,subprocess,sys,threading,time,traceback
from contextlib import contextmanager
from pathlib import Path
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
    if path.read_bytes()!=raw:raise ValueError("outer durable output differs")
    return pin(raw)
def absent(pid):
    try:os.killpg(pid,0)
    except ProcessLookupError:return True
    return False
class NativeExecutionCancelled(RuntimeError):
    """A real external cancellation; it never admits execution evidence."""
    def __init__(self, signum):
        self.signum = signum
        super().__init__("native execution observation cancelled by " + signal.Signals(signum).name)


@contextmanager
def observation_signals(row):
    """Defer signals across Popen assignment and restore every caller handler."""
    saved = {}
    state = {"launching": False, "cleanup": False, "pending": []}

    def interrupted(signum, frame):
        name = signal.Signals(signum).name
        if state["launching"]:
            state["pending"].append(signum)
            return
        if state["cleanup"]:
            row["observer_cancellation_signals"].append(name)
            row["status"] = "HOLD"
            return
        previous = saved[signum]
        if signum not in (signal.SIGTERM, signal.SIGHUP):
            if previous == signal.SIG_IGN:
                return
            if callable(previous):
                try:
                    previous(signum, frame)
                except BaseException:
                    row["observer_cancellation_signals"].append(name)
                    row["status"] = "HOLD"
                    raise
                return
        row["observer_cancellation_signals"].append(name)
        row["status"] = "HOLD"
        raise NativeExecutionCancelled(signum)

    def finish_launch():
        state["launching"] = False
        pending, state["pending"] = state["pending"], []
        for signum in pending:
            interrupted(signum, None)

    state["finish_launch"] = finish_launch
    try:
        for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT, signal.SIGALRM):
            saved[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupted)
        yield state
    finally:
        for signum, handler in reversed(tuple(saved.items())):
            signal.signal(signum, handler)


def wait_observed_child(child, timeout):
    """Observe exit without reaping the process-group identity used on failure."""
    deadline = time.monotonic() + timeout
    delay = .0005
    while True:
        status = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        if status is not None:
            require(status.si_pid == child.pid, "foreign observed child status")
            if status.si_code == os.CLD_EXITED:
                return status.si_status
            require(status.si_code in (os.CLD_KILLED, os.CLD_DUMPED),
                    "nonterminal observed child status")
            return -status.si_status
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(child.args, timeout)
        delay = min(delay * 2, remaining, .05)
        time.sleep(delay)


def cleanup_observed_child(child, row):
    """One original three-second cleanup window for this exact owned child."""
    if row.get("observer_cleanup") is not None:
        return
    started = time.monotonic_ns()
    deadline = started + 3000000000
    cleanup = {"started_monotonic_ns": str(started),
               "deadline_monotonic_ns": str(deadline), "budget_nanoseconds": "3000000000",
               "signal_requests": [], "leader_reaped": False, "owned_group_absent": False,
               "waitable_child_ownership": False, "error": None}
    row["observer_cleanup"] = cleanup

    def remaining():
        return max(0.0, (deadline - time.monotonic_ns()) / 1000000000)

    def waitable():
        # WNOWAIT leaves a terminal leader unreaped until the last group signal.
        # The prelaunch single-thread/default-SIGCHLD check excludes another reaper.
        return os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)

    def send(signum):
        waitable()
        require(time.monotonic_ns() < deadline, "native observation cleanup deadline exhausted")
        row["observer_termination_requests"].append(signum.name)
        cleanup["signal_requests"].append(
            {"signal": signum.name, "monotonic_ns": str(time.monotonic_ns())})
        try:
            os.killpg(child.pid, signum)
        except ProcessLookupError:
            pass

    def group_absent():
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            return True
        return False

    try:
        if child.returncode is None:
            waitable()
            cleanup["waitable_child_ownership"] = True
            send(signal.SIGTERM)
            grace = min(deadline, started + 1000000000)
            while time.monotonic_ns() < grace:
                status = waitable()
                if status is not None:
                    require(status.si_pid == child.pid, "foreign waitable child")
                    break
                time.sleep(min(.01, max(0.0, (grace - time.monotonic_ns()) / 1000000000)))
            # Even when the leader has exited, its unreaped PID still protects the
            # process-group identity while remaining descendants receive SIGKILL.
            send(signal.SIGKILL)
            require(remaining() > 0, "native observation cleanup has no reap time")
            child.wait(timeout=remaining())
        require(child.returncode is not None, "native observation leader was not reaped")
        try:
            os.waitpid(child.pid, os.WNOHANG)
        except ChildProcessError:
            cleanup["leader_reaped"] = True
        require(cleanup["leader_reaped"], "native observation wait status remains unconsumed")
        while time.monotonic_ns() < deadline:
            if group_absent():
                cleanup["owned_group_absent"] = True
                break
            time.sleep(min(.01, remaining()))
        require(cleanup["owned_group_absent"], "native observation process group remains")
        require(time.monotonic_ns() <= deadline, "native observation cleanup exceeded three seconds")
    except BaseException as exc:
        cleanup["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        ended = time.monotonic_ns()
        cleanup["ended_monotonic_ns"] = str(ended)
        cleanup["elapsed_nanoseconds"] = str(ended - started)
        cleanup["complete"] = (cleanup["error"] is None and cleanup["leader_reaped"]
                               and cleanup["owned_group_absent"] and ended <= deadline)


def require(value, label):
    if not value:
        raise RuntimeError(label)


def require_ownership():
    require(threading.current_thread() is threading.main_thread()
            and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
            and len(list(Path("/proc/self/task").iterdir())) == 1,
            "outer observation requires the sole main thread and default SIGCHLD ownership")


@contextmanager
def phase_boundary(row, deadline):
    require_ownership()
    require(signal.getsignal(signal.SIGALRM) == signal.SIG_DFL
            and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0),
            "outer phase requires an unused default caller alarm")
    with observation_signals(row):
        remaining = deadline - time.monotonic()
        require(remaining > 0, "outer phase work deadline exhausted before launch")
        signal.setitimer(signal.ITIMER_REAL, remaining)
        try:
            yield
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)


def run(argv, root, name, deadline, *, rows=None):
    before = time.monotonic_ns()
    process = None
    row = {"argv": argv, "started_monotonic_ns": str(before),
           "deadline_monotonic_ns": str(int(deadline * 1e9)), "pid": None,
           "returncode": None, "timed_out": False, "error": None,
           "status": "HOLD", "observer_termination_requests": [],
           "observer_cancellation_signals": [], "observer_cleanup": None}
    if rows is not None:
        rows.append(row)
    try:
        require_ownership()
    except BaseException as error:
        row["error"] = {"type": type(error).__name__, "error": str(error)}
        row["ended_monotonic_ns"] = str(time.monotonic_ns())
        save(root / (name + ".outer.json"), row)
        raise
    with observation_signals(row) as signals:
        try:
            with (root / (name + ".stdout")).open("xb") as stdout, (root / (name + ".stderr")).open("xb") as stderr:
                try:
                    require(time.monotonic() < deadline, "outer phase work deadline exhausted before Popen")
                    signals["launching"] = True
                    try:
                        process = subprocess.Popen(argv, stdout=stdout, stderr=stderr, start_new_session=True)
                        row["pid"] = process.pid
                    finally:
                        signals["launching"] = False
                    signals["finish_launch"]()
                    row["observed_returncode"] = wait_observed_child(process, deadline - time.monotonic())
                except subprocess.TimeoutExpired as error:
                    row["timed_out"] = True
                    row["error"] = {"type": type(error).__name__, "error": str(error)}
                except BaseException as error:
                    row["timed_out"] = isinstance(error, NativeExecutionCancelled) and error.signum == signal.SIGALRM
                    row["error"] = {"type": type(error).__name__, "error": str(error)}
                finally:
                    signals["cleanup"] = True
                    if process is not None:
                        cleanup_observed_child(process, row)
                    stdout.flush(); stderr.flush()
                    os.fsync(stdout.fileno()); os.fsync(stderr.fileno())
        except BaseException as error:
            row["error"] = {"type": type(error).__name__, "error": str(error)}
            signals["cleanup"] = True
            if process is not None:
                cleanup_observed_child(process, row)
        finally:
            signals["cleanup"] = True
            cleanup = row["observer_cleanup"]
            row.update(returncode=None if process is None else process.returncode,
                       ended_monotonic_ns=str(time.monotonic_ns()),
                       cleanup_error=None if cleanup is None else cleanup["error"],
                       cleanup_seconds=0.0 if cleanup is None else int(cleanup["elapsed_nanoseconds"]) / 1e9,
                       group_absent=False if cleanup is None else cleanup["owned_group_absent"],
                       leader_reaped=False if cleanup is None else cleanup["leader_reaped"])
            for stream in ("stdout", "stderr"):
                path = root / (name + "." + stream)
                if path.exists():
                    row[stream] = pin(path.read_bytes())
            okay = (not row["timed_out"] and row["error"] is None and row["cleanup_error"] is None
                    and row["returncode"] == 0 and row["group_absent"] and row["leader_reaped"]
                    and cleanup is not None and cleanup["complete"] and row["cleanup_seconds"] <= 3
                    and not row["observer_cancellation_signals"] and time.monotonic() <= deadline)
            row["status"] = "OUTER_PHASE_CHILD_PASS" if okay else "HOLD"
            save(root / (name + ".outer.json"), row)
    require(row["status"] == "OUTER_PHASE_CHILD_PASS" and time.monotonic() <= deadline,
            "actual outer phase HOLD: " + name)
    return row


def emit_terminal_summary(mode, report_pin, elapsed, owner):
    # The complete JSON remains in the unchanged artifact path. Never stream its
    # multi-megabyte base64 representation through the CI log pipe.
    payload = {"mode": mode, "passed": True, "report": report_pin,
               "report_path": mode + "/report.json" if mode != "restore" else "inputs/report.json",
               "elapsed_seconds": elapsed,
               "owner": {key: owner[key] for key in
                         ("pid", "returncode", "group_absent", "leader_reaped", "cleanup_seconds")}}
    line = "ZERO_TABLE_PHASE_TERMINAL " + json.dumps(payload, sort_keys=True)
    require(len(line.encode()) <= 4096, "outer terminal summary exceeds bounded log record")
    print(line, flush=True)


def execute(a, root, source, data, observer, started, limit, deadline, result):
    sys.path.insert(0,str(Path(__file__).absolute().parent))
    import run_opcode_source as c
    c.DEADLINE=deadline
    own,own_version=c.held(Path(__file__).absolute())
    if pin(own)["sha256"]!=a.self_sha256:raise ValueError("exact new outer source pin")
    pins_raw,pins_version=c.held(observer/"observer-pins.json")
    if pin(pins_raw)["sha256"]!=a.pins_sha256:raise ValueError("exact full observer source manifest")
    pins=json.loads(pins_raw);inputs={}
    for name,wanted in pins.items():
        actual,version=c.held(observer/name)
        if pin(actual)!=wanted:raise ValueError("complete observer source pin "+name)
        inputs[name]=(actual,version)
    script=observer/".github/scripts";python=[sys.executable,"-I","-B"]
    result["observer_source_pins"] = pins
    if a.mode=="restore":
        path=script/"restore_zero_table_inputs.py";work=root/"inputs"
        argv=python+[str(path),"--source",str(source),"--data",str(data),"--output",str(work),
              "--proof",str(observer/".github/evidence/preflight-zero-table-source-proof.json"),
              "--self-sha256",pins[".github/scripts/restore_zero_table_inputs.py"]["sha256"],
              "--deadline-ns",str(int(deadline*1e9))]
    else:
        work=root/a.mode;path=script/"run_zero_table_native.py"
        argv=python+[str(path),"--source",str(source),"--inputs",str(root/"inputs"),"--output",str(work),
            "--mode",a.mode,"--self-sha256",pins[".github/scripts/run_zero_table_native.py"]["sha256"],
            "--owner-sha256",pins[".github/scripts/opcode_process_owner.py"]["sha256"],
            "--deadline-ns",str(int(deadline*1e9))]
        if a.mode=="compare":argv+=["--construction",str(root/"construct")]
    run(argv,root,a.mode,deadline,rows=result["child_rows"])
    report_raw,report_version=c.held(work/"report.json",4<<20);report=json.loads(report_raw)
    if not report["passed"] or (work/"failure.json").exists():raise ValueError("actual inner work did not complete")
    for name,value in inputs.items():
        if c.held(observer/name)!=value:raise ValueError("full observer source changed")
    if c.held(observer/"observer-pins.json")!=(pins_raw,pins_version):raise ValueError("source pin manifest changed")
    if c.held(Path(__file__).absolute())!=(own,own_version):raise ValueError("outer source changed")
    result.update(passed=True,status="OUTER_PHASE_COMPLETE",report=pin(report_raw),elapsed_seconds=time.monotonic()-started)
    save(root/(a.mode+"-terminal.json"),result)
    if time.monotonic()>deadline:raise TimeoutError("terminal durable output late")
    emit_terminal_summary(a.mode,pin(report_raw),time.monotonic()-started,result["child_rows"][0])
    if time.monotonic()>deadline:raise TimeoutError("terminal flush late")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--mode",choices=("restore","construct","compare"),required=True)
    for name in ("root","source","data","observer"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--self-sha256",required=True);ap.add_argument("--pins-sha256",required=True)
    a=ap.parse_args();started=time.monotonic();limit=300 if a.mode=="restore" else 180;deadline=started+limit
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    observer=a.observer.absolute();root=a.root.absolute();source=a.source.absolute();data=a.data.absolute()
    assert source!=root and source not in root.parents and data!=root and data not in root.parents
    if a.mode=="restore":root.mkdir(mode=0o700)
    result={"schema":"hepta.preflight-zero-table.outer-terminal.v2","mode":a.mode,"passed":False,
            "budget_seconds":limit,"cleanup_seconds":3,"original_native_qualified":False,
            "whole_cold_qualified":False,"observer_source_pins":{},"child_rows":[],
            "status":"HOLD","observer_termination_requests":[],
            "observer_cancellation_signals":[],"observer_cleanup":None}
    try:
        with phase_boundary(result,deadline):
            execute(a,root,source,data,observer,started,limit,deadline,result)
    except BaseException as error:
        result.update(passed=False,status="HOLD",error_type=type(error).__name__,error=str(error),
                      traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-started)
        save(root/(a.mode+"-HOLD.json"),result)
        print("ZERO_TABLE_PHASE_HOLD "+json.dumps({"mode":a.mode,"error":str(error)[:1024]}),flush=True)
        raise
if __name__=="__main__":main()
