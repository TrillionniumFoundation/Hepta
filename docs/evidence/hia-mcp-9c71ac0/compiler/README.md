# Ordinary compiler f0 lifecycle across two source revisions

The two Hepta revisions were run with Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. Each ran once with the Linux rootless SSH fixture and once through an authorized macOS controller to a Linux x86-64 Worker. These are independent private development states.

| Hepta | Controller | Worker jobs | Restart replays | Cold consumers | Lifecycle seconds | Including controller replay and terminal reads |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 7ceaa79 | Linux | 28 | 9 | 6 | 116.289 | 127.596 s |
| 7ceaa79 | macOS | 28 | 9 | 6 | 117.073 | 129.515 s |
| 9c71ac0 | Linux | 28 | 9 | 6 | 118.670 | 129.858 s |
| 9c71ac0 | macOS | 28 | 9 | 6 | 114.329 | 126.501 s |

Each controller made 29 typed calls through Rust stdio MCP and OpenSSH. Duplicate adoption returned the original result. A fresh controller replayed both emissions, evaluation, adoption, rollback and four snapshots. Another controller read the original terminal statuses and outputs. The 112 distinct reports and all four private inventories were verified across the paired records.

All four cases proved Core admission, identical-Core behavior and encoding. The ordinary compiler profile returned `unsupported` for general lowering refinement. It used the direct backend with a linker. The emitted 719,784-byte compiler produced the same 361-byte program, leaving the remaining 7,831 output bytes untouched. VM and native evidence agreed. Evaluation recorded unchanged behavior.

The live sequence held a generation-1 lease through rollback. The old lease invoked f0 while a fresh acquisition saw generation 0. Both leases were released. A subsequent invocation was rejected with `E_HIA_LEASE`. The final generation was 0, epoch 2, with zero leases. The Linux fixture cleanup checks passed. These cases establish the selected ordinary private path. They supply no deployment, installed gateway or generalized machine-refinement approval.

A preliminary read-only audit of the 7ceaa79 cross-host case ran before the qualification result was final. It refused the unfinished state and produced zero summary bytes. A later audit verified all 28 original jobs and the completed report without resubmitting a Worker operation. The timing includes concurrent activity and is unsuitable for a performance claim.

## Verification and reproduction

Run `python3 -IB check.py` in this directory or pass `--checkout "$H"` for another Hepta tree that contains the original evidence. The checker pins each staged script, verifies all four original report sets, checks separation between both revisions and rejects 276 inconsistent variants.

Use `python3 -IB stage.py "$H" "$NEW" 9c71ac0` with an empty destination name outside both source trees. The staging tool starts from the reviewed f0 evidence in `docs/evidence/hia-mcp-e61e613/compiler`. It replaces the Hepta, Runtime, tree, Worker and corresponding script pins in the private copies. The frozen compiler, expected native images, budget and assertion logic remain unchanged. For the earlier case use `7ceaa79` as the selector.

Repeat the original f0 reproduction procedure, setting the Runtime checkout to the revision above for preparation and the fixture. Use the verified Rust binaries specified in `check.py`, the matching private Python environments, and fresh controller and Worker directories. The Hepta revisions are `7ceaa794f14eacc0b73c17c5d721cf328f1b687b` and `9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8`. Supply the corresponding full commit to each Linux audit after the trial closes. For fresh results, place the four redacted reports per revision under the same two short names and run `python3 -IB check.py --rerun "$RESULTS"`. Keep private state, host information and raw journals on their original machines.
