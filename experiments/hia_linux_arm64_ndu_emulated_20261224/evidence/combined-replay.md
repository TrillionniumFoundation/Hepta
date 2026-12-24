# Independently repeated Linux AArch64 QEMU user-mode observation

The combined candidate uses #1518 and #1516's explicit experimental source.
A separate local download-only staging step reproduced the exact signed
Debian archive and all ten package bytes. Passing that staging directory to
`official_toolchain.py --staged-downloads` rechecks signature, exact signed
index, and every exact payload before extraction; no installed package,
system file, registration or maintainer script is used. An optimized Python
process cannot bypass its assertions.

The original single-step observer build and original exact observer hash
remain the historical/default diagnostic profile. The separate
`build.py --observer-profile dot-gcc14-named-objects` compiles observer C/S
into two stable named objects and links independently twice. All three files
match between builds. The new executable's full-file and first PT_LOAD
digests differ from the historical observer, and no historical receipt is
inherited. `run_emulated.py --observer-profile dot-gcc14-named-objects` uses
only that exact new full-file binary and exact original source hashes; passing
it to the historical profile refused before guest execution.

The actual Linux AArch64 object, genuine glibc DSO, authenticated emulator,
loader and glibc library are byte-identical to the historical artifact
identities. The independent linking/refusal controls and fresh actual x64
reference corpus also reproduce the historical metrics. Actual QEMU user-mode
execution of all eleven original cases exited zero and produced the complete
66,220-byte response exactly matching the historical reported digest. A fresh
independent retained readback checked every response/raw row and all six
artifact files; complete loaded HIA/glibc text and guest ABI/guard checks
passed. The new observer is an independently executed identity, not a
substitution for the earlier binary.

This evidence is emulated Linux AArch64 on x86-64, not physical ARM64,
installed Runtime/MCP, native selfhosting, generic target qualification,
production or default activation.
