"""Opt-in forward extension for the pinned RecoveryStore on Linux.

Only a complete already-owned journal can authorize deletion. Old staging
names, owner receipts and data files are never cleanup targets.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import fcntl
import json
import os
import re
import stat
from uuid import uuid4

LIMIT=256
ACTIVE="ACTIVE.safetensors"
JOURNAL="JOURNAL.json"
EVENTS="EVENTS.jsonl"
LOCK="WRITER.lock"
MUTABLE=(ACTIVE,JOURNAL,EVENTS)


class NotOwned(RuntimeError):
    pass


def require(condition):
    if not condition:
        raise NotOwned("expected exclusive live owner, exact transaction and verified identity")


def tag(s,n=32):
    return type(s) is str and re.fullmatch("[a-f0-9]{"+str(n)+"}",s) is not None


def digest(data):
    return sha256(data).hexdigest()


def node(st):
    return [st.st_dev,st.st_ino]


def stage_name(tx,slot,nonce):
    require(tag(tx) and type(slot) is int and 0<=slot<LIMIT and tag(nonce))
    return f".wsp-v2-{tx}-{slot:03d}-{nonce}.part"


@dataclass(frozen=True)
class Claim:
    owner:str
    transaction:str
    record_sha256:str


@dataclass(frozen=True)
class Issued:
    claim:Claim
    slot:int
    receipt_sha256:str


def implementation(module):
    """Supply the trusted, reviewed transaction_recovery module at construction."""
    class OwnedStore(module.RecoveryStore):
        def __init__(self,root,owner,save_issued):
            require(tag(owner) and callable(save_issued))
            self.save_issued=save_issued
            super().__init__(root)
            self.owner=owner
            self.claim=None
            self._starting=None
            self._confirmed=None
            self._session=None

        def __enter__(self):
            require(not self.locked)
            super().__enter__()
            try:
                self._session=object()
                self._pid=os.getpid()
                self._root=node(os.fstat(self.dirfd))
                self._lock=node(os.fstat(self.lockfd))
                self._guard()
                return self
            except BaseException:
                self.close()
                raise

        def close(self):
            self.claim=self._confirmed=self._session=self._starting=None
            super().close()

        def _guard(self):
            require(self.locked and self._session is not None and self._pid==os.getpid())
            root=os.fstat(self.dirfd)
            lock=os.fstat(self.lockfd)
            require(node(root)==self._root==node(self.root.lstat()) and stat.S_IMODE(root.st_mode)==0o700)
            require(node(lock)==self._lock==node(os.stat(LOCK,dir_fd=self.dirfd,follow_symlinks=False)))
            require(root.st_uid==lock.st_uid==os.getuid() and stat.S_ISREG(lock.st_mode) and lock.st_nlink==1)
            fcntl.flock(self.lockfd,fcntl.LOCK_EX|fcntl.LOCK_NB)

        def _checkpoint(self,point):
            """No-op, overridden only by the process-interruption test harness."""

        @contextmanager
        def _anonymous(self,data,mode):
            self._guard()
            require(type(data) is bytes and 0<len(data)<=module.LIMIT)
            fd=os.open(".",os.O_TMPFILE|os.O_RDWR|os.O_CLOEXEC,mode,dir_fd=self.dirfd)
            try:
                tail=memoryview(data)
                while tail:
                    n=os.write(fd,tail)
                    require(n>0)
                    tail=tail[n:]
                os.fchmod(fd,mode)
                os.fsync(fd)
                st=os.fstat(fd)
                require(st.st_nlink==0 and st.st_uid==os.getuid() and st.st_size==len(data))
                yield fd,st
            finally:
                os.close(fd)

        def _link(self,fd,name):
            # Link only this process's still-open unnamed file. linkat is exclusive.
            self._guard()
            os.link("/proc/self/fd/"+str(fd),name,dst_dir_fd=self.dirfd,follow_symlinks=True)
            os.fsync(self.dirfd)
            require(node(os.fstat(fd))==node(os.stat(name,dir_fd=self.dirfd,follow_symlinks=False)))

        def _record(self,name,data):
            with self._anonymous(data,0o400) as (fd,_):
                self._link(fd,name)
                require(self._read_record(name)==data)

        def _read_record(self,name):
            st=os.stat(name,dir_fd=self.dirfd,follow_symlinks=False)
            require(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o400)
            return self.read(name,4096)

        def _registration(self,claim):
            self._guard()
            require(type(claim) is Claim and claim.owner==self.owner and tag(claim.transaction)
                    and tag(claim.record_sha256,64))
            data=self._read_record(".wsp-v2-"+claim.transaction+".owner")
            require(digest(data)==claim.record_sha256)
            r=json.loads(data)
            require(module.encoded(r)==data and r["schema"]=="hia.wsp.staging-owner.v2"
                    and r["owner"]==self.owner and r["transaction"]==claim.transaction
                    and r["directory"]==self._root and r["lock"]==self._lock)
            return r

        def _journal_for(self,claim):
            r=self._registration(claim)
            j=self.journal()
            require(j is not None and j["transaction_id"]==claim.transaction)
            for role in ("parent","candidate"):
                require(module.identity(self.verified(role,j))==r[role])
            return j

        def resume(self,claim):
            require(self.claim is None and self._starting is None)
            self._journal_for(claim)
            self.claim=claim
            self._confirmed=None

        @contextmanager
        def owned_trial(self,parent,candidate,save_claim,after_active_replace=None):
            """save_claim must durably retain the claim in the owning host before returning."""
            self._guard()
            require(self.claim is None and self._starting is None and callable(save_claim))
            self._starting=save_claim
            try:
                with super().candidate_trial(parent,candidate,after_active_replace) as trial:
                    yield trial
            finally:
                self._starting=None

        def prepare(self,parent,candidate,transaction_id=None):
            self._guard()
            require(self.claim is None and self._starting is not None and tag(transaction_id))
            prior=self.journal()
            require(prior is None or prior["phase"]=="rolled_back")
            require(self.active()==parent and parent!=candidate)
            data=module.encoded(dict(schema="hia.wsp.staging-owner.v2",owner=self.owner,
                transaction=transaction_id,directory=self._root,lock=self._lock,
                parent=module.identity(parent),candidate=module.identity(candidate)))
            self._record(".wsp-v2-"+transaction_id+".owner",data)
            self.claim=Claim(self.owner,transaction_id,digest(data))
            self._starting(self.claim)
            try:
                return super().prepare(parent,candidate,transaction_id)
            finally:
                self._starting=None

        def _ticket_name(self,n):
            return f".wsp-v2-{self.claim.transaction}-{n:03d}.receipt"

        def _check_stage(self,name,ticket):
            st=os.stat(name,dir_fd=self.dirfd,follow_symlinks=False)
            require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
                    and stat.S_IMODE(st.st_mode)==0o600 and node(st)==ticket["node"]
                    and st.st_size==ticket["bytes"] and st.st_mtime_ns==ticket["mtime_ns"])
            require(module.identity(self.read(name))=={k:ticket[k] for k in ("bytes","sha256")})

        def atomic(self,name,data):
            self._confirmed=None
            record=self._registration(self.claim)
            require(name in MUTABLE)
            tx=self.claim.transaction
            prior=self.journal()
            first=(name==JOURNAL and self._starting is not None and
                   (prior is None or prior["phase"]=="rolled_back"))
            if not first:
                require(prior is not None and prior["transaction_id"]==tx)
            if name==JOURNAL:
                j=json.loads(data)
                require(j["transaction_id"]==tx and (not first or j["phase"]=="prepared"))
                for role in ("parent","candidate"):
                    require(module.identity(self.verified(role,j))==record[role])
            elif name==ACTIVE:
                require(prior["phase"] in ("prepared","recovering"))
                role="candidate" if prior["phase"]=="prepared" else "parent"
                require(data==self.verified(role,prior))
            else:
                require(json.loads(data.splitlines()[-1])["transaction_id"]==tx)
            self.exists(name)
            with self._anonymous(data,0o600) as (fd,st):
                self._checkpoint("anonymous_synced")
                if first and prior is None:
                    # No predecessor to replace. Commit the first journal in one link.
                    self._link(fd,JOURNAL)
                    require(self.read(JOURNAL)==data)
                    self._checkpoint("first_committed")
                    return
                slot=next((i for i in range(LIMIT) if not self.exists(self._ticket_name(i))),None)
                require(slot is not None)
                token=uuid4().hex
                stage=stage_name(tx,slot,token)
                ticket=dict(schema="hia.wsp.staging-file.v2",record_sha256=self.claim.record_sha256,
                            slot=slot,nonce=token,target=name,node=node(st),mtime_ns=st.st_mtime_ns,
                            **module.identity(data))
                body=module.encoded(ticket)
                self._record(self._ticket_name(slot),body)
                self._checkpoint("receipt_synced")
                # The trusted host persists independent authority before any stage exists.
                self.save_issued(Issued(self.claim,slot,digest(body)))
                self._checkpoint("grant_synced")
                self._link(fd,stage)
                self._checkpoint("stage_synced")
                self._check_stage(stage,ticket)
                require(self.read(stage)==data)
                os.replace(stage,name,src_dir_fd=self.dirfd,dst_dir_fd=self.dirfd)
                self._checkpoint("replaced")
                os.fsync(self.dirfd)
                require(self.read(name)==data)
                self._checkpoint("readback")

        def recover(self,provided_parent=None):
            self._confirmed=None
            self._journal_for(self.claim)
            result=super().recover(provided_parent)
            j=self._journal_for(self.claim)
            require(result["status"]=="rolled_back" and j["phase"]=="rolled_back"
                    and self.active()==self.verified("parent",j))
            self._confirmed=(self._session,self.claim)
            return result

        def _authorized(self,claim):
            require(claim==self.claim and self._confirmed==(self._session,claim))
            j=self._journal_for(claim)
            require(j["phase"]=="rolled_back" and self.active()==self.verified("parent",j))

        def cleanup(self,claim,issued):
            """No wildcard scan and no inferred ownership from a prefix or payload alone."""
            self._authorized(claim)
            pending=[]
            seen=set()
            require(type(issued) is tuple and len(issued)<=LIMIT)
            for grant in issued:
                require(type(grant) is Issued and grant.claim==claim and tag(grant.receipt_sha256,64))
                n=grant.slot
                require(type(n) is int and 0<=n<LIMIT and n not in seen)
                seen.add(n)
                receipt=self._ticket_name(n)
                body=self._read_record(receipt)
                require(digest(body)==grant.receipt_sha256)
                t=json.loads(body)
                require(module.encoded(t)==body and set(t)=={
                        "schema","record_sha256","slot","nonce","target","node","mtime_ns","bytes","sha256"})
                require(t["schema"]=="hia.wsp.staging-file.v2" and t["record_sha256"]==claim.record_sha256
                        and t["slot"]==n and t["target"] in MUTABLE)
                name=stage_name(claim.transaction,n,t["nonce"])
                if self.exists(name):
                    self._check_stage(name,t)
                    pending.append((name,t))
            for name,t in pending:
                self._authorized(claim)
                self._check_stage(name,t)
                os.unlink(name,dir_fd=self.dirfd)
                self._checkpoint("unlinked")
                os.fsync(self.dirfd)
                self._checkpoint("unlink_synced")
            os.fsync(self.dirfd)
            return len(pending)

    return OwnedStore
