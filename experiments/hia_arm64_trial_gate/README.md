# An HIA checker for paired AArch64 schedule trials

[gate.hepta.inc](gate.hepta.inc) is a standalone HIA assembly unit. An agent can choose the two plans, target and minimum useful reduction in elapsed time. The checker consumes paired timings for a fixed pair at the requested margin. It emits a per-group mask and per-link-order counts. A host using this checker must establish measurement provenance, preserve the grouping and verify the plan identities, semantics and object digests separately.

The Linux [direct assembler](../hia_arm64_direct_cli) and the macOS [cross assembler](../hia_darwin_cross_source) both build this source directly. No C, Rust or LLVM code generator is needed for the checker. The Python authoring pass is optional. The Linux reproduction also compares the calculated executable with an independent encoder and predicts the unsigned macOS image. The macOS path checks the exact raw output before local ad hoc signing. It checks the signature and pinned image again before the tests. This pin includes the signing tool output on the measured machine.

## Binary format

All numbers are unsigned and little-endian. The input is exactly 6,160 bytes. It starts with the eight bytes `HIATRL01` and a u64 margin from 50,000 to 999,999 parts per million, inclusive. Groups 0 and 1 are the original two seeds and groups 2 and 3 are fresh seeds. Each group contains four consecutive link orders 0 to 3, each with 24 rows. A row contains the u64 link order, a u32 trial duration and a u32 prior duration in nanoseconds, both positive. The host sorts the two sets stably within each seed by link order. Group identity and the source of timing rows are outside this format.

A win requires `trial * 1000000 <= prior * (1000000 - margin)`. A group passes with at least 64 of its 96 rows and at least 13 in each of the four link orders. Bit 0 corresponds to the first seed. A caller must require all four bits before taking a timing-based alternative.

A successful output is exactly 152 bytes. It starts with `HIAWIN01`, then the margin, mask and 16 counts, all u64. Bad input returns the u32 error sentinel and the tested process wrappers exit with status 75 and no output. Treat any output buffer of a rejected direct call as unspecified.

## Reproduction

Use a trusted checkout of both projects and a new output directory. Set `H` to Hepta and `R` to [hepta-runtime at 3ebd02e](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3ebd02e069ac06d25816b5ddb92c682eff596b53). Set `ASSEMBLER` to the corresponding prebuilt `hia-target` on Linux or `hia-maker` on macOS. Use Python 3.12 on Linux and the system Python on the measured Mac. The Linux host used QEMU user mode. An optional authoring check uses the full Hepta checkout.

```sh
set -eu
d="$H/experiments/hia_arm64_trial_gate"
python3 -ISB "$d/build.py" "$ASSEMBLER" "$OUTPUT"
python3 -ISB "$d/check_gate.py" "$OUTPUT/hia-trial" \
    "$R/experiments/hia_arm64_shift_mcp/paired.jsonl" \
    "$R/experiments/hia_arm64_profile_mcp/paired.jsonl" > "$OUTPUT/replay.json"
cmp "$d/results.json" "$OUTPUT/replay.json"
```

```sh
python3.12 -IB "$d/author_gate.py" "$H" > "$OUTPUT/optional.inc"
cmp "$d/gate.hepta.inc" "$OUTPUT/optional.inc"
lean "$d/Trial.lean"
```

[Results](results.json) matched on Apple M5 macOS and Linux AArch64 under QEMU. The 96 recorded-input checks use 16 functions and six margins. They reuse the same paired trials. The 32 boundary inputs cover all 16 masks with two distinct failure modes. A further 112 generated inputs exercise integer boundaries and 49 invalid inputs check rejection. The transcript digest covers the request length, return code, request and actual response in order. Timing ratios in these tables describe the earlier schedule benchmarks. No candidate object is executed by this checker.

[Trial.lean](Trial.lean) was checked with Lean 4.19.0. It covers packing, arithmetic bounds, the score comparison, monotonicity for one pair, input and output positions, tallying, the link-order rule and the four-bit decision. It does not establish a refinement from the actual source or machine code to those lemmas, system call safety, a statistical guarantee or the performance of a new program.
