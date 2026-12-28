# One source pair through the SSH development matrix

The original [Hepta summarizer](https://github.com/TrillionniumFoundation/Hepta/blob/4a937257d1763cead7844c905743bd5203fd2ba9/tools/summarize_hia_mcp_matrix.py) accepted the [six standard selections](matrix_4a_base.json) and the [full nine-selection matrix](matrix_4a.json). Both use [Hepta 4a93725](https://github.com/TrillionniumFoundation/Hepta/commit/4a937257d1763cead7844c905743bd5203fd2ba9), [Runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1), one [Linux Rust binary](runtime_4a.json) and the same [M3 development chain](../hia-native-4a93725/README.md). The six standard entries match across both original summaries. All nine reports used actual Rust stdio MCP, private loopback OpenSSH and Linux Worker processes. Separate sources of evidence cover [physical hosts](README.md), [M3 across machines](MODULE_SSH.md), [native slot status](NATIVE_SLOTS.md) and [a live lease across rollback](NATIVE_LEASE.md).

## Results

There were 287 checks, 56 transport sessions and 1,534 terminal Worker jobs. The [terminal ledger](matrix_terminals.json) records 1,423 completed responses, 107 typed rejections with exit code zero and four deliberate wrong-pin failures. All 1,534 Worker records have matching controller entries. All nine cleanup reports confirmed the disposable credentials were removed and existing SSH configuration was left untouched.

| Selection | Checks | Sessions | Confirmed jobs | Elapsed seconds |
| --- | ---: | ---: | ---: | ---: |
| Default | 16 | 4 | 82 | 282.258 |
| M0 | 19 | 3 | 96 | 591.559 |
| M0 + native Core | 23 | 3 | 99 | 1160.382 |
| M3 | 21 | 3 | 96 | 776.976 |
| M3 + native Core | 26 | 3 | 99 | 1165.631 |
| M3 + native Core + JSON | 30 | 3 | 122 | 1713.762 |
| Typed workspace | 18 | 6 | 107 | 418.128 |
| Execution and slot status | 44 | 11 | 275 | 762.613 |
| ARM64 object scenarios | 90 | 20 | 558 | 1401.620 |

The default selection checks the 11-tool loop and the 42-call Assembly v2 cycle with all 12 tools. The independently frozen M0, M0 + Core, M3, M3 + Core and M3 + Core + JSON selections made 585 controller calls. Their 512 original and fresh jobs include deliberate refusals. For each profile, the controller replayed the original word-memory and compiler emissions across restart. A fresh Worker retained both original build receipts. The five local qualifications and five SSH selections agreed on the 7,496-byte word object and 629,272-byte full compiler object. The original compiler has 126 functions, 1,520 blocks and 8,057 operations. No module-generated object was executed.

The extended selection executed the qualified scalar shared and leaf paths. It observed two lease cycles, released four leases and checked four native slot snapshots. These are separate execution profiles. The typed selection compiled an ELF with graph, object and linker manifests. Its two installed prerequisites passed three and five tests. The ARM64 selection checked 16 macOS and Android object and proof scenarios with hosted, native, Core and JSON owners. Neither the typed ELF nor the ARM64 objects were executed here. The matrix grants no production authority.

## Independent two-host regression

After fixing summary serialization in the [live lease driver](native_lease_driver.py), a fresh campaign on macOS and Linux ran through the original source pair in 139.249 seconds including restarts and terminal reads. Both campaigns selected the same Linux native helpers. The [second controller](lease_repeat_controller.json) and [Linux verifier](lease_repeat_worker.json) agree on the four snapshots and the digest of the 46 original reports. The controller repeated the calls, conflict check, lease invocations and releases in separate private state. It wrote its own summary directly. The controller and Worker inventories, trial, journal, and receipt digests differ from the earlier campaign. Run `python3 -ISB lease_repeat_check.py` to check this regression. These jobs are excluded from the loopback matrix.

## Earlier observations

The [first JSON qualification](matrix_deadline.json) reached the full compiler encoding check after 69 terminal jobs and returned a typed rejection when the original 600-second deadline was exhausted. Its cleanup passed. That report remains a hold. The published selection started in separate fresh state with the same source, binary, installed objects, 120-second Worker limit, 600-second context limit and 10-second native limit. Resource contention varied. These observations do not isolate the cause of the timing difference.

An earlier default startup lacked the historical Runtime catalog checker. A second startup stopped at an occupied output directory. Neither supplied successful tool observations. The final run used the original historical Git object and a new private directory. The sparse Runtime checkout and the independent offline build are recorded in [runtime_4a.json](runtime_4a.json). The binary qualified by the matrix has a different digest from that independent rebuild.

## Rechecking the retained reports

The original summarizer produced identical bytes using the original inputs and two independent copies of retained evidence. Run `python3 -ISB check_matrix_4a.py` here. It checks the recorded digests, installation and object bindings, six-profile subset, terminal counts and scope. For the retained private files, use the original source and directories. Run `python3 -ISB matrix_controls.py` to exercise 94 mutations against the semantic checks independently of the initial file hash.

```sh
python3 -IB check_matrix_4a.py \
    --summarizer "$HEPTA/tools/summarize_hia_mcp_matrix.py" \
    --chain "$CHAIN" --modules "$MODULES" --ssh "$SSH_ROOT"
```

The private check reruns the original summarizer using `--extended --typed --arm64`. It also reopens each terminal record, stdin, stdout, stderr and controller inventory, compares lengths and request digests, verifies that every module response has a corresponding Worker receipt, and checks both refusal phases against their original limits. An early terminal audit treated ARM64 controller journals as Worker directories because their names also contained “owner”. The corrected audit enumerated Worker directories and controller journals separately, then matched their job identities. The original reports were unchanged. The public material omits machine addresses, credentials, private paths, request keys and job identifiers.

## New development run

Use clean Linux x86-64 checkouts at the two source revisions, their qualification Python environment and a Rust executable whose expected digest you verified independently. Keep its Runtime catalog history available. Build the local M3 chain with the original tool at the selected Hepta revision. The chain must include the cold, M0, M3, Core, JSON and three local generational Worker stages. Preserve the original locations of installed inputs. Select an empty private directory outside both source trees and the chain with mode 0700. The [runner](run_matrix_4a.sh) uses the original test entry points. The commands below explicitly start isolated, disposable OpenSSH fixtures under the current Linux user.

```bash
set -euo pipefail
args=("$HEPTA" "$RUNTIME" "$PYTHON" "$BINARY" "$BINARY_SHA256" "$CHAIN" "$WORK")
for step in init preflight modules default m0 m0core m3 core json typed extended arm64; do
    bash run_matrix_4a.sh "$step" "${args[@]}"
done
bash run_matrix_4a.sh matrix "${args[@]}" > "$WORK/matrix.json"
"$PYTHON" -IB matrix_terminals.py --ssh "$WORK/ssh" \
    --matrix "$WORK/matrix.json" > "$WORK/terminals.json"
```

Keep the original directories and operation handles after an interruption. A new campaign yields its own digests and timings. The public checker is specific to the recorded campaign.
