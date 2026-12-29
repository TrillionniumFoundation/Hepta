# Private Worker acceptance at 9c71ac0

Hepta `9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8`, tree `94d879ef14bbb79f67b71f592781ec5fc60f72cc`, was checked with Runtime `38390c14a411840473924fc1e4f115adc921e4ca`, tree `bbc319055b711f569106284406e083f36961cca1`. The immutable Runtime base and SSH fixture are from `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. Controller binaries match the earlier development builds. This private campaign grants no production approval or binary-build attestation.

| Check | Scope | Observed |
| --- | --- | --- |
| Base reference | Native tools/list repeated in fresh Rust processes | 126 tools, 12 HIA, identical full contract |
| Ordinary preflight | Original Hepta prepare, live probe and capture verify | 42 resources, 55 pages |
| Checked discovery | Separate scalar-call and two borrowed-range selectors | 162 pages, 168 Linux jobs, 6 restart replays |
| Checked execution | Four cases on Linux loopback and macOS to Linux | 176 distinct jobs, 216 logical calls, 64 restart replays |
| Native validation | Original retained solver inputs and loaded-byte witnesses | 24 children, 400 independent solver replays |
| Negative fixtures | Wrong backend, wrong selector and manifest digest mismatch | Three failed jobs with exit 2, no Worker state, same failure after restart |

All eight successful cases proved Core admission, behavior equivalence and lowering refinement within their individual release profiles. Adoption reached generation 1. Rollback restored generation 0 at epoch 2 with zero leases. Reuse of a released lease was rejected. The release profile and three installation hashes must match between discovery and execution. Ordinary preflight uses the original CLI. Checked discovery retains the separate companion used by the earlier campaign. The profiles have no universal production qualification.

The measured inventory now contains 530 Worker files. The review changed only the immutable checkout, tree, Worker, backend and corresponding companion digests in private driver copies. The reference contract and machine encoder image stayed identical. The independent discovery verifier binds each newly measured release digest and resource byte count. The original controller, proof, negative and authority checks remain active. Exact baseline script digests and substitutions are in `stage.py`.

## Independent launcher status

The three parallel Linux launchers for checked discovery, three checked executions and the three negative controls reported outer exit 1 after an explicit shell exit. Their stdout retained the exact successful per-case report digests. A separate single-case checked execution returned normally. A minimal shell command that printed a marker and ended with explicit `exit 0` also reported outer exit 1. Three independent successful waits followed by the same explicit exit printed three success markers and status 0, with outer exit 1. Ordinary shell completion reported exit 0. This behavior was observed in the external launcher, outside the individual Rust and Worker records.

`runner.json` preserves the six complete redacted outer observations. The checker reconstructs their output from the published per-case reports and binds all three nonzero launcher outcomes separately. A later independent Linux source inventory, original terminal audits and cross-host bundle verification are used to validate these cases. The outer failures remain recorded.

## Verification

Run `python3 -IB check.py` from this directory in the Hepta tree. Use `--checkout "$H"` for another source root containing the pinned evidence and transport. The optional `--runtime-checkout "$RD"` checks the Git parent, tree and changed Runtime source blobs. The check uses temporary private copies of the reviewed drivers from `docs/evidence/hia-mcp-e61e613`. It verifies all redacted file digests, 128 discovery and 143 execution mutations, release identity across both phases and the independent launcher outcomes. Replaying the private solver and receipt checks requires the original closed records or a fresh trial.

To repeat on private equipment, use `python3 -IB stage.py "$H" "$NEW"` to create a fresh script directory outside the checkouts. Follow the checked and preflight reproduction procedures at the above evidence path, with this Hepta commit as `H`. Use `preflight_check.py` for the preflight checker and `check.py` in the staged directory for the checked campaign. Keep each fixture isolated, with separate Runtime worktrees for parallel Git inventory measurements. Use the same confirmed native compact contract and encoder, an authorized development SSH destination, and independent clean controller state. Collect the five preflight results and six execution bundles together and run this directory's `python3 -IB check.py --rerun "$RESULTS"`. Keep controller state, connection details, job identifiers and raw private journals on their original machines.
