"""Actual Linux delivery-entry effects, refusals and child-local ownership.

The ordinary development kernel fixture builds the policy and packer from this
source. These tests do not issue a matching-source cold or release qualification.
"""
from __future__ import annotations

import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest

import tests.test_hia_artifact_publication_native as original

REQUEST_MAGIC = int.from_bytes(b"HIADREQ1", "little")
RESULT_MAGIC = int.from_bytes(b"HIADRS01", "little")


def memory_file(name, data=b"", sealed=False):
    fd = os.memfd_create(name, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.fchmod(fd, 0o600)
        position = 0
        while position < len(data):
            written = os.pwrite(fd, data[position:], position)
            if written <= 0:
                raise OSError("zero progress writing test input")
            position += written
        if sealed:
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        return fd
    except BaseException:
        os.close(fd)
        raise


def request_frame(operation, stage, destination, cwd, payload, output, receipt,
                  parent=None, deadline=None):
    paths = [os.fsencode(stage), os.fsencode(destination), os.fsencode(cwd)]
    header = struct.pack("<16Q", REQUEST_MAGIC, 1, operation,
                         os.getpid() if parent is None else parent,
                         time.monotonic_ns() + 10_000_000_000 if deadline is None else deadline,
                         payload, output, receipt, 3, *([0] * 7))
    cursor = 200
    views = bytearray()
    for index, path in enumerate(paths):
        views.extend(struct.pack("<3Q", index + 1, cursor, len(path)))
        cursor += len(path)
    return header + views + b"".join(paths)


_PARENT_DEATH_HELPER = r'''import ctypes,fcntl,hashlib,json,os,select,signal,stat,struct,subprocess,sys,time,traceback
from pathlib import Path
app=Path(sys.argv[1]).resolve(strict=True)
cwd=Path(sys.argv[2]).resolve(strict=True)
out=Path(sys.argv[3])
out.mkdir(mode=0o700)
start=time.monotonic_ns()
report={"schema":"hepta.audit.artifact-delivery-parent-death.v1","status":"FAIL","phase":"initialize","qualification_inherited":False}
owned=[]
pids={}
pidfds={}
statuses={}
previous_subreaper=None
libc=ctypes.CDLL(None,use_errno=True)
libc.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong]
libc.prctl.restype=ctypes.c_int
def prctl(option,value):
    if libc.prctl(option,value,0,0,0)!=0:
        code=ctypes.get_errno()
        raise OSError(code,os.strerror(code))
def get_subreaper():
    value=ctypes.c_int(-1)
    prctl(37,ctypes.addressof(value))
    if value.value not in (0,1):raise AssertionError("invalid subreaper state")
    return value.value
def memory(name,size=0,sealed=False):
    fd=os.memfd_create(name,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);owned.append(fd)
    os.fchmod(fd,0o600)
    os.ftruncate(fd,size)
    if sealed:fcntl.fcntl(fd,fcntl.F_ADD_SEALS,15)
    return fd
def file(name):
    fd=os.open(out/name,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600)
    owned.append(fd);return fd
def write_all(fd,data):
    at=0
    while at<len(data):
        n=os.write(fd,data[at:])
        if n<=0:raise OSError("zero progress")
        at+=n
def identity(value):
    return tuple(getattr(value,name) for name in
                 ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns"))
def snapshot_fd(fd,path):
    before=os.fstat(fd);raw=os.pread(fd,before.st_size+1,0);after=os.fstat(fd)
    if identity(before)!=identity(after) or len(raw)!=before.st_size:raise AssertionError("descriptor changed during readback")
    path.write_bytes(raw)
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"offset":os.lseek(fd,0,os.SEEK_CUR)}
def proc_status(pid):
    text=(Path("/proc")/str(pid)/"status").read_text()
    fields={}
    for line in text.splitlines():
        if ":" in line:
            key,value=line.split(":",1);fields[key]=value.strip()
    return text,fields
def wait_owned(label,limit):
    pid=pids[label]
    while time.monotonic_ns()<limit:
        returned,status=os.waitpid(pid,os.WNOHANG)
        if returned==pid:
            statuses[label]=status
            return status
        if returned!=0:raise AssertionError("unexpected waited process")
        time.sleep(0.002)
    raise TimeoutError("owned process did not exit: "+label)
def signal_owned(label,sig):
    signal.pidfd_send_signal(pidfds[label],sig,None,0)
try:
    if not hasattr(os,"pidfd_open") or not hasattr(signal,"pidfd_send_signal"):
        raise RuntimeError("actual pidfd identity operations are required")
    previous_subreaper=get_subreaper()
    report["subreaper_before"]=previous_subreaper
    prctl(36,1)
    if get_subreaper()!=1:raise AssertionError("subreaper did not take effect")
    helper_pid=os.getpid()
    report["helper_pid"]=helper_pid
    app_before=app.stat()
    app_raw=app.read_bytes()
    report["executable"]={"path":str(app),"bytes":len(app_raw),"sha256":hashlib.sha256(app_raw).hexdigest()}
    payload=memory("delivery-parent-death-payload",64<<20,True)
    output=memory("delivery-parent-death-output")
    receipt=memory("delivery-parent-death-result")
    native_stdout=file("native.stdout.bin")
    native_stderr=file("native.stderr.bin")
    zero_hash=hashlib.sha256()
    for offset in range(0,64<<20,65536):
        block=os.pread(payload,65536,offset)
        if block!=bytes(65536):raise AssertionError("sealed sparse payload bytes differ")
        zero_hash.update(block)
    report["payload"]={"bytes":64<<20,"sha256":zero_hash.hexdigest(),"seals":fcntl.fcntl(payload,fcntl.F_GET_SEALS)}
    pipe_read,pipe_write=os.pipe2(os.O_CLOEXEC);owned.extend((pipe_read,pipe_write))
    deadline=time.monotonic_ns()+10_000_000_000
    report["absolute_deadline_ns"]=deadline
    report["phase"]="intermediate_parent"
    parent=os.fork()
    if parent==0:
        try:
            prctl(1,signal.SIGKILL)
            if os.getppid()!=helper_pid:os._exit(72)
            os.close(pipe_read)
            paths=[b"-",b"-",os.fsencode(cwd)]
            header=struct.pack("<16Q",int.from_bytes(b"HIADREQ1","little"),1,6,
                               os.getpid(),deadline,payload,output,receipt,3,*([0]*7))
            cursor=200;views=bytearray()
            for index,path in enumerate(paths):
                views.extend(struct.pack("<3Q",index+1,cursor,len(path)));cursor+=len(path)
            raw=header+views+b"".join(paths)
            request=os.memfd_create("delivery-parent-death-request",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
            os.fchmod(request,0o600);write_all(request,raw);os.lseek(request,0,os.SEEK_SET)
            fcntl.fcntl(request,fcntl.F_ADD_SEALS,15)
            child=subprocess.Popen([str(app),"--hia-control-v1"],stdin=request,
                                   stdout=native_stdout,stderr=native_stderr,
                                   pass_fds=(payload,output,receipt),env={"PATH":""},close_fds=True)
            message=json.dumps({"parent":os.getpid(),"child":child.pid,"request_hex":raw.hex(),
                                "request_seals":fcntl.fcntl(request,fcntl.F_GET_SEALS)},sort_keys=True).encode()+b"\n"
            if len(message)>4096:raise AssertionError("control handoff exceeds one pipe record")
            write_all(pipe_write,message)
            os.close(pipe_write);os.close(request)
            while True:signal.pause()
        except BaseException:
            try:write_all(pipe_write,json.dumps({"error":traceback.format_exc()}).encode()+b"\n")
            except BaseException:pass
            os._exit(71)
    pids["parent"]=parent;pidfds["parent"]=os.pidfd_open(parent,0);owned.append(pidfds["parent"])
    os.close(pipe_write);owned.remove(pipe_write)
    if not select.select([pipe_read],[],[],3.0)[0]:raise TimeoutError("intermediate parent handoff missing")
    message=os.read(pipe_read,4096)
    if not message.endswith(b"\n"):raise AssertionError("incomplete process handoff")
    observed=json.loads(message)
    if "error" in observed:raise AssertionError(observed["error"])
    if observed["parent"]!=parent or type(observed["child"])is not int or observed["child"]<=1:
        raise AssertionError("process identity handoff differs")
    child=observed["child"];pids["native"]=child
    pidfds["native"]=os.pidfd_open(child,0);owned.append(pidfds["native"])
    raw=bytes.fromhex(observed["request_hex"])
    (out/"request.bin").write_bytes(raw)
    report["request"]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                       "seals":observed["request_seals"],"expected_parent":parent}
    if struct.unpack_from("<Q",raw,24)[0]!=parent or struct.unpack_from("<Q",raw,32)[0]!=deadline:
        raise AssertionError("actual request parent/deadline differs")
    report["pids"]=dict(pids)
    report["phase"]="observe_native_timer"
    ready_limit=min(time.monotonic_ns()+3_000_000_000,deadline-2_000_000_000)
    timer_text=None
    while time.monotonic_ns()<ready_limit:
        try:text=(Path("/proc")/str(child)/"timers").read_text()
        except FileNotFoundError:text=""
        if "signal: 9/" in text or "signal: 9 " in text:
            timer_text=text;break
        time.sleep(0.002)
    if timer_text is None:raise AssertionError("native SIGKILL timer was not observed")
    report["timer_observed_ns"]=time.monotonic_ns()
    (out/"native.timers.txt").write_text(timer_text)
    status_text,status_fields=proc_status(child)
    if int(status_fields["PPid"])!=parent:raise AssertionError("actual direct parent differs")
    exe=os.stat(Path("/proc")/str(child)/"exe")
    if (exe.st_dev,exe.st_ino)!=(app_before.st_dev,app_before.st_ino):
        raise AssertionError("observed executable differs")
    signal_owned("native",signal.SIGSTOP)
    stopped=False
    while time.monotonic_ns()<ready_limit:
        status_text,status_fields=proc_status(child)
        if status_fields["State"].startswith("T"):
            stopped=True;break
        time.sleep(0.002)
    if not stopped:raise AssertionError("native child was not observed stopped")
    if int(status_fields["PPid"])!=parent:raise AssertionError("stopped child lost its declared parent")
    (out/"native.stopped.status.txt").write_text(status_text)
    if os.fstat(output).st_size!=0 or os.fstat(receipt).st_size!=0:
        raise AssertionError("native result preceded parent-death observation")
    report["phase"]="kill_intermediate_parent"
    sent=time.monotonic_ns()
    if sent>=deadline-2_000_000_000:raise AssertionError("independent deadline is too near to distinguish cause")
    report["parent_kill_sent_ns"]=sent
    signal_owned("parent",signal.SIGKILL)
    limit=min(sent+2_000_000_000,deadline-1_000_000_000)
    parent_status=wait_owned("parent",limit)
    native_status=wait_owned("native",limit)
    report["waited_ns"]=time.monotonic_ns()
    for status in (parent_status,native_status):
        if not os.WIFSIGNALED(status) or os.WTERMSIG(status)!=signal.SIGKILL:
            raise AssertionError("expected SIGKILL wait status")
    if report["waited_ns"]>=deadline:raise AssertionError("termination was not before the independent deadline")
    report["wait_status"]=dict(statuses)
    report["exit_codes"]={name:os.waitstatus_to_exitcode(value) for name,value in statuses.items()}
    if os.fstat(output).st_size!=0 or os.fstat(receipt).st_size!=0:
        raise AssertionError("parent-death termination emitted output or result")
    try:
        os.waitpid(-1,os.WNOHANG)
    except ChildProcessError:
        report["final_echild"]=True
    else:raise AssertionError("an unexpected child remains")
    if identity(app.stat())!=identity(app_before) or app.read_bytes()!=app_raw:raise AssertionError("kernel bytes or identity changed")
    report["status"]="PASS"
    report["phase"]="complete"
except BaseException:
    report["error"]=traceback.format_exc()
finally:
    cleanup_errors=[]
    for label in ("parent","native"):
        if label in pidfds and label not in statuses:
            try:signal_owned(label,signal.SIGKILL)
            except ProcessLookupError:pass
            except BaseException:cleanup_errors.append(traceback.format_exc())
    cleanup_limit=time.monotonic_ns()+2_000_000_000
    for label in ("parent","native"):
        if label in pids and label not in statuses:
            try:wait_owned(label,cleanup_limit)
            except BaseException:cleanup_errors.append(traceback.format_exc())
    try:
        while time.monotonic_ns()<cleanup_limit:
            try:extra,status=os.waitpid(-1,os.WNOHANG)
            except ChildProcessError:
                report["cleanup_echild"]=True
                break
            if extra:
                report.setdefault("unexpected_waits",[]).append({"pid":extra,"status":status})
                cleanup_errors.append("unreported adopted child was reaped")
            else:time.sleep(0.002)
        else:raise AssertionError("cleanup child domain did not close")
    except BaseException:cleanup_errors.append(traceback.format_exc())
    try:
        if previous_subreaper is not None:
            prctl(36,previous_subreaper)
            report["subreaper_after"]=get_subreaper()
            if report["subreaper_after"]!=previous_subreaper:raise AssertionError("subreaper restoration differs")
    except BaseException:cleanup_errors.append(traceback.format_exc())
    for name in ("output","receipt","native_stdout","native_stderr"):
        if name in globals():
            try:
                fd=globals()[name]
                if name.startswith("native_"):os.fsync(fd)
                if name in ("output","receipt"):
                    report[name]=snapshot_fd(fd,out/(name+".bin"))
                else:
                    raw=os.pread(fd,os.fstat(fd).st_size+1,0)
                    report[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
                    if raw:raise AssertionError("native control standard stream is not empty")
            except BaseException:cleanup_errors.append(traceback.format_exc())
    for fd in reversed(owned):
        try:os.close(fd)
        except BaseException:cleanup_errors.append(traceback.format_exc())
    report["cleanup_errors"]=cleanup_errors
    if cleanup_errors:report["status"]="FAIL"
    report["elapsed_ns"]=time.monotonic_ns()-start
    (out/"OBSERVATION.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))
sys.exit(0 if report["status"]=="PASS" else 1)
'''

class ArtifactDeliveryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = os.environ.get("HEPTA_HIA_ARTIFACT_DELIVERY_TEST_EVIDENCE")
        cls.call_serial = 0
        kernel = original.ArtifactPublicationKernelTests
        previous_temporary = getattr(kernel, "temporary", None)
        try:
            kernel.setUpClass()
        except BaseException as failure:
            folder = getattr(kernel, "folder", None)
            temporary = getattr(kernel, "temporary", None)
            try:
                if cls.evidence and folder is not None and Path(folder).is_dir():
                    shutil.copytree(folder, Path(cls.evidence) / "failed-kernel-setup")
            except BaseException as archive_error:
                failure.add_note("kernel setup evidence copy failed: " + repr(archive_error))
            finally:
                if temporary is not None and temporary is not previous_temporary:
                    try:
                        temporary.cleanup()
                    except BaseException as cleanup_error:
                        failure.add_note("kernel setup temporary cleanup failed: " + repr(cleanup_error))
            raise
        cls.app = kernel.app
        cls.folder = kernel.folder

    @classmethod
    def tearDownClass(cls):
        try:
            if cls.evidence:
                destination = Path(cls.evidence) / "kernel-originals"
                shutil.copytree(cls.folder, destination)
        finally:
            original.ArtifactPublicationKernelTests.tearDownClass()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="delivery-case-", dir=self.folder)
        self.addCleanup(self.temporary.cleanup)
        self.case = Path(self.temporary.name)
        self.stage = self.case / "stage"
        self.destination = self.case / "published"
        self.payload = b"\0HIA\xffdelivery\n" * 327
        self.stage.write_bytes(self.payload)

    def invoke(self, operation, *, stage=None, destination=None, data=None, code=0,
               alter=None, setup=None, sealed_request=True, sealed_payload=True):
        owned = []
        try:
            payload = 0
            expected = self.payload if data is None else data
            if operation not in (3, 5):
                payload = memory_file("delivery-payload", expected, sealed_payload)
                owned.append(payload)
            output = memory_file("delivery-output")
            receipt = memory_file("delivery-receipt")
            owned.extend((output, receipt))
            if setup is not None:
                replacement = setup(payload, output, receipt)
                if replacement is not None:
                    self.assertIs(type(replacement), int)
                    self.assertGreaterEqual(replacement, 3)
                    receipt = replacement
                    owned.append(receipt)
            raw = request_frame(operation, self.stage if stage is None else stage,
                                self.destination if destination is None else destination,
                                self.case, payload, output, receipt)
            if alter is not None:
                raw = alter(bytearray(raw))
            request = memory_file("delivery-request", raw, sealed_request)
            owned.append(request)
            result = subprocess.run(
                [str(self.app), "--hia-control-v1"], stdin=request,
                pass_fds=tuple(fd for fd in (payload, output, receipt) if fd),
                capture_output=True, env={"PATH": ""}, timeout=15,
            )
            if self.evidence:
                type(self).call_serial += 1
                evidence = Path(self.evidence) / ("call-%04d" % self.call_serial)
                evidence.mkdir()
                (evidence / "request.bin").write_bytes(raw)
                (evidence / "stdout.bin").write_bytes(result.stdout)
                (evidence / "stderr.bin").write_bytes(result.stderr)
                (evidence / "output.bin").write_bytes(os.pread(output, os.fstat(output).st_size + 1, 0))
                (evidence / "result.bin").write_bytes(os.pread(receipt, os.fstat(receipt).st_size + 1, 0))
                (evidence / "observation.json").write_text(json.dumps({
                    "test": self.id(), "returncode": result.returncode,
                    "payload_bytes": len(expected) if payload else 0,
                    "payload_sha256": sha256(expected).hexdigest() if payload else None,
                    "request_seals": fcntl.fcntl(request, fcntl.F_GET_SEALS),
                    "borrowed_offsets": [os.lseek(fd, 0, os.SEEK_CUR) for fd in owned],
                }, sort_keys=True) + "\n")
            self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
            self.assertEqual(result.stdout, b"")
            self.assertEqual(result.stderr, b"")
            self.assertEqual(os.pread(request, len(raw) + 1, 0), raw)
            if payload:
                self.assertEqual(os.pread(payload, len(expected) + 1, 0), expected)
            for fd in owned:
                self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), 0)
            return (os.pread(output, os.fstat(output).st_size + 1, 0),
                    os.pread(receipt, os.fstat(receipt).st_size + 1, 0))
        finally:
            for fd in reversed(owned):
                os.close(fd)

    def check_result(self, receipt, operation, code, output, extent, digest=None):
        self.assertEqual(len(receipt), 96)
        self.assertEqual(struct.unpack("<6Q32s2Q", receipt),
                         (RESULT_MAGIC, 1, operation, code, len(output), extent,
                          bytes(32) if digest is None else digest,
                          int(digest is not None), 0))

    def test_all_six_operations_use_actual_bytes_identity_and_binary_results(self):
        digest = sha256(self.payload).digest()
        for operation in (1, 2):
            output, receipt = self.invoke(operation)
            self.assertEqual(json.loads(output),
                             {"sha256": digest.hex(), "bytes": len(self.payload)})
            self.check_result(receipt, operation, 0, output, len(self.payload), digest)
            self.assertEqual(self.destination.read_bytes(), self.payload)
            self.assertEqual(self.stage.stat().st_ino, self.destination.stat().st_ino)
        output, receipt = self.invoke(3)
        self.assertEqual(json.loads(output), {"withdrawn": True})
        self.check_result(receipt, 3, 0, output, 0)
        self.assertFalse(self.destination.exists())
        self.assertEqual(self.stage.read_bytes(), self.payload)
        store = self.case / "store"
        store.mkdir(mode=0o700)
        for operation in (4, 6):
            output, receipt = self.invoke(operation, stage=store, destination="-")
            self.assertEqual(json.loads(output),
                             {"sha256": digest.hex(), "bytes": len(self.payload)})
            self.check_result(receipt, operation, 0, output, len(self.payload), digest)
        output, receipt = self.invoke(5, stage=store, destination=digest.hex())
        self.assertEqual(output, self.payload)
        self.check_result(receipt, 5, 0, output, len(self.payload), digest)
        self.assertEqual((store / digest.hex()).read_bytes(), self.payload)

    def test_noncanonical_frames_parent_and_expired_deadline_are_refused(self):
        def change(offset, value):
            def apply(raw):
                struct.pack_into("<Q", raw, offset, value)
                return raw
            return apply
        mutations = [
            change(0, 0), change(8, 2), change(16, 0), change(16, 7),
            change(24, 1), change(24, 2147483648), change(24, os.getpid() + 1),
            change(32, 0), change(32, time.monotonic_ns() - 1),
            change(32, 1 << 63), change(40, 0), change(48, 1), change(56, 2),
            change(64, 2), change(128, 2), change(136, 199), change(144, 131072),
            change(152, 1), change(160, 200), change(176, 2),
            lambda raw: raw + b"x", lambda raw: raw[:200],
            lambda raw: raw[:200] + b"\0" + raw[201:],
        ]
        mutations.extend(change(offset, 1) for offset in range(72, 128, 8))
        for index, alter in enumerate(mutations):
            with self.subTest(mutation=index):
                output, receipt = self.invoke(1, alter=alter, code=16)
                self.assertEqual((output, receipt), (b"", b""))
                self.assertFalse(self.destination.exists())
                self.assertEqual(self.stage.read_bytes(), self.payload)

    def test_unsealed_alias_dirty_mode_and_append_transports_are_refused(self):
        def dirty(payload, output, receipt):
            os.pwrite(output, b"x", 0)
        def wrong_mode(payload, output, receipt):
            os.fchmod(output, 0o644)
        def append_mode(payload, output, receipt):
            fcntl.fcntl(output, fcntl.F_SETFL, os.O_APPEND)
        for kwargs, expected_output in (
            ({"sealed_request": False}, b""),
            ({"sealed_payload": False}, b""),
            ({"setup": lambda p, o, r: os.dup(o)}, b""),
            ({"setup": dirty}, b"x"),
            ({"setup": wrong_mode}, b""),
            ({"setup": append_mode}, b""),
        ):
            with self.subTest(options=tuple(kwargs)):
                output, receipt = self.invoke(1, code=16, **kwargs)
                self.assertEqual((output, receipt), (expected_output, b""))
                self.assertFalse(self.destination.exists())

    def test_empty_store_content_has_explicit_zero_extent_and_digest(self):
        store = self.case / "store"
        store.mkdir(mode=0o700)
        digest = sha256(b"").digest()
        for operation in (4, 6):
            output, receipt = self.invoke(operation, data=b"", stage=store, destination="-")
            self.assertEqual(json.loads(output), {"bytes": 0, "sha256": digest.hex()})
            self.check_result(receipt, operation, 0, output, 0, digest)
        output, receipt = self.invoke(5, stage=store, destination=digest.hex())
        self.assertEqual(output, b"")
        self.check_result(receipt, 5, 0, output, 0, digest)

    def test_existing_destination_returns_failure_without_replacing_other_writer(self):
        self.destination.write_bytes(b"other writer")
        output, receipt = self.invoke(1, code=14)
        self.assertEqual(output, b"")
        self.check_result(receipt, 1, 14, output, len(self.payload))
        self.assertEqual(self.destination.read_bytes(), b"other writer")
        self.assertEqual(self.stage.read_bytes(), self.payload)

    def test_absolute_deadline_kills_stopped_native_process(self):
        owned = []
        child = None
        try:
            payload = memory_file("delivery-large", b"\0" * (64 << 20), True)
            output = memory_file("delivery-output")
            receipt = memory_file("delivery-receipt")
            owned.extend((payload, output, receipt))
            deadline = time.monotonic_ns() + 1_500_000_000
            raw = request_frame(6, "-", "-", self.case, payload, output, receipt,
                                deadline=deadline)
            request = memory_file("delivery-request", raw, True)
            owned.append(request)
            child = subprocess.Popen(
                [str(self.app), "--hia-control-v1"], stdin=request,
                pass_fds=(payload, output, receipt), stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env={"PATH": ""},
            )
            observed_timer = False
            while time.monotonic_ns() < deadline - 300_000_000:
                if child.poll() is not None:
                    break
                timers = Path("/proc") / str(child.pid) / "timers"
                try:
                    text = timers.read_text()
                except FileNotFoundError:
                    break
                if "signal: 9/" in text or "signal: 9 " in text:
                    observed_timer = True
                    os.kill(child.pid, signal.SIGSTOP)
                    break
                time.sleep(0.002)
            self.assertTrue(observed_timer, "native absolute timer was not observed")
            stdout, stderr = child.communicate(timeout=4)
            if self.evidence:
                evidence = Path(self.evidence) / "deadline.json"
                evidence.write_text(json.dumps({
                    "test": self.id(), "pid": child.pid, "absolute_deadline_ns": deadline,
                    "observed_at_ns": time.monotonic_ns(), "observed_timer": text,
                    "returncode": child.returncode,
                    "output_bytes": os.fstat(output).st_size,
                    "result_bytes": os.fstat(receipt).st_size,
                    "stdout_hex": stdout.hex(), "stderr_hex": stderr.hex(),
                }, sort_keys=True) + "\n")
            self.assertEqual(child.returncode, -signal.SIGKILL)
            self.assertEqual((stdout, stderr), (b"", b""))
            self.assertGreaterEqual(time.monotonic_ns(), deadline)
            self.assertEqual(os.fstat(output).st_size, 0)
            self.assertEqual(os.fstat(receipt).st_size, 0)
        finally:
            if child is not None and child.poll() is None:
                child.kill()
                child.communicate(timeout=3)
            for fd in reversed(owned):
                os.close(fd)

    def test_parent_death_kills_stopped_native_before_its_independent_deadline(self):
        destination = ((Path(self.evidence) / "parent-death") if self.evidence
                       else (self.case / "parent-death"))
        started = time.monotonic_ns()
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", _PARENT_DEATH_HELPER,
             str(self.app), str(self.case), str(destination)],
            capture_output=True, env={"PATH": ""}, timeout=15,
        )
        if self.evidence:
            destination.mkdir(parents=True, exist_ok=True)
            (destination / "helper.stdout.bin").write_bytes(result.stdout)
            (destination / "helper.stderr.bin").write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertEqual(result.stderr, b"")
        observation = json.loads(result.stdout)
        self.assertEqual(observation, json.loads((destination / "OBSERVATION.json").read_text()))
        self.assertEqual(observation["status"], "PASS")
        self.assertTrue(observation["final_echild"])
        self.assertTrue(observation["cleanup_echild"])
        self.assertEqual(observation["exit_codes"], {"parent": -signal.SIGKILL,
                                                     "native": -signal.SIGKILL})
        self.assertLess(observation["waited_ns"], observation["absolute_deadline_ns"])
        self.assertGreaterEqual(observation["parent_kill_sent_ns"], started)
        self.assertEqual(observation["subreaper_before"], observation["subreaper_after"])
        self.assertEqual(observation["output"]["bytes"], 0)
        self.assertEqual(observation["receipt"]["bytes"], 0)
        self.assertEqual(observation["native_stdout"]["bytes"], 0)
        self.assertEqual(observation["native_stderr"]["bytes"], 0)
        self.assertEqual(observation["cleanup_errors"], [])


if __name__ == "__main__":
    unittest.main()
