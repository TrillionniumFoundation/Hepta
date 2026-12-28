# Word-at-a-time HIA partition planner

The new [HIA assembly](partition.hepta) cut median elapsed time for the complete 62-source pass from **155.84 ms to 46.67 ms**, a **3.34× speedup**. All 62 source medians improved. The remaining elapsed-time ratios are 1.91× against Rust and 2.05× against C++. The new planner is an opt-in experiment. The original planner, adapter, compiler and release paths are unchanged.

| Program | Static executable bytes | Full pass ms | Child CPU ms | Largest 16 files ms |
| --- | ---: | ---: | ---: | ---: |
| Original HIA | 64,014 | 155.838 | 143.538 | 80.769 |
| Word-at-a-time HIA | 79,367 | 46.669 | 37.934 | 21.746 |
| Rust | 1,168,576 | 24.396 | 16.659 | 9.061 |
| C++ | 821,736 | 22.767 | 13.899 | 8.479 |

All entries are from the same four-way trial on an AMD Ryzen AI MAX+ 395 running Linux x86-64. Each pass sums the times for that command across the source set. Values are medians of 24 passes. The new planner reduced child CPU time by 73.6%, with 15,353 additional executable bytes. Across individual passes the paired elapsed-time speedup ranged from 2.91× to 3.73×. For the largest 16 inputs it reached 3.71× by ratio of medians. On every source the new command still took longer than both optimized comparison programs in median wall time. The experiment cannot attribute the entire remaining gap to any one stage.

## Changes and bounds

The [author](generate.py) emits an ordinary HIA v9 program with 11 functions and 209 blocks. The original compiler-3 builds it directly. The implementation uses existing little-endian word operations and the original 128 KiB workspace.

- The scanner checks two unaligned eight-byte words at a time, with eight pairs per unrolled newline search. A final bounded word loop and a scalar tail handle the end of the buffer. The equals scanner clips hits at the current line's exclusive end, including when a word contains part of the next line.
- The subtraction test for zero bytes can set extra flags above a match. Isolating the lowest set flag selects the first matching byte even with a borrow into a later lane. A wrapping multiplication maps that one bit to a byte index. The operand scan still counts every assignment, including repeated calls.
- Each function tracks an exclusive upper bound on its callees. Iterative Tarjan traversal rejects out-of-range targets, skips empty eight-byte ranges and visits the remaining targets in ascending order. The original component order, entry placement and weighted cut are preserved.
- The serializer copies complete matrix words, checking module topology at every set edge. A scalar tail handles partial words. Each output still includes the complete byte matrix.

## Evidence

The original HIA, Rust and C++ executable hashes match the [earlier comparison](../hia_partition_compare/receipt.json). Rust and C++ retained optimization level 3, native CPU targeting, static linking and LTO. All four commands were interleaved on the same two allowed logical CPUs, 3 and 6, on distinct physical cores. One child ran at a time. Each file saw all 24 invocation orders exactly once. Each command consumed the same module-count byte followed by the same assembly and had to produce every expected byte. The [5,952 samples](samples.csv) include process startup, pipe transfers, execution and exit. They exclude compilation, one warm-up pass per tool and the correctness checks. The host was shared. Its load, toolchains, image identities and time window are in the [receipt](receipt.json).

One pass covers 8,209,909 source bytes, 148,119 operations, 2,112 functions and 2,104 components. The independent two-pass SCC oracle, original source and expected output hashes remain required. [Workspace verification](verify_workspaces.py) also ran complete Core admission and checked function spans, edges, weights, component ordering and assignments against the original Word64 workspace and fact records. All [62 workspaces and 248 modules](workspaces.json) matched.

Each executable passed 515 additional controls, including 189 graph fixtures, 128 alignment cases, 14 dense rows, two long lines at the input boundary and 182 expected refusals. Each refusal required exit code 2 and empty output streams. These checks never entered the timing table. The [arithmetic tests](test_fast.py) cover all byte values in every lane, all 65,536 adjacent byte pairs for both delimiters, and all 256 binary matrix words.

## Reproduction

From this directory, recompute the [summary](summary.json) and run the arithmetic and evidence tests.

```sh
python3 -I -B analyze.py
python3 -I -B test_fast.py
```

For a new trial use the same prerequisites and environment variables as the [original comparison](../hia_partition_compare/README.md#reproduction). Use a separate clean measured checkout of [57627c2](https://github.com/TrillionniumFoundation/Hepta/commit/57627c2c9bf1f14af4938989fe1023ef56a3022c). Run the scripts from a checkout containing both experiments. Select two allowed CPUs on distinct physical cores. The driver regenerates the assembly and checks both HIA image identities before starting.

```sh
python3 -I -B compare.py --root "$ROOT" --compiler "$CC3" --output "$FRESH" --cpus 3 6
python3 -I -B verify_workspaces.py --root "$ROOT" --tool "$FRESH/fast" > "$FRESH/workspaces.json"
python3 -I -B analyze.py --root "$ROOT" --fresh "$FRESH"
```

To compile only the new assembly, pass it directly to the same verified native compiler.

```sh
"$CC3" < partition.hepta > "$OUT"
sha256sum "$OUT"
```

The resulting image SHA-256 is `5e3abe97a48b57c11e80f70336de33b11aae83ecf4d1e4de8fa5e9039e11c860`.
