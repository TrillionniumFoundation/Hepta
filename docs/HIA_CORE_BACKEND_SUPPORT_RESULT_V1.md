# Core backend-support result, version 1

## Scope and evidence at handoff

This component moves one bounded compiler decision into HIA: the support scan
in the first two statements of the retained Python _Emitter.render method.
It provides an explicit native image Selection and a fixed result frame.
It does not replace the whole Emitter.

**The complete corrected component passed exact-commit native qualification at
`4a23f7daa43fa18a2d885bab954318b9dbdf77bd`: ten groups and 672 actual image
entries.**

The [public native record](audit/PUBLIC_BACKEND_SUPPORT_NATIVE_4A23_V1.json)
binds that exact commit and tree. Original owner 70644 exited zero. The 328
frozen fixture inputs produced 655 entries, and the protocol group produced
17 entries and 85 observations. All six large byte/node/depth boundary cases
executed. The complete 740-observation record preserves exact exception tuples,
refusal ordering, actual loaded RX bytes and before/after source custody.

All ten groups retained their original 20-second wall, 10-second CPU and
3-second cleanup limits. Each leader exited zero and direct-child ECHILD was
observed. B1 and B2 were identical; the HIA-built component image is 202,835
bytes with SHA256
`6f7ecf1e438daebb11f29f1dec5752f8060942fd759f6f2a6e5293b192686e65`.
The complete 6,392-file, 215,232,683-byte source snapshot and build artifacts
matched after execution. This is the component's finite native qualification;
it does not transfer to a later source revision or grant whole-Emitter, full
B3 cold, M3, default-route or all-input proof status.

The earlier strict-fsck preparation failure and the source/VM failures below
remain recorded separately. The actual qualification used a fresh complete
checkout and unchanged source/ABI/ownership gates.

A later targeted check found a real semantic blocker in the first candidate:
valid JSON with ignored root metadata=1.0 or const attrs.value=1.0 was accepted
by the retained prefix but incorrectly returned JSON_SYNTAX from HIA. Those
two original failures are retained. The corrected candidate reuses the existing
Agent-data numeric-lexeme decoder; only atom and decode_json change, and the
other 31 author functions have identical ASTs. Generation, capacity and
assembly roundtrip passed, and the same two input bytes subsequently passed
VM comparison. A later fresh source/VM execution then passed all nine source
controls and six VM tests with no skips or expected failures. It recorded 322
fixture executions, five additional private protocol/capacity calls and one
public owned-buffer lifetime call: 328 observations. The original 284-fixture
gzip stayed byte-identical, and all 44 additive numeric inputs were exercised.
The six large boundary fixtures remain unexecuted in VM. The original process
exited zero, and all eight component files plus six reference files matched
before and after execution. This is source/VM evidence, not native qualification.

The private VM retained its 3,000,000-step, 256 MiB memory and depth-256 limits;
the largest observed private execution used 581,699 steps. The public lifetime
observation had three allocations and three frees, four loans started and
ended, and no live bytes, owners or loans at completion. No native image was
loaded or called during this batch. The complete raw observation stream is
370,598 bytes, SHA256
3ae71ca9e0cdeb0247ebd53906200c2a97252baa4424460876b3e1708ea2bd64.

The decoder preserves decimal/exponent lexemes, using its existing kind-7
arena tag. It performs no IEEE-754 conversion or floating-point arithmetic.
Accepting an ignored floating attrs value at this prefix is not acceptance of
that value as a u64 instruction literal; instruction-body admission remains
separate.
The earlier integer-only HIA also retains its separate six-test VM result:
278 ordinary frozen inputs,
five additional private frame/capacity calls, and one public owned-buffer
lifetime call, giving 284 observations. The six large byte/node/depth inputs
were excluded from that VM run and remain in the native plan.

The unchanged permanent Selection module also has nine source controls with actual file refusals
and a mocked loader. Both source-control runs passed: v1 was 9/9 with no
skip or expected failure; v2 was another 9/9 after adding exact FFI signature
and entry-address negative controls. V2 did not repair a failed v1 run.
VM invocation and native invocation were explicitly disabled in those source
controls. Neither run establishes executable-mapping qualification or validates
the subsequently changed decoder and additive case plan. The new source/VM
batch described above reran those same nine source controls against the
corrected component; its native invocation count is still zero.

One recovery preparation failed because the isolated candidate package was
absent from the preparation interpreter's import path. It stopped before VM
or native execution. A separately recorded preparation corrected that import
path and regenerated the exact prior HIA bytes; it did not reuse lost physical
custody. The earlier corrected two-probe run retains its observed stdout and
exit status, but its complete physical result/raw files were lost in an
executor reset. The new complete batch has its own retained originals.

