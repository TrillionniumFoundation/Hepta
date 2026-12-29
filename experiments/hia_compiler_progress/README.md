# Conditional parser and caller progress

[The progress checker](../../docs/HIA_SELFHOST_PROGRESS.md) at
[080eca9](https://github.com/TrillionniumFoundation/Hepta/commit/080eca9bd85e3c0237dec7e9aea76360071ad229)
examines the three open [parser cycles](../hia_compiler_parser/README.md)
and both progress obligations at the original f0 call to f1. It checks
96 nonleaf bodies. Under two bounds on table reads, f6 advances the
instruction count, f3 advances the block count and f11 advances the queue.
On error-free return f1 advances the function count at byte 64. Every
normal f1 return preserves byte 432.

The two remaining conditions are upper bounds on f37 results at addresses
389221 and 511351. Removing each bound admits a local counterexample.
The checks do not establish that either counterexample occurs on a real
input. Unconditional termination, whole-compiler correctness and release
admission remain open. This qualification does not execute the compiler.

## Evidence

Each trial replays 95 helper, 115 caller, 457 scanner, 1,685 pass, 2,481
parser and 953 progress queries. Four trials give 23,144 solver replays.
They use the dedicated encoder, its output bytes and the two
[retained SSH originals](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The separate unit gate passed all 55 selected tests.

Run `python3 -ISB verify.py` to reconstruct all 24 serialized reports
from [the record](summary.json) and the earlier experiments. With the
original trial directory, `python3 -ISB verify.py "$OUT"` additionally
checks all 23,144 SMT-LIB files, the 40 timed validations and the object
and image bytes. The earlier parser report supplies the body inventory
and linked lookup records. All trial-specific digests are checked.

## Fresh solver runs

Use Linux x86-64 and Z3 4.15.4. Prepare the two original object and image
directories as described in the
[buffer qualification](../hia_compiler_buffer_proof/README.md).
Use fresh output paths and the original manifest M. The archived
verification command above requires the retained outputs because fresh
helper timings change the serialized receipts.

```bash
set -euo pipefail
head=080eca9bd85e3c0237dec7e9aea76360071ad229
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_progress.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```
