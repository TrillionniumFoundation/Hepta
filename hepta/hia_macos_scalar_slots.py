"""Persistent Mac scalar generations using existing Core and Agent-store rules.

An explicit ordinary backend: selection uses generation plus epoch, and each
lease retains immutable bytes until its calls finish. Each actual call uses
the original Darwin guardian. Linux shared-library policies are not reused.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import fcntl
import math
import os
from pathlib import Path
import stat
import threading
import time
import uuid

from . import hia_macos_scalar_execution as execution
from .hia_agent_contract import installation_manifest
from .hia_agent_store import AgentStore, decode_data, wire
from .hia_multiversion import (GenerationInfo, MultiversionRejected,
                              PublicationCancellation, ScalarABI)
from .hia_program import verify_program
from .hia_macos_scalar_profile import (MODE, SLOT_PROFILE, MAX_GENERATION,
    MAX_PREPARE_SECONDS, MAX_PROOF_MS, MIN_PROOF_MS, MAX_NATIVE_MS,
    MIN_LIVE_GENERATIONS, MAX_LIVE_GENERATIONS, DEFAULT_LIVE_GENERATIONS)

PROFILE = SLOT_PROFILE
STATE_SCHEMA = "hepta.hia.scalar-slot.macos-installation.v1"
EQUIVALENCE_SCHEMA = "hepta.hia.scalar-slot.macos-equivalence.v1"
_OWNERS = {}
_OWNERS_LOCK = threading.RLock()


class MacOSSlotRejected(MultiversionRejected):
    pass


def _require(value, message):
    if not value:
        raise MacOSSlotRejected("E_HIA_MACOS_SLOT: " + message)


def _integer(value, minimum, maximum, message):
    _require(type(value) is int and minimum <= value <= maximum, message)
    return value


def _remaining(deadline, maximum):
    remaining = deadline - time.monotonic()
    _require(remaining > 0, "original preparation deadline exhausted")
    return min(maximum, remaining)


def _equivalence(baseline, candidate, deadline):
    """Fresh UNSAT over the existing finite wrapping Core semantics."""
    from . import hia_arm64_object_validation as model
    import z3
    milliseconds = int(_remaining(deadline, MAX_PROOF_MS / 1000) * 1000)
    _require(milliseconds >= MIN_PROOF_MS, "insufficient remaining budget before semantic proof")
    budget = model.Budget(milliseconds)
    budget.deadline = min(budget.deadline, deadline)
    checker = model._checker_identity(budget)
    own = model.capture_regular(Path(__file__).resolve(), 1 << 20, budget)
    solver_identity = model._solver_identity(z3, budget)
    left, lf, lb = model._core(baseline, budget)
    right, rf, rb = model._core(candidate, budget)
    signature = lambda f: (f["name"], tuple(p["type"] for p in f["params"]), tuple(f["returns"]))
    _require(signature(lf) == signature(rf), "candidate ABI differs from the immutable baseline")
    context = z3.Context()
    inputs = [z3.BitVec("macos_slot_input_" + str(i), 64, ctx=context)
              for i in range(len(lf["params"]))]
    first = model._core_result(z3, context, lf, lb, inputs, budget)
    second = model._core_result(z3, context, rf, rb, inputs, budget)
    solver = z3.Solver(ctx=context)
    solver.add(first != second)
    query = solver.to_smt2()
    _require(len(query.encode()) <= 2 << 20, "semantic query exceeds finite profile")
    solver.set(timeout=budget.remaining_ms())
    result = solver.check()
    budget.check()
    _require(result == z3.unsat, "all-input Core equivalence was not established: " + str(result))
    _require(model._checker_identity(budget) == checker
             and model.capture_regular(Path(__file__).resolve(), 1 << 20, budget) == own
             and model._solver_identity(z3, budget) == solver_identity,
             "semantic checker or solver changed")
    record = {"schema": EQUIVALENCE_SCHEMA, "status": "verified",
              "baseline_core_sha256": left.sha256, "candidate_core_sha256": right.sha256,
              "result": "unsat", "query": query, "query_sha256": sha256(query.encode()).hexdigest(),
              "checker": checker, "slot_checker": own, "solver": solver_identity,
              "domain": "One primitive-v8 function, up to six unsigned u8/u32/u64 inputs, "
                        "one result, one block, at most 64 const/add.wrap/sub.wrap/mul.wrap operations.",
              "claims": {"all_declared_scalar_inputs": True, "source_value_equivalence": True,
                         "native_backend_refinement": False, "whole_isa_proved": False,
                         "timing_equivalence": False, "deployment_authority": False}}
    budget.check()
    return record


def _directory(path):
    path = Path(path).absolute()
    _require(path.resolve(strict=True) == path and not path.is_symlink(), "canonical owned directory required")
    info = path.lstat()
    _require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and stat.S_IMODE(info.st_mode) == 0o700, "installation directory must be private and owned")
    return path, {"dev": info.st_dev, "ino": info.st_ino, "uid": info.st_uid,
                  "mode": stat.S_IMODE(info.st_mode)}


def _installed_identity():
    return decode_data(wire(installation_manifest(execution_mode=MODE)))


@dataclass
class _Generation:
    info: GenerationInfo
    image: execution.MacOSScalarImage
    record: dict
    path: Path
    fd: int | None
    physical: tuple
    leases: int = 0
    retired: bool = False


class MacOSGenerationLease:
    """A generation owner whose close waits for its actual calls."""
    def __init__(self, runtime, generation, epoch, token):
        _require(token is runtime._lease_token, "only the admitted runtime issues leases")
        self._runtime, self._generation = runtime, generation
        self._pid, self._lock, self._closed = os.getpid(), threading.RLock(), False
        self.selection_epoch = epoch

    @property
    def info(self):
        return self._generation.info

    def call(self, function, arguments, *, timeout_ms=20000):
        with self._lock:
            _require(self._pid == os.getpid() and not self._closed, "lease is closed or belongs to another process")
            return self._runtime._call_generation(self._generation, function, arguments, timeout_ms)

    def close(self):
        with self._lock:
            _require(self._pid == os.getpid(), "forked process cannot release the original lease")
            if not self._closed:
                self._closed = True
                self._runtime._release(self._generation)

    def __enter__(self):
        with self._lock:
            _require(self._pid == os.getpid() and not self._closed, "lease is unavailable")
        return self

    def __exit__(self, *unused):
        self.close()

    def __copy__(self):
        raise MacOSSlotRejected("leases have one close owner; acquire a separate lease")

    def __deepcopy__(self, memo):
        return self.__copy__()


class MacOSScalarSlotRuntime:
    """Owned install, ordinary calls, conditional publication and fresh recovery.

    Recovery never deserializes execution authority. It verifies the same
    installation and artifacts, freshly proves the Core relationship, builds
    with the actual local toolchain and compares the entire retained object
    and Mach-O bytes before issuing a new current-process image owner.
    """
    @classmethod
    def install(cls, baseline, directory, *, clang, sdk, max_live_generations=DEFAULT_LIVE_GENERATIONS,
                timeout_seconds=MAX_PREPARE_SECONDS, _shared_store=None, _commit_hook=None):
        self = cls.__new__(cls)
        self._open(directory, clang, sdk, max_live_generations, timeout_seconds, create=True,
                   shared_store=_shared_store, commit_hook=_commit_hook)
        try:
            program = verify_program(baseline)
            image = execution.prepare_macos_scalar_image(program.canonical_bytes,
                clang=self._clang, sdk=self._sdk, scratch_parent=self._work,
                timeout_seconds=_remaining(self._preparation_deadline, 60))
            state = {"schema": STATE_SCHEMA, "profile": PROFILE, "installation": self._installation,
                     "root_identity": self._root_identity, "lock_identity": self._lock_identity,
                     "clang": image.evidence()["compiler"], "sdk": str(self._sdk),
                     "max_live_generations": self._max_live, "current": 0, "epoch": 0, "next": 1,
                     "versions": []}
            generation = self._retain(image, 0, None, baseline=True)
            state["versions"] = [generation.record]
            self._validate_state(state)
            with self._lock, self._store.transaction():
                encoded = wire(state).decode()
                if self._commit_hook is not None:
                    self._commit_hook(state, generation)
                _remaining(self._preparation_deadline, MAX_PREPARE_SECONDS)
                self._store.db.execute("INSERT INTO macos_scalar_state VALUES (1,?)", (encoded,))
            self._state, self._states[0] = state, generation
            self._pending.pop(0)
            self._baseline, self._current, self._epoch = image.core_bytes, 0, 0
            self._events.append({"event": "install", "generation": 0, "epoch": 0})
            self._owner()
            _remaining(self._preparation_deadline, 60)
            return self
        except BaseException as error:
            self._abort(error)
            raise

    @classmethod
    def recover(cls, directory, *, clang, sdk, timeout_seconds=MAX_PREPARE_SECONDS, _shared_store=None):
        self = cls.__new__(cls)
        self._open(directory, clang, sdk, None, timeout_seconds, create=False,
                   shared_store=_shared_store, commit_hook=None)
        try:
            state = self._read_state()
            self._validate_state(state)
            _require(state["installation"] == self._installation
                     and state["root_identity"] == self._root_identity
                     and state["lock_identity"] == self._lock_identity,
                     "recovery belongs to another installation or source identity")
            _require(state["sdk"] == str(self._sdk), "recovery SDK selection changed")
            self._max_live, self._state = state["max_live_generations"], state
            records = {row["generation"]: row for row in state["versions"]}
            materials = {n:self._read_record(row) for n,row in records.items()}
            self._baseline = materials[0]["core"]
            for number in sorted({0, state["current"]}):
                item = materials[number]
                if number:
                    _equivalence(self._baseline, item["core"], self._preparation_deadline)
                image = execution.prepare_macos_scalar_image(item["core"],
                    clang=self._clang, sdk=self._sdk, scratch_parent=self._work,
                    timeout_seconds=_remaining(self._preparation_deadline, 60))
                _require(image.core_bytes == item["core"] and image.object_bytes == item["object"]
                         and image.artifact_bytes == item["image"],
                         "fresh recovery build differs from the exact retained generation")
                _require(image.evidence()["compiler"] == state["clang"], "recovery compiler identity changed")
                generation = self._hold(image, records[number], proofs=int(number != 0), baseline=number == 0)
                self._states[number] = generation
                self._pending.pop(number)
            self._current, self._epoch = state["current"], state["epoch"]
            self._events.append({"event": "recover", "generation": self._current,
                                 "epoch": self._epoch, "leases_restored": False})
            self._owner()
            _remaining(self._preparation_deadline, 60)
            return self
        except BaseException as error:
            self._abort(error)
            raise

    def _open(self, directory, clang, sdk, max_live, timeout, *, create,
              shared_store=None, commit_hook=None):
        execution._host()
        _require(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= MAX_PREPARE_SECONDS,
                 "installation/recovery budget must be in 0..60 seconds")
        if create:
            _integer(max_live, MIN_LIVE_GENERATIONS, MAX_LIVE_GENERATIONS, "live generation limit must be 2..64")
        self._pid = os.getpid()
        self._lock, self._writer = threading.RLock(), threading.Lock()
        self._lease_token = object()
        self._closed, self._disposed, self._faulted = False, False, False
        self._states, self._pending, self._state = {}, {}, None
        self._current, self._epoch = None, 0
        self._events, self._cleanup_errors = deque(maxlen=64), []
        self._root_fd = self._lock_fd = self._store = None
        self._owns_store = shared_store is None
        self._commit_hook = commit_hook
        self._owner_key = None
        self._max_live = max_live
        self._preparation_deadline = time.monotonic() + timeout
        self._clang, self._sdk = Path(clang).resolve(strict=True), Path(sdk).resolve(strict=True)
        try:
            path = Path(directory).absolute()
            if shared_store is not None:
                _require(type(shared_store) is AgentStore and shared_store.root == path
                         and not shared_store.db.in_transaction,
                         "shared AgentStore must own this exact root outside a transaction")
                _require(commit_hook is None or callable(commit_hook), "selection journal hook required")
            if create:
                if shared_store is None:
                    _require(not os.path.lexists(path), "ordinary installation root must be new")
                    _require(path.parent.resolve(strict=True) == path.parent, "canonical existing parent required")
                    path.mkdir(mode=0o700)
                else:
                    _require(not os.path.lexists(path / "macos-owner.lock")
                             and not os.path.lexists(path / "work")
                             and not shared_store.db.execute("SELECT name FROM sqlite_master WHERE name='macos_scalar_state'").fetchall(),
                             "shared root must have no prior or incomplete Mac installation")
            self._root, self._root_identity = _directory(path)
            self._root_fd = os.open(self._root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
            root_stat = os.fstat(self._root_fd)
            _require((root_stat.st_dev,root_stat.st_ino)==(self._root_identity["dev"],self._root_identity["ino"]),
                     "installation directory changed before holding")
            with _OWNERS_LOCK:
                key=(self._root_identity["dev"],self._root_identity["ino"])
                _require(key not in _OWNERS,"installation already has a current-process owner")
                _OWNERS[key]=self
                self._owner_key=key
            self._lock_path = self._root / "macos-owner.lock"
            if create:
                execution._write(self._lock_path, wire({"schema":PROFILE,"installation_nonce":uuid.uuid4().hex}))
            lock_raw, lock_physical = execution._capture(self._lock_path, 65536)
            _require(stat.S_IMODE(lock_physical[2]) == 0o600, "private ordinary owner lock required")
            self._lock_fd = os.open(self._lock_path, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
            _require(execution._stamp(os.fstat(self._lock_fd)) == lock_physical, "owner lock changed before acquisition")
            fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._lock_raw = lock_raw
            self._lock_identity = {"physical":list(lock_physical),"bytes":len(lock_raw),
                                   "sha256":sha256(lock_raw).hexdigest()}
            self._work = self._root / "work"
            if create:
                self._work.mkdir(mode=0o700)
            _directory(self._work)
            _require(not list(self._work.iterdir()), "unclosed prior workspace requires explicit inspection")
            self._installation = _installed_identity()
            self._store = AgentStore(self._root) if shared_store is None else shared_store
            if create:
                self._store.db.execute("CREATE TABLE macos_scalar_state (id INTEGER PRIMARY KEY CHECK(id=1), document TEXT NOT NULL)")
            else:
                tables = self._store.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='macos_scalar_state'").fetchall()
                _require(len(tables) == 1, "no completed Mac installation to recover")
            self._database_identity = self._store.database_identity
        except BaseException as error:
            self._abort(error)
            raise

    def _read_state(self):
        rows = self._store.db.execute("SELECT id,document FROM macos_scalar_state").fetchall()
        _require(len(rows)==1 and rows[0]["id"]==1, "one canonical installation state required")
        raw = rows[0]["document"]
        state = decode_data(raw.encode())
        _require(wire(state).decode() == raw, "installation state is not canonical")
        return state

    def _validate_state(self, state):
        fields = {"schema","profile","installation","root_identity","lock_identity","clang","sdk",
                  "max_live_generations","current","epoch","next","versions"}
        _require(type(state) is dict and set(state)==fields and state["schema"]==STATE_SCHEMA
                 and state["profile"]==PROFILE, "unsupported installation schema or fields")
        _integer(state["max_live_generations"],MIN_LIVE_GENERATIONS,MAX_LIVE_GENERATIONS,"invalid retained generation limit")
        for field in ("current","epoch","next"):
            _integer(state[field],0,MAX_GENERATION,"invalid persisted "+field)
        versions=state["versions"]
        _require(type(versions) is list and 1<=len(versions)<=state["max_live_generations"],
                 "bounded retained generation list required")
        numbers=[]
        for row in versions:
            _require(type(row) is dict and set(row)=={"generation","core","object","image","build","equivalence"},
                     "closed generation record required")
            numbers.append(_integer(row["generation"],0,MAX_GENERATION,"invalid generation"))
            _require((row["equivalence"] is None)==(row["generation"]==0), "baseline proof role differs")
        _require(numbers==sorted(set(numbers)) and 0 in numbers and state["current"] in numbers
                 and state["next"]>max(numbers), "generation selection or sequence is invalid")

    def _owner(self, *, allow_closed=False):
        _require(self._pid==os.getpid() and not self._disposed, "installation owner is unavailable in this process")
        _require(not self._faulted, "durable selection is uncertain; close and perform fresh recovery")
        _require(allow_closed or not self._closed, "runtime is closed")
        path,identity=_directory(self._root)
        held=os.fstat(self._root_fd)
        _require(identity==self._root_identity and (held.st_dev,held.st_ino)==(identity["dev"],identity["ino"]),
                 "installation root identity changed")
        physical=tuple(self._lock_identity["physical"])
        _require(execution._capture(self._lock_path,65536)==(self._lock_raw,physical)
                 and execution._stamp(os.fstat(self._lock_fd))==physical, "held installation owner changed")
        database=self._store.database.lstat()
        _require(stat.S_ISREG(database.st_mode) and database.st_nlink==1
                 and (database.st_dev,database.st_ino)==self._database_identity,
                 "opened state database was replaced")
        _require(_installed_identity()==self._installation, "installed implementation changed")
        if self._state is not None:
            _require(self._read_state()==self._state, "durable slot state changed outside this owner")

    def _read_record(self, record):
        result={}
        for role,kind in (("core","macos-slot-core"),("object","macos-slot-object"),
                          ("image","macos-slot-image"),("build","macos-slot-build")):
            result[role],metadata=self._store.get(record[role],kind=kind)
            _require(metadata=={"profile":PROFILE,"generation":record["generation"],"role":role},
                     "generation artifact role changed")
        if record["equivalence"] is not None:
            proof,metadata=self._store.get_json(record["equivalence"],kind="macos-slot-equivalence")
            _require(metadata=={"profile":PROFILE,"generation":record["generation"],"role":"equivalence"}
                     and proof.get("schema")==EQUIVALENCE_SCHEMA and proof.get("status")=="verified",
                     "retained proof record differs; it is not recovery authority")
        return result

    def _retain(self, image, number, proof, *, baseline):
        record={"generation":number}
        for role,raw in (("core",image.core_bytes),("object",image.object_bytes),
                         ("image",image.artifact_bytes),("build",image.evidence_bytes)):
            record[role]=self._store.put(raw,"macos-slot-"+role,
                {"profile":PROFILE,"generation":number,"role":role})
        record["equivalence"]=(None if proof is None else self._store.json(proof,"macos-slot-equivalence",
            {"profile":PROFILE,"generation":number,"role":"equivalence"}))
        return self._hold(image,record,proofs=int(proof is not None),baseline=baseline)

    def _hold(self, image, record, *, proofs, baseline):
        materials=self._read_record(record)
        _require(materials["core"]==image.core_bytes and materials["object"]==image.object_bytes
                 and materials["image"]==image.artifact_bytes, "retained bytes differ from actual build")
        path=self._store.artifacts/record["image"]["sha256"]
        raw,physical=execution._capture(path)
        _require(raw==image.artifact_bytes, "retained executable differs")
        fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
        try:
            _require(execution._stamp(os.fstat(fd))==physical, "generation inode changed before holding")
            program=verify_program(image.core_bytes)
            abi=(ScalarABI(image.export,image.parameter_types,image.result_type),)
            info=GenerationInfo(record["generation"],program.sha256,program.input_sha256,
                sha256(raw).hexdigest(),len(raw),abi,proofs,0,baseline,PROFILE)
            generation=_Generation(info,image,deepcopy(record),path,fd,physical)
            _require(info.generation not in self._pending, "staged generation already held")
            self._pending[info.generation]=generation
            return generation
        except BaseException as error:
            try:os.close(fd)
            except BaseException as failure:error.add_note("generation descriptor close: "+repr(failure))
            raise

    def _commit_selection(self, state, generation, cancellation, deadline):
        """Caller holds the runtime lock and the original cancellation lock."""
        previous=self._state
        try:
            with self._store.transaction():
                _require(self._read_state()==previous, "concurrent durable selection")
                encoded=wire(state).decode()
                if self._commit_hook is not None:
                    self._commit_hook(state, generation)
                _remaining(deadline,MAX_PREPARE_SECONDS)
                self._store.db.execute("UPDATE macos_scalar_state SET document=? WHERE id=1",(encoded,))
        except BaseException as error:
            try:
                if self._store.db.in_transaction:
                    self._faulted=True
                    error.add_note("selection remains in an open SQLite transaction; "
                                   "no durable commit established; close and perform fresh recovery")
                else:
                    actual=self._read_state()
                    if actual==state:
                        cancellation._committed=True
                        self._faulted=True
                        error.add_note("selection committed outside a transaction; "
                                       "retained candidate requires fresh recovery")
                    elif actual!=previous:
                        self._faulted=True
                        error.add_note("committed selection differs from both admitted states")
            except BaseException as read_error:
                self._faulted=True
                error.add_note("cannot establish commit outcome: "+repr(read_error))
            raise
        # The marker stays under the original token lock, including uncertainty.
        cancellation._committed=True
        try:
            self._state=state
            self._states[generation.info.generation]=generation
            self._pending.pop(generation.info.generation,None)
            self._current,self._epoch=state["current"],state["epoch"]
        except BaseException:
            self._faulted=True
            raise

    def publish(self, candidate):
        with self._lock:
            self._owner()
            expected,epoch=self._current,self._epoch
        result=self.publish_if_current(candidate,expected,expected_epoch=epoch,
            max_prepare_ns=60_000_000_000,cancellation=PublicationCancellation())
        return result["generation"]

    def publish_if_current(self, candidate, expected_generation, *, expected_epoch,
                           max_prepare_ns, cancellation):
        began=time.monotonic_ns()
        _integer(expected_generation,0,MAX_GENERATION,"exact expected generation required")
        _integer(expected_epoch,0,MAX_GENERATION,"exact expected epoch required")
        _integer(max_prepare_ns,1,MAX_PREPARE_SECONDS * 1_000_000_000,"preselection budget must be at most 60 seconds")
        _require(type(cancellation) is PublicationCancellation,"original publication cancellation owner required")
        deadline=began/1_000_000_000+max_prepare_ns/1_000_000_000
        generation=None
        with self._writer:
            try:
                with self._lock:
                    self._owner()
                    _require((self._current,self._epoch)==(expected_generation,expected_epoch),
                             "stale generation or selection epoch")
                    _require(not cancellation.cancelled() and not cancellation.committed(),
                             "publication was cancelled or token was consumed")
                    _require(len(self._states)<self._max_live,"live generations remain held by their leases")
                    number=self._state["next"]
                    _require(number<MAX_GENERATION and self._epoch<MAX_GENERATION,"generation or epoch space exhausted")
                program=verify_program(candidate)
                proof=_equivalence(self._baseline,program.canonical_bytes,deadline)
                image=execution.prepare_macos_scalar_image(program.canonical_bytes,
                    clang=self._clang,sdk=self._sdk,scratch_parent=self._work,
                    timeout_seconds=_remaining(deadline,60))
                _require(image.evidence()["compiler"]==self._state["clang"],"publication compiler identity changed")
                with self._lock,cancellation._lock:
                    self._owner()
                    _require((self._current,self._epoch)==(expected_generation,expected_epoch),
                             "stale generation or selection epoch")
                    _require(not cancellation._event.is_set() and not cancellation._committed,
                             "publication cancelled before selection")
                    generation=self._retain(image,number,proof,baseline=False)
                    retained={0,number,*(n for n,g in self._states.items() if g.leases)}
                    state=deepcopy(self._state)
                    state.update(current=number,epoch=self._epoch+1,next=number+1,
                        versions=sorted([g.record for n,g in self._states.items() if n in retained]
                                        +[generation.record],key=lambda r:r["generation"]))
                    self._validate_state(state)
                    response={"generation":generation.info,"selection_epoch":state["epoch"],
                              "prepare_ns":time.monotonic_ns()-began,"max_prepare_ns":max_prepare_ns,
                              "budget_scope":"preselection proof, build, retention and final CAS check"}
                    self._commit_selection(state,generation,cancellation,deadline)
                    self._events.append({"event":"publish","generation":number,"epoch":self._epoch})
                    for n,g in list(self._states.items()):
                        if n not in (0,number):
                            g.retired=True
                            self._collect(g)
                    return response
            except BaseException as error:
                if generation is not None and not cancellation.committed() and not self._faulted:
                    try:
                        self._close_generation(generation)
                    except BaseException as failure:
                        error.add_note("unpublished generation close: "+repr(failure))
                    finally:
                        self._pending.pop(generation.info.generation,None)
                raise

    def lease(self):
        with self._lock:
            self._owner()
            generation=self._states[self._current]
            lease=MacOSGenerationLease(self,generation,self._epoch,self._lease_token)
            generation.leases+=1
            return lease

    def acquire_slot(self):
        return self.lease()

    def invoke_lease(self, lease, function, arguments, *, timeout_ms=20000):
        _require(type(lease) is MacOSGenerationLease and lease._runtime is self,
                 "lease belongs to another installation")
        return lease.call(function,arguments,timeout_ms=timeout_ms)

    def release_slot(self, lease):
        _require(type(lease) is MacOSGenerationLease and lease._runtime is self,
                 "lease belongs to another installation")
        lease.close()

    def call(self, function, arguments, *, timeout_ms=20000):
        with self.lease() as lease:
            return lease.call(function,arguments,timeout_ms=timeout_ms)

    def _call_generation(self, generation, function, arguments, timeout_ms):
        from .hia_agent_runner import run_native_batch
        _integer(timeout_ms,1,MAX_NATIVE_MS,"native budget must be 1..20000 milliseconds")
        deadline=time.monotonic()+timeout_ms/1000
        with self._lock:
            self._owner(allow_closed=True)
            _require(self._states.get(generation.info.generation) is generation and generation.leases>0,
                     "generation lease is no longer retained")
            _require(type(function) is str and function==generation.image.export,"unknown generation export")
            _require(type(arguments) in (tuple,list),"exact scalar arguments required")
            arguments=tuple(arguments)
        primary=None
        try:
            _require(execution._capture(generation.path)==(generation.image.artifact_bytes,generation.physical)
                     and execution._stamp(os.fstat(generation.fd))==generation.physical,
                     "held generation bytes or identity changed")
            remaining=int(_remaining(deadline,20)*1000)
            _require(remaining>0,"native deadline exhausted before owned runner")
            outcome=run_native_batch(generation.image.artifact_bytes,generation.image.signatures(),
                [{"function":function,"arguments":list(arguments)}],
                timeout_ms=remaining,memory_bytes=None,_mode=execution.MODE,
                _execution_inputs=generation.image,_temporary_root=self._work)
            value=outcome["report"]["observations"][0]["result"]
            output=outcome.pop("_execution_process_output")
            with self._lock:
                stdout=self._store.put(output["stdout"],"macos-slot-native-stdout",{"generation":generation.info.generation})
                stderr=self._store.put(output["stderr"],"macos-slot-native-stderr",{"generation":generation.info.generation})
                receipt=self._store.json({"profile":PROFILE,"generation":generation.info.as_dict(),
                    "function":function,"arguments":list(arguments),"outcome":outcome,"stdout":stdout,"stderr":stderr},
                    "macos-slot-invocation")
                self._events.append({"event":"invoke","generation":generation.info.generation,"receipt":receipt})
        except BaseException as error:
            primary=error
            raise
        finally:
            try:
                _require(execution._capture(generation.path)==(generation.image.artifact_bytes,generation.physical)
                         and execution._stamp(os.fstat(generation.fd))==generation.physical,
                         "held generation changed during call")
                with self._lock:
                    self._owner(allow_closed=True)
            except BaseException as error:
                if primary is None:raise
                primary.add_note("invocation closure: "+repr(error))
        _require(time.monotonic()<deadline,"native deadline expired before ordinary return")
        return value

    def rollback(self, *, expected_generation=None, expected_epoch=None):
        with self._writer,self._lock:
            self._owner()
            if expected_generation is not None or expected_epoch is not None:
                _integer(expected_generation,0,MAX_GENERATION,"exact rollback generation required")
                _integer(expected_epoch,0,MAX_GENERATION,"exact rollback epoch required")
                _require((expected_generation,expected_epoch)==(self._current,self._epoch),
                         "stale rollback generation or epoch")
            if self._current!=0:
                _require(self._epoch<MAX_GENERATION,"epoch space exhausted")
                state=deepcopy(self._state)
                state.update(current=0,epoch=self._epoch+1)
                decision=PublicationCancellation()
                with decision._lock:
                    self._commit_selection(state,self._states[0],decision,time.monotonic()+20)
                self._events.append({"event":"rollback","generation":0,"epoch":self._epoch})
                for n,g in list(self._states.items()):
                    if n:
                        g.retired=True
                        self._collect(g)
            return self._states[0].info

    def _close_generation(self, generation):
        if generation.fd is not None:
            fd,generation.fd=generation.fd,None
            os.close(fd)

    def _collect(self, generation):
        if generation.retired and generation.leases==0:
            try:
                self._close_generation(generation)
            except BaseException as error:
                self._cleanup_errors.append("generation "+str(generation.info.generation)+": "+repr(error))
                raise
            finally:
                self._states.pop(generation.info.generation,None)

    def _release(self, generation):
        with self._lock:
            _require(self._pid==os.getpid() and generation.leases>0, "lease release owner differs")
            generation.leases-=1
            primary=None
            try:
                self._collect(generation)
            except BaseException as error:
                primary=error
            if self._closed and not any(g.leases for g in self._states.values()):
                try:
                    self._dispose()
                except BaseException as error:
                    if primary is None:primary=error
                    else:primary.add_note("owner disposal: "+repr(error))
            if primary is not None:raise primary

    def snapshot(self):
        with self._lock:
            _require(self._pid==os.getpid(),"snapshot belongs to another process")
            if not self._disposed:self._owner(allow_closed=True)
            return {"schema":PROFILE,"root":str(self._root),"closed":self._closed,
                    "current_generation":None if self._closed else self._current,"selection_epoch":self._epoch,
                    "generations":[{**g.info.as_dict(),"active_leases":g.leases,"retired":g.retired,
                                   "held_executable_descriptor":g.fd is not None}
                                   for _,g in sorted(self._states.items())],
                    "recent_events":deepcopy(list(self._events)),"cleanup_errors":list(self._cleanup_errors),
                    "claims":{"private_exact_executable_generations":True,"per_call_generation_snapshot":True,
                              "future_calls_only":True,"in_process_loaded_library":False,"sealed_memfd":False,
                              "linux_address_space_limit":False,"arbitrary_state_migration":False,
                              "recovery_requires_fresh_proof_and_exact_rebuild":True,
                              "old_process_leases_restored":False,"agent_catalog_adoption_enabled":False}}

    def _dispose(self):
        errors=[]
        seen=set()
        for generation in list(self._states.values())+list(self._pending.values()):
            if id(generation) in seen:continue
            seen.add(id(generation))
            try:self._close_generation(generation)
            except BaseException as error:errors.append(error)
        self._states.clear();self._pending.clear()
        if self._store is not None:
            store,self._store=self._store,None
            for close in ((store.execution_budgets.close,store.db.close) if self._owns_store else ()):
                try:close()
                except BaseException as error:errors.append(error)
        for field in ("_lock_fd","_root_fd"):
            fd=getattr(self,field,None);setattr(self,field,None)
            if fd is not None:
                try:os.close(fd)
                except BaseException as error:errors.append(error)
        with _OWNERS_LOCK:
            if self._owner_key is not None and _OWNERS.get(self._owner_key) is self:
                _OWNERS.pop(self._owner_key)
        self._disposed=True
        self._cleanup_errors.extend(repr(x) for x in errors)
        if errors:
            for error in errors[1:]:errors[0].add_note("additional close failure: "+repr(error))
            raise errors[0]

    def _abort(self, error):
        self._closed=True
        try:self._dispose()
        except BaseException as failure:error.add_note("installation cleanup: "+repr(failure))

    def close(self):
        with self._writer,self._lock:
            _require(self._pid==os.getpid(),"forked process cannot close original installation")
            if self._disposed:return
            self._closed=True
            errors=[]
            for generation in list(self._states.values()):
                generation.retired=True
                try:self._collect(generation)
                except BaseException as error:errors.append(error)
            if not any(g.leases for g in self._states.values()):
                try:self._dispose()
                except BaseException as error:errors.append(error)
            if errors:
                for error in errors[1:]:errors[0].add_note("additional close failure: "+repr(error))
                raise errors[0]

    def __enter__(self):
        with self._lock:self._owner()
        return self

    def __exit__(self,*unused):
        self.close()

    def __copy__(self):
        raise MacOSSlotRejected("runtime has one installation owner")

    def __deepcopy__(self,memo):
        return self.__copy__()
