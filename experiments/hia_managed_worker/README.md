# A macOS client and a Linux M3 Worker over managed process calls

An ARM64 macOS client generated 18 canonical requests for a Linux x86-64 Worker. The Linux installation reported the pinned M3 compiler, native Core and private JSON owners. The client received the complete 7,496-byte word object. Its SHA-256 matched the [single-host SSH matrix](../../docs/evidence/hia-mcp-439ec91/matrix.json). Core admission and the encoding check both returned `proved`.

## What crossed the boundary

The experiment used the two development nodes' existing managed process API. A relay dispatched a fresh client and Worker process per turn through `process_start`, read durable terminal states with `process_wait` and reassembled stdout with `process_read`. The client on macOS consumed each Linux reply and produced the exact bytes for the next request. The Linux Worker ran with a private store, a bounded artifact directory and the existing installation. The emitted object remained unexecuted.

The [process pairs](pairs.json) cover 19 client jobs and 19 Worker jobs, including installation discovery. They exclude setup, independent checks and read-only status calls. All 38 job identifiers were distinct. Each job published complete, synchronized logs with no stderr. The 25 Worker log pages contained 177,628 bytes. The client consumed the complete Worker responses, including large integers serialized as UTF-8, without a floating-point round trip in the relay.

The [client](client.py) verified the compiler and backend profiles against the M3 producer for Hepta `439ec91e217a13deec50d91043088c2dd1ffaeb1`. The 12,092-byte owned program and four word-memory cases came from that checkout. Four input artifacts were submitted before opening the context. Its wall budget remained 600,000 ms with 10,000 ms of native execution budget. The Worker timeout was 45 seconds per process. The client read the build and both verification receipts and the object through issued references.

### Recovery

After the encoding check, the next Worker received the original keyed emission bytes. Its entire Worker report matched the original. A separate status and log read of the original managed job recovered the same terminal record and all 1,730 bytes. The [client audit](audit.py) checked the saved intent before each response and reconstructed all request owners from the tool, arguments and selected backend. The [read-only database check](ledger.py) independently hashed all nine request records and 17 charge entries. Both digests matched the client. There was one emission charge, one candidate attempt and no leases, slots or versions. The immutable database was unchanged across verification. The [second verifier](native.py) checked two Core observations and three JSON intakes against the issued handles, the actual canonical program and the selection's owner bindings.

The [private replay aggregate](checked.json) records 27 rejected transcript mutations, including duplicate jobs, altered pages, unconfirmed publication and a changed keyed response. A new client process repeated the complete audit byte for byte. [Native observations](native.json) refer to the same private SQLite snapshot.

### Limits

The registered HIA route exposed native helpers with the default contract. Its selected profiles lacked a self-hosted compiler, delivery and execution. No configuration, credentials, registry or system SSH settings were changed. The fixture used generic managed process calls to the explicit one-request Worker. This establishes two-machine request and response interoperability. The dedicated Rust HIA adapter, a source pin for the running controller, transport-level SSH attestation and recovery after restarting that controller remain unverified across machines. The [private SSH matrix](../../docs/evidence/hia-mcp-439ec91/README.md) covers the paired Rust binary on one host.

## Checks

From this directory, the public checker verifies the joins, boundaries and byte counts and rejects ten more inconsistent aggregate records. It does not reauthenticate the private jobs.

```bash
python3 -I -S -B check.py
```

With the two original private workspaces available to their owners, run the first check on the controller. Run the last two checks on the producer with a quiescent database, the original source, successful installation chain and Python environment. Both producer scripts are read-only.

```bash
set -eu
( cd "$CLIENT" && /usr/bin/python3 -I -S -B audit.py --check ) | cmp - checked.json
"$PY" -I -S -B ledger.py "$STATE" > "$NEW_OUTPUT/ledger.json"
"$PY" -I -B native.py "$HEPTA" "$CHAIN" "$STATE" word | cmp - native.json
python3 -I -S -B - "$NEW_OUTPUT/ledger.json" <<'PY'
import json, sys
if json.load(open(sys.argv[1])) != json.load(open('checked.json'))['ledger']:
    raise ValueError('ledger mismatch')
PY
```

### Repeating the managed process exchange

Use two approved operator aliases, fresh owner-only directories, the pinned source and its matching completed M3 installation. Keep private job identifiers, stdout, issued references, paths and evidence files on those nodes. This experiment has no network setup or credential-handling step.

1. The controller workspace contains the client and audit scripts and `selected.json` equal to the client's `PIN`. Pass the exact `wire` bytes for `tools.hia_word_memory_cases.owned_program()` and the four cases in the pinned `run_worker_qualification.py` as base64 values named `word` and `workload`. Include the fresh absolute Worker `state_root` in the same inputs object. Their digests must match the client.
2. In the Linux checkout invoke `/usr/bin/env -i PATH=/bin:/usr/bin "$PY" -B -E -s -m hepta.hia_agent_worker` with `--artifact-root`, `--selfhost-module-profile`, `--selfhost-compiler-manifest` and `--selfhost-compiler-sha256`. For step zero append `--installation-manifest` and send empty stdin. For subsequent calls append `--state-root`, `--request-json-stdin` and the three expected worker, backend and catalog digest flags from the pinned installation.
3. Retain one operation key and body per launch. Reobserve the original job on uncertain delivery. Check the job host, executable, arguments, operation key and cwd. Read stdout and stderr in independent, contiguous byte ranges of at most 16,384 bytes, with exact lengths against the terminal record. The private row contains the exact stdin and stdout strings, the owner fields `id`, `execution_mode` and `request_digest`, and the terminal state without the launch nonce. Require all conditions in `check_owner`.
4. In the macOS workspace run `/usr/bin/python3 -I -S -B client.py N` with a JSON object containing that row under `row`. Include `inputs` only for step zero. Each invocation validates the entire prefix and saves its next intent before returning stdout. Forward that stdout verbatim until the client returns the final replay aggregate. The keyed emission replay has an independent managed process key.
5. Read the original emission job with `process_status` and `process_read`. Run both producer checks after all Workers exit. The private seal input contains `producer` and `controller` arrays of owner, terminal and creation time records, the reobserved original row, the ledger output, client source digest and controller platform as specified by `audit.verify`. Run `audit.py --seal` once, then `audit.py --check` from a fresh process. Fresh job identities and database hashes will differ.
