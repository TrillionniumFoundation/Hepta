# More scalar arguments for local v9 calls

The small executable emitter previously stopped after 16 arguments for
a local function. Positions 17 through 25 now take scalar values for
untagged v9 format 2. The first 16 positions retain the existing type and
resource checks. This also covers block parameters and transfer along
edges. It does not change the return tuple width, the public main ABI,
exported functions, or general instruction operands. Older special block
rules remain in effect. The second stage applies the new profile to
[large modules](../wparams/README.md).

The first 16 function parameter types end immediately before effect
metadata. The additional types are addressed by function index in a
separate table. Block names and types use the existing overflow table.
The graph still tracks only the first 16 positions. This is valid for
the new positions because they cannot hold resources. See [slot
arithmetic, checks and exclusions](PARAM_LAYOUT.md). The [HIA
helpers](params.hia.inc) are inserted into both ordinary and wide
sources by a checked [source edit](rebuild.sh).

## Reproduce on Linux x86-64

Start in the development checkout, with COUNT set to the final output
directory of the [two preceding builds](../large/README.md), T to an
empty directory and INPUTS to the unmodified 586d7e1 checkout.

```bash
set -euo pipefail
P=examples/hia_selfhost_capacity
A=experiments/hia_agent_audit
D="$P/params"
bash "$D/rebuild.sh" "$COUNT" "$T/params" | cmp - "$D/rebuild.log"
python3 -IB "$D/parameters.py" "$COUNT/second/compiler" \
    "$T/params/second/compiler" | cmp - "$D/parameters.json"
C="$T/params/second/compiler"
pin=$(sha256sum <"$C")
mkdir "$T/driver-params"
cp "$A/products.plan" "$T/driver-params/"
sed "s/358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db/${pin%% *}/" \
    "$A/replay_586.sh" >"$T/driver-params/replay.sh"
bash "$T/driver-params/replay.sh" "$INPUTS" "$C" "$T/replay-params" | cmp - "$D/replay.log"
```

## Observations

The [rebuild](rebuild.log) and [generated program checks](parameters.json)
are identical on Xeon and Ryzen. The suite produces 73 different canonical
programs. It compiles v1, v2 and canonical Core with both the previous
and updated compilers, 438 invocations per host. The old build accepted
four programs. This one accepts 62, preserving the four earlier products.
Two 26-argument programs and nine with a readbuf in the scalar extension
remain out of profile. The hosted interpreter evaluates all 949 inputs.
Each of the 806 supported native runs returns the expected six words.
The [locked replay](replay.log) retains the 620 original products and the
49 raw-input refusals.

The 12 scalar rotations include unit, for which the observation is zero.
Borrow cases place the same external read buffer at one position at a
time. These tests do not establish arbitrary resource transfer or
general calling convention equivalence.
