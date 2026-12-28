# Repeating the Android lexer comparison on 74 new HIA sources

The HIA lexer took about 4% less paired time than C++ on these files. The margin was smaller than the 8.3% measured on the [earlier 411 files](../hia_lex_arm/README.md). The Rust comparison again uses optimized IR with an LLVM vector adapter. These data say little about other targets or complete compilation.

[Inventory](inventory.json) contains **every** new .hepta path between 8476a26 and ad61c55. The one edited old path is excluded. None of the 74 file digests occurs in the earlier input set or twice in this set. Most come from one bootstrap experiment family (69 of 74). Project authors have seen these sources. This is a disjoint input comparison, with no claim of blind sampling.

The same scanner bodies process 1,324,003 input bytes and emit 399,563 little-endian token rows (4,794,756 bytes) per sweep. Every file fits the original borrowed output buffer. No file needed the large-input retry loop. The untimed reference scan checks every byte. All six entries run with 19 ABI controls and 40,960 edge cases on each invocation of the harness.

| Process rotation | HIA ms | C++ ms | Rust + LLVM ms | Paired HIA / C++ | Paired HIA / Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| [0 to 5](round-1/summary.json) | 3.196 | 3.344 | 3.591 | 0.9567 | 0.8909 |
| [5 to 0](round-2/summary.json) | 3.211 | 3.342 | 3.587 | 0.9595 | 0.8955 |

These are warm wall-time medians on a single USB-connected Android ARM64 phone (API 36). Each round launches six separate processes. Each process runs one first pass and six measured blocks with rotating order. Paired ratios use the median of six process medians of within-block ratios. HIA was slower than C++ in one of the 72 warm blocks. It was faster than the Rust control in all 72. [Recomputed ratios](results.json) include process-level resampling intervals. The repeated trials share one phone, OS, data and build. They do not measure energy use or isolate thermal state. The benchmark ran from temporary files on the phone, with input and PIE hashes checked before and after and cleanup confirmed. It installed no app.

## Reproduction

Use the measured ZIP from the original [kit build](../hia_lex_arm/kit.py) and Git objects for the two commits. The ZIP digest is checked before reading. Use Python 3.12.16 and zlib 1.4 for the recorded compressed identity. The uncompressed stream digest is the portable input identity. From this directory run the following commands with a fresh output directory.

```sh
python -ISB prepare.py "$KIT" "$WORK" | cmp - inventory.json
python -IB check.py "$KIT"
python -IB check.py "$KIT" --images "$OLD_PIE" "$NEW_PIE" | cmp - results.json
```

The middle command recomputes both measurement summaries, checks the source files and rejects altered workload fields without needing a phone. The last command additionally reads the two original PIEs as data. HIA and Rust retained all four code hashes. The two C++ functions each have exactly one changed ADR instruction. Their 256-byte class table and 128-byte count table remain byte-identical. Both ABI entry addresses and the call from the C++ lexer to its count routine were resolved independently.

To reproduce on an authorized device, use the original kit's NDK and Android procedure with the generated android.zip and corpus.gz. Run the analyzer on the six unmodified result files in launch order. Keep raw device identifiers private. The binaries and compressed corpus are reproducible intermediates.
