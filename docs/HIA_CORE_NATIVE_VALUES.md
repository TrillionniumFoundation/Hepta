# Native Core value interfaces

The published Core algorithms accept byte frames and native value handles.
They do not accept CPython object addresses, interpreter type pointers, a
Python installation, or a host-source custody archive. The ordinary release
publishes the three compiled HIA images and their complete ABI descriptions:

| Family | HIA source | Image | ABI data |
| --- | --- | --- | --- |
| Comparison | examples/hia_bootstrap/core_compare.hepta | core-compare.image.bin | hepta/hia_core_compare_abi.json |
| Integer arithmetic | examples/hia_bootstrap/core_integer.hepta | core-integer.image.bin | hepta/hia_core_integer_abi.json |
| Sequence unpacking | examples/hia_bootstrap/core_unpack.hepta | core-unpack.image.bin | hepta/hia_core_unpack_abi.json |

Stage 29 captures each physical HIA source, compiles it with the admitted native
compiler, reopens and compares the source, and publishes the ABI bytes and image.
It does not construct the retired eight-field CPython companion manifests.
The complete ordinary release still owns source, compiler and publication
identity. Component tests alone do not qualify a cold build or installation.

## Calling convention and lifetime

The flat x86-64 images use hia-byte-six-argument-v1. Entry is at byte zero:

    u64 entry(const u8 *input, u64 input_size, u8 *output, u64 output_size,
              u8 *workspace, u64 workspace_size)

Inputs and words are little endian. A new session starts with an all-zero
workspace. One caller must keep that workspace private for the entire session.
The caller supplies only the requested operand window or primitive effect
acknowledgement. The HIA image chooses arithmetic, comparison, iteration,
diagnostic, transfer and cleanup decisions.

| Family | Input bytes | Output bytes | Workspace bytes |
| --- | ---: | ---: | ---: |
| Comparison | 256 | 128 | 512 |
| Integer | 256 | 256 | 640 |
| Sequence | 128 | 256 | 256 |

Every reserved input word must be zero. A refusal returns 4294967293 without
publishing output. With a workspace of the required size, HIA seals the session
before refusing. Completed sessions are also sealed. A caller must not retry
another operation in a completed or refused workspace.

These sizes are frame and private-state bounds. They do not impose an 8 MiB
integer-value limit. Numeric operands are transported in windows of at most
32 little-endian 32-bit limbs. The initial descriptor carries the logical limb
count, sign and top-limb width; a valid acknowledgement must supply exactly the
window requested by HIA. A logical-count admission test is distinct from a
test that actually allocates every limb of that operand.

## Comparison

The original HIACMP01 wire is retained. The initial 256-byte frame begins with
these 64-bit words, followed by zeros:

    magic, 0, 0, predicate, left_kind, left_count, left_scalar,
    right_kind, right_count, right_scalar

Kinds are boolean 1, signed-magnitude integer 2, and binary64 bits 3.
For integers, count is a 64-bit limb count; scalar bit 6 is the sign and
bits 0 through 5 describe the top-limb width. Zero has count and scalar zero.
For binary64, the scalar word is the complete IEEE-754 bit pattern.

Predicates are eq 1, ne 2, lt 3, le 4, gt 5, ge 6.
A window request returns status 1 and the output words
"magic, sequence, 1, side, start_limb, limb_count", then zeros.
The acknowledgement begins with
"magic, 1, sequence, side, start_limb, limb_count", has a zero-filled 128-byte
header and the requested limb bytes in the second 128 bytes.

Completion returns status 0 and
"magic, sequence, relation, predicate_result", then zeros. Relations are LT 0,
EQ 1, GT 2, and UNORDERED 3. Signed zero, infinities and unordered NaNs are
decided by HIA from their bit patterns.

## Integer arithmetic

The original HIAINT01 wire is retained. Initial descriptor framing and input
window acknowledgements match the numeric protocol above. The integer ABI data
declares the operation numbers and descriptor range. The supported operations
are addition, subtraction, negation and inversion. Boolean and binary64
descriptors are refused by this integer owner.

