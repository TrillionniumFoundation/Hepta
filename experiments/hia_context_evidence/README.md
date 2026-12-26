# HIA contextual optimization and native replay

These are development measurements for two independent source pairs. This
directory is a review kit. Use separate clean checkouts at the listed commits
when replaying experiments. Adding the kit to either compiler checkout changes
its source inventory.

| Workload | Hepta | Runtime |
| --- | --- | --- |
| Scalar plans, primary transport, Android | [3f622ab](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658) | [9db1a70](https://github.com/TrillionniumFoundation/hepta-runtime/tree/9db1a70606c6710b77e4b4fcb53a6b59995e623d) |
| Capacity v97 | [13e4401](https://github.com/TrillionniumFoundation/Hepta/tree/13e44015971731d0e0e2efe6ef74fc8e868eb507) | [37b0be9](https://github.com/TrillionniumFoundation/hepta-runtime/tree/37b0be91a5c20335a60bcbe6df870b1fb3825037) |

## Decision

Reuse an admissible verified image first. For an unavailable implementation,
charge the cost of compilation, validation and switching against its expected
remaining work. Keep the incumbent when the required evidence is missing.
In the cached stream, the contextual policy spent 4.406 s versus 3.578 s
for cached leaf. These three scalar kernels do not support adopting the policy
over a reusable static specialization. The HIA selector, VM and integer oracle
agreed. This agreement concerns the decision rule. It cannot establish that
the input cost estimates generalize.

| Experiment | What it measures |
| --- | --- |
| [Hot scalar batches](performance) | Two new 30-round passes with fixed choices. Recompute via `python3 -I -B performance/audit_results.py`. |
| [One-shot and cached work](lifecycle/README.md) | Interleaved independent arms, three request lengths, actual build, validation, loading and retirement costs. |
| [v97 generations](generations/README.md) | A separate, source-pinned 19-stage development run with 175 native calls. Reconciled all 350 guarded backings, 20 process cleanup receipts and 72 full-buffer pairs. |
| [Primary transport](observations/transport-3f622ab.json) | Three private loopback SSH sessions, 155 MCP calls and no generated-object executions. |
| [v97 local trials](observations/v97-local-comparison.json) | Capacity boundaries and the observed local 180 s timeout. |
| [v97 second machine](observations/v97-remote.json) | Source-only cold replay, M0, core, admission and worker observations on another machine. |

The receipt summaries in [observations](observations) omit private paths,
commands and raw process records. They cannot authorize installation, identify
the execution host independently or stand in for original admission records.
The generation experiment uses the pinned capacity producer from 13e4401,
never the classic M3 installation selector.

## Offline Android review

Build the [demonstration AAR](../hia_android_affine/README.md) in a separate
clean 3f622ab checkout. Write its output to this directory's
`android/hia-affine.aar`. The expected archive SHA-256 is
`beabb8b265e4594f5709911156bdcd7850d98096a06e749e12726da57e87b8a4`.
Keep local binaries outside version control. Run from this directory with
the path to the pinned Hepta source as the first argument of the static
checker. Use Python 3.12 with pyelftools 0.32, z3-solver 4.15.4.0, cvc5 1.3.1
and Unicorn 2.1.4.

```sh
python3 -I -B android/check_affine.py /absolute/path/to/3f622ab android/hia-affine.aar
python3 -I -B android/replay_cvc5.py
python3 -I -B android/emulate_affine_pages.py
python3 -I -B android/test_affine_apk.py
```

The [two emulated page layouts](android/ARM64_PAGES.md) and
[synthetic APK controls](android/APK_CHECK.md) cover a fixed arm64 JNI
function. Device installation, the final APK, signing, ART and iOS deployment
remain separate obligations.
