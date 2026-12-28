# HIA partition planner, two independent backend trials

The optimized HIA command took **26.124 ms** for a full pass over 62 sources. The original HIA command took 144.758 ms and the earlier word scanner took 40.624 ms. Rust took 23.625 ms and C++ took 20.477 ms. These are medians from the same 48 interleaved passes, including process startup, pipes and exit. Both independent builds produced byte-identical executables across all variants.

The optimized command remains slower than Rust and C++ on this workload. The median of paired wall-time ratios was 1.1146 against Rust and 1.2711 against C++. It beat Rust in 4 of 48 full passes and C++ in none. On a per-source basis it won 31 of 62 and 14 of 62 comparisons respectively. It improved on the previous scanner on all 62 sources and in every full pass. These figures apply to this planner and this Linux host.

## Measurement

Each trial rebuilt every executable and ran 24 complete passes. Every source appeared in each position twice per planner, with shuffled source order and reversed cycles. Programs ran sequentially on a shared AMD Ryzen AI Max+ 395 with affinity to logical CPUs 3 and 6 on separate physical cores. Other host activity was possible. Trial 1 and trial 2 use different shuffle seeds. The harness spawned a fresh process for each request, timed through process exit and checked all stdout bytes, empty stderr and the return code. Child CPU includes user and system time from child resource counters. Wall and CPU figures below are milliseconds per 62-process pass. Minor faults are medians per pass. None of the measured invocations had a major page fault.

| Program | ELF bytes | Wall 1 | Wall 2 | Wall pooled | Child CPU pooled | Minor faults |
|---|---:|---:|---:|---:|---:|---:|
| `hia` | 64014 | 142.652 | 146.545 | 144.758 | 136.571 | 4767 |
| `fast` | 79367 | 40.162 | 42.018 | 40.624 | 33.934 | 4859.5 |
| `edge` | 53257 | 31.375 | 31.499 | 31.382 | 24.831 | 4790 |
| `memory` | 78729 | 39.593 | 46.475 | 43.355 | 38.044 | 4859 |
| `full` | 52619 | 30.975 | 30.254 | 30.454 | 24.322 | 4789 |
| `compact` | 49590 | 30.580 | 31.084 | 30.857 | 24.405 | 4791 |
| `rows` | 79656 | 47.204 | 47.891 | 47.365 | 39.918 | 3240 |
| `both` | 49844 | 30.693 | 29.648 | 30.381 | 23.543 | 3169.5 |
| `fused_stock` | 85928 | 35.448 | 34.836 | 35.295 | 28.519 | 3316.5 |
| `fused` | 53765 | 26.001 | 26.807 | 26.124 | 19.944 | 3245 |
| `rust` | 1168576 | 23.598 | 23.639 | 23.625 | 17.620 | 4054 |
| `cpp` | 821736 | 20.786 | 20.301 | 20.477 | 14.766 | 4262 |

All **35,712 planner invocations** processed the same source frames. One pass has 8,209,909 bytes of genuine HIA source plus 62 framing bytes and 200,888 output bytes. The pinned [independent reference](../hia_partition_compare/reference.py) recomputes graph components, weights and assignments. It checks 2,112 functions and 2,104 components against the recorded per-source results. Both native comparators use the original [static non-PIE build commands](../hia_partition_compare/measure.py), with native CPU tuning, level 3 optimization and LTO. Rust is 1.99.1 and g++ is 15.2.0.

## What reduced the time

* `hia` is the 64,014-byte original. `fast` is the [previous word scanner](../hia_partition_fast/partition.hepta) built with the unchanged seed.
* `edge` changes the HIA compiler's cross-block argument moves. The verifier already requires unique definitions per function and current-block operand ownership. Different blocks have disjoint variable slots, so an argument can go directly into its target slot. Self edges retain the two-phase copy to preserve permutations. This change alone saved a paired median **9.196 ms** over `fast`. It won all 48 passes.
* `memory` uses a register move when the immediately preceding store leaves the exact word in RAX. It folds the final address addition into the x86-64 memory instruction after the existing guards. Alone it cost 2.656 ms more than `fast`. Combined with `edge`, the result `full` saved 0.729 ms against `edge`. These effects depend on the other changes.
* `compact` adds shorter unsigned immediate and signed displacement encodings. It shrank the image by 3,029 bytes against `full`, with a paired wall-time change of +0.185 ms. It is retained here for image size.
* `rows` initializes only declared rows and active group weights with the stock backend. It reduced page faults but cost 6.106 ms against `fast`. Applied to `compact`, this produced `both`, saving 0.445 ms. A separate poisoned workspace variant prefilled 128 KiB with 0xA5 before initializing active state.
* [fused.hepta](fused.hepta) handles the first 16 bytes of a long, open function line inside the scan loop. The exclusive newline offset bounds both loads. Declarations, short lines, calls and longer assignment prefixes retain the original validation. Built with the stock compiler, `fused_stock` saved 5.447 ms against `fast`. The same source with the compact backend, `fused`, saved 3.920 ms against `both` and 14.423 ms against `fast`.

