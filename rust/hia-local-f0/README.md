# Local Rust adapter for the frozen f0 owner

This standalone crate and its Linux bridge cover one private nonproduction workload. No service, public tool, default dispatch, deployment configuration or installed package is changed. The crate exports no executable. A default build returns disabled. A feature-enabled build also needs the host's explicit opt-in, an existing trusted owner and independent session and library digests.

## Trust boundary

The embedding program already owns an authenticated local Runtime session. It supplies an existing `OwnedSlotLeases` from the original service, the SHA-256 of the frozen session it authorized and the separately reviewed library SHA-256. An owner name, an artifact reference or a digest supplied by a tool caller cannot authenticate a session. This component belongs only inside the trusted same-user consumer.

`LocalF0::bind` checks the canonical binding, selected implementation, native owner transition, fixed compiler, exact f0 arguments, evaluation reference and nonproduction slot pattern. The session pin covers all object IDs, URIs, slot, installation and configuration. `LocalF0::verify` checks the typed result, including exact buffer sizes and content digests. The narrow C entry point borrows bounded immutable buffers for the duration of a call. It returns the checked operation tag or the receipt tag with 256 added. It has no transport or execution primitive.

`local_f0.py` loads only the sibling `libhia_local_f0.so` in a private directory. It requires a read-only regular file owned by the current user, verifies the original library pin and loads a sealed memory copy. The adapter checks the existing build, evaluation, proof receipts and original compiler bytes. It passes the approved operations to the original owner API. It validates the result and reads the retained buffer metadata against the managed lease. The underlying owner remains responsible for transaction ordering, request conflicts, pending invocation fencing, original proof and execution checks, release, restart safety and durability.

| Host method | Only permitted operation |
| --- | --- |
| `acquire()` | Acquire key `hold` for the bound generation 1 and exact retained compiler. |
| `lookup()` | Inspect the same acquisition. A pending `call1` remains observable. |
| `invoke()` | Invoke `f0` using key `call1` with the fixed 436-byte input and frozen buffer arguments. A confirmed retry must return the original result. |
| `release()` | Release `hold` using the owner fence. No forced release of pending work is available. |
| `close()` | Require an explicit prior release and close against the exact single acquisition plan. |

The interface accepts no command, destination, filesystem path, function name, request ID or workload override from a caller. There is no new MCP method. The previous 12-method catalog and complete-pipeline selection exclusion still apply. The Python host continues to call the original service. Rust decides whether the fixed binding and returned evidence match this adapter. A verifier failure after dispatch leaves an unknown outcome to inspect through the original owner. It never authorizes a fresh key or an automatic retry.

## Build and tests

On Linux x86-64 with the locked crates available locally, run these from this directory.

```sh
cargo fmt --check
cargo test --locked --offline
cargo test --locked --offline --features trusted-local-f0
cargo clippy --locked --offline --features trusted-local-f0 --all-targets -- -D warnings
cargo build --locked --offline --release --features trusted-local-f0
sha256sum target/release/libhia_local_f0.so
```

The private trial used rustc 1.99.1. Three default tests and eight feature-enabled tests passed. The tests cover opt-in, binding drift, changed identities, command or argument overrides, canonical framing, mismatched result types, pending observations, altered buffers, close receipts and fresh verifier instances. The library used in the trial was `a4e8797dda9b8b76a259c0d95429711a5afde53c9603e542f8523f4f3a345f33`. A separately rebuilt binary needs its own approved digest. The test fixture uses synthetic object identifiers and the public frozen compiler test input.

## Live evidence

The base source pair was Hepta `67e4f7714b5761a7d63ad91ecd181858b5827835` and Runtime `38390c14a411840473924fc1e4f115adc921e4ca`. The standalone bridge was staged outside both clean checkouts. One Rust stdio controller used the private Linux SSH fixture. An independent macOS arm64 controller used the existing authorized development route to the Linux x86-64 Worker. In both cases the adapter ran inside the local trusted Linux consumers.

