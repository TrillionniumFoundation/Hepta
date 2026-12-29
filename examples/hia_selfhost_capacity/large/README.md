# Scalar calls across the HIA emitter boundary

Two separate HIA changes follow the [small-module six-result profile](../six/README.md).
The first grows the large emitter. The second routes canonical Core using
the same shape thresholds as assembly. The two builds are independently
pinned so a test can identify which change affects a program.

## Why both changes matter

A short v9 program can have 193 functions. With the previous compiler its
v1 and v2 spellings select the large emitter. That emitter only admitted
three local results. A short JSON encoding of the same program kept the
small emitter, which stopped at 192 functions.

In the first build [the large module change](large.hia.inc) admits four
through six results for v9 executable format 2, guarded at every new result
tuple position by the existing scalar type test. The [source edit](rebuild.sh)
also moves origins to offsets 272 through 312 in each function record and
updates temporary storage and call transfer on both sides. See
[the slot checks](LARGE_LAYOUT.md) for the separate model of this emitter.

In the second build [the Core reader](../count/count.hia.inc) walks the
already admitted function and block lists, counts ordinary operations,
and calls the same selector used for assembly. The cutovers remain
192 functions, 3,072 blocks and 16,384 ordinary operations. See the
[counting tests and their assumptions](../count/COUNTING.md). The
change preserves bounded modes and explicit routing. Requests already
assigned to the large path stay there. The original packet length or
an explicit command may produce different initial modes for two forms
of the same program.

## Run both stages

Start from the development checkout on Linux x86-64. Set SIX to the
six-result build directory, T to a private working directory, and INPUTS
to an unmodified 586d7e1 checkout. Use fresh destinations.

```bash
set -euo pipefail
P=examples/hia_selfhost_capacity
A=experiments/hia_agent_audit
L="$P/large"
D="$P/count"
S="$P/six"
bash "$L/rebuild.sh" "$SIX" "$T/large" | cmp - "$L/rebuild.log"
bash "$D/rebuild.sh" "$T/large" "$T/count" | cmp - "$D/rebuild.log"
python3 -IB "$D/shapes.py" "$SIX/second" "$T/large/second" "$T/count/second" | cmp - "$D/shapes.json"
for stage in large count
do
    C="$T/$stage/second/compiler"
    pin=$(sha256sum <"$C")
    mkdir "$T/driver-$stage"
    cp "$A/products.plan" "$T/driver-$stage/"
    sed "s/358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db/${pin%% *}/" "$A/replay_586.sh" >"$T/driver-$stage/replay.sh"
    bash "$T/driver-$stage/replay.sh" "$INPUTS" "$C" "$T/replay-$stage" | cmp - "$P/$stage/replay.log"
done
```

The [first](rebuild.log) and [second](../count/rebuild.log) builds each
reproduce both compilers twice from HIA and canonical JSON. Each Ryzen
[large](replay.log) and [count](../count/replay.log) corpus replay retains
620 exact products, 613 distinct hashes, 83,880,707 bytes and 49 refusals
for raw inputs requiring explicit commands. The replay never runs those
products.

## Boundary observations

[The fixed programs](../count/shapes.py) keep the encoding of every
request under 1 MiB. We change function count independently of input
size. A second call checks the first result tuple stays live. All six
resource positions are also exercised on separate owner-return examples.

| Compiler stage | Accepted of 120 | Held of 120 |
| --- | ---: | ---: |
| Small six | 48 | 72 |
| Large six | 60 | 60 |
| Shared shape selection | 72 | 48 |

On both Xeon and Ryzen the [same receipt](../count/shapes.json) covers
360 compilations and 312 native calls per host. In the last stage every
valid scalar case of arity one through six gives identical bytes for all
three forms within a given compiler. All seven-result examples and the
six owner controls still decline.

The 192-function ordinary and wide outputs agree. At 193 functions the
two builds differ in 12 bytes within the executable startup region.
The ordinary and wide startup buffers have distinct capacities.
The test executes both and checks every result word. Agreement on these
inputs cannot establish equivalence at other input or output sizes.
No global speed or safety claim follows from this comparison.
