"""Frozen, domain-bound deadlines; service integration is a separate change.

Linux CLOCK_BOOTTIME is the first implemented clock profile. No fallback to
wall time or implicit migration of a deadline is permitted by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys
import threading
import time

UINT64_MAX = (1 << 64) - 1
PROFILE = "hepta.hia.context-clock.linux-boottime.v1"
ANCHOR_SCHEMA = "hepta.hia.context-clock-anchor.v1"


class ContextClockRejected(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _reject(code, message):
    raise ContextClockRejected(code, message)


def _uint(value, name):
    if type(value) is not int or not 0 <= value <= UINT64_MAX:
        _reject("E_HIA_CLOCK_RANGE", name + " must be an unsigned 64-bit integer")
    return value


def _wall(value):
    if type(value) is not int or not -(1 << 63) <= value < (1 << 63):
        _reject("E_HIA_CLOCK_RANGE", "wall observation must be a signed 64-bit integer")
    return value


def _text(value, name, maximum):
    if (type(value) is not str or not 1 <= len(value) <= maximum
            or not value.isascii() or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        _reject("E_HIA_CLOCK_IDENTITY", name + " must be bounded printable ASCII")
    return value


def _sha(value):
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        _reject("E_HIA_CLOCK_IDENTITY", "context digest must be canonical SHA256 text")
    return value


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


@dataclass(frozen=True)
class ClockSample:
    profile: str
    domain: str
    ticks_ns: int
    wall_ns: int

    def checked(self):
        _text(self.profile, "clock profile", 128)
        _text(self.domain, "clock domain", 1024)
        _uint(self.ticks_ns, "clock sample")
        _wall(self.wall_ns)
        return self


@dataclass(frozen=True)
class ContextAnchor:
    context_id: str
    context_sha256: str
    clock_profile: str
    clock_domain: str
    origin_ns: int
    budget_ns: int
    deadline_ns: int
    sampled_wall_ns: int

    @classmethod
    def freeze(cls, context_id, context_sha256, budget_ms, sample):
        if type(sample) is not ClockSample:
            _reject("E_HIA_CLOCK_SAMPLE", "a clock sample is required")
        sample.checked()
        _uint(budget_ms, "context budget milliseconds")
        if budget_ms > UINT64_MAX // 1_000_000:
            _reject("E_HIA_CLOCK_RANGE", "context nanosecond budget overflows")
        budget_ns = budget_ms * 1_000_000
        if sample.ticks_ns > UINT64_MAX - budget_ns:
            _reject("E_HIA_CLOCK_RANGE", "context deadline overflows")
        return cls(context_id, context_sha256, sample.profile, sample.domain,
                   sample.ticks_ns, budget_ns, sample.ticks_ns + budget_ns,
                   sample.wall_ns).checked()

    def checked(self):
        _text(self.context_id, "context ID", 192)
        _sha(self.context_sha256)
        _text(self.clock_profile, "clock profile", 128)
        _text(self.clock_domain, "clock domain", 1024)
        for name in ("origin_ns", "budget_ns", "deadline_ns"):
            _uint(getattr(self, name), name)
        _wall(self.sampled_wall_ns)
        if self.origin_ns > UINT64_MAX - self.budget_ns or self.deadline_ns != self.origin_ns + self.budget_ns:
            _reject("E_HIA_CLOCK_BINDING", "deadline differs from its frozen origin and budget")
        return self

    def document(self):
        self.checked()
        return {"schema": ANCHOR_SCHEMA, **self.__dict__}

    @classmethod
    def from_document(cls, value):
        if type(value) is not dict or set(value) != {"schema", *cls.__dataclass_fields__} or value["schema"] != ANCHOR_SCHEMA:
            _reject("E_HIA_CLOCK_BINDING", "invalid frozen anchor fields")
        return cls(**{key: value[key] for key in cls.__dataclass_fields__}).checked()

    def remaining_ns(self, sample):
        self.checked()
        if type(sample) is not ClockSample:
            _reject("E_HIA_CLOCK_SAMPLE", "a clock sample is required")
        sample.checked()
        if (sample.profile, sample.domain) != (self.clock_profile, self.clock_domain):
            _reject("E_HIA_CLOCK_DOMAIN", "context deadline cannot migrate between clock domains")
        if sample.ticks_ns < self.origin_ns:
            _reject("E_HIA_CLOCK_REGRESSION", "clock sample precedes the frozen context")
        return max(0, self.deadline_ns - sample.ticks_ns)


def _bounded_read(path, limit):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        _reject("E_HIA_CLOCK_DOMAIN", "clock domain source exceeds its bound")
    return raw.decode("ascii", errors="strict")


class LinuxBootClock:
    """Read CLOCK_BOOTTIME between two boot/time-namespace observations.

    Missing evidence, namespace changes and unavailable clocks refuse. These
    methods do not change a system clock, namespace, offset or kernel setting.
    """
    def _thread(self):
        # The proc mount may expose a different PID view from getpid/gettid.
        # Linux routes /proc/TID through proc_pid_lookup's tgid-style table;
        # /proc/PID/task/TID (the thread-self target) has a different table.
        link = os.readlink("/proc/thread-self")
        if type(link) is not str or re.fullmatch(r"[1-9][0-9]{0,9}/task/[1-9][0-9]{0,9}", link) is None:
            _reject("E_HIA_CLOCK_DOMAIN", "calling-thread proc link is malformed")
        process, _, thread = link.split("/")
        if int(process) > 2147483647 or int(thread) > 2147483647:
            _reject("E_HIA_CLOCK_DOMAIN", "calling-thread proc identity is outside its bound")
        return link, "/proc/" + thread

    def _namespaces(self, held_namespace, thread):
        if self._thread() != thread:
            _reject("E_HIA_CLOCK_DOMAIN", "calling-thread proc identity changed")
        expected = (held_namespace.st_dev, held_namespace.st_ino)
        for path in ("/proc/thread-self/ns/time", thread[1] + "/ns/time",
                     thread[1] + "/ns/time_for_children", "/proc/thread-self/ns/time_for_children"):
            observed = os.stat(path)
            if (observed.st_dev, observed.st_ino) != expected:
                _reject("E_HIA_CLOCK_DOMAIN", "current and future-child time namespace identities differ")
        if self._thread() != thread:
            _reject("E_HIA_CLOCK_DOMAIN", "calling-thread proc identity changed during namespace checks")

    def _domain(self, held_namespace, thread=None):
        thread = self._thread() if thread is None else thread
        self._namespaces(held_namespace, thread)
        boot = _bounded_read("/proc/sys/kernel/random/boot_id", 80).strip()
        if re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", boot) is None:
            _reject("E_HIA_CLOCK_DOMAIN", "boot ID is unavailable or malformed")
        offsets = {}
        # proc_timens_show_offsets reads time_ns_for_children, so both current
        # and future-child identities must equal the held current namespace.
        for line in _bounded_read(thread[1] + "/timens_offsets", 512).splitlines():
            fields = line.split()
            if len(fields) != 3 or fields[0] not in {"monotonic", "boottime"} or fields[0] in offsets:
                _reject("E_HIA_CLOCK_DOMAIN", "time namespace offsets are malformed")
            if re.fullmatch(r"-?[0-9]+", fields[1]) is None or re.fullmatch(r"[0-9]+", fields[2]) is None:
                _reject("E_HIA_CLOCK_DOMAIN", "time namespace offset integers are malformed")
            sec, nano = int(fields[1]), int(fields[2])
            if not -(1 << 63) <= sec < (1 << 63) or not 0 <= nano < 1_000_000_000:
                _reject("E_HIA_CLOCK_DOMAIN", "time namespace offset is outside the profile")
            offsets[fields[0]] = [sec, nano]
        if set(offsets) != {"monotonic", "boottime"}:
            _reject("E_HIA_CLOCK_DOMAIN", "time namespace offsets are incomplete")
        self._namespaces(held_namespace, thread)
        # Thread/process IDs validate this read but are not a clock domain:
        # contexts may be consumed by another thread in the same namespace.
        return _wire({"boot_id": boot, "namespace_dev": held_namespace.st_dev,
                      "namespace_ino": held_namespace.st_ino, "offsets": offsets})

    def sample(self):
        if not sys.platform.startswith("linux") or not hasattr(time, "CLOCK_BOOTTIME"):
            _reject("E_HIA_CLOCK_UNSUPPORTED", "Linux CLOCK_BOOTTIME profile is unavailable")
        descriptor = None
        try:
            thread = self._thread()
            descriptor = os.open("/proc/thread-self/ns/time", os.O_RDONLY | os.O_CLOEXEC)
            namespace = os.fstat(descriptor)
            before = self._domain(namespace, thread)
            ticks = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
            wall = time.time_ns()
            after = self._domain(namespace, thread)
        except (OSError, UnicodeError, OverflowError) as error:
            raise ContextClockRejected("E_HIA_CLOCK_UNAVAILABLE", "clock domain could not be observed") from error
        finally:
            if descriptor is not None:
                os.close(descriptor)
        if before != after:
            _reject("E_HIA_CLOCK_DOMAIN", "clock domain changed while sampling")
        return ClockSample(PROFILE, before, ticks, wall).checked()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS context_clock_anchors (
 context_id TEXT PRIMARY KEY, context_sha256 TEXT NOT NULL,
 anchor_json TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('pending','ready','fenced')),
 last_sample_ns TEXT NOT NULL, reason TEXT
);
CREATE TRIGGER IF NOT EXISTS context_clock_anchor_immutable
BEFORE UPDATE OF context_id,context_sha256,anchor_json ON context_clock_anchors
BEGIN SELECT RAISE(ABORT,'context clock anchor is immutable'); END;
CREATE TABLE IF NOT EXISTS context_clock_observations (
 context_id TEXT PRIMARY KEY, token TEXT NOT NULL,
 operation TEXT NOT NULL CHECK(operation IN ('admit','observe'))
);
"""


