# Original compiler parser step checks

`tools/qualify_hia_selfhost_parser.py` starts with a fresh run of the
[pass verifier](HIA_SELFHOST_PASSES.md). It extends that check across
the original b31 call to f1 at linked address 17197. No compiler entry
is loaded or executed. This tool cannot change release admission.

## Scope

The new checks cover 71 bodies, 1,017 blocks, 4,909 Core operations,
67,027 machine instructions, 1,157 internal calls and three additional
libc fills. Together with the earlier checks all 126 function names
are accounted for, including f0 and the ten buffer helpers. The graph
uses the unrestricted f27 proof for calls from the parser.

Each new body gets a checked entry invariant and a pair of queries for
each block. The first requires a satisfiable live-in state. The second
compares the complete Core and machine steps, including matching traps
and preceding writes, all call arguments, ABI slots and outgoing transfers.
Each call continues on any matched normal return. This preserves a
conditional step relation through the outstanding cycles. It does not
establish that the calls terminate.

The three fills in f1.b7 use the original memset binding, two guards per
fill and identical byte ranges before each continuation. SysV, loader,
libc, initialized live data, exclusive mutable loans, trusted independent
models and pinned solver assumptions carry forward. The parser extends
the stack assumption to a disjoint 64 KiB. Composing every internal edge
including f0 to f1 and up to eight recursive f45 calls charges 62,736
bytes, with 16 KiB included for a leaf. The earlier 48 KiB assumption
is insufficient for this bound.

## Progress

Of 38 parser cyclic components, 34 have checked scalar ranks. These
include an unsigned decreasing chunk count in f14, strict growth of
the set of used flags in f90 and nested cursor increments. The checker
removes only reviewed progress edges before computing nested components.
Three outer loops are explicitly cut for step checking only.

A separate proof adds the 35th rank for f119. On normal return f31
produces a cursor between its incoming position and the input length
when the former is in range. The f30 step proof establishes that each
normal return has a valid cursor at least as large as the entry cursor.
The frame checks propagate these facts through f118 and the other calls
on the line scan. Every out-of-range 32-bit position precedes every valid
position in the order. This handles an initial corrupt cursor even when
the increment at b23 wraps on its four-byte store. The normal edge from
b23 to b1 must strictly advance in this order. The inner scan at b17 is
ranked separately.

| Remaining component | Missing fact |
| --- | --- |
| f1.b32 | Progress through blocks parsed by f3 |
| f3.b21 | Progress across the instruction parser f6 |
| f11.b1 | Progress of the queue cursor across the nested parse |

The outer f0 argument still needs byte 64 to advance on a continuing
parse and the pass-zero retry condition at byte 432 to stay cleared
once consumed. No unconditional f1 or f0 termination, whole-compiler
semantics or execution claim follows.

## Reproduction

Use a clean checkout and private output directories outside it. Follow
the pass qualification for the pinned manifest and both original SSH
object and image directories.

```sh
tool=tools/qualify_hia_selfhost_parser.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each run adds 2,481 fresh replays to the 2,352 prerequisite replays.
The output `parser.json` binds `passes.json`, the original object and
image, Core, checkout, block evidence, ranks and remaining obligations.
A timeout, unsupported transfer or unexpected solver answer fails the run.
