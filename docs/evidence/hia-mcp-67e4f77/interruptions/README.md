# Recovery while adoption and rollback are live

This private campaign used Hepta `67e4f7714b5761a7d63ad91ecd181858b5827835` with Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. The three native helpers and opt-in local f0 adapter were the same ones exercised in the dual-lease experiment. The Rust MCP binaries, regular tool catalog, target configuration and request-owner policy were unchanged.

The previous restart tests established replay of completed jobs. Here the original request was already accepted but still running when its observer was lost. After recovery, the test also withheld the first terminal answer from the lifecycle coordinator and restarted the controller again.

| Controller | Mutation | First state after losing observation | Subsequent accepted observations | Original jobs for this mutation | Final generation and epoch |
| --- | --- | --- | ---: | ---: | --- |
| Linux private SSH | Adopt | running | 30 | 1 | 1 / 1 |
| Linux private SSH | Roll back | running | 7 | 1 | 0 / 2 |
| macOS arm64 to Linux x86-64 | Adopt | running | 38 | 1 | 1 / 1 |
| macOS arm64 to Linux x86-64 | Roll back | running | 7 | 1 | 0 / 2 |

## Failure windows and independent checks

1. The test captured the original accepted operation, the request digest, the exact request key and the single new durable owner. It submitted an observation of that same operation. It checked for a direct OpenSSH child of its own newly isolated Rust controller while the response pipe was still empty. It then killed that private process group and checked for loss of the response. The trusted coordinator and the original Linux Worker were outside that group.
2. A new Rust controller listed the same tools and observed the same job in `running` state. A changed epoch under the same key produced the exact `HIA_OWNER_UNAVAILABLE` conflict. The original Runtime conflict validator verified its code, owner key, message, tool and retry guidance. All subsequent polls retained the original job and operation identity.
3. The recovery harness recorded a digest of the completed answer and withheld it from the coordinator. It terminated its own second Rust controller. A fresh process called the same tool with the original arguments, compared the recovered answer with the withheld digest and retrieved the original complete report using `process_status` and `process_read`. Only then did the coordinator receive the answer.
4. The Linux audit matched each original job, raw output, slot receipt, request digest and cost record to the same transition. There was one request row, one cost row and one original terminal job per affected mutation. Both generation-1 leases survived rollback. Each route finished with one completed managed call, a closed owner, zero pending calls, two retained slot versions and zero active leases.

The two positive routes total 56 distinct terminal jobs. Eight crash restarts recovered four interrupted observations and four withheld answers. The ordinary lifecycle check separately replayed 18 results after completion. The 82 additional accepted responses are polls of existing operations. The SSH fault was a loss of a specific live local observation process and its Rust parent. This does not establish a TCP handshake failure, network-wide partition, Worker host crash or recovery before an initial operation ID is known.

## Real cancellation and deadline

Two additional macOS-to-Linux cases each used a fresh private configuration and one `hia_slot_status` job. A test-only Linux process held a writer transaction on a new empty AgentStore. It applied no changes and rolled back the transaction after terminal publication. Each new Worker was observed running. Both stores were then checked for integrity and contained no request, cost, slot, version or lease rows.

| Control | Supervisor outcome | HIA result | Repeated observations |
| --- | --- | --- | ---: |
| Original-job cancellation, normal 120-second budget | `cancelled`, exit −15 | `unknown`, `HIA_WORKER_TERMINATED` | 3 |
| Private four-second deadline | `timed_out`, exit 124 | `unknown`, `HIA_WORKER_TERMINATED` | 3 |

The cancellation acknowledgement reported `stop_requested`, atomic identity and `termination_confirmed=false`. The subsequent original status and Linux exit witness established termination. Both output streams were empty and durable. The deadline case had no cancellation record. In each case a fresh controller retained the same operation, a changed target under the same key produced a conflict, and the next exact observation returned the original unknown result. There was no replacement job. The two negative jobs are excluded from the 56 completed lifecycle jobs.

