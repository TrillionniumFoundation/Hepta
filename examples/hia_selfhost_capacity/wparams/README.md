# Large v9 executable calls at the 192 to 193 function boundary

The [small-module change](../params/README.md) left a gap. A helper with
17 through 25 scalar arguments worked with 192 functions but was refused
when the same program gained one additional function. This stage moves
the large emitter to the same argument profile. It retains the original
resource prefix and the earlier six-result extension.

[The HIA additions](wparams.hia.inc) use distinct extension tables for
function types and block name/type pairs in the large workspace.
The [source transformation](rebuild.sh) changes all six dynamic formal
type accesses, the corresponding block accesses, and the count passed
to the resource table. It distinguishes direct calls from ordinary
operations. See [the layout model](wparam-layout.md) for the limits
and assumptions. The proof checks selected helpers and call sites.
It does not verify the generated machine code.

## Reproduce

Run from a development checkout on Linux x86-64. PARAMS names the
previous build directory. INPUTS names an unmodified 586d7e1 checkout.
Use a fresh T directory. The hosted test imports the sibling
`params`, `six` and `five` experiment files.

```bash
set -euo pipefail
P=examples/hia_selfhost_capacity
D="$P/wparams"
A=experiments/hia_agent_audit
bash "$D/rebuild.sh" "$PARAMS" "$T/wparams" | cmp - "$D/rebuild.log"
python3 -IB "$D/boundary.py" "$PARAMS"/second/{compiler,wide} \
    "$T/wparams"/second/{compiler,wide} | cmp - "$D/boundary.json"
C="$T/wparams/second/compiler"
pin=$(sha256sum <"$C")
mkdir "$T/driver-large"
cp "$A/products.plan" "$T/driver-large/"
sed "s/358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db/${pin%% *}/" \
    "$A/replay_586.sh" >"$T/driver-large/replay.sh"
bash "$T/driver-large/replay.sh" "$INPUTS" "$C" "$T/replay-large" | cmp - "$D/replay.log"
```

The [two-generation build](rebuild.log) reproduces both HIA and JSON
products. The [boundary test](boundary.py) places the helper **last**,
so the affected signature is at the final index in each module.
All three input representations remain below 1 MiB. It tests direct
calls, jumps, twelve scalar rotations and a borrowed input in each
potential position. For each program the previous and new ordinary
and wide executables each process v2, v1 and canonical Core.

| Function count | Previous per profile | Updated per profile | VM observations | Native runs |
| ---: | ---: | ---: | ---: | ---: |
| 192 | 62 / 73 | 62 / 73 | 949 | 1,612 |
| 193 | 4 / 73 | 62 / 73 | 949 | 1,612 |

On both Ryzen and Xeon, the identical [receipt](boundary.json) covers 1,752 compilation attempts,
1,898 reference observations and 3,224 native runs. Every earlier
accepted product keeps its exact bytes for its own profile. The two
shapes give identical ordered native return bytes for all the shared
inputs. At 193 functions we compare the behavior of the two profiles
without requiring identical startup code. The [replay](replay.log)
retains the 620 products and 49 raw refusals of the previous stages.

The remaining eleven cases at each size are outside the stated
profile. Two use 26 positions and nine put a read buffer in a
scalar-only extension slot. Passing these tests does not generalize
the public ABI or turn differential testing into a formal proof.
