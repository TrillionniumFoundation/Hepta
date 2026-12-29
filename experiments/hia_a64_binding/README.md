# Preserving constant-only void bindings in an ARM64 image

[binding.hepta](binding.hepta) is a separate HIA variant of the
[native name reader](../hia_a64_named/README.md). Six existing packers end
in a private `adapter_binding() -> () effects()` function. Removing that
function would lose their materialized constants. This candidate reads
the declaration and `ret()` directly and emits the complete frame, local
stores and void return. The reader reserves this form for the final
function. It must have no arguments or effects, a single parameter-free
block, up to 64 u64 constants and no callers. The original three-buffer
entry and public ABI are unchanged.

The assembler reads return arity from each immutable function descriptor.
This keeps the HIA implementation within the previous x86-64 bridge's limit
of 16 block parameters. Neither backend raises that limit.

## Checks

The [independent encoder](binding_source.py) verifies Core and constructs the
function body separately from the preceding code. The
[readback check](unpack_binding.py) decodes the final ELF bytes, including
its frame, MOVZ and MOVK instructions, stores and bare epilogue. It recovers
all 65 words from the six programs and compares them with the original
HIA constants. This tests retention. It does not authenticate the words
or prove a broader capability or ownership policy.

A single bit edit to the second constant of [keep.hepta](keep.hepta)
changes one bit at file offset 8464. Both resulting echo programs return
the exact input, including empty and 1 MiB samples. The
[qualification](observation.json) covers 44 calls including twelve
negative programs and the 0, 64 and 65 constant boundaries. G0 and three
successive ARM64 self-builds all produce the same 458,752-byte executable.
The Linux x86-64 and emulated ARM64-to-x86-64 tools produce the same
461,859-byte cross assembler. It reconstructs both the compiler and sample.

The [pinned corpus](inventory.json) retains the prior 426 products and
adds six direct matches. All 456 original assembly byte streams reached
the native reader without host rewriting. There were 432 complete ELF
matches and 24 refusals with status 2 and no output. The 56 JSON inputs
are separate. All 85 explicit `selfhost_exec` inputs still pass the
checked API. The six packers are encoder tests. None of the inventory
products were executed. This candidate ran under QEMU on Linux, using
the named predecessor as seed. It has no physical Android qualification.

## Replay

Use Python 3.12 on Linux x86-64, a trusted qemu-aarch64, the named
assembler's stage3 and a fresh external output directory.

```sh
A=experiments/hia_a64_binding
Q=$(command -v qemu-aarch64)
OUT=$(mktemp -d)/build
python3.12 -IB "$A/test_internal_binding.py" -v
python3.12 -IB "$A/qualify_binding.py" "$NAMED_STAGE3" "$Q" "$OUT"
python3.12 -IB "$A/checked_binding.py" "$OUT/stage3" --qemu "$Q" < "$A/keep.hepta" > "$OUT/checked"
cmp "$OUT/sample" "$OUT/checked"
python3.12 -IB "$A/binding_inventory.py" . "$OUT/stage3" "$Q" > "$OUT/inventory.json"
```

For the recorded cross checks, append
`--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
to the qualify command. The [checked API](checked_binding.py) requires
explicit executable intent, host Core admission and full ELF comparison.
The standalone program assumes prior validation.
