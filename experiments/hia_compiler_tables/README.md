# Original parser table induction

[The table checker](../../docs/HIA_SELFHOST_TABLES.md) at
[5765a0b](https://github.com/TrillionniumFoundation/Hepta/commit/5765a0be83ace860ec18b18a46dfd33c679620a5)
discharges both [table conditions](../hia_compiler_progress/README.md)
for an initial 1 MiB workspace of zero bytes. The invariant covers
24,576 block parameter identifiers, 128 function result arities and
the current function byte at offset 72.

The proof checks caller writes, the 115 nonleaf bodies below f0 and
the relevant helper frames. It binds the parameter lookup at 389221
and arity lookup at 511351. A third read in f103 uses the same arity
invariant. The scoped progress flags apply to f0 loops and the f1 calls
reached from that entry. They allow a terminal abort. No normal return,
successful compilation or permission to run the compiler follows.
The verifier does not execute a compiler entry.

## Evidence

Each trial replays 95 helper, 115 caller, 457 scanner, 1,685 pass, 2,481
parser, 953 progress and 492 table queries. Four trials give 25,112
solver replays. They use the dedicated encoder, its output bytes and the
two [retained SSH originals](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The separate unit gate passed all 65 selected tests.

Run `python3 -ISB verify.py` to reconstruct all 28 serialized reports
from [the record](summary.json) and the earlier experiments. With the
original trial directory, `python3 -ISB verify.py "$OUT"` additionally
checks all 25,112 SMT-LIB files, the 40 timed validations and the object
and image bytes.

## Fresh solver runs

Use Linux x86-64 and Z3 4.15.4. Prepare the two original object and image
directories as described in the
[buffer qualification](../hia_compiler_buffer_proof/README.md).
Use fresh output paths and the original manifest M. The archived
verification command above requires the retained outputs because fresh
helper timings change the serialized receipts.

```bash
set -euo pipefail
head=5765a0be83ace860ec18b18a46dfd33c679620a5
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_tables.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```
