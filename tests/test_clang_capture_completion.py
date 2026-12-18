"""Linux completion notifications preserve the original capture ownership."""
from __future__ import annotations

import errno
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from hepta import clang_capture as capture


@unittest.skipUnless(sys.platform == "linux" and callable(getattr(os, "pidfd_open", None)),
                     "Linux pidfd completion notification required")
class CaptureCompletionTests(unittest.TestCase):
    def test_notification_does_not_reap_the_owned_leader(self):
        process = subprocess.Popen([sys.executable, "-I", "-c", "raise SystemExit(7)"],
                                   start_new_session=True)
        descriptor = None
        try:
            descriptor, waiter = capture._completion_notification(process, None)
            self.assertIsNotNone(descriptor)
            self.assertTrue(waiter.poll(3000))
            self.assertIsNone(process.returncode)
            observed = capture._posix_observe(process)
            self.assertEqual((observed.si_pid, observed.si_status), (process.pid, 7))
            self.assertTrue(capture._child_exited(process, None))
            self.assertIsNone(process.returncode)
        finally:
            capture._terminate(process)
            if descriptor is not None:
                os.close(descriptor)
        self.assertEqual(process.returncode, 7)

    def test_real_completion_never_waits_for_an_unconditional_sleep(self):
        with patch.object(capture.time, "sleep", side_effect=AssertionError("blind sleep")):
            result = capture.run_bounded([sys.executable, "-I", "-c", "print('complete')"], timeout=3)
        self.assertEqual((result.returncode, result.stdout), (0, "complete\n"))

    def test_denied_notification_keeps_portable_capture_and_status(self):
        with patch.object(capture.os, "pidfd_open", side_effect=OSError(errno.ENOSYS, "unavailable")):
            result = capture.run_bounded([sys.executable, "-I", "-c",
                                          "print('fallback'); raise SystemExit(9)"], timeout=3)
        self.assertEqual((result.returncode, result.stdout), (9, "fallback\n"))

    def test_notification_descriptors_close_after_success_and_refusal(self):
        original_open = os.pidfd_open
        descriptors = []
        def opened(pid, flags):
            descriptor = original_open(pid, flags)
            descriptors.append(descriptor)
            return descriptor
        commands = [([sys.executable, "-I", "-c", "print('ok')"], {}, None),
                    ([sys.executable, "-I", "-c", "import time; time.sleep(10)"],
                     {"timeout": .1}, "E_CAPTURE_TIMEOUT"),
                    ([sys.executable, "-I", "-c", "print('x' * 100000)"],
                     {"stdout_limit": 64}, "E_CAPTURE_OUTPUT_SIZE")]
        for command, options, code in commands:
            with self.subTest(code=code), patch.object(capture.os, "pidfd_open", side_effect=opened):
                if code is None:
                    self.assertEqual(capture.run_bounded(command, **options).returncode, 0)
                else:
                    with self.assertRaises(capture.CaptureRejected) as error:
                        capture.run_bounded(command, **options)
                    self.assertEqual(error.exception.code, code)
                self.assertTrue(descriptors)
                with self.assertRaises(OSError) as closed:
                    os.fstat(descriptors[-1])
                self.assertEqual(closed.exception.errno, errno.EBADF)

    def test_registration_failure_closes_the_descriptor_before_fallback(self):
        original_open = os.pidfd_open
        descriptors = []
        def opened(pid, flags):
            descriptor = original_open(pid, flags)
            descriptors.append(descriptor)
            return descriptor
        with patch.object(capture.os, "pidfd_open", side_effect=opened), \
             patch.object(capture.select, "poll", side_effect=OSError(errno.ENOSYS, "unavailable")):
            result = capture.run_bounded([sys.executable, "-I", "-c", "print('fallback')"], timeout=3)
        self.assertEqual((result.returncode, result.stdout), (0, "fallback\n"))
        self.assertTrue(descriptors)
        with self.assertRaises(OSError) as closed:
            os.fstat(descriptors[-1])
        self.assertEqual(closed.exception.errno, errno.EBADF)

    def test_registration_interruption_closes_descriptor_and_reaps_child(self):
        original_open, original_launch = os.pidfd_open, subprocess.Popen
        descriptors, processes = [], []
        def opened(pid, flags):
            descriptor = original_open(pid, flags)
            descriptors.append(descriptor)
            return descriptor
        def launched(*args, **kwargs):
            process = original_launch(*args, **kwargs)
            processes.append(process)
            return process
        with patch.object(capture.os, "pidfd_open", side_effect=opened), \
             patch.object(capture.subprocess, "Popen", side_effect=launched), \
             patch.object(capture.select, "poll", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                capture.run_bounded([sys.executable, "-I", "-c", "import time; time.sleep(10)"], timeout=3)
        self.assertEqual(len(processes), 1)
        self.assertIsNotNone(processes[0].returncode)
        self.assertTrue(descriptors)
        with self.assertRaises(OSError) as closed:
            os.fstat(descriptors[-1])
        self.assertEqual(closed.exception.errno, errno.EBADF)


if __name__ == "__main__":
    unittest.main()
