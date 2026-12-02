#!/usr/bin/env python3
"""Transport controls using complete executable/data bytes and actual owners."""
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("transport", Path(__file__).with_name("pack_hia_verified_evidence.py"))
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)

class TransportControls(unittest.TestCase):
    def test_complete_tree_modes_hidden_files_and_empty_directories_roundtrip(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary); source=base/"source"; source.mkdir()
            tree=source/"evidence"; tree.mkdir(mode=0o750)
            (tree/"empty").mkdir(mode=0o710)
            (tree/"empty").chmod(0o710)
            (tree/".hidden").write_bytes(bytes(range(256))*400)
            (tree/"program").write_bytes(b"\x7fELF\0\xff"+os.urandom(10000))
            (tree/"program").chmod(0o500)
            out=base/"output"; out.mkdir(mode=0o700)
            before,_,_,_=transport.inventory(source,("evidence","missing"),read_bytes=True)
            result=transport.pack(source,out,("evidence","missing"))
            self.assertTrue(result["complete"])
            self.assertEqual(result["missing_roots"],["missing"])
            self.assertFalse(result["qualification_granted"])
            self.assertEqual(json.loads((out/"original-members.json").read_bytes()),before)
            self.assertEqual(result["readback"]["entries"],4)
            self.assertEqual(before["evidence/program"]["mode"],0o500)
            self.assertEqual(before["evidence/empty"]["mode"],0o710)

    def test_symlink_fifo_and_unsafe_names_are_refused(self):
        for kind in ("symlink","fifo"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary); (root/"outside").write_bytes(b"outside")
                if kind=="symlink": (root/"evidence").symlink_to(root/"outside")
                else: os.mkfifo(root/"evidence")
                with self.assertRaises(ValueError):
                    transport.inventory(root,("evidence",),read_bytes=True)
        for name in ("../escape","/absolute","a//b","a/./b",""):
            with self.subTest(name=name), self.assertRaises(ValueError):
                transport.relative(name)

    def test_mutated_complete_member_and_missing_domain_are_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary); source=base/"source"; source.mkdir()
            (source/"evidence").write_bytes(b"complete original bytes")
            out=base/"out"; out.mkdir()
            result=transport.pack(source,out,("evidence",))
            expected=json.loads((out/"original-members.json").read_bytes())
            changed=json.loads(json.dumps(expected))
            changed["evidence"]["sha256"]="0"*64
            with self.assertRaises(ValueError):
                transport.read_archive(out/result["archive"]["path"],changed,base/"wrong-bytes.stderr")
            with self.assertRaises(ValueError):
                transport.read_archive(out/result["archive"]["path"],{},base/"extra-member.stderr")

    def test_real_owner_deadline_and_failed_child_are_not_success(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary); timeout=root/"timeout"; timeout.mkdir()
            started=time.monotonic()
            result=transport.own([sys.executable,"-c","import time; time.sleep(30)"],timeout,seconds=0.05)
            self.assertTrue(result["timed_out"])
            self.assertFalse(result["complete"])
            self.assertLess(time.monotonic()-started,3)
            failed=root/"failed"; failed.mkdir()
            result=transport.own([sys.executable,"-c","raise SystemExit(7)"],failed)
            self.assertEqual(result["child_exit"],7)
            self.assertFalse(result["complete"])


    def test_successful_child_observed_after_deadline_cannot_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            original_waitid=os.waitid
            def delayed_observation(*args):
                time.sleep(0.08)
                return original_waitid(*args)
            with mock.patch.object(transport.os,"waitid",side_effect=delayed_observation):
                result=transport.own([sys.executable,"-c","pass"],root,seconds=0.03)
            self.assertEqual(result["child_exit"],0)
            self.assertFalse(result["timed_out"])
            self.assertGreater(result["work_seconds"],result["work_budget_seconds"])
            self.assertFalse(result["complete"])

if __name__=="__main__":
    unittest.main(verbosity=2)
