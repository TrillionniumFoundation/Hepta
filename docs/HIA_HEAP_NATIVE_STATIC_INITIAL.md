# Native structural-budget initialization

Role 89 creates the original structural-budget context's opaque Value pool
and initial wire. Every scalar construction, retain, dictionary insertion, set
construction, adoption and auxiliary-object release executes native HIA through
the actual fixed Parent Value entry. This is a qualified initialization
component. Complete static-policy execution, the enclosing heap/static owner,
installed products and final repository qualification are separate gates.

## Original identities and wire

The twelve pool entries retain the original BudgetContext initialization order:

| ID | Object |
| ---: | --- |
| 0 | A newly owned None value |
| 1 | An independent retain of the program |
| 2–5 | Independent retains of the four limit values, in input order |
| 6 | An independent retain of the policy |
| 7 | The actual set containing the four expected policy keys |
| 8–11 | Actual string values for the four policy keys, in original tuple order |

The key order is `max_allocator_interactions`, `max_vm_ticks`,
`max_call_depth`, and `max_live_heap_bytes`. The private initializer creates
one auxiliary actual dictionary, inserts these four string objects with None
values, and asks the fixed native Value implementation to construct the set.
The set is adopted before the four literal handles. It then actually drops the
auxiliary dictionary. The six incoming handles remain borrowed: the pool owns
six independent retains and releasing the pool does not consume the callers'
handles.

The result is the exact original typed wire for
`[mode, program_id, limit_ids, policy_id, expected_set_id, none_id, schema,
int(allow_chain), document, literal_ids]`. The original decimal integer
encoding and list framing remain unchanged. Complete schema and document wires
are copied without substituting a verdict or reducing their contents.

## Fixed private input

The ordinary input is a `HIASHQ01` frame with a 256-byte header followed by
the complete schema and document typed wires. The workspace is empty.

| Offset | Field |
| ---: | --- |
| 0 | Eight-byte magic |
| 8 | Mode, 1 through 4 |
| 16 | Allow-chain flag, 0 or 1 |
| 24 | Allow-heap-callback flag, 0 or 1 |
| 32 | Borrowed program capability, three u64 words |
| 56, 80, 104, 128 | Four borrowed limit capabilities |
| 152 | Borrowed policy capability |
| 176–239 | Reserved, all zero |
| 240 | Complete schema wire length |
| 248 | Complete document wire length |
| 256 | Schema wire, then document wire |

Both wires have at least their original 16-byte typed header and their declared
outer extents must exactly consume the input. These are private outputs of the
fixed upstream exporter. This component preserves and checks the complete
wires; it does not claim an independent relationship between a wire and an
unrelated capability. The enclosing owner binds the actual upstream exporter
and its inputs.

The private owner must hold the original `HP_WIRE_INITIAL` permission with
STATIC profile and flags, matching mode and callback flag, nonzero original
Parent root and process identities, an empty pool and empty temporary slots.
There must be no pending Value call or unconsumed owned Value delivery.

## Calls and completion

An eight-byte input containing u64 command 1 enters an actually issued Value
call once. It checks the captured continuation and the complete expected
request before changing the pending state. Only fixed Value role 67 is foreign;
ordinary progress returns 65, required buffer growth returns 66, Value issuance
returns 67, and successful completion returns zero. Invalid inputs and
continuations return the original HMC_BAD value.

A terminal read uses u64 command 2 followed by the complete original
`HIASHQ01` frame. It requires the actual ready sequence and compares the
provided complete source with the retained original source. It then derives
the final wire again and checks the complete result. A successful terminal
read changes no bytes. A bare command 2 and an ordinary same-sequence
initialization replay are rejected.

Role 89 uses the private 2048–3071 region before the old static kernel begins
using its own header region. It captures all 1024 bytes. The important fields
are:

| Field | Offset | Meaning |
| --- | ---: | --- |
| SI_PHASE | 2048 | Progress; 32 means ready |
| SI_SEQUENCE | 2056 | Original outer permission sequence |
| SI_SHADOW | 2064 | Complete private custody allocation |
| SI_READY | 2072 | Sequence after actual final validation |
| SI_SOURCE | 2080 | Complete retained private input |
| SI_SOURCE_N | 2088 | Original private input length |
| SI_COUNT | 2152 | Number of actual adopted pool handles |
| SI_WIRE | 2192 | Final wire allocation |
| SI_WIRE_N | 2200 | Exact completed wire extent |

