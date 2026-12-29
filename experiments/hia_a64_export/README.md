# Direct AArch64 scalar object emission from HIA

[export.hepta](export.hepta) is an experimental ARM64 assembler that can
emit an ELF64 relocatable object from a single explicit scalar export.
It runs the existing HIA v2 expander, resolves names, checks the small
scalar grammar, emits A64 words and builds the symbol and section tables
in one process. Its object path needs no external assembler, compiler,
linker or Python process. The previous [executable
profile](../hia_a64_binding/README.md) stays available on the same
experimental binary. The public CLI, ABI and previous binaries are unchanged.

The object path requires a primitive Core v8 program, one named export,
one function, one matching block, no effects, up to six unsigned scalar
parameters and one scalar result. The supported types are u8, u32 and
u64. Up to 64 operations can use constants, wrapping add, subtract and
multiply, or bitwise AND, OR and XOR. Names are limited to 128 ASCII
identifier bytes. Entry and runtime symbols such as main and _start are
reserved. The assembler emits no relocations or imports. It reuses the
repository's [HIA instruction helpers](../../tools/generate_hia_arm64_encoding.py)
and [HIA ELF layout](../../tools/generate_hia_arm64_object_container.py).
The bit operations are private to this experiment.

The raw native tool assumes validated input and a limited lexical form.
Use [checked_export.py](checked_export.py) for explicit mode selection,
host Core verification, pinned binary selection and comparison of the
entire object against the independent encoder. Its default requires
exports. The --executable option instead requires a selfhost_exec module
without exports. The helper reads the original byte stream in both cases.

## Results

The [inventory](inventory.json) replays all 456 original assembly inputs
without host rewriting. All 432 earlier executable encoding matches are
byte-identical, including 85 explicit executable inputs. Five other
files now produce relocatable objects. The remaining 19 are refused with
status 2 and empty stdout. The 56 JSON inputs are tracked separately.
No inventory product is run during this broad sweep.

The [targeted trial](observation.json) executes only the five pinned
scalar programs after linking with [trial.c](trial.c). Clang 19 compiles
this freestanding caller, and LLD 19 links a static Linux executable.
[read_export.py](read_export.py) locates the final symbol, checks that its
section and RX segment agree and compares its exact bytes with the bound
object. QEMU executes the result and returns one byte for every input.

| Input | Symbol | Object bytes | Exhaustive cases | Expected unsigned byte |
| --- | --- | ---: | ---: | --- |
| baseline | affine | 872 | 256 | 3x + 1 |
| candidate | affine | 872 | 256 | 3x + 1 |
| negative | affine | 872 | 256 | 3x + 2 |
| adjust | adjust | 856 | 256 | (x XOR 255) + 3 |
| sum | combine | 800 | 65,536 | x + y |

All 66,560 results matched. The negative affine program disagrees with
the candidate on every input. The separate symbolic check finds a
counterexample at x = 0, with expected 1 and actual 2.

The existing scalar object validator passed five obligations on each of
four objects. It reports unsupported for adjust because of XOR. The
independent experiment decodes all 213 instructions across the five
**linked functions**, including the bitwise case. Given a valid return
address and a separate, writable, nonwrapping, 16-byte aligned 576-byte
stack, the accepted instruction forms preserve the frame, restore LR
and access only initialized local words or the frame record. Z3 checks
the full 64-bit x0 result against verified Core for all initial argument
registers, including unspecified high bits. Five additional synthetic
objects cover the operation and parameter limits, mixed widths and bit
operations. There are 23 rejected source controls.

This evidence depends on the decoder, Python Core semantics, Z3 and the
modeled integer ABI. It covers the supplied symbol bytes. It does not
prove the compiler, caller, loader, operating system, whole ISA or live
memory mappings. The repository's aarch64-linux-android target label
identifies its closed ELF object layout. These executions used QEMU
Linux. No physical phone, Android app, signing or installation was involved.

## Replay

Use Linux x86-64, Python 3.12 with Z3, trusted QEMU and LLVM 19 tools,
and the preceding binding assembler's stage3. Write outputs to a fresh
directory outside the checkout.

```sh
A=experiments/hia_a64_export
Q=$(command -v qemu-aarch64)
OUT=$(mktemp -d)/build
python3.12 -IB "$A/test_export_object.py" -v
python3.12 -IB "$A/qualify_export.py" "$BINDING_STAGE3" "$Q" \
  "$(command -v clang-19)" "$(command -v ld.lld-19)" "$OUT"
python3.12 -IB "$A/checked_export.py" "$OUT/stage3" --qemu "$Q" \
  < experiments/hia_assembler_android/sum.hepta > "$OUT/checked.o"
cmp "$OUT/sum.o" "$OUT/checked.o"
python3.12 -IB "$A/export_inventory.py" . "$OUT/stage3" "$Q" > "$OUT/inventory.json"
```

For the full 55-call trial, append the optional
`--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
arguments to the qualification command. Both cross assemblers produced
the same 514,047-byte x86-64 to ARM64 compiler. It reproduced the ARM64
assembler and all five objects. The ARM64 seed and three self-builds gave
four identical 524,288-byte executables.
