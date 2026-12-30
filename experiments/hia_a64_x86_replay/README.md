# Linux x86-64 replay of three HIA-written AArch64 compilers

A separate development build of the HIA compiler accepts these three
unchanged v1 files at Hepta revision
`13127fddfeb53bae9c595f2df8f5b1cc92237fd9`. Both earlier x86-64
profiles, `wide3` and `bounded3`, still refuse all three. The new build
reproduces its own 632,827-byte Linux executable from its HIA source.

| Input under experiments | First refusal | Blocks with 17 / 18 parameters | x86-64 flat bytes | x86-64 ELF object bytes |
| --- | --- | ---: | ---: | ---: |
| hia_a64_native/native.hepta | f21, line 2093 | 2 / 3 | 279,185 | 279,768 |
| hia_a64_cold/cold.hepta | f22, line 2174 | 2 / 3 | 284,988 | 285,568 |
| hia_a64_self/compiler.hepta | f1, line 371 | 4 / 0 | 97,834 | 98,416 |

In each case the original bytes enter the HIA compiler directly for flat
output. A second input uses generated v2 entry, constant and call shorthand.
The HIA v2 frontend normalizes that input to v1. The backend alone refuses
v2. The driver checks identical canonical Core across all three spellings,
including the normalized one, and identical products for both routes.
Normalized text differs from the original in indentation. The
`selfhost_elf` output request replaces only the module label via the
existing native selector. The driver checks that exact edit and verifies
that the ELF64 ET_REL `.text` equals the original flat image.

## Reproduce

Use a trusted checkout of the reference revision, its Python dependencies,
and the trusted Linux x86-64 executable seed from the
[wide profile](../hia_wide_direct/README.md). Its SHA-256 is
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Run from this directory. Supply a fresh output path on an executable
filesystem outside both the source tree and this directory.

```sh
python3 -IB replay.py --root "$root" --seed "$seed" --out "$out" --cross --regression
```

The command rebuilds all prerequisite tools from the seed. To additionally
compare existing tools, pass `--tools "$wide_dir"` for a directory containing
`wide3`, `bounded3`, and `selector`, plus `--normalizer "$normalizer"` for
the native v2 frontend. Matching binaries are copied into the private output
directory. Every executable is checked against a pinned digest before use.
The driver compares the JSON reports against the retained files. Generated
HIA source, raw products and executables stay in the chosen directory.

For a separate GNU linker check run the following in the same shell.

```sh
for name in native cold compiler; do
  ld -shared --no-undefined -z noexecstack -o "$out/$name.so" "$out/$name.o" || exit 1
done
```

## Narrow change and boundaries

The diagnostic build instruments the old bounded CLI's four failure returns.
It reports error 15 in phase zero on the seventeenth CFG edge argument.
The original parser rejects argument lists longer than sixteen. Merely
raising that bound would overwrite successor metadata in a block record.

[compiler.py](compiler.py) first reproduces the unmodified wide HIA source
from the repository's authoring code. It then makes the following changes.

* Block parameter descriptors use two 32-bit words for an SSA slot below
  4,096 and a type code at most 16. Eighteen pairs occupy bytes 32–175
  within the same 320-byte record. The successor fields still start at
  byte 288. Argument staging uses 288 bytes below the return area at 512.
* Only non-entry CFG parameters and their incoming values can use slots
  17 and 18. Both positions require `u64` or `bool`. Each SSA definition
  clears its origin. Resource propagation still uses the first sixteen
  positions and the original four-bit owner and parent fields.
* Function signatures, entry blocks, call sites and capability-bearing
  arguments remain capped at sixteen positions. The ordinary wide ABI
  still uses 1 MiB each for input and output and 3 MiB for compiler scratch.
  The separate bounded-recursion tag is unsupported by this build.

Python authors the compiler variant and checks canonical Core and evidence.
HIA performs native normalization and machine-code emission. This procedure
still trusts the seed, source checkout, authoring code and host. It establishes
a reproducible fixed point for one profile, with no general proof of compiler
correctness or claim that the installed compiler has changed.

[replay.json](replay.json) records two unchanged sixteen-slot products,
four newly accepted cases, five valid Core programs outside this profile,
and seven malformed cases. A frontend or backend refusal must exit 2
with empty standard output and error. The optional regression pass checks
the historical ordinary flat and ELF digests in the
[62-source inventory](../hia_wide_direct/native.list).
[regression.json](regression.json) records 59 unchanged flat images
(8,198,962 bytes) and 59 unchanged ELF objects (8,233,120 bytes).
The three bounded-recursion cases failed with and without the special frame.

## Optional cross-target check

The `--cross` pass runs four fixed-digest Linux x86-64 tools. A second HIA
emitter restores the earlier executable wrapper's 1 MiB scratch contract
for these programs by reverting two constants in the wrapper generator.
The compiler running that generator still gets its full 3 MiB. For the
derived `selfhost_exec` requests, the driver compares the entire executable
body after the 542-byte wrapper with the original flat code before use.
Each command rejects an invalid input.

| Source processed by its x86-64 tool | SSA packet | AArch64 text | AArch64 object | AArch64 executable |
| --- | ---: | ---: | ---: | ---: |
| native | 337,656 | 268,384 | 269,064 | Missing support objects |
| cold | 303,952 | 272,408 | 273,088 | 327,680 |
| self/compiler via self/reader | 100,072 | 86,652 | Outside this replay | Outside this replay |

All nine output sizes and SHA-256 digests match the repository's earlier
Android observations for [native](../hia_a64_native/generations.json),
[cold](../hia_a64_cold/generations.json) and
[self](../hia_a64_self/results.json). For native modes 1–3, two 64-byte
zero placeholders satisfy length framing and the tool returns before
linking. The link mode rejects them. Cold mode uses the original input
digests with zero support lengths. No AArch64 output is executed here.
The evidence in [cross.json](cross.json) covers these bounded compiler
inputs on Linux x86-64. It supplies no new physical Android run.

## AArch64 execution follow-up

[Cold compiler replay under QEMU](COLD_QEMU.md) separately runs the
fixed cross-compiled AArch64 executable, checks its three successor
generations and compares every stage to the observed Android digests.
