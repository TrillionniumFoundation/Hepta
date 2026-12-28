# Read-only recovery of contended HIA discovery results

All eight uncertain observations in the [original three trials](../hia_mcp_parallel/README.md) had a completed peer in the same request group. The eight original jobs still report `unknown`. Each job exited normally, durably publishing a Worker rejection. The read-only lookup returns the original observation and the corroborating completed response as separate records. It grants no authority to execute a request.

## Why an original job can stay uncertain

The [Worker journal](https://github.com/TrillionniumFoundation/Hepta/blob/0833b58fbced0cbeac2c45b3349ad9474f9aa81d/hepta/hia_agent_service.py#L1200-L1203) records intent before it has a result. A concurrent request can see this reservation and return `E_HIA_REQUEST_UNKNOWN` with `observe_original`. The [Rust adapter](https://github.com/TrillionniumFoundation/hepta-runtime/blob/ea03612e3814a02c0121e68dab66cd26e2eca0d1/src/mcp/hia_provider.rs#L2445-L2449) preserves the original job ID and request digest. Rust also maps an unconfirmed child termination to the same controller code. The reader therefore requires the precise reservation rejection in the original Worker bytes. It rejects termination uncertainty, failed startup, missing durable output and unrelated errors.

Each controller has its own job directory. Reading one rejected job again only returns that rejection. An operator with access to all four records can check for another controller in the *same* trial whose original Worker published the identical request's completed response. This evidence cannot identify which controller first committed a result when two returned the same completed bytes. It covers only `hia_describe` with section `manifest` and observation key `parallel:race`. Execution, publication, cancellation and cross-host recovery are outside its scope.

## Recorded outcomes

| Input | Completed observations in each trial | Uncertain observations matched | Uncertain observations changed | Additional owner RPCs |
| --- | --- | ---: | ---: | ---: |
| [Private archive reviewed offline](historical.json) | 1, 2, 1 | 8 of 8 | 0 | 0 |
| [Fresh loopback OpenSSH on the original tree](live.json) | 1, 1, 1 | 9 of 9 | 0 | 48 |
| [Fresh loopback OpenSSH with the local store fix](patched.json) | 1, 1, 1 | 9 of 9 | 0 | 48 |

The original SSH sessions had already ended. The historical matches use the archived initial and restart captures. All three original report digests match their earlier publication. The underlying Worker response ID can recur across these trials. The reader requires the original job, canonical request digest, selected installation and identical Worker profile, including the state root, within a single report. Every completed peer must agree on both response bytes and the SHA-256 of its raw Worker output. A conflicting or missing completion fails the lookup. The public summaries hash job IDs and terminal records. The raw operation IDs, manifests, host paths and controller inventories remain private.

For each successful live trial the original parallel workload first produced 14 distinct durable jobs. The readback stage then opened four fresh Rust MCP controllers with the unchanged configuration. Each readback used only `process_list`, `process_status`, `process_read` and another `process_list`. All 24 readbacks verified the original job inventory, terminal metadata, cursors and byte-identical output. No new Worker was launched by recovery. The qualification also checked that all eight daemons which started in this series exited normally, removed their temporary credentials and left existing SSH configuration alone.

The private test exercised each of the 26 original uncertain job IDs individually. The returned peer payloads matched the qualifying completions. Eighteen altered inputs per successful report were refused, including missing peers, another job, another profile, a changed request digest, undurable output and a termination error. Seven additional tests cover the RPC allowlist and lookup boundary.

## Failures kept separate

[Three attempts remain on hold](holds.json). Two original-tree runs had independent first-use requests fail while opening a new SQLite journal. In both, one Worker terminated on `PRAGMA journal_mode=WAL` with a locked database. Neither failure qualifies as a reserved request. A third attempt selected changed source with the old selfhost contract and correctly failed before SSH startup.

The local fix limits waiting to the initial WAL transition, before any request intent. It applies a single ten-second deadline to `SQLITE_BUSY` and `SQLITE_BUSY_RECOVERY` at that statement. It requires actual WAL mode and restores SQLite's ten-second busy timeout for regular work. It never retries a request, transaction or effect. Both source contracts were regenerated, and a new full cold qualification passed before the patched SSH trials. The local trial used Hepta tree `22b6f2e5acc0b9cdeab02d6b50a56ecad90d6f8e` built on `0833b58`, with Runtime `ea03612`. The local commit ID in the evidence identifies a private qualification checkout.

A separate [four-thread test](stress_store.py) created 500 fresh journal directories per source version, then reopened each directory four ways. With SQLite 3.54.1 the [original source](stress-baseline.json) encountered 132 busy errors in 2,000 first opens. The [patched source](stress-patched.json) completed all 2,000 first opens. All 4,000 reopens across both versions succeeded. Counts depend on scheduling. These are contention checks on one Linux x86-64 machine.

## Reproduction

Run `python3 -I -B check.py` and `python3 -I -B test_recovery.py` from this directory for public integrity and boundary checks. To check a private archived trial, keep its reports, runtime configurations, cleanup evidence and raw captures together. Supply the trusted original report SHA-256, original job ID and original request digest. All three pins are required for a single-job query. The following reader works offline.

```bash
python3 -I -B reconcile.py --job-id "$JOB" --request-sha256 "$REQUEST_SHA" \
  --report-sha256 "$REPORT_SHA" "$TRIAL"
python3 -I -B test_recovery.py "$TRIAL"
```

Add `--include-peer-result` to the private single-job query to return the completed payload. Omit all three pins to summarize complete trials. Add `--live-evidence` to a summary or test to require the full readback transcript and captures.

For new trials follow the [parallel setup](../hia_mcp_parallel/README.md#reproduction), including the environment and exact source revisions. The following opt-in command creates a new discovery workload before the read-only recovery phase. Use only the offline reader above to inspect existing jobs.

```bash
set -euo pipefail
umask 077
root=$(mktemp -d "$XDG_RUNTIME_DIR/hia-readback-XXXXXXXX")
"$P" -I -B qualify.py --hepta "$H" --runtime-source "$R" --runtime "$BIN" \
  --expected-binary-sha256 "$(sha256sum "$BIN" | cut -d' ' -f1)" \
  --cold-report "$COLD" --private-local-root "$root" --allow-private-local-sshd \
  --output "$root/trial"
"$P" -I -B reconcile.py --live-evidence "$root/trial"
"$P" -I -B test_recovery.py --live-evidence "$root/trial"
"$P" -I -B stress_store.py --hepta "$H"
```

To reproduce the patched tree on a separate clean `0833b58` checkout, apply only `hepta/hia_agent_store.py` and `tests/test_hia_agent_store_wal_startup.py`. Regenerate the two contracts with `tools/qualify_hia_mcp_author_closure.py --update-contract` and `tools/generate_hia_selfhost_contract.py` in that order. Commit the four files locally, then run the source gate and a fresh cold replay. From this directory use `"$P" -I -B prepare_store_trial.py --hepta "$H" --output "$STAGED"` with a fresh staging path. This checks the exact Git tree before binding the scenario to the local commit and updating the observer's scenario digest. Run the staged scripts with `--parallel "$STAGED/base"` and the matching new cold report. Keep all staging paths and raw evidence outside the measured repositories.
