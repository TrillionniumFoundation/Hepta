# Paginated Worker discovery and complete-pipeline object emission

These historical runs join Hepta `e61e6136b1751c7b596dfb9021fe8b3c0c75f43e` to Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. The v5 qualification controller and its tests were published separately in Hepta `7ceaa794f14eacc0b73c17c5d721cf328f1b687b`. The selected Linux Worker ran from the earlier tree. The two Rust binaries are the development builds identified in the checked-encoder evidence.

| Controller | Worker | Manifest | Resource pages | Original jobs | Restart replays |
| --- | --- | ---: | ---: | ---: | ---: |
| Linux x86-64, isolated rootless SSH fixture | Linux x86-64 | 255,564 bytes in 4 pages | 61 | 77 | 4 |
| macOS arm64, existing development SSH connection | Linux x86-64 | 255,564 bytes in 4 pages | 61 | 77 | 4 |

The macOS v4 preflight rejected a nonfinal 65,536-byte first page. Its original failure and transcript are committed by digest in `cross-discovery.json`. The v5 reader consumed four pages before validating the complete manifest. Each route also retrieved 39 resources totaling 1,962,430 bytes. The 126 native tools include 12 HIA tools.

Each 77-job inventory includes two original source observations, 66 discovery operations and nine compile-path operations. The latter are four artifact uploads, context, import, verification, emission and binary read. A fresh Rust process replayed candidate, verify, emit and read against the same jobs. The two independent stream commitments agree over all 75 typed request-response pairs and both source reports on each route. The preflight verified 6,153 Hepta files, including 527 Worker files, and 11,667 Runtime files. Discovery compares the ordered source-before, live discovery and source-after sessions. The subsequent compile has its own inventory.

The traced Linux reference retains 13 distinct Worker processes, one compiler invocation and three fresh-process replays. Its three cold generations matched. The live producer used a sealed executable descriptor, consumed 1,185 bytes and returned the same 936-byte x86-64 ELF relocatable object in each run. Only Core admission is proved. The emitted object was never run. These results supply no machine-refinement, general self-hosting, binary-build or production attestation.

## Recheck

From this directory run `python3 -IB check.py`. Pass `--tools /path/to/checkout/tools` to verify the six support files at the specified qualification revision. This verifies the published redacted records, joins the two endpoints and exercises 204 inconsistent variants. Checking raw custody requires retained private inputs.

The Linux reference, both complete Linux terminal inventories, both stream commitments, local preflight and cross-host controller transcript were rechecked from retained files. The original macOS checkout was subsequently incomplete. A separate checkout reconstructed from the retained Runtime pack matched the original commit, tree, file modes and complete file inventory SHA-256 `2c3c65c200b35fd8aed067ebfdee102477caf17c0ddbe70184f301e7f1113fa9`. Its absolute location differs. `offline_cross.py` compares both roots to their own records and checks every other snapshot field, the original v4 rejection, the v5 captures, the streams and the ELF bytes. It issues no new qualification.

## Reproduce privately

Use private paths outside both source trees. Copy these scripts and the six original support files listed by `check.py` to a new directory on each controller. Keep Python bytecode disabled. Use absolute paths and `umask 077`. Each output must be fresh. Use the complete native compact contract produced by the preflight evidence, single-link Rust binaries, clean frozen sources and authorized development SSH. No live service configuration is required.

On Linux let `P` point to a Python environment with Hepta dependencies and Z3 4.15.4. Set `H`, `R`, and `BASE` to the selected Hepta source, Runtime source, and original Runtime fixture checkout at `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. Use a matching successful Core module-graph cold report, including its referenced nested report and generation images. Keep strace available. Set `BIN` and `PIN` to the matching controller binary and digest.

```sh
umask 077
S=$PWD
export HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT="$S/cold.json"
export HEPTA_HIA_COMPLETE_PIPELINE_AGENT_EVIDENCE="$S/native"
(cd "$H" && "$P" -BE -s -m unittest -v tests.test_hia_complete_pipeline_agent.CompletePipelineAgentNativeTests)
unset HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT HEPTA_HIA_COMPLETE_PIPELINE_AGENT_EVIDENCE
pin() { sha256sum "$1" | cut -d' ' -f1; }
N=$(pin native/native-result.json)
"$P" -IB audit_worker.py "$S" "$N"
M=$S/native/pipeline/build.json
CP=$(pin cold.json)
MP=$(pin "$M")
BP=$(pin native/pipeline/hia-workspace-compile)
"$P" -IB loopback.py "$S/local" "$H" "$R" "$BASE" "$BIN" "$S/base-compact.json" "$S/cold.json" "$M" "$PIN" "$CP" "$MP" "$BP"
D=$S/local/trial
"$P" -IB audit_preflight.py "$D" "$S/base-compact.json" "$(pin "$D/preflight/preflight.json")"
"$P" -IB bind_streams.py controller "$D"
"$P" -IB prepare_pipeline.py "$S/cross" "$H" "$R" "$MAC_ROOT/paged" "$TARGET" "$S/cold.json" "$M" "$CP" "$MP" "$BP"
```

For the original rejection use a separate fresh Worker root with the same producer pins and a separate macOS controller state. Use the v4 CLI and keep its rejected preflight in `$MAC_ROOT/preflight`. For v5 create `$MAC_ROOT/paged/controller`. Transfer only the new matching private prepared configuration to `$MAC_ROOT/paged/runtime-config.json` and verify the hash from preparation. On macOS set `R`, `P`, `BIN` and `PIN` to the local pinned inputs. In the private script directory run the following.

```sh
D=$MAC_ROOT/paged
"$P" -IB hia_candidate_cross_host_v5.py --runtime-checkout "$R" --runtime-revision 38390c14a411840473924fc1e4f115adc921e4ca \
  --hepta-revision e61e6136b1751c7b596dfb9021fe8b3c0c75f43e --hepta-tree e328d8229e0cfeb39a149c1518c5c253786b29f2 \
  --runtime-binary "$BIN" --runtime-binary-sha256 "$PIN" --config "$D/runtime-config.json" \
  --transport-path "$PWD/hia_agent_native_transport.py" --full-contract "$PWD/base-compact.json" \
  --full-contract-sha256 2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1 \
  --operation-id private-discovery --output-directory "$D/preflight" --timeout-seconds 180
PF=$(shasum -a 256 "$D/preflight/preflight.json" | cut -d' ' -f1)
"$P" -IB lifecycle.py "$D" "$BIN" "$CONFIG_SHA" "$PIN" "$PF"
"$P" -IB audit_preflight.py "$D" "$PWD/base-compact.json" "$PF" "$MAC_ROOT/preflight"
"$P" -IB bind_streams.py controller "$D"
```

On Linux run `"$P" -IB audit_worker.py "$S" "$N" --trial "$D"` and `"$P" -IB bind_streams.py worker "$D"` for each Worker root. Collect only the redacted trial summaries. Prefix each route's discovery-summary, compile/summary and worker-summary as discovery, compile and worker, respectively. Preserve both independent stream files with the same route prefix. Use the names in this directory. Run `python3 -IB check.py --rerun "$RESULTS"` with the fresh summaries and traced reference. The historical digest list applies only to this published directory.
