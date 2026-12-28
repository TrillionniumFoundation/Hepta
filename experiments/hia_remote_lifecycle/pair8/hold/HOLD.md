# First frozen-baseline trial remains on HOLD

Of 52 original Worker operations, the controller recorded 51 acknowledged launches and one `launch_unknown`. The latter was zero-based call 1, the `hia_read` of the manifest issued by the initial `hia_describe`. The retained owner check stopped after six checks, before the restart and local build. The run lasted 519.973895992 seconds and reported zero cleanup errors.

The read-only review of the private originals returned exit 1 with `status=HOLD` and `diagnostic=original_terminal_matches`. The initial MCP observation reported `HIA_OPERATION_UNKNOWN`. The final response matched the original Worker stdout, and two process-status observations matched the original witnessed exit with code 0. The request, stdin, controller owner, launch nonce and output capture matched. **The original launch acknowledgement remains unconfirmed.** No action was retried or relabelled.

| Observation | Value | Interpretation |
| --- | ---: | --- |
| Controller record creation to supervisor start marker | 21,136 ms | This includes local preparation before the SSH deadline starts. |
| Launch transport budget | 20,000 ms | Encoding, queueing, SSH and the result share one monotonic deadline. |
| Supervisor start to original exit | 11,168 ms | This is separate from the 120-second Worker timeout. |
| Whole tool call | 33,166,609,056 ns | Fourth longest of 52. Includes private selection checks and subsequent observations. |
| Matching terminal observations | 2 | Both refer to the same original job. |

The first interval exceeds the transport budget by 1,136 ms. This is consistent with launch-path delay but cannot identify the cause. Controller creation and supervisor start markers use wall time. Neither identifies the exact beginning or end of the monotonic SSH budget. A missing, delayed or untrusted ACK shares one recorded state. The record does not distinguish these causes.

## Recheck without contacting a service

Use an absolute path to the redacted file or to the **first** private output directory with its original sibling `.private` directory still present. The SHA-256 of the original report is `ad63255d631e2ff05d3920b08c8506aaee6c2a914df4411124f4551c9206f1d9`. The summary SHA-256 is `0fb61dad583090997d95f272057a321bc6829337212abdb321e8346f949029b5`.

```sh
python -IB diagnose_hold.py --summary "$SUMMARY"
python -IB diagnose_hold.py --retained "$OUT"
SUMMARY="$SUMMARY" python -IB test_diagnose_hold.py
```

The diagnostic returns 1 for a matching mandatory HOLD and 2 for missing, changed or unverified inputs. Neither result permits release. The summary-only check reproduces the five original file digests and leaves `verified_original_terminal=false`. Only a separate check against the private originals can report `verified_original_terminal=true`.

The private check verifies the report pin, all 52 call intents and replies, complete owner inventories and the one uncertain read-only owner. It reconstructs the command, profile, idempotency key, stdin and request digest, checks supervisor start markers, verifies the exit witness against the exact terminal bytes and compares the raw Worker reply with the retained streams and original MCP response. Each unknown MCP response must carry the identical operation, request and `HIA_OPERATION_UNKNOWN` code with `observe_original`. The diagnostic never sends a request, reads credentials or changes a record. Output excludes account names, paths, handles, job identifiers, nonces, arguments and transport text.

## Where the two states originate

* [Runtime launch acceptance](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/src/mcp/runtime/jobs.rs#L4245-L4316) requires an operator systemd ACK with `ok=true`, the selected backend and expected unit. Transport errors and untrusted ACKs collapse into the same durable `launch_unknown`.
* The [systemd helper](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/src/mcp/runtime/jobs.rs#L3587-L3645) writes `launch.json` before printing its ACK. A matching file cannot demonstrate receipt by the caller.
* The [launcher](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/src/mcp/runtime/jobs.rs#L4498-L4511) passes 20 seconds to the [SSH transport](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/src/mcp/runtime/ssh.rs#L567-L589).
* The [HIA Provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/src/mcp/hia_provider.rs#L2417-L2468) can consume an independently witnessed original terminal. The [client](https://github.com/TrillionniumFoundation/Hepta/blob/ad61c55263e033cf19234b91b07d6ec60f0ba11a/tools/hia_agent_native_transport.py#L193-L239) observes the same bound operation. The [qualifier](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/tests/hia_pair8_mcp_integration.py#L173-L181) separately requires the original launch state to be `launched`.

## Isolating variability

1. Preserve this result. Compare the same manifest read in existing independent trials with identical source, binary and resource pins. Compare startup and post-start time separately. Account for competing builds, storage pressure, user-manager latency and SSH queue occupancy.
2. For any separately approved diagnostic trial, use a fresh private fixture on an otherwise idle host. Keep the original timeouts, process limits, private SSH policy, credential isolation and fail-closed gate unchanged. Vary one source of load per independent trial.
3. Record only monotonic duration counters at owner enqueue, physical SSH spawn, stdin completion, process exit and ACK validation. Capture a bounded reason category for deadline, transport failure, nonzero helper exit, malformed JSON or ACK mismatch. Exclude stdin, environment, private keys, raw stderr and identities.

Do not reissue, relabel or replace the original action. An independent later qualification cannot upgrade this first result.
