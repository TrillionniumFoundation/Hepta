# Reusing HIA buffer descriptors across basic blocks

The compiler already checks where a borrowed buffer came from and whether it is the root for the current loan. [borrow.patch](borrow.patch) uses those facts to avoid copying a root descriptor to a new stack slot at every basic-block boundary. The optimization changes generated machine code while keeping the HIA source program, type checks, buffer checks, resource checks and limits fixed.

## Scope of the change

Apply the complete patch to an unmodified checkout. It includes the earlier [full backend](../hia_partition_qualify/README.md). Compared with that backend, only two behaviors change.

* On an edge to a different block, omit the argument copy for a root with a nonzero external formal origin. Every accepted incoming edge must agree on the external origin and loan relationship. Self edges retain their staged parallel copies.
* On a load of such a root, read its pointer or length from the corresponding function argument slot. An origin of zero and a nonzero loan parent each independently prevent this substitution. Locally owned storage, derived loans and scalar slots retain their existing handling. Function calls and tail calls still stage their arguments.

The shared value is a descriptor. The contents of a mutable buffer remain mutable. The candidate does not cache bytes read through a descriptor. The earlier full variant remains separately reproducible. This is an isolated Linux x86-64 candidate with no change to production M0, installed compilers or release hashes.

## Qualification

| Source under test | Checked files | Cold wall time | Outer checks | Fixed Core | Matched controller cases |
|---|---:|---:|---:|---:|---:|
| [399323c](qualification.json) | 2,101 | 89.718 s | 11 / 11 | 5,157 / 5,157 | 1,206 |
| [d4d84c5](repeat.json) | 2,110 | 70.847 s | 11 / 11 | 5,157 / 5,157 | 1,206 |

Each replay used an independently regenerated program and support contract in a private checkout. The unchanged 180-second wall limit applied to each cold source export. Both had identical flat generations at 362,633 bytes, SHA-256 `1b3ed50d9feebd14c0fc8b043a3955aefaa9aa4a8a76ee7245e730144b6af730`. Both modified-wrapper sequences converged at generation two. The resulting command stabilized at 363,175 bytes. The generated assembly used 127 functions, 1,531 blocks and 8,113 operations.

The unchanged tests include conflicting formal origins at a control-flow join, queued owners, ended loans, mutable tail calls with a late entry block, ELF outputs, output capacity and overflow. Each compiler build also ran the earlier [swap program](../hia_partition_next/swap.hepta) with four byte sequences and refused its incompatible mutable-loan permutation.

For each snapshot, both stock and candidate completed 26 controller tests and 681 requests across seven filters. The verifier compared 525 extra URI buffer observations, giving 1,206 input and output pairs per snapshot. The full controller still awaits three schema filters. The two receipts bind matching filter products and case inventories.

The [owner comparison](owners.json) used the fixed 57627c2 owner inventory. Both compilers produced 58 direct flat images and ELF objects and linked the latter with unresolved symbols forbidden. The earlier full compiler produced 5,533,627 flat bytes. Reuse produced 4,354,932 bytes, compared with stock's 7,455,829. The four existing direct refusals remained unchanged. The catalog ran eight cases across both linked and flat forms. These checks establish compilation and linking coverage across the set and targeted execution coverage.

## Record performance

Each block rebuilt the full and new compilers through three generations. All six programs verified the same 75 controls, then warmed up on all 71 real batches. Each timed call started a new process and verified full stdout, empty stderr and the expected exit code. The six-way order is balanced per batch, including predecessor pairs. The four blocks made 20,448 measured invocations. The [receipt](report.json) binds every CSV, the original data inventory and all program images. The retained stock programs were used for compilation checks only.

Times are median milliseconds per complete 71-process pass. Blocks 0 and 3 used the original CPU set. Blocks 1 and 2 used CPUs 3 and 6 on separate physical cores. Child CPU includes user and system time. The [reference study](../hia_records_full/README.md) describes the workload and native compiler settings.

