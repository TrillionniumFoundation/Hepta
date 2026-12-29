# Assemble HIA v2 on an Android ARM64 host

This development experiment produces one static AArch64 Linux executable
for the Android development shell. It consumes raw `hia-asm.v2` or supported
v1 assembly on standard input and writes **x86-64** bytes on standard output.
The output can be a relocatable ELF object, a flat image or a standalone
Linux x86-64 executable according to the existing source declaration.

The fixed executable is 720,896 bytes. Its SHA-256 is
`463470676334f6d15ab87ee3d1ff43b8df4cd690b61ba385589c1eba64cc0f90`.
This experiment does not register a public backend, change the default ABI,
install an app or make the x86-64 output runnable on an ARM device.

## Build path

1. The [cold bootstrap](../hia_a64_cold/README.md) executes checked HIA with
   the Python bootstrap interpreter and validates its 327,680-byte compiler
   against a separate reference. The host runs this compiler under QEMU or
   on a previously authorized physical device.
2. The ARM64 compiler translates the original
   [v2 frontend](../../examples/hia_bootstrap/assembly_v2_frontend.hepta),
   [x86-64 compiler](../../examples/hia_bootstrap/selfhost.hepta) and the new
   [HIA packer](packer.hepta). The frontend and compiler occupy 120,864 and
   582,352 instruction bytes respectively.
3. The native HIA packer consumes two fixed-size instruction bodies preceded
   by their two little-endian 64-bit sizes. HIA encodes the startup routine,
   fixes its branches, and writes the ELF header and code. The
   [authoring and comparison code](caller.py) regenerates the packer and
   checks the complete image before execution. Python orchestrates the build
   and checks the pins. The standalone tool uses no Python, linker, external
   assembler, dynamic loader or subprocess.
4. The new startup routine reads at most one MiB plus one overflow byte.
   It calls the v2 expander and then the x86 compiler over separate buffers.
   It reserves x18, uses distinct RX and RW load segments aligned to 64 KiB,
   and has a non-executable stack. It accepts no arguments. Status 0 indicates
   success, 2 invalid input, 3 oversized input, 4 an I/O failure and 64 an
   invalid argument count. A partial write on an I/O failure is possible.
   Consumers must discard output after any nonzero exit.

## Replay

Use a source checkout, Python 3.12 or later and an existing qemu-aarch64
installation. Each output directory must be new and outside the checkout.

```sh
A=experiments/hia_assembler_android
python -IB "$A/test_assembler.py" -v
python -IB "$A/build.py" --qemu "$(command -v qemu-aarch64)" --out /tmp/hia-arm64-qemu
qemu-aarch64 /tmp/hia-arm64-qemu/hia-as-android < "$A/sum.hepta" > /tmp/hia-arm64-qemu/sum.o
cmp /tmp/hia-arm64-qemu/sum.o /tmp/hia-arm64-qemu/sum.x86
```

The optional USB replay requires the existing Android tool and device
manifest used by the [ARM64 scalar qualification](../../tools/qualify_hia_android_arm64_scalar.py).
It checks the tool hashes, the unique USB transport and its previous serial,
boot and build binding, ARM64 ABI, API 36 and shell-v2 support. Run this
only on an authorized development device. It uses private temporary directories
under the adb shell account and removes its files on completion. It never pairs
devices or switches device settings. Keep the manifest private.

```sh
python -IB "$A/build.py" --android-tools "$PINNED_MANIFEST" --out /tmp/hia-arm64-device
python -IB "$A/compare.py" /tmp/hia-arm64-qemu /tmp/hia-arm64-device
```

The comparison step requires Linux x86-64 and GCC. It checks the two assemblers
and six compiler outputs byte for byte. It then links the pinned device-built
objects to C probes and runs the pinned toggle executable on Linux.
The [observation](observation.json) includes a real USB run, a separate QEMU
run, eight command-line refusals and three packer refusals. The compiler's
existing finite input and workspace limits still apply. This is neither an
Android app delivery test nor a universal safety or performance result.

## Rebuild the x86-64 assembler from the phone artifact

