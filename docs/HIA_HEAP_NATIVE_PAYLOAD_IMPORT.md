# Native payload result import

The payload continuation imports the real payload-kernel result into the current
Value owner, adopts its root exactly once, and returns the original
`[identifier, data]` wire. Existing opaque pool entries keep their order,
capabilities and ownership. Materialization, Value requests, graph traversal,
integer conversion and both result exports execute in HIA-native images.

## Fixed continuations

| Role | Purpose | Ordinary input |
| --- | --- | --- |
| 108 | Import the original encoded graph and adopt its root | Complete `HIAPPQ01` frame |
| 109 | Export the actual adopted root twice and publish the original result | The same complete `HIAPPQ01` frame |

The enclosing original permission remains `HP_PAYLOAD` with the heap profile.
Its input, issued request, sequence and old pool prefix are preserved.
The packet owner stays at phase 30 throughout these two continuations; the
complete 1,120-byte packet-owner region is captured. The result is published
without replacing that permission with a synthetic request.

An ordinary return of 65 asks for the next native step; 66 reports the actual
required state capacity. Role 108 returns 109 after the single successful pool
adoption. Fixed foreign returns are 67 for the actual Value owner, 69 for native
graph indexing, and 70 for native integer conversion. Before each foreign call,
the caller enters that exact continuation with its eight-byte little-endian
role number. Only the actual returned status and output/workspace are then
written back. An unentered return or repeated enter is refused.

Role 109 validates custody and publishes `HMC_RESULT`, `HMC_RESULT_N`,
`HMC_VALUE` and `HMC_OBJECT_FINISHED` in the same native call. The enclosing
owner consumes the original completion afterwards. A completed continuation
cannot be replayed through either ordinary input or a foreign-enter command.

## Complete source frame

The frame has a 128-byte header followed by the complete original five-item
packet, the complete output allocation and the complete workspace allocation.

| Header offset | Meaning |
| --- | --- |
| 0 | Eight bytes `HIAPPQ01` |
| 8 | Zero command |
| 16 | Actual successful kernel status, zero |
| 24 | Complete original packet length |
| 32 | Complete output allocation length |
| 40 | Complete workspace allocation length |
| 48 | Original permission sequence |
| 56–127 | Reserved zero words |

The output begins with `HIAPAL01`, synthetic-graph length, encoded-graph length
and a zero reserved word. Workspace offset 80 must contain the successful ABI
status. Offset 104 supplies the actual used output extent, which must equal
32 plus the two graph lengths and fit within the original output allocation.
Both graph sections contain at least their complete 16-byte header.

Bounds, overflow, all frame lengths and the original packet's five-item list
header are checked before deriving graph views. Unused output capacity and
the entire workspace remain part of source custody. They are not shortened to
the used graph extents.

## State ownership

Private payload control state occupies offsets 4096–6143. Graph import reuses
6144–6943 only after the previous graph has no outstanding foreign call,
stack or owned temporary capability. Export uses 7168–7359. Its integer
continuation has private state at 5488–5632, including a private replacement
for the object helper's phase word, so export cannot leave a phase in the
outer object operation.

The fixed custody record captures the original owner header, receipt, input
views, pool facts, issued request, Value protocol, temporaries, payload state,
graph state, export state, packet-owner state and complete Value reply.
Only the actual entered foreign reply fields and output/workspace are mutable
during that one call. All remaining bytes are checked on re-entry.

Every new native allocation has a duplicated allocation record and a complete
data mirror. The chain must end exactly at the captured allocation base, and
its newest extent must equal the actual allocation cursor. This also binds
dynamic Value requests, stacks, graph handles, export data and final wire
buffers without allocating another snapshot after a foreign call.

The prior Value buffer is captured separately. Original input bytes, the
issued graph, full kernel frame and old pool entries each retain their own
complete comparison. The newly adopted root must occupy the original pool
length, and its actual capability must equal the captured adopted capability.

