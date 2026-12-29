# Native HIA names on ARM64

[named.hepta](named.hepta) extends the [bulk assembler](../hia_a64_bulk_assembler/README.md)
with a reader for ordinary function, block and SSA names. The program consumes
the original v1 or v2 HIA bytes. It emits a static AArch64 ELF and reproduces
its own 458,752-byte executable over three generations. The named build
remains a separate, opt-in experiment.

## Parsing and verification

The reader first tries the original numbered form. It falls back to name
resolution when that form is unavailable. A sparse numeric block ID such
as b50000 is recognized before the compiler reclaims the source buffer.
The fallback indexes function and block declarations so forward calls
and branches work. A function's local variables receive dense IDs in
declaration order. The original text supplies the spelling for every
comparison, even when two names select the same table bucket. Indices
are local to each namespace. Block and variable tables reset per function.

The [checked entry](checked_named.py) passes original bytes to the native tool.
Python validates Core and compares every product with a separately encoded
reference. For named input the comparison path uses a host renaming with
an inverse Core check. It never feeds that rewrite to the assembler.
The standalone reader still requires prior Core validation, including
effects and ownership. The same three-buffer ABI and 1 MiB limit apply.

## Reproduce on Linux

Use Python 3.12, qemu-aarch64 and the preceding bulk experiment's
`stage3`. Select a new output directory outside the checkout.

```sh
A=experiments/hia_a64_named
Q=$(command -v qemu-aarch64)
OUT=$(mktemp -d)/build
python3.12 -IB "$A/test_named_assembler.py" -v
python3.12 -IB "$A/qualify_named.py" "$BULK_STAGE3" "$Q" "$OUT"
python3.12 -IB "$A/checked_named.py" "$OUT/stage3" --qemu "$Q" < experiments/hia_assembler_android/toggle.hepta > "$OUT/toggle.checked"
cmp "$OUT/toggle" "$OUT/toggle.checked"
python3.12 -IB "$A/named_inventory.py" . "$OUT/stage3" "$Q" > "$OUT/inventory.json"
```

To reproduce the two optional cross-checks in the [42 calls](observation.json),
append `--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
to the qualify command. The two tools emit the same 442,344-byte x86-64-to-ARM64
assembler. It rebuilds the ARM64 tool and the toggle program. The native
toggle product matches the earlier [checked ELF](../hia_a64_assembler/toggle-proof.json).
Ten calls check XOR and inversion up to 1 MiB. The limits are 128 bytes per
identifier, 192 functions, 256 blocks per function and 2,240 SSA definitions
per function. Each limit succeeds and each limit plus one fails. Thirteen
negative controls include duplicates, invalid characters and unknown names.

## Pinned inventory

The [QEMU replay](inventory.json) tracks the same 512 inputs as the previous
experiment. The 56 JSON files are separate. All 456 original assembly sources
reach the ARM64 tool. Of those, 426 match the reference and 30 return status
2 with no output. The gains are the 33 formerly host-renamed sources. The
original 393 products are unchanged. The 85 explicit `selfhost_exec` programs
all pass the checked API, including the 11 that previously needed host
renaming. These counts do not describe later repository additions.

Other modules are encoder trials only. The inventory runs no corpus product.
It does not qualify installation, signing or a public production ABI.

The [separate Android trial](USB.md) binds 24 physical calls to the QEMU control.
