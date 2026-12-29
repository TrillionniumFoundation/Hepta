# Optional A64 word replay under QEMU

Use the same local source snapshot as the object trial in a Linux
development environment that already provides QEMU's AArch64 user
emulator. Keep the two trial scripts, their pinned inputs and the
four named sources together. The independent entry is

```sh
python3 -IB emulate.py --hepta "$ROOT"
```

The caller takes no source, object, guest-image or executable path from
standard input. It regenerates the four fixed examples and 36 generated
cases from the pinned trial drivers. For every source, it checks the
actual extracted text from the Android, macOS, iOS device and iOS
simulator objects. It requires byte identity across these four
experimental A64 emissions before using the Android ELF text. Distinct
target object headers remain distinct.

The host uses Hepta's existing `A64Code` instruction encoder to construct
a finite Linux AArch64 caller and binds its direct calls to the selected
text without modifying that text. The temporary static ELF has one
read/execute load segment, a non-executable stack declaration and no
imported symbols. Its entry calls each fixed typed fixture twice,
first with ordinary zero-extended input registers, then with all unused
high bits set. Full-width arguments have no unused bits. This second
call is a test of input normalization. It makes no guarantee about the
incoming register conventions of any particular platform.

The guest returns the complete 64-bit x0 from every call as sixteen
ASCII nibbles in increasing order of significance. It uses Linux
`write` and `exit` only. The host bounds the emulator invocation with
`hepta.clang_capture.run_bounded`, decodes each value and compares it to
the independent arithmetic reference. The trial expects 1,917 cases,
3,834 calls and 61,344 output bytes. It records the guest and emulator
identities and the digest of the output.

This is execution under Linux user-mode emulation. It does not launch
the Android or Apple loaders, run on physical ARM hardware, link an
application, establish a full ABI proof, or measure performance. It
does not cover the separate Linux AArch64 Core producer. The generated
guest is private to the trial. Nothing is installed or deployed.

[Recorded replay](emulation.json) covers the same 40 functions as the
source and generated tests. All 160 object text comparisons and
3834 simulated calls passed with qemu-aarch64 version 10.2.1 (Debian 1:10.2.1+ds-1ubuntu3.3).
