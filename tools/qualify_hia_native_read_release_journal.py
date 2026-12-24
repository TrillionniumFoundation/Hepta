"""Finite native controls for the installed Worker release ledger.

This runner executes the supplied, explicitly pinned HIA machine image. It has
no policy oracle fallback and no skipped cases. Synthetic subjects exercise
the ledger protocol; they do not qualify a real Worker selection or authorize
deletion. Process-crash controls stop actual children at actual journal writes.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import signal
import select
import struct
import sys
import tempfile
import threading
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.run_hia_unittest_gate import complete_result
from hepta import hia_installed_release_ledger_protocol as p
from hepta.hia_installed_release_ledger_native import (
    NativeInstalledReleaseLedger, LedgerRefusal,
)
from hepta.hia_installed_release_journal import (
    LedgerCustodyError,
    LedgerCommitUnknown, LedgerRecoveryRequired,
)

from hepta.hia_native_read_release_journal import NativeReadReleaseJournal

POLICY = None
OUTPUT = None
SUBJECT = (ROOT/"tests/fixtures/native_read_subject_v2_source_fixture.json").read_bytes()
if sha256(SUBJECT).hexdigest() != "15642a47a96737ca6644764750a64f57e84e0e10a62d0ce73c68290d53be482a":
    raise ValueError("exact deidentified native identity source fixture required")
_subject = json.loads(SUBJECT)
COLLECTION = bytes.fromhex(_subject["collection"]["sha256"])
INVENTORY = bytes.fromhex(_subject["installation"]["inventory_sha256"])
SUBJECT_DIGEST = sha256(SUBJECT).digest()
AUTHORITY = "33"*32
OBSERVATIONS = []

def word(raw, offset):
    return struct.unpack_from("<Q",raw,offset)[0]

def edit_word(raw, offset, value):
    changed=bytearray(raw)
    struct.pack_into("<Q",changed,offset,value)
    return bytes(changed)

def wait_original_child(pid, expected):
    deadline=time.monotonic()+15
    while True:
        child,status=os.waitpid(pid,os.WNOHANG)
        if child:
            actual=os.waitstatus_to_exitcode(status)
            OBSERVATIONS.append({"child_pid":pid,"expected_exit":expected,
                                 "actual_exit":actual,"original_child_reaped":True})
            if actual!=expected:
                raise AssertionError(("original child exit",pid,actual,expected))
            return
        if time.monotonic()>=deadline:
            os.kill(pid,signal.SIGKILL)
            os.waitpid(pid,0)
            raise AssertionError(("original child exceeded unchanged 15 s limit",pid))
        time.sleep(0.005)

class NativeReadJournalControls(unittest.TestCase):
    def setUp(self):
        self.root=Path(tempfile.mkdtemp(prefix=self._testMethodName+"-",dir=OUTPUT))

    def initial(self):
        return POLICY.transition(p.request(
            p.INITIALIZE,0,SUBJECT_DIGEST,
            lease=COLLECTION,body=INVENTORY,
            job=bytes.fromhex(AUTHORITY)),b"")

    def step(self,state,event,**fields):
        return POLICY.transition(p.request(event,word(state,16),SUBJECT_DIGEST,**fields),state)

    def refusal(self,state,event,code,**fields):
        with self.assertRaises(LedgerRefusal) as caught:
            self.step(state,event,**fields)
        self.assertEqual(caught.exception.code,code)

    def journal(self,name="journal",*,create=True,cls=NativeReadReleaseJournal):
        return cls(self.root/name,SUBJECT,AUTHORITY,POLICY,create=create)

    def test_initialization_binds_four_original_identities(self):
        state=self.initial()
        self.assertEqual(len(state),320)
        self.assertEqual(struct.unpack_from("<8Q",state),
                         (p.STATE_MAGIC,1,1,p.ACTIVE,0,1,0,0))
        self.assertEqual(state[64:192],SUBJECT_DIGEST+COLLECTION+
                         INVENTORY+bytes.fromhex(AUTHORITY))
        self.assertEqual(state[192:],bytes(128))
        self.assertEqual(self.step(state,p.OBSERVE),state)
        self.refusal(state,p.INITIALIZE,p.INVALID)

    def test_sorted_acquisition_and_exact_original_identity(self):
        state=self.initial()
        for identifier in (b"\x03"*32,b"\x01"*32,b"\x02"*32):
            state=self.step(state,p.ACQUIRE,lease=identifier,body=b"b"*32)
        rows=p.snapshot(state)["leases"]
        self.assertEqual([row["lease"] for row in rows],[("01"*32),("02"*32),("03"*32)])
        again=self.step(state,p.ACQUIRE,lease=b"\x02"*32,body=b"b"*32)
        self.assertEqual(again,state)
        self.refusal(state,p.ACQUIRE,p.CONFLICT,lease=b"\x02"*32,body=b"x"*32)
        stale=p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=b"z"*32,body=b"b"*32)
        with self.assertRaises(LedgerRefusal) as caught:
            POLICY.transition(stale,state)
        self.assertEqual(caught.exception.code,p.CONFLICT)

    def test_bound_unknown_retains_the_original_job(self):
        state=self.step(self.initial(),p.ACQUIRE,lease=b"l"*32,body=b"b"*32)
        state=self.step(state,p.BIND,lease=b"l"*32,body=b"b"*32,job=b"j"*32)
        self.assertEqual(self.step(state,p.BIND,lease=b"l"*32,body=b"b"*32,job=b"j"*32),state)
        self.refusal(state,p.BIND,p.CONFLICT,lease=b"l"*32,body=b"b"*32,job=b"k"*32)
        state=self.step(state,p.UNKNOWN,lease=b"l"*32,body=b"b"*32,job=b"j"*32)
        self.assertEqual(p.snapshot(state)["leases"][0]["state"],p.FENCED)
        self.refusal(state,p.BIND,p.BUSY,lease=b"l"*32,body=b"b"*32,job=b"j"*32)
        self.refusal(state,p.NO_EFFECT,p.INVALID,lease=b"l"*32,body=b"b"*32,receipt=b"r"*32,flags=7)
        self.refusal(state,p.RELEASE,p.INVALID,lease=b"l"*32,body=b"b"*32,
                     job=b"k"*32,receipt=b"r"*32,flags=7)
        self.refusal(state,p.RELEASE,p.INVALID,lease=b"l"*32,body=b"b"*32,
                     job=b"j"*32,receipt=b"r"*32,flags=3)
        state=self.step(state,p.RELEASE,lease=b"l"*32,body=b"b"*32,job=b"j"*32,receipt=b"r"*32,flags=7)
        self.assertEqual(p.snapshot(state)["leases"][0]["state"],p.RELEASED)
        self.assertEqual(self.step(state,p.RELEASE,lease=b"l"*32,body=b"b"*32,
                                  job=b"j"*32,receipt=b"r"*32,flags=7),state)
        self.refusal(state,p.RELEASE,p.CONFLICT,lease=b"l"*32,body=b"b"*32,
                     job=b"j"*32,receipt=b"s"*32,flags=7)

    def test_unlaunched_receipt_cannot_replace_a_launched_job(self):
        state=self.step(self.initial(),p.ACQUIRE,lease=b"l"*32,body=b"b"*32)
        state=self.step(state,p.UNKNOWN,lease=b"l"*32,body=b"b"*32)
        self.refusal(state,p.BIND,p.BUSY,lease=b"l"*32,body=b"b"*32,job=b"j"*32)
        self.refusal(state,p.NO_EFFECT,p.INVALID,lease=b"l"*32,body=b"b"*32,receipt=b"r"*32,flags=1)
        state=self.step(state,p.NO_EFFECT,lease=b"l"*32,body=b"b"*32,receipt=b"r"*32,flags=7)
        self.assertEqual(p.snapshot(state)["leases"][0]["state"],p.UNLAUNCHED)
        self.assertEqual(self.step(state,p.NO_EFFECT,lease=b"l"*32,body=b"b"*32,receipt=b"r"*32,flags=7),state)
        self.refusal(state,p.BIND,p.BUSY,lease=b"l"*32,body=b"b"*32,job=b"j"*32)

    def test_retirement_requires_references_and_every_lease_to_clear(self):
        state=self.step(self.initial(),p.ACQUIRE,lease=b"l"*32,body=b"b"*32)
        state=self.step(state,p.RETIRE,receipt=b"t"*32)
        self.refusal(state,p.ACQUIRE,p.BUSY,lease=b"m"*32,body=b"b"*32)
        self.refusal(state,p.RECLAIM,p.BUSY,receipt=b"g"*32,flags=7)
        state=self.step(state,p.REFERENCES,receipt=b"v"*32,flags=2)
        self.refusal(state,p.RECLAIM,p.BUSY,receipt=b"g"*32,flags=7)
        state=self.step(state,p.REFERENCES,receipt=b"v"*32,flags=0)
        self.refusal(state,p.RECLAIM,p.BUSY,receipt=b"g"*32,flags=7)
        state=self.step(state,p.UNKNOWN,lease=b"l"*32,body=b"b"*32)
        self.refusal(state,p.RECLAIM,p.BUSY,receipt=b"g"*32,flags=7)
        state=self.step(state,p.NO_EFFECT,lease=b"l"*32,body=b"b"*32,receipt=b"r"*32,flags=7)
        self.refusal(state,p.RECLAIM,p.INVALID,receipt=b"g"*32,flags=3)
        state=self.step(state,p.RECLAIM,receipt=b"g"*32,flags=7)
        self.assertEqual(word(state,24),p.RECLAIMING)
        self.refusal(state,p.REFERENCES,p.BUSY,receipt=b"v"*32,flags=1)
        self.refusal(state,p.ABSENT,p.INVALID,receipt=b"a"*32,flags=1)
        state=self.step(state,p.ABSENT,receipt=b"a"*32,flags=3)
        self.assertEqual(word(state,24),p.CONFIRMED_ABSENT)
        self.assertEqual(self.step(state,p.ABSENT,receipt=b"a"*32,flags=3),state)
        self.assertEqual(self.step(state,p.ACQUIRE,lease=b"l"*32,body=b"b"*32),state)

    def test_malformed_frames_and_state_are_refused(self):
        initial=self.initial()
        good=p.request(p.OBSERVE,1,SUBJECT_DIGEST)
        variants=[edit_word(good,0,0),edit_word(good,8,2),edit_word(good,16,11),
                  edit_word(good,200,1),good[:32]+bytes(32)+good[64:],
                  good[:32]+b"x"*32+good[64:]]
        for request in variants:
            with self.subTest(request_sha256=sha256(request).hexdigest()):
                with self.assertRaises(LedgerRefusal):
                    POLICY.transition(request,initial)
        for offset,value in ((0,0),(8,2),(16,0),(24,0),(24,5),(32,1),
                             (40,2),(48,2),(56,1)):
            with self.subTest(offset=offset,value=value):
                with self.assertRaises(LedgerRefusal):
                    POLICY.transition(good,edit_word(initial,offset,value))
        for offset in (64,96,128,160):
            corrupted=initial[:offset]+bytes(32)+initial[offset+32:]
            with self.assertRaises(LedgerRefusal):
                POLICY.transition(good,corrupted)
        for length in (0,1,8,319,321):
            with self.assertRaises(LedgerRefusal):
                POLICY.transition(good,initial[:length] if length<320 else initial+b"x")
        for event in (bytearray(good),good[:-1],good+b"x"):
            with self.assertRaises(ValueError):
                POLICY.transition(event,initial)

    def test_maximum_capacity_retains_ids_without_eviction(self):
        state=edit_word(self.initial(),32,p.MAX_LEASES)
        row_body=b"b"*32+bytes(64)+struct.pack("<QQ",p.RESERVED,0)
        state+=b"".join(number.to_bytes(32,"big")+row_body for number in range(1,p.MAX_LEASES+1))
        self.assertEqual(len(state),p.MAX_STATE_BYTES)
        self.assertEqual(self.step(state,p.OBSERVE),state)
        self.refusal(state,p.ACQUIRE,p.CAPACITY,lease=b"\xff"*32,body=b"b"*32)
        self.assertEqual(self.step(state,p.ACQUIRE,lease=(123).to_bytes(32,"big"),body=b"b"*32),state)
        bad=bytearray(state)
        bad[p.HEADER_BYTES+p.ROW_BYTES:p.HEADER_BYTES+p.ROW_BYTES+32]=bad[p.HEADER_BYTES:p.HEADER_BYTES+32]
        with self.assertRaises(LedgerRefusal):
            self.step(bytes(bad),p.OBSERVE)

    def test_sequence_does_not_wrap(self):
        state=edit_word(self.initial(),16,p.MAX_SEQUENCE)
        self.assertEqual(self.step(state,p.OBSERVE),state)
        self.refusal(state,p.ACQUIRE,p.CONFLICT,lease=b"l"*32,body=b"b"*32)
        self.refusal(state,p.RETIRE,p.CONFLICT,receipt=b"t"*32)

    def test_journal_reopen_preserves_full_original_bytes(self):
        with self.journal() as journal:
            state=journal.observe()["state"]
            receipt=journal.apply(p.request(p.ACQUIRE,word(state,16),SUBJECT_DIGEST,lease=b"l"*32,body=b"b"*32))
            self.assertTrue(receipt.changed)
            self.assertFalse(receipt.process_launch_authorized)
            self.assertFalse(receipt.installed_release_deletion_authorized)
            original=journal.observe()["state"]
        with self.journal(create=False) as reopened:
            self.assertEqual(reopened.observe()["state"],original)
            observed=reopened.recover()
            self.assertFalse(observed.changed)
            self.assertEqual(observed.sha256,sha256(original).hexdigest())
        changed=json.loads(SUBJECT)
        changed["evidence"]["ordinary_read"]["report"]["path"] += "-changed"
        changed=(json.dumps(changed,sort_keys=True,separators=(",",":"))+"\n").encode()
        from hepta.hia_native_read_release_subject import validate_subject
        validate_subject(changed)
        with self.assertRaises(LedgerCustodyError):
            NativeReadReleaseJournal(self.root/"journal",changed,AUTHORITY,POLICY)

    def test_same_object_threads_have_one_sequence_winner(self):
        with self.journal() as journal:
            gate=threading.Barrier(2)
            def candidate(number):
                gate.wait(timeout=5)
                try:
                    journal.apply(p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=bytes([number])*32,body=b"b"*32))
                    return "committed"
                except LedgerRefusal as error:
                    self.assertEqual(error.code,p.CONFLICT)
                    return "stale"
            with ThreadPoolExecutor(max_workers=2) as workers:
                futures=[workers.submit(candidate,index) for index in (1,2)]
                statuses=[future.result(timeout=15) for future in futures]
            self.assertEqual(sorted(statuses),["committed","stale"])
            state=journal.observe()["state"]
            self.assertEqual(word(state,16),2)
            self.assertEqual(word(state,32),1)

    def test_independent_processes_have_one_sequence_winner(self):
        with self.journal():
            pass
        children=[]
        releases=[]
        for number in (1,2):
            read_end,write_end=os.pipe()
            pid=os.fork()
            if pid==0:
                os.close(write_end)
                try:
                    if os.read(read_end,1)!=b"g":
                        os._exit(90)
                    with self.journal(create=False) as journal:
                        journal.apply(p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=bytes([number])*32,body=b"b"*32))
                    os._exit(0)
                except LedgerRefusal as error:
                    os._exit(73 if error.code==p.CONFLICT else 91)
                except BaseException:
                    traceback.print_exc()
                    os._exit(92)
            os.close(read_end)
            children.append(pid)
            releases.append(write_end)
        for write_end in releases:
            os.write(write_end,b"g")
            os.close(write_end)
        statuses=[]
        for pid in children:
            deadline=time.monotonic()+15
            while True:
                child,status=os.waitpid(pid,os.WNOHANG)
                if child:
                    statuses.append(os.waitstatus_to_exitcode(status))
                    OBSERVATIONS.append({"child_pid":pid,"actual_exit":statuses[-1],"original_child_reaped":True})
                    break
                if time.monotonic()>=deadline:
                    os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
                    self.fail("original concurrent child exceeded 15 s")
                time.sleep(0.005)
        self.assertEqual(sorted(statuses),[0,73])
        with self.journal(create=False) as journal:
            self.assertEqual(word(journal.observe()["state"],32),1)

    def test_real_process_crashes_at_four_durable_boundaries(self):
        for stage in ("intent_durable","next_durable","state_durable","intent_removed"):
            with self.subTest(stage=stage):
                name=stage
                with self.journal(name) as journal:
                    state=journal.observe()["state"]
                    journal.apply(p.request(p.ACQUIRE,word(state,16),SUBJECT_DIGEST,lease=b"l"*32,body=b"b"*32))
                    state=journal.observe()["state"]
                    journal.apply(p.request(p.BIND,word(state,16),SUBJECT_DIGEST,lease=b"l"*32,body=b"b"*32,job=b"j"*32))
                    original=journal.observe()["state"]
                class StopAtDurableBoundary(NativeReadReleaseJournal):
                    def _after_io(self,observed):
                        if observed==stage:
                            os._exit(79)
                pid=os.fork()
                if pid==0:
                    try:
                        with self.journal(name,create=False,cls=StopAtDurableBoundary) as journal:
                            journal.apply(p.request(p.UNKNOWN,word(original,16),SUBJECT_DIGEST,
                                                    lease=b"l"*32,body=b"b"*32,job=b"j"*32))
                    except BaseException:
                        traceback.print_exc()
                        os._exit(93)
                    os._exit(94)
                wait_original_child(pid,79)
                with self.journal(name,create=False) as journal:
                    before=journal.observe()
                    if stage!="intent_removed":
                        self.assertIsNotNone(before["intent"])
                        with self.assertRaises(LedgerRecoveryRequired):
                            journal.apply(p.request(p.ACQUIRE,4,SUBJECT_DIGEST,lease=b"m"*32,body=b"b"*32))
                    recovered=journal.recover()
                    self.assertFalse(recovered.process_launch_authorized)
                    self.assertFalse(recovered.installed_release_deletion_authorized)
                    after=journal.observe()
                    self.assertIsNone(after["intent"])
                    row=p.snapshot(after["state"])["leases"][0]
                    self.assertEqual((row["state"],row["job"],row["body"]),
                                     (p.FENCED,(b"j"*32).hex(),(b"b"*32).hex()))
                    with self.assertRaises(LedgerRefusal):
                        journal.apply(p.request(p.BIND,word(after["state"],16),SUBJECT_DIGEST,
                                                lease=b"l"*32,body=b"b"*32,job=b"k"*32))
                    self.assertFalse(journal.recover().changed)
                OBSERVATIONS.append({"crash_stage":stage,"original_job_retained":True,
                                     "new_process_launches":0,"external_deletions":0})

    def test_partial_intent_and_stage_are_fenced(self):
        for target in ("intent.json","next.bin"):
            with self.subTest(target=target):
                name=target.replace(".","-")
                with self.journal(name):
                    pass
                class StopDuringWrite(NativeReadReleaseJournal):
                    def _write_new(self,member,raw):
                        if member!=target:
                            return super()._write_new(member,raw)
                        fd=os.open(member,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=self.directory)
                        try:
                            os.write(fd,raw[:len(raw)//2])
                            os.fsync(fd)
                            os.fsync(self.directory)
                        finally:
                            os.close(fd)
                        os._exit(79)
                pid=os.fork()
                if pid==0:
                    try:
                        with self.journal(name,create=False,cls=StopDuringWrite) as journal:
                            journal.apply(p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=b"l"*32,body=b"b"*32))
                    except BaseException:
                        traceback.print_exc()
                        os._exit(95)
                    os._exit(96)
                wait_original_child(pid,79)
                with self.journal(name,create=False) as journal:
                    with self.assertRaises((LedgerCustodyError,ValueError)):
                        journal.recover()
                    with self.assertRaises(LedgerRecoveryRequired):
                        journal.apply(p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=b"m"*32,body=b"b"*32))
                self.assertTrue((self.root/name/"intent.json").is_file())

    def test_missing_snapshot_cannot_reset_original_leases(self):
        with self.journal() as journal:
            journal.apply(p.request(p.ACQUIRE,1,SUBJECT_DIGEST,lease=b"l"*32,body=b"b"*32))
        (self.root/"journal"/"ledger.bin").unlink()
        with self.journal(create=False) as journal:
            with self.assertRaises(LedgerCustodyError):
                journal.observe()
            with self.assertRaises(LedgerCustodyError):
                journal.apply(p.request(p.INITIALIZE,0,SUBJECT_DIGEST,
                                        lease=COLLECTION,body=INVENTORY,
                                        job=bytes.fromhex(AUTHORITY)))
            with self.assertRaises(LedgerCustodyError):
                journal.recover()

    def test_lock_snapshot_and_directory_custody_are_checked(self):
        with self.journal("linked") as journal:
            os.link(self.root/"linked"/"ledger.bin",self.root/"extra-link")
            with self.assertRaises(LedgerCustodyError):
                journal.observe()
        with self.journal("lock") as journal:
            (self.root/"lock"/"ledger.lock").rename(self.root/"original-lock")
            replacement=self.root/"lock"/"ledger.lock"
            replacement.write_bytes(b"")
            replacement.chmod(0o600)
            with self.assertRaises(LedgerCustodyError):
                journal.observe()
        with self.journal("directory") as journal:
            (self.root/"directory").rename(self.root/"original-directory")
            (self.root/"directory").mkdir(mode=0o700)
            with self.assertRaises(LedgerCustodyError):
                journal.observe()

    def test_forked_and_closed_journal_owner_is_not_reused(self):
        journal=self.journal()
        pid=os.fork()
        if pid==0:
            try:
                journal.observe()
            except LedgerCustodyError:
                os._exit(79)
            except BaseException:
                os._exit(97)
            os._exit(98)
        wait_original_child(pid,79)
        journal.close()
        journal.close()
        with self.assertRaises(LedgerCustodyError):
            journal.observe()


    def test_manifest_observation_identity_survives_source_restoration(self):
        from hepta.hia_json_preflight_native import _load_manifest
        image_path=self.root/"observed-image.bin"
        image_path.write_bytes(POLICY._original_image)
        source_pin=POLICY.admitted_source_sha256
        manifest={"schema":"hepta.hia.installed-release-native-observation-control.v1",
                  "source_sha256":source_pin,"image_path":image_path.name,
                  "image_sha256":POLICY.image_sha256,"compiler_sha256":sha256(b"synthetic loader identity control").hexdigest()}
        manifest_raw=(json.dumps(manifest,sort_keys=True,separators=(",",":"))+"\n").encode()
        manifest_path=self.root/"observed-manifest.json"
        manifest_path.write_bytes(manifest_raw)
        factory=lambda image,pin: NativeInstalledReleaseLedger(image,pin,source_pin)
        selected=_load_manifest(str(manifest_path),manifest_raw,source_pin,manifest["schema"],factory)
        expected={"manifest_sha256":sha256(manifest_raw).hexdigest(),
                  "source_sha256":source_pin,"image_sha256":POLICY.image_sha256}
        self.assertEqual(selected._observation_identity(),expected)
        self.assertEqual(selected.transition(p.request(
            p.INITIALIZE,0,SUBJECT_DIGEST,lease=COLLECTION,
            body=INVENTORY,job=bytes.fromhex(AUTHORITY)),b""),self.initial())
        # A later selector edit cannot replace the identities of a past entry.
        manifest_path.write_bytes(b'{"different":"unselected bytes"}\n')
        self.assertEqual(selected._observation_identity(),expected)
        with self.assertRaises(AttributeError):
            selected.admitted_source_sha256="ff"*32
        self.assertEqual(selected._observation_identity(),expected)

    def test_fifo_journal_members_refuse_without_losing_original_lease(self):
        for name in ("identity.json","subject.json","ledger.bin","intent.json","next.bin"):
            with self.subTest(member=name):
                directory_name="fifo-"+name.replace(".","-")
                ledger=self.root/directory_name
                with self.journal(directory_name) as journal:
                    journal.apply_observed(p.ACQUIRE,lease=b"l"*32,body=b"b"*32)
                    journal.apply_observed(p.BIND,lease=b"l"*32,body=b"b"*32,job=b"j"*32)
                    original=journal.observe()["state"]
                target=ledger/name
                saved=self.root/("saved-"+name)
                original_stat=target.stat() if target.exists() else None
                original_raw=target.read_bytes() if original_stat is not None else None
                ready_r,ready_w=os.pipe()
                go_r,go_w=os.pipe()
                child=os.fork()
                reaped=False
                replaced=False
                if child==0:
                    os.close(ready_r);os.close(go_w)
                    try:
                        with self.journal(directory_name,create=False) as journal:
                            os.write(ready_w,b"r")
                            if os.read(go_r,1)!=b"g":
                                os._exit(96)
                            try:
                                journal.observe()
                            except LedgerCustodyError:
                                os._exit(79)
                        os._exit(98)
                    except BaseException:
                        os._exit(97)
                os.close(ready_w);os.close(go_r)
                try:
                    self.assertTrue(select.select([ready_r],[],[],10)[0],
                                    "original journal child did not retain its descriptors")
                    self.assertEqual(os.read(ready_r,1),b"r")
                    if original_stat is not None:
                        target.rename(saved)
                    replaced=True
                    os.mkfifo(target,0o600)
                    os.write(go_w,b"g")
                    deadline=time.monotonic()+3
                    while True:
                        observed,status=os.waitpid(child,os.WNOHANG)
                        if observed:
                            reaped=True
                            self.assertEqual(os.waitstatus_to_exitcode(status),79)
                            break
                        if time.monotonic()>=deadline:
                            self.fail("journal blocked while opening a replacement FIFO: "+name)
                        time.sleep(0.005)
                finally:
                    if not reaped:
                        try:
                            observed,status=os.waitpid(child,os.WNOHANG)
                        except ChildProcessError:
                            observed=child
                        if not observed:
                            os.kill(child,signal.SIGKILL)
                            os.waitpid(child,0)
                    os.close(ready_r);os.close(go_w)
                    if replaced:
                        target.unlink()
                        if original_stat is not None:
                            saved.rename(target)
                if original_stat is None:
                    self.assertFalse(target.exists())
                else:
                    restored=target.stat()
                    self.assertEqual((restored.st_dev,restored.st_ino),
                                     (original_stat.st_dev,original_stat.st_ino))
                    self.assertEqual(target.read_bytes(),original_raw)
                with self.journal(directory_name,create=False) as journal:
                    self.assertEqual(journal.observe()["state"],original)
                OBSERVATIONS.append({"case":"actual-replacement-fifo","member":name,
                                     "original_child_reaped":True,"expected_exit":79,
                                     "actual_exit":79,"original_complete_lease_bytes_restored":True})

class RecordedResult(unittest.TextTestResult):
    def startTest(self,test):
        test._started=time.monotonic()
        super().startTest(test)
    def stopTest(self,test):
        OBSERVATIONS.append({"test":test.id(),"elapsed_seconds":time.monotonic()-test._started})
        super().stopTest(test)

def qualify(image, image_sha256, source, source_sha256, output):
    global POLICY, OUTPUT
    if output.exists():
        raise ValueError("qualification output must be a new directory")
    raw=image.read_bytes()
    original_source=source.read_bytes()
    if sha256(raw).hexdigest()!=image_sha256 or sha256(original_source).hexdigest()!=source_sha256:
        raise ValueError("explicit native image or source identity differs")
    output.mkdir(mode=0o700)
    OUTPUT=output
    POLICY=NativeInstalledReleaseLedger(raw,image_sha256,source_sha256)
    stream=io.StringIO()
    started=time.monotonic()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(NativeReadJournalControls)
    expected=suite.countTestCases()
    result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=RecordedResult).run(suite)
    elapsed=time.monotonic()-started
    exact_after=image.read_bytes()==raw and source.read_bytes()==original_source
    report={"schema":"hepta.hia.native-read-release-journal-finite-controls.v2",
            "status":"PASS" if complete_result(result,expected) and exact_after else "FAILED",
            "tests_expected":expected,"complete":expected>0 and result.testsRun==expected,
            "tests_run":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),
            "expected_failures":len(result.expectedFailures),
            "unexpected_successes":len(result.unexpectedSuccesses),
            "skipped":len(result.skipped),"elapsed_seconds":elapsed,
            "image_sha256":image_sha256,"image_bytes":len(raw),"source_sha256":source_sha256,
            "complete_input_bytes_unchanged":exact_after,
            "actual_native_policy":True,"python_policy_fallback":False,
            "native_identity_source_fixture_only":True,"source_fixture_deidentified":True,"subject_issued":False,"power_failure_qualification":False,
            "real_worker_lifecycle_qualification":False,"absolute_safety":False,
            "whole_stack_closure":False,"observations":OBSERVATIONS,
            "loaded_sources":[]}
    for name,module in sorted(sys.modules.items()):
        path=getattr(module,"__file__",None)
        if path and (name=="hepta" or name.startswith(("hepta.","tools."))) and Path(path).is_file():
            data=Path(path).read_bytes()
            report["loaded_sources"].append({"module":name,"path":path,"bytes":len(data),
                                             "sha256":sha256(data).hexdigest()})
    (output/"tests.stdout").write_text(stream.getvalue())
    (output/"RESULT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(stream.getvalue(),end="")
    print(json.dumps({key:value for key,value in report.items()
                      if key not in ("observations","loaded_sources")},sort_keys=True))
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image",type=Path,required=True)
    parser.add_argument("--image-sha256",required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--source-sha256",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    return 0 if qualify(args.image,args.image_sha256,args.source,args.source_sha256,args.output)["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