Separately, the earlier interrupted VM attempt remains UNKNOWN and the
ENOSPC VM attempt remains failed. Their evidence is retained. The later VM
success does not relabel those attempts or qualify the new native Selection.

| Source | Responsibility |
|---|---|
| [Retained Emitter policy](../tools/hia_core_emitter_policy.py) | Original two statements and refusal order |
| [HIA resource](../examples/hia_bootstrap/core_backend_support_result.hepta) | Owned-arena JSON decoding and support scan |
| [Generator](../tools/generate_hia_core_backend_support_result.py) | Reproducible HIA authoring |
| [Result module](../hepta/hia_core_backend_support_result.py) | Explicit loader, Selection, custody, frame checks and exception projection |
| [Cases and oracle](../tools/hia_core_backend_support_cases.py) | Original prefix AST, frozen vocabulary, original inputs and native plan |
| [Tests](../tests/test_hia_core_backend_support_result.py) | Complete corrected VM controls and separate permanent-source controls |
| [Native child](../tools/hia_core_backend_support_result_native_child.py) | One bounded group and actual FFI observations |
| [Qualification CLI](../tools/qualify_hia_core_backend_support_result.py) | Complete-source identity, builds, owners, reconciliation and archive |

## Exact decision and refusal order

The retained prefix first rejects an unsupported Core schema. For each
function, it collects parameter and return types. For each block, it collects
block parameter types, checks the terminator, then checks each instruction
opcode and collects instruction output types. Only after the entire function
has been scanned does it reject the first unsupported collected type.

This delay is part of the interface. An unsupported parameter type must not
preempt a later bad terminator or opcode in the same function. Once that
function's scan completes, its unsupported type does preempt a fault in the
next function. Collection order remains function parameters, returns, then
block parameters and instruction outputs in their original traversal order.

The frozen sets contain 9 schemas, 54 opcodes, 16 types and 4 terminators.
The oracle extracts the two actual statements and checks their AST identity.
A separate list-accumulating model checks new positional observations. The
retained prefix AST SHA256 is:

~~~text
9a6127742fef8c0d18a809c767ef9e9e9e5daef602b1dfde79d212d24ce49743
~~~

Four refusals preserve the original exception type,
hepta.hia_program_native.HIAProgramNativeRejected, and exact single argument:

| Status | Exact exception argument |
|---:|---|
| 1 | E_HIA_PROGRAM_PROFILE: Core schema lacks a reviewed direct lowering |
| 2 | E_HIA_PROGRAM_PROFILE: terminator lacks a reviewed direct lowering |
| 3 | E_HIA_PROGRAM_PROFILE: opcode lacks a reviewed direct lowering |
| 4 | E_HIA_PROGRAM_PROFILE: type lacks a reviewed direct lowering |

Function, block, instruction and type-origin indices are new observations.
The old exception had no such location fields.

### Declared raw JSON shape

The entry consumes immutable UTF-8 JSON bytes. Relevant structure is an object
with a string schema and a functions array. Each scanned function has typed
parameter dictionaries, a string returns array, and a blocks array. Each
scanned block has typed parameter dictionaries, a terminator object with a
string op, and an ops array. Each instruction has a string op and an out array
of dictionaries with string type fields.

This profile is narrower than arbitrary Python objects. It does not preserve
custom mapping methods, generators, overridden attribute access, or their
side effects. Missing or malformed fields have a separate shape refusal;
they are not projected as one of the original four exceptions.

The complete byte stream is decoded before support traversal, including
syntax, Unicode, duplicate decoded keys and the original capacity limits.
Shape checks occur when a field is reached. An earlier support refusal does
not attest to the shape of all later unvisited fields.

Success does not verify names, SSA, CFG consistency, instruction attributes,
operand types, resource effects, exports, machine encodings, or whole-program
safety. Other admission and compilation components retain those jobs.

## Three-buffer ABI and 128-byte result

The HIA entry is:

~~~text
backend_support(s: readbuf, o: mutbuf, w: mutbuf) -> u32
~~~

The existing native ABI has three pairs of pointer and uint64 length. Its
ctypes return binding is uint64, carrying the HIA u32 status. Input is borrowed
read-only; output/scratch and arena buffers are private to each call.
The result occupies a 128-byte trailer appended to the existing JSON decoder
output/scratch sizing.

The frame consists of sixteen little-endian uint64 words:

