#!/usr/bin/env python3
"""Actual local guard processes; the USB command is an isolated test double."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

SOURCE = Path(__file__).with_name("qualify_hia_android_wifi_recovery.py")
spec = importlib.util.spec_from_file_location("wifi_observer", SOURCE)
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)
FAKE_SERIAL = "ISOLATED_TEST_USB_DEVICE"


class RestorationGuardTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-wifi-guard-control-")
        self.root = Path(self.temporary.name)
        self.children = []
        self.fake_adb = self.root / "fake-adb"
        self.commands = self.root / "fake-commands.jsonl"
        self.fake_adb.write_text(
            "#!" + sys.executable + "\n"
            "import sys,json\n"
            "from pathlib import Path\n"
            "args=sys.argv[1:]\n"
            "p=Path(" + repr(str(self.commands)) + ")\n"
            "with p.open('a') as f:f.write(json.dumps(args)+'\\n')\n"
            "if args==['devices','-l']:\n"
            " print('List of devices attached\\n" + FAKE_SERIAL + " device usb:test product:test model:test')\n"
            "elif args==['-s','" + FAKE_SERIAL + "','shell','svc','wifi','enable']:\n"
            " Path(" + repr(str(self.root / "fake-wifi-on")) + ").write_text('1')\n"
            "elif args==['-s','" + FAKE_SERIAL + "','shell','settings','get','global','wifi_on']:\n"
            " print(Path(" + repr(str(self.root / "fake-wifi-on")) + ").read_text())\n"
            "else:\n"
            " raise SystemExit(8)\n"
        )
        self.fake_adb.chmod(0o700)

    def tearDown(self):
        for process in self.children:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
            process.communicate(timeout=3)
        self.temporary.cleanup()

    def owner(self):
        process = subprocess.Popen([sys.executable, "-I", "-B", "-c", "import time; time.sleep(30)"],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=True)
        self.children.append(process)
        return process

    def start_guard(self, parent, expected=None):
        control = {
            "original_serial_sha256": expected or hashlib.sha256(FAKE_SERIAL.encode()).hexdigest(),
            "guard_deadline_monotonic_ns": time.monotonic_ns() + 60_000_000_000,
            "parent_pid": parent.pid, "parent_start_ticks": observer.process_start_ticks(parent.pid),
            "armed": False, "finished": False,
        }
        path = self.root / "guard-control.json"
        observer.replace_control(path, control)
        code = (
            "import importlib.util,sys\n"
            "from pathlib import Path\n"
            "spec=importlib.util.spec_from_file_location('guard_source',sys.argv[1])\n"
            "module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)\n"
            "module.ADB=sys.argv[2]\n"
            "raise SystemExit(module.guard_main(Path(sys.argv[3])))\n"
        )
        process = subprocess.Popen([sys.executable, "-I", "-B", "-c", code, str(SOURCE),
                                    str(self.fake_adb), str(path)], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        self.children.append(process)
        deadline = time.monotonic() + 5
        while not (self.root / "guard-ready.json").is_file():
            self.assertIsNone(process.poll(), "guard exited before durable READY")
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.01)
        ready = json.loads((self.root / "guard-ready.json").read_bytes())
        self.assertEqual(ready["pid"], process.pid)
        self.assertEqual(ready["parent_start_ticks"], control["parent_start_ticks"])
        self.assertEqual(ready["guard_deadline_monotonic_ns"], control["guard_deadline_monotonic_ns"])
        return process, path, control

    def result(self, process, expected_status, expected_code):
        stdout, stderr = process.communicate(timeout=5)
        self.assertEqual((stdout, stderr), (b"", b""))
        self.assertEqual(process.returncode, expected_code)
        report = json.loads((self.root / "guard-result.json").read_bytes())
        self.assertEqual(report["status"], expected_status)
        self.assertLessEqual(report["wall_ns"], 60_000_000_000)
        return report

    def test_ready_and_disarm_never_calls_usb(self):
        parent = self.owner()
        process, path, control = self.start_guard(parent)
        self.assertFalse(self.commands.exists())
        control.update(armed=False, finished=True)
        observer.replace_control(path, control)
        self.result(process, "DISARMED_AFTER_PARENT_RESTORATION", 0)
        self.assertFalse(self.commands.exists())

    def test_actual_owner_death_restores_selected_test_device_before_deadline(self):
        parent = self.owner()
        process, path, control = self.start_guard(parent)
        control["armed"] = True
        observer.replace_control(path, control)
        os.killpg(parent.pid, signal.SIGKILL)
        parent.communicate(timeout=3)
        report = self.result(process, "RESTORED_BY_INDEPENDENT_GUARD", 0)
        self.assertEqual((self.root / "fake-wifi-on").read_text(), "1")
        calls = [json.loads(line) for line in self.commands.read_text().splitlines()]
        self.assertEqual(calls, [
            ["devices", "-l"],
            ["-s", FAKE_SERIAL, "shell", "svc", "wifi", "enable"],
            ["-s", FAKE_SERIAL, "shell", "settings", "get", "global", "wifi_on"],
        ])
        self.assertEqual(len(report["commands"]), 2)
        self.assertLess(report["wall_ns"], 5_000_000_000)

    def test_wrong_usb_identity_cannot_change_any_radio(self):
        parent = self.owner()
        process, path, control = self.start_guard(parent, "0" * 64)
        control["armed"] = True
        observer.replace_control(path, control)
        os.killpg(parent.pid, signal.SIGKILL)
        parent.communicate(timeout=3)
        report = self.result(process, "HOLD", 1)
        self.assertIn("exact original authorized USB device", report["error"])
        self.assertFalse((self.root / "fake-wifi-on").exists())
        self.assertEqual([json.loads(line) for line in self.commands.read_text().splitlines()],
                         [["devices", "-l"]])


if __name__ == "__main__":
    unittest.main()
