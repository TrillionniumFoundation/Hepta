# Running both HIA tools on emulated Linux AArch64

The prior [cross-build](CROSS_TOOLS.md) produced AArch64 relocatable objects
for both HIA tools. This replay links those exact Linux objects into separate
static executables and runs both under QEMU AArch64 Linux user emulation.
The target applications here are the HIA parser and the HIA machine-code
emitter. The test inspects the leaf programs they produce without running them.

## Reproduction

Use this directory from the experiment checkout, including the two baseline
reports `input-X.json` and `input-FRAMES.json`. ROOT is the clean Hepta API
and tooling checkout. The driver requires Linux, QEMU AArch64 10.2.1, an
existing Clang with AArch64 support and the LLD ELF driver. It selects the
versioned Clang and LLD 21 names first and records tool identities.

```sh
python3 -IB emulate_tools.py --hepta "$ROOT"
```

All build products live in a private temporary directory. The hosted v9
object producer rechecks both HIA programs. The driver requires exact
identity with the Linux objects recorded in `android-X.json`. It also
reads the object relocations independently and reconstructs the linked
CALL26 sites using the repository's v9 ARM64 replay. The entire relocated
HIA text must match the static ELF image. Each executable has an RX load
segment, a separate RW load segment and a nonexecuting stack.

Clang compiles only the finite test runtime and `word_runner.c`. These
supply the borrowed-buffer caller, memory initialization, input and output
framing, guard checks and process status. The C source contains no HIA
syntax, SSA transformation or machine-code generation. LLD resolves the
HIA imports against that runtime. Each guest receives lowercase hexadecimal
bytes, one request per line. Each reply begins with a 16-digit ABI status
or byte count followed by the hexadecimal output on success. The test
requires the complete response inventory and zero allocator counters.
The host decodes the first guest's frames and forwards their payloads
unchanged to the second guest before calling the reference serializer.

## Coverage

* All 42 v2 inputs pass through both applications in all seven modes. The
  294 results must match the original X and FRAMES reports individually.
  The test also checks the input, packet and result traces.
* Four additional exported identifiers of lengths 1, 8, 9 and 96 must
  survive in each object format and both Windows library indexes. Their
  instruction bytes must match the original grayscale function.
* Of 73 source controls, 66 stop in HIA parsing, one oversized input stops
  at the borrowed-buffer ABI limit and six reach the HIA emitter and are
  rejected there. Another 265 invalid packets go directly to the emitter.
* Each guest also receives a valid, invalid, valid sequence in one process
  and must return the same bytes for both valid requests.

This is evidence for the pinned Linux AArch64 applications under user-mode
emulation. It does not verify a physical processor, any mobile OS loader,
an installed compiler or an arbitrary source program. The hosted tools
and the C test runtime remain part of the build and observation process.

[Recorded replay](emulated-tools.json) ran both Linux AArch64 static
applications under QEMU. The two link checks included 119 and 139
CALL26 sites respectively. The input programs themselves were translated
to products, never invoked as part of this test.
