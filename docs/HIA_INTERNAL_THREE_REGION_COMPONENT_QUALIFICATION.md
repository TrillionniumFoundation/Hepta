# Internal three-region Safe Core components

The weight-window helper needs three independently bounded regions: a read-only
plan, a mutable checkpoint window, and a mutable result buffer. This change adds
an internal machine-region model and an independent, finite Core reference for
reasoning about those regions. Each loan retains its own origin and extent;
membership in the union of writable memory cannot authorize a write through
the wrong loan.

## Changes

The machine model binds all access to the existing ABI admission, preserves
separate mutability, rejects extent/null/wrap/alias errors, checks whole byte or
word accesses, and keeps the reserved stack disjoint. The independent Core
reference covers one finite acyclic function, including complete resource
origins, bounds, and observable state. The existing public profile and build
selection remain unchanged. These components do not yet prove the complete
looping checkpoint helper or enable a public three-region profile.

The internal borrowed-function fixtures omit explicit scalar exports. The
original verifier continues to reject a borrowed function declared as a public
scalar export. The tests also retain rejection when callers supply a manually
constructed VerifiedProgram instead of a source dictionary.

## Actual component qualification

A fresh, normal process completed all 82 selected tests with zero skips,
failures, errors, expected failures, or unexpected successes:

| Existing or new component | Selected tests |
|---|---:|
| Original Safe Core | 31 |
| Previously qualified opt-in CL shifts | 10 |
| Original word memory | 9 |
| Three-region machine model | 16 |
| Independent finite Core reference | 16 |

The complete 4,575-byte guarded-update fixture was present. All selected source
bytes remained unchanged before and after execution. The test result is
13,508 bytes with SHA256
`410a21d1d4cee4bcead3335f307d02a42de37093e00a01f2d8000a91bcb6e46a`.
The owner observed child CPU 30.986861 seconds and wall 31.582268792 seconds.
CPU 179/180 seconds, wall 240 seconds, address space 1 GiB, and each SMT query's
10,000 ms timeout remained unchanged. Solver `unknown` still fails the test.

The first 82-test run remains a failure in the research evidence: all 50
original tests and 15 machine methods passed; the stack query returned unknown
and the internal Core fixtures incorrectly declared public resource exports.
The correction changed only those test controls. Stack separation now follows
independently proved unsigned interval and nonwrapping-endpoint lemmas before
the same full-domain final query; four original SAT nonvacuity checks remain.

## Exact source adoption scope

The six changed files were adopted onto public base
`a2237a1755b549fe81c2e39f132cc5141e2c9610`. All 55 module paths imported by the
actual qualification bind to the adopted sources: 48 unchanged public blobs,
the already qualified CL test, and the six changed files. The original public
admission/build bodies and the existing CL decoder were preserved. This
binding does not assert execution of every file in the public checkout.

Changing checker source changes its identity. A prior proof receipt remains
bound to the checker, model, compiler, artifact, and assumptions that produced
it; it must not be relabeled for this source version. Full-helper work still
requires the actual Core control-flow/loop invariants, each loan's provenance,
the precise emitted instruction relation, loaded image identity, and complete
receipt consumption by the original owner. Current component tests establish
their declared finite scope and do not stand in for that remaining proof.