The [bridge result](bridge.json) uses the actual 720,896-byte ARM64 executable
copied back from the device, running under QEMU on Linux x86-64. Six calls
to that executable compile the initial x86-64 components. The resulting x86
programs run locally after checking their digests. All eleven products in
each of three generations match the separate [Linux product
manifest](../../examples/hia_assembler/standalone-products.sha256). A second
run in a new directory produced an equal result. No new device session was
involved. The ARM64 frontend here still targets x86-64.

```sh
python3 -IB experiments/hia_assembler_android/rebuild_x86.py \
  "$PWD" "$PHONE_ASSEMBLER" "$QEMU_AARCH64" "$FRESH_DIRECTORY"
```

Use a reviewed QEMU executable and an external output directory. The script
checks source, tools and outputs, including every intermediate it executes.

## Compare the full assembly inventory

Run from a clean checkout of 7c887825 with the reviewed Linux assembler,
the ARM64 executable returned by the device and a reviewed QEMU build.

```sh
python3 -IB experiments/hia_assembler_android/corpus.py "$SOURCE" \
  "$LINUX_ASSEMBLER" "$PHONE_ASSEMBLER" "$QEMU_AARCH64"
```

The [retained result](cross-corpus.json) has 454 equal outcomes,
including 29 equal refusals. It records the experiment's staging tree.
For a different checkout compare `records_sha256`, assembler identities,
counts and refusal paths. The separate inventory cross-check hashes
the sorted path-to-blob dictionary for all 510 tracked .hepta inputs as
compact JSON. The report adds that hash, the equivalent local commit for
7c887825, the schema and the prior refusal check to the raw run.
The 56 Core JSON inputs require a different frontend. No assembler output
was run and there was no new device session during this comparison.

## Independently check multi-input x86-64 output

Run on Linux x86-64 with the pinned Python/Z3 environment and GNU ld.
Use the reviewed Linux assembler from the standalone rebuild. The optional
device file must have the original two-argument object digest and match the
new Linux output exactly. The other four objects come from the Linux run.

```sh
python -IB experiments/hia_assembler_android/multi_u8.py "$LINUX_ASSEMBLER" \
  --device-object "$PHONE_RESULTS/sum.x86"
python -B -m unittest tests.test_hia_selfhost_multi_u8 tests.test_hia_selfhost_scalar_shared
```

The [observation](multi-u8.json) records each complete ELF and the five
SMT queries. Each input word is symbolic, including bits above bit 7. This
covers the bounded model for all argument words. Independent live probes
cover the low bytes 0 through 255 for each of two inputs, then the values
0, 1, 127, 128 and 255 for each input of the larger arities. Each tuple is
called twice with all upper bits respectively zero and one. A sealed image
is compared with the exact validated ELF and its executable mapping both
before and after these calls. The probes check the full 64-bit result.

The new layout requires an explicit primitive Core v8 export and two to six
u8 arguments in SysV registers. It reuses the unary profile's operation
allowlist and straight-line return rule. No foreign memory, effects, loops,
nested calls or external imports are admitted. The internal wrapper makes
one checked call. Existing unary service and adoption policies are unchanged.
The checker relies on the Core, loader and machine models, solver, conforming
caller, live 16 KiB stack and an ordinary sequential execution environment.

For a proof **without** loading or running the image, pass the canonical
Core JSON, its ELF object and its linked shared image to the existing checker.
The optional digest arguments bind them to the caller's expected bytes.

```sh
python -IB tools/check_hia_safe_core.py \
  --artifact-layout hia.safe-core.pure-u8-selfhost-multi.elf.x86_64.v1 \
  --source "$CORE" --object "$OBJECT" --image "$ELF" --output "$NEW_RESULTS" \
  --source-sha256 "$CORE_PIN" --object-sha256 "$OBJECT_PIN" --image-sha256 "$ELF_PIN"
```

For a single u8 parameter choose
`hia.safe-core.pure-u8-selfhost-scalar.elf.x86_64.v1` instead.
An accepted result never grants permission to load, run or activate an image.
