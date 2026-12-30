# Recompile the cold AArch64 compiler under QEMU

This optional follow-up starts with the [Linux x86-64 cross build](README.md).
The earlier `--cross` command stops after generating ARM64 artifacts.
This separate command runs the pinned ARM64 compiler through Linux user-mode
QEMU on x86-64. Both retained trials reproduced the entire 327,680-byte
compiler over three generations. Each generation ran in a fresh process.

| Stage | Bytes | SHA-256 in the x86-64 cross build and all three successors |
| --- | ---: | --- |
| SSA packet | 303,952 | e7909750bad8669be9a18034a2ca556b4018fd956930cf56fd722d915cae1cec |
| AArch64 code | 272,408 | 168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5 |
| Relocatable object | 273,088 | 195cc8e8fe6cf0eebb822aab03429ea0ff97cbdc63bdfb0f601744ba150e0ce0 |
| Static executable | 327,680 | 4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f |

The only compiler input is the original 224,876-byte
[cold.hepta](../hia_a64_cold/cold.hepta), SHA-256
`ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6`.
The runner reconstructs four requests per generation using the
[archived Android observations](../hia_a64_cold/generations.json).
It checks the inner request digests, output sizes, full bytes, exact stream
boundaries, and the loaded code returned by the observer before and after
each batch. The first two generations use zero-filled scratch. The third
uses byte 165 as in the device record. The next process takes the executable
bytes returned by its predecessor after checking their digest and equality
to the full cross-built ELF. No source or executable patch is applied.

## Replay

Use the same trusted source tree and the fresh output of `replay.py --cross`.
The QEMU binary must match Debian amd64 `qemu-user` version
`1:10.0.13+ds-0+deb13u1`. For these trials the local Debian InRelease
was verified against the system archive keyring with sqv. Its main amd64
index authenticated the package SHA-256
`ca6ede739327a20ae5a3498230c8a3a9a072c586e131bc6bcc1201eb1725e336`.
The extracted static `usr/bin/qemu-aarch64` matched SHA-256
`73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943`.

Run from this directory. Use an existing writable scratch parent outside the
source and cross-build trees, on a filesystem permitting executable files.

```sh
python3 -IB cold_qemu.py --root "$root" --products "$out" --qemu "$qemu" --scratch "$scratch"
```

The [runner](cold_qemu.py) checks the deterministic result against
[cold_qemu.json](cold_qemu.json). The receipt includes separate raw timings
for two trials. Host wall time includes process startup, emulation, observer
checks and I/O. Guest calls are timed individually by the compiler's caller.
They provide no physical ARM64 performance measurement.

The runner uses a temporary private directory, an empty interpreter prefix,
a minimal environment and a 20-second wall timeout per guest. User-mode
QEMU shares the host kernel. This test covers one fixed, trusted ELF and its
own source. It supplies no new Android hardware test, general compiler
correctness proof or permission to run arbitrary guest binaries.