class ContextClockJournal:
    """Explicit three-phase admission on a caller-owned SQLite connection.

    Reserve context plus pending anchor atomically, create the execution budget
    OUTSIDE that transaction, then make the same anchor ready. Pending anchors
    never authorize execution and are never resumed implicitly. An old context
    without an anchor is refused, rather than receiving a restarted deadline.

    Each method requires an idle connection; integration must not call it from
    an existing slot/replay transaction. Platform clocks are sampled only after
    the SQLite writer lock orders concurrent observations of this journal.

    Every observation first commits its intent in a separate transaction. If
    sampling, final storage or process recovery is interrupted, the retained
    intent refuses further use of that context. It is never taken over or
    removed implicitly. A final commit either retains the intent or stores the
    checked sample/fence while clearing it atomically. Thus an ambiguous final
    commit cannot forget a bad observation and leave a reusable ready context.

    Returned remaining time describes the recorded sample. Consumers must also
    enforce the immutable absolute deadline across dispatch and publication.
    """
    def __init__(self, connection, clock, *, lock=None):
        self.db, self.clock = connection, clock
        self.lock = threading.RLock() if lock is None else lock
        self._connection_broken = False
        # Shared official connections must pass their existing transaction lock.
        with self.lock:
            if self.db.in_transaction:
                _reject("E_HIA_CLOCK_TRANSACTION", "clock schema requires an idle official connection")
            self.db.executescript(SCHEMA_SQL)

    @contextmanager
    def _transaction(self):
        with self.lock:
            if self._connection_broken:
                _reject("E_HIA_CLOCK_STORAGE", "clock journal connection requires explicit reopening")
            if self.db.in_transaction:
                _reject("E_HIA_CLOCK_TRANSACTION", "clock admission cannot nest in another transaction")
            self.db.execute("BEGIN IMMEDIATE")
            committing = False
            try:
                yield
                committing = True
                self.db.commit()
            except BaseException as error:
                if committing:
                    self._connection_broken = True
                try:
                    if self.db.in_transaction:
                        self.db.rollback()
                except BaseException as cleanup_error:
                    self._connection_broken = True
                    error.add_note("clock journal rollback failed: " + type(cleanup_error).__name__)
                raise

    def reserve_pending(self, anchor, artifact_json):
        if type(anchor) is not ContextAnchor:
            _reject("E_HIA_CLOCK_BINDING", "a frozen anchor is required")
        anchor.checked()
        if type(artifact_json) is not str or len(artifact_json.encode("utf-8")) > 8192:
            _reject("E_HIA_CLOCK_BINDING", "context artifact reference is invalid")
        with self._transaction():
            self.db.execute("INSERT INTO contexts(id,sha256,artifact,created_ns,attempts) VALUES(?,?,?,?,0)",
                (anchor.context_id, anchor.context_sha256, artifact_json, str(anchor.sampled_wall_ns)))
            self.db.execute("INSERT INTO context_clock_anchors VALUES(?,?,?,'pending',?,NULL)",
                (anchor.context_id, anchor.context_sha256, _wire(anchor.document()), str(anchor.origin_ns)))

    def _bound(self, context_id, context_sha256):
        _text(context_id, "context ID", 192)
        _sha(context_sha256)
        row = self.db.execute("SELECT a.context_sha256,a.anchor_json,a.state,a.last_sample_ns,a.reason,c.sha256 "
            "FROM context_clock_anchors a JOIN contexts c ON c.id=a.context_id WHERE a.context_id=?", (context_id,)).fetchone()
        if row is None:
            _reject("E_HIA_CLOCK_UNBOUND", "context has no retained clock anchor")
        if row[0] != context_sha256 or row[5] != context_sha256:
            _reject("E_HIA_CLOCK_BINDING", "context and clock anchor identities differ")
        try:
            anchor = ContextAnchor.from_document(json.loads(row[1]))
            if row[1] != _wire(anchor.document()):
                _reject("E_HIA_CLOCK_BINDING", "anchor encoding is not canonical")
            if type(row[3]) is not str or re.fullmatch(r"0|[1-9][0-9]{0,19}", row[3]) is None:
                _reject("E_HIA_CLOCK_BINDING", "last clock sample is not canonical")
            last = _uint(int(row[3]), "last clock sample")
        except (TypeError, json.JSONDecodeError) as error:
            raise ContextClockRejected("E_HIA_CLOCK_BINDING", "stored clock anchor is malformed") from error
        if (anchor.context_id, anchor.context_sha256) != (context_id, context_sha256) or last < anchor.origin_ns:
            _reject("E_HIA_CLOCK_BINDING", "stored clock anchor differs from its context")
        return anchor, row[2], last, row[4]

    def _fence(self, context_id, reason):
        self.db.execute("UPDATE context_clock_anchors SET state='fenced',reason=? WHERE context_id=?", (reason, context_id))

    def _sample(self, anchor, last):
        try:
            sample = self.clock.sample()
        except ContextClockRejected:
            raise
        except Exception as error:
            raise ContextClockRejected("E_HIA_CLOCK_UNAVAILABLE", "clock provider failed") from error
        remaining = anchor.remaining_ns(sample)
        if sample.ticks_ns < last:
            _reject("E_HIA_CLOCK_REGRESSION", "clock sample precedes a retained observation")
        return sample, remaining

    def _claim_observation(self, context_id, context_sha256, operation):
        if operation not in {"admit", "observe"}:
            _reject("E_HIA_CLOCK_STATE", "unknown clock observation operation")
        with self._transaction():
            anchor, state, last, reason = self._bound(context_id, context_sha256)
            prior = self.db.execute(
                "SELECT token FROM context_clock_observations WHERE context_id=?", (context_id,)).fetchone()
            if prior is not None:
                _reject("E_HIA_CLOCK_INCOMPLETE", "a prior clock observation has no durable completion")
            if operation == "admit":
                if state != "pending":
                    _reject("E_HIA_CLOCK_STATE", "only a pending anchor can become ready")
            elif state == "pending":
                _reject("E_HIA_CLOCK_PENDING", "pending context cannot authorize execution")
            elif state == "fenced":
                if reason != "E_HIA_BUDGET":
                    _reject("E_HIA_CLOCK_FENCED", "context has been durably fenced")
                return None
            elif state != "ready":
                _reject("E_HIA_CLOCK_STATE", "invalid clock anchor state")
            token = os.urandom(16).hex()
            self.db.execute("INSERT INTO context_clock_observations VALUES(?,?,?)",
                            (context_id, token, operation))
        return token, anchor, state, last

    def _owned_observation(self, context_id, context_sha256, operation, claim):
        token, anchor, state, last = claim
        row = self.db.execute(
            "SELECT token,operation FROM context_clock_observations WHERE context_id=?", (context_id,)).fetchone()
        current = self._bound(context_id, context_sha256)
        if row is None or tuple(row) != (token, operation) or current[:3] != (anchor, state, last):
            _reject("E_HIA_CLOCK_BINDING", "clock observation ownership or retained anchor changed")
        return anchor, last

    def _finish_observation(self, context_id, claim):
        changed = self.db.execute("DELETE FROM context_clock_observations WHERE context_id=? AND token=?",
                                  (context_id, claim[0])).rowcount
        if changed != 1:
            _reject("E_HIA_CLOCK_BINDING", "clock observation lost its durable owner")

    def make_ready(self, context_id, context_sha256):
        failure = None
        with self.lock:
            claim = self._claim_observation(context_id, context_sha256, "admit")
            with self._transaction():
                anchor, last = self._owned_observation(context_id, context_sha256, "admit", claim)
                budget = self.db.execute("SELECT used_native_ns,owner FROM execution_budgets WHERE context_id=?", (context_id,)).fetchone()
                try:
                    if budget is None or tuple(budget) != ("0", None):
                        _reject("E_HIA_CLOCK_BUDGET_BINDING", "new context has no unused unowned execution budget")
                    sample, remaining = self._sample(anchor, last)
                    if remaining == 0:
                        _reject("E_HIA_BUDGET", "context expired before admission completed")
                except ContextClockRejected as error:
                    self._fence(context_id, error.code)
                    failure = error
                else:
                    self.db.execute("UPDATE context_clock_anchors SET state='ready',last_sample_ns=? WHERE context_id=? AND state='pending'",
                                    (str(sample.ticks_ns), context_id))
                self._finish_observation(context_id, claim)
        # Raise only after the short transaction commits the fence.
        if failure is not None:
            raise failure

    def remaining_ns(self, context_id, context_sha256):
        failure, remaining = None, 0
        with self.lock:
            claim = self._claim_observation(context_id, context_sha256, "observe")
            if claim is None:
                return 0
            with self._transaction():
                anchor, last = self._owned_observation(context_id, context_sha256, "observe", claim)
                try:
                    sample, remaining = self._sample(anchor, last)
                except ContextClockRejected as error:
                    self._fence(context_id, error.code)
                    failure = error
                else:
                    if remaining == 0:
                        self._fence(context_id, "E_HIA_BUDGET")
                    self.db.execute("UPDATE context_clock_anchors SET last_sample_ns=? WHERE context_id=?",
                                    (str(sample.ticks_ns), context_id))
                self._finish_observation(context_id, claim)
        if failure is not None:
            raise failure
        return remaining

    def remaining_ms(self, context_id, context_sha256):
        return self.remaining_ns(context_id, context_sha256) // 1_000_000
