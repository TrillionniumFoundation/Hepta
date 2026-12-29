# HIA validation of managed lease transitions

The [HIA program](gate.hepta) checks a proposed owner journal update before
the private Store receives it. Both [AMD](amd.json) and [Intel](intel.json)
hosts built the same 48,768-byte Linux x86-64 executable with the native
direct compiler. Its SHA-256 is
`98c87c551dd9fef240c7539383924beafbca2fc03b2ea865b803ec1edbe58e43`.
The first draft required 20 block parameters. Moving the comparison of
an existing row into its own function reduced the maximum to 13. The
compiler limit stayed at 16.

## Decision at the transaction boundary

The [adapter](gate.py) loads the old projection in the same native
transaction as the proposed changes. It submits both snapshots to a fresh
HIA process. An invalid transition returns exit 2 and no bytes. Any missing
receipt, other failure or unknown operation also aborts the transaction.
The accepted eight-byte result identifies one of nine operations. Dispatch
uses only this explicit test fixture.

| Operation | Required change | Observations per parent |
| --- | --- | ---: |
| Initialize | First bound owner and new schema | 12 |
| Open | Append another bound owner | 1 |
| Unmanaged | Append only the official lease ID | 1 |
| Acquire | Append one official ID and one lease for an open owner | 9 |
| Invoke | Append one pending call on an active lease | 6 |
| Complete | Pending to complete with a receipt | 4 |
| Release | Active to released with no remaining pending call | 9 |
| Closing | Stop admitting new work for an owner | 9 |
| Closed | Finish closing when all that owner's leases are released | 8 |

The 59 parent decisions include a deliberate rollback after the check. The
parent issued 1,434 native Store statements each run. The additional 59
operations compared with the [original trial](../hia_store_owners/README.md)
are reads of the prior projection. Child processes use the same guard.
Their counters are separate. The u8 invocation uses real user code. The
process-death fixtures use a simulated user-code body.

A [second test](rollback.py) injects five changes into real isolated
transactions. Each host produced this [same report](rollback.json).
Replacing a binding, replacing a terminal result, removing a call and
reopening a completed attempt all failed. In the fifth case the direct
lease row already read as inactive in the transaction. A simultaneous
lease release and owner close was refused. Both the live connection and
a new connection saw the prior active lease. The original call replayed
without a second invocation. Ordinary close then succeeded.

## Wire format and boundaries

The input starts with eight ASCII bytes `HIAOWN01` and the little-endian
64-bit offset of the second snapshot. Each snapshot starts with the schema
flag and counts for official IDs, owners, leases and calls. All integers
are unsigned little-endian words. Five words per row specify state, parent
ordinal, official ID ordinal, immutable length and receipt length. The
payload follows in row order as immutable bytes then receipt bytes.
References are one-based. Zero denotes an unused reference. Each group
is limited to 256 records. A complete packet can contain at most 1 MiB.

The native code checks both extents, address bounds, state values,
references, retained contents, allowed additions, pending calls and
transition order. It rejects incomplete data before writing output.
The [vector set](vectors.json) includes 15 accepted examples and 564
refusals per host, including every strict prefix of one terminal packet.
The host still serializes fields, checks textual identities and receipts,
binds ordinals, validates full native lease rows, and owns the transaction.
The program cannot attest to claims that the host omitted or serialized
incorrectly. The original Store, Python Agent and public Worker selection
remain unchanged.

## Reproduce

Use the two clean checkouts and private release described in the
[managed lease trial](../hia_store_owners/README.md). Set `OUT` to a fresh
absolute path and run from the repository root. All tests use private
state on Linux x86-64. The [preparer](prepare.py) verifies the prior
driver and changes only its Store import, including for children.

```bash
set -euo pipefail
D="$PWD/experiments/hia_owner_transition"
python3 -IB "$D/audit.py"
python3 -IB "$D/author.py" "$PWD" | cmp - "$D/gate.hepta"
python3 -IB "$D/prepare.py" "$OUT"
cd "$OUT"
timeout 20 "$BUILD/direct" <gate.hepta >gate
chmod 500 gate
python3 -IB vectors.py >observed.json
cmp observed.json "$D/vectors.json"
export TMPDIR="$OUT"
python3 -IB test.py "$CURRENT" "$OLD" "$BUILD" "$CODEC" "$OUT/cases"
python3 -IB rollback.py "$CURRENT" "$OLD" "$BUILD" "$CODEC" "$OUT/rollback" >rejections.json
cmp rejections.json "$D/rollback.json"
```