| Program | ELF bytes | Wall 0 | Wall 1 | Wall 2 | Wall 3 | Pooled wall | Pooled CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full + original batch | 42,789 | 426.309 | 447.451 | 465.633 | 429.744 | 434.447 | 415.219 |
| Reuse + original batch | 29,398 | 302.821 | 322.168 | 344.977 | 305.136 | 306.792 | 290.599 |
| Full + bulk | 122,070 | 103.490 | 112.341 | 115.459 | 105.218 | 106.766 | 93.381 |
| Reuse + bulk | 76,031 | 89.606 | 96.497 | 100.390 | 88.643 | 91.484 | 78.647 |
| Rust | 1,166,528 | 65.695 | 74.569 | 77.037 | 65.467 | 68.613 | 56.582 |
| C++ | 821,736 | 63.644 | 73.150 | 71.483 | 65.073 | 66.808 | 53.824 |

The median paired wall reduction was 28.89% on the original batch and 13.78% on bulk. Both improvements held across all 48 passes and all 71 per-batch medians. On bulk, reuse took 33.31% longer than Rust and 37.69% longer than C++. It won 14 batch medians against Rust and two against C++. Neither comparison produced a faster complete pass. [summary.json](summary.json) reports the per-block and pooled measurements.

## Replay

Run offline from this directory alongside the earlier studies.

```bash
python3 -I -S -B test_borrow.py
python3 -I -S -B analyze_borrow.py | cmp - summary.json
```

For fresh evidence, use absolute resolved paths to three clean Hepta Git checkouts. Set `BASE` to 399323c908b81c55857b08ed94bba332d7121a73, `ROOT` to d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9 and `ROSTER` to 57627c2c9bf1f14af4938989fe1023ef56a3022c. Set `SEED` to the trusted M3 executable with SHA-256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. Use Linux x86-64 with the usual Python authoring dependencies, Rust, g++, static libraries and binutils. Select a new absolute `OUT` outside all source trees. Choose two available CPUs on distinct cores from an original set of at least three CPUs.

```bash
set -eu
umask 077
HERE=$PWD
COMPARE=$(realpath ../hia_record_compare)
FULL=$(realpath ../hia_records_full)
PRIOR=$(realpath ../hia_partition_qualify)
BULK=$(realpath ../hia_record_bulk/bulk.hepta)
mkdir -m 700 "$OUT" "$OUT/first" "$OUT/second" "$OUT/tmp"
export TMPDIR="$OUT/tmp"

check_descriptor_reuse() {
  base=$1
  work=$2
  (
    umask 022
    git clone --no-hardlinks "$base" "$work/isolated"
    cd "$work/isolated"
    git apply --check "$HERE/borrow.patch"
    git apply "$HERE/borrow.patch"
    python3 -I -S -B tools/generate_hia_selfhost.py
    python3 -I -S -B tools/generate_hia_selfhost_contract.py
    python3 -I -S -B tools/generate_hia_selfhost_contract.py --check
    git diff --check
    umask 077
    python3 -I -B tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
    python3 -I -S -B tools/qualify_hia_controller_stdio.py --directory "$work/stdio"
  )
  (cd "$base" && python3 -I -S -B tools/qualify_hia_controller_stdio.py --directory "$work/stdio-stock")
}
check_descriptor_reuse "$BASE" "$OUT/first"
python3 -I -S -B qualification.py --root "$OUT/first" --stock "$OUT/first/stdio-stock" > "$OUT/qualification.json"
check_descriptor_reuse "$ROOT" "$OUT/second"
python3 -I -S -B repeat.py --root "$OUT/second" --first "$OUT/qualification.json" > "$OUT/repeat.json"
python3 -I -B measure_borrow.py --root "$ROOT" --compiler "$SEED" --output "$OUT/runs" \
  --compare "$COMPARE" --cpus 3 6 --source "$BULK" --full "$FULL" \
  --program "$OUT/first/isolated/examples/hia_bootstrap/selfhost.hepta"
python3 -I -B owners_borrow.py --root "$ROSTER" --compiler "$SEED" --scripts "$PRIOR" \
  --build "$OUT/runs/build-3" --output "$OUT/owners"
python3 -I -S -B analyze_borrow.py --records "$OUT/runs" > "$OUT/timing-summary.json"
```

The original first comparison reused the matching stock stdio receipt from the 399323c baseline. The recipe regenerates it. The timing analyzer recomputes supplied sample streams and includes the published owner totals. The raw compiler and controller artifacts are required for fresh private qualification and remain outside the repository.
