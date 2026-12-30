# HIA emits the ARM64 startup and register observer object

[The HIA source](start.hepta) produces the complete 1,416-byte AArch64
`start.o` used by the native compiler. The SHA-256 is
`e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b`,
matching the [historical preparation](../hia_a64_static/prepared.json).
The x86-64 and ARM64 builds produced identical bytes. The ARM64 product
also matched a separately assembled copy byte for byte.

The startup-only path has no input object, assembly file or Clang command.
It uses the existing HIA cold compiler's own freestanding caller to boot
the first ARM64 emitter. The optional link pass still requires a separate
C runtime for input, output, process checks, memory and timing.

## What runs

1. The HIA-written cold compiler builds the emitter on Linux x86-64 and
   again under AArch64 QEMU. The driver compares the verified Core, SSA
   packet, AArch64 instructions, relocatable object and complete executable
   against the repository's independent reference implementations before
   invoking that executable.
2. The ARM64 emitter produces `start.o`. A separate HIA x86-64 build and
   [Core evaluator](../hia_a64_native/evaluate.py) give the same result.
   The optional output file contains the bytes returned by ARM64.
3. In the link pass the HIA native compiler combines this object with the
   C runtime and original [native.hepta](../hia_a64_native/native.hepta).
   Its 327,680-byte static executable matches the historical SHA-256
   `cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f`.
   Under QEMU the resulting compiler reproduces itself, then compiles
   `start.hepta` with the generated startup. The independently checked
   65,536-byte ELF runs with its own generated caller and reproduces
   the original 1,416-byte object.

[generate.py](generate.py) uses the same typed authoring Builder as the
earlier HIA ARM64 tools. It regenerates the checked assembly before each
replay. HIA computes register and immediate fields, emits 6 entry and 84
observer instructions, and records the five relocation offsets at emission
time. It builds the symbols, strings and nine ELF section headers. The
strings and ISA opcode constants are supplied by the authoring source.
The ABI follows [the original observer](../../tools/android_arm64_scalar_observer.S).

## Inputs and controls

The emitter accepts `HIA64ST1` followed by one little-endian u64. The
ordinary value `0x2468` selects the existing register sentinels. The
diagnostic value `0x2469` changes precisely one byte in each of eleven
MOVK instructions for registers x19 through x29. This second object is
checked as data only and never linked or executed. The emitter targets
this specific entry protocol and symbol set.

The nine ARM64 cases cover the standard object, an exact 1,416-byte output
and 120-byte scratch fit, the alternate sentinel, four malformed requests
and both one-byte-short buffers. All six refusals leave the observer's
output unchanged. The [startup receipt](startup.json) and
[full link receipt](results.json) record the request and output digests,
return codes and loaded code before and after each batch.

## Reproduce

Use Linux x86-64, a trusted checkout of Hepta revision
`13127fddfeb53bae9c595f2df8f5b1cc92237fd9` with its Python dependencies,
the [prior cross-build output](../hia_a64_x86_replay/README.md) from
`--cross`, and the [pinned QEMU user-mode binary](../hia_a64_x86_replay/COLD_QEMU.md).
Run in this directory. Choose an existing writable scratch parent outside
the input trees on a filesystem permitting execution.

```sh
python3 -IB replay.py --root "$root" --products "$products" --qemu "$qemu" \
  --scratch "$scratch" --output "$scratch/start.o"
```

The output argument is optional and only creates a new file. To include
linking and rebuild only the remaining C support, use the pinned Debian
[LLVM library directory](../hia_a64_support_replay/README.md).

```sh
python3 -IB replay.py --root "$root" --products "$products" --qemu "$qemu" \
  --scratch "$scratch" --llvm-lib "$llvm_lib"
```

Alternatively, `--runtime "$runtime_o"` accepts the unmodified 7,728-byte
Debian runtime object, SHA-256
`d33bfe13950185e7dfbdb751b5c3e7f670ed99e5bb4a470ed34231df711040ce`.
Both full-link paths produced the same report. No metadata reconstruction
is needed.

The driver pins commands, uses temporary private directories, and limits
each process to 20 seconds. This is a narrow bootstrapping experiment
under QEMU Linux user mode. It adds no physical Android measurement, new
language syntax, production compiler default, or universal ABI guarantee.
