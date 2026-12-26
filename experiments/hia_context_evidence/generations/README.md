# Capacity v97 generation experiment

This independent Linux x86-64 development driver adapts TrillionniumFoundation/Hepta's
`experiments/hia_compiler_modules_v9_generations/run.py` and its protocol tests at
`13e44015971731d0e0e2efe6ef74fc8e868eb507`. It never imports or dispatches the
older generation entry point. It uses the original capacity-v97 builder, producer,
M0 selector, transport, owners and reconciliation functions from the clean checkout.

The exact source Git tree is `eb5ba2c844f8ee01aa6085cbf9ed750fbce771a2`.
The full inventory covers 4,555 tracked files and the compiler source map covers
1,140 files. The driver verifies the original raw-tree inventory, the source map,
the compiler source, the four-module partition, all five upstream implementation
pins and its own separately supplied SHA-256. Its schema is
`hepta.audit.external-capacity-v97-generations.v1`. It cannot issue the official
generation receipt, replace a cold gate, change a worker profile or grant
execution rights to an agent.

## Run

Use a normal non-promisor checkout at its original canonical absolute path.
Keep the driver in a separate private directory and choose a fresh output path
outside both directories for each command. Use isolated Python without inherited
`HEPTA_` or `HIA_` settings. The full run requires the original 38-call v97 M0
installation with all retained files. Take the manifest SHA-256 from its original
verified publication receipt. Do not substitute an inventory digest, cold image
digest or a newly computed pin for an unverified manifest.

Set the following Bash variables before running the tests and source check.

```bash
driver=/absolute/path/to/driver
source_root=/absolute/path/to/original-13e440159
runs=/absolute/path/to/experiments
driver_sha=b8cd8587edbf61ce2ca77ff3142e0a91e18f0c322a19dfe28bf8ac3665cd675a
head=13e44015971731d0e0e2efe6ef74fc8e868eb507
python3 -I -S -B "$driver/test_run_v97.py" --baseline-root "$source_root"
python3 -I -S -B "$driver/test_verify_v97.py" "$source_root"
generation=(python3 -I -S -B "$driver/run_v97.py" --driver-sha256 "$driver_sha"
    --expected-baseline-head "$head" --baseline-root "$source_root")
"${generation[@]}" --check-source --output "$runs/source-check"
```

After checking the M0 publication, supply its original installation and digest.

```bash
m0=/absolute/path/to/m0/installation-files/module-manifest.json
m0_sha=REPLACE_WITH_VERIFIED_M0_MANIFEST_SHA256
installation=(--module-manifest "$m0" --module-manifest-sha256 "$m0_sha")
"${generation[@]}" "${installation[@]}" --check-m0 --output "$runs/m0-check"
"${generation[@]}" "${installation[@]}" --output "$runs/generations"
```

The two preflights return zero native calls. Only the final command can report
`EXPERIMENT_COMPLETED`. Inspect `result.json`, the pinned `report.json`, the
controller and stage owner receipts, and the retained stage artifacts. A timeout
or incomplete experiment remains on hold even if earlier stages passed. If an
exception occurs before the report is created, inspect `controller.stderr.raw`.

## Review original receipts and bytes offline

Retain the complete output, checkout, M0 installation and original driver in
place. Capture the result and report digests independently when the run ends.
Use the values from that record in the command below. The verifier accepts the
existing output directory as a read-only input. Place the summary outside it.

```bash
report_sha=REPLACE_WITH_ORIGINAL_REPORT_SHA256
result_sha=REPLACE_WITH_ORIGINAL_RESULT_SHA256
python3 -I -S -B "$driver/verify_v97.py" --baseline-root "$source_root" \
  --output "$runs/generations" --module-manifest-sha256 "$m0_sha" \
  --report-sha256 "$report_sha" --result-sha256 "$result_sha" > "$runs/review.json"
```

The verifier reopens each original owner request, receipt and admission, checks
the monotonic event order and ECHILD, and follows the preceding generation pins.
It rechecks all 350 guarded backing files against their retained physical
identities and complete byte hashes. It reruns the read-only pairing and product
checks and directly compares the fresh owner, object and linked bytes to M0.
It launches no native compiler. The result digest is optional to support earlier
receipts. If omitted, the summary explicitly flags that the top-level result was
not independently pinned. Supply it whenever available.

Only the fixed field names, stage names, digests, status, counts and source
identifiers belong in the review summary. The raw run directory contains local
paths, process IDs and physical file metadata. Keep it private. Copying it to
another machine changes the underlying file identities and prevents a complete
custody review. A summary can be reviewed elsewhere, but cannot reconstruct
the original physical files or authenticate the execution host.

## Scope and expected counts

| Group | Stages | Native calls | Product |
| --- | ---: | ---: | --- |
| M0 | 4 | 31 | Controlled interruption with no admitted artifact, slot and two flat executions |
| M1 | 5 | 48 | Fresh owners, full module compiler, slot and two flat executions |
| M2 | 5 | 48 | Rebuilt from M1 |
| M3 | 5 | 48 | Rebuilt from M2 |

The 175 calls comprise 72 candidate compiler calls, 72 cold reference calls,
30 graph/frontend/object/linker calls and one controlled post-return SIGTERM.
The reference products are comparison inputs only. Each new generation rebuilds
all four owners, then uses them to regenerate the four original object hashes
and the exact v97 linked payload. It compares complete output and workspace
buffers, then reconciles original backing files and physical identities after
the supervisor confirms ECHILD. Positive flat successors reproduce the original
628,108-byte cold B3. The linked module image is 679,936 bytes.

The original controller limit is 180 seconds. Each stage retains 20 seconds wall
time, 10 seconds CPU, 256 MiB address space and 8 MiB stack. Cleanup is limited
to 3 seconds. Keep the original role-specific arenas and 1 MiB compiler buffers.
Python still supplies partitioning, workspace framing, supervision and comparison.
The experiment concerns one exact compiler and its fixtures. It establishes no
general program equivalence, Rust safety comparison or cross-platform guarantee.