All deltas are medians of same-pass differences. They need not equal the differences between marginal medians.

## Cost of launch, input and workspace initialization

These four standalone HIA diagnostics ran in a separate balanced series of 11,904 processes. They never counted as valid partition results. Each used the unchanged executable entry path. The empty probe consumed no bytes. Drain read the complete input and returned no bytes. Shape replaced the first eight input bytes with the expected output length and emitted that many zeros. Clear did the same after an extra 128 KiB workspace fill.

| Program | ELF bytes | Wall 1 | Wall 2 | Wall pooled | Child CPU pooled | Minor faults |
|---|---:|---:|---:|---:|---:|---:|
| `empty` | 752 | 6.472 | 6.699 | 6.519 | 3.474 | 174.5 |
| `drain` | 752 | 10.138 | 10.366 | 10.302 | 5.665 | 2212 |
| `shape` | 2436 | 10.520 | 10.258 | 10.383 | 5.702 | 2324.5 |
| `clear` | 2522 | 12.217 | 11.604 | 11.840 | 6.910 | 4309 |

An empty launch cost 6.519 ms per pass, about 105 microseconds per process. Full input added 3.822 ms in paired measurements. Writing an equivalent length of zeros had a paired delta of −0.021 ms, too small to separate from noise here. The additional fill cost 1.535 ms and roughly 1,985 more minor faults per pass. These probes isolate entry and buffer behavior. Their totals cannot directly predict gains inside a different code layout.

## Compiler and negative controls

[backend.py](backend.py) first requires a byte-for-byte regeneration of the pinned stock authoring source. It emits separate HIA compiler sources for four opt-in modes. Each is compiled by the verified seed, then compiles itself twice. Generation two and three must be identical. The compact compiler converged at 427,567 bytes, SHA-256 `88356122db8c5b7305b4694175fc7325342fb116caf8fda1f9e7824594d9a7ef`. Its 1,530 blocks leave six slots below the current limit. The resulting 53,765-byte planner has SHA-256 `ad91184c35013a8729387935735f5b098210ea14cb6b3ecd8b7b0ab2066a5033`. The staged compiler is experimental. This trial establishes neither complete compiler equivalence nor release qualification.

For each rebuild, all twelve planners and the poisoned candidate passed 333 valid and 182 refusal cases, including capacities through 1 MiB. Every rejection required exit 2 and no output. Before timing, all 62 real sources were checked once with each executable, including the poisoned candidate. [swap.hepta](swap.hepta) exercises a cyclic scalar self edge, a cross-block mutable-buffer permutation and unaligned mixed-endian word operations. The stock compiler and all four variants produced the expected bytes on four inputs each and rejected the illegal mutable-loan swap on the self edge.

## Replay and rebuild

From this directory, verify the committed records without running any benchmark binaries.

```bash
python3 -I -B test_study.py
python3 -I -B analyze.py | cmp - summary.json
```

For new measurements, use an absolute path `ROOT` to Hepta commit `57627c2c9bf1f14af4938989fe1023ef56a3022c`, a trusted Linux x86-64 `SEED` with SHA-256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`, and a new private `OUT` outside both source trees. This experiment and the two earlier experiments must be siblings. Select two permitted logical CPUs on separate physical cores. The source checkout needs the normal Hepta authoring dependencies. The comparison requires Rust, g++ and static runtime libraries.

```bash
set -eu
umask 077
mkdir -m 700 "$OUT"
for i in 1 2; do
  python3 -I -B study.py --root "$ROOT" --compiler "$SEED" \
    --fast "$(realpath ../hia_partition_fast)" --compare "$(realpath ../hia_partition_compare)" \
    --cpus 3 6 --trial "$i" --output "$OUT/run-$i"
  cmp fused.hepta "$OUT/run-$i/programs/fused.hepta"
done
python3 -I -B analyze.py --fresh "$OUT/run-1" "$OUT/run-2" > "$OUT/summary.json"
```

The two receipts bind source and image hashes, compiler generations, input order, build flags and sample streams. The four CSVs contain every timed invocation. [analyze.py](analyze.py) checks the source order, tool permutations, counts, image agreement, hashes and raw counters before recomputing [summary.json](summary.json).
