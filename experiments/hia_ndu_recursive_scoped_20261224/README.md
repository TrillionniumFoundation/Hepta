# Corrected recursive NDU: exact scoped build and native continuation

The original corrected stream provider is independently pinned to
`8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d` (tree
`2790a0ee579229f422d8e65d9c7bdbf7fde57e3f`). It is neither the independently
qualified scalar ranking provider nor the separately pinned finite-profile
provider.

An explicit new `--scoped-git-source` profile acquires only exact regular Git
objects of the three complete original native crate directories, original
workspace manifest and original `tools/hia-ndu-bridge` directory: 122 files,
1,470,632 logical bytes. No original manifest or lock is regenerated.
Actual full locked offline Cargo metadata resolved all 50 committed packages
and one adapter workspace; 46/46 registry archives independently matched their
original checksums. The default historical clean-checkout route is unchanged.
The new scope refuses any missing, extra, nonregular, drifted, or wrong
original input, including non-Rust fixtures. It explicitly records immutable
commit/tree/lock and the complete original source set before and after build,
without claiming checkout HEAD/cleanliness. The historic embedded original
native/adapter subset digests remain exact. Both one-shot and stream consumers
admit this profile only after complete scope, receipt, current builder/helper
and exact native identity checks; historical receipt claims are not relabelled.
Original binary/source diagnostic semantics are preserved.

## Real release build

Use an authorized Git repository containing the exact corrected commit/tree and
all regular object IDs selected by the original paths. The new profile will
refuse missing members without fetching unselected objects. Retain the exact
source lock and select independent Cargo home/target and actual Rust toolchain:

    python -B tools/build_hia_recursive_ndu_bridge.py --ndu-source <exact-git-repository> --expected-source 8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d --scoped-git-source --cargo <cargo> --rustc <rustc> --cargo-home <isolated-cache> --output <new-output> --target-dir <new-target> --offline

Actual isolated Rust 1.95.0 release build: 100.763s, 128MB target, real
binary SHA-256
`c497498d2e3743d0074a5cf0b3c31fe9b4e2823d87e88bbdf6c5061827925cf6`;
build receipt SHA-256
`c3b164c135df413036b48e5cdc418a1b09a658a48875c217f58b94cdcddf2b69`.
Source/registry acquisition preceded the builder and its whole wall cost is
not measured. Exact original source/transport and receipt controls passed
22/22. Actual original native one-shot, sealed-stream, malformed/refusal,
sequence/request-count and independent ranking-vs-recursive isolation
controls passed 30/30 without skips. Two unrelated three-profile controls
require a third separately pinned finite provider and were not qualified.

The original registered full finite lazy-witness run used all 256 declared
models, 11 paired sweeps and 64 actual corrected native stream requests. All
complete witness sequences, request bytes and independent first-action minima
matched, and all native responses agreed. Repeated timing change is recorded
without claiming a universal optimization benefit.

    python -B tools/qualify_hia_ndu_lazy_witness.py --output <new-evidence-dir> --expected-source <clean-committed-Hepta-head> --bridge <actual-recursive-binary> --identity <identity.json>

## Finite continuation on actual prior HIA plan observations

`replay_measured.py` takes a completed actual #1396 machine-plan report and
its sibling proof/ELF/measurement files. It verifies exact ELF identities,
verified plan/encoding proofs, 256 exhaustive input observations and the
actual illegal allocation refusal. It uses measured transition proof/build/
evaluation and local restore costs, measured batch latency, declared completion
utility margin, and a deliberately optimistic invalid zero-cost transition
whose actual verification status is rejected. Each horizon is a prospective
finite delivery model, not a measured future execution.

    python -B experiments/hia_ndu_recursive_scoped_20261224/replay_measured.py --repo <exact-Hepta-checkout> --report <completed-previous-run/report.json> --identity <actual-corrected-identity.json> --output <new-evidence-dir>

All four horizons (1, 2, 3, 4 batches) passed through one genuine corrected
sealed stream. There were 108 complete enumerated plans, including 24
optimistically cost-free/low-cost invalid continuations, each explicitly
refused by the original native hard constraint. All genuine native decisions
matched the exact finite arithmetic control and stopped optimization to
deliver with the fixed already-verified HIA plan. The sealed stream closed
normally. No external model, new workload execution, slot adoption, deployed
rollback, production authority, HIA-native NDU rewrite or general optimization
benefit is claimed. The result is actual original Rust NDU recursion and
finite HIA plan integration with independently established legality—not
learned NDU or absolute program safety.
