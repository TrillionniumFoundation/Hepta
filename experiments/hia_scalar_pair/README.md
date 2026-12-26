# Rechecking Linux x86-64 and macOS ARM64 scalar observations

This offline check accepts exactly one successful `linux-x86_64-reference`
run and one successful `macos-arm64-scalar-object-hosted` run produced by
`tools/hia_platform_evidence.py`. It reads the complete evidence directories.
It never invokes a transferred binary or a command from the retained rows.
Supply independently recorded SHA-256 values for each original
`TERMINAL.json`. Computing both pins from a newly received bundle alone
cannot establish its origin.

Run from the repository containing this verifier. The example assumes that
`../candidate` is a separate trusted Git checkout of the source originally
run on both machines. Use the same versions of the emitters, qualifier and
observer here. A checkout with changed producer sources can produce different
receipts and must be reviewed separately. Keep the evidence and its directory
structure private. No original host paths or hostnames are needed as options.

```sh
python3 -B experiments/hia_scalar_pair/test_check.py

workspace=$(cd .. && pwd -P)
set -- --source-root "$workspace/candidate" \
  --expected-commit 8f2d791e23e6fca42084f17267683eaa144d2a9a \
  --linux "$workspace/results/remote/desktop/linux-exec" \
  --linux-inputs "$workspace/results/remote/desktop/linux-inputs" \
  --linux-sha256 cdac6d1e9f46fbc8933b019e86cc0614f8276a80fa0bf08435d0e7ba87406719 \
  --mac "$workspace/results/remote/mac/mac-exec" \
  --mac-inputs "$workspace/results/remote/mac/linux-inputs" \
  --mac-sha256 9ead70c0c91f91b6def52f28580d2c332610dac6f0d2261c32b379d911b47922
python3 -B experiments/hia_scalar_pair/check.py "$@"
python3 -B experiments/hia_scalar_pair/retained_controls.py "$@"
```

The first test uses synthetic source controls. The last test needs both real
runs. It validates the original pair, then changes private in-memory copies
and refreshes enclosing hashes for eleven rejection controls. Neither test
changes the supplied files. To check a new pair, replace the source checkout,
commit, directories and both independent pins together.

## Acceptance scope

The verifier recomputes the complete tracked source manifest, compares every
fixture with the canonical workload, checks both command histories and their
streams, and regenerates all 22 objects and their build receipts. It replays
the original observer parser on the retained stdout and compares the 868
ordered scalar returns. On macOS it also checks each Mach-O symbol, the
recorded loaded address relative to the image base, pre/post loaded bytes
and mapping facts, and the observed integer registers and stack pointer.
Linux contributes the original functional x86-64 reference. The normalized
return digest covers the first three space-separated fields of each case
line followed by one newline. The fixture digest covers the canonical
filename-to-SHA-256 JSON map including its final newline.

For the recorded pair above, the normalized return digest is
`bd68ed13638fe73d4ffcbabe2bc3465c08c3e9c03d639687d19f77cfac177f10`.
This checks a finite set of retained observations. It supplies no independent
host attestation, Linux loaded-byte claim, full ABI proof, mobile execution,
LAN installation, Linux AArch64 qualification or whole-release approval.
