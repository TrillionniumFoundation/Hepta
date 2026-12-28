# M3 across two machines

The controller used [Runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1) on macOS arm64. Its Rust stdio MCP process reached a separate Linux x86-64 Worker over an existing SSH destination. The Linux checkout and installation came from [Hepta 4a93725](https://github.com/TrillionniumFoundation/Hepta/commit/4a937257d1763cead7844c905743bd5203fd2ba9). The qualification client, transport and tool catalog matched that source. All runs used fresh private state for each selection and preserved the 120-second Worker timeout, 600-second context budget and 10-second native budget.

The M3 profile can emit development objects. It grants no authority to execute, adopt, roll back or publish them. Zero generated objects ran. In the [hosted trial](cross_4a.json), 42 calls exercised all 12 HIA tools on all 256 unsigned byte values in 94.837 seconds. Adoption produced generation 1 at epoch 1. The Worker refused the expected stale adoption and restored generation 0 at epoch 2. The final slot held the baseline. A restarted controller replayed five original requests. A third process checked all [42 terminal reports](cross_4a_receipts.json). Run `python3 -IB check_cross_4a.py` to verify the public sequence. The trials left the production service and its slots untouched.

## Observations

The [local Linux references](module_workers.json) cover five development profiles, 85 checks and 273 child processes. They include M0 with and without native Core. The [local verifier](module_worker_check.py) checked each installation manifest, final cleanup and both object identities. These counts exclude the SSH trials. The wall times below include two separately frozen contexts per selection, the intervening artifact reads and the controller restart.

| Installed selection | Successful calls | Unique jobs | Wall time (s) | Retained evidence |
| --- | ---: | ---: | ---: | --- |
| [M3](module_m3.json) | 43 | 39 | 207.62 | [Controller](module_m3_receipts.json) · [Worker](module_m3_bindings.json) |
| [M3 + native Core](module_core.json) | 45 | 41 | 379.15 | [Controller](module_core_receipts.json) · [Worker](module_core_bindings.json) |
| [M3 + native Core + JSON](module_json.json) | 47 | 43 | 664.22 | [Controller](module_json_receipts.json) · [Worker](module_json_bindings.json) |

Each selection received a 12,092-byte word-memory program and the entire 1,170,914-byte compiler. It emitted a 7,496-byte object and a 629,272-byte object respectively. For each subject, the Worker admitted the Core, emitted through the installed M3 image, and ran an independent encoding derivation. Both resulting object digests agreed with the local Worker gate on Linux. The controller then restarted and replayed the two original emission requests. The typed replies and all existing owner records were unchanged.

For each selection the second subject reused the same four discovery results. The ordered ledgers retain those calls. A third controller startup read terminal status and every stdout page for every unique job. Each Worker report matched its original request, profile, typed response, source and catalog. A separate Linux-side pass compared the controller ledger with the original stdin, stdout, exit record and retained artifact bytes. For native selections the [original validation routines](https://github.com/TrillionniumFoundation/Hepta/blob/4a937257d1763cead7844c905743bd5203fd2ba9/experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py) checked the retained Core observations for verification, emission and encoding. The JSON selection separately checks raw input at candidate import, verification and emission. The encoding proof carries the producer identity and makes no claim of a fourth raw JSON intake.

## Earlier temporary-storage attempt

An [earlier JSON trial](module_json_interrupted.json) completed its first 40 calls. During a concurrent build, the temporary filesystem reported a quota failure even though its aggregate free space was positive. Request 41 was an artifact page read. A new controller observed its original job and exact operation again. It still reported `finalizing` with no terminal publication. Its temporary exit file was empty. The observations establish timing without proving what caused the interruption.

No replacement owner was created. The independent encoding check and the three evidence reads completed. Forty of 41 unique jobs had confirmed terminal records. That trial remains incomplete. The separate JSON experiment used a fresh operator profile with private state on disk and retained the original time limits.

## Rechecking the evidence

Run `python3 -IB module_ssh_check.py` in this directory. Add `--stage m3`, `--stage core` or `--stage json` to select a single row. Public verification checks the evidence links, sequence, repeated discovery pages, object identities and profile boundaries. Run `python3 -IB module_ssh_controls.py` to test missing operations, duplicate owners, altered profile claims and changed source or object digests with recalculated evidence links. The public files omit machine names, paths, request keys and job handles. Public verification alone cannot authenticate a remote machine.

On the original controller, use `--stage` with the matching controller root. The first two selections share a parent directory. The disk-backed JSON selection has its own root. Add `--private-root "$CONTROLLER_ROOT"` to compare the retained binary, configuration, journal, original Worker reports and both objects. On the Linux host, run `python3 -IB module_ssh_bindings.py "$STAGE" --checkout "$HEPTA" --worker-root "$WORKER_ROOT" --reports "$REPORTS"` to reproduce the corresponding bindings summary from private storage.

## Reproduction in an isolated development environment

Use two private roots outside the clean sources and an existing authorized SSH destination. Each stage requires a matching successful local Worker qualification with both complete objects. Run the following steps with the same client source and installed compiler version. New request and installation identities yield new hashes.

1. On Linux, use the Python environment for Hepta's qualification suite. In the empty Worker root, run `python3 -IB "$REPORTS/module_ssh_prepare.py" inputs --checkout "$HEPTA" --chain "$CHAIN" --controller-root "$CONTROLLER_ROOT" --ssh-target "$SSH_ALIAS"`. Repeat with the stage name in place of `inputs`. The reusable preparation script replaces the observed private host label with `development`. Transfer only the private stage packet to your own controller. Compare its digest on both machines and keep the packet private.
2. In the private controller root place the verified Rust binary at `fast-target/debug/hepta-runtime`, the original client tools in `client/tools` and the pinned catalog in `client/docs`. Put the packet at `packet4-$STAGE.json`. With a Python environment including jsonschema, run `python3 -IB "$REPORTS/module_ssh_observe.py" "packet4-$STAGE.json" "$PACKET_SHA256" "$BINARY_SHA256"`. Keep the private state intact on interruption. Observe the original operation before taking further action.
3. For a completed trial only, verify the summary digest. Run `python3 -IB "$REPORTS/module_ssh_receipts.py" "$STAGE" "$SUMMARY_SHA256"` on the controller. The adjacent [replay helper](replay_private.py) verifies the original terminal records and reads complete stdout pages.
4. Save the reduced summary and receipts as `module_$STAGE.json` and `module_${STAGE}_receipts.json` in a new reporting directory. Run the Linux-side checker above against those copies. The pinned public checker describes this recorded installation and binary. A new run must be assessed against its own original identities.
