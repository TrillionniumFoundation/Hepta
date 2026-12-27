"""Candidate transaction-owned observations for one reserved adoption request.

This module does not wire an Agent service, run a selected image, or authorize
an execution profile. The caller must retain the existing profile, proof,
live-generation and native protocol checks. Context rollback and invocation
leases are deliberately outside this adoption-only interface.

The frozen v3 journal and its clock provider are unchanged. A separate intent
commit precedes the effect transaction on the SAME official connection and
RLock. Within that transaction, the token samples the original absolute
deadline without another BEGIN or COMMIT. A precommit sample is an observation
before SQLite COMMIT, not a guarantee about COMMIT's physical completion time.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
import re
import sqlite3
import threading

from .hia_context_clock import (
    ContextAnchor, ContextClockJournal, ContextClockRejected,
    SCHEMA_SQL as JOURNAL_SCHEMA_SQL,
    _reject, _sha, _text, _uint, _wire,
)

SCHEMA = "hepta.hia.context-clock-atomic-adoption.v1"
MAX_RESPONSE_BYTES = 8 * 1024 * 1024

SCHEMA_STATEMENTS = (
    """CREATE TABLE IF NOT EXISTS context_clock_atomic_scopes (
      request_key TEXT PRIMARY KEY, request_digest TEXT NOT NULL,
      tool TEXT NOT NULL CHECK(tool='hia_adopt'), request_started_ns TEXT NOT NULL,
      context_id TEXT NOT NULL, context_sha256 TEXT NOT NULL,
      token TEXT NOT NULL UNIQUE, anchor_json TEXT NOT NULL,
      base_sample_ns TEXT NOT NULL,
      state TEXT NOT NULL CHECK(state IN ('intent','committed','fenced')),
      final_sample_ns TEXT, sample_count INTEGER NOT NULL DEFAULT 0,
      reason TEXT, response TEXT, response_sha256 TEXT,
      inline_ack_required INTEGER NOT NULL CHECK(inline_ack_required IN (0,1)),
      inline_ack_returned INTEGER NOT NULL DEFAULT 0
        CHECK(inline_ack_returned IN (0,1))
    )""",
    """CREATE TRIGGER IF NOT EXISTS context_clock_atomic_binding_immutable
    BEFORE UPDATE OF request_key,request_digest,tool,request_started_ns,
      context_id,context_sha256,token,anchor_json,base_sample_ns,
      inline_ack_required ON context_clock_atomic_scopes
    BEGIN SELECT RAISE(ABORT,'atomic clock request binding is immutable'); END""",
)


class AtomicClockUsageError(RuntimeError):
    """An internal scope contract failed; do not turn it into a domain reply."""
    code = "E_HIA_CLOCK_ATOMIC_USAGE"


class AtomicClockIncomplete(RuntimeError):
    """The effect rolled back, but its original durable intent remains.

The original request must be observed, never implicitly retried. This is not a
ValueError/domain rejection: native FINISH, terminal response and cost writes
must not run after an interrupted effect/ACK interval.
"""
    code = "E_HIA_CLOCK_ATOMIC_INCOMPLETE"


class AtomicClockFenced(RuntimeError):
    """Known rollback and a separate, confirmed fence commit completed.

