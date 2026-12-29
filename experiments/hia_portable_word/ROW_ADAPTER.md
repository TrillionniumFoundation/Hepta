# HIA specialization of scalar sources into row programs

[The preceding experiment](DUAL_ROWS.md) generated row sources on the host.
Here the [HIA parser](word_input.hepta) supplies actual HIAWRD01 bytes to
[the new HIA adapter](word_adapter.hepta). The adapter writes a complete
human-readable v2 program. The two HIA compilers then build that program
for Linux x86-64 and Linux AArch64. The host still selects the fixed inputs,
runs each tool, compares results and checks proofs.

## Reproduction

Use the pinned source tree, tools and clean test environment of
[DUAL_ROWS.md](DUAL_ROWS.md). Use the completed [cold text
bootstrap](COLD_WORD.md) directory as NEW.

```sh
python3 -IB "$WORD/run_adapter.py" --hepta "$ROOT" --text-only "$NEW" >adapter.json
```

The [driver](run_adapter.py) rechecks the entire retained manifest,
builds a fresh cross compiler and both versions of the adapter, and runs
the two parser and adapter pairs. The x86-64 programs run on Linux
x86-64. The AArch64 programs use QEMU 10.2.1 Linux user mode. Only the
HIA response advances as the actual source. The earlier host adapter
reconstructs a candidate for byte comparison after both responses agree.

## Source contract

The adapter accepts **bare HIAWRD01** with exactly 1, 3 or 6 homogeneous
unsigned parameters of 8, 32 or 64 bits, 1 to 64 straight-line operations,
and a non-Boolean return. The input length must equal 32 bytes plus 48
bytes per parameter or operation. A valid request for an object container
is outside this profile. The output buffer requires at least 32,768 bytes,
and scratch requires at least 4,096. On success, the returned u32 is the
source byte count. Refusal gives 4294967295 through the three-buffer ABI,
or exit status 2 with empty output through native selfhost_exec.

* Functions f1 through f8 are byte-identical to the corresponding
  [A64 emitter](native_a64.hepta) helpers. They check graph order,
  operand widths, unsigned bounds, checked casts and constant divisors
  or shift counts before the first output write. The driver enforces
  this source identity.
* Function f9 emits the common f0 batch caller from
  [word_rows.hepta](word_rows.hepta), specializing the stride and range.
  The numeric words in f9 are little-endian ASCII text fragments.
  Neighboring comments show their source lines. There are no caller
  machine bytes or 43 precomputed programs in the adapter.
* Functions f10 through f16 print decimal constants and SSA identifiers,
  issue typed instructions, resolve the original operand positions, and
  implement the explicit arithmetic changes described in DUAL_ROWS.md.
  The output shape has a conservative size bound. There are fewer than
  32 parameter setup lines and at most four lines per operation.
  Each emitted scalar statement uses at most 64 bytes with these
  widths and SSA numbers.
  Even 300 such lines and 2,200 fixed bytes fit the required output,
  including the final overlapping eight-byte store.

## What to compare

[The existing 43 source commitments](rows_expected.json) predate this
adapter. Every HIA-generated source must match the corresponding entry.
For each case, concatenate the lowercase hexadecimal SHA-256 digests of
original v2 source, bare packet and adapted v2 source, then append LF.
The concatenation of these 43 lines has SHA-256
`ce12a531f2a7e6c1e90044c293bc8a7ddf739b9d3ab002ddbf8fc4fca96e87c4`.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| Adapter HIA source | 51,486 | `36058ecdf23431ca5967819314751f84a94f00f19d947fefefb25b82792f032a` |
| Native x86-64 ELF | 70,520 | `2d2b429ce60bd9ea025ca9225196fe3a32da081bee61d1b38942c5bebd37389b` |
| AArch64 ELF | 131,072 | `b317ee4d5acedca67968b7677764809ee0bd3d595f83cc48830ff4d678e50faf` |

The negative controls cover 67 parser refusals, 265 rejected packet
fixtures and six well-formed requests with invalid scalar semantics.
The driver removes the two-byte mode prefixes from those six inputs
before parsing. A container-mode refusal therefore cannot pass for a
semantic refusal. It separately tests a valid packaged request and a
mixed-width parameter list. AArch64 additionally exercises two short
loans and a valid / invalid / valid sequence. For the adapter refusal
batches the guest's observed output region must remain unchanged.

Before the driver compiles the actual products it repeats all 43 scalar
equivalence checks and three arithmetic bounds checks, and demands the
32640 distinguishing witness. The separate 330 native processes and
373 emulated arithmetic calls repeat the earlier verification with the
same expected hashes. These observations cover only the fixed verified
population. They do not establish universal adapter correctness, whole
executable safety, or qualification of a phone, an installed runtime or
any OS outside the tested Linux environment.