Each route produced 28 original terminal jobs, nine restart replays, six ordinary and fourteen managed fresh consumers. Twelve of the fourteen managed processes used the bridge. Two controls intentionally called the original legacy release or a different invocation key after release to test their rejection. Per route the adapter recorded 43 accepted Rust checks, including binding checks and successful result checks. The disabled mode, incorrect library, incorrect session and premature close were refused independently. The original service refused pending release and duplicate invocation. A later process recovered the same result without entering the body again. The two generation-1 leases remained held during rollback. The final owner was closed with no active leases or pending invocations.

The same macOS controller then used the existing observation methods to verify seven receipts, the compiler and three buffers. It read 36 pages, obtained two fresh zero-lease snapshots and observed two specific negative controls. All 40 additional jobs replayed after restart. The Linux audit independently matched each page, journal and receipt. The eight authority tables retained the same joint digest. The 96 original jobs and 58 replays across the two routes exclude the first failed fixture below. Lowering refinement remained unsupported, and no production qualification or whole-toolchain self-hosting claim follows.

The first Linux fixture stopped after 23 jobs because its CPython build omitted `fcntl.F_ADD_SEALS`. Both acquiring children failed before reaching the barrier. No managed invocation ran. The empty managed owner was closed with the existing cleanup API and the single ordinary lease was released. The private SSH fixture shut down and zero active leases remained. `qualification/first-failure.json` retains the separate commitments. The corrected bridge uses the Linux x86-64 UAPI constants if CPython omits them and verifies all four seals before loading. Both successful trials used fresh directories.

## Recheck and reproduce

Run `python3 -IB qualification/check.py` from the crate directory within the repository. For a separate tree supply `--checkout "$H" --previous "$PREVIOUS" --readers "$READERS"`. The previous dual-lease evidence is under `docs/evidence/hia-mcp-67e4f77` and its readback scripts are under `readback`. The public check regenerates the live drivers, verifies the original lifecycle and joins the Rust tags, consumer records and both readback endpoints. Raw private bytes still require the original local records.

For a new trial, use the parent evidence procedure to prepare a matched, pinned helper bundle outside both source checkouts. Keep the original clean source pair for the live Worker. Place `helpers` next to a fresh drivers directory. Use the independently approved local build digest and the installed requirements of the original private trial. Replace just the driver staging step.

```sh
umask 077
"$P" -IB qualification/stage.py "$H" "$PREVIOUS" "$D/drivers" \
    "$PWD/target/release/libhia_local_f0.so" "$APPROVED_LIBRARY_SHA"
```

Use those staged drivers for the Linux fixture and macOS cross-host lifecycle as described in the previous evidence. The ordinary preparation script and same operator-approved SSH route are unchanged. Use the new controller and coordinator digests printed by staging. Run both original `ordinary_audit.py` commands before any additional observations. Save the two controller summaries as `local_controller.json` and `cross_controller.json`. From the Linux drivers directory, set `Q` to this crate's qualification directory and collect the pre-read state.

```sh
"$P" -IB "$Q/collect.py" "$PREVIOUS" "$R" "$PWD" > bridge.json
"$P" -IB - <<'PY'
import json
from pathlib import Path
lane = json.loads(Path('bridge.json').read_bytes())['lanes']['cross']
del lane['bridge_checks'], lane['bridge_denials']
with Path('cross_managed.json').open('x') as f:
    f.write(json.dumps(lane,sort_keys=True,indent=2)+'\n')
PY
```

Continue the previous readback procedure at `owner.py begin`. Keep the operator plan, original records and credentials private. Collect only the four original summary files, `bridge.json`, `readback.json`, `reader-controller.json` and `reader-worker.json`. Run `python3 -IB qualification/check.py --rerun "$RESULTS"` for the new paired reports. The first failure belongs to the original campaign only.