No request terminal response is invented. In particular, a native inline ACK
may have returned before the precommit clock refusal. Existing Store v2
BaseException handling must suppress FINISH/response/cost finalization.
"""
    code = "E_HIA_CLOCK_ATOMIC_FENCED"

    def __init__(self, reason):
        super().__init__("atomic adoption rolled back and its clock was fenced")
        self.clock_reason = reason


@dataclass(frozen=True)
class AtomicRequest:
    request_key: str
    request_digest: str
    context_id: str
    context_sha256: str
    tool: str = "hia_adopt"
    inline_ack_required: bool = False

    def checked(self):
        _text(self.request_key, "request key", 512)
        _sha(self.request_digest)
        _text(self.context_id, "context ID", 192)
        _sha(self.context_sha256)
        if self.tool != "hia_adopt" or type(self.inline_ack_required) is not bool:
            raise AtomicClockUsageError("only an explicitly reserved adoption request is supported")
        return self


def _canonical_ticks(value):
    if type(value) is not str or re.fullmatch(r"0|[1-9][0-9]{0,19}", value) is None:
        _reject("E_HIA_CLOCK_BINDING", "stored atomic ticks are not canonical")
    return _uint(int(value), "stored atomic clock sample")


def _response_wire(value):
    if type(value) is not bytes or not 0 < len(value) <= MAX_RESPONSE_BYTES:
        raise AtomicClockUsageError("exact bounded UTF-8 response bytes are required")
    try:
        text = value.decode("utf-8", errors="strict")
    except UnicodeError as error:
        raise AtomicClockUsageError("response bytes are not UTF-8") from error
    return text, sha256(value).hexdigest()


def _store_contract(store):
    for name in ("transaction", "_require_transaction_connection", "_invalidate_transaction"):
        if not callable(getattr(store, name, None)):
            raise AtomicClockUsageError("official Store v2 transaction contract is required")


def _ordinary_schema_statements():
    """Split only the frozen DDL using SQLite's parser; never executescript.

executescript may commit a pending transaction. Each of the three fixed v3
statements is instead executed under the one official schema transaction.
"""
    statements, pending = [], ""
    for line in JOURNAL_SCHEMA_SQL.splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            statements.append(pending)
            pending = ""
    if pending.strip() or len(statements) != 3:
        raise AtomicClockUsageError("frozen journal schema statement boundary differs")
    return tuple(statements)


class StoreBoundClockJournal(ContextClockJournal):
    """v3 operations with all SQL transactions delegated to the official Store.

The inherited anchor/provider/admission/observation code is unchanged.
This adapter is required for ordinary observations in a combined service:
an uncertain clock transaction must set the same unusable-store guard as an
uncertain slot transaction. It supplies no implicit atomic-token routing.
"""
    def __init__(self, store, clock):
        _store_contract(store)
        self.store = store
        self.db, self.lock, self.clock = store.db, store.lock, clock
        self._connection_broken = False
        with self._transaction():
            for statement in _ordinary_schema_statements():
                self.db.execute(statement)

    @contextmanager
    def _transaction(self):
        with self.lock:
            self.store._require_transaction_connection()
            if self.db is not self.store.db or self.lock is not self.store.lock:
                raise AtomicClockUsageError("ordinary clock connection or lock identity changed")
            if self._connection_broken:
                self.store._invalidate_transaction(
                    AtomicClockUsageError("clock journal has an unresolved transaction"), "clock journal")
            if self.db.in_transaction:
                _reject("E_HIA_CLOCK_TRANSACTION", "ordinary clock observation cannot nest in an effect")
            try:
                with self.store.transaction():
                    yield
            finally:
                if getattr(self.store, "_transaction_unknown", False):
                    self._connection_broken = True


class AtomicObservationScope:
    """Only its owning thread, request, context and SQL transaction may sample.