Import uses the current graph materializer and actual Value operations.
Export traverses the actual root twice. Both complete wires must agree.
The original binary-integer wire encoder then produces the enclosing
`[identifier, data]` pair; a final rebuilt copy must match before publication.
No extra Value list is created merely to encode that pair.

The author compacts only total, side-effect-free fixed u64 guards. Existing
checked HIA word and complete-range buffer instructions implement the memory
helpers. Sixty-four-byte comparisons still compare every tail byte. These
changes introduce no runtime callback, new compiler opcode or larger budget.

## Frozen construction

The retained native B3 is 641,344 bytes with SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
Each role was compiled twice, and each pair of native outputs is byte-identical.

| Property | Import 108 | Export 109 | Original limit |
| --- | ---: | ---: | ---: |
| Functions | 80 | 75 | 128 |
| Blocks | 1,516 | 1,424 | 1,536 |
| Operations | 5,746 | 5,440 | 8,192 |
| Maximum blocks per function | 95 | 134 | 256 |
| Maximum block parameters | 13 | 13 | 16 |
| Native image bytes | 445,708 | 410,990 | 1,048,576 |

The canonical import source is 347,023 bytes,
SHA-256 `1e4f9b37ed886335605e4f6253d7b7abbbc8ff9fdb18de42f3a4e94d427bf46d`.
The export source is 324,426 bytes,
SHA-256 `5a7df32086813481db1368b1240779fcacfd91a560bf6a7cd275a8916bdabea7`.

The native import image has SHA-256
`850036ae960e30e65a91203dd0707bebdea1a2adf4714ddaf52e31b845bd5467`;
the export image has SHA-256
`abba4d95e8f48bd2ec2efccdaf53649ed9d04dd0126861d37415ab31cfea40ee`.

All four new source files have their final Git mode 0644. The final construction
captures 8,530 physical source files before and after generation and compilation,
including the exact qualification source. Source bytes and modes are unchanged.

## Actual qualification

`tools/qualify_hia_heap_native_payload_import.py` executes the complete retained
`NativePayloadHeap.run`, packet builder, transport, decoder and wire encoder
against the real original payload kernel. That execution reproduces the original
3,685-byte packet, 65,536-byte output allocation, 1,048,576-byte workspace and
957-byte data wire exactly. It then observes the current native continuations
with the actual Parent, actual Value owner and real native index/integer leaves.

The final run passes **4,602 cases: six positive observations and 4,596 refusal
controls** in 19.924356 seconds. It records 1,628 current-role calls,
388 actual foreign calls and 650 actual Value calls.

The positive observations cover the complete original kernel execution,
actual native capacity requirement, full import and two exports, 44 retained
pool entries plus one adopted root, original permission completion, and actual
release back to the initial live-object count of zero. Borrowed capabilities
remain alive independently of the adopted pool capabilities.

Refusal controls cover malformed and truncated frames; owner, issued and
temporary state; paired changes to request snapshots; original source and
allocation boundary bytes; all old pool-capability words; every foreign
enter/return; paired changes to each of the 999 final wire bytes; the adopted
capability; export data; premature outer completion; and terminal replay.
Cloned refusal cases neither service a foreign call nor acknowledge the outer
permission nor drop a capability.

The exact final result is 999 bytes with SHA-256
`3ebef9ce4ddc5f10f5d0e0ff901f43978b8ccc9404b1926b100f13461c41ffb6`.
All 223 physical inputs, including 139 actual project modules, are captured
with complete bytes and modes and reread after actual cleanup.

The final report is 2,289,348 bytes with SHA-256
`f7b82582ad70830114da20e2b15ebd109f543f93a23c31ca4d5fe9cf3763027d`.
Its source qualifier is 40,904 bytes with SHA-256
`9f49ef1af0e6e9190ac8be203aaa15daab11c0e461fd92ee4d05c8d950387610`.
The source author is 32,359 bytes with SHA-256
`49ee699fb9138306bc58fea70bae8c32b6a8751dda32e649649ebad4f8633de0`.

This qualification closes these two payload continuations. The enclosing
complete heap dispatcher, original whole-heap controls, installed product and
full delivery retain their separate end-to-end gates.
