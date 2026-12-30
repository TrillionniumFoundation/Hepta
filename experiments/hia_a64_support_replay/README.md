# Native ARM64 compiler with rebuilt startup and observer support

The x86-64 HIA compiler built from the 233,553-byte
[native.hepta](../hia_a64_native/native.hepta) successfully linked its own
ARM64 executable using real, unmodified local support objects. The complete
327,680-byte ELF matches the [archived Android executable digest](../hia_a64_native/results.json).
Two Linux QEMU user-mode trials each reproduced that same ELF through three
successive generations.

This extends the earlier [cross-build experiment](../hia_a64_x86_replay/README.md),
whose zero placeholders only exercised the first three output modes.
The startup and observer here still require assembly and C compiled with Clang.
The [cold compiler](../hia_a64_cold/README.md) has a different support model.

## Input custody

[The builder](support.py) follows the [observer composition](../hia_a64_self/link.py)
and [preparation recipe](../hia_a64_static/prepare.py) against the checked
source tree. The observer prelude and entry form `observe.c`. For the runtime
variant, two linker symbols identify the complete HIA text range. The resulting
`runtime.c` SHA-256 matches the [preparation record](../hia_a64_static/prepared.json).
The local compiler is the Debian build of Clang 20.1.8. The recorded Ubuntu
20.1.8 compiler was unavailable.

| Object | Local bytes | Historical bytes | Comparison |
| --- | ---: | ---: | --- |
| start.o | 1,416 | 1,416 | Direct digest match |
| runtime.o | 7,728 | 7,680 | Compiler identification and associated layout differ |
| seed/caller.o | 7,632 | 7,584 | Same metadata difference, checked separately |

There are two distinct checks.

1. The x86-64 HIA program consumes `start.o` and the **untouched Debian runtime.o**
   with the original HIA source in all four modes. Its HIA linker resolves
   103 relocations. An [independent ELF reader and linker](../hia_a64_static/reference.py)
   reconstructs the same complete static executable and HIA text.
2. To reproduce the exact archived observer requests, an in-memory check
   reconstructs the old nonallocated `.comment` section from the
   [recorded compiler identifier](../../docs/evidence/hia-aarch64-main-20261211/OBSERVED.json).
   It adjusts padding, section offsets and the section-table location.
   No instructions or relocation payloads change. Both reconstructed C
   objects match their historical SHA-256 values. Reversing the operation
   recovers every byte of each Debian object. Only the runtime variant enters
   the historical requests. No relabeled object is installed or published.

The direct 242,737-byte requests and reconstructed 242,689-byte requests
produce identical results. The exact historical requests also match the
[recorded device batches](../hia_a64_native/generations.json), including
the third generation's scratch fill of 165.

| Stage | Bytes | SHA-256 for the host build and each guest generation |
| --- | ---: | --- |
| SSA packet | 337,656 | 7c9710cfb25c1e1dfac4c4e71ba1e6a5f92f05aab0f82c2c1f117ff2ae87b594 |
| AArch64 text | 268,384 | 9a34158dd74b89a02984868f62eb1897eb47e8f709f2497196b0340dc6e9907c |
| ELF object | 269,064 | 72a5de14bfcfad8472f76753fca31e4c95d19dbafb83e6ccfc922383d9b2e59f |
| Static ELF | 327,680 | cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f |

## Reproduce

Use a trusted checkout of Hepta revision
`13127fddfeb53bae9c595f2df8f5b1cc92237fd9`, its Python dependencies and
the directory produced by [replay.py --cross](../hia_a64_x86_replay/replay.py).
Use an existing writable scratch parent on an executable filesystem, outside
the input trees. Run from this directory.

```sh
python3 -IB replay.py --root "$root" --products "$products" --llvm-lib "$llvm_lib" \
  --scratch "$scratch" --qemu "$qemu"
```

Omitting `--qemu` runs all host and reference checks. The QEMU argument points
to the pinned Debian amd64 static `qemu-aarch64` 10.0.13 executable described
in the [cold replay](../hia_a64_x86_replay/COLD_QEMU.md).
The LLVM directory contains `llvm-20/bin/clang`,
`x86_64-linux-gnu/libclang-cpp.so.20.1`, and
`x86_64-linux-gnu/libLLVM.so.20.1`. The local packages were `clang-20`,
`libclang-cpp20` and `libllvm20` from the apt.llvm.org trixie repository at
version `1:20.1.8~++20250809043815+87f0227cb601-1~exp1~20250809163919.3`.
Their pre-existing signed repository index was checked locally, followed by
the package and selected file digests. The runner checks the file digests.

[The runner](replay.py) first reconstructs the x86-64 tool from the original
source, checking raw code and the derived executable framing separately.
Each guest runs in a new process with a 20-second wall timeout, an empty
interpreter prefix and a minimal environment. The runner checks the full
guest executable before use, reads the loaded text before and after each
batch, compares all four results byte for byte, then uses the returned
executable for the next generation. Temporary files are removed on exit.

[results.json](results.json) preserves both direct and reconstructed digests,
the independent ELF layout, the three generations and two sets of raw timings.
The runner compares deterministic fields only. Guest timings are emulator
observations. This exercise covers one pinned source, ABI and test batch.
No new physical Android run, general compiler proof or full-language
self-hosting result follows from this fixed point.
