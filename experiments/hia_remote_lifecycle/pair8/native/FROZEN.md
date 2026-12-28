# Test mappings for an exact frozen Pair8 baseline

Run only with the original private [frozen qualification](../NATIVE_SSH.md) directory from Hepta `ad61c55263e033cf19234b91b07d6ec60f0ba11a` and Runtime `7daf7537daf43a665a7b8adf385149bbddc22c8c`. Use a trusted checkout containing this observer and the frozen receipt reader. The original Runtime binary must have SHA-256 `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325`. Supply independently recorded report and binary pins. Use Linux x86-64, 4 KiB pages, Python 3.12 and Z3 4.15.4.

## Reproduce

Set `OUT` to the absolute private qualification directory and `OBS` to a **new** path outside that directory. The first command below only rechecks originals and tests 32 in-memory changes. It loads no test image.

```sh
python -IB test_observe_frozen.py --directory "$OUT" \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"
```

Use the following explicit option only in a native test environment approved for the two fixed images. No SSH service, Rust process, compiler or linker is started by the observer.

```sh
set -eu
umask 077
mkdir "$OBS"
for i in 1 2
do
    python -IB observe_frozen.py --observe-frozen-test-builds --directory "$OUT" \
      --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA" > "$OBS/result-$i.json"
done
cmp "$OBS/result-1.json" "$OBS/result-2.json"
```

The observer starts a separate child with a fresh working directory and a minimal environment. The child verifies the complete receipt and private inventory, including all 52 and 8 original owners. It checks the exact static v2 preflight and regenerates the package proof and both supplied-image proofs. It compares the five queries for each image with the retained bytes. The only admitted images are the original ordinary Worker baseline ELF and the separate Pair8 operator ELF, pinned by their file, object and Core digests. The ordinary Worker candidate used by the scalar v9 comparison is not substituted for the operator build.

The child seals the two ELF files separately. It binds the resolved `calculate` entries to their own descriptors, checks the full RX segments including the baseline PLT and compares all 4,096 bytes of each executable page before and after the calls. Each function pointer must be rejected with a second sealed descriptor for identical bytes. In addition to the original one-case workload, each image is tested on all ordered byte pairs, 100 boundary pairs and 1,024 deterministic u32 pairs. The child then closes the descriptors and verifies the complete private inventory again. The report omits addresses, process IDs, paths and file handles.

## Limits

This is a supplementary local test under a trusted operating system, loader, libc, Python interpreter and checkout. The ordinary baseline assumes the Safe Core contract for abort. The fresh process isolates test lifetime and descriptor ownership. It provides no protection against a hostile host. Two observations cannot establish continuous integrity. This test does not invoke `hia_evaluate`, update a Worker ledger, enable the checked release profile, grant execution or deployment authority, mutate a slot, cover future calls or establish relative speed. The original outstanding obligations remain unchanged.