Instances are provided by AtomicClockCoordinator.effect; constructing an
object does not grant authority. Python-private fields are a cooperative
internal API, not a sandbox against arbitrary mutation by trusted host code.
"""
    def __init__(self, coordinator, request, claim, request_started_ns):
        self._coordinator = coordinator
        self.request = request
        self._claim = claim
        self._request_started_ns = request_started_ns
        self.anchor = claim[1]
        self._last = claim[3]
        self._thread = threading.get_ident()
        self._active = False
        self._failure = None
        self._sample_inflight = False
        self._sample_uncertain = False
        self._samples = 0
        self._response = None
        self._response_sha256 = None
        self._ack_returned = False
        self._ack_attempted = False
        self._ack_inflight = False
        self._ack_uncertain = False
        self._transaction_lost = False
        self._savepoint = "clock_atomic_" + claim[0]

    def _uncertain(self):
        return (self._sample_uncertain or self._sample_inflight
                or self._ack_uncertain or self._ack_inflight
                or (self._ack_attempted and not self._ack_returned))

    def _require(self, *, _ack_completion=False):
        owner = self._coordinator
        if (not self._active or owner._active is not self
                or self._thread != threading.get_ident()):
            raise AtomicClockUsageError("scope is inactive, foreign, or owned by another thread")
        owner._guard()
        if not owner.db.in_transaction:
            self._transaction_lost = True
            raise AtomicClockUsageError("scope requires its live official effect transaction")
        if self._transaction_lost:
            raise AtomicClockUsageError("scope's original transaction boundary was lost")
        # An interruption may be caught by hosted code. Its unresolved sample
        # cannot be erased by a later successful sample or a known clock fault.
        if self._sample_uncertain or self._sample_inflight:
            self._sample_uncertain = True
            raise AtomicClockIncomplete("an earlier clock sample has no confirmed completion")
        if self._ack_uncertain or (not _ack_completion and
                (self._ack_inflight or (self._ack_attempted and not self._ack_returned))):
            self._ack_uncertain = True
            raise AtomicClockIncomplete("an earlier inline ACK attempt has no confirmed completion")
        if _ack_completion and not (self._ack_attempted and self._ack_inflight):
            raise AtomicClockUsageError("only the current ACK call may complete its observation")
        owner.journal._owned_observation(
            self.request.context_id, self.request.context_sha256, "observe", self._claim)
        owner._owned_atomic_row(self)
        if self._failure is not None:
            raise self._failure

    def _sample(self):
        self._require()
        self._sample_inflight = True
        try:
            sample, remaining = self._coordinator.journal._sample(self.anchor, self._last)
            self._last = sample.ticks_ns
            self._samples += 1
            if remaining == 0:
                _reject("E_HIA_BUDGET", "original context deadline has expired")
        except ContextClockRejected as error:
            # Latch the refusal: a caller cannot catch it and commit the effect.
            self._failure = error
            if not self._sample_uncertain:
                self._sample_inflight = False
            raise
        except BaseException:
            self._sample_uncertain = True
            raise
        else:
            self._sample_inflight = False
            return remaining

    def remaining_ns(self, context_id, context_sha256):
        if (context_id, context_sha256) != (self.request.context_id, self.request.context_sha256):
            raise AtomicClockUsageError("remaining time requested for another context")
        return self._sample()

    def remaining_ms(self, context_id, context_sha256):
        return self.remaining_ns(context_id, context_sha256) // 1_000_000

    @property
    def absolute_deadline(self):
        self._require()
        return (self.anchor.clock_profile, self.anchor.clock_domain, self.anchor.deadline_ns)

    def bind_response(self, exact_wire):
        """Confirm the caller's existing response UPDATE; do not render or write it."""
        self._require()
        if self._response is not None:
            raise AtomicClockUsageError("an atomic response cannot be rebound")
        text, digest = _response_wire(exact_wire)
        self._coordinator._request_row(self.request, self._request_started_ns,
                                       expected_state="completed", response=text)
        self._response, self._response_sha256 = text, digest

    def acknowledge_inline(self, existing_ack_callback):
        """Run the existing validated ACK callback after the exact SQL UPDATE.

The callback, its native-step wrapper and expected return validation remain
the caller's responsibility. No new protocol decision or target is supplied
here. This method records only that that callback returned without raising.
"""
        self._require()
        if (not self.request.inline_ack_required or self._response is None
                or self._ack_attempted or not callable(existing_ack_callback)):
            raise AtomicClockUsageError("inline ACK must follow exactly one bound response")
        # Mark the attempt before entering a callback which may advance its
        # native/session state and then raise. No retry is authorized here.
        self._ack_attempted = True
        self._ack_inflight = True
        try:
            result = existing_ack_callback()
            self._require(_ack_completion=True)
            self._coordinator._request_row(self.request, self._request_started_ns,
                                           expected_state="completed", response=self._response)
        except BaseException:
            self._ack_uncertain = True
            raise
        else:
            self._ack_returned = True
            self._ack_inflight = False
            return result


