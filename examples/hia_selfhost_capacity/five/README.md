# Four and five internal results for v9 executables

This is an opt-in FRAMES experiment. A local HIA helper can now return up to five
scalar values in the ordinary untagged v9 `selfhost_exec` path, subject to the
existing type rules. The external executable entry point still has its one
status word. The compiler continues to reject six results in this experiment.

## Scope of the edit

[The HIA change](tuple_mode.hia.inc) changes one selection in `tuple_limit`.
The original explicit v6/v7 ELF case retains its previous behavior. A small
v9 module with executable format 2 and no recursion tag selects the same
existing five-value machinery. The ordinary limit for other inputs stays three.
The independent large-source emitter, public ABI and input-size cutover are
unchanged. For example a module above the 1 MiB small-request cutoff still
uses the earlier large-source route. This is not evidence of a general
five-result language or ABI limit.

The call site and signature parser both use the selected count. The old
layout already stores the fourth and fifth destinations at scratch intervals
[1120,1136) and [1136,1152). The temporary source IDs use [1160,1200).
The hidden five-result transfer area uses five 16-byte slots [496,576).
A sixth result would require new space. Increasing a constant alone is
insufficient.

## Reproduce

Use a Linux x86-64 checkout with Python 3.12, GNU patch and coreutils. Build
FRAMES following [the text seed instructions](../../../experiments/hia_agent_audit/SEED_X64.md)
and the original [bootstrap](../frames/bootstrap.sh). Set F to the resulting
`frames` directory containing the two HIA programs, reader and second-stage
binaries. Set T to a private working directory with fresh output paths.
Set INPUTS to the unmodified [586d7e1](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757)
tree. These commands run from the root of the development checkout.

```bash
set -euo pipefail
L=examples/hia_selfhost_capacity/five
A=experiments/hia_agent_audit
bash "$L/rebuild.sh" "$F" "$T/build" | cmp - "$L/rebuild.log"
C="$T/build/second/compiler"
python3 -IB "$L/returns.py" "$F/second/compiler" "$C" | cmp - "$L/returns.json"
```

[The two-stage rebuild](rebuild.log) uses the existing HIA reader for Core
and the earlier wide compiler for the initial products. Each new wide compiler
rebuilds itself and the ordinary compiler from both HIA and JSON. Both Intel
Xeon and AMD Ryzen produced identical logs. The fixed scalar suite runs both
compilers over 84 test configurations using v1, v2 and Core, 504 compilation
attempts in all. The sample count includes deliberately repeated spellings.
The original accepts 36 configurations, the new version 69. The original
accepted products stay byte-identical. All 15 six-result configurations still
decline without output. All 828 new-product calls per host match the expected
ordered words, including results kept live across a second call and reversals
within equal-type groups.

## Application and corpus checks

Build the three-result enumerator in M using the [move instructions](../../../experiments/hia_author_agent/MOVE_OPTIONS.md).
Its earlier four-result form returned a separate permission bit. [This source
diff](four.diff) recovers that exact module. The old compiler declined the
four-result module. Both versions of the enumerator now run on the same
pinned input texts and emit identical tables for 1,175,063 result records
covering 801,920 potential moves in 555 files. Only the two fixed enumerators
are run. The repository inputs are data.

```bash
python3 -IB "$L/compare_moves.py" "$INPUTS" "$A/products.plan" "$F/second/compiler" "$C" "$M/moves.hepta" | cmp - "$L/compare_moves.json"
mkdir "$T/regression"
cp "$A/products.plan" "$T/regression/"
sed 's/358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db/bc77b175d36434fd7662cb6e20e3a2136b0ac9c24658d3eb5e57ea397081b4d0/' "$A/replay_586.sh" >"$T/regression/replay.sh"
bash "$T/regression/replay.sh" "$INPUTS" "$C" "$T/replay" | cmp - "$L/replay.log"
```

The Intel Xeon and AMD Ryzen [compiler regressions](replay.log) retained all 620 product hashes,
613 distinct products, 83,880,707 output bytes and 49 raw-input refusals.
Only the compiler pin in the replay harness changes. The 49 routed sources
still require their original explicit requests. This test compares producer
outputs and does not execute those 620 products.
