# Exact scoped-only native NDU source acquisition and real bridge observation

The original scalar Rust bridge builder now admits only exact regular Git blobs
from the immutable three-crate source scope in the adapter's upstream pin.
A partial clone with just the required commit/tree and blobs is supported;
unrelated root files and worktree/attribute transformations are not requested.
Every member retains mode/path/blob identity, explicit size and complete
inventory checks. Missing objects fail closed rather than causing a lazy
acquisition. The build receipt explicitly records the scoped extraction profile,
original Git tree, exact builder, adapter, lock and binary identities. The scalar
consumer requires that profile in addition to its existing exact source/tool
checks. Historical receipts are not relabelled: the changed builder identity
requires a genuine new build.

The tested original source pin is
`d3c2d760eca5065fc966820379c35c6e8d56e855`, tree
`1e1bb35dbf0f52bcc42a4b8a014d57e06637e9d8`. Its 120 exact required files
total 1,456,267 logical bytes (three complete crate directories, including
embedded inputs, and the workspace manifest). Existing registry packages
were copied only by locked checksum, and missing packages were acquired
from the official registry; all 46 locked registry package checksums matched.
No unrelated source metadata was needed or persisted by the builder.

The actual isolated Rust 1.95.0 release build compiled the original Rust
evaluator, retaining complete source, lock, adapter, actual process output
and executable identities in a genuine build receipt. Binary
SHA-256 `579bef9172008d3861019c521fefbf38908bf9de86216307419998914591da6b`.
Receipt SHA-256
`2958d1e726a7083b0e378bd485dccb0e5a2df04e832b5cb2460c968bc2e73b96`.
Observed build wall cost was 146.479 seconds, including 146.273 seconds in
Cargo; initial acquisition was separate and its full wall cost is unknown.
Independent source/transport controls passed 48/48 and the actual pinned
original native and source provenance tests passed 19/19 with zero skips.

## Reproduction

Acquire the exact pinned commit and all selected regular blob IDs into a Git
repository using the repository's normal trusted authorization. A partial
repository may retain only the original commit/tree and selected blobs
(`git ls-tree -r -z <pin> codex-rs/hepta-ndu codex-rs/hepta-contracts
codex-rs/hepta-types codex-rs/Cargo.toml`), and the builder refuses missing
members. Do not reconstruct a fake commit or build receipt. Select original
Rust/Cargo executables and isolated Cargo home/target. Actual build:

    python -B -c 'from tools.build_hia_ndu_bridge import build; import sys; build(sys.argv[1], sys.argv[2], cargo=sys.argv[3], release=True)' <exact-upstream-git-repository> <new-output-directory> <cargo-executable>
    HEPTA_NDU_BRIDGE=<actual-binary> HEPTA_NDU_BUILD=<actual-build-directory> HEPTA_NDU_UPSTREAM=<exact-upstream-git-repository> python -B tools/run_hia_unittest_gate.py tests.test_hia_ndu_bridge

The original same-Core experiment #1396 independently produced actual fixed,
leaf and callee-saved v5 ELF artifacts and exhaustive 256-input observations.
For genuine replay, take each persisted policy state's canonical JSON
(`report.json` -> `policy[].state`) from real completed runs and pass that
identical state to the actual existing ordinary/native CLI:

    python -B tools/hia_agent_macro_policy.py ordinary --input <frozen-state> --output <new-ordinary-record>
    python -B tools/hia_agent_macro_policy.py advise --input <frozen-state> --output <new-native-record> --native-binary <actual-binary> --native-build-receipt <actual-build-receipt>

Six original measured states (two actual trial runs, horizons 1/64/4096)
were replayed without changing the plans, proof gates, workload, horizons or
state digests. All six native calls genuinely evaluated the pinned original
Rust NDU and returned advisory abstention, matching the ordinary controller
and retaining fixed. Native controller times were approximately 21–163 ms
versus 0.93–10.78 ms for ordinary. In separate native standalone sensitivity
observations the actual 146.479-second build cost was charged exactly once
per replay state (not an amortization claim); all six also evaluated natively
and retained fixed. Full raw records and genuine binary/receipt are retained
privately, and their hashes are in the sanitized observation.

No external model, slot adoption, deployed rollback, production activation,
recursive native NDU, or HIA self-host claim is made. These negative results
show an actual pinned Rust provider can advise an HIA Agent's explicit
finite plans under unchanged proof gates, **not** that NDU outperforms
deterministic selection, optimizes arbitrary code or establishes safety.
