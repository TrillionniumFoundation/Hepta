# Holding a lease across rollback on two machines

This trial used the same [native helpers and two sources](NATIVE_SLOTS.md) with fresh Linux Worker, owner, slot and Mac controller state. The Rust process used SSH for the 42-call Assembly v2 loop. An independent consumer over a second SSH session acquired, invoked and released actual Linux leases. Each extra slot snapshot had its own request key. The consumer inspected the same slot immediately before and after each snapshot.

| Observation | Generation | Epoch | Leases | Active artifact |
| --- | ---: | ---: | ---: | --- |
| Before creation | 0 | 0 | 0 | Absent |
| After adoption | 1 | 1 | 1 | Candidate |
| After rollback | 0 | 2 | 1 | Baseline |
| After release | 0 | 2 | 0 | Baseline |

The candidate lease returned 16 for input 9 before and after rollback. A newly acquired lease selected the restored baseline and also returned 16. Both leases were released. A subsequent call on the retired lease returned `E_HIA_LEASE`.

The [controller](native_lease_controller.json) and [Linux Worker](native_lease_worker.json) agree on all four native snapshots and on the digest of all 46 distinct original reports. There were 45 completed responses and one expected stale adoption refusal. Reusing the missing-slot request key with different arguments returned `HIA_OWNER_UNAVAILABLE` without launching another job. Replaying the original key still yielded the historical absence. A fresh Rust process reproduced all four original snapshots. The controller inventory remained at 46 jobs.

## Evidence recovery

The original driver completed the calls, releases, conflict test, restart and terminal reads. An out-of-scope local variable then caused a Python error while serializing the summary. The [driver](native_lease_driver.py) now retains the refusal code outside the rollback callback. The [recovery script](native_lease_replay.py) checked the original trial, immutable journal, consumer inspections, lease identities and conflict. It requested the same four observations again and compared every terminal stdout with the retained bytes. The public controller summary comes from this recovery. It omits the elapsed time. No new owner, adoption, invocation, release or campaign was needed for recovery.

## Rechecking

Use `python3 -ISB native_lease_check.py` to compare the public records. With the original private controller add `--private-root "$CONTROLLER_ROOT"`. The latter also checks the private binary, trial, journal and individual reports. On Linux, `python3 -ISB native_lease_worker.py "$WORKER_ROOT"` regenerates the Worker record from its prepared candidate, original requests, terminal metadata and both streams. Each check passed. The scripts disclose no machine paths or private operation handles.

For fresh reproduction, use a separate campaign, empty state roots and the private Linux profile prepared for this helper bundle. The controller directory contains `runtime-config.json`, Linux `build.json`, the two original qualification tools under `client/tools`, their catalog under `client/docs`, `replay_private.py`, the Rust executable at `fast-target/debug/hepta-runtime` and the original Runtime integration client as `integration.py`. The private configuration designates that directory's empty `controller` subdirectory. Run the following in the controller root using the installed qualification environment. Verify all source and file pins against the selected development builds first.

```sh
python -IB native_lease_driver.py "$LINUX_RUNTIME_CHECKOUT" "$NEW_CAMPAIGN" \
    "$BINARY_SHA256" "$CONFIG_SHA256" "$BUILD_SHA256"
```

Keep the original journal and owner inventory on interruption. The recovery script here verifies this specific retained trial. This evidence describes a private native helper selection. It grants no deployment or object execution authority.
