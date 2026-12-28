# Native managed-lease transitions

The ordinary `OwnedSlotLeases` API can select the HIA transition program with
`HEPTA_HIA_OWNED_LEASE_TRANSITION_MANIFEST`. The operator selects a manifest built
from the complete current-source cold compiler. The same selector is registered
in the pinned Worker helper bundle. A request cannot provide executable paths.

## Transaction behavior

The adapter reads the original ordinary and managed lease rows after acquiring
the existing `BEGIN IMMEDIATE` transaction. It reads the proposed rows before
that transaction commits. HIA checks retained identities, row references,
pending calls, terminal receipts and the allowed single transition. The requested
API operation must match the native result. A refusal or missing result raises
inside the original transaction and rolls its writes back.

The policy covers initialization, another owner opening, acquisition, invocation
intent, confirmed completion, release, closing and closed states. Its wire format
also recognizes an unmanaged acquisition; the managed API never accepts that
opcode. Unchanged replay and read transactions retain the original result
without executing another transition.

Invocation intent still commits before user-code execution. A failure while
checking that intent prevents execution. A failure after user code and before
the completion commit preserves the pending call. UNKNOWN fencing, same-key
recovery, scoped close and restart retain their original behavior.

The owner binding records the captured manifest, source and image identities.
The adapter checks its current selection before mutation and before commit.
Reopening or observing an owner requires the same selection. Removing the
selector does not adopt a bound native owner through the reference path.
Read-only observation executes no transition and changes no rows.

## Representation and scope

The source is
[`owned_lease_transition.hepta`](../examples/hia_bootstrap/owned_lease_transition.hepta).
Its function bodies come from the checked-in program in the isolated
[`hia_owner_transition`](../experiments/hia_owner_transition/README.md) experiment.
The module header selects flat code for the six-argument image ABI; the
standalone experiment's `selfhost_exec` header selects a Linux ELF instead.
The ordinary API integration requires its own current-source qualification;
the experiment's historical results do not qualify this route.

The ABI accepts one packet of at most 1 MiB. Each snapshot has at most 256
ordinary leases, owners, managed leases and calls. Row ordinals follow original
database insertion order. Bounded row reads and capacity refusals occur inside
the transaction. The output is one eight-byte operation code. The bridge checks
the full-width return and buffer guards.

Text serialization, textual identity binding, ordinary lease correspondence,
receipt materialization, SQLite durability and process ownership remain hosted.
HIA owns the transition decision over submitted snapshots. This is a bounded
selected profile. Existing databases are not migrated to the separate HIA Store
engine. Larger journals require another qualified profile.

## Reproduce

Use a fresh output and the exact complete current-source cold report.

```sh
python -B tools/build_hia_owned_lease_transition.py \
  --compiler "$COMPILER" --cold-report "$COLD" --output "$OUT"
HEPTA_OWNED_LEASE_TEST_TRANSITION_MANIFEST="$OUT/manifest.json" \
  python -B -m unittest -v \
    tests.test_hia_owned_lease_transition_native \
    tests.test_hia_owned_leases
```

Source controls use nonexecutable fixtures. Native controls require the selected
manifest. The original suite retains every assertion for process-death windows,
three six-process races, pending-call fences, terminal replay and the compiled
u8 workload. Additional native cases check every strict terminal-packet prefix,
reverse and unchanged transitions, a terminal-result rewrite, selector removal,
and rollback of both ordinary and managed lease writes after refusal.

## Sealed native source-builder construction

The builder also accepts an explicitly selected v3 SourceBuildCLI record through
`--source-builder-manifest` and its `--source-builder-manifest-sha256` pin. The
record must include native source envelopes and native runtime manifests and
match the same complete current-source cold report and compiler. Both options
are required together; omission retains the direct compiler route above.

```sh
python -B tools/build_hia_owned_lease_transition.py \
  --compiler "$COMPILER" --cold-report "$COLD" --output "$NATIVE_OUT" \
  --source-builder-manifest "$SOURCE_BUILDER/build.json" \
  --source-builder-manifest-sha256 "$SOURCE_BUILDER_SHA256"
```

The sealed HIA builder compiles the same flat transition program. Native HIA
commands calculate its digests and emit the existing runtime manifest. The
Worker build wire keeps the original ten owner tags 129 through 138 and report
bundle tag 139; the additional transition owner uses tag 140. Its construction
receipt records the executed native commands, source envelopes and digest
results, zero Python compiler children and no hosted manifest fallback. Python
still admits and verifies the inputs and publishes the checked artifacts.
This selection changes construction only; transaction limits, selection and
activation authority remain as described above.

The Core CI gate constructs both routes from one complete current-source cold
report. It compares the flat images byte for byte and compares the existing
runtime manifest fields, then runs all 21 original lease tests in a fresh process
for each route. Skips and incomplete suites fail the gate. The source-builder
and selected-build phases reject Python compiler fallback and filesystem child
execution, and retain the observed sealed native child identities with the
original build receipts. Both routes and failure logs remain under the existing
`hia-owned-lease-transition` CI artifact directory.
