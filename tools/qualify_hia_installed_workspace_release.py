"""Qualify one installed native package with the original three-module SHA project.

This is a hosted qualification observer, not a delivered execution authority.
The current native package compiles, links, packages, installs, selects and loads
the business image. Python retains source authoring, request/byte custody,
process observation and independent digest comparison. A passing component
does not promote its parent installation campaign or qualify the whole release.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

SCHEMA = "hepta.hia.installed-workspace-native-lifecycle.v1"
ROLES = ("hia-workspace-compile", "hia-elf-link-direct-shared",
         "hia-directory-package-build", "hia-release", "hia-select", "hia-direct-call")
VECTORS = ((0, 0), (97, 3), (255, 55), (37, 56), (91, 64),
           (8, 119), (9, 120), (63, 127), (64, 128), (65, 129), (5, 1024))
REQUESTS = [{"id": "hash-" + str(i), "byte": b, "size": n}
            for i, (b, n) in enumerate(VECTORS)]
REQUEST_BYTES = json.dumps(REQUESTS, sort_keys=True).encode()
SEALS = 15
MAX_FILE = 512 << 20
COMPILE_SECONDS = 20
REPLAY_SECONDS = 20
CPU_SECONDS = 10
MEMORY_BYTES = 256 << 20
INSTALL_SECONDS = 120
SELECT_SECONDS = 30
CLEANUP_SECONDS = 3
FIXTURE = "tests/test_hia_core_workspace_pipeline.py"
CAPTURED = (
    FIXTURE, "tests/test_hia_core_module_graph_native.py", "tests/test_hia_program.py",
    "tools/hia_selfhost_bulk.py", "tools/generate_hia_sha256.py",
    "tools/generate_hia_cli_discovery_json.py", "hepta/hia_agent_assembly.py",
    "hepta/hia_program.py", "tools/hia_cold_compiler.py",
    "tools/hia_component_input_custody.py",
    "tools/qualify_hia_native_default_distribution.py",
    "tools/build_hia_native_distribution.py", "tools/build_hia_json_preflight.py",
    "tools/hia_native_cold_admission.py", "tools/hia_native_worker_source_authority.py",
    "examples/hia_bootstrap/sha256.hepta",
    "examples/hia_bootstrap/release_member_sources.tsv",
)


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def absolute(path):
    path = Path(path).absolute()
    require(".." not in path.parts and "\0" not in str(path), "unsafe absolute path")
    return path


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_nlink)


def read_regular(path, limit=MAX_FILE, *, expected=None):
    """Read bounded physical bytes without following any path component."""
    path = absolute(path)
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=directory)
            os.close(directory)
            directory = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_size <= limit
                and before.st_uid == os.getuid() and before.st_nlink == 1 and not before.st_mode & 0o022
                and not before.st_mode & 0o7000, "unsafe bounded regular input: " + str(path))
        chunks, total = [], 0
        while True:
            block = os.read(descriptor, min(1 << 20, limit + 1 - total))
            if not block:
                break
            chunks.append(block)
            total += len(block)
            require(total <= limit, "input exceeds its read bound")
        raw = b"".join(chunks)
        require(len(raw) == before.st_size and _stamp(os.fstat(descriptor)) == _stamp(before)
                and _stamp(os.stat(path.name, dir_fd=directory, follow_symlinks=False)) == _stamp(before),
                "input changed during physical read")
        if expected is not None:
            require(type(expected) is dict and set(expected) == {"bytes", "sha256"}
                    and type(expected["bytes"]) is int and pin(raw) == expected,
                    "input differs from its expected physical bytes")
        return raw
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(directory)


def save(directory, name, raw):
    """Exclusive evidence writes retain every failed attempt."""
    path = directory / name
    data = canonical(raw) + b"\n" if not isinstance(raw, bytes) else raw
    with path.open("xb") as stream:
        stream.write(data)
    return pin(data)


def seal(raw, name):
    descriptor = os.memfd_create(name, os.MFD_ALLOW_SEALING)
    try:
        left = memoryview(raw)
        while left:
            left = left[os.write(descriptor, left):]
        fcntl.fcntl(descriptor, 1033, SEALS)
        require(type(fcntl.fcntl(descriptor, 1034)) is int
                and fcntl.fcntl(descriptor, 1034) & SEALS == SEALS,
                "complete kernel seals are required")
        os.lseek(descriptor, 0, os.SEEK_SET)
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def static_native(raw):
    require(len(raw) >= 64 and raw[:8] == b"\x7fELF\x02\x01\x01\0"
            and struct.unpack_from("<HH", raw, 16) == (2, 62),
            "installed role is not an ELF64 x86-64 executable")
    offset = struct.unpack_from("<Q", raw, 32)[0]
    width, count = struct.unpack_from("<HH", raw, 54)
    require(width == 56 and 0 < count <= 64 and offset + width * count <= len(raw),
            "invalid native executable program headers")
    for i in range(count):
        kind = struct.unpack_from("<I", raw, offset + width * i)[0]
        require(kind not in (2, 3), "native role has a dynamic interpreter or dynamic section")


def original_vectors(source_text):
    tree = ast.parse(source_text)
    wanted = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
              and node.name == "test_real_SHA_multimodule_install_restart_saved_requests_and_rollback_without_host_compilation"]
    require(len(wanted) == 1, "original SHA lifecycle method is ambiguous")
    assignments = [node for node in ast.walk(wanted[0]) if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "requests"
                           for target in node.targets)]
    require(len(assignments) == 1 and isinstance(assignments[0].value, ast.ListComp),
            "original request authoring changed")
    generators = assignments[0].value.generators
    require(len(generators) == 1 and isinstance(generators[0].iter, ast.Call)
            and isinstance(generators[0].iter.func, ast.Name)
            and generators[0].iter.func.id == "enumerate"
            and len(generators[0].iter.args) == 1, "original request enumeration changed")
    actual = tuple(ast.literal_eval(generators[0].iter.args[0]))
    require(actual == VECTORS, "original SHA request vectors differ")
    return actual


def limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))


def kill_and_reap(child, deadline):
    """Use one shared cleanup deadline; never reset it after SIGKILL."""
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    term_end = min(deadline, time.monotonic() + 1.5)
    while child.poll() is None and time.monotonic() < term_end:
        time.sleep(min(0.01, max(0, term_end - time.monotonic())))
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    while child.poll() is None and time.monotonic() < deadline:
        time.sleep(min(0.01, max(0, deadline - time.monotonic())))
    require(child.poll() is not None, "child not reaped within original cleanup bound")
    try:
        os.killpg(child.pid, 0)
    except ProcessLookupError:
        return
    raise ValueError("process group remains after cleanup")


def run(argv, data, *, seconds, pass_fds=(), bounded=False, cwd=None, environment=None):
    begin = time.monotonic_ns()
    child = subprocess.Popen(list(map(str, argv)), stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=pass_fds,
        close_fds=True, start_new_session=True, cwd=cwd,
        env={"PATH": "", "LANG": "C", "LC_ALL": "C"} if environment is None else environment,
        preexec_fn=limits if bounded else None)
    row = {"argv": list(map(str, argv)), "pid": child.pid, "timeout_seconds": seconds,
           "cleanup_seconds": CLEANUP_SECONDS, "bounded_workspace_limits": bounded,
           "input": pin(data), "timed_out": False, "terminal": False}
    cleanup_deadline = None
    try:
        try:
            out, err = child.communicate(data, timeout=seconds)
        except subprocess.TimeoutExpired:
            row["timed_out"] = True
            cleanup_deadline = time.monotonic() + CLEANUP_SECONDS
            kill_and_reap(child, cleanup_deadline)
            # File descriptors are now EOF after the process group was reaped.
            out, err = child.communicate(timeout=0.1)
        row.update(returncode=child.returncode, stdout=pin(out), stderr=pin(err),
                   terminal=child.returncode is not None)
        return row, out, err
    finally:
        if child.poll() is None:
            if cleanup_deadline is None:
                cleanup_deadline = time.monotonic() + CLEANUP_SECONDS
            kill_and_reap(child, cleanup_deadline)
        row["elapsed_ns"] = time.monotonic_ns() - begin


def request_frame(parent, image_fd, image_bytes, values, *, name=b"digest"):
    require(type(parent) is int and parent > 1 and type(image_fd) is int and image_fd >= 3,
            "invalid direct-call process/file identity")
    require(type(image_bytes) is int and 0 < image_bytes <= 64 << 20
            and type(name) is bytes and 0 < len(name) <= 512
            and all(type(value) is int and 0 <= value < 1 << 64 for value in values),
            "invalid scalar native request")
    return (struct.pack("<8s8Q", b"HIADRX01", parent, MEMORY_BYTES, CPU_SECONDS,
                        image_fd, image_bytes, len(values), 0, len(name))
            + b"".join(struct.pack("<Q", value) for value in values) + name)


def response_word(raw):
    require(len(raw) == 24 and raw[:8] == b"HIADRR01",
            "native caller did not publish its exact original response")
    return struct.unpack_from("<QQ", raw, 8)


def validate_install_receipt(raw, bundle):
    value = json.loads(raw)
    require(type(value) is dict and type(value.get("files")) is int
            and type(value.get("bytes")) is int and value.get("published") is True and value == {
        "schema": "hepta.hia.release-install.v1", "sha256": sha256(bundle).hexdigest(),
        "files": 3, "bytes": len(bundle), "published": True},
        "native installation receipt differs from its exact package")
    return value


def validate_selection(raw, operation, sequence, current, previous, *, verified):
    value = json.loads(raw)
    require(type(value) is dict and type(value.get("sequence")) is int
            and type(value.get("release_verified")) is bool and value == {
        "schema": "hepta.hia.release-selection.v1", "operation": operation,
        "sequence": sequence, "current": current, "previous": previous,
        "release_verified": verified}, "native selection receipt differs from the original state contract")
    return value


class HostWriteGuard:
    """Deny observer filesystem mutation outside its two private evidence/input trees.

    This audit boundary covers this observer's Python calls; it is not a sandbox
    against an arbitrary malicious host. Native child syscalls remain responsible
    for publication and activation. No writable release descriptor is inherited.
    """
    def __init__(self, evidence, staging):
        self.allowed = (absolute(evidence), absolute(staging))
        self.enabled = True
        self.denied = 0

    def check(self, path):
        if isinstance(path, int):
            # subprocess wraps its anonymous stdin pipe with io.open(fd, "wb").
            # Permit only actual FIFO descriptors, never a regular-file handle.
            if stat.S_ISFIFO(os.fstat(path).st_mode):
                return
            raise ValueError("host descriptor filesystem mutation is forbidden")
        try:
            target = absolute(os.fsdecode(path))
        except (TypeError, ValueError):
            raise ValueError("host filesystem mutation has no bounded pathname")
        require(Path(os.fsdecode(path)).is_absolute(), "relative host filesystem mutation is forbidden")
        if not any(target == base or base in target.parents for base in self.allowed):
            self.denied += 1
            raise PermissionError("host release/selection filesystem mutation is forbidden")

    def __call__(self, event, args):
        if not self.enabled:
            return
        if event == "open":
            path, mode, flags = args
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                self.check(path)
        elif event in ("os.remove", "os.rmdir", "os.mkdir", "os.chmod", "os.chown",
                       "os.utime", "os.truncate", "os.symlink"):
            self.check(args[1] if event == "os.symlink" else args[0])
        elif event in ("os.rename", "os.link"):
            self.check(args[0])
            self.check(args[1])


REPLAY_CHILD = r'''
import fcntl,hashlib,json,os,resource,selectors,signal,stat,struct,subprocess,sys,time
def require(ok,message):
    if not ok:raise ValueError(message)
def denied(event,args):
    if event=="import" and args[0].split(".")[0] in ("ctypes","mmap","hepta","tools"):
        raise AssertionError("host loader/code generator import forbidden")
    if event.startswith("ctypes.") or event=="mmap.__new__":
        raise AssertionError("host machine-code loading forbidden")
    if event=="open" and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
        if not (type(args[0]) is int and stat.S_ISFIFO(os.fstat(args[0]).st_mode)):
            raise AssertionError("replay host filesystem write forbidden")
    if event in ("os.remove","os.mkdir","os.rmdir","os.rename","os.chmod","os.chown","os.utime","os.truncate","os.link","os.symlink"):
        raise AssertionError("replay host filesystem mutation forbidden")
sys.addaudithook(denied)
require(not any(x.split(".")[0] in ("ctypes","mmap","hepta","tools") for x in sys.modules),"forbidden replay import already present")
cfg=json.loads(sys.stdin.buffer.read(1<<20))
require(set(cfg)=={"caller_fd","caller_sha256","image_fd","image_sha256","image_bytes","requests","request_sha256","version"},"invalid replay configuration")
require(hashlib.sha256(cfg["requests"].encode()).hexdigest()==cfg["request_sha256"],"old requests differ")
requests=json.loads(cfg["requests"])
require(len(requests)==11,"wrong old request count")
for fd,key in ((cfg["caller_fd"],"caller_sha256"),(cfg["image_fd"],"image_sha256")):
    require(type(fd) is int and fd>=3 and fcntl.fcntl(fd,1034)&15==15,"missing exact kernel seals")
    require(hashlib.sha256(os.pread(fd,64<<20,0)).hexdigest()==cfg[key],"sealed image identity differs")
require(os.fstat(cfg["image_fd"]).st_size==cfg["image_bytes"],"sealed image extent differs")
for module in ("ctypes","mmap","hepta","tools"):
    try:__import__(module)
    except (AssertionError,ModuleNotFoundError):pass
    else:raise ValueError("forbidden replay import unexpectedly succeeded")
deadline=time.monotonic()+20
# Preserve the original aggregate CPU/AS ceiling when replacing one ctypes
# process with an observer plus sequential native execs. The parent has a
# one-second soft CPU limit with default SIGXCPU; child CPU uses only the
# remaining nine-second allocation, rounded down before each original ABI call.
signal.signal(signal.SIGXCPU,signal.SIG_DFL)
resource.setrlimit(resource.RLIMIT_CPU,(1,10))
with open("/proc/self/statm","r",encoding="ascii") as stream:
    observer_vm=int(stream.read().split()[0])*os.sysconf("SC_PAGE_SIZE")
observer_as=max(48<<20,observer_vm+(16<<20))
require(observer_as<=(192<<20),"observer cannot fit the original aggregate memory budget")
native_as=(256<<20)-observer_as
resource.setrlimit(resource.RLIMIT_AS,(observer_as,256<<20))
base_usage=resource.getrusage(resource.RUSAGE_CHILDREN)
base_cpu=base_usage.ru_utime+base_usage.ru_stime
results=[];calls=[]
for request in requests:
    require(set(request)=={"id","byte","size"} and type(request["byte"]) is int and 0<=request["byte"]<=255 and type(request["size"]) is int and 0<=request["size"]<=1024,"invalid original request")
    words=[]
    for word in range(4):
        remaining=deadline-time.monotonic()
        require(remaining>0,"shared original replay deadline exceeded")
        usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        spent_cpu=usage.ru_utime+usage.ru_stime-base_cpu
        child_cpu=int(9-spent_cpu)
        require(child_cpu>=1,"remaining original aggregate CPU budget is below one ABI second")
        wire=struct.pack("<8s8Q3Q",b"HIADRX01",os.getpid(),native_as,child_cpu,cfg["image_fd"],cfg["image_bytes"],3,0,6,request["byte"],request["size"],word)+b"digest"
        before=time.monotonic_ns()
        child=subprocess.Popen(["/proc/self/fd/"+str(cfg["caller_fd"])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env={"PATH":"","LANG":"C","LC_ALL":"C"},pass_fds=(cfg["caller_fd"],cfg["image_fd"]),close_fds=True)
        samples=[]
        def vm_bytes(pid):
            try:
                with open("/proc/"+str(pid)+"/statm","r",encoding="ascii") as stream:
                    return int(stream.read().split()[0])*os.sysconf("SC_PAGE_SIZE")
            except (FileNotFoundError,ProcessLookupError):
                return None
        def observe_as():
            parent_bytes=vm_bytes(os.getpid());child_bytes=vm_bytes(child.pid)
            if child_bytes is not None:
                require(parent_bytes<=observer_as and child_bytes<=native_as,"observed address space exceeds its assigned bound")
                samples.append((time.monotonic_ns(),parent_bytes,child_bytes))
        output_parts={child.stdout.fileno():[],child.stderr.fileno():[]}
        sizes={fd:0 for fd in output_parts}
        mux=selectors.DefaultSelector()
        for stream in (child.stdout,child.stderr):
            os.set_blocking(stream.fileno(),False);mux.register(stream,selectors.EVENT_READ)
        try:
            # The first sample sees the static native image waiting for its
            # bounded request. Subsequent samples cover its actual loading/call.
            observe_as()
            child.stdin.write(wire);child.stdin.close()
            while mux.get_map() or child.poll() is None:
                require(time.monotonic()<deadline,"shared original replay deadline exceeded")
                observe_as()
                for key,_ in mux.select(min(.002,max(0,deadline-time.monotonic()))):
                    block=os.read(key.fd,4096)
                    if block:
                        output_parts[key.fd].append(block);sizes[key.fd]+=len(block)
                        require(sizes[key.fd]<=65536,"native response exceeds observer bound")
                    else:mux.unregister(key.fileobj)
            out=b"".join(output_parts[child.stdout.fileno()])
            err=b"".join(output_parts[child.stderr.fileno()])
        except BaseException:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=min(3,max(.001,deadline+3-time.monotonic())))
            raise
        finally:
            mux.close();child.stdout.close();child.stderr.close()
        require(samples,"no actual simultaneous-address-space observation")
        require(child.returncode==0 and err==b"" and len(out)==24 and out[:8]==b"HIADRR01","native direct caller rejected")
        actual_usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        require(actual_usage.ru_utime+actual_usage.ru_stime-base_cpu<=9,"original aggregate native CPU exceeded")
        value,call_ns=struct.unpack_from("<QQ",out,8)
        words.append(value.to_bytes(8,"little"))
        calls.append({"pid":child.pid,"returncode":child.returncode,"request_hex":wire.hex(),"response_hex":out.hex(),
                      "observed_ns":time.monotonic_ns()-before,"native_call_ns":call_ns,"cpu_limit_seconds":child_cpu,"address_space_limit_bytes":native_as,
                      "address_space_samples":samples,
                      "observed_parent_as_max":max(x[1] for x in samples),
                      "observed_native_as_max":max(x[2] for x in samples),
                      "observed_sum_as_max":max(x[1]+x[2] for x in samples)})
    results.append({"id":request["id"],"sha256":b"".join(words).hex()})
require(len(calls)==44 and time.monotonic()<=deadline,"incomplete original replay")
self_usage=resource.getrusage(resource.RUSAGE_SELF)
self_cpu=self_usage.ru_utime+self_usage.ru_stime
native_cpu=actual_usage.ru_utime+actual_usage.ru_stime-base_cpu
require(self_cpu<=1 and self_cpu+native_cpu<=10,"actual aggregate replay CPU exceeds its allocation")
print(json.dumps({"version":cfg["version"],"library_sha256":cfg["image_sha256"],"request_sha256":cfg["request_sha256"],
    "results":results,"calls":calls,"sealed_loaded_image":True,"native_loader":True,
    "host_loader_imports_refused":4,"host_filesystem_writes":0,
    "budget":{"shared_wall_seconds":20,"aggregate_cpu_seconds":10,"observer_soft_cpu_seconds":1,
              "native_total_cpu_seconds":9,"observer_as_bytes":observer_as,"native_as_bytes":native_as,
              "aggregate_as_bytes":256<<20,"native_cpu_used_seconds":native_cpu,
              "observer_cpu_used_seconds":self_cpu,"aggregate_cpu_used_seconds":self_cpu+native_cpu,
              "observer_rusage":{"user_seconds":self_usage.ru_utime,"system_seconds":self_usage.ru_stime,"maxrss_bytes":self_usage.ru_maxrss*1024},
              "reaped_native_rusage":{"user_seconds":actual_usage.ru_utime-base_usage.ru_utime,"system_seconds":actual_usage.ru_stime-base_usage.ru_stime,"maxrss_bytes":actual_usage.ru_maxrss*1024},
              "as_accounting":"one live replay observer plus at most one live native child; separate kernel AS ceilings sum to 256 MiB; adjacent /proc statm samples are observed values, not a claim to capture every transient peak",
              "rusage_scope":"observer includes Python startup and request/identity observation; RUSAGE_CHILDREN includes all 44 reaped native callers; Linux ru_maxrss is RSS, not address space"}
    },sort_keys=True))
'''


class Evidence:
    def __init__(self, root, roles):
        self.root, self.roles, self.calls = root, roles, []

    def native(self, role, arguments=(), data=b"", *, seconds, bounded=False, code=0, trace=False, inherited_fds=()):
        serial = len(self.calls)
        descriptor = seal(self.roles[role]["raw"], role)
        try:
            argv = ["/proc/self/fd/" + str(descriptor), *map(str, arguments)]
            trace_path = self.root / ("%03d-%s.trace" % (serial, role))
            if trace:
                argv = ["/usr/bin/strace", "-f", "-qq", "-e",
                        "trace=execve,execveat,openat,clone,fork,vfork", "-o", str(trace_path), *argv]
            row, out, err = run(argv, data, seconds=seconds, bounded=bounded,
                                pass_fds=(descriptor, *inherited_fds), cwd=self.root)
            row.update(role=role, installed_origin=self.roles[role]["origin"],
                       role_sha256=self.roles[role]["sha256"], actual_native_bytes=True)
            self.calls.append(row)
            save(self.root, "%03d-request.bin" % serial, data)
            save(self.root, "%03d-stdout.bin" % serial, out)
            save(self.root, "%03d-stderr.bin" % serial, err)
            if trace:
                raw = read_regular(trace_path, 8 << 20)
                text = raw.decode("ascii")
                require(text.count("execve(") == 1 and "execveat(" not in text,
                        "native compilation has an extra executable")
                for forbidden in ("openat(", "clone(", "fork(", "vfork("):
                    require(forbidden not in text, "native compilation used host filesystem/process service")
                row["trace"] = pin(raw)
            save(self.root, "%03d-result.json" % serial, row)
            require(not row["timed_out"] and row["returncode"] == code, "native role returned another status: " + role)
            if role != "hia-directory-package-build":
                require(err == b"", "native role wrote stderr: " + role)
            if code != 0:
                require(out == b"", "refused native role published output")
            return out, err
        finally:
            os.close(descriptor)


def imported_from(source):
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] not in ("hepta", "tools", "tests"):
            continue
        value = getattr(module, "__file__", None)
        if value is not None:
            require(absolute(value).resolve().is_relative_to(source),
                    "host authoring imported another source tree: " + name)


def admit(source, wheel, producer_path, cold_report, index, installation, expected_receipt, head, tree):
    require(source == source.resolve(strict=True), "source root is redirected")
    sys.path.insert(0, str(source))
    imported_from(source)
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.qualify_hia_native_default_distribution import producer_inputs
    from tools.build_hia_native_distribution import DIST, SCRIPTS, fingerprint
    raw = read_regular(installation, 16 << 20)
    require(pin(raw)["sha256"] == expected_receipt, "installation report differs from its independent expected SHA")
    receipt = json.loads(raw)
    require(receipt.get("schema") == "hepta.hia.native-default-pep517-install-qualification.v1"
            and receipt.get("scope") == "COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI"
            and receipt.get("passed") is True
            and all(receipt.get(key) is True for key in (
                "all_installed_native_members_identical", "no_hosted_runtime_files", "terminal_inputs_unchanged"))
            and receipt.get("original_cli_cases") == 7,
            "actual original installed-package gate has not passed")
    inputs = read_cold_build_inputs(cold_report, generation_index=index)
    require(inputs.native and inputs.source_head == head, "cold campaign/source head differs")
    captured = {name: read_regular(source / name) for name in CAPTURED}
    custody = inputs.capture_custody(captured, root=source)
    require(custody["source_head"] == head and custody["source_tree"] == tree,
            "actual source tree differs from the expected product tuple")
    producer, dispatch, archive, producer_captures = producer_inputs(
        source, wheel, producer_path, inputs.compiler, cold_report)
    require(receipt["producer"] == pin(read_regular(producer_path))
            and receipt["archive"] == archive, "installed gate belongs to another native wheel")
    installed = installation.parent / "installed"
    require(installed == installed.resolve(strict=True), "installed root is redirected")
    import zipfile
    expected = {"bin/" + name: {"bytes": row["bytes"], "sha256": row["sha256"]}
                for name, row in archive["members"].items()}
    with zipfile.ZipFile(wheel) as zipped:
        for info in zipped.infolist():
            if not info.filename.startswith(SCRIPTS):
                expected[info.filename] = pin(zipped.read(info))
    additions = {DIST + "/" + name for name in ("INSTALLER", "REQUESTED", "direct_url.json")}
    actual = {}
    for path in installed.rglob("*"):
        require(not path.is_symlink(), "installed member is redirected")
        if path.is_dir():
            continue
        relative = path.relative_to(installed).as_posix()
        require(not relative.lower().endswith((".py", ".pyc", ".pyo", ".pth", ".rs", ".sh")),
                "hosted runtime file in native installation")
        actual[relative] = pin(read_regular(path))
    require(set(actual) == set(expected) | additions and actual == receipt["installed"],
            "actual installed inventory differs from its original complete receipt")
    for name, before in expected.items():
        if name != DIST + "/RECORD":
            require(actual[name] == before, "actual wheel member changed during installation: " + name)
    require(read_regular(installed / DIST / "INSTALLER") == b"pip\n"
            and read_regular(installed / DIST / "REQUESTED") == b"", "pip origin markers differ")
    direct = json.loads(read_regular(installed / DIST / "direct_url.json"))
    require(direct.get("url") == wheel.as_uri()
            and direct.get("archive_info", {}).get("hashes", {}).get("sha256") == archive["wheel"]["sha256"],
            "actual installation lost its wheel origin")
    roles = {}
    for name in ROLES:
        path = installed / "bin" / name
        role_raw = read_regular(path, 64 << 20, expected=expected["bin/" + name])
        require(path.stat().st_mode & 0o111 and archive["members"][name]["mode"] & 0o111,
                "installed role is not executable")
        static_native(role_raw)
        roles[name] = dict(pin(role_raw), raw=role_raw, origin=str(path))
    original_vectors(captured[FIXTURE].decode())
    imported_from(source)
    return {"inputs": inputs, "custody": custody, "captured": captured, "producer_captures": producer_captures,
            "installation_raw": raw, "installed": installed, "inventory": actual, "roles": roles,
            "receipt": receipt, "fingerprint": fingerprint}


def exercise_native_workspaces(source, roles, output):
    """Exercise captured real roles; this function grants no package/cold admission.

    The public qualifier calls it only after admit(). Component development may
    call it with separately captured real role bytes and must retain this scope.
    """
    source, output = absolute(source), absolute(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    evidence, staging, depot = (output / name for name in ("evidence", "staging", "releases"))
    for path in (evidence, staging, depot):
        path.mkdir(mode=0o700)
    require(set(roles) == set(ROLES), "exact native role set is required")
    for name, row in roles.items():
        require(pin(row["raw"]) == {key: row[key] for key in ("bytes", "sha256")},
                "captured role content differs: " + name)
        static_native(row["raw"])
    sys.path.insert(0, str(source))
    imported_from(source)
    original_vectors(read_regular(source / FIXTURE).decode())
    report = {"schema": SCHEMA + ".component", "passed": False,
              "scope": "REAL_ROLE_COMPOSITION_ONLY_NOT_COLD_OR_PACKAGE_ADMISSION",
              "whole_native_delivery_qualified": False, "parent_campaign_promoted": False,
              "host_source_and_request_byte_custody_remain": True,
              "host_process_observation_remains": True, "native_calls": [], "replays": [],
              "roles": {name: {key: row[key] for key in ("bytes", "sha256", "origin")}
                        for name, row in roles.items()}}
    guard = None
    try:
        fixture = importlib.import_module("tests.test_hia_core_workspace_pipeline")
        imported_from(source)
        workspaces = []
        for version in (8, 9):
            workspace, _ = fixture.sha256_project(word_memory=version == 9)
            require([len(module["core"]["functions"]) for module in workspace["modules"]] == [1, 1, 4],
                    "original real project is not the three-module SHA")
            workspaces.append(json.dumps(workspace, separators=(",", ":")).encode())
        expected = [{"id": row["id"], "sha256": sha256(bytes([row["byte"]]) * row["size"]).hexdigest()}
                    for row in REQUESTS]
        for version, wire in zip((8, 9), workspaces):
            save(staging, "v%d.workspace.json" % version, wire)
        save(staging, "requests.json", REQUEST_BYTES)
        guard = HostWriteGuard(evidence, staging)
        sys.addaudithook(guard)
        for operation in (
            lambda: (depot / "host-active.json").write_bytes(b"forbidden"),
            lambda: (depot / "host-directory").mkdir(),
            lambda: os.chmod(depot, 0o777)):
            try:
                operation()
            except PermissionError:
                pass
            else:
                raise ValueError("host release mutation control unexpectedly succeeded")
        observer = Evidence(evidence, roles)
        report["native_calls"] = observer.calls
        builds = []
        with ExitStack() as stack:
            for name in ("hepta.hia_core_workspace_json_native.link_workspace",
                         "hepta.hia_core_module_graph_native.link_workspace",
                         "hepta.hia_agent_assembly.render_assembly",
                         "hepta.hia_program.verify_program",
                         "hepta.hia_program_native.emit_program_machine"):
                stack.enter_context(patch(name, side_effect=AssertionError("host compilation forbidden")))
            stack.enter_context(patch("json.loads", side_effect=AssertionError("host payload decoder forbidden")))
            for version, wire in zip((8, 9), workspaces):
                obj, _ = observer.native("hia-workspace-compile", data=wire,
                    seconds=COMPILE_SECONDS, bounded=True, trace=True)
                require(obj[:4] == b"\x7fELF" and struct.unpack_from("<H", obj, 16)[0] == 1,
                        "native workspace did not produce ET_REL")
                library, _ = observer.native("hia-elf-link-direct-shared", data=obj,
                    seconds=COMPILE_SECONDS, bounded=True, trace=True)
                require(library[:4] == b"\x7fELF" and struct.unpack_from("<H", library, 16)[0] == 3,
                        "native shared linker did not produce ET_DYN")
                save(staging, "v%d.o" % version, obj)
                package_directory = staging / ("v%d-package" % version)
                package_directory.mkdir(mode=0o700)
                for name, raw in (("business.so", library), ("requests.json", REQUEST_BYTES), ("workspace.json", wire)):
                    save(package_directory, name, raw)
                    (package_directory / name).chmod(0o400)
                builds.append({"version": version, "workspace": pin(wire), "object": pin(obj),
                               "library": pin(library), "raw": library, "staging": package_directory})
        require(builds[0]["library"] != builds[1]["library"]
                and builds[0]["object"] != builds[1]["object"], "v9 maintenance did not change native images")
        for build in builds:
            bundle, digest = observer.native("hia-directory-package-build", [build["staging"]],
                                             seconds=INSTALL_SECONDS)
            require(digest == (sha256(bundle).hexdigest() + "\n").encode(),
                    "native directory package digest differs")
            # Retain the original independent package data reader, never its writer.
            from tests.test_hia_release_install import reference_unpack
            members = reference_unpack(bundle)
            expected_members = {b"business.so": (0o400, build["raw"]),
                                b"requests.json": (0o400, REQUEST_BYTES),
                                b"workspace.json": (0o400, workspaces[build["version"] - 8])}
            require(members == expected_members, "native directory package changed complete business inputs")
            build["bundle"], build["id"] = bundle, sha256(bundle).hexdigest()
            save(evidence, "v%d.hiarel" % build["version"], bundle)
            receipt, _ = observer.native("hia-release", ["install", depot, build["id"]],
                                         data=bundle, seconds=INSTALL_SECONDS)
            build["install_receipt"] = validate_install_receipt(receipt, bundle)
            for name, (mode, raw) in expected_members.items():
                path = depot / build["id"] / name.decode()
                require(read_regular(path) == raw and stat.S_IMODE(path.stat().st_mode) == mode,
                        "native installation changed a member")
        status, _ = observer.native("hia-select", ["status", depot], seconds=SELECT_SECONDS)
        validate_selection(status, "status", 0, None, None, verified=False)
        seq, current, previous = 0, None, None
        caller_fd = seal(roles["hia-direct-call"]["raw"], "installed-direct-caller")
        try:
            for replay_index, build in enumerate((builds[0], builds[0], builds[1], builds[1], builds[0])):
                if replay_index in (0, 2, 4):
                    operation = "rollback" if replay_index == 4 else "activate"
                    result, _ = observer.native("hia-select",
                        [operation, depot, seq, current or "-", build["id"]],
                        data=build["bundle"], seconds=SELECT_SECONDS)
                    previous, current, seq = current, build["id"], seq + 1
                    validate_selection(result, operation, seq, current, previous, verified=True)
                before, _ = observer.native("hia-select", ["verify", depot, seq, current],
                                             data=build["bundle"], seconds=SELECT_SECONDS)
                validate_selection(before, "verify", seq, current, previous, verified=True)
                library = read_regular(depot / current / "business.so", expected=build["library"])
                saved_requests = read_regular(depot / current / "requests.json", expected=pin(REQUEST_BYTES))
                image_fd = seal(library, "installed-sha-business")
                try:
                    cfg = {"caller_fd": caller_fd, "caller_sha256": roles["hia-direct-call"]["sha256"],
                           "image_fd": image_fd, "image_sha256": build["library"]["sha256"],
                           "image_bytes": len(library), "requests": saved_requests.decode(),
                           "request_sha256": pin(REQUEST_BYTES)["sha256"], "version": build["version"]}
                    environment = {"PATH": "", "LANG": "C", "LC_ALL": "C"}
                    if "LD_LIBRARY_PATH" in os.environ:
                        environment["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
                    row, out, err = run([sys.executable, "-I", "-S", "-B", "-c", REPLAY_CHILD],
                        canonical(cfg), seconds=REPLAY_SECONDS, pass_fds=(caller_fd, image_fd),
                        bounded=True, cwd=depot, environment=environment)
                    save(evidence, "replay-%d-request.json" % replay_index, cfg)
                    save(evidence, "replay-%d-stdout.json" % replay_index, out)
                    save(evidence, "replay-%d-stderr.bin" % replay_index, err)
                    save(evidence, "replay-%d-observation.json" % replay_index, row)
                    require(row["returncode"] == 0 and not row["timed_out"] and err == b"",
                            "fresh installed replay failed")
                    replay = json.loads(out)
                    require(replay["results"] == expected and replay["version"] == build["version"]
                            and replay["library_sha256"] == build["library"]["sha256"]
                            and replay["request_sha256"] == pin(REQUEST_BYTES)["sha256"]
                            and replay["native_loader"] is True and replay["sealed_loaded_image"] is True
                            and len(replay["calls"]) == 44 and replay["host_loader_imports_refused"] == 4
                            and replay["host_filesystem_writes"] == 0
                            and replay["budget"]["aggregate_cpu_seconds"] == 10
                            and replay["budget"]["observer_as_bytes"] + replay["budget"]["native_as_bytes"] == MEMORY_BYTES
                            and replay["budget"]["native_cpu_used_seconds"] <= 9
                            and replay["budget"]["observer_cpu_used_seconds"] <= 1
                            and replay["budget"]["aggregate_cpu_used_seconds"] <= 10,
                            "fresh installed replay did not preserve all 256 business bits")
                    report["replays"].append(replay)
                finally:
                    os.close(image_fd)
                after, _ = observer.native("hia-select", ["verify", depot, seq, current],
                                            data=build["bundle"], seconds=SELECT_SECONDS)
                require(after == before, "selected release changed across fresh replay")
            current_state = read_regular(depot / ".hia-selection.current")
            observer.native("hia-select", ["activate", depot, 0, "-", builds[1]["id"]],
                            data=builds[1]["bundle"], seconds=SELECT_SECONDS, code=19)
            require(read_regular(depot / ".hia-selection.current") == current_state, "stale CAS mutated selection")
            observer.native("hia-select", ["verify", depot, seq, current],
                            data=builds[1]["bundle"], seconds=SELECT_SECONDS, code=11)
            require(read_regular(depot / ".hia-selection.current") == current_state, "wrong package mutated selection")
            bad_image_fd = seal(builds[0]["raw"], "wrong-pin-control")
            try:
                bad_cfg = dict(cfg, image_fd=bad_image_fd, image_sha256="0" * 64)
                bad, out, err = run([sys.executable, "-I", "-S", "-B", "-c", REPLAY_CHILD],
                    canonical(bad_cfg), seconds=REPLAY_SECONDS, pass_fds=(caller_fd, bad_image_fd),
                    bounded=True, cwd=depot, environment=environment)
                save(evidence, "wrong-pin-observation.json", bad)
                save(evidence, "wrong-pin-stdout.bin", out)
                save(evidence, "wrong-pin-stderr.bin", err)
                require(bad["returncode"] != 0 and out == b"" and b"sealed image identity differs" in err,
                        "wrong saved-image identity was not refused")
            finally:
                os.close(bad_image_fd)
        finally:
            os.close(caller_fd)
        report.update(passed=True, saved_business_requests=55, scalar_native_calls=220,
            fresh_replay_processes=5, native_business_processes=220, versions=[8, 8, 9, 9, 8], original_request_sha256=pin(REQUEST_BYTES)["sha256"],
            host_compile_implementations_disabled=True, host_machine_loader_disabled=True,
            native_package_install_select_rollback=True, host_release_mutations_refused=guard.denied,
            original_compile_wall_seconds=20, original_replay_wall_seconds=20,
            original_replay_cpu_seconds=10, original_replay_memory_bytes=MEMORY_BYTES,
            native_installer_wall_seconds=120, native_selector_wall_seconds=30,
            builds=[{key: value for key, value in build.items()
                     if key not in ("raw", "bundle", "staging")} for build in builds])
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        if guard is not None:
            guard.enabled = False
        save(output, "REPORT.json", report)


def qualify(args):
    source, output = absolute(args.source), absolute(args.output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "passed": False,
              "scope": "CURRENT_INSTALLED_PACKAGE_AND_THREE_MODULE_NATIVE_LIFECYCLE",
              "whole_native_delivery_qualified": False, "parent_campaign_promoted": False,
              "host_source_and_request_byte_custody_remain": True,
              "host_process_observation_remains": True,
              "source_head": args.source_head, "source_tree": args.source_tree}
    try:
        bound = admit(source, absolute(args.wheel), absolute(args.producer), absolute(args.cold_report),
                      absolute(args.generation_index), absolute(args.installation_report),
                      args.installation_sha256, args.source_head, args.source_tree)
        report["binding"] = {"custody": bound["custody"], "installation": pin(bound["installation_raw"]),
            "wheel": bound["receipt"]["archive"]["wheel"],
            "roles": {name: {key: row[key] for key in ("bytes", "sha256", "origin")}
                      for name, row in bound["roles"].items()}}
        component = exercise_native_workspaces(source, bound["roles"], output / "lifecycle")
        report["lifecycle"] = component
        bound["inputs"].unchanged()
        terminal_custody = bound["inputs"].capture_custody(bound["captured"], root=source)
        require(terminal_custody == bound["custody"], "source custody changed at publication")
        for path, before in bound["producer_captures"].items():
            require(bound["fingerprint"](Path(path)) == before, "producer input changed at publication")
        require(read_regular(absolute(args.installation_report)) == bound["installation_raw"],
                "original installation report changed")
        terminal_inventory = {}
        for path in bound["installed"].rglob("*"):
            require(not path.is_symlink(), "installed member redirected at publication")
            if not path.is_dir():
                terminal_inventory[path.relative_to(bound["installed"]).as_posix()] = pin(read_regular(path))
        require(terminal_inventory == bound["inventory"], "installed package changed at publication")
        report.update(passed=True, all_original_inputs_unchanged=True,
                      saved_business_requests=component["saved_business_requests"],
                      scalar_native_calls=component["scalar_native_calls"],
                      fresh_replay_processes=component["fresh_replay_processes"])
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save(output, "REPORT.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "wheel", "producer", "cold-report", "generation-index",
                 "installation-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("source-head", "source-tree", "installation-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    for value, width in ((args.source_head, 40), (args.source_tree, 40), (args.installation_sha256, 64)):
        require(re.fullmatch("[0-9a-f]{%d}" % width, value) is not None, "invalid independent input identity")
    report = qualify(args)
    print(json.dumps({key: report[key] for key in ("schema", "passed", "saved_business_requests",
          "scalar_native_calls", "fresh_replay_processes", "whole_native_delivery_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
