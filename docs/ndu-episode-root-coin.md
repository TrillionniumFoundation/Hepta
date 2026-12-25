# Durable NDU root draws

`hepta.hia_episode_root_coin.OwnedEpisodeRootCoin` binds the qualified native
`root_action(draw:u32, threshold:u32) -> u8` operator to a durable episode decision.
It uses the original HIA service journal and `OwnedSlotLeases`; it creates no
alternative lease ledger and never re-executes an UNKNOWN owned invocation.

## Runtime-owned identities

The trusted Runtime supplies a stable episode namespace, a unique episode ID,
the observed root identity, and an immutable manifest. The manifest binds the
u32 threshold, root, source policy, continuation, quality record and exact native
operator slot/generation/artifact. Construct the lease owner with
`{"ndu_root_coin": root_coin_owner_binding(namespace, manifest)}` as part of its
session binding. Acquire the operator with the same generation and artifact,
then construct `OwnedEpisodeRootCoin(owner, acquisition_id, namespace, manifest)`.

The namespace must survive policy upgrades. The journal primary key is
`(namespace, episode_id)`, so another owner or manifest cannot reinterpret the
same recorded episode. A mismatched root is refused before sampling. Hashes and
owner names express identity; admission and authorization remain with the caller.

## Recovery

1. Validate the owner/lease and reject another unresolved invocation before
   admitting a new episode.
2. Inside one original SQLite transaction, read four OS random bytes, decode one
   unsigned integer, and save that draw with the manifest and original native
   request identity. No native work is dispatched before commit.
3. Invoke the original owned request with the persisted draw and threshold.
   Completed native calls replay their durable response; UNKNOWN calls remain
   fenced. The coordinator does not reset the key or choose another draw.
4. Check the returned action against exact unsigned comparison and persist the
   episode result. A terminated but wrong result is retained as failed.

If the process dies before step 2 commits, it has dispatched no native call.
A later attempt may obtain another physical OS sample because no draw was
committed or exposed through a gate result. After commit there is exactly one
retained draw. If native completion commits before the episode result, recovery
replays that original completion and records the episode without executing again.

`inspect()` only reads the episode record. A completed decision can be replayed
after owner close and service restart. New episodes remain forbidden after close.
An UNKNOWN call retains its lease and draw; `owner.close()` must report its
unresolved state instead of declaring successful release.

## Qualified behavior

Seven regression tests use real SQLite, SIGKILL windows and threaded contention;
their user kernel is explicitly simulated. They cover three commit windows,
restart after close, cross-owner/manifest conflicts, UNKNOWN retention, 24 same-process
concurrent requests sharing one native call, and durable refusal of a wrong
terminated result. All seven passed. The immutable configuration regression also rejects replacing the public manifest view and confirms that mutating a detached view cannot change native arguments.

`examples/hia_ndu_root_coin/qualify_episode.py` separately imports, verifies,
emits, evaluates and adopts the actual HIA root operator in disposable state.
Four boundary words and one OS-supplied word execute as five owned native calls.
The service is then closed and reconstructed; a completed episode replays without
sampling or invoking. A new owner with a changed threshold cannot reuse that
episode. The run ended with zero active leases. See
`examples/hia_ndu_root_coin/EPISODE_QUALIFICATION.json` for source and result hashes.

## Scope of the guarantee

Four bytes have exactly one encoding for each u32, so the conversion introduces
no floating scaling, modulo bias or outcome-dependent rejection. The OS source's
randomness and its independence from a future environment are assumptions, not
empirical conclusions of these tests. The caller also owns the truth of the root
identity and episode boundary; a fresh namespace is a distinct experiment.

The continuation and quality hashes are bound metadata in this component. Their
semantics are not verified, the continuation is not executed, and multiple
parameter artifacts are not atomically installed here. The engineering native
run explicitly uses an unused continuation identity. Full NDU quality admission,
joint K/eta/continuation publication, physical gate costs and live provider
integration require their own checks. The existing mathematical K qualification
is not silently promoted to an end-to-end policy qualification.
