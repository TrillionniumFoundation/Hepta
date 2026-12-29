# Twelve more direct compiler calls checked

At [9d09dd2](https://github.com/TrillionniumFoundation/Hepta/commit/9d09dd2fe6974e26d95beec95fe51ce002852f70)
the [pass verifier](../../docs/HIA_SELFHOST_PASSES.md) connected 12 of
the [13 previously open sites](../hia_compiler_scanner/README.md) to their
original bodies. This includes b9 calling f22 and b12 calling f111. Of
50 internal calls in f0, 49 now have checked behavior within scope. A
matched abort is allowed. The three external fills retain the libc
assumption.

The remaining call at b31 to f1 has checked argument words. Its behavior,
stack bound, progress on a continuing parse and preservation of the pass
zero retry condition remain open. The checks on all three f0 backedges
depend on those conditions. This result grants no execution authority.

| Per trial | Fresh solver replays |
| --- | ---: |
| Helper checks | 95 |
| Caller | 115 |
| Scanner | 457 |
| Compiler passes | 1,685 |
| Total | 2,352 |

Four trials give 9,408 replays. They use the dedicated encoder, its
immutable outputs and both [original SSH builds](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The 39 pass bodies contain 322 blocks, 1,866 Core operations and 23,239
decoded instructions. The verifier handles 22 cyclic components, a
bounded recursive site in f45 and the alignment loop in f42.

## Audit

Run `python3 -ISB verify.py` to reconstruct all 16 serialized reports
from [the compact record](summary.json) and the pinned scanner experiment.
This checks stored identities, results, query names and site coverage.
With the original directory, `python3 -ISB verify.py "$OUT"` additionally
compares the original reports, object and image bytes, 40 validation
records and all 9,408 SMT-LIB inputs. Neither audit runs a solver.

One scanner query, f31_b6_step, serializes its disjuncts in a different
order from the earlier scanner record. The audit checks the original
digest after moving just that disjunct. Two pass queries, f111_b4_step
and f111_b4_frame, differ in serialized order between trials. The compact
record preserves each exact digest. The original-file audit also expands
let bindings and sorts operands of Boolean `and` and `or` before comparing
the expressions. The recorded solver outcomes agree across trials.

## Fresh solver runs

Use Linux x86-64 with Z3 4.15.4 and the clean checkout above. Keep D
pointed at this experiment in a separate checkout. Prepare the two
original object and image directories as in the
[buffer qualification](../hia_compiler_buffer_proof/README.md). M is
the original machine-encoding manifest.

```bash
set -euo pipefail
head=9d09dd2fe6974e26d95beec95fe51ce002852f70
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_passes.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_passes \
    tests.test_hia_selfhost_scanner tests.test_hia_selfhost_f0_calls \
    tests.test_hia_safe_core_compiler
```

All 38 selected tests passed. Use the archived-input audit only with
the retained trial files. Fresh runs produce new timing fields in the
helper validations and therefore new serialized report hashes.