| Word | Meaning |
|---:|---|
| 0 | Magic bytes HIABSS01 |
| 1 | Protocol version 1 |
| 2 | Status, equal to the returned HIA status |
| 3 | Exact input byte count |
| 4 | Function index, or UINT64_MAX |
| 5 | Block index, or UINT64_MAX |
| 6 | Instruction index, or UINT64_MAX |
| 7 | Field-origin code |
| 8 | Type ordinal, or UINT64_MAX |
| 9 | Arena node index, or UINT64_MAX |
| 10 | Used arena bytes |
| 11 | Arena node count |
| 12 | Scope identifier 1 |
| 13–14 | Caller-provided 128-bit same-invocation challenge |
| 15 | Reserved zero |

Origins 1–4 mean function parameters, function returns, block parameters and
instruction outputs. Origins 5–9 mean schema, terminator, instruction opcode,
functions and blocks.

Status 0 is support-prefix success. Status 5 is an independent shape refusal.
JSON statuses are 0xffffffff for syntax/Unicode, 0xfffffffe for byte/node/depth
capacity, and 0xfffffffc for duplicate decoded keys. Insufficient ABI capacity
returns 0xfffffffd, which is never a valid frame. Four short-buffer controls
require both output and arena bytes to remain unchanged and the frame
consumer to refuse that result.

Frame checks cover magic, version, status agreement, input length, challenge,
scope, reserved word, arena bounds and necessary status-specific index shapes.
Status 5's checks are necessary constraints, not a second JSON traversal or
proof that every possible index combination came from the producer.

Input/source/image SHA256 identities belong to caller and Selection custody.
They are not an independently verifiable proof inside this frame. The
challenge is a same-call tag, not a transferable certificate.

## Explicit Selection and physical custody

The module hepta.hia_core_backend_support_result exposes
BackendSupportResultSelection(manifest_path, expected_sha256). An explicit
manifest and exact SHA256 are required. This module adds no default selector,
environment selection, MCP tool, or execution/adoption permission.

The closed manifest schema is
hepta.hia.core-backend-support-result-native.v1, with exactly these fields:

- schema
- source_sha256
- image_path
- image_sha256
- compiler_sha256

source_path() uses the owning module's repository or installed package
resource. It does not select source through cwd or HOME. That actual resource
must match source_sha256. A relative image path is resolved against the
manifest's directory.

The existing strict reader captures manifest, source and image as three real
file snapshots. It opens directory components without following symlinks,
requires an owned bounded regular file with the original hard-link and write
permission restrictions, and retains bytes and physical metadata. All three
snapshots are checked before and after every selected call, including the
exception path.

The mapped-image checks establish separate local facts:

- The exact native-image class and admitted manifest/source/image identities
  match the explicit selection.
- The same mapping, address, size and FFI entry object remain bound.
- Actual ctypes type, argument types and return type match the original
  six-argument ABI.
- The FFI machine address equals the admitted mapping's entry address.
- One readable/executable, nonwritable range covers the loaded image.
- The loaded mapping bytes have the admitted image SHA256 before and after
  the call.

The native qualifier additionally compares loaded bytes directly with the
built artifact. It does not substitute a disk pathname for evidence of the
code entered. Its counter observes a thin FFI invocation function while
leaving the real entry pointer unchanged. Attempts and successfully returned
entries remain separate on failure and must agree for a passing group.

The host submitted-input path allocates buffers, invokes HIA, checks custody
and the fixed frame, and projects exceptions. It does not parse submitted
JSON or rejudge the support sets. Parsing operator manifests and frozen
qualification records is a separate activity.

The selected code and loader remain trusted. These checks are not a sandbox
against arbitrary Python mutation in the same process, a proof of all-input
memory safety, or permission to execute arbitrary Core programs.

## Dependencies that remain

| Boundary | Retired by this component |
|---|---:|
| 18 hosted object primitives | 0 |
| 4 generic adapters | 0 |
| Whole generic Emitter | No |
| Default compiler/backend selection | Unchanged |
| MCP execution/adoption authority | None |

Keyword invocation, four-target unpacking, lazy item projection and the
restricted import-member adapter retain their generic Python semantics.
Moving this raw-byte scan into HIA does not remove those dependencies or
establish full compiler self-closure.

The numeric-corrected generated resource has 33 functions, 652 blocks and
3,500 operations including terminators. It is 171,391 bytes, with SHA256:

~~~text
5c950f321fa992738cd204d9ee5c14da027d0e039891e5aff3939558f3e579c4
~~~

## Frozen native plan

The [original compressed fixture](../tests/fixtures/hia_core_backend_support_v1.jsonl.gz)
is copied and hash-checked, not regenerated to fit candidate output. Its SHA256
is:

~~~text
d1fbfc0f1223489563f8c0e4f3726c0e20767c44904083a6b648f037fdbf4000
~~~