On completion, HMC_RESULT and HMC_RESULT_N point to the actual complete wire.
HMC_INPUT, HMC_INPUT_N, the original issued permission, outer pending state,
HMC_OBJECT_FINISHED and HMC_COMPLETED retain their original values. The
enclosing owner performs the one actual outer completion and subsequent old
kernel execution.

## Custody and actual ownership

The initializer retains the entire original input twice, the original owner
input view, all 320 owner-control bytes, all 128 issued-permission bytes,
the 312-byte view region, all 704 Value-control bytes, all 512 temporary-slot
bytes, the complete private state and the allocator cursor. It also retains
every adopted 32-byte pool slot. A legitimate native adoption alone extends
the pool prefix.

Each issued Value request is checked against its original operation and
source: an original borrowed capability, the actual retained dictionary,
an actual temporary literal and None pool slot, or the fixed original key
bytes. The full three-capability header, magic, operation, extent, arguments,
reserved fields and tail remain bound after the actual return. Agreement
between the ordinary request and its transport copy is insufficient.

Only the return and returned fields of an actually entered Value call may
change externally. Actual Value receipts transfer ownership into empty
temporary slots once. Pool adoption consumes those actual owned slots. The
dictionary's completed drop must acknowledge its known consumption before its
temporary slot is cleared; any actual deferred-cleanup facts remain recorded
by the shared Value protocol for the enclosing owner.

Before readiness, every temporary is empty, exactly twelve original-order
handles are owned by the pool, the last actual Value receipt is intact, and
the complete wire is independently derived from the original source. Changing
both final output and its ordinary snapshot does not forge the result.

## Actual construction

Both native builds used the unchanged original B3 image, 641344 bytes with
SHA-256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
The two complete native images are byte identical.

| Measure | Actual value | Original limit |
| --- | ---: | ---: |
| Functions | 64 | 128 |
| Blocks | 1208 | 1536 |
| Operations | 3890 | 8192 |
| Blocks in one function | 102 | 256 |
| Block parameters | 13 | 16 |

The canonical HIA source is 244516 bytes with SHA-256
`c9f373a594146aa399f57b1084ff818491c9bb414b277b69224306e3936c30f9`.
The native image is 320210 bytes with SHA-256
`7350caf5fe54e01ffb434d0ecf3e1dc44375de5a7b0e04f58b7db56ae6c0e3af`.

Construction evidence is under `construction-v2`. Its complete 8520-entry
source inventories agree before and after actual double compilation. The
preceding attempt stopped before native compilation because the new worktree
had inherited restrictive file modes. Each tracked file was checked against
its complete Git blob before its mode was restored to the recorded Git mode;
no production source bytes were changed for that correction.

## Actual Parent and original-reference qualification

The strengthened qualification under `qa-v2` passed all 4235 controls in
6.375494937 seconds: 21 positive variants, 4193 actual refusal controls and
21 real release-baseline checks. It covers all sixteen mode/chain/callback
combinations, Unicode and surrogate strings, arbitrary-width signed integers,
nested typed values, large schema/document inputs and empty values.

The independent private oracle loads three complete SHA-pinned original files
and executes the original BudgetContext initializer and close method, the
original NativeObjectPool class and the original transport function. Every
successful native output is byte identical to that original initializer's
wire. The actual twelve native objects are observed through the real Value
API, including retained-object identity, exact literal contents and the actual
set. The original six borrowed capabilities remain alive after the pool's
twelve handles are released.

Each native initialization makes eighteen actual Value calls. The run made
396 such calls across the positive variants and one additional complete
execution used to retain real suspended states. There were 5761 calls to
role 89 and 2570 total Value calls including input construction, independent
object observations and actual cleanup.

Refusal controls clone genuinely reached continuations and never invoke
Value, acknowledge ownership or drop a capability from a clone. They cover
complete control regions, every original source byte in both copies, all
eighteen actual request boundaries, actual returns, ownership adoption,
terminal pool state, full final-wire/snapshot double changes and the complete
terminal source. The successful original states alone proceed to actual
Value and Parent cleanup.

After cleanup, all 165 captured physical inputs and 137 loaded project source
files retained their captured bytes and modes. The qualification also
physically checks both actual B3 receipts, complete compiler inputs and
outputs, request files, construction source inventories and direct generation
sources.

The complete qualification report is 5152511 bytes with SHA-256
`c2f4585b2f4a6325c886a9d0bf4322a107be5a8ff0ce8d7a3fd462196f72fbe4`.
It explicitly leaves whole static execution, whole heap execution, complete
owner dispatch and installed native-product qualification false.
