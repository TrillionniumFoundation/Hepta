# Native helper selection and two leases across rollback

Hepta `67e4f7714b5761a7d63ad91ecd181858b5827835` ran with Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. One Rust controller used a rootless private SSH fixture on Linux. The other used an independent macOS arm64 controller over OpenSSH to the Linux x86-64 Worker. The two routes used different private databases and controller inventories. Neither route changed a service deployment.

The operator selected a single bundle containing an agent journal, slot ledger and owned lease transition. Each HIA image was built with the same compiler from the matching 2,202-entry cold report. All eleven cold checks passed and the three generated compiler images matched. The selected bundle SHA-256 was `87e46f15eb3696a3a8826baa21d8a487ac0c74ca9e2afb71594f7bb4c53fad62`. The manifest and image pins are in `selection.json`.

| Per route | Linux controller | macOS controller |
| --- | ---: | ---: |
| Original typed calls through Rust stdio MCP | 29 | 29 |
| Distinct terminal Worker reports | 28 | 28 |
| Restart replays with unchanged inventory | 9 | 9 |
| Ordinary fresh consumer processes | 6 | 6 |
| Additional fresh managed consumer processes | 14 | 14 |
| Managed invocation body entries | 1 | 1 |
| Final active leases | 0 | 0 |

A separate Linux prepare, probe and offline verify found 126 tools including 12 HIA tools. The live route read 42 resources on 55 pages. Its 171 polling and completion calls produced 57 terminal jobs. The independent audit matched the arguments, selected installation, complete Worker responses, exit records and original controller inventory for all 57.

## What happened to the two leases

1. The ordinary consumer acquired a generation-1 lease. Two fresh processes synchronized before acquiring the same managed request. Both returned the same second lease. Ordinary release of that managed lease failed with `E_HIA_OWNED_LEASE_REQUIRED`.
2. Rust observed the slot through four original `hia_slot_status` responses. The Runtime validator matched journal ordinal 13, stage 5, action 1 and slot ledger opcode 2 to the selected helper identities and each request. The snapshots showed generations 0, 1, 0, 0 and epochs 0, 1, 2, 2. Lease counts were 0, 2, 2, 0. Both generation-1 leases survived rollback.
3. On the Linux Worker, a Python profiling callback recorded native wrapper returns and paused the first managed invocation at entry to the real service body. The committed pending row was visible to a new reader. Two other processes attempted release and invocation replay during that window. Both received `E_HIA_OWNED_INVOCATION_UNKNOWN`. After the barrier opened the invocation completed. A fresh consumer returned the exact recorded result without entering the body again.
4. The ordinary and managed calls each returned 361. The retained 436-byte input, 8,192-byte output and 1,048,576-byte scratch buffers matched by size and digest in both cases. A new ordinary acquisition saw generation 0. Two synchronized managed releases returned the same result. A new invocation after release failed with `E_HIA_OWNED_LEASE_CLOSED`. The owner closed against the exact acquisition plan with no pending calls or blocked releases.
5. Each offline SQLite check found one closed owner, one released managed acquisition and one completed managed call. Its session and transition pins matched the selected installation. All three lease rows were inactive. Seven native owned transition returns and thirteen native ledger returns were observed in the managed children of each route. The two races can assign different events to each child. The public check preserves individual event order and verifies the combined decisions.

The original f0 compiler path used direct code generation and a linker. The 719,784-byte compiler produced the expected 361-byte test program. The ordinary proof claims cover Core admission, behavior equivalence and encoding. Lowering refinement remains unsupported. The ownership API ran as a trusted Linux consumer against the original store. Python coordination and SQLite persistence remain. The two consumer counts are separate from the typed MCP jobs. The experiment establishes neither a managed MCP method nor production authority, generalized machine refinement or whole-toolchain self-hosting.

## Profile exclusion

The separate [paged experiment](pipeline-v5/README.md) used six complete-pipeline fields. The selected ordinary trial used two native helper fields. Combining the original cross-host choices in a new configuration failed both the Hepta selector and Rust startup checks. Rust exited with code 1, produced no stdout and scheduled zero jobs. The expected error was `HIA complete pipeline source delivery excludes other helpers`. No profile policy was changed. A preliminary test used a closed loopback fixture, whose temporary SSH configuration had already been removed. That file error was excluded from the policy result. The final control used the two cross-host profiles and checked both specific refusal messages.

