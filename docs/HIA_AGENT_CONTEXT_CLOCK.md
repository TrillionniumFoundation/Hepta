# Persistent context clocks and transaction boundaries

The service retains an immutable optimization deadline and binds adoption
observations to its existing Store transaction. The Agent selects a candidate;
source identity, profile admission, proof verification and slot generation
checks govern authority to adopt it.

## Context deadline and admission

`HIAAgentService(state_root, *, artifact_roots=(), context_clock=None)` selects
`LinuxBootClock` when the trusted constructor does not supply a provider. Its
profile is `hepta.hia.context-clock.linux-boottime.v1`. It samples
`CLOCK_BOOTTIME` between matching boot and time-namespace observations,
including the calling thread's current namespace, namespace for future
children, and namespace offsets. Wall-clock observations do not replenish the
optimization budget.

The original sample precedes manifest publication and budget preparation.
`ContextAnchor.freeze` binds the context ID, manifest SHA256, clock domain,
original sample and absolute deadline. Later observations must match these
bindings. An old context without an anchor is refused rather than assigned a
new deadline. The constructor's provider parameter is a trusted internal
dependency, not a tool argument. Other operating systems require separately
implemented and validated providers.

| Phase | Durable state | Execution authority |
| --- | --- | --- |
| Reserve | Context and pending anchor share one official Store transaction | None |
| Create budget | Existing budget transport writes through its own connection, outside that transaction | None |
| Make ready | The original anchor is observed and changed to ready through the official Store | Only subsequent admitted operations may use it |

Pending admission is never implicitly resumed. An external budget domain
failure can produce a durable rejected public response because `make_ready`
was not entered. The budget INSERT may or may not have committed; rejection
does not claim it rolled back. Same-key replay returns the saved rejection
without another manifest publication or budget creation.

An asynchronous interruption leaves the request incomplete. Unknown official
COMMIT makes the Store unusable and prevents further finalizer response or cost
writes. It does not undo records that may already have committed. In particular,
a ready row whose commit acknowledgement was lost is not overwritten with a
guessed rejection.

## Ordinary clock observations

`StoreBoundClockJournal` uses the official Store's connection, lock and guard.
Each observation first retains an intent in a separate transaction, then
samples after acquiring the writer lock. Its checked sample or fence and
removal of that intent commit together. An interrupted observation leaves its
intent in place; reopening the service does not silently clear it. Changed
domains, decreasing samples, invalid bindings and expired deadlines refuse
further use according to the recorded state.

## Adoption scope

`AtomicClockCoordinator.effect(AtomicRequest(...))` coordinates a reserved
`hia_adopt` request with its existing effect transaction. It retains an intent
before the transaction and supplies an `AtomicObservationScope` inside it.
The scope binds the public call identity, exact request object, request key and
digest, reserved start identity, context and manifest, immutable anchor, owning
thread, original SQLite transaction, exact response bytes and native ACK mode.

Public calls clear and restore their `ContextVar` bindings. A nested public
call cannot reuse an outer scope, and copied context variables do not grant
another thread permission to sample it. Inside an effect, `_remaining_ms`
routes through the bound scope instead of recursively opening a journal
transaction. Existing adoption profile refusals remain before the intent;
the separate rollback path retains its optimization-budget exemption.

| Observation | Required result |
| --- | --- |
| Official COMMIT/ROLLBACK or original transaction boundary is unknown | Make the Store unusable before a finalizer can write again |
| Sampling is interrupted, reentrant or still in flight | Retain incomplete state, even if the body catches the exception |
| ACK may have advanced without reliable completion | Permit no second attempt; retain incomplete state |
| Later clock refusal follows an unknown ACK | Keep the unknown ACK; do not replace it with a confirmed fence |
| Known clock refusal with confirmed original rollback | Record a separate confirmed fence |
| Other known body failure after confirmed rollback | Retain the incomplete intent |
| Normal completion | Commit effect, exact response and final clock record together |

`acknowledge_inline` wraps the existing native callback at its original
validated protocol position. It does not manufacture an ACK. Sampling and ACK
latches survive exceptions caught inside the body.

A private SAVEPOINT detects an early COMMIT or replacement transaction. The
exception path checks it before the outer Store rollback can hide boundary
loss. A previously committed effect cannot be undone by this check; the Store
stops reuse and prevents an unconfirmed replacement result.

`reconcile` only observes COMMITTED, FENCED, INCOMPLETE or NO_ATOMIC_RECORD.
It does not re-execute effects or grant cached replay authority. Existing proof
and live-slot checks continue to govern replay.

## Finalization and runner

The reference finalizer's requested cost and any still-reserved response writes
share one official transaction. Adoption's exact response remains in its effect
transaction; its later finalizer writes only the requested cost. The native
route keeps its guard and FINISH transition under the official lock, then
performs requested writes in one official transaction. Cache-only FINISH does
not create an empty terminal transaction.

`run_native_batch` applies its existing final monotonic deadline check to
ordinary execution as well as explicit execution inputs. Report processing,
native buffer observation and temporary-file cleanup can therefore classify a
late ordinary result as `budget_exceeded`.

This runner-local classification is separate from carrying the context's
absolute deadline through dispatch, child execution and publication. A
pre-COMMIT observation cannot prove that an arbitrarily delayed physical
COMMIT completed before the deadline. These remain explicit integration and
environment obligations.

## Regression controls and assurance scope

The candidate suite in `tests/hia_clock_controls` reads checkout methods and
uses real SQLite WAL/FULL with fixed clock, protocol, artifact and slot data.
It covers unknown commits, caught interruptions, ACK reentrancy, transaction
loss, public routes, pending admission, same-key replay, request bindings and
runner deadline classification.

The two standalone pure Python clock modules are loaded in full; service,
Store and runner methods are extracted from their source AST. The controls do
not start the complete application, load a native owner or execute generated
objects. The single crash-recovery subprocess is an isolated Python/SQLite
fixture. Runner tests substitute Popen and signals. Native protocol equivalence,
source-to-image refinement, real device behavior and production qualification
require their own evidence.

Scope objects are a cooperative internal Python API, not a sandbox against
arbitrary mutation by trusted code in the same process. The independent
verifier, artifact custody and actual machine-code/ABI checks remain separate
parts of the safety argument.
