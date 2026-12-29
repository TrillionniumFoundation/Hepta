# Cold source bootstrap of ten HIA tools under Linux AArch64 emulation

This replay starts with the existing [cold.hepta](../hia_a64_cold/cold.hepta).
The earlier [cold experiment](../hia_a64_cold/README.md) already demonstrated
HIA assembly of a static AArch64 executable, its Linux caller and the
compiler itself on a physical Android device. The preceding
[native compiler](../hia_a64_native/README.md) already had checked
unsigned division and remainder, guarded calls and a larger profile
than the original three-tool experiment.

The extension here applies that machinery to the two new word tools
and their supporting programs. It verifies that a compiler built from
the old source can regenerate both the new AArch64 objects and the
pinned x86-64 results without selecting a hosted binary seed or external
linker. This run uses QEMU user mode on Linux. It adds no physical-device
measurement.

## Replay and scope

Use the clean base checkout `a3b05d17d91020620cb13b0b07c62a414d56752e`
as ROOT, the directory of the word experiments as WORD, and the same
Python environment and existing QEMU AArch64 10.2.1 executable.
The two original x86-64 input reports and preceding source pins must
be present. Neither an x86-64 compiler argument nor an installed
toolchain selection is used.

```sh
python3 -IB "$WORD/bootstrap_cold.py" --hepta "$ROOT" >bootstrap-cold.json
```

[bootstrap_cold_pins.json](bootstrap_cold_pins.json) fixes the inputs and
whole-image predictions from separate HIA interpretation. The first
executable is evaluated by the repository's
[bootstrap interpreter](../hia_a64_cold/interpreter.py) directly from
the retained HIA source and its own source frame. That step runs
22,651,017 HIA operations and terminators and reproduces the earlier
327,680-byte executable. Only then does the harness compare with the
[guarded code reference](../hia_a64_native/encoding.py) and the existing
[layout reference](../hia_a64_cold/layout.py).

The comparison imports use a temporary binding of four pure helpers
for the old packet and wide module names. They come from the stricter
[word profile](bootstrap_reference.py) and SHA-256. In particular, SSA
numbers must be below 1,984. This avoids loading the Android session
tree and restricts admission to the reviewed subset. The old interpreter,
encoder, observer and layout source files are unchanged. Python remains
responsible for the first interpretation, Core verification, test input
selection, comparison and QEMU orchestration.

## Checks

C0 emits C1. C1 emits C2 and C2 emits C3. Each generation processes ten
sources in all four modes, checking the full executable, SSA packet,
machine text and relocatable ELF independently. The words start from
their actual v2 sources. The guest-generated v2 frontend and indenter
supply numbered v1 to the guest compiler. A host rendering checks that
result without supplying bytes to the guest compiler.

| Program | Guarded AArch64 text | Complete static ELF |
| --- | ---: | ---: |
| Original cold compiler | 272,408 | 327,680 |
| Reader | 57,476 | 131,072 |
| Revised 16-argument compiler | 90,136 | 131,072 |
| Object writer | 28,376 | 65,536 |
| v2 frontend | 120,864 | 131,072 |
| Indenter | 3,700 | 65,536 |
| x86-64 compiler | 582,352 | 655,360 |
| Word parser | 45,272 | 65,536 |
| Word emitter | 52,356 | 65,536 |
| Division probe | 352 | 65,536 |

The C3 reader, revised compiler and writer then reproduce the narrow
packet, text and object identities for all ten sources. The guarded
compiler's own text differs because it checks call depth. The comparison
keeps these two code profiles distinct. The x86-64 results comprise
seven flat products in C3 and two standalone word-tool executables in
each new generation. This test compares their bytes. The
[paired replay](BOOTSTRAP_PAIR.md) separately exercises the flat images
on native x86-64.

The earlier HIA observer emits the complete mapped code before and after
each batch. It checks its private process map, register contract, original
input and canaries. On an intentional divide-by-zero trap, only the first
code readback precedes exit 86. The harness excludes unstable nanosecond
timings from the transcript but checks their bounds. Each child has the
original caller's per-process resource limits.

The word replay uses the old binary observer transport. The host derives
hex test rows for comparison with the six earlier corpus digests. There
is no extra frame codec object or hosted Linux startup in the executable.
The checks cover 294 outputs from 42 programs, 28 renamed outputs,
67 parser refusals, 271 emitter refusals and two recovery sequences.
Separate controls cover nine invalid compiler frames, two undersized
buffers, 132 valid divisions and four zero-divisor traps.

A Python audit hook requires the only subprocess launches to be the QEMU
version check and guest invocations. It observes host process creation
through Python and does not establish OS-level sandboxing or a general
noninterference proof. No deployment, production selection, final scalar
execution or universal compiler assurance follows from this experiment.
