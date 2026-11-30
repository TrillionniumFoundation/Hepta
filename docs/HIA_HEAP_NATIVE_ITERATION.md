# Native dictionary copy and iteration custody

## Implemented domain

The fixed private heap role 79 implements four existing mechanical requests:

| Mechanical operation | Original static request | Actual native operation |
| --- | --- | --- |
| `HP_COPY` (19) | 3: `pool.get(a).copy()` | Private Value `HIAHVP01`, operation 1 |
| `HP_ITER_VALUES` (22) | 6: `iter(pool.get(a).values())` | Value Q02, operation 27, mode 2 |
| `HP_NEXT` (23) | 14: `next(pool.get(a))` with normal exhaustion | Value Q02, operation 28 |
| `HP_ITER_KEYS` (24) | 16: `iter(pool.get(a))` | Value Q02, operation 27, mode 0 |

This component covers exact dictionaries and their native live key/value
iterators. Dictionary keys and values may be native objects; qualification
includes the original StringAlias mutation cases. It does not reinterpret
Q02 as an implementation of arbitrary Python iterables or user iteration
protocols. The full owner must separately establish the reachable object
domain of every original public request.

The development author retains all ten complete copy/iterator branches from
`generate_hia_heap_native_objects.SOURCE`. It also retains the shared native
Value request, ownership, exception and drop helpers. No branch is replaced
by a host-computed result. The canonical implementation is
`examples/hia_bootstrap/heap_native_iteration.hepta`.

## Fixed entry and storage

The production entry is `heap_iteration(s, o, w)`. Its work argument must be
empty. An empty input advances one native continuation. An eight-byte input
containing little-endian 1 validates and enters the outstanding native Value
call. Other input shapes are refused.

The HN control reservation begins at 15360 and remains below the existing
Value reply buffer at 16384. The complete HN record occupies 384 bytes. An
operation allocates a 4096-byte private shadow and a complete copy of the
pre-existing append-only pool prefix. Arithmetic and allocation use the
original checked allocator; the original compiler capacities are unchanged.

Every continuation, Value entry and final publication checks the complete
outer issued permission, owner identity, original source capability,
temporary ledger, object continuation, HN control record, native Value
control record and allocator position. The complete original pool prefix is
compared at its current actual address. A legitimate native `hp_adopt` may
relocate the pool and append its one new result; it cannot change any old
slot. The original count, prefix extent and snapshot address are themselves
captured and checked.

Only the native Value return code and returned flag may change across an
entered call. The existing Value transport validates the actual complete
request and response before consuming a capability. Unknown or interrupted
outcomes keep the original outstanding permission and cannot complete or
replay it.

The exact encoded result and any RuntimeError message bytes are shadowed.
Final publication is a separate continuation after all temporary releases.
It checks the result capability, complete original pool prefix, final wire
bytes and complete saved Value response again. Only then does it publish
`HMC_OBJECT_FINISHED`. Exhaustion returns the original `[True, 0]` wire;
successful next returns `[False, new_pool_id]`. Both existing heap and static
wire encodings are retained. The two real dictionary mutation errors retain
the original RuntimeError class and exact message.

## Actual native construction

The fixed B3 input is 641344 bytes, SHA256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
Two actual native compilations of the production canonical source produced
identical complete images:

| Item | Bytes | SHA256 |
| --- | ---: | --- |
| Canonical HIA source | 227330 | `195c29dfc137d869d52203caf30d1e8ac5b01726b5c9184f4bd03f6915041620` |
| Production flat image | 287061 | `47ee41e70e047129fc7debaca230c85ae81b8979ac150f137d474325cc2032a7` |

The source has 56 functions, 1115 blocks, 3700 operations and at most 13 block
parameters. The original limits remain 128 functions, 1536 blocks, 8192
operations and 16 block parameters. Actual compilation receipts report no
forbidden compiler modules loaded.

## Actual native qualification

The final component run completed **983/983 controls** in 10.742396851 seconds.
It used the actual production flat image and the separately captured native
Parent/Value extension. The test fixture image only creates real outer
permissions, adopts already-owned actual Value capabilities and consumes
completed receipts. It does not implement copy, iteration, exceptions or
policy decisions.

The run includes all 53 original dictionary mutation cases, each with keys
and values in both wire profiles. The oracle is the actual CPython
dictionary iterator. Cases cover replacement of future values, insertion,
deletion, same-size key replacement, table compaction, StringAlias and mixed
keys, exhaustion, sticky errors and 32 original seeded mutation sequences.
Both RuntimeError variants are actual native exception objects, not copied
error strings supplied as a successful result.

Copy controls verify independent dictionaries, shared identity of retained
values and live nested-object references. Pool controls force actual
relocation and verify that all original slots move unchanged and the old
storage is cleared. Adversarial controls alter issued permissions, owner
identity, source and unrelated owned pool slots, complete prefix snapshots,
temporary capabilities, continuation records, real message bytes, entered
calls, actual drop acknowledgements and terminal results. They must refuse
without an extra native Value call or a completed outer permission.

Observed totals are 4388 completed mechanical operations, 50601 production
entry calls, 43961 actual native Value calls and 9116 real state-buffer
resizes. Actual Value ownership returns to its original live count after
each semantic scenario. No unknown cloned receipt is used to release a real
token. All 8476 captured source files, file modes, compiler, native Parent
resources, old reference inputs, Git head and index remained unchanged.

The final construction and controls are recorded under
`/home/qian-qi/hia-heap-iteration-port-d88f/construction-v3` and
`/home/qian-qi/hia-heap-iteration-port-d88f/native-controls-v3`.
The complete controls report is 45095248 bytes, SHA256
`c409e3a557aa37d1e6434cf25f65a3670c75b342daae97517e678f0fa5fe01c7`.

Earlier construction and test attempts remain historical records. The
initial author needed an explicit u32-to-u64 comparison conversion. The
first qualifier stopped on a reporting argument name collision. The v2 run
passed 887 controls, after which independent review identified the need to
protect unrelated pre-existing pool slots. The v3 implementation adds the
complete prefix and 96 corresponding actual-state refusal controls. Only v3
is the final component qualification.

This component result does not grant whole heap, generic iteration,
installed native product or whole release qualification. Those require the
complete owner and final-source integration gates.
