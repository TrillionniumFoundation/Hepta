# Complete-pipeline discovery and object emission at 67e4f77

The tested Hepta revision is `67e4f7714b5761a7d63ad91ecd181858b5827835`, tree `724b9105f7df9de892b6039b742fe1f320fc2dca`. The Runtime is `38390c14a411840473924fc1e4f115adc921e4ca`, tree `bbc319055b711f569106284406e083f36961cca1`. Each controller ran the original paginated CLI from this Hepta revision. The Linux Worker also ran at this revision.

| Test | Result |
| --- | --- |
| Native compiler reference | All 2,202 source entries matched the new cold report. Three compiler generations matched. Thirteen distinct Worker processes performed one traced compilation and three fresh-process replays. |
| Original macOS v4 control | A 65,536-byte first page still had a cursor. The preflight rejected it without issuing a candidate. One source observation and two typed jobs were independently matched between endpoints. |
| Linux private SSH fixture and macOS to Linux | Both v5 gates accepted a 259,797-byte manifest across four pages and retrieved 39 resources over 61 pages, totaling 1,981,314 resource bytes per route. |
| Source custody | Each route checked 6,799 Hepta files, 530 Worker files and 11,667 Runtime files, including two 135-page owner reports. |
| Full compile path | Both routes returned the same 936-byte x86-64 ELF relocatable object as the native reference. The sealed producer returned 0 with empty stderr. |

Each v5 route contains two source owners, 66 discovery jobs and nine compile-path jobs. The two endpoint commitments agree over all 75 typed requests and responses plus both source streams. The 154 original v5 jobs exclude the three v4 control jobs. The Rust controller replayed candidate, verification, emission and object read following a restart, leaving the original job inventory unchanged.

The proof covers Core admission. The generated object was never executed. This evidence supplies no whole-toolchain self-hosting, generalized machine-refinement, binary-build or production attestation. The managed lease trial uses an independent ordinary profile with an explicit native helper bundle. A separate negative control confirms that both Hepta and Rust refuse to combine the complete-pipeline selection with those helpers.

## Verification and reproduction

Run `python3 -IB check.py --tools "$H/tools"` with a checkout containing the specified support files. Omit `--tools` for an isolated report check. The verifier checks the digest inventory, joins all paired reports and rejects 226 inconsistent variants. The raw original receipts, controller configurations, SSH information, execution state and logs remain private.

Use `python3 -IB stage.py "$PREVIOUS" "$H/tools" "$NEW"` to materialize fresh private drivers. `PREVIOUS` is the paginated evidence directory under `docs/evidence/hia-mcp-e61e613`. The staging tool checks its baseline files and the exact resulting live scripts. It replaces only the previous Hepta revision and Git tree bindings. Set `H` to the revision above. Follow the previous paginated evidence reproduction sequence with these substitutions.

* Use a completed matching-source Core module-graph cold report and retained nested generation images at the current revision. Keep the same Runtime, private fixture base, development binaries, compiler workload and compact tool contract.
* Supply the new Hepta revision and tree in both CLI calls. Keep independent fresh roots for the original v4 rejection, the cross-host v5 trial and the Linux loopback v5 trial. The controller binary and v4/v5 selectors are pinned by their respective drivers.
* Run `python3 -IB compare_incomplete.py controller "$MAC_V4" > v4-controller.json` on the macOS records and `python3 -IB compare_incomplete.py worker "$LINUX_V4" > v4-worker.json` on the Linux originals. Keep those two summaries alongside the two v5 routes, each with its discovery, compilation, Worker and both stream summaries. Retain the traced reference.
* Run `python3 -IB check.py --rerun "$RESULTS"` against a separate set of redacted outputs. A raw-custody recheck still requires the underlying private files and original pins.
