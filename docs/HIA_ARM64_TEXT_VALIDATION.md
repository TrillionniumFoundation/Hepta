# Independent A64 scalar text model

## Status and purpose

This candidate is a standalone, source-only translation-validation component.
It is not connected to Agent verification, admission, a worker, a loader or any
execution path. Existing ARM lowering receipts remain **unsupported**.
Its successful result is named **matched_under_explicit_model**. It is not an
Agent proof receipt, execution permission, object proof or universal safety claim.

The input is immutable primitive-v8 Core JSON and an independently supplied
immutable little-endian A64 instruction sequence. The checker never calls an
encoder, producer, assembler, linker, solver, simulator or native target. It
does not compare the supplied text with freshly emitted expected bytes.

The baseline is public ad7051094afa2d37b97644b119ca4fe188da821a, tree
33a3509eb52dab0633987852279bece74f1a7420 (private source checkpoint
55728b8a96fcbbe5abe48998e020afcf5ddc906f). No code from later main branches is used.

## Explicit accepted scope

Core has one function, one entry block, at most six scalar parameters, one scalar
return and at most 64 operations. Types are u8, u32 and u64. Operations are const,
int.add.wrap, int.sub.wrap, int.mul.wrap and bit.xor. Names, fields, arities,
constant ranges, SSA definitions/uses, entry parameters and return types are
checked independently. Duplicate JSON keys, booleans as integers, floating
numbers, effects, resource values, calls, branches, composite schemas and
unknown fields or operations are rejected.

Text is nonempty, at most 4,096 bytes and a whole number of four-byte words.
The closed instruction classes are:

| Class | Decoded constraints | Model effect |
| --- | --- | --- |
| STP/LDP | Exact FP/LR pair with SP pre-decrement/post-increment by 16 | Save/restore protected frame record |
| ADD immediate | Exact FP=SP and SP=FP forms | Establish/restore frame |
| SUB immediate | 64-bit, unshifted; SP allocation or X16=FP-slot | Private frame and address token |
| ORR move | Xd=XZR OR Xm, LSL 0 | Integer copy, including explicit zero source |
| MOVZ/MOVK | 64-bit move-wide lanes | Zero/replace 16-bit constant lanes |
| UBFM | Only 64-bit LSL and LSR aliases, N=1 | Finite 64-bit shifts |
| ADDS/SUBS | 64-bit register forms, LSL 0 | Addition/subtraction modulo 2^64; flags unused |
| MADD/MUL | 64-bit form with Ra=XZR | Multiplication modulo 2^64 |
| EOR | 64-bit form, N=0, LSL 0 | Bitwise exclusive-or |
| LDR/STR | 64-bit unsigned-offset form, X16 base, offset zero | Read/write one checked private slot |
| RET | Exact RET X30, sole final return | Return with restored LR |

All body destinations are limited to X0..X5, X9, X10 and X16.
X18, X19..X28 and FP/SIMD registers cannot be modified. FP/LR changes only occur
in the closed first/last frame instructions. Register 31 means zero only in
the admitted data-processing classes and SP only in the exact frame forms.
Unknown encodings, reserved variants, branches, calls, flag consumers and
instructions after the final return are rejected.

The local frame is 16-byte aligned, between 16 and 560 bytes. Eight-byte slots
are restricted to [FP-frame, FP-8]. The saved frame record at [FP,FP+15] is
inaccessible to body memory instructions. Address tokens cannot be created by
integer operations or stored as scalar data. A load requires a prior store
to that exact slot. No unbounded pointer or memory model is admitted.

## Equivalence method

Core and decoded instructions build a common hash-consed, finite-width term
DAG. All incoming argument registers start as arbitrary 64-bit variables.
A Core parameter of width w denotes the low w bits of its corresponding
register. This does not assume that unspecified incoming high bits are zero.

For every unsigned width w <= 64, reduction modulo 2^w commutes with addition,
subtraction, multiplication and bitwise exclusive-or. Constant evaluation is
also reduced to the node width. These identities allow the checker to project
a 64-bit machine operation onto the corresponding Core operation.

The actual two-instruction narrow normalization is interpreted as:

    ((x << k) modulo 2^64) >> k = zero_extend(low_(64-k)(x))

The intermediate left shift is truncated to 64 bits. It is not an unbounded
integer shift that cancels with the following right shift. U8 uses k=56 and
u32 uses k=32.

Success requires exact term-node identity between the final full X0 word and
the zero-extended Core result. SHA256 binds observations but never decides
semantic equality. Terms are bounded to 8,192 nodes and depth 128; shared uses
remain shared. This is a sufficient, incomplete check: nonmatching equivalent
expressions can be refused. Refusal does not claim a counterexample.

The tests include a shorter, semantically equivalent schedule that the producer
does not emit. That control distinguishes translation validation from
re-emission equality. The fresh-Agent function uses its original 637-byte Core
and hand-transcribed 43 instruction words with the previously observed text
digest. These are byte data only; no executable mapping or target call occurs.

## Trusted assumptions and missing boundaries

The Python parser, decoder, abstract machine and rewrite implementation are
trusted code. Their mathematical model is explicit but has not been proved in
Lean, Coq or Sail, nor validated by an SMT solver. Unit tests and independent
source review are implementation evidence, not a proof of the checker itself.

A valid ordinary integer ABI call is assumed, including a valid caller FP/LR,
16-byte aligned entry SP, and an available readable/writable private stack
interval covering the frame record and local frame without address wrap.
The stack interval is disjoint from the instruction bytes. Concurrent mutation,
asynchronous signals, architectural faults, memory tagging and arm64e pointer
authentication are outside this model. The ordinary ABI permits changes to the
admitted caller-saved registers and NZCV.

The checker does not parse ELF or Mach-O, verify symbols, relocations, object
format, minimum OS version, linker behavior, page permissions, loaded text or
instruction-cache state. It does not bind an installation, request, journal,
lease or successful proof witness. All related authority flags remain false.

Before an object-level ARM lowering proof can be considered, a separate
independent container binder must bind exact object/text bytes, the selected
target/profile, the sole export at the reviewed entry, and zero imports and
relocations, with complete bounds/overlap rejection. Final-image and
proof-to-execution binding are later independent requirements. None may be
inferred from this text checker or from historical ARM hardware tests.

## Independent ISA and ABI references

The semantic basis is Arm Instruction Set Reference Guide
**100076_0100_00_en, Version 1.0, 25 October 2018**, especially D2.11 ADDS,
D2.79 EOR, D2.106 MOVK, D2.108 MOVZ, D2.113 MUL, D2.167 SUBS and D2.180 UBFM:
https://documentation-service.arm.com/static/6245c734b059dc5ff9a8bdab

Independent encoding/semantic review uses the REMS/Arm Sail **Armv9.4-A**
model at commit **329d5009fe33afcf6fa2cda0e52c1c1ed3d8a1d8**, specifically
arm-v9.4-a/src/instrs64.sail (blob
4a4aea22cafdd82a2ad5e413192b787ccb5288f2). The relevant reviewed ranges are
bitfield execute/decode around lines 2913–3085 and pair memory execute/decode
around lines 31505–32307. The model is referenced, not executed or copied:
https://github.com/rems-project/sail-arm/blob/329d5009fe33afcf6fa2cda0e52c1c1ed3d8a1d8/arm-v9.4-a/src/instrs64.sail

ABI references:
https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst
https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms

The Arm 2025-09 online encoding pages were located but returned no readable
body through the available browser. They are not represented as fully read.
