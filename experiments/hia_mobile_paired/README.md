# One HIA paired counter on five object targets

[scan2.hepta](scan2.hepta) is one unchanged 62-operation HIA v2 source.
It counts LF bytes and bytes satisfying `(b & 192) != 128`. The second
metric counts non-continuation bytes even in malformed text. It gives no
UTF-8 validity guarantee.

In one offline `hia_portable_assemble` call, the experimental stdio MCP
returns five HIA machine objects. [check.py](check.py) matches every byte
with the standalone `hia-assemble` CLI and checks the object and text hashes.
The tool serves a Linux x86-64 host. No device discovery or distribution
takes place. An agent can call `hia_portable_describe`, take its example
request, replace `source` with the exact contents of [scan2.hepta](scan2.hepta)
including the final newline and keep all five explicit target entries.

| Target | Object and link | Test execution |
|---|---|---|
| x86_64-unknown-linux-gnu | SysV ELF, static Linux test | Native Linux x86-64 |
| aarch64-unknown-linux-gnu | AAPCS64 ELF, static Linux test | QEMU Linux AArch64 |
| aarch64-linux-android | Same generic ARM ELF, SDK-free shared ELF | Linked text in QEMU Linux AArch64 |
| arm64-apple-macos13 | Mach-O, macOS 13 minimum, unsigned dylib | Linked text in QEMU Linux AArch64 |
| arm64-apple-ios16.0 | Mach-O, iOS 16 device minimum, unsigned dylib | Linked text in QEMU Linux AArch64 |

All ARM leaf text is identical. The three foreign cross-links include the C
adapter. The check reads both exported addresses, the direct BL target, the
complete HIA body and platform metadata. It copies each entire 2,432-byte
linked code interval unchanged into a Linux test executable with the same
relative entry points. The two Apple intervals are identical. Only Linux
executables with pinned digests run. This checks the instructions and the
six-integer call boundary. No Android runtime, Apple loader, simulator,
phone, signing workflow or target SDK was exercised for this source.
The platform version arguments to LLD are link metadata only.

## Shared ABI

The common profile admits a single pure scalar block, six parameters at
most, one result, up to 64 operations, constants and wrapping add, subtract
and multiply. The existing v9 read-buffer scanner is refused. Bit operations
also fail the portable input check. With only polynomial arithmetic, the
low result bit depends solely on input parity, so bare byte arguments
cannot distinguish 10 from 12 there.

[fold.c](fold.c) splits each input byte losslessly into the three unsigned
digits `(b & 7, (b >> 3) & 7, b >> 6)`. It passes two triples to `scan2` as
six 32-bit arguments. Only HIA performs the classification. The caller
shifts each unsigned result right by nine before adding it. For one final
byte it uses 0x80 as a neutral partner. The output packs starts in the top
16 bits and LF in the low 16. The caller accepts lengths 0 through 65,535
and requires a writable result and readable data of the given length. Null
data is permitted for length zero. It returns 1 on success and 0 for a
rejected argument. The byte loop lives in C. This scalar demonstration
makes no throughput claim.

For the low and middle digits `t` in 0 through 7 let `q = t(7-t)`. The
following factors vanish except at their indicated digit.

| Factor | Digit | Value |
|---|---:|---:|
| `(t-5) q (q-6) (q-12)` | 2 | 240 |
| `(t-6) q (q-10) (q-12)` | 1 | -720 |
| `(z-2) ((z-2)^2-1)` for high digit `z` | 0 | -6 |
| `z ((z-2)^2-1)` for high digit `z` | 2 | -2 |

The product of the first three is `512 * 2025` exactly for LF.
Multiplication by 737369 recovers 512 modulo 2^32. Four plus the last
factor from each byte equals twice the number of starts. Multiplying by
2^24 puts starts at bit 25. Thus `scan2` returns 512 times the packed
two-byte count. The digit contract matters for this identity.

## Evidence and limits

[observed.json](observed.json) records the tested binaries and all target
outcomes. The reference checks every possible pair twice per runner, once
through the raw ABI and once through the fold. It checks every odd singleton,
six patterns at 16 lengths up to 65,535 and invalid calls. The independent C
reference uses byte comparison and masking. Clang compiles only the adapter
and test code. The HIA assemblers supply all `scan2` machine bytes.

The existing ARM object validator checks the Android and Apple objects
against Core, including stack, ABI, termination and result obligations.
Linux ARM shares the exact Android object. On x86-64 the old experimental
decoder has a 1,024-byte entry limit. The new checker recognizes this
specific 1,465-byte wrapper and body layout, reuses the inner decoder and
binds an independently linked zero-import image. Z3 checks the machine
result against Core for unconstrained register contents and checks the Core
expression on two symbolic bytes against the scaled specification. A wrong
scale produces a counterexample. The padding contribution is zero. A
separate integer query rules out a carry or overflow at each valid fold
step starting from zero. These checks trust the parsers, decoder semantics,
ABI and stack premises, linker bindings and solver. The C loop and platform
loaders have no formal proof here.

Earlier [SDK checks](../hia_mobile_sdk_scalar/README.md) and
[Android observations](../hia_scan_mobile/README.md) used other workloads.
Mobile integration still needs target SDK builds of this caller, application
bindings, signing and device testing. General portable buffer access and
automatic LAN deployment remain open.

## Offline replay

Use a trusted Hepta checkout and a trusted `session` directory from the
hepta-runtime `experiments/hia_multi_target_mcp/replay.py` build. The latter
contains `server` and `bin/{hia-assemble,elf,assembly,command}`. The script
copies them privately. Use Linux x86-64, Python 3.11 or newer with Hepta
dependencies and z3-solver 4.15.4.0, GNU ld 2.44, Debian Clang and LLD
20.1.8, and qemu-aarch64 10.0.13. Set the dynamic library path for LLVM
if installed outside the system search path. Binary differences in the
pinned test executables fail closed.

~~~sh
python3 -IB experiments/hia_mobile_paired/check.py \
  --hepta "$HEPTA" --session "$SESSION" --llvm-bin "$LLVM_BIN" \
  --qemu "$QEMU_AARCH64" > replay.json
diff -u experiments/hia_mobile_paired/observed.json replay.json
~~~

If `experiments/hia_agent_scan/propose.py` is separate, pass
`--readbuf /path/to/p1.hepta` for its pinned one-word proposal. A rebuilt
trusted MCP server may have a different recorded server hash.