## Verify

From this evidence directory, run the two checks below. The first resolves the original driver sources in the containing Hepta checkout. For a stand-alone copy pass `--checkout "$H"` and, if needed, `--pipeline "$PAGED"`. The second checks the full paginated campaign.

```sh
python3 -IB check.py
python3 -IB pipeline-v5/check.py
```

The first check regenerates each pinned driver, applies the original f0 evidence checks for the new installation and two leases, and joins the reports to the profile refusal and shared cold record. It rejects 138 inconsistent f0 variants, 280 invalid field substitutions and 18 additional semantic contradictions. The public summaries cannot independently reconstruct private bytes. Rechecking the original state requires the source checkouts, private journals, original database files, Worker records and artifacts.

## Reproduce in isolated private directories

Use the full Hepta and Runtime revisions above for `H` and `R`. Set `BASE` to the clean Runtime fixture source `ea03612e3814a02c0121e68dab66cd26e2eca0d1` used only by the separate discovery test. Use a private Linux CPython 3.12 environment with Z3 and the Worker dependencies. Supply the verified Rust binaries pinned by `check.py` and the compact tool contract pinned in `discovery.json`. A matching cold report and its retained generation files are required. The reproduction uses an existing authorized macOS-to-Linux development SSH route with host key verification. Keep all host-specific inputs and outputs private.

Set `E` to this directory and `D` to a fresh private parent outside the source trees. Use absolute paths. Generate the selected images and stage the pinned scripts on Linux.

```sh
umask 077
"$P" -IB "$E/build_bundle.py" "$H" "$D/helpers" "$COLD" "$COLD_SHA"
"$P" -IB "$E/stage.py" "$H" "$D/drivers"
cd "$D/drivers"
"$P" -IB official.py "$PWD/discovery" "$H" "$R" "$BASE" "$BIN" "$BIN_SHA" "$CONTRACT"
"$P" -IB owned_loopback.py "$PWD/local" "$H" "$R" "$BIN" "$BIN_SHA"
"$P" -IB prepare.py "$PWD/cross" "$H" "$R" "$MAC_ROOT/cross" "$TARGET"
```

On macOS, use a fresh private `MAC_ROOT` containing the pinned `owned_controller.py`, `replay_private.py` and `hia_agent_native_transport.py` from the staged drivers. Create empty `cross` and `cross/controller` directories there. Transfer the original `cross/prepared/runtime-config.json` privately into `cross/runtime-config.json`. Use the configuration digest from preparation and the verified macOS binary.

```sh
cd "$MAC_ROOT"
"$P" -IB owned_controller.py "$PWD/cross" "$BIN" "$BIN_SHA" "$CONFIG_SHA"
```

After both routes have terminated, return to the Linux drivers directory. Use the original cross-host configuration from the separate v5 experiment for `COMPLETE_CONFIG`. Keep the operator and SSH settings unchanged.

```sh
for lane in local cross
do
  "$P" -IB ordinary_audit.py --root "$H" --head 67e4f7714b5761a7d63ad91ecd181858b5827835 \
    --run "$PWD/$lane/trial" > "${lane}_worker.json"
done
"$P" -IB "$E/audit_owned.py" "$R" "$PWD" > managed.json
"$P" -IB "$E/check_mixed.py" "$H" "$R" "$BIN" "$COMPLETE_CONFIG" \
  "$PWD/cross/prepared/runtime-config.json" "$PWD/mixed" > mixed.json
```

Collect only the four JSON summaries from these commands, `helpers/selection.json`, `discovery/summary.json` renamed to `discovery.json`, and each `controller-summary.json` renamed to `local_controller.json` or `cross_controller.json`. Verify with `python3 -IB check.py --rerun "$RESULTS" --pipeline "$PAGED_RESULTS"`. Both campaigns must use the same cold report. Raw records, configuration values, internal identifiers and host paths stay private.
