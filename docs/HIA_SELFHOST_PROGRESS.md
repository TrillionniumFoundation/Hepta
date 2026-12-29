# Conditional progress of the original compiler parser

The [parser step verifier](HIA_SELFHOST_PARSER.md) leaves three parser
cycles and two caller facts open. The progress verifier reduces all five
to the two table bounds below. It does not execute the compiler or grant
release permission. The original byte bindings, exclusive loans, disjoint
64 KiB caller stack and remaining parser assumptions still apply.

## The two conditions

| Site of the first f37 call | Linked address | Required unsigned value on normal return |
| --- | ---: | ---: |
| f59.b23 | 389221 | At most 4,294,967,295 |
| f94.b4 | 511351 | At most 3 |

These bounds apply at each visit from the original f1 invocation. They
are obligations for a proof over prior table construction and reuse.
The checker does not infer them from the table schema or from a single
example input.

The f59 parameter becomes an offset in a dynamic byte store. Without
the bound, a local block state permits that store to target the function
counter. The f94 arity controls a loop that fills three result slots.
Without the bound, the local read can return five. The two satisfiable
queries are witnesses within the block models. Reachability from f0 has
not been established for either witness.

## What follows from the conditions

The verifier walks the 96 nonleaf bodies reachable from f1. For each
direct write that could affect a protected byte, a query checks its actual
address, including the selected output or workspace loan. The byte
ranges of the 32-bit and 64-bit fields include all constituent bytes.
The earlier helper proofs supply word effects on normal returns. New
helper checks prove the additional frame, error and bounds properties
used by the induction. The result vector proof carries initialized
prefixes of width zero through three and checks the index passed to
f105 before applying its preservation fact.

| Component | Strict step | Bounded unsigned measure |
| --- | --- | --- |
| f3.b21 | b24 to b21 through f6 | 32-bit instruction count at 112 |
| f1.b32 | b35 to b32 through f3 | 32-bit block count at 96 |
| f11.b1 | b4 to b6 or b7 | 64-bit queue cursor at 392 |

The instruction and block measures use the maximum 64-bit value after
an error. Every internal edge preserves or advances its measure. A
strict step must advance it. The parser verifier separately checks the
components left after removing the strict edges.

On a normal return from f1, byte 432 is unchanged. Whenever the error
word at 40 is zero, byte 64 has increased. A final query checks that
these two postconditions imply both hypotheses of the f0 loop proof
for every pass number. The unconditional f1 and f0 termination flags,
whole-compiler refinement and execution authority all remain false.

## Reproduction

Use a clean checkout, the same pinned manifest and two supplied original
pairs as in the parser verification. Keep outputs outside the checkout.

```sh
tool=tools/qualify_hia_selfhost_progress.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser tests.test_hia_selfhost_passes \
    tests.test_hia_selfhost_scanner tests.test_hia_selfhost_f0_calls \
    tests.test_hia_safe_core_compiler
```

Each run adds 953 fresh solver replays to the 4,833 prerequisite replays.
`progress.json` binds `parser.json`, the checkout, Core, the original
object and image, the linked table sites and all additional queries.
A changed site, timeout or unexpected solver answer fails the run.
