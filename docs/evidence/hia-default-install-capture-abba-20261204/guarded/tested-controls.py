"""Actual Linux tracing controls for the public native capture boundary.

The C program below is only a bounded observation fixture. It is compiled
before tracing and does not claim HIA compiler, package or business qualification.
Every timeout child is enclosed by the unchanged original process owner.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
C_SOURCE = "#define _GNU_SOURCE\n#include <errno.h>\n#include <fcntl.h>\n#include <linux/filter.h>\n#include <linux/seccomp.h>\n#include <stddef.h>\n#include <signal.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <sys/prctl.h>\n#include <sys/syscall.h>\n#include <sys/types.h>\n#include <sys/wait.h>\n#include <unistd.h>\nextern char **environ;\nstatic int denied_filter(int option) {\n    struct sock_filter ins[] = {\n        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),\n        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_execve, 0, 1),\n        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),\n        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW)\n    };\n    struct sock_fprog prog = {4, ins};\n    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) return 91;\n    if (option == 0) {\n        if (syscall(SYS_seccomp, SECCOMP_SET_MODE_FILTER, 0, &prog)) return 92;\n    } else if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog)) return 93;\n    char *args[] = {\"/not-present/python3\", NULL};\n    execve(args[0], args, environ);\n    return errno == EPERM ? 0 : 94;\n}\nint main(int argc, char **argv) {\n    if (argc < 2) return 80;\n    if (!strcmp(argv[1], \"inherit-filter\")) {\n        if (argc < 3) return 98;\n        struct sock_filter ins[] = {\n            BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),\n            BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_execveat, 0, 1),\n            BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),\n            BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW)\n        };\n        struct sock_fprog prog = {4, ins};\n        if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) ||\n            syscall(SYS_seccomp, SECCOMP_SET_MODE_FILTER, 0, &prog)) return 99;\n        execve(argv[2], argv + 2, environ);\n        return 100;\n    }\n    if (!strcmp(argv[1], \"filter-syscall\")) return denied_filter(0);\n    if (!strcmp(argv[1], \"filter-prctl\")) return denied_filter(1);\n    if (!strcmp(argv[1], \"hosted\")) {char *a[]={\"/bin/sh\",\"-c\",\"exit 0\",NULL};execve(a[0],a,environ);return 81;}\n    if (!strcmp(argv[1], \"fail-hosted\")) {char *a[]={\"/not-present/python3\",NULL};execve(a[0],a,environ);return errno==ENOENT?0:82;}\n    if (!strcmp(argv[1], \"exit17\")) return 17;\n    if (!strcmp(argv[1], \"copy\")) {\n        char buf[4096];ssize_t n;\n        while ((n=read(0,buf,sizeof buf))>0) {ssize_t k=0;while(k<n){ssize_t w=write(1,buf+k,n-k);if(w<=0)return 83;k+=w;}}\n        if(n<0)return 84;\n        return write(2,\"fixture-stderr\\n\",15)==15?0:85;\n    }\n    if (!strcmp(argv[1], \"fork-execve\") || !strcmp(argv[1], \"fork-execveat\")) {\n        pid_t p=fork();if(p<0)return 86;\n        if(p==0){char *a[]={argv[0],\"copy\",NULL};if(!strcmp(argv[1],\"fork-execve\"))execve(argv[0],a,environ);\n          else {int fd=open(argv[0],O_RDONLY|O_CLOEXEC);if(fd<0)_exit(87);syscall(SYS_execveat,fd,\"\",a,environ,AT_EMPTY_PATH);}_exit(88);}\n        int status;if(waitpid(p,&status,0)!=p)return 89;return WIFEXITED(status)?WEXITSTATUS(status):90;\n    }\n    if (!strcmp(argv[1], \"timeout\") || !strcmp(argv[1], \"detached-timeout\")) {\n        signal(SIGTERM,SIG_IGN);\n        pid_t p=fork();if(p<0)return 95;\n        if(p==0){if(!strcmp(argv[1],\"detached-timeout\"))setsid();for(;;)pause();}\n        if(dprintf(1,\"%ld %ld\\n\",(long)getpid(),(long)p)<0)return 96;\n        for(;;)pause();\n    }\n    return 97;\n}\n"


def captured(name, path):
    raw = path.read_bytes()
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    if path.read_bytes() != raw:
        raise ValueError("captured source changed")
    return module


CAPTURE = captured("hia_capture_controls_subject",
                   ROOT / "tools/qualify_hia_native_default_distribution.py")
OWNER = captured("hia_capture_controls_owner",
                 ROOT / "tools/hia_selfhost_process_owner.py")


def owned_child(action, directory, fixture):
    directory = Path(directory)
    fixture = Path(fixture)
    if action == "timeout":
        try:
            CAPTURE.capture(directory, "call", [fixture, "detached-timeout"],
                            timeout=0.1, native=True)
        except subprocess.TimeoutExpired:
            pass
        else:
            raise AssertionError("the original timeout was not retained")
        result = json.loads((directory / "call.json").read_bytes())
        assert result["timed_out"] and result["terminal"] and not result["passed"]
    elif action == "inherited":
        result = CAPTURE.capture(directory, "denied", [fixture, "fork-execveat"],
                                 timeout=10, native=True)
        assert result["trace_filter"] == "original-ptrace"
        assert result["returncode"] == 88 and result["execveat"] == 1
        trace = (directory / "denied.exec.trace").read_text()
        assert "execveat(" in trace and "EPERM" in trace
        try:
            CAPTURE.capture(directory, "hosted", [fixture, "fail-hosted"],
                            timeout=10, native=True)
        except ValueError as error:
            assert "hosted runtime" in str(error)
        else:
            raise AssertionError("an inherited filter hid a refused hosted exec")
    else:
        raise ValueError("unknown bounded control")
    (directory / "CONTROL.json").write_text(json.dumps(result, sort_keys=True) + "\n")
    return 0


class NativeCaptureControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HIA_CAPTURE_TEST_OUTPUT")
        if retained:
            cls.temporary = None
            cls.root = Path(retained).absolute()
            cls.root.mkdir(mode=0o700)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-native-capture-controls-")
            cls.root = Path(cls.temporary.name)
        cls.c = cls.root / "capture-control.c"
        cls.c.write_text(C_SOURCE)
        cls.fixture = cls.root / "capture-control"
        completed = subprocess.run(
            ["/usr/bin/cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
             str(cls.c), "-o", str(cls.fixture)],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=30, env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"})
        if completed.returncode:
            raise AssertionError(completed.stderr.decode(errors="replace"))
        cls.fixture_hash = hashlib.sha256(cls.fixture.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def setUp(self):
        self.output = self.root / self.id().rsplit(".", 1)[-1]
        self.output.mkdir()
        self.sample = b"native capture\x00input\xff" * 257
        self.input = self.output / "input.bin"
        self.input.write_bytes(self.sample)

    def tearDown(self):
        self.assertEqual(hashlib.sha256(self.fixture.read_bytes()).hexdigest(), self.fixture_hash)

    def call(self, action, **options):
        return CAPTURE.capture(self.output, "call", [self.fixture, action],
                               input_path=self.input, native=True, **options)

    def test_original_default_budget_and_full_streams(self):
        result = self.call("copy")
        self.assertEqual(result["timeout_seconds"], 60)
        self.assertTrue(result["terminal"])
        self.assertTrue(result["passed"])
        self.assertEqual(result["returncode"], 0)
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)
        self.assertEqual((self.output / "call.stderr").read_bytes(), b"fixture-stderr\n")

    def test_fork_execve_is_observed(self):
        result = self.call("fork-execve")
        self.assertEqual(result["execve"], 2)
        self.assertEqual(result["execveat"], 0)
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)

    def test_fork_execveat_is_observed(self):
        result = self.call("fork-execveat")
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["execve"], 1)
        self.assertEqual(result["execveat"], 1)
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)

    def test_known_nonzero_exit_is_retained(self):
        result = self.call("exit17")
        self.assertEqual(result["returncode"], 17)
        self.assertTrue(result["terminal"])
        self.assertEqual((self.output / "call.stdout").read_bytes(), b"")

    def test_successful_hosted_exec_is_refused(self):
        with self.assertRaisesRegex(ValueError, "hosted runtime"):
            self.call("hosted")
        self.assertFalse(json.loads((self.output / "call.json").read_bytes())["passed"])

    def test_failed_hosted_exec_attempt_is_refused(self):
        with self.assertRaisesRegex(ValueError, "hosted runtime"):
            self.call("fail-hosted")
        self.assertIn("ENOENT", (self.output / "call.exec.trace").read_text())

    def test_seccomp_syscall_cannot_hide_hosted_exec(self):
        with self.assertRaisesRegex(ValueError, "hosted runtime|syscall observation filter"):
            self.call("filter-syscall")
        self.assertFalse(json.loads((self.output / "call.json").read_bytes())["passed"])

    def test_prctl_seccomp_cannot_hide_hosted_exec(self):
        with self.assertRaisesRegex(ValueError, "hosted runtime|syscall observation filter"):
            self.call("filter-prctl")
        self.assertFalse(json.loads((self.output / "call.json").read_bytes())["passed"])

    def owned(self, action, inherited=False):
        args = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--owned",
                action, str(self.output), str(self.fixture)]
        if inherited:
            args = [str(self.fixture), "inherit-filter", *args]
        result = OWNER.run_owned(
            args, cwd=self.output,
            env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                 "PYTHONDONTWRITEBYTECODE": "1"},
            stdout_path=self.output / "owner-child.stdout",
            stderr_path=self.output / "owner-child.stderr",
            receipt_path=self.output / "owner.json",
            qualification_seconds=20, cleanup_seconds=3)
        self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED",
                         (result, (self.output / "owner-child.stderr").read_bytes()))
        self.assertTrue(result["cleanup"]["complete"])
        self.assertTrue(result["cleanup"]["observed_echild"])
        self.assertTrue(result["cleanup"]["leader_reaped"])
        self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
        return json.loads((self.output / "CONTROL.json").read_bytes())

    def test_inherited_seccomp_uses_complete_original_tracing(self):
        result = self.owned("inherited", inherited=True)
        self.assertEqual(result["trace_filter"], "original-ptrace")
        self.assertEqual(result["execveat"], 1)

    def test_timeout_preserves_failure_and_owner_reaps_detached_child(self):
        result = self.owned("timeout")
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["timeout_seconds"], 0.1)
        self.assertTrue(result["terminal"])
        self.assertFalse(result["passed"])

    def test_multithreaded_observer_keeps_original_tracer(self):
        ready, stop = threading.Event(), threading.Event()
        def waiting():
            ready.set()
            stop.wait()
        worker = threading.Thread(target=waiting)
        worker.start()
        try:
            self.assertTrue(ready.wait(2))
            result = self.call("copy")
        finally:
            stop.set()
            worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result["trace_filter"], "original-ptrace")
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)

    def test_unavailable_seccomp_status_keeps_original_tracer(self):
        actual = Path.read_text
        def read(path, *args, **kwargs):
            if str(path) == "/proc/thread-self/status":
                raise OSError("explicit unavailable status control")
            return actual(path, *args, **kwargs)
        with patch.object(Path, "read_text", read):
            result = self.call("copy")
        self.assertEqual(result["trace_filter"], "original-ptrace")
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)

    def test_missing_entry_cannot_claim_a_native_trace(self):
        with self.assertRaisesRegex(ValueError, "trace omitted its entry"):
            CAPTURE.capture(self.output, "call", [self.output / "missing-image"], native=True)
        result = json.loads((self.output / "call.json").read_bytes())
        self.assertTrue(result["terminal"])
        self.assertFalse(result["passed"])

    def test_non_native_capture_keeps_original_behavior(self):
        result = CAPTURE.capture(
            self.output, "call",
            [sys.executable, "-I", "-B", "-c",
             "import sys;sys.stdout.buffer.write(sys.stdin.buffer.read());sys.exit(7)"],
            input_path=self.input)
        self.assertEqual(result["returncode"], 7)
        self.assertEqual(result["timeout_seconds"], 60)
        self.assertNotIn("trace_filter", result)
        self.assertFalse((self.output / "call.exec.trace").exists())
        self.assertEqual((self.output / "call.stdout").read_bytes(), self.sample)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--owned":
        raise SystemExit(owned_child(*sys.argv[2:]))
    unittest.main()