The private Linux SSH fixture confirmed cleanup. No shared service, network setting, host credential, deployed profile or public API was changed. The owner still runs within the trusted Linux consumer. The experiment supplies no authority for remote managed execution or deployment. The negative cases deliberately establish an unavailable HIA result. No domain success can be inferred from an acknowledgement or a supervisor exit.

## Public verification

From this directory run `python3 -IB check.py`. A separate copy can use `--checkout "$H" --previous "$PREVIOUS" --adapter "$ADAPTER"`. The required previous drivers are in `docs/evidence/hia-mcp-67e4f77`, and the adapter is in `rust/hia-local-f0`. The checker regenerates the exact controller scripts, applies the original f0 and local bridge tests, joins the independent endpoint commitments and rejects 860 inconsistent variants. It does not need access to any private store. The raw evidence remains on the authorized machines. A preliminary offline Linux check assumed the macOS configuration location. Reading the original Linux fixture's prepared configuration resolved the path without dispatching any new job.

## Reproduction

Use the same clean source pair, locked helper bundle and reviewed opt-in build as in the [parent evidence](../README.md) and the local adapter instructions. Use only an authorized private development target and fresh isolated roots. These scripts intentionally interrupt only the test controller sessions they start. The test requires Python isolated mode, `/usr/bin/pgrep`, the original macOS and Linux Rust binaries, and fresh private controller state. Leave the shared service and existing SSH configuration unchanged.

1. Prepare the private sibling `helpers` directory and set `F` to this directory. On Linux run `"$P" -IB "$F/stage.py" "$H" "$PREVIOUS" "$ADAPTER" "$D/drivers" "$LIBRARY" "$APPROVED_LIBRARY_SHA"`. The staged controller wraps the ordinary controller call site. The trusted coordinator and local adapter remain unchanged.
2. Follow the same dual-lease procedure, substituting `interrupted_loopback.py` and `interrupted_controller.py`. Copy `disconnect.py` beside the macOS controller together with the pinned replay and transport scripts. Check the original configuration digest and all staged source pins. Retain the controller journals and raw jobs.
3. On Linux run the original ordinary audits to produce `local_worker.json` and `cross_worker.json`. From the drivers directory run `"$P" -IB "$ADAPTER/qualification/collect.py" "$PREVIOUS" "$R" "$PWD" > bridge.json`. For each lane run `"$P" -IB "$F/reconcile.py" worker "$PWD/$lane" > "${lane}_ledger.json"`. On each controller run `"$P" -IB "$F/reconcile.py" controller "$PWD/$lane" "$R" > "${lane}_recovery.json"` against the matching Runtime checkout. Rename the original controller summaries to `local_controller.json` and `cross_controller.json`.
4. Create two additional private configurations with the same preparation script, in directories `cancel` and `timeout`. For `timeout` only, make an isolated copy of `prepare.py` and change its sole `timeout_seconds=120,` to `timeout_seconds=4,` before preparation. Do not edit a prepared configuration. The original and modified driver digests were `0bce5b1fd0ec7f68eac13851d6d28b5ba0252673dcb7de10471e74c1ce8bb7f7` and `1a54bbac9211086fafc2be737c63e79734ff166eca6a05e2d823702c3fb290a3`. Place each original prepared configuration privately in the corresponding fresh macOS directory with an empty `controller` subdirectory. Keep its digest independently.
5. Place `hold.py` in the Linux driver directory and `stop.py` in the macOS controller script directory. For each case start `"$P" -IB hold.py "$H" "$case" "$CONFIG_SHA"` on Linux. Once its `lock.ready` marker matches, run `"$P" -IB stop.py "$case" "$BIN" "$R" "$CONFIG_SHA"` on macOS. The holder releases the lock after the single exit witness or on its own bounded timeout. Observe each case to completion before auditing it.
6. Run `"$P" -IB "$F/verify_stop.py" "$PWD/$case" > "${case}_worker.json"` on Linux and `"$P" -IB "$F/verify_status.py" "$PWD" "$R" > status.json` on macOS. Keep only the redacted JSON summaries, including the two controller outputs from `stop.py`. Run `python3 -IB check.py --rerun "$SUMMARIES"`. Matching in-flight evidence requires the original job to remain running across the first restart. A faster completion does not qualify that failure window.
