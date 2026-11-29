# Native heap kernel packet

The checked-in `examples/hia_bootstrap/heap_native_kernel_packet.hepta`
implements the complete source-bound packet assembly previously performed by
`_kernel_packet`. Its input is the complete four-item expected transport. It
uses the real export and atom slots already owned by the shared native heap
owner, and produces the original five-item transport with its binding table.
This is one mechanical component. Full heap dispatch, installation, and whole
release qualification remain separate obligations.

## Entry and ownership

`heap_kernel_packet(s: readbuf, o: mutbuf, w: mutbuf) -> u32` receives the
immutable expected bytes, the existing owner state, and an empty workspace.
The exporter must have completed a profile-4 export with source bindings. The
outer native receipt can still be pending or can already have completed; both
states are checked against their actual sequence and completion fields.

The component reserves owner offsets 10240 through 11263. Its fixed fields
currently end at 10631; its source copy, bindings, parse stack, and output are
allocated through the existing native arena. It receives no function address,
acquires no new Value, and does not decide heap program policy.

| Return | Meaning |
| --- | --- |
| 0 | The complete native output is available in `HMC_RESULT` and `HMC_RESULT_N`. |
| 65 | Continue the current native assembly operation. |
| 66 | The existing arena needs more capacity before the operation is captured. |
| 4294967281 | Refusal; result and completion are cleared and the shared failure state records the cause. |

Capture retains the full expected source, actual exported bytes, complete
128-byte issued frame, real root slot, every atom slot, pool extent, and outer
sequence state. Each subsequent phase rereads these inputs. A final independent
pass checks every output byte and every binding entry before publishing the
result. Repeating an already completed sequence is refused.

## Representation

The original typed transport is preserved byte for byte. The binding table
uses the original decimal integer representation, including for identifiers
and offsets. Input integers remain arbitrary-width decimal text. Unicode,
surrogates, floating-point representations, nested containers, tuple export,
and shared aliases retain the exporter's actual bytes. The parse stack grows
with the input extent instead of introducing an additional depth bound.

The original legal packet consisting of four empty containers has no atoms.
It is accepted with an empty binding table and absent binding storage. An
inconsistent empty count on existing binding storage is refused.

## Actual component qualification

The source was compiled twice by the original B3 native compiler. Both complete
outputs were identical. The original compiler limits remained unchanged:
128 functions, 1536 total blocks, 8192 operations, at most 256 blocks per
function, and the original 1 MiB source/output/workspace limits.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| HIA source | 144073 | `6b9125e4d40a713c3de95e68ce4f53e658ebb597ce80084c333824b4219c02b9` |
| Native image | 202502 | `86410521bc10bb91f6a38e19818f8d21f28270eae92cbb044ce138d9ee29697a` |
| B3 compiler | 641344 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |

The generated component contains 36 functions, 662 blocks, and 2141 operations.
The actual controls executed 85 native assembler calls and passed all 40 cases:

- Nine complete original-packet comparisons, including the empty atom domain,
  100000-bit integers, 120 KB Unicode input, 80 nested containers, aliases,
  tuples, and floating-point edge representations.
- Fourteen invalid input, binding, extent, and representation controls.
- Thirteen mutations between capture and terminal verification.
- Same-sequence replay and undeclared-workspace refusals.
- A real capacity shortage: the complete owned prefix remained intact while
  the native allocator requested growth from 53496 to 56160 bytes before
  capture.
- Assembly while the real export receipt remained pending, followed by the
  actual native outer completion.

The controls use the actual native exporter, integer converter, private Value,
and generation parent. Successful packets are compared with the complete
original helper, whose source SHA-256 is
`cf0c1ebdedc96bff20d8d3c7074faec13b953ef980d5bd1bfd990b0cd8179628`.
All 8451 captured source files were unchanged across the final component run.
The native products and parent resources were reread at termination, and the
actual owned Value and parent lifecycles were closed.

The final detailed 5512344-byte control record has SHA-256
`43eee72310f9b6537b6034346ffb0342d467af6ffff2d710a3e4a397c29dcf43`.
The first attempt retained its failure because the ordinary samples did not
exercise capacity growth. The explicit capacity control above then exercised
that missing condition. The HIA production source did not change between the
two runs.

The Python generator and qualifier are development tools. The native component
performs packet assembly itself; this record does not grant full heap,
installed-product, cold-build, or whole-release qualification.
