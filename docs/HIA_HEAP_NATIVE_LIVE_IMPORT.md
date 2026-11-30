# Native live-result ownership and delivery

The fixed live import role converts an already completed native live-kernel
result into the original heap protocol's actual opaque Value objects and wire
identifiers. All scalar construction, arbitrary-width integer conversion,
ownership adoption, result assembly and final checks execute HIA images.

This is a qualified component. Its evidence does not declare the complete
heap controller, an installed distribution, or the whole native release
qualified. The enclosing controller still owns kernel execution, growth retry,
outer permission consumption and final cleanup.

## Fixed roles and original result contract

Role 78 first validates the complete `HIALPR01` envelope and constructs the
typed result facts. Role 81 then imports only the scalar objects required by
the original `NativeLiveHeap.run`. Fixed role 86 independently validates the
complete original arena and representation twice, before imports and before
delivery. It is a separate HIA module so both roles remain within the original
compiler limits.

The original result layouts remain:

| Kernel result | Exact returned value | New opaque pool slots |
| --- | --- | --- |
| Legacy success | `[0, [[name, bound, name_id, bound_id], ...], None, 0, 0, 0]` | Name then bound, in original function order |
| Finite success | `[0, [], peak, contexts, steps, depth, peak_id, contexts_id, steps_id, depth_id]` | Peak, contexts, steps, depth, in that order |
| Semantic error | `[1, semantic_code, function, block, extra]` | None |
| Required arena growth | The original page-aligned required arena size | None |

Identifiers use the retained heap binary-integer wire convention, including
when the private owner uses another profile. The importer does not create a
Value for the outer result list. Strings use their exact UTF-8 bytes. Integers
use fixed native role 70 to convert the validated arbitrary-width binary value
to the exact decimal constructor representation, then fixed Value role 67
creates an actual owned scalar.

Every result capability enters the existing append-only pool through the
original `hp_adopt`. Pool relocation preserves all previous slots; IDs never
restart at zero or recycle. An independently owned Value receipt is consumed
once into a temporary before adoption. No precomputed host result, borrowed
token, public callback address, or substituted source graph is admitted.

## Entry and completion

Role 81 accepts the complete original envelope for ordinary progress calls.
Its separate eight-byte commands are fixed: `1` enters the captured Value
request, `2` enters the captured integer request, and `3` enters the fixed
validator call. The workspace must be empty. Each enter requires the original
captured continuation and changes a pending permission once. A duplicate enter,
a missing return or an unknown return is refused.

Role 86 accepts the same complete original envelope, the same private owner
state and an empty workspace. Its call is bound to the driver phase, outer
sequence, complete issued frame and actual pending validator entry. Only the
fixed internal bridge calls these roles and records their actual returns.

The private import fields start at offset 4096, in the object-role region used
exclusively for this primitive. The role captures 1024 bytes there. The complete
live parser state at 14336 and the graph integer-call state at 6144 remain
separate. The public controller region 0 through 191 is untouched.

| Field | Offset | Meaning |
| --- | ---: | --- |
| `HM_PHASE` | 4096 | Internal progress; 10 means ready |
| `HM_SEQUENCE` | 4104 | Original outer sequence |
| `HM_READY` | 4120 | Original sequence after complete final validation |
| `HM_DISPOSITION` | 4128 | 0 for a result wire; 1 for required arena growth |
| `HM_NEEDED` | 4136 | Required new arena size for growth |
| `HM_WIRE` | 4144 | Private output allocation |
| `HM_WIRE_N` | 4160 | Exact output wire byte count |
| `HM_INPUT` | 4376 | Captured original `HMC_INPUT` view |
| `HM_INPUT_N` | 4384 | Captured original input length |
| `HM_INPUT_COPY` | 4392 | Complete independently retained input bytes |

For growth, `HM_WIRE_N` is zero; the owner normalizes the external result
pointer to zero. The private allocation remains a private allocation. Growth
retry belongs to the enclosing live owner, which starts a fresh parser/import
attempt for its newly executed kernel return without rewriting the original
issued permission.

The importer leaves `HMC_INPUT`, `HMC_INPUT_N`, `HMC_ISSUED`,
`HMC_OBJECT_FINISHED`, `HMC_COMPLETED`, the outer result and the outer pending
permission unchanged. An ordinary successful final result remains pending
until the enclosing owner consumes its real receipt. Replaying a finished
import under the same sequence is refused.

## Custody across progress and foreign calls

