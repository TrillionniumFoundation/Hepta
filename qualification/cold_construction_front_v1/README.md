# Source-derived construction frontend

This candidate reduces repeated source parsing during native toolchain construction.
It derives one temporary native assembly frontend through the existing bounded
scalar-cache backend. The complete original assembly frontend is still rebuilt
and compared byte for byte with the original bootstrap image. The generic filter,
v1 backend, and projector retain their original complete-image equality checks.

The implementation is `da68fb225459b0344227ae80e080a74ca8cb0654`, based on
`d2d12352dc6be1c35123ea1945e797dbfa3f5328`. The base tree is also the tree published
by Hepta PR #987 at `7b911cfc9314e1f623f58b86a6f321a586c8afc0`.
The implementation tree and complete changed-file list are recorded in
`verification.json`.

## Construction and custody

For each of the nine existing assembly sections, the original bootstrap assembler
reads the actual current HIA source. The original projector produces its actual
wire representation. Two separate native emission calls consume that same observed
wire: one keeps the original profile and one uses the freshly rebuilt
`cold-bulk-word` backend. Both retain the original process exit, stderr, receipt,
and complete journal controls. No Core fixture, wire fixture, host compiler, or
precompiled replacement is introduced into the native construction graph.

The native assembly packer composes the additional sections after all four original
root equalities. The result is a temporary publication named `tmp-cold-assembly`.
Later construction stages import it. It has no installation path and cannot replace
an installed bootstrap root. The independent post-cold source-bootstrap plan stays
byte-identical and continues to use the original bootstrap assembler.

The seven-stage build grows from 4,614 to 4,728 nodes: all 114 additional derivation
nodes are included in the measured build. The source authority still contains 1,293
paths. The complete qualification remains 60 phases and 479,882 nodes. Its original
budgets, ownership checks, and ptrace requirement are unchanged.

## Actual native results

The component qualifier freshly derives both full native frontends through 54 native
construction calls. The rebuilt original image is exactly the pinned original root.
Both native processes then receive all 88 actual construction sources, totaling
9,991,958 bytes, and 65 retained syntax, integer, resource, and diagnostic controls.
All 153 cases have identical entire stdout, entire stderr, and exit status. The
diagnostic controls contain seven accepted cases and 58 refusals with exit status 2.
The retained report contains source, Core, wire, emitted section, full image, and
case-result pins.

| Observation | Original | Candidate |
| --- | ---: | ---: |
| Native assembly image bytes | 2,253,647 | 1,221,797 |
| Child CPU time for 88 actual sources | 27.308 s | 15.082 s |
| Full seven-stage component profile, wall time | 90.157 s | 74.256 s |
| Native owner's complete nested build time | 65.686 s | 54.926 s |
| Stage 0, including additional frontend derivation | 22.814 s | 23.126 s |
| Stages 1–3, sum of observed stage durations | 31.946 s | 21.594 s |
| Complete construction nodes | 4,614 | 4,728 |

The two seven-stage profiles are separate local observations. Stage boundaries are
sampled every 100 ms; the native owner supplies the exact nested build times.
Source capture and final readback also varied between the two runs. The complete
15.901-second wall-time difference is therefore not attributed solely to this change.
The stage comparison and native owner both include the extra derivation work.

A fresh preseed completed 53 native calls. Source preparation regenerated both
recipes twice with exact equality and preserved all original phase counts and
authority paths. The four new source-graph controls and 49 existing cold, custody,
and independent-readback controls passed together: 53 tests in 1.597 seconds.

## Installed product comparison

Both actual seven-stage runs installed 45 products. All products were read in full
and checked against their actual native toolchain manifests. Forty-two are entirely
byte-identical. The other three differ only in the source bindings required by the
changed construction plan:

| Product | Entire allowed difference |
| --- | --- |
| `cold-bundle.hiadat` | Actual complete source manifest at offset 304864 and its 32-byte SHA-256 at offset 128; all root and phase tables remain identical. |
| `hia-cold` | Exact 32-byte descriptor digest at offset 832. |
| `hia-cold-build` | Exact 32-byte current construction recipe digest at offset 864. |

The original four installed roots are also identical to the bootstrap inputs.
The candidate's actual source manifest equals the prepared source manifest. All
seven full journals match their native driver receipts and exact plan node counts.
Both native owner receipts retain the original 180-second execution and 3-second
cleanup limits, complete census, and successful reaping. Process samples contain
the separately derived frontend's actual executable image digest during later
construction stages.

## Evidence and admission boundary

`component-evidence.tar.xz` retains the complete original and candidate stage
journals, receipts, installed images, source/toolchain manifests, native frontend
construction evidence, diagnostic outputs, process samples, source preparation,
fresh preseed call observations, exact executed diagnostic scripts, and test logs.
Every archive member is pinned in `verification.json`. No source checkout is copied
into the archive. The first diagnostic profile's Git-ancestor output refusal is
retained; the subsequent output was correctly placed outside any Git ancestor.

The large archive is retained separately from Git at
`ssh://ai395/home/qq/hia-cached-construction-evidence-63dc/component-evidence.tar.xz`.
It is 24,862,520 bytes with SHA-256
`e0848bda43752d8c37bc21454ad34074a80ff31c758eb2924becbfda68979862`.
`remote-retention.json` records the independent readback on that host, including
the archive, manifest, verifier, command, result, and unchanged post-read pins.
The repository contains the exact member manifest and readback program, keeping
the reproducible machine-generated images and full journals out of its history.

Run the independent data-only readback from a checkout:

```sh
python -B qualification/cold_construction_front_v1/verify.py \
  --archive /path/to/component-evidence.tar.xz
```

It reads the archive without extracting or executing it, verifies every member,
rechecks actual installed bytes, source bindings, original roots, complete stage
receipts, owner controls, and the observed derived executable. The frontend
qualifier can be repeated on a supported Linux x86-64 host:

```sh
python3.14 -B -m tools.generate_hia_cold_toolchain_build
git diff --exit-code HEAD --
python3.14 -B -m tools.qualify_hia_cold_construction_front \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /tmp/hepta-construction-front-new-run
```

The first command reproduces the untracked development plan metadata normally
created by source preparation. On a fresh checkout it produced the same 88 source
inputs and 4,728 nodes without changing any tracked source bytes. The following
Git check makes that prerequisite explicit before native comparison starts.

These results are component evidence. The local environment forbids ptrace, so
`whole_cold_qualified`, `whole_native_delivery_qualified`, and
`execution_trace_observed` remain **false**. The diagnostic profile never replaces
the formal traced constructor or full cold gate. The next admission is the original
full 60-phase, 240-second cold scope on the published candidate, on a host that
permits ptrace, with a fresh output outside every Git ancestor. A timeout or missing
full report remains a failure. No phase, deadline, trace requirement, or installed
root is relaxed by this candidate.
