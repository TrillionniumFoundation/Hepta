# Compare native code sizes for a proposed order

A source order can change machine bytes without changing the length of
the object file. In the [example](order-compare-example.json), moving
`independent` before `sum` reduces the private code prefix by seven
bytes. The public wrapper still occupies 65 bytes. Both whole objects
occupy 872 bytes.

| Metric | Original | Candidate |
| --- | ---: | ---: |
| Private prefix | 151 | 144 |
| Public wrapper | 65 | 65 |
| `.text` | 216 | 209 |
| Whole ELF | 872 | 872 |

Sizes are in bytes for one pinned x86-64 Linux backend. The comparison
never loads a generated object, measures runtime or selects a winner.

## Use

Start with the Linux x86-64 setup and trusted directories from
[MOVE_OPTIONS.md](MOVE_OPTIONS.md). Set `METER` to a fresh private
directory. `ROOT` contains the `hepta/` Python package at `586d7e1` and
`F` is the pinned FRAMES compiler. Run from this directory.

```bash
set -euo pipefail
bash order_metrics.sh "$F" "$METER"
args=("$ROOT" "$F" "$METER/order_metrics" "$HOIST/hoist")
python3 -IB order_compare.py "${args[@]}" mix independent sum \
    <hoist-example.hia.inc | cmp - order-compare-example.json
python3 -IB order_compare.py "${args[@]}" mix independent doubled <hoist-example.hia.inc
```

The two destinations come from [one native query](moves-example.json).
Moving `independent` before `doubled` keeps `.text` at 216 bytes.
The command requires original source, two result names in the same
function and an explicit scalar export list. It accepts no caller-supplied
ELF file and does not add exports or infer an ABI.

## What the comparison checks

1. The [checked preview](HOIST.md) independently reassembles the
   requested permutation. The comparison binds the exact before and
   after text to that check and repeats the whole-Core order comparison.
2. For each order, [order_compare.py](order_compare.py) gives FRAMES
   three inputs. One assembly spelling is the caller's exact text, the
   other is rendered from admitted Core. With v1 input, the v2 spelling
   uses the explicit operations and block parameters. The third input
   is canonical Core JSON. The three complete objects must agree for
   **each** order. The original and candidate may produce different bytes.
3. [order_metrics.hepta](order_metrics.hepta) reads the fixed ELF64
   relocatable layout directly. It extracts `.text` and the contiguous
   public wrapper ranges. The checker independently reads the named
   sections and symbols with the existing hosted ELF reader. It compares
   the native metadata and every extracted machine byte with this view.
   The returned report contains sizes and digests only.
4. `candidate_minus_original` gives signed byte differences. The
   private prefix combines all internal bodies. Each named public symbol
   denotes its ABI wrapper. Internal boundaries for separate functions
   are not encoded by these names. The report checks that the private
   and wrapper changes sum to the total code-section change.

The fixed backend accepts a subset of admitted Core. Both assembly inputs
and Core must fit its 1 MiB input budget and use its scalar object route.
A refused representation or disagreement ends the comparison. No system
assembler, linker or loader is involved. The compiler is shared across
all three inputs. This comparison checks consistent lowering and size,
without proving machine semantics or benchmarking speed.

## Reproduce

```bash
python3 -IB qualify_order.py "${args[@]}" | cmp - order-compare-controls.json
python3 -IB order_compare_corpus.py "${args[@]}" "$MOVES/moves" --jobs 3 |
    cmp - order-compare-586d7e1.json
```

The [controls](order-compare-controls.json) exercise 50 comparisons
across v1 and v2, Core v6 through v9, all 18 permitted opcodes, a CFG
join and two public exports. The driver checks the earlier fixed
[ELF receipt](hoist-products.json) and an expected refusal when the
source omits exports. It makes 300 compiler calls and compares the
native and hosted measurements of 100 objects.

The [frozen corpus](order-compare-586d7e1.json) covers all 555 assembly
texts. The `programs.explicit_exports` count records the 540 texts
excluded because they lack explicit exports. The other 15 originals
matched their frozen ELF digests. Six have at least one legal same-block
move. All 49 destinations in those six were compared, with 339 compiler
calls across originals and candidates.

| Candidate code size change | Count |
| --- | ---: |
| Seven bytes shorter | 3 |
| Same length | 41 |
| Seven bytes longer | 5 |

The `.text` content changed for 47 of those 49 candidates. Two shorter
variants occur in `floor_reference.hepta` and one in
`bitmap_qualifies.hepta`. These are alternative orders of the same
programs. They cannot be added together as a cumulative size reduction.