The driver retains the complete original envelope, completed parser wire,
original input view, issued 128-byte permission, 64-byte owner identity,
temporary slots, all 704 Value-control bytes, all 800 graph-control bytes, all
424 live-parser bytes, and its complete private import state. It also preserves
the allocator cursor and the entire old and newly appended opaque pool prefix.
Captures move with a legitimate native pool relocation, and only a real
adoption appends a newly received capability to the retained prefix.

Only the exact return and returned fields of an actually entered pending call
may change externally. A completed integer call retains its entire output and
workspace until the subsequent Value issue consumes its decimal bytes. The
complete integer request is also compared with the original captured binary
scalar. The complete Value constructor tail is compared with the original
string or the retained actual integer output. Altering a request and its usual
transport copy together does not change that original source binding.

The output produced so far is captured after each native transition. At the
final validator call, the result is independently checked against the original
wire facts and the exact append-only ID sequence. Legacy rows must preserve
both complete scalar encodings, contain exactly the two corresponding IDs and
retain the original trailing fields. Finite results must preserve all original
facts and append exactly the four required IDs. Semantic output must be byte
identical; growth must have no wire or adopted Value. Changing both an output
wire and its continuation snapshot is therefore insufficient to forge a final
result.

The completed-state validator retains the complete original `hl_sources`
checks with only two explicit completed-state preconditions: the parser's
original allocation end can precede subsequent import allocations, and its
ready sequence and phase must be the original completed values. It does not
reset readiness, rewrite the original allocation end, or change the original
envelope or issued permission. The full original parser runs again in compare
mode, and its complete state must remain equal afterward.

## Actual construction and controls

Both current modules were compiled twice with the original B3 image
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
Each pair was byte identical. The original limits remain 128 functions,
1536 blocks, 8192 operations and 16 block parameters.

| Module | Functions | Blocks | Operations | Maximum block parameters | Native bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Live import, role 81 | 65 | 1351 | 4595 | 13 | 367583 |
| Completed live validation, role 86 | 48 | 874 | 2513 | 14 | 221571 |

The role 81 HIA source is 282147 bytes with SHA-256
`39b8645a9f766856316b3900cb3ee89becae07ef8c9173dcf7ebbbd4f5110e9b`;
its native image is
`4ece93540fe79719839a428df67f333bba9dab5beab56265faadb4e3765af769`.
The role 86 HIA source is 164086 bytes with SHA-256
`9d303c4c012bc8b7fae0c2c9343028d325f47638bb43daa77a08113a30ce8033`;
its native image is
`43e2be07d7ae8b1dc8a6e12fc114c79a68a47082a5bf12f52fde4120eda5dc71`.

The current production qualification passed all 1935 controls in
21.235356707999017 seconds. It executed all 327 retained real kernel frames
from 17 original test methods, compared the complete recorded output and arena
bytes, and then ran the actual native parser, importer, integer helper and
Parent Value operations. Every successful wire matched the independent pinned
old reader plus the original scalar adoption order. Growth, semantic errors
and ABI refusal retained their original behavior.

The run made 16703 production calls, 2987 fixed foreign calls, 8845 actual
Parent Value calls and 3351 real owner-buffer growth events. Counts of Parent
Value calls include fixture setup, direct scalar inspection and real cleanup.
Existing capabilities and newly adopted values were inspected through the
actual Value API. Every completed scenario retired its actual owned tokens and
returned to the original live-object baseline.

Negative controls use clones of genuinely reached continuations and never call
Value with a cloned token. They cover every original issued-frame byte and
owner-identity byte, complete private/control regions, all old pool slots,
actual transient and newly adopted capabilities, original input drift, lost
returns, duplicate enters, coordinated request-and-copy changes and final
wire-and-snapshot changes. The original successful state alone continues to
real completion and cleanup.

Construction evidence is under `construction-v3`. The successful complete
qualification is under `native-controls-v2`; its detail report has SHA-256
`902b1c3cec0554eb75be777558cd56b505eba6470ace5376f2a57ded78897f8c`.
The preceding qualification retained its partial evidence and failed because
the test selected adoption zero for the legacy integer checkpoint, where the
actual first scalar is a name. The correction selects the first genuinely
reached integer checkpoint; no production behavior or assertion was relaxed.

This gate verifies the two production images with the actual Parent Value
owner. Final controller composition, original whole-heap/static methods,
installed product construction, release rebuild and the full repository suite
remain separate required gates.
