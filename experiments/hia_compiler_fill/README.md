# Core progress and retained B3 invocation

[The fill checker](../../docs/HIA_SELFHOST_FILL.md) at
[baa99c3](https://github.com/TrillionniumFoundation/Hepta/commit/baa99c30d12db9442b8d859d6e9145b104778c9c)
extends the [zero-initialized seed checks](../hia_compiler_seed_entry/README.md)
to the 0x5a workspace in the B3 request. It checks loop progress for this
initial state in the original Core model. At the dependent f59 store an
uninitialized identifier causes an earlier bounds abort. The result count
must be bounded before use by f94, including the initial pass through
the f93 and f103 signature logic.

The checker separately reads 22 files from a retained cold qualification
at [6097a49](https://github.com/TrillionniumFoundation/Hepta/commit/6097a49dbc379f6e90c5d2ae87936f5fa9af6dec).
The original requests specify workspace fills of 0, 0 and 90. All three
native child records show a normal return of 628,108 and production of
identical image bytes. The original flat image SHA-256 is
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
The four trials reuse this one capture. They do not execute a compiler
entry or establish a flat-machine theorem or release authority.

## Evidence

Each trial replays 95 helper, 115 caller, 457 scanner, 1,685 pass, 2,481
parser, 953 progress, 492 table, 17 seed entry and 231 fill queries. Four trials
give 26,104 solver replays. They use the dedicated encoder, its output
bytes and the two [retained SSH originals](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The separate unit gate passed all 84 selected tests. An earlier first
trial returned unknown at f94_b32_results and is excluded. The complete
first path was rerun at the original limits.

Run `python3 -ISB verify.py` to reconstruct all 36 serialized reports
from [the record](summary.json) and the earlier experiments. With the
original trial directory, `python3 -ISB verify.py "$OUT"` additionally
checks all 26,104 SMT-LIB files, the 40 timed validations and the object
and image bytes. The f111.b4 cursor input has a distinct first-trial
serialization. The file audit requires its original digest and compares
the formula to a different trial with the baseline digest, expanding
local bindings and ordering only commutative Boolean arguments.

## Fresh solver runs

Use Linux x86-64 and Z3 4.15.4. Prepare the two original object and image
directories as described in the
[buffer qualification](../hia_compiler_buffer_proof/README.md).
Set BOOTSTRAP to the retained qualification.evidence directory.
Use fresh output paths and the original manifest M. The archived
verification command above requires the retained outputs because fresh
helper timings change the serialized receipts.

```bash
set -euo pipefail
head=baa99c30d12db9442b8d859d6e9145b104778c9c
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_fill.py
python -B "$tool" --bootstrap-directory "$BOOTSTRAP" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --bootstrap-directory "$BOOTSTRAP" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_fill \
    tests.test_hia_selfhost_seed_entry \
    tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```