| Fixture group | Original inputs | Planned image entries |
|---|---:|---:|
| Vocabulary | 132 | 264 |
| Refusal precedence | 45 | 90 |
| Wire representations | 8 | 16 |
| Shapes | 85 | 170 |
| JSON refusals | 8 | 16 |
| Byte limits | 2 | 3 |
| Node limits | 2 | 4 |
| Depth limits | 2 | 4 |
| **Original frozen subtotal** | **284** | **567** |
| Additive numeric JSON controls | 44 | 88 |
| **New total** | **328** | **655** |

Limits are 8 MiB, 262,144 nodes and depth 64. Exact-limit and over-limit
fixtures at each boundary are the six large cases excluded from the old VM
run. The original 283 inputs inside the public byte limit each enter through the
direct API and through Selection. All 44 additive inputs do the same. The 8 MiB + 1 input enters once through raw ABI;
both public APIs must reject it before entry.

The additive group preserves the original 284 compressed rows byte for byte.
Its 44 controls are the existing numeric decoder's 18 GOOD and 19 BAD lexemes
embedded in ignored metadata, the two reproduced regressions, one duplicate
decoded-key case containing numeric values, and four floating-type shape
refusals. Its original reference lexeme inventory is bound by SHA256:

~~~text
1df9bc52af77f1b995940e1429130ffb0f972ac9708ed237a050f8590d3216cc
~~~

The new VM plan covers 322 fixture inputs (278 original plus 44 additive),
plus five private protocol calls and one public lifetime call: 328 observations.
The original six large boundaries remain native-only.

The tenth group has 85 protocol/custody observations and 17 image entries:

| Class | Observations | Image entries |
|---|---:|---:|
| Actual success frame and nine shape-origin frames | 10 | 10 |
| Packet, return, binding and shape-index corruptions | 56 | 0 |
| Four short-buffer calls and four frame refusals | 8 | 4 |
| Two public oversize refusals and wrong manifest hash | 3 | 0 |
| Three during-call file drifts and loaded-byte observations | 6 | 3 |
| Two missing-node shape controls | 2 | 0 |
| **Total** | **85** | **17** |

The corrected complete success denominator is therefore **328 inputs, ten
groups and 672 image entries: 655 + 17**. The earlier 284-input, nine-group,
584-entry plan is retained as earlier evidence, not substituted for the new
denominator. Missing or partial results on failure do not
establish zero calls; obtained group results provide only a lower bound.

Each native group retains 20 seconds wall time, the existing 3-second cleanup
boundary, 10 seconds CPU, 256 MiB address space, 8 MiB stack, 16 MiB file size,
32 descriptors and 1 MiB each for stdout and stderr. Fixture preparation has
a separate 30-second source-only guard; it does not extend a native group.
The original build helpers and their limits are retained.

The build route is B0 seed, B1, B2, then this component image. B1 and B2 must
be byte-identical. **This is a component build, not complete B3 cold
qualification or the whole M3/Worker/MCP chain.**

## Complete-source qualification and acceptance

The CLI requires an exact full commit, a complete clean checkout and fresh
absolute output outside that checkout. It rejects promisor/partial-clone
state, object alternates, inherited Git overrides and manifest selectors, and
optimized Python that disables assertions.

Before and after qualification, every tracked file is bound by raw Git bytes,
Git mode and physical source identity. All eight source/fixture/qualification
files must be committed members. Generator output must equal the committed
HIA and fit the original compiler capacity. Build artifacts and manifest are
captured before the groups and checked again afterward.

Only run after integration of the files, package resources and source contracts:

~~~sh
python -B tools/qualify_hia_core_backend_support_result.py \
  --expected-commit FULL_COMMIT_ID \
  --output /absolute/private/fresh-backend-support-qualification
~~~

During submitted-input calls the child disables the host JSON parser, retained
Emitter prefix, generic Core verifier, arena materializer and hosted lowering
primitive. The parent checks the complete frozen status/exception identity and
the independent positions in the declared equivalence domain. It separately
reconciles protocol labels, native-entry labels, counts, immutable input,
challenges, source/image identities, actual loaded bytes and cleanup.

A passing result requires all groups, all source/artifact after-checks, the
original owner exit status and successful archive verification. An internal
JSON PASS alone is insufficient. The archive retains produced inputs,
images/build receipts, original captures, source records and component files;
it is a byte backup, not reconstruction of original inode custody.

Setup or preparation can fail before child JSON exists. Preserve that boundary
and all available partial records. The original cleanup observation covers
process-group signaling and direct leader reap; ECHILD concerns direct
children, not arbitrary descendant ownership. No timeout is retried with a
larger budget.

The recorded native PASS qualifies this finite support-scan component. It does not
retire the Emitter object ABI, prove full compiler self-closure, demonstrate a
speedup, establish all-platform compatibility, or prove absolute safety.
