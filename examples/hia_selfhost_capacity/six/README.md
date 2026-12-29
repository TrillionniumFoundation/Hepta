# Six scalar results in the small v9 executable emitter

This HIA experiment extends the [five-result compiler](../five/README.md).
The ordinary and wide front ends share the same small-module emitter.
The selected v9 executable mode permits up to six results on local calls.
The sixth requires every returned value to satisfy the existing scalar
predicate. The entry point still returns a single status word. Existing
legacy profiles and the independent large-module emitter stay unchanged
in this step.

## What changes

The [rebuild](rebuild.sh) applies four source edits to pinned HIA files.
It raises the untagged v9 executable limit, adds a [six-type check](six_scalar.hia.inc)
after reading the full signature, relocates both uses of the temporary
result array in f94 and changes the six-result call transfer offset.
The 320-byte function record still fits six type and origin words.
[Slot and transport checks](SIX_LAYOUT.md) describe the assumptions,
limits, solver controls and independent Core checks. A seventh type
would overlap the name. Adding one to a bound would be insufficient.

## Rebuild and measure

Start at the development checkout root on Linux x86-64. Follow the
[five-result instructions](../five/README.md) through the first rebuild.
Set FIVE to that build directory. Set T to a private working directory
and INPUTS to a clean 586d7e1 checkout, preserving all 611 original inputs.

```bash
set -euo pipefail
S=examples/hia_selfhost_capacity/six
A=experiments/hia_agent_audit
B="$T/six"
bash "$S/rebuild.sh" "$FIVE" "$B" | cmp - "$S/rebuild.log"
C="$B/second/compiler"
python3 -IB "$S/native.py" "$FIVE/second/compiler" "$C" | cmp - "$S/native.json"
mkdir "$T/regression-six"
cp "$A/products.plan" "$T/regression-six/"
sed 's/358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db/d144296f68de746707b51db655ee7c9dbcfe3fac8f44abcebd0b3d19bb01d69c/' "$A/replay_586.sh" >"$T/regression-six/replay.sh"
bash "$T/regression-six/replay.sh" "$INPUTS" "$C" "$T/replay-six" | cmp - "$S/replay.log"
```

[Rebuilding twice](rebuild.log) from HIA and Core on both Intel Xeon and
AMD Ryzen produced identical ordinary and wide compilers at each stage.
The ordinary compiler is 4,212,494 bytes and the wide compiler 4,212,505.
The previous wide compiler and the HIA reader are bootstrap dependencies.
Python generates and checks the fixtures. No Python step emits the test code.

[The native suite](native.json) covers 895 configurations, 894 distinct
scalar Core programs and six additional owner-transfer controls. The
[generator](six_cases.py) exercises all 720 permutations of six distinguishable
u64 results and all 144 ordered type pairs for each of 15 position pairs.
One permutation overlaps a type-matrix row. All three source forms agree
within each compiler. Five configurations retain their old executable,
889 gain six-result support, and the seven-result program stays outside
this profile. A six-result tuple containing a buffer in any position
is refused. Each host completed 5,406 compiler calls and 3,702 native
calls. Their receipts match exactly. The [joined receipt](six-link.json)
accounts for the 13 additional vectors interpreted only by hosted Core.

[The Xeon and Ryzen compiler replays](replay.log) retained all 620 hashes, 613
distinct outputs, 83,880,707 bytes and 49 refusals on unframed inputs.
Only the fixed fixture executables run in the native suite. Repository
products are compared as bytes. These observations cover a selected
Linux x86-64 profile and establish no general performance guarantee.
