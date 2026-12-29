# Original compiler parser steps

[The parser checker](../../docs/HIA_SELFHOST_PARSER.md) at
[d133a71](https://github.com/TrillionniumFoundation/Hepta/commit/d133a7197eb91e3e6b102bb5ce78d8c4f870fd4f)
checks the body reached by the [last open call](../hia_compiler_passes/README.md)
at b31, address 17197. The step checks cover 71 additional functions,
1,017 blocks, 67,027 machine instructions, 1,157 internal calls and the
three libc fills in f1. Including the earlier checks, all 126 function
names are covered. Matching steps on calls that return still leave
termination open.

Of 38 cyclic components in the parser subtree, 35 have checked ranks.
The f119 line scan includes the 32-bit cursor wrap case. Three components
remain open in f1.b32, f3.b21 and f11.b1. The f0 progress proof still
needs the count at byte 64 and the retry condition at byte 432. The
deepest modeled internal path charges 62,736 bytes including the leaf
allowance. This scope assumes a disjoint 64 KiB caller stack. No compiler
entry was executed by this check and no admission or release authority
follows from it.

## Evidence

Each trial replays 95 helper, 115 caller, 457 scanner, 1,685 pass and
2,481 parser queries. Four trials give 19,332 solver replays. They use
the dedicated encoder, its output bytes and the two
[retained SSH originals](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The separate unit gate passed all 46 selected tests.

Run `python3 -ISB verify.py` to reconstruct all 20 serialized reports
from [the record](summary.json) and the earlier experiments. With the
original trial directory, `python3 -ISB verify.py "$OUT"` additionally
checks all 19,332 SMT-LIB files, the 40 original timed validations and
the object and image bytes. The audit binds the updated
`hia_native_helpers.py` identity in both checker inventories. Substituting
the earlier identity in those two fields must reproduce the earlier
normalized helper digests. All query bytes are checked against their
own trial record.

## Fresh solver runs

Use Linux x86-64 and Z3 4.15.4. Prepare the two original object and image
directories as described in the
[buffer qualification](../hia_compiler_buffer_proof/README.md).
Use fresh output paths and the original manifest M. The archived
verification command above requires the retained outputs because fresh
helper timings change the serialized receipts.

```bash
set -euo pipefail
head=d133a7197eb91e3e6b102bb5ce78d8c4f870fd4f
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_parser.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```