Status 1 requests a 32-limb-or-smaller input window. Status 2 emits a result
window: the first 128 bytes contain
"magic, sequence, 2, start_limb, limb_count", then zeros, and the second 128 bytes
contain the emitted limbs with a zero-filled unused tail. The caller acknowledges
that emission with "magic, 2, sequence, start_limb, limb_count", then zeros.
HIA determines carry, borrow, result sign, signed canonical byte length, and
every following window.

Completion returns status 0 with
"magic, sequence, 0, operation, canonical_byte_length, emitted_limb_count, negative, emitted_byte_count",
then zeros. Consumers use the canonical byte extent and sign reported by HIA;
they must not infer a semantic value from padding limbs.

The original addressable integer descriptor limit is retained:
4611686018427387902 limbs is the maximum accepted logical count. The fixture
checks admission of its first bounded window and refusal of the next count;
it does not claim to materialize that theoretical value.

## Sequence and ownership effects

The new HIAUNP02 wire uses native profile 1. It explicitly refuses the retired
HIAUNP01 magic and interpreter profiles 31214 and 31404. The initial frame is

    magic, 0, 0, arity, 1, 1, 2, 3, zero[8]

Arity remains 1 through 4. The three kind tags identify tuple 1, list 2, and
mapping 3; they are small protocol values, not type addresses. The workspace
holds the decision state, while abstract cells identify the caller's native
values: source 1, iterator 2, elements 3 through 6, excess element 7,
result 8, and error 9.

An effect returns status 1 with a 128-byte header:

    magic, sequence, opcode, destination_cell, a, b, c, zero[9]

The remaining 128 bytes are either zero or the HIA-selected diagnostic template.
The opcode table is the complete map in hia_core_unpack_abi.json: iterator,
next, error-kind query, value-kind query, iterator/sequence capability queries,
kind name, diagnostic creation, release, sequence length, tuple allocation,
tuple item transfer, export, terminal raise, and clear error.

A successful primitive effect acknowledgement is

    magic, 1, sequence, opcode, result_word, error_present, zero[10]

Error_present is exactly zero or one. Returned words are bounded protocol
observations or abstract handles. HIA checks the expected sequence and opcode
before advancing. A terminal raise is effect 14 and seals the session without
requiring another acknowledgement.

An abort request is

    magic, 2, sequence, owned_cell_mask, error_present, zero[11]

HIA emits the required cleanup effects and returns abort-complete status 2.
It owns the order of releases, including the surplus element probe, iterator,
and already accepted elements. Normal completion is status 0.

A native application supplies primitives for its own value storage. This API
does not promise Python subclass dispatch, CPython warning behavior, object
layout access, reference-count fields, or a PyObject result. Those were retired
interpreter interoperability features rather than HIA algorithm inputs.

## Reproducible component controls

tools/qualify_hia_core_native_values.py observes the three actual flat native
images directly. It imports only the standard library and performs no Hepta
semantic lowering or Python-object bridging. Literal fixture bytes provide
operand windows and fixed sequence acknowledgements. HIA computes every
numeric result and every sequence transition.

The observer checks 64-byte guards around input, output and workspace, immutable
input bytes, exact output frames, refusal output non-publication, session sealing,
and source/ABI/image immutability. Failure reports retain all completed native
calls and the failing traceback. The suite includes:

- 31, 32, 33, 64 and 65-limb boundaries; carry, borrow, cancellation and negative order.
- Boolean and integer comparison, signed zero, infinities and unordered NaN.
- A logical value above 8 MiB using explicit lazy windows, and original integer
  address-limit admission/refusal.
- Native sequence arities 1 through 4, short and surplus sequences, noniterable
  inputs, iterator failure, result allocation failure, cleanup and abort.
- Retired magic/profile rejection, bad type, width, sequence, opcode and error
  flags, reserved-word mutations, and insufficient input/output/workspace sizes.

Run against images built from the exact current sources:

    python -I -B tools/qualify_hia_core_native_values.py \
      --source SOURCE --image-dir IMAGES --output NEW_EVIDENCE_DIRECTORY

The Python process is a test observer. It is not included in the native source
authority or used as a production effect provider. A passing result remains
component evidence until the same source completes the original native
cold, release, install and rebuild gates.
