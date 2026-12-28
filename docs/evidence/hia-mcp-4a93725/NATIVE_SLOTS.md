# Native slot receipts across two machines

An arm64 macOS Rust controller reached an x86-64 Linux Worker through SSH. This separate development trial used [Hepta 4a93725](https://github.com/TrillionniumFoundation/Hepta/commit/4a937257d1763cead7844c905743bd5203fd2ba9) and [Runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1). The same Rust binary and tool catalog were used in the [ordinary Worker trial](README.md). This trial had its own Linux machine, private state, B3 compiler, campaign and three native helpers. No production service or shared slot was changed.

The [controller](native_slots_controller.json) made 42 calls across all 12 HIA tools in 80.759 seconds. Assembly v2 evaluated all 256 unsigned byte inputs. Adoption selected generation 1 at epoch 1. The stale adoption was refused. Rollback restored generation 0 at epoch 2 with the original artifact. There were 41 completed responses, one expected refusal and 42 confirmed terminal jobs.

A restarted controller replayed five requests and observed the original owners. A third controller read the full [Worker receipts](native_slots_receipts.json) for all 42 requests. An independent [Linux observer](native_slots_worker.json) matched the 42 stdout digests. It inspected the restored slot through the Worker service, checked the actual native journal at ordinal 13, stage 5, action 1 and the slot ledger at opcode 2. Both components matched their selected source, manifest and image hashes. The original [Runtime validator](https://github.com/TrillionniumFoundation/hepta-runtime/blob/ea03612e3814a02c0121e68dab66cd26e2eca0d1/tests/hia_native_helper_mcp_integration.py) compared the final response with that independent snapshot. No leases remained. This covers one post-rollback slot observation and replay. The separate private SSH matrix exercises snapshots while a lease is held.

The Linux cold replay used the original 180-second limit. Its report recorded 84.998 seconds, eleven passing controls and three identical compiler digests. The command wrote exit code 0 and its nested report recorded return code 0. The surrounding job runner reported exit 1 despite those records. The reason remains undetermined. A separate successful process validated the original report, nested report, source closure and B3 before building the helpers. A subsequent Linux recheck repeated validation. This cold run is separate from the M3 chain used for the development matrix.

## Recheck

Run `python3 -IB native_slots_check.py` here to compare the ledgers and sequence. With the retained private controller use `--private-root "$CONTROLLER_ROOT"` to match the binary, configuration, original calls, helper observations and all 42 raw logs. With the retained Linux evidence, run the following command using the same Python environment as the qualification.

```sh
python -IB native_slots_worker.py --root "$WORKER_ROOT" --hepta "$HEPTA" \
    --runtime "$RUNTIME" --cold "$COLD" > reproduced.json
cmp reproduced.json native_slots_worker.json
```

The public material omits hostnames, SSH settings, request keys, operation handles, private paths and compiler images. Public consistency checks alone cannot authenticate the machines.

## Independent reproduction

Use clean checkouts of the two revisions and a successful Linux cold qualification from the selected Hepta source. In a fresh private Linux directory, create empty `owner`, `worker`, `inputs` and `temp` directories. Run the [preparation script](native_slots_prepare.py) with an existing authorized development SSH alias and an absolute controller path.

```sh
python -IB "$EVIDENCE/native_slots_prepare.py" --hepta "$HEPTA" --runtime "$RUNTIME" \
    --cold "$COLD" --controller "$CONTROLLER_ROOT" --ssh-target "$SSH_ALIAS"
```

Privately transfer the resulting `prepared/runtime-config.json` to the controller and verify its digest. Keep the private roots separate from the source trees. Use the pinned client in `tools/hia_agent_native_qualification.py` with `--source-format hia-asm.v2`, a new campaign and the Rust stdio MCP command configured for that private root. The trial retained the 120-second Worker limit. After successful completion, [replay_private.py](replay_private.py) checks the original five receipts after restart. New campaigns produce their own digests. The three native helpers cover identity, journal and slot ledger operations. Whole-Worker native execution, module-generated object execution, service migration and production activation remain outside this trial.
