# Checked range copies in a separate ARM64 assembler

[copy.hepta](copy.hepta) extends the private [ARM64 assembler](../hia_a64_assembler/README.md)
with `buffer.copy_range(destination, source, dst_offset, src_offset, count)`.
Three successive ARM64 self-builds match the 327,680-byte seed product.
The original compiler, default CLI, platform ABI and deployment settings are unchanged.
This is a Linux/QEMU experiment. No physical device ran this candidate.

## Reproduce

Use a Linux x86-64 checkout, Python 3.12, qemu-aarch64 and z3-solver for the proof.
Start with the prior assembler's `stage3` from its documented rebuild.
Choose a new output directory outside the checkout.

```sh
A=experiments/hia_a64_copy
OUT=$(mktemp -d)/build
Q=$(command -v qemu-aarch64)
python3.12 -IB "$A/test_copy.py" -v
python3.12 -IB "$A/qualify_copy.py" . "$PRIOR_STAGE3" "$Q" "$OUT"
python3.12 -IB "$A/check_inventory.py" . "$OUT/stage3" "$Q" > "$OUT/recheck.json"
python3.12 -IB "$A/checked_copy.py" "$OUT/stage3" --qemu "$Q" < "$A/window.hepta" > "$OUT/window.checked"
cmp "$OUT/window" "$OUT/window.checked"
python3.12 -IB "$A/prove_copy.py" "$OUT/window.checked" > "$OUT/proof.json"
```

The recorded [60 calls](observation.json) include both optional cross-checks.
Append `--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
to the qualify command to repeat them. The Linux x86-64 seed and the
[ARM64-to-x86-64 seed](../hia_assembler_android/README.md) under QEMU
emit the same 339,669-byte x86-64-to-ARM64 tool. That tool reproduces the
ARM64 candidate. The two x86-64 sample programs are compared by digest only.
The ARM64 identity and window samples run after full-byte comparison.

## Admission and behavior

Use [checked_copy.py](checked_copy.py) to emit ELF from a new source. It requires
verified Core, an explicit `selfhost_exec` module, a pinned assembler and an
exact match against the host encoder. It writes no product on disagreement.
The HIA reader alone still assumes prior verification of the program and loans.
The private tag 34 never enters the public packet format.

The arity-only draft accepted the same variable as both buffers. The harness
reproduces that admission and discards the invalid product. The revised reader
retains local kinds during parsing in a temporary 2,240-slot table beyond the
packet's 858,112-byte limit. It distinguishes readbuf, mutbuf, usize and u64.
It rejects all ten malformed cases. The compiler checks unsigned offsets and
then each remaining capacity before copying. Zero-length copies at either end
are legal. It uses disjoint buffers and one byte per iteration.

The [identity filter](identity.hepta) copies up to 1 MiB. The
[window filter](window.hepta) accepts three little-endian u64 fields followed
by data. Offsets include the 24-byte header. It copies into a full 1 MiB
destination initialized to 0xa5. The tests compare the whole output including
all untouched bytes. Eighteen bounds errors, including four truncated headers,
exit 86 without output. Oversized filter input exits 3.

## Pinned inventory

The [512 paths](inputs.txt) and Git blob identities match the prior
[mixed-case corpus](../hia_a64_assembler/mixed-case.json). The replay covers
456 assembly files and records 56 JSON files separately. It sends each
original source to the native candidate once and executes no corpus product.

| Assembly inputs | Direct exact ELF | Exact after host renaming | Outside profile |
|---|---:|---:|---:|
| All 456 | 379 | 30 | 47 |
| Explicit selfhost_exec subset of 85 | 66 | 9 | 10 |

All 77 original refusals returned 2 with empty output. For 30, the host
renamed variables, functions and blocks, checked the inverse against the
original canonical Core, then compared the complete ELF. The [record](recheck.json)
preserves the 370 original direct products and 23 earlier renamed products.
The gains are 9 direct and 7 renamed. Only the explicit executable subset
qualifies for the checked CLI. Other modules are encoder comparisons.

## Final machine instructions

[prove_copy.py](prove_copy.py) locks the window ELF and decodes 39 AArch64
words at file offsets 0x21c4 through 0x225c. Given the seven indicated stack
slots, valid mappings and single-threaded execution, it checks the four
early exits against independent 65-bit bounds sums for every unsigned 64-bit
offset and count, a source length of 0 through 1 MiB, and 1 MiB of destination.
The loop induction checks single-byte accesses, all untouched memory, the
copied prefix and a strictly decreasing count. All 13 domains are satisfiable
and the negated claims are unsatisfiable. The model assumes Linux
`exit_group(86)` never returns.

Changing B.LS to B.LO at 0x222c makes the model reject a legal empty copy
at both endpoints. The [counterexample](proof.json) is symbolic. The mutated
image is never executed. The proof covers the indicated interval only and
assumes its input frame. It leaves the remaining instructions, compiler,
Linux kernel and hardware outside the proof.
