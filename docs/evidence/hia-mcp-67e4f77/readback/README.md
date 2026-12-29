# Cross-host managed result readback

A new macOS arm64 Rust stdio controller ran the dual-lease lifecycle against a Linux x86-64 Worker over OpenSSH. The source pair was Hepta `67e4f7714b5761a7d63ad91ecd181858b5827835` and Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. This run used a fresh private state alongside the original three-image bundle. The previous campaigns remained untouched.

| Stage | Original Worker jobs | Restart replays | Observation |
| --- | ---: | ---: | --- |
| Cross-host f0 lifecycle | 28 | 9 | 29 typed calls, including duplicate adoption. Two generation-1 leases held across rollback. |
| Receipt and data pages | 36 | 36 | 11 retained artifacts totaling 1,815,386 bytes and 25 continuation cursors. |
| Independent slot checks | 2 | 2 | Both observed generation 0, epoch 2 and zero leases. The native ledger receipt matched the released snapshot. |
| Negative controls | 2 | 2 | A compiler cursor used with the output buffer returned `E_HIA_CURSOR`. Changing the output reference digest returned `E_HIA_ARTIFACT_IDENTITY`. |
| Total | 68 | 49 | The original 28 job records remained unchanged during readback. |

The new release and acquisition races again returned exactly one managed result and one durable release. Six ordinary consumer processes and fourteen managed ones opened the original Linux state. The stored call had completed, its owner was closed and no active leases remained. The managed and ordinary buffers had distinct artifact references. Their content digests matched.

## Trust boundary

`hepta/hia_owned_leases.py` assigns the immutable session binding to the trusted Runtime session owner. The name of an owner supplies no authentication. The selected catalog publicly exposes twelve HIA tools. It provides no managed acquire, invoke or release method. The Linux trusted consumer performed those operations. The Rust client used the existing `hia_read` and `hia_slot_status` methods for the subsequent cross-host verification. No execution method or authority was added. The complete-pipeline profile remained separate.

After closure, the Linux observer read the original store in immutable, read-only mode. It matched the call to the owner, session, generation, lease, compiler, evaluation, installation and three per-lease buffer metadata records. The operator transferred a private read plan over the authorized channel and independently supplied its digest. The plan carried artifact references, content sizes, identity pins and commitments. It carried no captured buffer contents or native images. The operator's digest binds the plan to that operator channel. The plan grants no proof or execution authority.

The macOS reader retrieved all data through Rust MCP. The seven receipts covered Core verification, encoding, lowering, build, evaluation, adoption and rollback. They matched the original typed controller reports. Only Core admission, behavior equivalence and encoding were proved. Lowering refinement remained unsupported. Evaluation recorded unchanged behavior. The controller also read the 719,784-byte compiler and the input, output and scratch buffers. The 361-byte program at the start of the output had the same digest as the independently tested ordinary program. The reader executed none of the retrieved bytes.

The Linux observer independently checked all 36 page slices against the retained files and every continuation cursor against the SQLite row for the exact artifact. It ran the original Runtime native status validator on both fresh snapshots. The controller fetched original terminal records with `process_status` and `process_read`. Both endpoints agreed on all 40 request, response, job and Worker report digests. Every restart returned the same typed response and left the inventory unchanged.

The database file digest changed as expected during the additional observations. Durable cursor and request records were created. The comparison covered the rows in the slot, version, lease, managed owner, managed acquisition, managed call, artifact and execution budget tables. Their joint digest remained unchanged. This campaign covers private observation and no production endpoint. An initial script transfer delivered an empty file and launched no controller. After checking the empty file and absent journal, the script was delivered separately. One actual readback campaign ran.

## Verification and reproduction

Run `python3 -IB check.py` from this directory. For a separate checkout, pass `--checkout "$H" --previous "$PARENT"`, where `PARENT` contains the [original dual-lease evidence](../README.md). The verifier checks 1,318 field substitutions and 20 contradictory variants. The redacted files carry digests and counts only. Checking retained raw bytes requires the private endpoints.

Use the [parent reproduction procedure](../README.md) for a fresh cross-host run with the same verified binaries, selected native bundle, trusted Linux consumer and private development SSH route. Use the cross-host steps only. Set `READER` to this directory. Keep each endpoint's staged files and all private data outside both source checkouts. Leave the original controller inventory and Linux jobs in place.

After the fresh lifecycle finishes and before further calls, run the following in the Linux drivers directory. Set `R` to the matching Runtime checkout. `cross_worker.json` comes from the original 28-job audit.

```sh
umask 077
"$P" -IB ordinary_audit.py --root "$H" --head 67e4f7714b5761a7d63ad91ecd181858b5827835 \
  --run "$PWD/cross/trial" > cross_worker.json
"$P" -IB - "$PARENT" "$R" "$PWD" <<'PY'
import json, runpy, sys
from pathlib import Path
parent, runtime, stage = map(lambda value: Path(value).resolve(), sys.argv[1:])
raw = runpy.run_path(str(parent/'audit_owned.py'))['raw'](runtime,stage,'cross')
with (stage/'cross_managed.json').open('xb') as out:
    out.write(json.dumps(raw,sort_keys=True,indent=2).encode()+b'\n')
PY
cp "$READER/owner.py" .
"$P" -IB owner.py begin "$PWD"
```

Keep the printed plan digest. Transfer only `read-plan.json` privately to the original macOS script directory. In that directory place `reader.py` alongside the existing pinned transport and replay drivers. Use the macOS Runtime binary and the independently recorded plan digest.

```sh
"$P" -IB reader.py "$BIN" "$PLAN_SHA"
"$P" -IB "$READER/recheck_private.py" controller "$PWD"
```

After the readback and replays finish, run these commands in the Linux drivers directory.

```sh
"$P" -IB owner.py finish "$PWD"
"$P" -IB "$READER/reconcile.py" "$PWD" "$R"
"$P" -IB "$READER/recheck_private.py" worker "$PWD"
```

Both endpoint rechecks work offline and require no new jobs. Collect the macOS `cross/controller-summary.json` renamed to `cross_controller.json` and `reader-controller.json`. From Linux collect `cross_worker.json`, `cross_managed.json`, `reader-worker.json` and `readback.json`. Run `python3 -IB check.py --rerun "$SUMMARIES"` on that set. Keep the private read plan, configurations, raw receipts, job records, journals, artifact references and SQLite files on the authorized endpoints.
