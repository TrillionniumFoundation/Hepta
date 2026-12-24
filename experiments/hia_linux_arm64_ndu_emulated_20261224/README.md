# Exact Linux AArch64 direct NDU glibc QEMU-user qualification

Separate Linux execution evidence for the original direct Linux AArch64
v9 object of #1474, exact source from
[#1457](https://github.com/TrillionniumFoundation/Hepta/tree/f5a1a01b5960e15b9a50ad797e0135f4d2df1b77):
201 functions, 2084 blocks, 11323 operations, all original source unchanged.
Existing Android and macOS physical targets and Win64 COFF diagnostic remain
separate. This is actual **Linux AArch64 user-mode emulation on x86-64**,
not a real ARM64 physical device/host, Android or Mac fallback.

## Authenticated isolated tools

Official Debian trixie archive InRelease (2026-11-21) verified using the
existing trusted Debian archive keyring and sqv; three actual signing
fingerprints and exact authenticated Release/index hashes retained.
The signed amd64 Packages.xz SHA256/size were checked before obtaining ten
exact official package files and verifying each SHA256/size. Only the
authenticated user-mode QEMU aarch64 binary and isolated cross toolchain
files were extracted inside the Dot workspace. No apt installation, package
maintainer scripts, binfmt registration, system files or user OS changes.
The official package manifest includes qemu-user 10.0.13, GCC14.2.0 cross,
GNU binutils2.44, and genuine Linux ARM64 glibc2.41 and target
ld-linux-aarch64.so.1.

## Exact object and actual Linux glibc target link

Existing exact original Linux AArch64 direct .o SHA
ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba.
GNU cross ld2.44 linked it against the authenticated actual ARM64 libc.so.6,
not Android Bionic, Apple libSystem or host x64 libc. Actual Linux DSO SHA
5a2a668ec34aa4dbb9f2827bd6307762ea99ff24a8820cfc0d8ec2cc7f396fea.
Explicit version map localizes original incidental wrappers, preserving all
225 object-defined function spans with only the two selected public
response entry symbols. Independent actual relation checks 1,033,656 total
HIA function bytes and 1,028,740 nonrelocation bytes, all 862 internal BL
and 367 closed libc PLT/GOT calls, exact five GLIBC_2.17 symbol requirements
and sole actual dependency libc.so.6. RELRO/NOW, no RWX and nonexec stack.
Four actual changed linked body/BL/PLT/version bytes refuse independently.

## Actual emulator and independent semantic reference

Actual same-source x64 original 22 calls reproduce exact prior published
original binding and independently derive the target-specific Linux AArch64
object/link binding, requiring only provider identity digest change. The
eleven original selected raw requests are the immutable published generator
cases, not a substitute source. Included original 1MiB exact input,
914063-byte eight-candidate × 512 typed request, bounded-lane cap refusal
and original >1MiB foreign ABI refusal.

Actual isolated official QEMU user-mode aarch64 process (x86-64 host,
explicit -cpu max -L authenticated target sysroot -E LD_LIBRARY_PATH=/lib)
ran independently compiled C/assembly observer against the genuine ARM64
Linux glibc dynamic loader, DSO, symbols and actual guest mapped
machine text. No native fallback, no hardware claim.
Independent guest tests observed actual glibc2.41 and complete actual
loaded glibc file-backed RX text+inode before and after, as well as the
original HIA DSO complete loaded exact text/file inode. Guard-backed
readonly input/binding, exclusive guarded output, all original canaries and
untouched tails were checked. Actual emulated AAPCS64 X19–X29/D8–D15/SP/LR
checked; x18 was observed unchanged for all eleven calls, not a general
Linux reserved-register guarantee.

Actual emulator exit0, thirteen exact terminal lines, zero stderr, all
eleven original semantic cases passed (six complete target-bound accepted
JSON responses and five exact no-write refusals). Actual raw response
66,220 bytes SHA
9e36f54751421eef5e82035bba23adca1056541e62dc98b1f5fe091bd557012d.
Independent persisted readback all eleven original raw case/output rows,
six exact emulator/observer/runtime/input artifact files, actual guest
terminal lines and exact new Linux provider binding. No physical execution
claim.

## Reproduction/identity boundaries

official_toolchain.py --output new-root verifies the exact official
historical archive metadata (refuses updated or missing bytes rather than
silent upgrading). build.py --source exact-original-split
--tool-root official-toolchain-output/root --output new-build
re-emits the exact earlier Linux object, links it and compiles only the
independent C/assembly observer using official isolated cross GCC. No HIA
body passes through GCC. All target inputs and host emulator SHA are fixed
in run_emulated.py. The source rebuild produces the byte-identical HIA
object and glibc DSO; the GCC observer rebuild differs in six nonloaded
.strtab temporary-symbol bytes only, all its actual PT_LOAD segments and
BuildID are exact. verify_observer_load.py distinguishes these identities:
the actual executed observer exact full-file hash b8bf3e… is separately
retained, not inherited by the regenerated 24d0ea… file on the basis of
loaded-byte comparison. A changed build requires separately bound execution.

audit_link.py and negative_link.py independently validate the actual Linux
linked artifact; prepare_cases.py derives exact original case response
bytes for the target binding. run_emulated.py is the bounded resource-safe
actual emulator runner using exact verified artifacts. verify_readback.py
independently checks already retained raw rows and source identity, never
re-executes target code. Full package/tool hashes and sanitized build,
negative, original and actual evidence are retained.

This is meaningful actual finite Linux AArch64 Linux/glibc emulation, not
physical ARM64 host execution, whole-language proof, complete OS integration,
production Runtime/MCP/native selfhost, absolute safety or universal
performance. DENY_ALL.