class AtomicClockCoordinator:
    """One official Store v2 connection and its existing RLock, no shadow DB.

Store supplies transaction(), _require_transaction_connection(), and
_invalidate_transaction(). Every transaction here uses those methods, so an
unknown COMMIT/ROLLBACK poisons the store before a domain error handler can
write. Reopening creates new objects; no method clears the unusable marker.
"""
    def __init__(self, store, journal):
        if not isinstance(journal, ContextClockJournal):
            raise AtomicClockUsageError("the frozen context clock journal is required")
        _store_contract(store)
        if store.db is not journal.db or store.lock is not journal.lock:
            raise AtomicClockUsageError("clock and effect must share the exact connection and RLock")
        self.store, self.journal = store, journal
        self.db, self.lock = store.db, store.lock
        self._active = None
        with self.lock, self._transaction():
            for statement in SCHEMA_STATEMENTS:
                self.db.execute(statement)

    def _guard(self):
        self.store._require_transaction_connection()
        if (self.store.db is not self.db or self.journal.db is not self.db
                or self.store.lock is not self.lock or self.journal.lock is not self.lock):
            raise AtomicClockUsageError("official connection or lock identity changed")
        if self.journal._connection_broken:
            # A previous v3 standalone observation may have an unknown outcome.
            # Promote that state to the Store guard before constructing replies.
            self.store._invalidate_transaction(
                AtomicClockUsageError("clock journal has an unresolved transaction"), "clock journal")

    @contextmanager
    def _transaction(self):
        self._guard()
        try:
            with self.store.transaction():
                yield
        finally:
            if getattr(self.store, "_transaction_unknown", False):
                self.journal._connection_broken = True

    def _request_row(self, request, started=None, *, expected_state, response):
        row = self.db.execute(
            "SELECT digest,tool,state,response,started_ns FROM requests WHERE key=?",
            (request.request_key,)).fetchone()
        if (row is None or row[0] != request.request_digest or row[1] != request.tool
                or row[2] != expected_state or row[3] != response
                or (started is not None and row[4] != started)):
            _reject("E_HIA_CLOCK_REQUEST_BINDING", "original reserved request identity or response changed")
        _canonical_ticks(row[4])
        return row[4]

    def _claim(self, request):
        with self._transaction():
            started = self._request_row(request, expected_state="running", response=None)
            anchor, state, last, reason = self.journal._bound(request.context_id, request.context_sha256)
            if state != "ready":
                _reject("E_HIA_CLOCK_STATE", "only the original ready context may enter adoption")
            if self.db.execute("SELECT token FROM context_clock_observations WHERE context_id=?",
                               (request.context_id,)).fetchone() is not None:
                _reject("E_HIA_CLOCK_INCOMPLETE", "a prior observation requires explicit reconciliation")
            if self.db.execute("SELECT token FROM context_clock_atomic_scopes WHERE request_key=?",
                               (request.request_key,)).fetchone() is not None:
                _reject("E_HIA_CLOCK_INCOMPLETE", "this atomic request already has a retained record")
            token = os.urandom(16).hex()
            claim = token, anchor, state, last
            self.db.execute("INSERT INTO context_clock_observations VALUES(?,?,'observe')",
                            (request.context_id, token))
            self.db.execute("""INSERT INTO context_clock_atomic_scopes
                (request_key,request_digest,tool,request_started_ns,context_id,context_sha256,
                 token,anchor_json,base_sample_ns,state,inline_ack_required)
                VALUES(?,?,?,?,?,?,?,?,?,'intent',?)""",
                (request.request_key, request.request_digest, request.tool, started,
                 request.context_id, request.context_sha256, token, _wire(anchor.document()),
                 str(last), int(request.inline_ack_required)))
        return claim, started

    def _owned_atomic_row(self, scope):
        row = self.db.execute("""SELECT request_digest,tool,request_started_ns,context_id,
            context_sha256,token,anchor_json,base_sample_ns,state,inline_ack_required,
            final_sample_ns,sample_count,reason,response,response_sha256,inline_ack_returned
            FROM context_clock_atomic_scopes WHERE request_key=?""", (scope.request.request_key,)).fetchone()
        expected = (scope.request.request_digest, scope.request.tool, scope._request_started_ns,
                    scope.request.context_id, scope.request.context_sha256, scope._claim[0],
                    _wire(scope.anchor.document()), str(scope._claim[3]), "intent",
                    int(scope.request.inline_ack_required), None, 0, None, None, None, 0)
        if row is None or tuple(row) != expected:
            _reject("E_HIA_CLOCK_BINDING", "atomic scope's durable request binding changed")

    def _finish(self, scope):
        scope._require()
        if scope._response is None or scope._ack_returned != scope.request.inline_ack_required:
            raise AtomicClockUsageError("exact response or required inline ACK is incomplete")
        self._request_row(scope.request, scope._request_started_ns,
                          expected_state="completed", response=scope._response)
        # After live slot/proof/response/ACK work, before clock completion SQL
        # and physical COMMIT. No relative dispatch clock is constructed.
        scope._sample()
        # Validate, then re-arm the same marker. It must still be present if
        # completion SQL subsequently raises before Store performs its rollback.
        try:
            self.db.execute("RELEASE SAVEPOINT " + scope._savepoint)
            self.db.execute("SAVEPOINT " + scope._savepoint)
        except BaseException:
            scope._transaction_lost = True
            raise
        self.db.execute("UPDATE context_clock_anchors SET last_sample_ns=? WHERE context_id=?",
                        (str(scope._last), scope.request.context_id))
        changed = self.db.execute("""UPDATE context_clock_atomic_scopes
            SET state='committed',final_sample_ns=?,sample_count=?,response=?,response_sha256=?,
                inline_ack_returned=? WHERE request_key=? AND token=? AND state='intent'""",
            (str(scope._last), scope._samples, scope._response, scope._response_sha256,
             int(scope._ack_returned), scope.request.request_key, scope._claim[0])).rowcount
        if changed != 1:
            _reject("E_HIA_CLOCK_BINDING", "atomic scope lost its retained request record")
        self.journal._finish_observation(scope.request.context_id, scope._claim)

    def _check_exception_boundary(self, scope, original_error):
        """Verify the original marker BEFORE Store handles the body exception.

ROLLBACK TO validates the existing marker and discards this failed body's
tentative SQL work; Store still performs its ordinary full ROLLBACK next.
If the marker is missing, rolling back a replacement transaction is not proof
about the original effect. Poison the official Store immediately instead.
"""
        def poison(error):
            scope._transaction_lost = True
            try:
                self.store._invalidate_transaction(error, "clock effect boundary")
            finally:
                self.journal._connection_broken = True

        if scope._transaction_lost or not self.db.in_transaction:
            poison(original_error)
        try:
            self.db.execute("ROLLBACK TO SAVEPOINT " + scope._savepoint)
        except BaseException as marker_error:
            poison(marker_error)

    def _fence_known_rollback(self, scope):
        # Called only after Store.transaction returned a known rollback. This
        # short independent transaction does not publish a request response.
        if scope._uncertain() or scope._transaction_lost:
            raise AtomicClockIncomplete("an uncertain observation cannot be replaced by a clock fence")
        with self._transaction():
            self._request_row(scope.request, scope._request_started_ns,
                              expected_state="running", response=None)
            self.journal._owned_observation(
                scope.request.context_id, scope.request.context_sha256, "observe", scope._claim)
            self._owned_atomic_row(scope)
            reason = scope._failure.code
            self.journal._fence(scope.request.context_id, reason)
            self.db.execute("UPDATE context_clock_anchors SET last_sample_ns=? WHERE context_id=?",
                            (str(scope._last), scope.request.context_id))
            changed = self.db.execute("""UPDATE context_clock_atomic_scopes
                SET state='fenced',final_sample_ns=?,sample_count=?,reason=?
                WHERE request_key=? AND token=? AND state='intent'""",
                (str(scope._last), scope._samples, reason, scope.request.request_key, scope._claim[0])).rowcount
            if changed != 1:
                _reject("E_HIA_CLOCK_BINDING", "clock fault lost its retained request record")
            self.journal._finish_observation(scope.request.context_id, scope._claim)

    @contextmanager
    def effect(self, request):
        """Durable request/context intent, then exactly one official effect TX.

All exceptions after the intent are non-domain failures (or the original
asynchronous exception). A known clock refusal can commit a separate fence;
other known rollbacks retain the intent. Neither path invents an error reply
or reuses an inline native session whose ACK may already have advanced.
"""
        if type(request) is not AtomicRequest:
            raise AtomicClockUsageError("a checked atomic request binding is required")
        request.checked()
        with self.lock:
            self._guard()
            if self._active is not None or self.db.in_transaction:
                raise AtomicClockUsageError("atomic observation scope cannot nest")
            claim, started = self._claim(request)
            scope = AtomicObservationScope(self, request, claim, started)
            try:
                with self._transaction():
                    self._active, scope._active = scope, True
                    self.db.execute("SAVEPOINT " + scope._savepoint)
                    try:
                        scope._sample()
                        yield scope
                        self._finish(scope)
                    except BaseException as body_error:
                        self._check_exception_boundary(scope, body_error)
                        raise
            except BaseException as error:
                scope._active, self._active = False, None
                # Unknown COMMIT/rollback is handled by the Store v2 guard,
                # including interruption while constructing its exception.
                if getattr(self.store, "_transaction_unknown", False):
                    raise
                if scope._transaction_lost:
                    # A successful rollback of a replacement transaction does
                    # not establish the outcome of the original effect TX.
                    try:
                        self.store._invalidate_transaction(error, "clock effect boundary")
                    finally:
                        self.journal._connection_broken = True
                if scope._uncertain():
                    if isinstance(error, Exception):
                        raise AtomicClockIncomplete("sampling or inline ACK remains uncertain; original intent retained") from error
                    raise
                if scope._failure is not None:
                    try:
                        self._fence_known_rollback(scope)
                    except BaseException as fence_error:
                        if getattr(self.store, "_transaction_unknown", False):
                            raise
                        if isinstance(fence_error, Exception):
                            raise AtomicClockIncomplete("clock fault fence did not complete; intent retained") from fence_error
                        raise
                    raise AtomicClockFenced(scope._failure.code) from error
                if isinstance(error, Exception):
                    raise AtomicClockIncomplete("atomic effect rolled back; original intent retained") from error
                raise
            finally:
                scope._active, self._active = False, None

    def reconcile(self, request):
        """Read retained outcomes on an explicitly reopened official store.

No clearing, takeover, retry, native FINISH, cost write or new deadline is
performed. A committed response is evidence of the prior SQL effect/response
transaction, not authorization for fresh execution or hosted cached replay.
"""
        if type(request) is not AtomicRequest:
            raise AtomicClockUsageError("a checked atomic request binding is required")
        request.checked()
        with self.lock, self._transaction():
            if self._active is not None:
                raise AtomicClockUsageError("cannot reconcile a live scope")
            row = self.db.execute("""SELECT request_digest,tool,request_started_ns,context_id,
                context_sha256,token,anchor_json,base_sample_ns,state,final_sample_ns,
                sample_count,reason,response,response_sha256,inline_ack_required,inline_ack_returned
                FROM context_clock_atomic_scopes WHERE request_key=?""", (request.request_key,)).fetchone()
            if row is None:
                self._request_row(request, expected_state="running", response=None)
                return {"schema": SCHEMA, "status": "NO_ATOMIC_RECORD",
                        "request_key": request.request_key, "retry_authorized": False,
                        "execution_authorized": False, "cached_replay_authorized": False}
            if (row[0], row[1], row[3], row[4], row[14]) != (
                    request.request_digest, request.tool, request.context_id,
                    request.context_sha256, int(request.inline_ack_required)):
                _reject("E_HIA_CLOCK_REQUEST_BINDING", "retained atomic request binding differs")
            if type(row[5]) is not str or re.fullmatch(r"[0-9a-f]{32}", row[5]) is None:
                _reject("E_HIA_CLOCK_BINDING", "retained atomic token is malformed")
            anchor = ContextAnchor.from_document(json.loads(row[6]))
            current, state, last, reason = self.journal._bound(request.context_id, request.context_sha256)
            base = _canonical_ticks(row[7])
            if (row[6] != _wire(anchor.document()) or current != anchor or base < anchor.origin_ns
                    or type(row[10]) is not int or row[10] < 0 or row[15] not in (0, 1)):
                _reject("E_HIA_CLOCK_BINDING", "retained atomic anchor or counters differ")
            observation = self.db.execute("SELECT token,operation FROM context_clock_observations WHERE context_id=?",
                                           (request.context_id,)).fetchone()
            result = {"schema": SCHEMA, "status": row[8].upper(),
                      "request_key": request.request_key, "request_digest": request.request_digest,
                      "context_id": request.context_id, "context_sha256": request.context_sha256,
                      "token": row[5], "anchor": anchor.document(),
                      "retry_authorized": False, "execution_authorized": False,
                      "cached_replay_authorized": False,
                      "physical_commit_within_deadline_proved": False}
            if row[8] == "intent":
                self._request_row(request, row[2], expected_state="running", response=None)
                if (observation is None or tuple(observation) != (row[5], "observe")
                        or (row[9], row[10], row[11], row[12], row[13], row[15]) != (None, 0, None, None, None, 0)
                        or state != "ready" or last != base):
                    _reject("E_HIA_CLOCK_BINDING", "retained incomplete intent is inconsistent")
                result.update(status="INCOMPLETE", reason="original observation has no durable completion")
            elif row[8] in {"committed", "fenced"}:
                final = _canonical_ticks(row[9])
                if final < base or last < final or (observation is not None and observation[0] == row[5]):
                    _reject("E_HIA_CLOCK_BINDING", "completed atomic sample is inconsistent")
                result.update(final_sample_ns=final, sample_count=row[10])
                if row[8] == "committed":
                    if type(row[12]) is not str:
                        _reject("E_HIA_CLOCK_BINDING", "committed response is absent")
                    response, digest = _response_wire(row[12].encode("utf-8"))
                    if (digest != row[13] or row[11] is not None or row[15] != row[14]
                            or row[10] < 2 or final >= anchor.deadline_ns):
                        _reject("E_HIA_CLOCK_BINDING", "committed atomic response or precommit sample differs")
                    self._request_row(request, row[2], expected_state="completed", response=response)
                    result.update(response=response, response_sha256=digest,
                                  inline_ack_callback_returned=bool(row[15]))
                else:
                    self._request_row(request, row[2], expected_state="running", response=None)
                    if (state != "fenced" or reason != row[11] or not isinstance(row[11], str)
                            or (row[12], row[13], row[15]) != (None, None, 0)):
                        _reject("E_HIA_CLOCK_BINDING", "clock fence record is inconsistent")
                    result.update(reason=row[11])
            else:
                _reject("E_HIA_CLOCK_BINDING", "unknown atomic record state")
        return result
