# Checked encoder execution over Rust MCP and OpenSSH

The checked-release campaign runs the frozen Hepta drivers through a development Rust stdio controller. It covers two scalar workloads and two borrowed-buffer workloads. Each runs once through a Linux rootless SSH fixture and once from a macOS controller to a separate Linux x86-64 Worker.

| Case | Selection | Driver calls | Controller calls | Distinct Worker jobs | Restart replays |
| --- | --- | ---: | ---: | ---: | ---: |
| repeated | Scalar calls | 23 | 26 | 21 | 8 |
| depth4 | Scalar calls | 23 | 26 | 21 | 8 |
| word | Single borrowed range | 27 | 28 | 23 | 8 |
| ranges | Two borrowed ranges | 27 | 28 | 23 | 8 |

These counts are per route. Both controllers use the same Rust source tree. Each run owns its own private state, process inventory and original journal. Consumer operations execute in the Linux qualification driver against the live Worker store. Cross-host coordination has its own SSH stream. Every typed tool invocation crosses the Rust MCP server and the Runtime SSH process owner.

## Source boundaries

* Hepta `e61e6136b1751c7b596dfb9021fe8b3c0c75f43e`, tree `e328d8229e0cfeb39a149c1518c5c253786b29f2`.
* Runtime base `ea03612e3814a02c0121e68dab66cd26e2eca0d1`, published commit [38390c14](https://github.com/TrillionniumFoundation/hepta-runtime/commit/38390c14a411840473924fc1e4f115adc921e4ca), tree `bbc319055b711f569106284406e083f36961cca1`. The `sources.runtime` entry records the base commit for the upstream SSH fixture. The controller binaries were built in development checkouts before publication. A fresh fetch confirmed the published parent and identical Git tree. `runtime_binding.json` binds the two build digests to the published source. Two Rust source files differ from the base. An initial test closure needed an explicit lifetime-compatible parameter type. All reported controller and negative runs were started again with the corrected tree.
* Native encoder manifest `ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e` and image `b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445`.
* Each explicit selector has a different measured backend. The original tool catalog, Python Worker entry point, budget and proof requirements stay in force. The new `checked_encoding` object is part of the operator profile and request digest. It supplies an execution profile, immutable manifest path and SHA-256. Scalar execution also requires the existing scalar-call execution field. Borrowed execution excludes it.

## Execution and replay

`checked_driver.py` imports the selected Hepta qualification modules and substitutes only their WorkerTransport at run time. The original program, frozen workload, validation, evaluation, lease and result checks run in those drivers. Their original `runtime_mcp_qualified` field remains false. Transport evidence is collected separately from original controller and Linux job records. The additional scalar calls restore the initial generation and replay the rollback. Each case ends with a fresh slot observation.

Each job is bound to its complete input, output, backend, Worker, catalog and profile. Five intentional repeated requests share their original jobs. The second Rust process replays eight operations. A third reads every original terminal job and its complete output. No inventory changes are accepted. The Linux audit separately rechecks all original launch outcomes, log sizes, receipt digests and paginated measurements.

Each gate proves admission, same-Core behavior and final artifact refinement within its selected profile. The baseline and candidate share the tested native image. The gate requires the release profile and the actual verification, build and evaluation receipts. The borrowed cases additionally reject evaluation with a missing proof. Failed adoption or release checks cannot be counted as success.

For each run the original proof has five retained solver queries. Baseline, candidate and a reopened lease each have an independent child and fifteen more queries across preload, before and after invocation. The offline audit uses an isolated temporary copy of the closed state to replay the retained SMT inputs in separate Z3 4.15.4 contexts. It compares the exact sealed file and live executable-byte observations, original process streams and loaded subjects. No submitted image executes during this audit. All eight runs together have 24 child executions and 400 solver replays. The three process identities are distinct within each trial. Equal per-case query digests do not imply 400 different formulas.

Every run retains the original 10,000 ms native and 536,870,912 byte memory ceilings. The generation returns to 0 with epoch 2, the lease count returns to zero and a released lease rejects invocation with `E_HIA_LEASE`. The single-range target encodes 17 in eight big-endian bytes. The two-range target is `0102030405060708`.

`checked_sources.py` loads the original pinned preflight support and repeats the Worker source inventory, exact Git blob comparison, catalog digest and selected installation command. It checks that each independently measured profile and configuration matches the original Rust controller records. This companion does not alter the existing unified preflight schemas or issue a whole-server qualification.

Three additional rootless SSH fixtures independently change the execution profile, the encoder digest or the backend digest. Each preserves exactly one failed job with process exit 2, returns an unknown operation across three observations including restart and leaves the Worker state empty. These controls are separate from the 176 original jobs in the successful campaigns.

This evidence concerns private checked-release activation on these workloads. General compiler lowering, arbitrary borrowed-memory programs, production deployment, a public gateway and operating-system or binary-build attestation are outside its scope.

## Verification and reproduction

Run `python3 -IB check.py` from this directory. Use `--runtime-checkout "$RD"` with a local Git checkout containing the published commit and its parent for the independent tree and changed-blob check. It verifies the recorded digests, matches all controller reports to their Linux counterparts, checks distinct run identities and rejects 143 deliberately inconsistent variants. The redacted bundles contain receipt hashes and test results. Independent inspection of the raw receipts or fresh solver replay additionally requires the private retained states.

For a new run, use private script directories outside both source trees. Put a copy of Hepta's unmodified `tools/hia_agent_native_transport.py` beside the scripts on each controller. Supply fresh, writable private temporary directories. Use absolute paths. On Linux set `P` to a Python environment with the project's dependencies and Z3 4.15.4, `H` to the Hepta checkout, `R` to the unmodified Runtime base, `RD` to the clean build checkout at the development tree, `M` to the pinned encoder manifest, and `BIN` and `PIN` to the corresponding Rust binary and verified SHA-256. The upstream fixture requires a supported unprivileged Linux SSH environment. Both controller binaries were built using Rust 1.95.0 and the locked dependencies.

```sh
umask 077
for name in depth4 repeated word ranges
do
  "$P" -IB checked_loopback.py "$PWD/l3-$name" "$H" "$R" "$RD" "$M" "$BIN" "$name" "$PIN"
  "$P" -IB checked_prepare.py "$PWD/r3-$name" "$H" "$RD" "$MAC_ROOT/r3-$name" "$M" "$TARGET" "$name"
done
for name in depth4 word ranges
do
  "$P" -IB checked_negative.py "$PWD/n3-$name" "$H" "$R" "$RD" "$M" "$BIN" "$name" "$PIN"
done
```

Here `MAC_ROOT` is the private script directory on macOS and `TARGET` is an already authorized SSH development destination. On macOS create a fresh `r3-$name/controller` directory for each case. Transfer only the corresponding private `r3-$name/runtime-config.json` from Linux through that authorized connection. Verify the digest printed by preparation independently. Use the macOS interpreter, binary and matching case-specific configuration pin for each controller.

```sh
"$P" -IB checked_controller.py "$PWD/r3-$name" "$BIN" "$PIN" "$CONFIG_SHA"
```

After all controllers and fixtures exit successfully, collect the original macOS controller summaries with `python3 -IB collect.py "$PWD" r3-controller`. On Linux run the separate audits with the original state and closed fixtures present. Use a clean committed Runtime checkout with the specified tree for the final source inventory.

```sh
for stage in l3 r3
do
  for name in depth4 repeated word ranges
  do
    dir="$PWD/$stage-$name"
    "$P" -IB checked_audit.py "$H" "$dir" > "$dir/worker-summary.json"
  done
done
"$P" -IB collect.py "$PWD" l3-controller l3-worker r3-worker n3-negative
"$P" -IB checked_sources.py "$H" "$RD" "$PWD"/l3-*/ "$PWD"/r3-*/ > sources.json
```

Use `python3 -IB check.py --rerun "$DIR"` with the resulting six JSON reports together in a separate directory. This uses the original acceptance checks without imposing historical file hashes on a fresh run. Keep the raw logs, private configuration, owner IDs and state on their original machines.
