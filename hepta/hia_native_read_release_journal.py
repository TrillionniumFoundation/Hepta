"""Explicit native Read v2 construction over the unchanged journal transport.

The v1 class and all inherited descriptor, lock, intent, recovery and native
transition methods remain unchanged. This constructor binds the complete v2
subject; it cannot turn a component report or journal event into launch authority.
"""
from __future__ import annotations
import os
from pathlib import Path
import threading
from . import hia_installed_release_ledger_protocol as p
from .hia_installed_release_ledger_native import NativeInstalledReleaseLedger
from .hia_installed_release_journal import InstalledReleaseJournal, _wire, _owned, LedgerCustodyError
from .hia_native_read_release_subject import journal_binding, journal_binding_in_domain


class NativeReadReleaseJournal(InstalledReleaseJournal):
    """A separate constructor; an old v1 journal is never reinterpreted."""

    def __init__(self, root, subject_raw, authority_sha256, policy, *, create=False,
                 declared_domain_raw=None, expected_domain_sha256=None):
        if type(policy) is not NativeInstalledReleaseLedger:
            raise TypeError("a captured native ledger policy is required")
        if declared_domain_raw is None and expected_domain_sha256 is None:
            binding=journal_binding(subject_raw)
        elif declared_domain_raw is None or expected_domain_sha256 is None:
            raise ValueError("paired independently pinned declared domain required")
        else:
            binding=journal_binding_in_domain(
                subject_raw, declared_domain_raw, expected_domain_sha256)
        self.subject=binding.subject_sha256
        self.collection=binding.collection_sha256
        self.inventory=binding.inventory_sha256
        self.authority=authority_sha256
        for value in (self.subject,self.collection,self.inventory,self.authority):
            if p.digest_bytes(value)==p.ZERO:
                raise ValueError("zero ledger authority binding")
        self.policy=policy
        self.root=Path(root).absolute()
        if self.root.resolve(strict=False)!=self.root:
            raise LedgerCustodyError("ledger root must be an ordinary canonical path")
        self.creator=os.getpid()
        self.closed=False
        self._initializing=bool(create)
        self.local_lock=threading.Lock()
        self.directory=self.lock_descriptor=None
        self.identity={"schema":p.SCHEMA,"subject_sha256":self.subject,
                       "collection_sha256":self.collection,"worker_inventory_sha256":self.inventory,
                       "authority_sha256":self.authority,"policy_image_sha256":policy.image_sha256,
                       "policy_source_sha256":policy.admitted_source_sha256}
        self.identity_raw=_wire(self.identity)
        try:
            if create:
                parent=os.open(self.root.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
                try:
                    self.root.mkdir(mode=0o700)
                    os.fsync(parent)
                finally:
                    os.close(parent)
            self.directory=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            _owned(os.fstat(self.directory),directory=True)
            self.directory_identity=(os.fstat(self.directory).st_dev,os.fstat(self.directory).st_ino)
            if create:
                self._write_new("identity.json",self.identity_raw)
                self._write_new("subject.json",subject_raw)
                self._write_new("ledger.lock",b"")
                os.fsync(self.directory)
            self.lock_descriptor=os.open("ledger.lock",os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=self.directory)
            _owned(os.fstat(self.lock_descriptor))
            self.lock_identity=(os.fstat(self.lock_descriptor).st_dev,os.fstat(self.lock_descriptor).st_ino)
            with self._lock():
                if self._read("identity.json",4096)!=self.identity_raw or self._read("subject.json",1<<20)!=subject_raw:
                    raise LedgerCustodyError("journal's original subject, authority or policy changed")
            if create:
                self.apply(p.request(p.INITIALIZE,0,p.digest_bytes(self.subject),
                                     lease=p.digest_bytes(self.collection),body=p.digest_bytes(self.inventory),
                                     job=p.digest_bytes(self.authority)))
            self._initializing=False
        except BaseException:
            self.close()
            raise

