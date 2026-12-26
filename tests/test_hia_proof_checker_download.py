"""Real HTTP retry, private-file custody, wall-time and pin refusal controls."""
from contextlib import contextmanager, redirect_stderr
from hashlib import sha256
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import urllib.error

SOURCE = Path(__file__).resolve().parents[1] / "tools/install_hia_proof_checker.py"
SPEC = importlib.util.spec_from_file_location("hia_proof_checker_download_under_test", SOURCE)
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


@contextmanager
def http_server(actions):
    stopped = threading.Event()
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            action = actions[min(len(calls), len(actions) - 1)]
            calls.append(self.path)
            if action.get("mode") == "reset":
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
                return
            body = action.get("body", b"archive")
            self.send_response(action.get("status", 200))
            self.send_header("Content-Length", str(action.get("length", len(body))))
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                if action.get("mode") == "drip":
                    while not stopped.wait(.025):
                        self.wfile.write(b"x")
                        self.wfile.flush()
                else:
                    self.wfile.write(body)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            self.close_connection = True

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .025})
    thread.start()
    try:
        yield "http://127.0.0.1:%d/archive" % server.server_port, calls
    finally:
        stopped.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        if thread.is_alive():
            raise RuntimeError("test HTTP server did not stop")


class ProofCheckerDownloadTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "private-download"
        for name, value in (("DOWNLOAD_RETRY_DELAYS", (0, 0)), ("DOWNLOAD_WALL_SECONDS", 10)):
            control = patch.object(installer, name, value)
            control.start()
            self.addCleanup(control.stop)
        quiet = redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def lock(self, url, body, *, archive_pin=None):
        formal = self.root / "formal"
        formal.mkdir(exist_ok=True)
        (formal / "toolchain-lock.json").write_text(json.dumps({
            "url": url, "version": "test", "archive_sha256": archive_pin or sha256(body).hexdigest(),
            "lean_binary_sha256": "0" * 64}))
        (formal / "proof-dependencies.txt").write_text("")

    def test_each_transient_http_code_can_recover_with_exact_bytes(self):
        for code in (408, 429, 500, 502, 503, 504):
            with self.subTest(code=code), http_server([
                    {"status": code}, {"body": b"complete pinned archive"}]) as (url, calls):
                source = self.root / str(code)
                installer._download_archive(url, source)
                self.assertEqual(source.read_bytes(), b"complete pinned archive")
                self.assertEqual(len(calls), 2)

    def test_nontransient_http_errors_are_never_retried(self):
        for code in (400, 401, 403, 404, 501, 505):
            with self.subTest(code=code), http_server([{"status": code}]) as (url, calls):
                with self.assertRaisesRegex(RuntimeError, "download refused"):
                    installer._download_archive(url, self.source)
                self.assertEqual(len(calls), 1)
                self.assertFalse(self.source.exists())

    def test_partial_body_and_connection_reset_restart_without_appending(self):
        for first in ({"body": b"partial", "length": 100}, {"mode": "reset"}):
            with self.subTest(first=first), http_server([
                    first, {"body": b"complete"}]) as (url, calls):
                installer._download_archive(url, self.source)
                self.assertEqual(self.source.read_bytes(), b"complete")
                self.assertEqual(len(calls), 2)
                self.source.unlink()

    def test_attempt_cap_preserves_unrelated_files_and_removes_own_partial(self):
        sibling = self.root / "retained-evidence"
        sibling.write_bytes(b"original")
        with http_server([{"status": 503}]) as (url, calls):
            with self.assertRaisesRegex(RuntimeError, "after 3 attempts"):
                installer._download_archive(url, self.source)
            self.assertEqual(len(calls), 3)
        self.assertFalse(self.source.exists())
        self.assertEqual(sibling.read_bytes(), b"original")

    def test_slow_stream_hits_total_wall_limit_and_child_is_reaped(self):
        children = []
        actual_popen = subprocess.Popen
        def launch(*args, **kwargs):
            child = actual_popen(*args, **kwargs)
            children.append(child)
            return child
        with http_server([{"mode": "drip", "length": 4096}]) as (url, calls), \
                patch.object(installer, "DOWNLOAD_WALL_SECONDS", .6), \
                patch.object(installer.subprocess, "Popen", side_effect=launch):
            started = time.monotonic()
            with self.assertRaisesRegex(TimeoutError, "total download wall"):
                installer._download_archive(url, self.source)
            self.assertLess(time.monotonic() - started, 3)
            self.assertEqual(len(calls), 1)
        self.assertEqual(len(children), 1)
        self.assertIsNotNone(children[0].poll())
        with self.assertRaises(ChildProcessError):
            os.waitpid(children[0].pid, os.WNOHANG)
        self.assertFalse(self.source.exists())

    def test_oversized_response_is_rejected_without_retry(self):
        with http_server([{"length": installer.MAX_ARCHIVE_BYTES + 1}]) as (url, calls):
            with self.assertRaisesRegex(ValueError, "byte budget"):
                installer._download_archive(url, self.source)
            self.assertEqual(len(calls), 1)
        self.assertFalse(self.source.exists())

    def test_stream_counter_and_original_socket_timeout_are_preserved(self):
        response = io.BytesIO(b"oversized")
        response.headers = {}
        fd = os.open(self.source, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with patch.object(installer, "MAX_ARCHIVE_BYTES", 4), \
                patch.object(installer.urllib.request, "urlopen", return_value=response) as open_url:
            with self.assertRaisesRegex(ValueError, "byte budget"):
                installer._download_once("https://download.invalid/archive", fd)
            open_url.assert_called_once_with("https://download.invalid/archive", timeout=30)
        self.assertEqual(self.source.read_bytes(), b"")

    def test_success_observed_after_parent_deadline_is_not_accepted(self):
        actual_communicate = subprocess.Popen.communicate
        # Real startup/HTTP/exit use the existing fixture's bounded 10-second
        # synchronization window. Only the installer's parent clock is controlled;
        # subprocess and the HTTP server retain their real monotonic clocks.
        synchronization_timeout = installer.DOWNLOAD_WALL_SECONDS
        logical_now = [0.0]
        parent_clock = SimpleNamespace(monotonic=lambda: logical_now[0], sleep=time.sleep)
        children = []
        completed = []

        def delayed_observation(child, *args, **kwargs):
            children.append(child)
            self.assertEqual(args, ())
            self.assertEqual(kwargs, {"timeout": .4})
            stdout, stderr = actual_communicate(child, timeout=synchronization_timeout)
            self.assertEqual(child.returncode, 0)
            self.assertEqual(json.loads(stdout), {"ok": True})
            self.assertEqual(stderr, b"")
            self.assertEqual(len(calls), 1)
            self.assertEqual(self.source.read_bytes(), b"archive")
            completed.append((stdout, stderr))
            # The real child has succeeded. The parent now first observes that
            # success at .5, beyond its unchanged .4 deadline; no wall sleep races.
            logical_now[0] = .5
            return stdout, stderr

        with http_server([{}]) as (url, calls), \
                patch.object(installer, "DOWNLOAD_WALL_SECONDS", .4), \
                patch.object(installer, "time", parent_clock), \
                patch.object(subprocess.Popen, "communicate", delayed_observation):
            with self.assertRaisesRegex(TimeoutError, "total download wall"):
                installer._download_archive(url, self.source)
            self.assertEqual(len(calls), 1)
            self.assertEqual(len(completed), 1)
        self.assertEqual(len(children), 1)
        self.assertEqual(children[0].poll(), 0)
        self.assertTrue(children[0].stdout.closed)
        self.assertTrue(children[0].stderr.closed)
        with self.assertRaises(ChildProcessError):
            os.waitpid(children[0].pid, os.WNOHANG)
        self.assertFalse(self.source.exists())

    def test_only_connection_failures_and_timeouts_are_transient(self):
        for error in (TimeoutError("slow"), ConnectionResetError("reset"),
                      http.client.IncompleteRead(b"partial", 20)):
            self.assertTrue(installer._transient_download_error(error))
            self.assertTrue(installer._transient_download_error(urllib.error.URLError(error)))
        for error in (ValueError("pin mismatch"), ssl.SSLCertVerificationError("untrusted"),
                      ssl.SSLError("TLS protocol"), OSError("disk failure")):
            self.assertFalse(installer._transient_download_error(error))
            self.assertFalse(installer._transient_download_error(urllib.error.URLError(error)))

    def test_existing_path_is_never_removed_or_submitted(self):
        self.source.write_bytes(b"not this attempt")
        with http_server([{}]) as (url, calls):
            with self.assertRaises(FileExistsError):
                installer._download_archive(url, self.source)
            self.assertEqual(calls, [])
        self.assertEqual(self.source.read_bytes(), b"not this attempt")

    def test_replaced_partial_path_is_not_deleted(self):
        self.source.write_bytes(b"owned")
        first = self.source.stat()
        self.source.rename(self.root / "old-owned")
        self.source.write_bytes(b"other inode")
        with self.assertRaisesRegex(RuntimeError, "refusing to remove"):
            installer._discard_download_attempt(self.source, (first.st_dev, first.st_ino))
        self.assertEqual(self.source.read_bytes(), b"other inode")

    def test_archive_pin_mismatch_never_retries_or_reaches_tar(self):
        body = b"wrong complete archive"
        destination = self.root / "installation"
        with http_server([{"body": body}]) as (url, calls):
            self.lock(url, body, archive_pin="0" * 64)
            with patch.object(installer, "ROOT", self.root), \
                    patch.object(installer.subprocess, "check_output") as tar:
                with self.assertRaisesRegex(ValueError, "archive SHA-256"):
                    installer.install(destination)
                tar.assert_not_called()
            self.assertEqual(len(calls), 1)
        self.assertFalse(destination.exists())

    def test_tar_refusal_never_retries_a_complete_download(self):
        body = b"complete authenticated bytes"
        destination = self.root / "installation"
        with http_server([{"body": body}]) as (url, calls):
            self.lock(url, body)
            with patch.object(installer, "ROOT", self.root), \
                    patch.object(installer.subprocess, "check_output",
                                 side_effect=subprocess.CalledProcessError(2, ["tar"])) as tar:
                with self.assertRaises(subprocess.CalledProcessError):
                    installer.install(destination)
                self.assertEqual(tar.call_count, 1)
            self.assertEqual(len(calls), 1)
        self.assertFalse(destination.exists())

    def test_executable_pin_mismatch_never_retries_download_or_tar(self):
        body = b"complete authenticated bytes"
        destination = self.root / "installation"
        member = "lean-test-linux/bin/lean"
        def unpack(argv, **kwargs):
            binary = destination / member
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"wrong executable")
            return subprocess.CompletedProcess(argv, 0)
        with http_server([{"body": body}]) as (url, calls):
            self.lock(url, body)
            with patch.object(installer, "ROOT", self.root), \
                    patch.object(installer.subprocess, "check_output", return_value=member + "\n") as listing, \
                    patch.object(installer.subprocess, "run", side_effect=unpack) as tar:
                with self.assertRaisesRegex(ValueError, "executable differs"):
                    installer.install(destination)
                self.assertEqual(listing.call_count, 1)
                self.assertEqual(tar.call_count, 1)
            self.assertEqual(len(calls), 1)
        self.assertFalse(destination.exists())

    def test_archive_input_stays_offline_and_keeps_its_original_refusals(self):
        original = self.root / "supplied-archive"
        original.write_bytes(b"12345")
        symlink = self.root / "linked-archive"
        symlink.symlink_to(original)
        self.lock("https://download.invalid/archive", b"12345", archive_pin="0" * 64)
        with patch.object(installer, "ROOT", self.root), \
                patch.object(installer, "_download_archive") as network:
            with self.assertRaisesRegex(ValueError, "archive SHA-256"):
                installer.install(self.root / "bad-pin", archive=original)
            with self.assertRaises(OSError):
                installer.install(self.root / "bad-symlink", archive=symlink)
            with patch.object(installer, "MAX_ARCHIVE_BYTES", 4):
                with self.assertRaisesRegex(ValueError, "bounded regular"):
                    installer.install(self.root / "bad-size", archive=original)
            network.assert_not_called()
        self.assertEqual(original.read_bytes(), b"12345")
        self.assertTrue(symlink.is_symlink())
        for name in ("bad-pin", "bad-symlink", "bad-size"):
            self.assertFalse((self.root / name).exists())


if __name__ == "__main__":
    unittest.main()
