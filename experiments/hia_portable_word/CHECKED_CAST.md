# Guarded unsigned casts in an isolated AArch64 HIA compiler

The original HIA compiler accepts a wrapping cast in the numbered
v9 fixtures and refuses the same source with the checked spelling.
The [HIA source delta](checked_cast.diff) adds checked unsigned casts
to the local compiler used in [REVERSE_COLD.md](REVERSE_COLD.md).
The [test](checked_cast.py) applies the same five source edits to
private copies in memory and checks their exact digests. Neither
retained compiler source changes on disk.

## Reproduce

Use the clean ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`,
WORD for this directory and REV for the output of reverse_cold.sh.
Use the isolated Linux x86-64 Python environment with Z3 4.15.4 and
QEMU AArch64 Linux user mode 10.2.1. Leave Hepta tool-selection
variables unset. Do not apply the diff to the checkout.

```sh
python3 -IB "$WORD/checked_cast.py" --hepta "$ROOT" --reverse "$REV" --corpus >checked_cast.json
cmp checked_cast.json "$WORD/checked_cast.json"
```

Omitting `--corpus` skips the longer 62-source compatibility check.
The driver verifies both edited compiler units and the eight numbered
sample sources with the existing Hepta Core verifier before executing
the private tool images. It checks the independent
[byte predictions](checked_cast_pins.json) and the [recorded
result](checked_cast.json). AArch64 execution here is emulated.

## Source and ABI changes

| HIA function | Change |
| --- | --- |
| f0 | Require the private HIA64CK1 request envelope instead of HIA64CF1 |
| f12 | Preserve the existing wrap token and parse checked as a separate cast tag |
| f22 | Extend the internal operation ceiling from 33 to 34 |
| f23 | Admit tag 34 only for one operand, zero immediate and result width 8, 32 or 64 |
| f39 | Emit an unsigned range guard before the existing narrowing instruction |

These changes operate on preverified unsigned sources. The parser is
still a restricted reader. Mode 1 returns a private SSA observation.
It does not replace Core verification or full code generation. The
packet uses tag 34 for a checked cast and tag 7 for wrap. There is no
new production object format or public interface.

The x86-64 reverse compiler is 287,987 bytes with SHA-256
`f4514581612425df34cfdbbbdfa4f01e871ecf8c0bfa121b01f631c438e17ae7`.
The AArch64 compiler is 327,680 bytes with SHA-256
`3121fe42064e4297c4aaf12f3e7c0b3f5c181965b1a7628917c6d1b7e2959c31`.
The original x86-64 and AArch64 compilers, the derived x86-64
compiler and two generations of AArch64 self-assembly all reproduce
the latter image. Its HIA text occupies 274,832 bytes.

## What is checked

Each compiler host produces 32 products from four wrap and checked
pairs in four modes. The source and product trace is
`a17ad6b024a3c9ab0952a0f8adda18e30e21e0bcc8276bd187fceee27c27130b`.
The optional corpus check requires all 248 ordinary products from
each host to match the earlier [role program](REVERSE_CORPUS.md)
digests. The older request framing remains in its own control run.

| Input | Wrap returns | Checked returns | Checked exits with status 86 |
| --- | ---: | ---: | ---: |
| u64 to u8 | 262 | 256 | 6 |
| u64 to u32 | 14 | 10 | 4 |
| u32 to u64 after a wrapping load conversion | 6 | 6 | 0 |
| gray8 batch, final u32 to u8 | 769 | 769 | 0 |

Two additional fresh processes check the largest legal value after
the narrowing failures. Each guard exit must have exactly the first
text readback and no result body. For the ordinary cases both text
readbacks and all returned bytes are compared. Each original compiler
also rejects all 16 checked requests and the new envelope. Each
derived compiler rejects the old envelope, an unknown mode, a malformed
attribute, a Boolean target and two wrong arities.

For narrowing, the actual machine body must be identical to the wrap
body with a single 24-byte insertion. The checker decodes the logical
right shift, checks the zero comparison, the branch over the original
status-86 exit sequence and the exact following u8 or u32 instruction.
Given those instruction semantics, Z3 proves that success is equivalent
to fitting the destination and that no accepted value loses bits.
Moving the shift by one must yield a counterexample. The 64-bit case
checks unchanged machine bytes and unsigned widening. The separate
gray8 bound checks that adding 32640 after clamping cannot overflow
u32 and that the quotient fits u8.

These local proofs assume the incoming value in X9, the existing
unsigned register convention and the stated instruction semantics.
They do not establish correctness of the whole assembler, a general
machine model or unverified input. The 62-source check builds files
only. It performs no device or service operations.
