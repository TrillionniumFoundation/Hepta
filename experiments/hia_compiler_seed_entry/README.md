# First shared-seed invocation

[The entry checker](../../docs/HIA_SELFHOST_SEED_ENTRY.md) at
[6097a49](https://github.com/TrillionniumFoundation/Hepta/commit/6097a49dbc379f6e90c5d2ae87936f5fa9af6dec)
binds the [zero-initialized workspace](../hia_compiler_tables/README.md)
to the original B0-to-B1 request. The first trial independently rebuilds
B0 and requires byte equality with the dedicated encoder image. The other
three trials use the supplied originals without invoking an encoder.

The checker captures the actual serialized B1 request from copies of the
reviewed driver functions. It reproduces the allocation expressions under
the reviewed child semantics. The input has 468,872 bytes and the workspace
has 1,048,576 zero bytes. The initial f0 writes leave the protected table
bytes untouched, including a witness for a nonzero preimage.

The ABI wrapper rejects invalid descriptors before entering Core. Eight
local Core return blocks supply error codes. The remaining return block
reads an output count. A matched abort has no normal result. Loop progress
alone does not establish a normal return, compilation success, validity
of a flat successor or authority to execute this compiler. No compiler
entry runs during these checks.

## Evidence

Each trial replays 95 helper, 115 caller, 457 scanner, 1,685 pass, 2,481
parser, 953 progress, 492 table and 17 seed entry queries. Four trials
give 25,180 solver replays. They use the dedicated encoder, its output
bytes and the two [retained SSH originals](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The separate unit gate passed all 74 selected tests.

Run `python3 -ISB verify.py` to reconstruct all 32 serialized reports
from [the record](summary.json) and the earlier experiments. With the
original trial directory, `python3 -ISB verify.py "$OUT"` additionally
checks all 25,180 SMT-LIB files, the 40 timed validations and the object
and image bytes. The f111.b4 cursor input has a distinct first-trial
serialization. The file audit requires its original digest and compares
the formula to a different trial with the baseline digest, expanding
local bindings and ordering only commutative Boolean arguments.

## Fresh solver runs

Use Linux x86-64 and Z3 4.15.4. Prepare the two original object and image
directories as described in the
[buffer qualification](../hia_compiler_buffer_proof/README.md).
Use fresh output paths and the original manifest M. The archived
verification command above requires the retained outputs because fresh
helper timings change the serialized receipts.

```bash
set -euo pipefail
head=6097a49dbc379f6e90c5d2ae87936f5fa9af6dec
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_seed_entry.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_seed_entry \
    tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```
