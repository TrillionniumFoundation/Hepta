# Compiler f0 over Rust stdio MCP and OpenSSH

Two separately prepared development runs used Hepta `e61e6136b1751c7b596dfb9021fe8b3c0c75f43e` and Runtime `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. Both used a Linux x86-64 Worker. The first controller ran on macOS and crossed to Linux via an existing development SSH target. The second ran on the Linux host through Runtime's unprivileged local SSH fixture. The local daemon exited cleanly and its private authentication files were removed.

| Independent run | Logical calls | Original Worker jobs | Calls replayed after restarting MCP | Cold consumers | Lifecycle | Controller incl. replay and job reads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| macOS to Linux | 29 | 28 | 9 | 6 | 112.853 s | 128.995 s |
| Linux loopback | 29 | 28 | 9 | 6 | 120.533 s | 136.072 s |

Each run included two identical adoption calls sharing one original job. Each restarted controller replayed both emits, evaluation, adoption, rollback and four snapshots. A third controller opened all 28 original jobs through MCP, verified durable completion and read the full Worker output. The per-run owner inventory stayed unchanged. An offline Linux audit bound each original input and output to the ordered tool journal and installation, checked byte counts and log durability, then joined the receipts to the observed compiler and consumer results. All 56 original reports had distinct digests across the two runs.

## What executed

* `f0_coordinator.py` adapts the pinned `tools/qualify_hia_agent_buffer_lifecycle.py` orchestration. It imports the original compiler sample, ToolClient, Session, ColdConsumer and native invocation helper. It sends typed calls to the controller over a separate private control stream and adds four slot observations. The cross-host control stream itself uses SSH. Each tool invocation goes through Rust MCP and its SSH job owner. The six cold consumer operations per run execute directly on Linux against the original state directory.
* Both imported the same frozen compiler into baseline and candidate. Core admission, identical-Core behavior and encoding were proved. General lowering refinement returned `unsupported`. Both builds used `hia-direct` with a linker, producing the same 719,784-byte native compiler. The original f0 budgets were 600,000 ms total and 60,000 ms native. Evaluation returned `unchanged`.
* Baseline and candidate VM and native executions agreed on the three return values 361, 4294967295 and 4294967294 and all three buffer digests for each case. The native compiler produced a 361-byte program. All 7,831 bytes after the image retained the original fill. The new image returned 4000000007, 700000001 and 700000001 for inputs 0, 1 and 255 while preserving the corresponding output bytes.
* Snapshot triples (generation, epoch, leases) progressed through (0,0,0), (1,1,1), (0,2,1), (0,2,0). A generation-1 lease invoked f0 after rollback. A fresh acquisition saw generation 0. The old lease returned `E_HIA_LEASE` after release.

The controller here is a privately started Rust stdio process. Production activation, an installed remote MCP service, a checked-release encoder selection and general compiler refinement remain outside this result. No agent cost or performance comparison follows from these runs.

## Verify the retained evidence

Run `python3 -IB check.py` in this directory. It pins the six execution/audit scripts and four redacted JSON summaries, reconciles both ends and checks 118 field mutations and 20 semantic contradictions. Rechecking the original logs requires private access to the runs. This directory contains only summaries and code. It does not distribute job identifiers, host configuration, leases or raw process logs.

## Reproduce with fresh state

Use clean full checkouts at the two commits above. Use the existing Linux Worker Python with its Hepta dependencies. Build the Rust MCP binary from the selected Runtime on each controller and verify its digest independently. Use absolute paths. Put the scripts in a new private directory outside both repositories on each host. Place the exact Hepta `tools/hia_agent_native_transport.py` beside `controller.py` on both controllers. Reserve `TMPDIR` inside a private writable directory. The controller and preflight require the operator's existing authorization for execution and writes to the selected development area.

Linux preparation and loopback, from the private script directory, use the following shell variables. `P` is the Linux interpreter, `H` and `R` are the two checkout roots, `BIN` and `BIN_SHA` identify the Linux binary. `MAC_ROOT` is the absolute macOS path of its private script directory and `TARGET` is the configured Linux SSH destination used by macOS.

```sh
umask 077
"$P" -IB loopback.py "$PWD/local" "$H" "$R" "$BIN" "$BIN_SHA"
"$P" -IB prepare.py "$PWD/cross" "$H" "$R" "$MAC_ROOT/cross" "$TARGET"
```

On macOS, create empty private `cross` and `cross/controller` directories. Transfer only the generated Linux `cross/prepared/runtime-config.json` into the macOS `cross` directory via the authorized development target. Verify its digest against the one printed by preparation. Use the macOS interpreter and binary here.

```sh
"$P" -IB controller.py "$PWD/cross" "$BIN" "$BIN_SHA" "$CONFIG_SHA"
```

On Linux run the independent audit for each completed stage. Keep the private JSON configuration and raw logs on their original hosts.

```sh
for stage in local cross
do
  "$P" -IB audit.py --root "$H" --head e61e6136b1751c7b596dfb9021fe8b3c0c75f43e \
    --run "$PWD/$stage/trial" > "${stage}_worker.json"
done
```

Collect just those two summaries and the corresponding `controller-summary.json` files renamed `local_controller.json` and `cross_controller.json` in a separate directory. Use `python3 -IB check.py --rerun "$SUMMARY_DIR"` to check a fresh pair without requiring the historical JSON digests. The source, compiler, installation, behavior and transport criteria still apply.
